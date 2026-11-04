# -*- coding: utf-8 -*-
"""
🎙️ CANLI KONUŞ — telefondan Ultron'la gerçek zamanlı sesli konuşma.

NEDEN VAR (2 Kas 2026): Kullanıcı "telefonda canlı konuşma" istedi. Telegram
bot API sesli arama yapamaz; sesli mesaj gidip gelir ama konuşma değildir.
Burada Ultron telefona bir web sayfası sunar: sayfa mikrofonu dinler, sen
konuşmayı bitirince cümleyi gönderir, cevap Ultron'un sesiyle (edge-tts,
Ahmet) geri çalınır ve sayfa yeniden dinler. Ultron konuşurken araya
girersen susar (sözünü kesme sayfada yapılır).

AKIŞ (bir tur):  telefon PCM (16 kHz, 16 bit)  →  POST /api/konus
                 →  STT (`speech.pcm_yaziya_cevir`: Google, yoksa Vosk)
                 →  motor (`input_type='voice'`, kanal 'canli', çok turlu)
                 →  mp3 (`speech.mp3_uret`)  →  JSON {duydum, cevap, ses}

═══════════════════════════════════════════════════════════════════════════
 ⚠️ BU SUNUCU ULTRON'A KOMUT ÇALIŞTIRIR. KAPILARI ZAYIFLATMA.
═══════════════════════════════════════════════════════════════════════════
  • YALNIZ 127.0.0.1. Telefona `tailscale serve` taşır: yalnız kullanıcının
    kendi Tailscale ağındaki cihazlar ulaşır, HTTPS'i Tailscale verir
    (telefon tarayıcısı mikrofonu yalnız HTTPS sayfaya açar).
  • TOKEN. Bellekte üretilir, DOSYAYA YAZILMAZ; Ultron her açıldığında
    değişir. Telefona yalnız yetkili Telegram sohbetine `/canli` cevabı olarak,
    adresin `#t=` parçasında gider (parça sunucuya/loglara hiç gitmez). Sayfa
    onu `X-Ultron-Token` başlığıyla yollar.
  • ORIGIN. Başlık varsa sayfanın kendi kökeni olmalı. Token özel bir başlıkta
    olduğu için başka bir site istek atamaz bile (CORS ön kontrolü cevapsız
    kalır) — Origin kapısı ikinci kat.
  • İÇERİK TÜRÜ. Ses `application/octet-stream`, yazı `application/json`;
    HTML formu ikisini de gönderemez.
  • BOYUT / SIRA. En çok AZAMI_SES_SN saniye ses; aynı anda tek cümle.
  • MOTORUN KENDİ KAPILARI aynen geçerli: riskli komut onay ister (sesle
    "evet"; masaüstüyle aynı sıkı kural), sesle gelen uzun ortam konuşması
    (TV) araç çalıştıramaz (`ses_kapisi`).
"""

import base64
import hmac
import json
import os
import secrets
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Optional
from urllib.parse import urlparse

KANAL = 'canli'
VARSAYILAN_PORT = 8898
AZAMI_SES_SN = 30
# Sayfa 16 kHz gönderir; yine de tarayıcının doğal hızına (48 kHz) kadar kabul
EN_DUSUK_ORNEKLEME, EN_YUKSEK_ORNEKLEME = 8000, 48000
AZAMI_GOVDE = EN_YUKSEK_ORNEKLEME * 2 * AZAMI_SES_SN
ONAY_SURESI_SN = 60
AZAMI_TUR = 10


# ---------------------------------------------------------------------------
# KONUŞMA — sunucudan bağımsız, saf mantık (testler motoru taklit eder)
# ---------------------------------------------------------------------------
class CanliOturum:
    """Telefondaki konuşmanın hafızası: geçmiş turlar + bekleyen güvenlik onayı."""

    def __init__(self, motor, yurutucu: Callable = None, bildir: Callable = None):
        self.motor = motor
        self._yurutucu = yurutucu
        self.bildir = bildir
        self.gecmis = []
        self.bekleyen_onay = None          # (komut, son_gecerlilik)
        self._kilit = threading.Lock()

    def _yurut(self, komut):
        if self._yurutucu is None:
            from features.confirmed_executor import onayli_komut_yurut
            self._yurutucu = onayli_komut_yurut
        return self._yurutucu(komut, kanal=KANAL)

    def isle(self, metin: str, sesli: bool = True) -> dict:
        """→ {'cevap': str, 'not': str|None, 'kapat': bool}"""
        metin = (metin or '').strip()
        if not metin:
            return _sonuc('')
        with self._kilit:
            sonuc = self._isle(metin, sesli)
            self.gecmis += [{'role': 'user', 'text': metin},
                            {'role': 'assistant', 'text': sonuc['cevap']}]
            self.gecmis = self.gecmis[-AZAMI_TUR * 2:]
        if self.bildir:
            try:
                self.bildir(metin, sonuc['cevap'])
            except Exception as e:
                print(f"[Canlı Konuş] Masaüstüne bildirilemedi: {e}")
        return sonuc

    def _isle(self, metin: str, sesli: bool) -> dict:
        from features import inisiyatif
        from features.duplex import kapatma_istegi_mi
        from features.telegram_bridge import yazili_onay_coz

        # 1. Bekleyen güvenlik onayı — masaüstü/Telegram'la AYNI sıkı kural:
        #    tek başına "evet" ya da "evet" + komutun aynısı. Başka bir cümle
        #    onayı düşürür ve kendisi normal işlenir.
        if self.bekleyen_onay:
            komut, bitis = self.bekleyen_onay
            self.bekleyen_onay = None
            karar = yazili_onay_coz(metin, komut)
            if karar == 'onay':
                if time.time() > bitis:
                    return _sonuc("Onay süresi dolmuştu, işlemi yapmadım.")
                tamam, yanit = self._yurut(komut)
                return _sonuc(yanit if tamam and yanit else f"'{komut}' onaylandı ve yürütüldü.")
            if karar == 'ret':
                return _sonuc("Tamam, iptal ettim.")

        # 2. Sohbetin teklif ettiği iş ("kurayım mı?") — "olur" onu yürütür.
        #    Kapatma kontrolünden ÖNCE: "tamam" hem onay hem kapatma sözü.
        kabul_edildi = False
        if inisiyatif.bekleyen(KANAL):
            karar = inisiyatif.cevap_coz(metin)
            if karar == 'evet':
                teklif = inisiyatif.kabul(KANAL)
                if teklif and teklif.get('komut'):
                    metin, kabul_edildi = teklif['komut'], True
            elif karar == 'hayir':
                inisiyatif.reddet(KANAL)
                return _sonuc("Peki, kurmuyorum.")
            elif karar == 'sonra':
                inisiyatif.ertele(KANAL)
                return _sonuc("Peki, sonra.")
            else:
                inisiyatif.birak(KANAL)

        # 3. "dur", "yeter", "sesli sohbeti kapat" → sayfa dinlemeyi bırakır
        if not kabul_edildi and kapatma_istegi_mi(metin):
            return _sonuc("Görüşürüz.", kapat=True)

        # 4. Motor — sesle gelen cümleye ses kapısı uygulanır (TV koruması)
        ctx = self.motor.process(metin, input_type='voice' if sesli and not kabul_edildi else 'text',
                                 recent_context=list(self.gecmis), allow_llm=True, kanal=KANAL)
        seviye = getattr(ctx, 'security_level', '')
        if seviye == 'FORBIDDEN':
            return _sonuc(ctx.security_message)
        if seviye in ('CONFIRM', 'DOUBLE_CONFIRM'):
            self.bekleyen_onay = (getattr(ctx, 'onay_komutu', None) or metin,
                                  time.time() + ONAY_SURESI_SN)
            return _sonuc(f"{ctx.security_message}\n\nOnaylıyorsan \"evet\", "
                          f"vazgeçtiysen \"iptal\" de.")

        cevap = ctx.final_output or "Yanıt alınamadı."
        notu = None
        if getattr(ctx, 'sohbet_onerisi', None):
            teklif = inisiyatif.sohbet_teklifi(KANAL, ctx.sohbet_onerisi, cevap)
            if teklif:
                notu = inisiyatif.teklif_notu(teklif).strip()
        return _sonuc(cevap, notu=notu)


def _sonuc(cevap: str, notu: str = None, kapat: bool = False) -> dict:
    return {'cevap': cevap or '', 'not': notu, 'kapat': kapat}


# ---------------------------------------------------------------------------
# HTTP SUNUCUSU
# ---------------------------------------------------------------------------
class _Isleyici(BaseHTTPRequestHandler):
    server_version = "Ultron"
    sys_version = ""

    def log_message(self, format, *args):
        pass

    @property
    def ultron(self) -> 'CanliKonusSunucusu':
        return self.server.ultron

    # -- yardımcılar --------------------------------------------------------
    def _yaz(self, kod: int, govde: bytes, tur: str, ek: dict = None):
        self.send_response(kod)
        self.send_header('Content-Type', tur)
        self.send_header('Content-Length', str(len(govde)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        for k, v in (ek or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(govde)

    def _json(self, kod: int, veri: dict):
        self._yaz(kod, json.dumps(veri, ensure_ascii=False).encode('utf-8'),
                  'application/json; charset=utf-8')

    def _kokeni_uygun(self) -> bool:
        koken = (self.headers.get('Origin') or '').rstrip('/')
        if not koken:
            return True           # tarayıcı dışı istemci; token yine şart
        izinli = set()
        for h in (self.headers.get('Host'), self.headers.get('X-Forwarded-Host')):
            if h:
                izinli |= {f"https://{h}", f"http://{h}"}
        if self.ultron.taban_adres:
            u = urlparse(self.ultron.taban_adres)
            izinli.add(f"{u.scheme}://{u.netloc}")
        return koken in izinli

    def _tokeni_uygun(self) -> bool:
        gelen = (self.headers.get('X-Ultron-Token') or '').strip()
        return bool(gelen) and hmac.compare_digest(gelen, self.ultron.token)

    def _kapilar(self) -> bool:
        if not self._kokeni_uygun():
            print(f"[Canlı Konuş] ⛔ Yabancı kökenden istek reddedildi: {self.headers.get('Origin')}")
            self._json(403, {'hata': 'Yabancı köken'})
            return False
        if not self._tokeni_uygun():
            self._json(401, {'hata': 'Bağlantı geçersiz ya da süresi dolmuş. '
                                     'Telegram\'da /canli yazıp yeni bağlantı al.'})
            return False
        return True

    # -- uçlar --------------------------------------------------------------
    def do_GET(self):
        yol = urlparse(self.path).path
        if yol in ('/', '/index.html'):
            from features.canli_konus_sayfa import SAYFA
            self._yaz(200, SAYFA.encode('utf-8'), 'text/html; charset=utf-8', {
                # Sayfa dışarıdan HİÇBİR şey yüklemez
                'Content-Security-Policy': "default-src 'self'; script-src 'unsafe-inline'; "
                                           "style-src 'unsafe-inline'; media-src 'self' blob:; "
                                           "connect-src 'self'; frame-ancestors 'none'",
                'X-Frame-Options': 'DENY',
            })
            return
        if yol == '/api/durum':
            if self._kapilar():
                self._json(200, {'ok': True})
            return
        self._json(404, {'hata': 'Bulunamadı'})

    def do_POST(self):
        yol = urlparse(self.path).path
        try:
            uzunluk = int(self.headers.get('Content-Length', 0))
        except (TypeError, ValueError):
            uzunluk = 0
        if uzunluk > AZAMI_GOVDE:
            self._json(413, {'hata': f'Ses çok uzun (en çok {AZAMI_SES_SN} sn)'})
            return
        # Gövde her hâlükârda okunur: okunmadan kapanan bağlantıda istemci
        # hata cevabı yerine "connection reset" görür (bkz. webhook_api).
        ham = self.rfile.read(uzunluk) if uzunluk > 0 else b''
        if yol not in ('/api/konus', '/api/yaz'):
            self._json(404, {'hata': 'Bulunamadı'})
            return
        if not self._kapilar():
            return

        tur = (self.headers.get('Content-Type') or '').split(';')[0].strip().lower()
        if yol == '/api/konus':
            if tur != 'application/octet-stream':
                self._json(415, {'hata': 'application/octet-stream bekleniyordu'})
                return
            try:
                ornekleme = int(self.headers.get('X-Ornekleme', '0'))
            except ValueError:
                ornekleme = 0
            if not (EN_DUSUK_ORNEKLEME <= ornekleme <= EN_YUKSEK_ORNEKLEME) or len(ham) % 2:
                self._json(400, {'hata': 'Geçersiz ses biçimi'})
                return
            if len(ham) > ornekleme * 2 * AZAMI_SES_SN:
                self._json(413, {'hata': f'Ses çok uzun (en çok {AZAMI_SES_SN} sn)'})
                return
            is_ = lambda: self.ultron.sesi_isle(ham, ornekleme)       # noqa: E731
        else:
            if tur != 'application/json':
                self._json(415, {'hata': 'application/json bekleniyordu'})
                return
            try:
                metin = str(json.loads(ham.decode('utf-8')).get('metin') or '').strip()[:500]
            except Exception:
                self._json(400, {'hata': 'Geçersiz istek'})
                return
            is_ = lambda: self.ultron.yaziyi_isle(metin)               # noqa: E731

        # Sıra: komutlar karışmasın (Telegram köprüsüyle aynı ilke)
        if not self.ultron.mesgul.acquire(blocking=False):
            self._json(429, {'hata': 'Önceki cümle hâlâ işleniyor'})
            return
        try:
            self._json(200, is_())
        except Exception as e:
            print(f"[Canlı Konuş] İşlenemedi: {type(e).__name__}: {e}")
            self._json(500, {'hata': 'Ultron bu cümleyi işleyemedi'})
        finally:
            self.ultron.mesgul.release()


class CanliKonusSunucusu:
    def __init__(self, oturum: CanliOturum, port: int = VARSAYILAN_PORT,
                 stt: Callable = None, tts: Callable = None, taban_adres: str = None):
        self.oturum = oturum
        self.port = port
        self.istenen_port = port          # `port` 0 ise baslat() gerçeğini yazar; ayar karşılaştırması bununla
        self.taban_adres = taban_adres
        self._stt = stt
        self._tts = tts
        # Bellekte; dosyaya yazılmaz, her açılışta değişir
        self.token = secrets.token_urlsafe(24)
        self.mesgul = threading.Lock()
        self._sunucu = None

    # -- STT / TTS (testler taklit eder) --------------------------------------
    def _yaziya(self, pcm, ornekleme):
        if self._stt is None:
            from features.speech import pcm_yaziya_cevir
            self._stt = pcm_yaziya_cevir
        return self._stt(pcm, ornekleme, 2)

    def _sese(self, metin):
        if self._tts is None:
            from features.speech import mp3_uret
            self._tts = mp3_uret
        return self._tts(metin)

    def _cevapla(self, duydum: str, sonuc: dict) -> dict:
        ses = self._sese(sonuc['cevap']) if sonuc['cevap'] else None
        return {'duydum': duydum, 'cevap': sonuc['cevap'], 'not': sonuc['not'],
                'kapat': sonuc['kapat'],
                'ses': base64.b64encode(ses).decode('ascii') if ses else None}

    def sesi_isle(self, pcm: bytes, ornekleme: int) -> dict:
        metin, _motor, hata = self._yaziya(pcm, ornekleme)
        if hata:
            return self._cevapla('', _sonuc(f"Sesi yazıya çeviremedim: {hata}"))
        if not metin:
            # Anlaşılmadı: sayfa sessizce yeniden dinler, ses çalmaz
            return {'duydum': '', 'cevap': '', 'not': None, 'kapat': False, 'ses': None}
        return self._cevapla(metin, self.oturum.isle(metin, sesli=True))

    def yaziyi_isle(self, metin: str) -> dict:
        return self._cevapla(metin, self.oturum.isle(metin, sesli=False))

    # -- yaşam döngüsü ----------------------------------------------------------
    def baslat(self) -> bool:
        if self._sunucu is not None:
            return True
        try:
            sunucu = ThreadingHTTPServer(('127.0.0.1', self.port), _Isleyici)
        except OSError as e:
            print(f"[Canlı Konuş] Sunucu başlatılamadı (port {self.port}): {e}")
            return False
        sunucu.daemon_threads = True
        sunucu.ultron = self
        self.port = sunucu.server_address[1]
        self._sunucu = sunucu
        threading.Thread(target=sunucu.serve_forever, daemon=True, name="CanliKonus").start()
        print(f"[Canlı Konuş] http://127.0.0.1:{self.port} (token korumalı)")
        return True

    def durdur(self):
        if self._sunucu is not None:
            try:
                self._sunucu.shutdown()
                self._sunucu.server_close()
            except Exception:
                pass
            self._sunucu = None

    def calisiyor_mu(self) -> bool:
        return self._sunucu is not None

    def baglanti(self, taban: str) -> str:
        """Telefona gidecek adres. Token `#` parçasında: tarayıcı onu sunucuya,
        proxy'ye ya da loglara hiç göndermez."""
        return f"{taban.rstrip('/')}/#t={self.token}"


# ---------------------------------------------------------------------------
# UYGULAMA BAĞLANTISI — pencere hazırlar, Telegram /canli ister
# ---------------------------------------------------------------------------
_HAZIRLIK: dict = {}
_SUNUCU: Optional[CanliKonusSunucusu] = None
_SUNUCU_KILIDI = threading.Lock()


def hazirla(motor, ayarlar: Callable[[], dict], bildir: Callable = None) -> None:
    """Pencere açılışta çağırır. Sunucu BAŞLATILMAZ — ilk /canli isteğinde açılır.
    `ayarlar` fonksiyondur: ayarlar kaydedilince pencere config sözlüğünü
    DEĞİŞTİRİR, burada tutulan eski sözlük bayatlardı."""
    _HAZIRLIK.update(motor=motor, ayarlar=ayarlar, bildir=bildir)


def tailscale_adresi(calistir: Callable = subprocess.run) -> Optional[str]:
    """Bu bilgisayarın Tailscale HTTPS adresi ("https://pc.tailnet.ts.net").
    Tailscale yoksa / girişsizse None. Yalnız kendi DNS adını okur."""
    exe = shutil.which('tailscale')
    if not exe:
        aday = os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'),
                            'Tailscale', 'tailscale.exe')
        exe = aday if os.path.exists(aday) else None
    if not exe:
        return None
    try:
        cikti = calistir([exe, 'status', '--json'], capture_output=True, text=True,
                         timeout=4, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        dns = ((json.loads(cikti.stdout or '{}').get('Self') or {}).get('DNSName') or '').rstrip('.')
        return f"https://{dns}" if dns else None
    except Exception as e:
        print(f"[Canlı Konuş] Tailscale adresi okunamadı: {e}")
        return None


def _kurulum_metni(port: int) -> str:
    return ("🎙️ **Canlı Konuş** için telefonun bilgisayara Tailscale ile bağlanması gerekiyor:\n"
            "1. Bilgisayara ve telefona Tailscale kur, ikisinde de aynı hesapla giriş yap.\n"
            "2. Tailscale yönetim panelinde (DNS) **MagicDNS** ve **HTTPS Certificates**'ı aç.\n"
            f"3. Bilgisayarda bir kez çalıştır: `tailscale serve --bg {port}`\n"
            "Sonra burada tekrar /canli yaz.")


def baglanti_iste():
    """Telegram /canli → (metin, url | None). Gerekirse sunucuyu başlatır."""
    global _SUNUCU
    config = (_HAZIRLIK.get('ayarlar') or dict)() or {}
    if _HAZIRLIK.get('motor') is None:
        return "⚠️ Canlı Konuş hazır değil (Ultron penceresi açık olmalı).", None
    if config.get('canli_konus_acik', True) is False:
        return "🎙️ Canlı Konuş ayarlardan kapatılmış (`canli_konus_acik`).", None
    port = _istenen_port(config)

    taban = (config.get('canli_konus_adres') or '').strip() or tailscale_adresi()
    if not taban:
        return _kurulum_metni(port), None

    with _SUNUCU_KILIDI:
        if _SUNUCU is None:
            oturum = CanliOturum(_HAZIRLIK['motor'], bildir=_HAZIRLIK.get('bildir'))
            _SUNUCU = CanliKonusSunucusu(oturum, port=port, taban_adres=taban)
        _SUNUCU.taban_adres = taban
        if not _SUNUCU.baslat():
            return f"⚠️ Canlı Konuş sunucusu açılamadı ({port} numaralı kapı dolu olabilir).", None
        url = _SUNUCU.baglanti(taban)
    return ("🎙️ **Canlı Konuş hazır.** Düğmeye bas, açılan sayfada \"Konuşmaya başla\"ya dokun.\n"
            "_Bağlantı Ultron yeniden açılana kadar geçerli — kimseyle paylaşma. Sayfa açılmazsa "
            f"bilgisayarda bir kez `tailscale serve --bg {port}` çalıştır._"), url


def durdur() -> None:
    global _SUNUCU
    with _SUNUCU_KILIDI:
        if _SUNUCU is not None:
            _SUNUCU.durdur()
            _SUNUCU = None


def _istenen_port(config: dict) -> int:
    try:
        return int(config.get('canli_konus_port') or VARSAYILAN_PORT)
    except (TypeError, ValueError):
        return VARSAYILAN_PORT


def ayar_degisti(config: dict) -> bool:
    """Ayarlar kaydedilince pencere çağırır. Canlı Konuş KAPATILDIYSA ya da
    portu DEĞİŞTİYSE açık sunucu durur (telefondaki bağlantı geçersiz olur);
    sonraki /canli yeni ayarla açar. Durdurduysa True.

    Eskiden sunucu bir kez açılınca ayardan kapatmak onu durdurmuyordu: yeni
    /canli istekleri reddediliyor ama eski bağlantı Ultron kapanana dek çalışıyordu.
    """
    config = config or {}
    with _SUNUCU_KILIDI:
        sunucu = _SUNUCU
    if sunucu is None:
        return False
    if config.get('canli_konus_acik', True) is False or \
            _istenen_port(config) != sunucu.istenen_port:
        durdur()
        return True
    return False
