"""
📬 Gelen Kutusu Özeti — sabah brifingine "okunmamış önemli mailler" bölümü.

Gmail'e IMAP ile SALT OKUNUR bağlanır, son N gündeki okunmamış + Gmail'in
"önemli" işaretlediği mailleri sayar ve en yeni birkaçının gönderen/konusunu
tek bölüm olarak döndürür. LLM YOK — tamamen deterministik.

Kimlik bilgisi: gönderimde kullanılan `smtp_user` / `smtp_pass` (Gmail
UYGULAMA ŞİFRESİ) aynen kullanılır; Gmail'de aynı uygulama şifresi IMAP'e de
girer. Ayrı ayar alanı açılmadı.

Config anahtarları (hepsi isteğe bağlı):
  brifing_mail_ozeti   → bölüm açık mı (vars. True; kimlik yoksa zaten görünmez)
  brifing_mail_gun     → kaç günlük okunmamışa bakılır (vars. 1)
  brifing_mail_adet    → kaç mail listelenir (vars. 5)

⚠️ KURALLAR (gerekçeleri tests/test_inbox_summary.py'de kilitli):
  • Mailler OKUNDU İŞARETLENMEZ: klasör `readonly=True` açılır ve başlıklar
    `BODY.PEEK` ile çekilir. Brifing okudu diye kullanıcının gelen kutusunda
    "okunmamış" işareti kaybolursa maili hiç görmeyebilir.
  • Gövde ÇEKİLMEZ — yalnız Gönderen/Konu/Tarih başlıkları. Brifing Telegram'a
    da gidiyor; mail içeriği telefona taşınmaz.
  • Doğrulama kodu / şifre taşıyan konu MASKELENİR (`SIR_KALIPLARI` ile aynı
    gerekçe: brifing arşive ve Telegram'a gider).
  • "Okunmamış yok" ile "gelen kutusu okunamadı" AYRI mesajdır — takvim
    bölümündeki kuralın aynısı. Kimlik hiç girilmemişse bölüm hiç görünmez.
"""

import email
import imaplib
import json
import re
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime

from core.paths import veri_yolu

CONFIG_PATH = veri_yolu('config.json')
IMAP_SUNUCU = 'imap.gmail.com'
ZAMAN_ASIMI_SN = 8

VARSAYILAN_GUN = 1
VARSAYILAN_ADET = 5
KONU_AZAMI = 70

# Konu metninde bu kalıplardan biri geçerse konu hiç gösterilmez.
# ASCII + küçük harfle karşılaştırılır (bkz. _sade).
_GIZLI_KONU = (
    'sifre', 'parola', 'password', 'pin kod', 'iban', 'cvv', 'kart numaras',
    'secret', 'token', 'api key',
)
# Bu kalıplarla birlikte geçen 4-8 haneli sayılar maskelenir (OTP).
_KOD_BAGLAMI = re.compile(
    r'(dogrulama|onay kodu|kod|code|otp|tek kullanimlik|verification|giris)', re.I)
_KOD_SAYISI = re.compile(r'(?<!\d)\d{4,8}(?!\d)')

# Telegram "Markdown" modunda tek başına `_`, `*`, `` ` ``, `[` mesajı bozar
# (400 Bad Request → brifing hiç gitmez). Dış kaynaktan gelen metinden atılır.
_MD_OZEL = re.compile(r'[*_`\[\]]')


def _ayarlar() -> dict:
    """Testler bu fonksiyonu yamalar — config'i DOĞRUDAN okuma."""
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
    except Exception:
        cfg = {}

    def _pozitif(anahtar, vars_):
        try:
            v = int(cfg.get(anahtar, vars_))
            return v if v > 0 else vars_
        except (TypeError, ValueError):
            return vars_

    return {
        'kullanici': (cfg.get('smtp_user') or '').strip(),
        'sifre': (cfg.get('smtp_pass') or '').replace(' ', '').strip(),
        'acik': cfg.get('brifing_mail_ozeti', True) is not False,
        'gun': _pozitif('brifing_mail_gun', VARSAYILAN_GUN),
        'adet': _pozitif('brifing_mail_adet', VARSAYILAN_ADET),
    }


def _imap_baglan(kullanici: str, sifre: str):
    """Testler bu fonksiyonu sahte sunucuyla değiştirir."""
    m = imaplib.IMAP4_SSL(IMAP_SUNUCU, timeout=ZAMAN_ASIMI_SN)
    m.login(kullanici, sifre)
    return m


# ---------------------------------------------------------------------------
# Metin temizliği
# ---------------------------------------------------------------------------
_TR = str.maketrans('çğıöşüÇĞİÖŞÜ', 'cgiosuCGIOSU')


def _sade(metin: str) -> str:
    return (metin or '').translate(_TR).lower()


def _basligi_coz(ham) -> str:
    if not ham:
        return ''
    try:
        metin = str(make_header(decode_header(ham)))
    except Exception:
        metin = str(ham)
    return ' '.join(metin.split())          # satır sonları / çift boşluk


def _dis_metni_temizle(metin: str, azami: int) -> str:
    metin = _MD_OZEL.sub('', metin or '').strip()
    if len(metin) > azami:
        metin = metin[:azami - 1].rstrip() + '…'
    return metin


def konuyu_maskele(konu: str) -> str:
    """Sır taşıyan konuyu gizler, doğrulama kodunu maskeler."""
    sade = _sade(konu)
    if any(k in sade for k in _GIZLI_KONU):
        return '(konu gizlendi — hassas içerik)'
    if _KOD_BAGLAMI.search(sade):
        konu = _KOD_SAYISI.sub('••••', konu)
    return konu


def _gonderen_adi(ham) -> str:
    ad, adres = parseaddr(_basligi_coz(ham))
    return ad or adres or '(bilinmeyen gönderen)'


# ---------------------------------------------------------------------------
# IMAP
# ---------------------------------------------------------------------------
def okunmamis_onemli_mailler(kullanici: str, sifre: str,
                             gun: int = VARSAYILAN_GUN,
                             adet: int = VARSAYILAN_ADET):
    """(toplam, [{'gonderen','konu','tarih'}], onemli_filtresi) döner.

    Hata durumunda istisna FIRLATIR — "okunamadı" kararını çağıran verir.
    `onemli_filtresi` False ise sunucu Gmail değil, yalnız okunmamışa bakıldı.
    """
    m = _imap_baglan(kullanici, sifre)
    try:
        durum, _ = m.select('INBOX', readonly=True)
        if durum != 'OK':
            raise RuntimeError('INBOX açılamadı')

        gmail = 'X-GM-EXT-1' in (getattr(m, 'capabilities', ()) or ())
        if gmail:
            sorgu = f'"is:unread is:important newer_than:{int(gun)}d"'
            durum, veri = m.search(None, 'X-GM-RAW', sorgu)
        else:
            from datetime import date, timedelta
            tarih = (date.today() - timedelta(days=int(gun))).strftime('%d-%b-%Y')
            durum, veri = m.search(None, 'UNSEEN', 'SINCE', tarih)
        if durum != 'OK':
            raise RuntimeError('arama başarısız')

        kimlikler = (veri[0] or b'').split() if veri else []
        toplam = len(kimlikler)
        secilen = kimlikler[-adet:][::-1]         # en yeni önce

        mailler = []
        for k in secilen:
            durum, parca = m.fetch(
                k, '(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])')
            if durum != 'OK' or not parca or not isinstance(parca[0], tuple):
                continue
            msg = email.message_from_bytes(parca[0][1])
            try:
                tarih = parsedate_to_datetime(msg.get('Date'))
            except Exception:
                tarih = None
            mailler.append({
                'gonderen': _gonderen_adi(msg.get('From')),
                'konu': _basligi_coz(msg.get('Subject')) or '(konusuz)',
                'tarih': tarih,
            })
        return toplam, mailler, gmail
    finally:
        try:
            m.logout()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Brifing bölümü
# ---------------------------------------------------------------------------
def _saat(tarih) -> str:
    if tarih is None:
        return ''
    try:
        return tarih.astimezone().strftime('%H:%M')   # yerel saat
    except Exception:
        return ''


def gelen_kutusu_bolumu():
    """Brifing bölümü. ASLA istisna fırlatmaz.

    None → bölüm hiç gösterilmez (kapalı ya da Gmail bilgisi girilmemiş).
    """
    ayar = _ayarlar()
    if not ayar['acik'] or not ayar['kullanici'] or not ayar['sifre']:
        return None

    try:
        toplam, mailler, gmail = okunmamis_onemli_mailler(
            ayar['kullanici'], ayar['sifre'], ayar['gun'], ayar['adet'])
    except imaplib.IMAP4.error as e:
        print(f"[Ultron Gelen Kutusu] IMAP reddetti: {e}")
        return ("📬 **Gelen kutusu:** okunamadı — Gmail girişi reddedildi "
                "(uygulama şifresini kontrol et).")
    except Exception as e:
        print(f"[Ultron Gelen Kutusu] {type(e).__name__}: {e}")
        return f"📬 **Gelen kutusu:** okunamadı ({type(e).__name__})."

    donem = 'son 24 saatte' if ayar['gun'] == 1 else f"son {ayar['gun']} günde"
    tur = 'okunmamış önemli' if gmail else 'okunmamış'
    if toplam == 0:
        return f"📬 **Gelen kutusu:** {donem} {tur} mail yok. 🎉"

    satirlar = [f"📬 **Gelen kutusu — {donem} {toplam} {tur} mail:**"]
    for ml in mailler:
        gonderen = _dis_metni_temizle(ml['gonderen'], 40)
        konu = _dis_metni_temizle(konuyu_maskele(ml['konu']), KONU_AZAMI)
        saat = _saat(ml['tarih'])
        on = f"{saat} — " if saat else ''
        satirlar.append(f"  • {on}{gonderen}: {konu}")
    kalan = toplam - len(mailler)
    if kalan > 0:
        satirlar.append(f"  … ve {kalan} tane daha.")
    return "\n".join(satirlar)
