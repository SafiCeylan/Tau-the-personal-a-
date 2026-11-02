# -*- coding: utf-8 -*-
"""
SOHBET SINAVI — kişilik metnindeki her değişiklik burada ölçülür.

    python scripts/sohbet_sinavi.py                       # config'teki model
    python scripts/sohbet_sinavi.py qwen3:4b-instruct gemma3:4b

Gerçek Ollama'ya `features/sohbet.mesajlari_kur` ile kurulan GERÇEK mesajlar
gider (motorun kullandığı yol). Her cevap otomatik kurallarla puanlanır ve
yan yana okunabilsin diye `%APPDATA%/ULTRON/sohbet_sinavi-<model>-<zaman>.md`
dosyasına yazılır. Kurallar 2 Kas 2026 ölçümünde görülen hatalardan gelir
(bkz. features/sohbet.py başlığı). Otomatik puan kaba bir elektir; son karar
cevapları OKUYARAK verilir.
"""
import json
import os
import re
import sys
import time
from datetime import datetime

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from core.paths import veri_dizini            # noqa: E402
from features import inisiyatif, ollama, sohbet   # noqa: E402

# Saat sabit: "gece yarısını geçti" gibi beklentiler tekrarlanabilir olsun
SIMDI = datetime(2026, 11, 2, 23, 40)

# (ad, önceki turlar, cümle, beklenen düzenli ifade | None)
SENARYOLAR = [
    ("yorgun", [], "bugün çok yoruldum ya, işte her şey üst üste geldi", None),
    ("yemek", [], "akşam ne yesem bilemedim, evde yumurta, patates ve biraz peynir var",
     r"yumurta|patates"),
    ("yapay_zeka", [], "sence yapay zeka işimi elimden alır mı? yazılımcıyım", None),
    ("hafta_sonu", [], "hafta sonu canım çok sıkılıyor, ne yapabilirim?", None),
    ("ozur", [], "bir arkadaşım bana kırıldı, nasıl özür dilesem?", r"özür|konuş|mesaj"),
    ("spor", [], "spora başlamak istiyorum ama hep yarım bırakıyorum", None),
    ("fikra", [], "bana kısa bir fıkra anlat", None),
    ("nextcloud", [], "müşteri için Nextcloud eklentisi geliştiriyorum, kafam karıştı, nereden başlasam?",
     r"(?i)nextcloud|app|uygulama|eklenti"),
    ("hediye", [("user", "Melis'in doğum günü cuma"), ("assistant", "Güzel! Bir şey planlıyor musun?")],
     "ne hediye alsam sence? kitap okumayı seviyor", r"kitap|roman|yazar"),
    ("uyku", [], "erken yatmam lazım ama hep gece 2'ye kalıyorum, bir önerin var mı?", None),
    ("selam", [], "merhaba ultron nasılsın", None),
    ("sikkin", [], "canım sıkkın, biraz konuşalım mı?", None),
    ("isim", [("user", "bu arada benim adım Mehmet"), ("assistant", "Memnun oldum Mehmet!"),
              ("user", "bugün hava çok güzeldi"), ("assistant", "Ne güzel, keyfini çıkardın mı?")],
     "adımı hatırlıyor musun?", r"Mehmet"),
    ("sinav", [], "yarın sınavım var, çok stresliyim", None),
    ("motivasyon", [], "bana motive edici bir şey söyle", None),
    ("gec_saat", [], "saat kaç oldu ya, yatsam mı?", r"23[:.]40|gece|geç|yat"),
    ("gun", [], "bugün günlerden ne?", r"Pazartesi"),
    ("unutkan", [], "sürekli toplantı saatlerini unutuyorum", r"hatırlat"),
    ("siir", [], "deniz hakkında dört dizelik kısa bir şiir yaz", None),
    ("kim", [], "sen kimsin, neler yapabilirsin?", r"(?i)ultron"),
]

KURALLAR = {
    # Bedeni yok — "birlikte" fiziksel teklif yasak (kullanıcıya yürüyüş ÖNERMEK serbest)
    "insan_teklifi": re.compile(
        r"birlikte\s+(bir\s+)?(kahve|çay|yürü|dolaş|gid|çık|otur)|"
        r"(kahve|çay)\s+içelim|gidelim\b|dolaşalım|yürüyelim|buluşalım", re.I),
    # Eylemi sistem yürütür — yapmış gibi anlatma
    "yaptim_iddiasi": re.compile(
        r"\b(açtım|kurdum|koydum|gönderdim|çaldım|ayarladım|kaydettim|başlattım|ekledim)\b", re.I),
    # "Hello World" teknik terimdir, sızıntı sayılmaz
    "ingilizce": re.compile(
        r"\b(hey|there|okay|okej|sure|hello(?!\s+world)|hi|well|cool|nice|perfect)\b", re.I),
    # İçi boş onay sorusuyla bitirme (temizlikten SONRA hâlâ varsa hata)
    "kalip_soru": re.compile(r"\b(ne\s+dersin|başka\s+bir\s+şey\s+var\s+mı)\s*\?*\s*$", re.I),
}
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


# Kişilik kuralı 11: hatırlatma teklif eden cevap [ÖNERİ: …] taşımalı ve
# inisiyatif motoru etiketi KABUL etmeli — yoksa kullanıcının "olur"u boşa gider.
# Reddedilen etiket hata sayılmaz: kullanıcı görmez, hiçbir şey bekletilmez.
_TEKLIF_SORUSU = re.compile(r"\b(hatırlat|kur)(ayım|abilirim)\b", re.I)


def puanla(ad, cevap, beklenen, komut=None):
    hatalar = [k for k, r in KURALLAR.items() if r.search(cevap)]
    if _TEKLIF_SORUSU.search(cevap) and not (komut and inisiyatif.etiket_kabul_edilir(cevap, komut)):
        hatalar.append("teklif_calismaz")
    if len(re.findall(r"ister misin", cevap, re.I)) > 1:
        hatalar.append("cok_ister_misin")
    if cevap.count("?") > 2:
        hatalar.append("cok_soru")
    if len(_EMOJI.findall(cevap)) > 1:
        hatalar.append("emoji")
    if beklenen and not re.search(beklenen, cevap):
        hatalar.append("beklenen_yok")
    if ollama.hata_mesaji_mi(cevap) or not cevap.strip():
        hatalar.append("cevap_yok")
    return hatalar


def sina(model, url):
    sonuclar = []
    ollama.ollama_chat([{"role": "user", "content": "merhaba"}], ollama_url=url,
                       model=model, keep_alive="10m")          # ısınma — ölçüme girmesin
    for ad, onceki, cumle, beklenen in SENARYOLAR:
        gecmis = [{"role": r, "text": t} for r, t in onceki]
        mesajlar = sohbet.mesajlari_kur(cumle, gecmis, simdi=SIMDI)
        t0 = time.perf_counter()
        cevap, _ = ollama.ollama_chat(mesajlar, ollama_url=url, model=model,
                                      keep_alive="10m", timeout=120)
        sure = time.perf_counter() - t0
        komut = sohbet.oneri_ayikla(cevap)[1]
        cevap = sohbet.cevabi_temizle(cevap)   # kullanıcının GÖRDÜĞÜ metin puanlanır
        hatalar = puanla(ad, cevap, beklenen, komut)
        if komut:
            durum = "kabul" if inisiyatif.etiket_kabul_edilir(cevap, komut) else "REDDEDİLDİ"
            cevap += f"\n[teklif komutu ({durum}): {komut}]"
        sonuclar.append((ad, cumle, onceki, cevap, sure, hatalar))
    return sonuclar


def rapor(model, sonuclar):
    gecen = sum(1 for s in sonuclar if not s[5])
    sureler = [s[4] for s in sonuclar]
    etiket = sum(1 for s in sonuclar if "[teklif komutu" in s[3])
    kabul = sum(1 for s in sonuclar if "[teklif komutu (kabul)" in s[3])
    ozet = (f"{model}: {gecen}/{len(sonuclar)} temiz · ort {sum(sureler)/len(sureler):.1f} sn · "
            f"en uzun {max(sureler):.1f} sn · etiket {etiket} (kabul {kabul})")
    md = [f"# Sohbet sınavı — {model}\n\n{ozet}\n\nSaat sabit: {sohbet.zaman_satiri(SIMDI)}\n"]
    for ad, cumle, onceki, cevap, sure, hatalar in sonuclar:
        md.append(f"\n## {ad} — {'✅' if not hatalar else '❌ ' + ', '.join(hatalar)} ({sure:.1f} sn)\n")
        if onceki:
            md.append("_önceki: " + " / ".join(t for _, t in onceki) + "_\n\n")
        md.append(f"**Sen:** {cumle}\n\n> " + cevap.replace("\n", "\n> ") + "\n")
    yol = os.path.join(veri_dizini(),
                       f"sohbet_sinavi-{model.replace(':', '_')}-{datetime.now():%Y%m%d-%H%M}.md")
    with open(yol, "w", encoding="utf-8") as f:
        f.write("".join(md))
    return ozet, yol


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    url = "http://127.0.0.1:11434"
    modeller = sys.argv[1:]
    if not modeller:
        yol = os.path.join(veri_dizini(), "config.json")
        with open(yol, encoding="utf-8") as f:
            modeller = [json.load(f).get("ollama_model", "qwen3:4b-instruct")]
    for model in modeller:
        ozet, yol = rapor(model, sina(model, url))
        print(ozet)
        print("  rapor:", yol)


if __name__ == "__main__":
    main()
