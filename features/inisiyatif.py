# -*- coding: utf-8 -*-
"""
ULTRON İNİSİYATİF MOTORU — Ultron kendi kendine bir iş TEKLİF eder, izin ister.

NEDEN VAR
    Kullanıcı isteği (2 Kas 2026): "kendi başına da bir şeyler yapmak
    isteyebilsin ama benden izin alması gereksin". Öneri motoru
    (`suggestions.py`) yalnızca sorulunca konuşuyordu; proaktif olaylar
    (`proactive_events.py`) yalnızca bildiriyordu ("2 saattir çalışıyorsun").
    Burada ikisi birleşir: Ultron bir durumu fark eder, ona uygun GERÇEK bir
    işi önerir ("10 dakikalık mola sayacı kurayım mı?") ve cevabı bekler.

EN ÖNEMLİ KURAL — EVET DEMEDEN HİÇBİR ŞEY YAPILMAZ
    Bu modül hiçbir şeyi yürütmez. Teklif `bekleyen`de durur; yalnız açık bir
    "evet" (buton ya da `cevap_coz`un tanıdığı kısa cevap) onu yürütücüye
    verir. Yürütme de normal motor yolundan geçer, yani riskli bir komut yine
    güvenlik onayı ister. Başka bir mesaj gelirse teklif sessizce düşer:
    "evet ama önce müziği aç" teklifi onaylamaz.

DIRDIR OLMAMASI İÇİN KAPI (kullanıcının seçtiği "daha aktif" ayarı)
    • Günde en çok GUNLUK_AZAMI teklif, iki teklif arası en az ARALIK_SN.
    • 23:00–08:00 sessiz: telefona hiç gitmez; masaüstünde yalnız kullanıcı
      bilgisayarın başındaysa.
    • Reddedilen teklif bir daha gelmez. Aynı türden bir teklif reddedilirse o
      tür o gün susar; 7 günde 3 ret → tür 7 gün susar.
    • Cevapsız teklif GECERLILIK_SN sonra düşer ve aynı gün tekrar sorulmaz.
    • Aynı anda tek teklif: soru üstüne soru yığılmaz.

KANAL
    Kullanıcı son AKTIF_ESIGI_SN içinde klavye/fareye dokunduysa masaüstü
    (Evet/Hayır kartı), değilse Telegram (inline düğmeler).

SOHBETTEN DOĞAN TEKLİF
    Sohbet modeli bir işi önerdiğinde cevabın sonuna `[ÖNERİ: komut]` yazar
    (`sohbet.oneri_ayikla`). O komut da buraya `sohbet_teklifi` ile bekleyen
    teklif olarak girer; kullanıcının "olur"u onu yürütür. Kapıya takılmaz —
    teklifi kullanıcının kendi açtığı sohbet doğurdu.

AKIŞI KIRMAZ: her public fonksiyon kendi hatasını yutar.
"""

import json
import os
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from core.paths import veri_dizini

_DOSYA_ADI = "inisiyatif.json"

GUNLUK_AZAMI = 8
ARALIK_SN = 30 * 60
SESSIZ_BAS, SESSIZ_BIT = 23, 8          # 23:00–08:00
AKTIF_ESIGI_SN = 5 * 60
GECERLILIK_SN = 10 * 60
TUR_RED_ESIGI = 3
TUR_SUSTURMA_GUN = 7

# Takvim teklifi: etkinlik bu aralıkta başlıyorsa "10 dk önce hatırlatayım mı?"
# Alt sınır, var olan 15 dk "yaklaşan etkinlik" bildirimiyle çakışmasın diye.
TAKVIM_EN_AZ_DK, TAKVIM_EN_COK_DK = 25, 60
TAKVIM_ONCE_DK = 10

_KILIT = threading.Lock()
_BEKLEYEN: Dict[str, dict] = {}         # kanal ('masaustu'|'telegram') -> teklif


# ---------------------------------------------------------------------------
# KALICI DURUM
# ---------------------------------------------------------------------------
def _dosya_yolu() -> str:
    """Testler bu fonksiyonu yamalar — modül sabiti KULLANMA."""
    return os.path.join(veri_dizini(), _DOSYA_ADI)


def _bos_durum() -> dict:
    return {'red': {}, 'tur_red': {}, 'gun': '', 'sayi': 0, 'sorulan': [], 'son': 0.0,
            'kabul': 0}


def _durum_yukle() -> dict:
    try:
        yol = _dosya_yolu()
        if not os.path.exists(yol):
            return _bos_durum()
        with open(yol, 'r', encoding='utf-8') as f:
            veri = json.load(f)
        if not isinstance(veri, dict):
            return _bos_durum()
        for k, v in _bos_durum().items():
            veri.setdefault(k, v)
        return veri
    except Exception as e:
        print(f"[ULTRON Inisiyatif] Durum okunamadi: {e}")
        return _bos_durum()


def _durum_kaydet(veri: dict) -> None:
    try:
        with open(_dosya_yolu(), 'w', encoding='utf-8') as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[ULTRON Inisiyatif] Durum yazilamadi: {e}")


def _gune_hazirla(veri: dict, simdi: datetime) -> dict:
    """Gün değiştiyse günlük sayaç ve 'bugün soruldu' listesi sıfırlanır."""
    bugun = simdi.strftime('%Y-%m-%d')
    if veri.get('gun') != bugun:
        veri.update(gun=bugun, sayi=0, sorulan=[])
    return veri


# ---------------------------------------------------------------------------
# TEKLİF ÜRETİCİLERİ — saf fonksiyonlar, girdileri dışarıdan alır
# ---------------------------------------------------------------------------
def _teklif(kimlik, tur, metin, komut=None, **ek) -> dict:
    t = {'kimlik': kimlik, 'tur': tur, 'metin': metin, 'komut': komut}
    t.update(ek)
    return t


def mola_teklifi(simdi: datetime) -> dict:
    return _teklif(
        f"mola:{simdi:%Y-%m-%d}:{simdi:%H}", 'mola',
        "2 saattir ara vermeden çalışıyorsun. 10 dakikalık bir mola sayacı kurayım mı? "
        "Bitince haber veririm.",
        "10 dakika sonra mola bitti hatırlat")


def gece_teklifi(simdi: datetime) -> Optional[dict]:
    """00:30–04:00 arası hâlâ bilgisayar başındaysa. Gün, akşamın günüdür:
    00:40'taki teklif bir önceki gecenin teklifidir."""
    if not ((simdi.hour == 0 and simdi.minute >= 30) or 1 <= simdi.hour < 4):
        return None
    aksam = (simdi - timedelta(hours=8)).strftime('%Y-%m-%d')
    return _teklif(
        f"gece:{aksam}", 'gece',
        f"Saat {simdi:%H:%M} oldu, hâlâ ayaktasın. 15 dakika sonra "
        "\"yatma vakti\" diye hatırlatayım mı?",
        "15 dakika sonra yatma vakti hatırlat")


# Hatırlatma ayrıştırıcısı başlıktaki bu kelimeleri ZAMAN sanar: "akşam yemeği"
# başlığı 09:50'yi 21:50'ye çevirirdi (reminders: h < 12 ve 'akşam' → +12).
_ZAMAN_KELIMELERI = re.compile(
    r"\d+|\b(akşam\w*|gece\w*|öğleden|sabah\w*|yarın|bugün|saat|dakika|hafta\w*|gün)\b", re.I)


def _komut_basligi(baslik: str) -> str:
    sade = _ZAMAN_KELIMELERI.sub(" ", baslik or "")
    sade = re.sub(r"[\[\]'’\"]", " ", sade)
    return " ".join(sade.split())[:60] or "etkinlik"


def takvim_teklifleri(etkinlikler: List[dict], simdi: datetime) -> List[dict]:
    sonuc = []
    for etk in etkinlikler or []:
        try:
            bas = datetime.strptime(etk['baslangic'], '%Y-%m-%d %H:%M:%S')
        except Exception:
            continue
        kalan_dk = (bas - simdi).total_seconds() / 60
        if not (TAKVIM_EN_AZ_DK <= kalan_dk <= TAKVIM_EN_COK_DK):
            continue
        baslik = (etk.get('baslik') or 'Etkinlik').strip()
        hatir = bas - timedelta(minutes=TAKVIM_ONCE_DK)
        sonuc.append(_teklif(
            f"takvim:{etk.get('id')}:{etk['baslangic']}", 'takvim',
            f"\"{baslik}\" saat {bas:%H:%M}'de başlıyor. {TAKVIM_ONCE_DK} dakika önce, "
            f"{hatir:%H:%M}'de hatırlatayım mı?",
            f"{hatir:%H:%M}'de {_komut_basligi(baslik)} hatırlat"))
    return sonuc


def oneri_teklifi(oneri: Optional[dict]) -> Optional[dict]:
    """Alışkanlık önerisi (`suggestions.oneriler`) — kabul edilince
    `suggestions.kimlikle_kabul_et` kurar; motor yolundan geçmez."""
    if not oneri:
        return None
    return _teklif(
        f"oneri:{oneri['id']}", 'oneri',
        f"{oneri['baslik']} ({oneri['gerekce']})",
        None, oneri_id=oneri['id'])


# ---------------------------------------------------------------------------
# KAPI
# ---------------------------------------------------------------------------
def _sessiz_saat(simdi: datetime) -> bool:
    return simdi.hour >= SESSIZ_BAS or simdi.hour < SESSIZ_BIT


def _tur_susturuldu(veri: dict, tur: str, simdi: datetime) -> bool:
    """Bugün reddedildiyse o gün; 7 günde 3 kez reddedildiyse 7 gün susar."""
    tarihler = []
    for t in veri.get('tur_red', {}).get(tur, []):
        try:
            tarihler.append(datetime.strptime(t, '%Y-%m-%d %H:%M'))
        except Exception:
            pass
    if any(t.date() == simdi.date() for t in tarihler):
        return True
    sinir = simdi - timedelta(days=TUR_SUSTURMA_GUN)
    return sum(1 for t in tarihler if t >= sinir) >= TUR_RED_ESIGI


def kanal_sec(teklif: dict, veri: dict, simdi: datetime, aktif: bool,
              telegram_var: bool) -> Optional[str]:
    """Teklif şimdi sorulabilir mi, sorulursa nereye? Sorulamazsa None.

    `veri` gün için hazırlanmış kalıcı durumdur (`_gune_hazirla`)."""
    if teklif['kimlik'] in veri.get('red', {}):
        return None
    if teklif['kimlik'] in veri.get('sorulan', []):
        return None
    if _tur_susturuldu(veri, teklif['tur'], simdi):
        return None
    if veri.get('sayi', 0) >= GUNLUK_AZAMI:
        return None
    # Takvim zamana bağlı: 30 dk aralık beklenirse hatırlatma anı kaçar
    if teklif['tur'] != 'takvim' and time.time() - float(veri.get('son') or 0) < ARALIK_SN:
        return None
    if aktif:
        return 'masaustu'
    # Mola ve gece "şu an başındasın" demektir — telefona gitmesi anlamsız
    if teklif['tur'] in ('mola', 'gece') or _sessiz_saat(simdi) or not telegram_var:
        return None
    return 'telegram'


# ---------------------------------------------------------------------------
# DIŞ VERİ (otonom döngüden)
# ---------------------------------------------------------------------------
def _db():
    conn = sqlite3.connect(os.path.join(veri_dizini(), "bilgiler.db"), timeout=5)
    return conn


def _ilk_oneri() -> Optional[dict]:
    conn = None
    try:
        from features import suggestions
        conn = _db()
        liste = suggestions.oneriler(db_cursor=conn.cursor())
        return liste[0] if liste else None
    except Exception as e:
        print(f"[ULTRON Inisiyatif] Oneri okunamadi: {e}")
        return None
    finally:
        if conn is not None:
            conn.close()


def adaylar(simdi: datetime, aktif: bool, mola_gerekli: bool,
            etkinlikler: List[dict], oneri: Optional[dict]) -> List[dict]:
    """Öncelik sırasıyla: zamana bağlı olan önce."""
    sonuc = takvim_teklifleri(etkinlikler, simdi)
    if aktif and mola_gerekli:
        sonuc.append(mola_teklifi(simdi))
    if aktif:
        g = gece_teklifi(simdi)
        if g:
            sonuc.append(g)
    # Alışkanlık önerisi gündüz: gece yarısı "her sabah brifing kurayım mı" sorulmaz
    if not _sessiz_saat(simdi):
        o = oneri_teklifi(oneri)
        if o:
            sonuc.append(o)
    return sonuc


def siradaki(simdi: Optional[datetime] = None, bosta_sn: Optional[float] = None,
             telegram_var: bool = False, mola_gerekli: bool = False,
             etkinlikler: Optional[List[dict]] = None, oneri=...) -> Optional[dict]:
    """Otonom döngü çağırır. Sorulacak bir teklif varsa onu BEKLEYEN yapar ve
    `kanal` alanıyla döner; yoksa None. Hiçbir şey yürütmez.

    `etkinlikler` / `oneri` verilmezse kendisi okur (testler verir)."""
    try:
        simdi = simdi or datetime.now()
        aktif = bosta_sn is not None and bosta_sn < AKTIF_ESIGI_SN
        with _KILIT:
            _suresi_dolanlari_at()
            if _BEKLEYEN:
                return None                       # soru üstüne soru yok
        veri = _gune_hazirla(_durum_yukle(), simdi)
        if veri.get('sayi', 0) >= GUNLUK_AZAMI:
            return None
        if etkinlikler is None:
            from features.proactive_events import takvim_yaklasan_etkinlikler
            etkinlikler = takvim_yaklasan_etkinlikler(TAKVIM_EN_COK_DK)
        if oneri is ...:
            # Öneri motoru öğrenme arşivini tarar — kapı zaten kapalıyken
            # (30 dk dolmadı / gece) her 30 sn'de bunu ödemeye gerek yok.
            bekleme_bitti = time.time() - float(veri.get('son') or 0) >= ARALIK_SN
            oneri = _ilk_oneri() if bekleme_bitti and not _sessiz_saat(simdi) else None

        for teklif in adaylar(simdi, aktif, mola_gerekli, etkinlikler, oneri):
            kanal = kanal_sec(teklif, veri, simdi, aktif, telegram_var)
            if not kanal:
                continue
            veri['sayi'] = veri.get('sayi', 0) + 1
            veri['sorulan'] = list(veri.get('sorulan', [])) + [teklif['kimlik']]
            veri['son'] = time.time()
            _durum_kaydet(veri)
            teklif = dict(teklif, kanal=kanal, kisa=_kisa_kimlik(teklif['kimlik']),
                          bitis=time.time() + GECERLILIK_SN)
            with _KILIT:
                _BEKLEYEN[kanal] = teklif
            return teklif
        return None
    except Exception as e:
        print(f"[ULTRON Inisiyatif] Teklif uretilemedi: {e}")
        return None


def _kisa_kimlik(kimlik: str) -> str:
    """Telegram callback_data 64 bayt sınırlı — kısa, kararlı bir özet."""
    import hashlib
    return hashlib.sha1(kimlik.encode('utf-8')).hexdigest()[:10]


# ---------------------------------------------------------------------------
# BEKLEYEN TEKLİF VE CEVAP
# ---------------------------------------------------------------------------
def _suresi_dolanlari_at() -> None:
    """_KILIT altında çağrılır."""
    simdi = time.time()
    for k in [k for k, t in _BEKLEYEN.items() if t.get('bitis', 0) < simdi]:
        _BEKLEYEN.pop(k, None)


def bekleyen(kanal: str) -> Optional[dict]:
    with _KILIT:
        _suresi_dolanlari_at()
        return _BEKLEYEN.get(kanal)


def _al(kanal: str, kisa: Optional[str]) -> Optional[dict]:
    with _KILIT:
        _suresi_dolanlari_at()
        t = _BEKLEYEN.get(kanal)
        if not t or (kisa is not None and t.get('kisa') != kisa):
            return None
        return _BEKLEYEN.pop(kanal)


def birak(kanal: str) -> None:
    """Kullanıcı başka bir şey yazdı: teklif sessizce düşer (ret SAYILMAZ)."""
    with _KILIT:
        _BEKLEYEN.pop(kanal, None)


def kabul(kanal: str, kisa: Optional[str] = None) -> Optional[dict]:
    """Bekleyen teklifi alır ve döner — YÜRÜTMEZ, yürütmek çağıranın işi."""
    t = _al(kanal, kisa)
    if t and t['tur'] != 'sohbet':
        veri = _durum_yukle()
        veri['kabul'] = int(veri.get('kabul') or 0) + 1
        _durum_kaydet(veri)
    return t


def reddet(kanal: str, kisa: Optional[str] = None) -> Optional[dict]:
    """Teklif bir daha gelmez; tür o gün susar. Alışkanlık önerisiyse öneri
    motoruna da 'red' yazılır — iki yerde iki ayrı karar olmasın."""
    t = _al(kanal, kisa)
    if not t or t['tur'] == 'sohbet':
        return t
    simdi = datetime.now()
    veri = _durum_yukle()
    veri['red'][t['kimlik']] = simdi.strftime('%Y-%m-%d %H:%M')
    veri['tur_red'].setdefault(t['tur'], []).append(simdi.strftime('%Y-%m-%d %H:%M'))
    veri['tur_red'][t['tur']] = veri['tur_red'][t['tur']][-10:]
    _durum_kaydet(veri)
    if t.get('oneri_id'):
        try:
            from features import suggestions
            suggestions._karar_yaz(t['oneri_id'], 'red')
        except Exception as e:
            print(f"[ULTRON Inisiyatif] Oneri reddi yazilamadi: {e}")
    return t


def ertele(kanal: str, kisa: Optional[str] = None) -> Optional[dict]:
    """"Şimdi değil": düşer ama ret sayılmaz (aynı gün yine de sorulmaz)."""
    return _al(kanal, kisa)


def teklif_komutu_gecerli(komut: str) -> bool:
    """Sohbet etiketinden gelen komut yalnız AYRIŞTIRILABİLEN bir hatırlatma ya
    da sayaçsa kabul edilir.

    2 Kas sınavında 4B model etiketi her şeye yazdı: "6:00 sabah hafızamı aç",
    "Melis'in sevdiği bir yazarın kitabı önerilir", "her toplantıdan 15 dakika
    önce hatırlat" (ayrıştırıcı bunu "15 dakika SONRA" kurardı). Kullanıcı
    "olur" dediğinde motora anlamsız ya da başka anlama gelen bir cümle
    gitmesin; etiket geçersizse teklif hiç bekletilmez."""
    k = (komut or "").lower()
    if not (3 <= len(k) <= 160):
        return False
    # Tekrarlı ("her gün") ve "X'ten önce" göreli anlamı ayrıştırıcıda yok
    if re.search(r"\bher\b|\bönce\b", k):
        return False
    try:
        from features.quick_tools import sayac_niyeti_algila
        from features.reminders import hatirlatma_algila
        if 'hatırlat' in k:
            h = hatirlatma_algila(komut)
            return bool(h and h.get('tip') == 'hatirlatma' and h.get('metin') != 'belirtilmedi')
        # "1 saat sonra hafızanı kontrol et" de sayaç ayrıştırıcısına uyuyor —
        # sayaç teklifi açıkça sayaç demeli
        return bool(re.search(r"sayaç|zamanlayıcı", k) and sayac_niyeti_algila(komut))
    except Exception:
        return False


# Görünür cevapta kullanıcıya SORULMUŞ bir teklif: "kurayım mı?", "hatırlatayım mı?"
_TEKLIF_SORUSU = re.compile(r"[^.!?\n]*\b\w+(?:ayım|eyim)\s+mı\s*\?", re.I)
def _zamanlar(metin: str) -> set:
    """Saat ve süre ifadeleri, karşılaştırılabilir biçimde: "06:30" → "6:30",
    "30 dk" → "30 dakika"."""
    t = (metin or "").lower()
    sonuc = {f"{int(h)}:{m}" for h, m in re.findall(r"\b(\d{1,2})[:.](\d{2})\b", t)}
    for n, birim in re.findall(r"\b(\d+)\s*(dakika|dk|saat|gün|hafta)", t):
        sonuc.add(f"{int(n)} {'dakika' if birim == 'dk' else birim}")
    return sonuc


def etiket_kabul_edilir(metin: str, komut: str) -> bool:
    """Sohbet etiketi yalnız (1) görünür cevapta bir teklif SORUSU varsa,
    (2) komut ayrıştırılabiliyorsa, (3) soruda bir saat/süre geçiyorsa komut
    da aynısını taşıyorsa bekletilir.

    2 Kas sınavı: model soru sormadan etiket yazdı ("müzik dinle, kitap oku"
    tavsiyesinin altına) — kullanıcının sıradan "tamam"ı hatırlatma kurardı.
    Bir kez de "06:30'da uyanma kurayım mı?" sorusuna "30 dakika sonra"
    komutu yazdı — "olur" gece 00:10'a kurardı."""
    if not teklif_komutu_gecerli(komut):
        return False
    sorular = _TEKLIF_SORUSU.findall(metin or "")
    if not sorular:
        return False
    soru_zamani = _zamanlar(sorular[-1])
    return not soru_zamani or bool(soru_zamani & _zamanlar(komut))


def sohbet_teklifi(kanal: str, komut: str, metin: str = "") -> Optional[dict]:
    """Sohbet modelinin `[ÖNERİ: …]` etiketiyle yaptığı teklif. `metin`
    kullanıcının GÖRDÜĞÜ cevaptır; etiket onunla tutarlı değilse None
    (bkz. `etiket_kabul_edilir`)."""
    komut = " ".join((komut or "").split())
    if not etiket_kabul_edilir(metin, komut):
        return None
    t = _teklif(f"sohbet:{komut}", 'sohbet', metin or komut, komut,
                kanal=kanal, kisa=_kisa_kimlik(f"sohbet:{komut}:{time.time()}"),
                bitis=time.time() + GECERLILIK_SN)
    with _KILIT:
        _BEKLEYEN[kanal] = t
    return t


def teklif_notu(teklif: dict) -> str:
    """Cevabın altına: kullanıcı "olur" derse TAM OLARAK ne çalışacak."""
    return f"\n\n_(Evet dersen kurulacak: {teklif['komut']})_"


def oneriyi_uygula(teklif: dict) -> str:
    """Kabul edilen alışkanlık önerisini kurar (zamanlanmış görev / kısayol)."""
    conn = None
    try:
        from features import suggestions
        conn = _db()
        return suggestions.kimlikle_kabul_et(teklif['oneri_id'], conn.cursor(), conn)
    except Exception as e:
        return f"⚠️ Öneri uygulanamadı: {e}"
    finally:
        if conn is not None:
            conn.close()


# Kısa cevaplar. Kural SIKI: yalnız cümlenin TAMAMI bu ifadelerden biriyse
# geçerli. "evet ama önce müziği aç" None döner → teklif düşer, cümle normal
# komut olarak işlenir.
_EVET = {
    'evet', 'olur', 'tamam', 'kur', 'aç', 'ac', 'yap', 'hatırlat', 'hatirlat', 'peki',
    'tabii', 'tabi', 'ok', 'okay', 'lütfen', 'lutfen', 'hadi', 'hadi bakalım', 'süper',
    'evet lütfen', 'evet kur', 'olur kur', 'tamam kur', 'evet hatırlat', 'olur hatırlat',
    'tamam hatırlat', 'evet aç', 'olur aç', 'tamam aç', 'kurabilirsin', 'kur lütfen',
    'evet olur', 'olur tamam', 'tamam olur', 'iyi olur', 'evet iyi olur', 'çok iyi olur',
    'evet yap', 'yap lütfen', 'olsun', 'evet kurabilirsin',
}
_HAYIR = {
    'hayır', 'hayir', 'yok', 'gerek yok', 'hayır gerek yok', 'istemiyorum', 'istemem',
    'hayır istemiyorum', 'hayır teşekkürler', 'yok teşekkürler', 'yok sağol', 'sağol',
    'sağ ol', 'kalsın', 'yok kalsın', 'vazgeç', 'iptal', 'boşver', 'boş ver', 'reddet',
    'hayır sağol', 'hayır kalsın', 'gerek yok sağol', 'yok gerek yok',
}
_SONRA = {'şimdi değil', 'simdi degil', 'sonra', 'daha sonra', 'sonra bakarız', 'belki sonra'}


def _sade(metin: str) -> str:
    metin = (metin or '').replace('İ', 'i').replace('I', 'ı').lower()
    return ' '.join(re.sub(r'[^\wçğıöşü\s]', ' ', metin).split())


def cevap_coz(metin: str) -> Optional[str]:
    """'evet' | 'hayir' | 'sonra' | None (teklifle ilgisiz bir cümle)."""
    s = _sade(metin)
    if s in _EVET:
        return 'evet'
    if s in _HAYIR:
        return 'hayir'
    if s in _SONRA:
        return 'sonra'
    return None


def durum() -> dict:
    """İstatistik için sayılar."""
    veri = _durum_yukle()
    return {'bugun': veri.get('sayi', 0) if veri.get('gun') == datetime.now().strftime('%Y-%m-%d') else 0,
            'kabul': int(veri.get('kabul') or 0), 'red': len(veri.get('red') or {})}


def _durumu_sifirla() -> None:
    """Yalnızca testler için — bellekteki bekleyenleri temizler."""
    with _KILIT:
        _BEKLEYEN.clear()
