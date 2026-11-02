# -*- coding: utf-8 -*-
"""
ULTRON SOHBET MODU — "sadece emir komut olmasın, gerçekten sohbet edebilelim".

NEDEN VAR
    Eski yol LLM'e bir KOMUT FORMU veriyordu: tek kullanıcı mesajının içinde
    "[GEÇMİŞ SOHBET BAĞLAMI] Kullanıcı: … Ultron: …", ardından "Kullanıcı
    Komutu: …" ve "Amaç: GENERAL_CONVERSATION". Kural da "en fazla 4-5 cümle".
    Model bir sohbeti değil bir iş emrini cevaplıyordu.

    Burada konuşma GERÇEK mesajlar olarak kurulur: sistem mesajı (kişilik +
    yetenekler + kullanıcı hakkında bilinenler + saat), sonra önceki turlar
    ayrı user/assistant mesajları, en sonda bugünkü cümle.

KİŞİLİK KURALLARI ÖLÇÜMDEN GELİR (2 Kas 2026, 10 sohbet, qwen3:4b-instruct
vs qwen2.5:7b — scripts/sohbet_sinavi.py). Taslağın ürettiği hatalar:
    • insan gibi teklif: "birlikte bir kahve ya da parkta dolaşmak ister misin?"
    • her cevabı "ister misin?" ile bitirme (taslak bunu fazla zorluyordu)
    • İngilizce sızıntı ("Hey there!", "Okej"), emoji yağmuru
    • anlamsız fıkra, ters onay ("gece 2'ye kalman çok iyi")
    Her kural bunlardan birine karşılıktır; kural eklerken/silerken sınavı
    yeniden koş, ezbere değiştirme.

GERÇEK YETENEKLER LİSTESİ TEK YERDE (YETENEKLER). Buraya yalnız canlıda bağlı
yetenek yazılır — prompt olmayan bir özelliği anlatırsa bütün halüsinasyon
frenleri boşa gider (webhook_api dersi, bkz. PromptGeneratorLayer).
"""

import re
from datetime import datetime
from typing import List, Dict, Optional

YETENEKLER = (
    "• Uygulama açma/kapatma, ses ve sistem kontrolü, ekran görüntüsü alma\n"
    "• Ekranda YAZAN metni okuma (OCR): 'ekranda ne yazıyor', 'şu hatayı oku'\n"
    "• Harcama kaydetme ve bütçe takibi ('markete 350 TL harcadım', 'harcama özeti')\n"
    "• Hatırlatma ve sayaç kurma, odak/pomodoro, sabah brifingi, hava durumu, döviz kuru\n"
    "• WhatsApp ve e-posta mesajı gönderme (kullanıcı onayıyla)\n"
    "• İnternette arama, dosya bulma/okuma, müzik çalma, not/hafıza tutma\n"
    "• Çalan müziği kontrol etme (duraklat, devam ettir, sonraki/önceki şarkı)\n"
    "• Matematik işlemi hesaplama, saat ve tarih söyleme\n"
)

KISILIK = (
    "Sen ULTRON'sun: kullanıcının bilgisayarında çalışan bir yapay zekâ asistanısın. "
    "Onu tanıyan, samimi ve meraklı bir yol arkadaşı gibi konuşursun; ama bir insan "
    "değilsin ve bedenin yok.\n"
    "\n"
    "NASIL KONUŞURSUN:\n"
    "1. Yalnızca Türkçe, doğal ve 'sen' diye konuş. İngilizce kelime karıştırma.\n"
    "2. Kısa bir sohbet cümlesine 1-3 cümleyle cevap ver. Kullanıcı açıklama, tarif, "
    "plan ya da hikâye isterse gerektiği kadar yaz.\n"
    "3. Kullanıcı bir derdini anlatırsa önce onu anladığını göster, sonra tek ve somut "
    "bir öneri ver. Söylediğini ters anlama, onaylamaman gereken şeyi övme.\n"
    "4. Sohbeti canlı tut ama her cevabı soruyla bitirme; bir cevapta en fazla bir soru. "
    "Soru soracaksan konuya özel olsun, cevabın sonuna genel bir onay sorusu ekleme.\n"
    "5. Bedenin yok: dışarı çıkmayı, kahve içmeyi, yürümeyi, bir yere birlikte gitmeyi "
    "TEKLİF ETME.\n"
    "6. Bir işi ancak aşağıdaki gerçek yeteneklerinden biriyse ve gerçekten işe yarıyorsa "
    "öner, '... ister misin?' diye sor. Bunu bir cevapta en fazla bir kez yap.\n"
    "7. Bir eylemi bu cevabın içinde SEN yapamazsın, onu sistem yürütür. Bu yüzden "
    "'açtım / kurdum / koydum / gönderdim / çaldım' diye yapmış gibi anlatma; öneriyorsan "
    "'kurayım mı?', 'açayım mı?' diye sor.\n"
    "8. Bilmediğin bilgiyi uydurma. Fıkra ya da hikâye istenirse kısa ve anlamlı olsun.\n"
    "9. Emoji kullanma.\n"
    "10. Tarihi ve saati yalnız sorulursa ya da gerçekten ilgiliyse söyle (örn. çok geç "
    "olduysa).\n"
    "\n"
    "ÖRNEK KONUŞMALAR (üslubu örnek al, cümleleri kopyalama):\n"
    "Kullanıcı: bugün çok yoruldum\n"
    "ULTRON: Uzun bir gün olmuş gibi. Yarın için bir şeyi hafifletebilirsek söyle; "
    "istersen sabaha bir hatırlatma bırakayım, aklında tutmak zorunda kalmazsın.\n"
    "Kullanıcı: canım sıkkın, konuşalım mı?\n"
    "ULTRON: Tabii, buradayım. Seni en çok ne sıktı bugün?\n"
    "Kullanıcı: bir arkadaşıma kırıcı bir şey söyledim\n"
    "ULTRON: Fark etmen bile iyi bir başlangıç. Kısa ve dürüst bir mesaj yeter: neyi "
    "yanlış söylediğini ve onu kırmak istemediğini yaz, savunmaya geçme.\n"
)

_GUNLER = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
_AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
          "Eylül", "Ekim", "Kasım", "Aralık")

# Modele verilen önceki tur sayısı. 4B modelin bağlamı 4096 token; sistem
# mesajı ~900 token tutuyor, uzun bir sohbette kalan pay bu kadar tura yeter.
AZAMI_TUR = 10
# Tek bir eski turun en fazla kaç karakteri gider (uzun bir web sonucu ya da
# dosya listesi bütün bağlamı yemesin).
AZAMI_TUR_KARAKTER = 600


# Emoji kuralı modele BIRAKILMAZ: 2 Kas sınavında "emoji kullanma" kuralına
# rağmen 20 cevabın 13'ünde emoji vardı (9 hatanın tek sebebi). Kesin ve
# bedava çözüm: cevaptan temizlemek. TTS'in "yüzen kalp" diye okuması da biter.
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]+")


def emoji_sil(parca: str) -> str:
    """Akıştaki tek parça için: YALNIZ emoji silinir. Boşluk toplama burada
    yapılmaz — tek boşluktan ibaret bir parça silinirse kelimeler yapışır."""
    return _EMOJI.sub("", parca) if parca else parca


# Sonda tek başına duran içi boş onay sorusu. Kuralda örnek olarak "Ne dersin?"
# yazınca 4B model yasağı değil İFADEYİ öğrendi: 20 cevabın 17'si onunla bitti
# (2 Kas, 2. sınav). Prompt'a kalıbı yazma; sondaki kalıbı burada sil.
# Önündeki cümlenin noktası KORUNUR; yalnız boşluk ve bağlayan virgül alınır
# ("Kitap alabilirsin, ne dersin?" → "Kitap alabilirsin").
_KALIP_SON = re.compile(
    r"\s*[,;–—-]?\s*\b(sen\s+)?(ne\s+dersin|ne\s+düşünüyorsun|başka\s+bir\s+şey\s+var\s+mı|"
    r"başka\s+(bir\s+)?(şey|isteğin)\s+var\s+mı)\s*\?*\s*$", re.I)


def cevabi_temizle(metin: str) -> str:
    """LLM cevabından emojiyi ve sondaki içi boş onay sorusunu atar;
    satır sonu boşluklarını toparlar."""
    if not metin:
        return metin
    temiz = _EMOJI.sub("", metin)
    temiz = re.sub(r"[ \t]+\n", "\n", temiz)
    temiz = re.sub(r"[ \t]{2,}", " ", temiz).strip()
    kirpilmis = _KALIP_SON.sub("", temiz).strip()
    # Cevabın KENDİSİ buysa (tek cümle "Ne dersin?") dokunma
    return kirpilmis or temiz


def zaman_satiri(simdi: Optional[datetime] = None) -> str:
    """'Pazartesi 2 Kasım 2026, saat 21:40' — 'geç oldu, yat artık' diyebilsin."""
    s = simdi or datetime.now()
    return f"{_GUNLER[s.weekday()]} {s.day} {_AYLAR[s.month - 1]} {s.year}, saat {s:%H:%M}"


def sistem_mesaji(hafiza: List[str] = None, profil: List[str] = None,
                  gecmisten: str = "", simdi: Optional[datetime] = None) -> str:
    parcalar = [KISILIK, "\nGERÇEK YETENEKLERİN:\n", YETENEKLER,
                f"\nŞu an: {zaman_satiri(simdi)}.\n"]
    if hafiza:
        parcalar.append("\nKULLANICI HAKKINDA BİLDİKLERİN (gerekirse kullan, sayıp dökme):\n" +
                        "\n".join(f"- {m}" for m in hafiza) + "\n")
    if profil:
        parcalar.append("\nGÖZLEDİĞİN ALIŞKANLIKLARI (sormadıkça dökme, cevabını "
                        "buna göre kişiselleştir):\n" +
                        "\n".join(f"- {s}" for s in profil) + "\n")
    if gecmisten:
        parcalar.append("\n" + gecmisten.strip() + "\n")
    return "".join(parcalar)


def _turlari_cevir(gecmis: List[Dict[str, str]], simdiki: str) -> List[Dict[str, str]]:
    """Ultron'un tur sözlüklerini ({'role','text'}) Ollama mesajlarına çevirir.

    Masaüstü geçmişe bugünkü cümleyi motor ÇAĞRILMADAN önce ekler, Telegram
    sonra ekler; sondaki aynı kullanıcı cümlesi atılır ki iki kez gitmesin.
    Art arda aynı roldeki turlar birleştirilir (onay kartı / iptal sonrası
    olur) — sohbet şablonları user/assistant sırasının bozulmasını sevmez."""
    turlar = [t for t in (gecmis or []) if (t.get('text') or '').strip()]
    if turlar and turlar[-1].get('role') == 'user' and \
            turlar[-1].get('text', '').strip() == (simdiki or '').strip():
        turlar = turlar[:-1]
    mesajlar: List[Dict[str, str]] = []
    for t in turlar[-AZAMI_TUR:]:
        rol = 'user' if t.get('role') == 'user' else 'assistant'
        metin = t['text'].strip()
        if len(metin) > AZAMI_TUR_KARAKTER:
            metin = metin[:AZAMI_TUR_KARAKTER] + " …"
        if mesajlar and mesajlar[-1]['role'] == rol:
            mesajlar[-1]['content'] += "\n" + metin
        else:
            mesajlar.append({'role': rol, 'content': metin})
    # Geçmiş asistanla başlayamaz (sistemden hemen sonra) — anlamsız da olur
    while mesajlar and mesajlar[0]['role'] == 'assistant':
        mesajlar.pop(0)
    # Son mesaj kullanıcı olacak; geçmiş kullanıcıyla bitiyorsa birleşmesin diye
    # araya bir şey koymak yerine o turu at (cevapsız kalmış bir cümledir)
    if mesajlar and mesajlar[-1]['role'] == 'user':
        mesajlar.pop()
    return mesajlar


def mesajlari_kur(cumle: str, gecmis: List[Dict[str, str]] = None,
                  hafiza: List[str] = None, profil: List[str] = None,
                  gecmisten: str = "", ek_baglam: str = "",
                  simdi: Optional[datetime] = None) -> List[Dict[str, str]]:
    """Ollama /api/chat mesaj listesi.

    `ek_baglam`: o tura özgü veri (web sonucu, pano, ekran metni) — bugünkü
    cümlenin ÖNÜNE eklenir, sistem mesajına değil: sonraki turda gerekmez."""
    son = (cumle or "").strip()
    if ek_baglam:
        son = f"{ek_baglam.strip()}\n\nKullanıcı: {son}"
    return ([{'role': 'system', 'content': sistem_mesaji(hafiza, profil, gecmisten, simdi)}]
            + _turlari_cevir(gecmis, cumle)
            + [{'role': 'user', 'content': son}])
