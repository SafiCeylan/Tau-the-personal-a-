"""
🎙️ SESLE ONAY — masaüstünde onay kartına sözle cevap.

Sorun (16 Ara, kod okunarak bulundu): sesle verilen riskli bir komut ya da
tahmin kapısının "bunu mu demek istedin?" sorusu ekrana yalnız bir KART
koyuyordu. Kart seslendirilmiyordu, ardından mikrofon da açılmıyordu:
  * canlı sesli sohbet karttan sonra dinlemeye HİÇ dönmüyordu (devam tetiği
    yalnız seslendirmeden sonra kuruluyor),
  * canlı sohbette "tamam" / "iptal" demek onay yerine OTURUMU kapatıyordu
    (ikisi de tek başına kapatma sözü),
  * "hayır" demek "yeni bir komut girildiği için iptal" diye bildirilip sonra
    motora yeni bir cümle olarak veriliyordu.
Yani sesle başlayan iş yalnız fareyle bitirilebiliyordu.

Bu modül saf mantıktır (arayüz yok), testler donanımsız sınar.
"""
import re

# Masaüstünün eskiden beri kabul ettiği onay sözleri (tau_window.CONFIRM_PHRASES
# buradan gelir). Daraltmak yazılı onayı bozar, genişletmek güvenlik kapısını
# gevşetir: yeni söz eklerken "bu tek başına söylenince başka bir şey
# kastedilebilir mi?" sorusunu geç.
ONAY_SOZLERI = frozenset({
    "onaylıyorum", "onayliyorum", "onayla", "evet", "evet onaylıyorum", "çalıştır", "tamam",
    "izin veriyorum", "izin verdim", "izin ver", "kabul", "kabul ediyorum", "ok", "okay",
    "peki", "olur", "devam", "başlat", "baslat",
    # konuşma dilinde sık gelen iki kelimelik biçimler
    "evet yap", "evet lütfen", "evet tamam", "tamam yap", "olur yap", "evet devam",
    "evet doğru", "doğru", "aynen", "aynen öyle",
})

# Ret: bekleyen işi iptal eder, cümle motora YENİ KOMUT olarak gitmez.
RET_SOZLERI = frozenset({
    "hayır", "hayir", "iptal", "iptal et", "vazgeç", "vazgec", "vazgeçtim", "vazgectim",
    "reddet", "yapma", "hayır yapma", "hayir yapma", "hayır iptal", "boş ver", "bos ver",
    "gerek yok", "istemiyorum", "hayır istemiyorum", "yanlış", "hayır yanlış",
})


def _sade(metin: str) -> str:
    metin = (metin or "").replace("İ", "i").replace("I", "ı").lower()
    metin = re.sub(r"[.!?,;:…\"“”']+", " ", metin)
    return " ".join(metin.split())


def onay_cevabi(metin: str, bekleyen_komut: str = None):
    """Bekleyen onaya verilen cevap: 'onay' | 'ret' | None.

    None → bu cümle bir cevap değil; çağıran eski davranışı sürdürür (bekleyen
    iş iptal edilir, cümle yeni komut olarak işlenir).

    Kural SIKI — bu bir güvenlik kapısıdır: cümlenin TAMAMI onay sözü olmalı ya
    da onay sözü + bekleyen komutun AYNISI ("evet bilgisayarı kapat").
    "evet ama önce müziği aç" onay DEĞİLDİR.
    """
    sade = _sade(metin)
    if not sade:
        return None
    # "Ultron, evet" → hitap cevabı değiştirmez
    sade = re.sub(r"^(hey\s+)?ultr[oa]n?\s+", "", sade).strip()
    sade = re.sub(r"\s+ultr[oa]n?$", "", sade).strip()
    if sade in RET_SOZLERI:
        return "ret"
    if sade in ONAY_SOZLERI:
        return "onay"
    ilk, _, kalan = sade.partition(" ")
    if ilk in ("evet", "onayla", "onaylıyorum", "tamam") and bekleyen_komut:
        if kalan and kalan == _sade(bekleyen_komut):
            return "onay"
    return None


def onay_sorusu(komut: str) -> str:
    """Kart gösterilirken seslendirilecek kısa soru.

    Kartın kendi metni uzun ve biçimlidir (yıldız, emoji, kimlik zinciri);
    sesle okunursa anlaşılmaz. Sesli kullanıcı yalnız NE yapılacağını ve nasıl
    cevap vereceğini duymalı.
    """
    komut = " ".join((komut or "").split())
    if len(komut) > 80:
        komut = komut[:77].rstrip() + "…"
    if not komut:
        return "Bunu yapmadan önce onayını istiyorum. Evet ya da hayır de."
    return f"Emin olmak istiyorum: {komut}. Yapayım mı? Evet ya da hayır de."


IPTAL_MESAJI = "🛡️ Tamam, iptal ettim. Hiçbir şey yapmadım."
