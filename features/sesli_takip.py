"""
🎙️ SESLİ TAKİP — "ne dedin", "bir daha", "biraz daha kıs".

Sesle konuşan kişi komutu baştan tekrar etmez; bir önceki tura dayanan kısa
cümleler kurar. 16 Dec 2026 ölçümünde 24 takip cümlesinin 21'i yanlış yere
gidiyordu: hepsi sohbete (LLM) düşüyordu, "sesi biraz daha aç" ise
FILE_TRANSFER'a ("biraz" dosya adı sanıldı), "biraz daha aç" uygulama açmaya.

Üç tür takip çözülür, hepsi DETERMİNİSTİK (LLM yok):
  1. Son cevabı tekrar söyle  → "ne dedin", "tekrar söyler misin"
  2. Son komutu yinele        → "bir daha", "tekrarla", "aynısını yap"
  3. Göreli ses               → "biraz daha kıs", "daha yüksek"

Kurallar (CLAUDE.md tuzakları ile aynı gerekçe):
  * Yalnız cümlenin TAMAMI takip kalıbıysa çözülür. "bir daha asla ararsam…"
    takip değildir.
  * Yinelenen komut yalnız TEKRARLANABILIR niyetten gelir: mesaj/mail/dosya
    gönderen ya da uygulama açıp kapatan komut "bir daha" ile çoğaltılmaz.
  * Yinelenen komut yine normal boru hattından geçer (güvenlik dahil) ve
    kullanıcıya hangi komutun yinelendiği yazılır — sessiz ikame yok.
"""
import re

# "bir daha" ile yinelenebilen niyetler. Gönderen/açan/kapatan niyet EKLEME:
# yanlış anlaşılmış "bir daha" ikinci bir mesaj göndermek demektir.
TEKRARLANABILIR = frozenset({
    "SET_VOLUME", "MEDIA_CONTROL", "PLAY_MUSIC", "SCREENSHOT", "WEATHER",
    "CURRENCY", "TIME_DATE", "CALCULATOR", "KEYBOARD_INPUT", "MORNING_BRIEFING",
})

_HITAP = re.compile(r"^(hey\s+)?ultr[oa]n?\s+|\s+ultr[oa]n?$")


def _sade(metin: str) -> str:
    metin = (metin or "").replace("İ", "i").replace("I", "ı").lower()
    metin = re.sub(r"[.!?,;:…\"“”]+", " ", metin)
    metin = " ".join(metin.split())
    return _HITAP.sub("", metin).strip()


_TEKRAR_SOYLE = re.compile(
    r"^(?:(?:pardon|efendim|anlamadım|anlayamadım|duyamadım|duymadım|kaçırdım)\s+)*"
    r"(?:ne\s+dedin(?:\s+anlamadım)?"
    r"|(?:bir\s+daha|tekrar|yeniden)\s+(?:söyle|söyler\s+misin|söyleyebilir\s+misin|söylesene|anlat)"
    r"|tekrarlar\s+mısın|tekrarlayabilir\s+misin"
    r"|(?:son\s+)?(?:söylediğini|dediğini|cevabını)\s+tekrarla"
    r"|anlamadım|anlayamadım|duyamadım|duymadım|efendim|pardon)$"
)

_TEKRAR_YAP = re.compile(
    r"^(?:bir\s+daha(?:\s+(?:yap|bas|çal|al))?"
    r"|tekrar\s+(?:yap|et|bas)|yine\s+yap|yeniden\s+yap"
    r"|tekrarla|aynısını\s+(?:yap|tekrarla)|aynısı"
    r"|son\s+komutu\s+(?:tekrarla|tekrar\s+et|yinele)|yinele)$"
)

_KIS = r"(?:kıs|azalt|düşür|indir|alçalt)"
_AC = r"(?:aç|yükselt|artır|arttır|çoğalt|yüksel)"
_GORELI_SES = re.compile(
    r"^(?:sesi(?:ni)?\s+)?(?:biraz\s+|bi\s+tık\s+|bir\s+tık\s+|azıcık\s+)?(?:daha\s+)?(?:da\s+)?"
    r"(?:biraz\s+)?(?P<fiil>" + _KIS + "|" + _AC + r")(?:\s+biraz)?$"
)
_GORELI_SIFAT = re.compile(
    r"^(?:sesi\s+)?(?:biraz\s+)?(?:daha\s+)?(?P<sifat>yüksek|sesli|kısık|alçak|düşük|az)(?:\s+olsun)?$"
)


def tekrar_soyle_mi(metin: str) -> bool:
    return bool(_TEKRAR_SOYLE.match(_sade(metin)))


def tekrar_yap_mi(metin: str) -> bool:
    return bool(_TEKRAR_YAP.match(_sade(metin)))


def goreli_ses(metin: str, son_intent: str = None):
    """'kıs' | 'aç' | None. "ses" kelimesi yoksa yalnız son komut ses ise."""
    sade = _sade(metin)
    ses_var = sade.startswith("ses")
    if not (ses_var or son_intent == "SET_VOLUME"):
        return None
    # Bağlamsız göreli cümle "daha" taşımalı: çıplak "aç" ses komutu değildir.
    if not ses_var and not re.search(r"\b(daha|biraz|tık|azıcık)\b", sade):
        return None
    m = _GORELI_SES.match(sade)
    if m:
        return "kıs" if re.fullmatch(_KIS, m.group("fiil")) else "aç"
    m = _GORELI_SIFAT.match(sade)
    if m and (ses_var or "daha" in sade):
        return "aç" if m.group("sifat") in ("yüksek", "sesli") else "kıs"
    return None


def son_cevap(gecmis) -> str:
    """Sohbet geçmişindeki son asistan cevabı (yoksa '')."""
    for kayit in reversed(list(gecmis or [])):
        if not isinstance(kayit, dict):
            continue
        rol = kayit.get("role")
        metin = kayit.get("text") or kayit.get("content") or ""
        if rol in ("assistant", "ai", "ultron") and metin.strip():
            return metin.strip()
    return ""


def coz(metin: str, son_intent: str = None, son_komut: str = None, gecmis=None):
    """Takip cümlesini çözer.

    Dönüş:
      None                      → takip değil, akış normal sürer
      ('cevap', metin)          → doğrudan söylenecek cevap (araç çalışmaz)
      ('komut', cümle, not)     → cümle bu komutla değiştirilip işlenir
    """
    if tekrar_soyle_mi(metin):
        onceki = son_cevap(gecmis)
        if not onceki:
            return ("cevap", "Henüz bir şey söylemedim. Ne yapmamı istersin?")
        return ("cevap", onceki)

    yon = goreli_ses(metin, son_intent)
    if yon:
        komut = f"sesi {yon}"
        return ("komut", komut, f"'{_sade(metin)}' → {komut}")

    if tekrar_yap_mi(metin):
        if son_komut and son_intent in TEKRARLANABILIR:
            return ("komut", son_komut, f"'{_sade(metin)}' → {son_komut}")
        if son_komut:
            return ("cevap", "Son komutu güvenlik için kendiliğinden tekrarlamıyorum. "
                             "Ne yapmamı istediğini açıkça söyler misin?")
        return ("cevap", "Tekrarlayabileceğim yakın bir komut yok. Ne yapmamı istersin?")
    return None
