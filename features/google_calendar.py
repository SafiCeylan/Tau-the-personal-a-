# -*- coding: utf-8 -*-
"""
ULTRON — GOOGLE TAKVİM (iki yönlü)

ICS aboneliği tek yönlüdür: Google'daki etkinlikleri OKUR, oraya YAZAMAZ.
Bu modül Google Calendar API ile iki yönü de açar:

  • YAZ   "yarın 15:00 toplantı ekle" → etkinlik Google Takvim'e gider
  • OKU   brifing ve "bugün ne var" Google'daki GERÇEK etkinlikleri gösterir
  • SİL   "takvimden 3'ü sil" → Google'dan da silinir

NEDEN KÜTÜPHANESİZ (google-api-python-client YOK):
    Projenin çizgisi (telegram_bridge saf `requests` ile long-polling yapıyor).
    google-api-python-client exe'ye onlarca MB keşif belgesi ekler; burada
    gereken dört REST çağrısı (token yenile, ekle, listele, sil) için gereksiz.

KİMLİK DOĞRULAMA — OAuth "masaüstü uygulaması" akışı (loopback + PKCE):
    1. Kullanıcı Google Cloud Console'da bir OAuth istemcisi (tür: Masaüstü
       uygulaması) oluşturur ve JSON'unu
       `%APPDATA%\\ULTRON\\google_client_secret.json` olarak kaydeder.
    2. "google takvimi bağla" → tarayıcı açılır, kullanıcı izin verir,
       Google 127.0.0.1'deki geçici sunucuya kodu yollar.
    3. Kod token'a çevrilir; yenileme token'ı `google_token.json`'a yazılır.
    Bundan sonra uygulama kendi kendine yeniler, kullanıcı bir daha görmez.

⚠️ TOKEN SIRDIR: `google_token.json` takvime yazma yetkisi taşır. Veri
dizininde (%APPDATA%) durur; dosya indeksine girmez, repoya girmez.

⚠️ SESSİZ OLAMAZ: Google'a yazılamadığında etkinlik yerel takvime kaydedilir
AMA kullanıcıya bunu açıkça söyleyen `calendar_tools`'tur. Bu modül hata
fırlatır, asla "oldu" diye yutmaz.
"""

import base64
import hashlib
import json
import os
import secrets
import time
import webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlencode, urlparse, parse_qs, quote

try:
    import requests
except ImportError:
    requests = None

from core.paths import veri_yolu

KAYNAK_GOOGLE = 'google'

KAPSAM = 'https://www.googleapis.com/auth/calendar.events'
YETKI_ADRESI = 'https://accounts.google.com/o/oauth2/v2/auth'
TOKEN_ADRESI = 'https://oauth2.googleapis.com/token'
IPTAL_ADRESI = 'https://oauth2.googleapis.com/revoke'
API_KOKU = 'https://www.googleapis.com/calendar/v3'

ISTEMCI_DOSYASI = 'google_client_secret.json'
TOKEN_DOSYASI = 'google_token.json'

ZAMAN_ASIMI_SN = 15          # tek API çağrısı
BAGLANTI_BEKLEME_SN = 180    # kullanıcının tarayıcıda izin vermesi için


class GoogleTakvimHatasi(Exception):
    """Kullanıcıya gösterilebilir, Türkçe açıklamalı hata."""


# ---------------------------------------------------------------------------
# DOSYALAR / AYAR
# ---------------------------------------------------------------------------
def _istemci_yolu() -> str:
    return veri_yolu(ISTEMCI_DOSYASI)


def _token_yolu() -> str:
    return veri_yolu(TOKEN_DOSYASI)


def _config() -> dict:
    try:
        with open(veri_yolu('config.json'), 'r', encoding='utf-8') as f:
            return json.load(f) or {}
    except Exception:
        return {}


def takvim_kimligi() -> str:
    """Yazılacak takvim. Varsayılan 'primary' = hesabın ana takvimi."""
    return str(_config().get('google_takvim_id') or 'primary').strip() or 'primary'


def istemci_bilgisi():
    """
    Google Cloud'dan indirilen OAuth istemci JSON'unu okur.

    Google iki biçim verir: {"installed": {...}} (masaüstü) ve {"web": {...}}.
    Masaüstü biçimi beklenir; web istemcisi loopback adresini kabul etmez.
    """
    try:
        with open(_istemci_yolu(), 'r', encoding='utf-8') as f:
            veri = json.load(f) or {}
    except (OSError, ValueError):
        return None
    bilgi = veri.get('installed') or veri.get('web') or veri
    if not bilgi.get('client_id'):
        return None
    return bilgi


def _token_oku():
    try:
        with open(_token_yolu(), 'r', encoding='utf-8') as f:
            return json.load(f) or None
    except (OSError, ValueError):
        return None


def _token_yaz(token: dict) -> None:
    yol = _token_yolu()
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    gecici = yol + '.tmp'
    with open(gecici, 'w', encoding='utf-8') as f:
        json.dump(token, f, ensure_ascii=False, indent=2)
    os.replace(gecici, yol)   # yarım yazılmış token dosyası kalmasın


def kurulum_var_mi() -> bool:
    """OAuth istemci dosyası yerinde mi (bağlanmaya hazır mı)?"""
    return istemci_bilgisi() is not None


def bagli_mi() -> bool:
    """İstemci + yenileme token'ı var mı? (Ağa ÇIKMAZ — her mesajda sorulur.)"""
    if not kurulum_var_mi():
        return False
    token = _token_oku()
    return bool(token and token.get('refresh_token'))


# ---------------------------------------------------------------------------
# TOKEN
# ---------------------------------------------------------------------------
def _istek_gerekli():
    if requests is None:
        raise GoogleTakvimHatasi("`requests` kurulu değil.")


def _erisim_tokeni() -> str:
    """Geçerli erişim token'ı. Süresi dolmuşsa yenileme token'ıyla tazeler."""
    _istek_gerekli()
    istemci = istemci_bilgisi()
    token = _token_oku()
    if not istemci or not token or not token.get('refresh_token'):
        raise GoogleTakvimHatasi("Google Takvim bağlı değil.")

    # 60 sn pay: istek yoldayken token'ın ölmesin
    if token.get('access_token') and token.get('bitis', 0) > time.time() + 60:
        return token['access_token']

    cevap = requests.post(TOKEN_ADRESI, data={
        'client_id': istemci['client_id'],
        'client_secret': istemci.get('client_secret', ''),
        'refresh_token': token['refresh_token'],
        'grant_type': 'refresh_token',
    }, timeout=ZAMAN_ASIMI_SN)
    if cevap.status_code in (400, 401):
        # invalid_grant: kullanıcı erişimi Google hesabından kaldırmış ya da
        # token 7 gün sınırına takılmış (uygulama "Test" modundaysa).
        raise GoogleTakvimHatasi(
            "Google bağlantısının süresi dolmuş ya da iptal edilmiş. "
            "Yeniden bağlan: `google takvimi bağla`")
    cevap.raise_for_status()
    veri = cevap.json()
    token['access_token'] = veri['access_token']
    token['bitis'] = time.time() + int(veri.get('expires_in', 3600))
    if veri.get('refresh_token'):   # Google bazen yenisini verir
        token['refresh_token'] = veri['refresh_token']
    _token_yaz(token)
    return token['access_token']


def _api(yontem: str, yol: str, **kwargs):
    """Calendar API çağrısı. 2xx dışını Türkçe hataya çevirir."""
    _istek_gerekli()
    basliklar = {'Authorization': f'Bearer {_erisim_tokeni()}'}
    try:
        cevap = requests.request(yontem, API_KOKU + yol, headers=basliklar,
                                 timeout=ZAMAN_ASIMI_SN, **kwargs)
    except requests.RequestException as e:
        raise GoogleTakvimHatasi(f"Google'a ulaşılamadı ({type(e).__name__}).")
    if cevap.status_code == 404:
        raise GoogleTakvimHatasi("Google'da bulunamadı (takvim ya da etkinlik yok).")
    if cevap.status_code == 403:
        raise GoogleTakvimHatasi(
            "Google izin vermedi (403). Google Cloud'da **Google Calendar API** "
            "etkin mi?")
    if cevap.status_code >= 400:
        raise GoogleTakvimHatasi(f"Google hata döndü ({cevap.status_code}).")
    if cevap.status_code == 204 or not cevap.content:
        return {}
    return cevap.json()


# ---------------------------------------------------------------------------
# BAĞLANMA (OAuth loopback + PKCE)
# ---------------------------------------------------------------------------
class _KodYakalayici(BaseHTTPRequestHandler):
    sonuc = None   # sunucu örneğine bağlanır

    def do_GET(self):
        sorgu = parse_qs(urlparse(self.path).query)
        self.server.sonuc = {k: v[0] for k, v in sorgu.items()}
        basarili = 'code' in self.server.sonuc
        govde = ("<h2>ULTRON: Google Takvim bağlandı ✅</h2><p>Bu sekmeyi kapatabilirsin.</p>"
                 if basarili else
                 "<h2>ULTRON: bağlantı tamamlanmadı ❌</h2><p>Ultron'a dönüp tekrar dene.</p>")
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(govde.encode('utf-8'))

    def log_message(self, *_):   # konsolu kirletme
        pass


def baglan(tarayici_ac=webbrowser.open, bekleme_sn: int = BAGLANTI_BEKLEME_SN) -> str:
    """
    Tarayıcıda Google izin ekranını açar, dönen kodu token'a çevirir.

    Bloklar (en fazla `bekleme_sn`) — UI thread'inden ÇAĞRILMAZ; motor zaten
    arka plan thread'inde çalışıyor.
    """
    _istek_gerekli()
    istemci = istemci_bilgisi()
    if not istemci:
        raise GoogleTakvimHatasi("OAuth istemci dosyası yok.")

    dogrulayici = secrets.token_urlsafe(64)
    meydan = base64.urlsafe_b64encode(
        hashlib.sha256(dogrulayici.encode('ascii')).digest()).rstrip(b'=').decode('ascii')
    durum = secrets.token_urlsafe(16)

    sunucu = HTTPServer(('127.0.0.1', 0), _KodYakalayici)
    sunucu.sonuc = None
    sunucu.timeout = 1
    donus = f"http://127.0.0.1:{sunucu.server_address[1]}"

    adres = YETKI_ADRESI + '?' + urlencode({
        'client_id': istemci['client_id'],
        'redirect_uri': donus,
        'response_type': 'code',
        'scope': KAPSAM,
        'code_challenge': meydan,
        'code_challenge_method': 'S256',
        'state': durum,
        # offline + consent: yenileme token'ı ancak böyle garanti gelir
        'access_type': 'offline',
        'prompt': 'consent',
    }, quote_via=quote)

    try:
        tarayici_ac(adres)
        son = time.time() + bekleme_sn
        while sunucu.sonuc is None and time.time() < son:
            sunucu.handle_request()
    finally:
        sunucu.server_close()

    sonuc = sunucu.sonuc
    if sonuc is None:
        raise GoogleTakvimHatasi("Tarayıcıda izin verilmedi (süre doldu).")
    if sonuc.get('state') != durum:
        # Başka bir sayfanın gönderdiği kod — kabul etme
        raise GoogleTakvimHatasi("Güvenlik kontrolü tutmadı (state). Tekrar dene.")
    if 'code' not in sonuc:
        raise GoogleTakvimHatasi(f"Google izni reddetti ({sonuc.get('error', 'bilinmiyor')}).")

    cevap = requests.post(TOKEN_ADRESI, data={
        'client_id': istemci['client_id'],
        'client_secret': istemci.get('client_secret', ''),
        'code': sonuc['code'],
        'code_verifier': dogrulayici,
        'grant_type': 'authorization_code',
        'redirect_uri': donus,
    }, timeout=ZAMAN_ASIMI_SN)
    if cevap.status_code >= 400:
        raise GoogleTakvimHatasi(f"Kod token'a çevrilemedi ({cevap.status_code}).")
    veri = cevap.json()
    if not veri.get('refresh_token'):
        raise GoogleTakvimHatasi("Google yenileme token'ı vermedi. Tekrar dene.")
    _token_yaz({
        'refresh_token': veri['refresh_token'],
        'access_token': veri.get('access_token'),
        'bitis': time.time() + int(veri.get('expires_in', 3600)),
        'baglanma': datetime.now().isoformat(timespec='seconds'),
    })
    return "✅ Google Takvim bağlandı."


def baglantiyi_kes() -> str:
    """Token'ı Google'da iptal eder (ulaşılamazsa yine de yerelden siler)."""
    token = _token_oku()
    if not token:
        return "Google Takvim zaten bağlı değil."
    if requests is not None and token.get('refresh_token'):
        try:
            requests.post(IPTAL_ADRESI, data={'token': token['refresh_token']},
                          timeout=ZAMAN_ASIMI_SN)
        except Exception:
            pass
    try:
        os.remove(_token_yolu())
    except OSError:
        pass
    return "🔌 Google Takvim bağlantısı kesildi."


# ---------------------------------------------------------------------------
# ZAMAN DÖNÜŞÜMÜ
# ---------------------------------------------------------------------------
def _rfc3339(dt: datetime) -> str:
    """Saf (naive) yerel saat → saat dilimi ofsetli RFC3339 (Google şart koşar)."""
    if dt.tzinfo is None:
        dt = dt.astimezone()   # naive = yerel saat kabul edilir
    return dt.isoformat(timespec='seconds')


def _yerel_saf(deger: str) -> datetime:
    """Google'ın ofsetli zamanını uygulamanın kullandığı saf yerel saate çevirir."""
    if deger.endswith('Z'):
        deger = deger[:-1] + '+00:00'
    dt = datetime.fromisoformat(deger)
    if dt.tzinfo is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def _zaman_alani(alan: dict):
    """Google start/end → (datetime, tum_gun)."""
    if alan.get('dateTime'):
        return _yerel_saf(alan['dateTime']), False
    if alan.get('date'):
        return datetime.strptime(alan['date'], '%Y-%m-%d'), True
    return None, False


# ---------------------------------------------------------------------------
# ETKİNLİK İŞLEMLERİ
# ---------------------------------------------------------------------------
def etkinlik_olustur(baslik: str, baslangic: datetime, bitis: datetime = None,
                     tum_gun: bool = False, yer: str = None,
                     aciklama: str = None) -> dict:
    """Google'da etkinlik oluşturur. Dönen: {'id': ..., 'link': ...}"""
    govde = {'summary': baslik.strip()}
    if tum_gun:
        gun = baslangic.date()
        # Google'da tüm gün bitişi HARİÇTİR: tek günlük etkinlik → ertesi gün
        son = (bitis.date() if bitis and bitis.date() > gun else gun + timedelta(days=1))
        govde['start'] = {'date': gun.isoformat()}
        govde['end'] = {'date': son.isoformat()}
    else:
        bitis = bitis or baslangic + timedelta(hours=1)
        govde['start'] = {'dateTime': _rfc3339(baslangic)}
        govde['end'] = {'dateTime': _rfc3339(bitis)}
    if yer:
        govde['location'] = yer
    if aciklama:
        govde['description'] = aciklama

    veri = _api('POST', f"/calendars/{quote(takvim_kimligi(), safe='')}/events",
                json=govde)
    if not veri.get('id'):
        raise GoogleTakvimHatasi("Google etkinliği kaydettiğini doğrulamadı.")
    return {'id': veri['id'], 'link': veri.get('htmlLink')}


def etkinlik_sil(etkinlik_id: str) -> None:
    try:
        _api('DELETE', f"/calendars/{quote(takvim_kimligi(), safe='')}"
                       f"/events/{quote(etkinlik_id, safe='')}")
    except GoogleTakvimHatasi as e:
        # Google'da zaten yoksa hedefe ulaşılmıştır
        if 'bulunamadı' not in str(e):
            raise


def etkinlikleri_listele(bas: datetime, son: datetime) -> list:
    """
    [bas, son) aralığındaki etkinlikler — `ics_ayristir` ile AYNI biçimde,
    böylece yerel tabloya aynı yoldan yazılır.

    Yineleyen etkinlikleri Google açar (singleEvents=true); her tekrarın kendi
    id'si olduğundan UNIQUE(kaynak, dis_uid) kısıtında birbirini ezmez.
    """
    sonuc, sayfa = [], None
    for _ in range(20):   # sonsuz sayfalama freni (20 × 250 etkinlik)
        parametre = {
            'timeMin': _rfc3339(bas), 'timeMax': _rfc3339(son),
            'singleEvents': 'true', 'orderBy': 'startTime', 'maxResults': 250,
        }
        if sayfa:
            parametre['pageToken'] = sayfa
        veri = _api('GET', f"/calendars/{quote(takvim_kimligi(), safe='')}/events",
                    params=parametre)
        for olay in veri.get('items', []):
            if olay.get('status') == 'cancelled':
                continue
            baslangic, tum_gun = _zaman_alani(olay.get('start') or {})
            if baslangic is None:
                continue
            bitis, _ = _zaman_alani(olay.get('end') or {})
            sonuc.append({
                'baslik': (olay.get('summary') or '(başlıksız)').strip(),
                'baslangic': baslangic,
                'bitis': bitis,
                'tum_gun': tum_gun,
                'yer': olay.get('location'),
                'aciklama': olay.get('description'),
                'uid': olay['id'],
            })
        sayfa = veri.get('nextPageToken')
        if not sayfa:
            break
    return sonuc
