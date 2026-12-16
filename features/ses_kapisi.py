# -*- coding: utf-8 -*-
"""
🎙️ SES KAPISI — mikrofondan gelen her cümle bir komut DEĞİLDİR.

NEDEN VAR (15 Eki 2026, canlı kayıt `ogrenme.db`): 24 Eyl – 3 Eki arasında
masaüstü mikrofonundan TV/dizi konuşmaları geldi ("amirim", "savcım",
"tekrar cezaevine dönmek istiyorum…") ve Ultron bunları komut sanıp işledi:
planner 18 plan üretti, SCREEN_CLICK / FINANCE_TRACK / SET_VOLUME /
CREATE_REMINDER niyetleri tetiklendi. Metinler küçük harfe çevrilmiş geldiği
için yol STT'dir (ListenWorkerThread); dinlemeyi neyin açtığı kesinleşmedi —
bu kapı KAYNAKTAN BAĞIMSIZ savunmadır.

ÖLÇÜM (aynı arşiv): yazılı gerçek komutların en uzunu 13 kelime (348 tur);
ortam konuşmasının 48 turundan 38'i 15 kelimeden uzun. Eşik 15 → ölçülen
gerçek komutlarda yanlış pozitif 0. Kısa ortam cümleleri ("bakın kasap",
"tabii") çoğunlukla sohbete düşüyor; zararları LLM'in boş bir cevabıdır.

KURAL: sesle gelen, Ultron'a doğrudan hitap etmeyen ve eşikten uzun cümle
ORTAM KONUŞMASIDIR → hiçbir araç, plan ya da rutin çalıştırmaz. Canlı sesli
sohbet açıksa (kullanıcı konuşmayı kendisi başlattı) cevabı sohbet olarak
alır; kapalıysa hiç işlenmez.
"""

import re

ORTAM_KELIME_ESIGI = 15

# Cümle Ultron'a hitapla başlıyorsa uzun da olsa kullanıcının komutudur.
_HITAP = re.compile(r'^\s*(hey\s+)?(ultron|ultra)\b', re.IGNORECASE)


def kelime_sayisi(metin: str) -> int:
    return len((metin or '').split())


def ortam_konusmasi_mi(metin: str) -> bool:
    """Sesle gelen bu cümle büyük olasılıkla ortamdan mı duyuldu?"""
    if not metin or _HITAP.match(metin):
        return False
    return kelime_sayisi(metin) > ORTAM_KELIME_ESIGI


def bildirim(metin: str) -> str:
    return (f"🎙️ _Uzun bir konuşma duydum ({kelime_sayisi(metin)} kelime) — bana "
            f"söylenmiş bir komut gibi görünmüyor, işlemedim. Komutsa "
            f"\"Ultron\" diye başlayarak tekrar söyle._")


# ---------------------------------------------------------------------------
# 🎙️ TAHMİN KAPISI — yanlış duyulan kısa cümle de eyleme dönmemeli.
#
# NEDEN VAR (2 Kas, Canlı Konuş arşivi): STT bozuk metin üretti ("…iş kuruş
# grubu"), regex hiçbir komut tanımadı, LLM niyet çözücü yine de bir niyet
# UYDURDU (CURRENCY) ve yürütüldü. Aynı yol "bilgisayardan düzeni kapatır
# mısın" cümlesinde Bilgisayar uygulamasını başlattı. Ortam kapısı (üstte)
# 15 kelimeden uzun cümleleri yakalar; bu kapı KISA ve yanlış duyulmuş
# cümleler içindir.
#
# KURAL: sesle gelen cümlede niyeti regex DEĞİL LLM bulduysa bu bir
# TAHMİNDİR. Salt okuma ya da anında geri alınabilen niyetler (hava, döviz,
# medya tuşu…) yürür — yanlışsa bedeli bir cevaptır. Diğerleri YÜRÜMEZ:
#   • komut regex'in anlayacağı kanonik bir cümleye çevrilebiliyorsa
#     ("chrome aç", "X çal") → onay sorulur, "evet" denirse o cümle yürür;
#   • çevrilemiyorsa → hiçbir şey yapılmaz, tekrar söylemesi istenir.
# Yazılı cümleye UYGULANMAZ — yazan kullanıcı ne yazdığını biliyor.
# ---------------------------------------------------------------------------

TAHMINDE_YURUYEN_NIYETLER = frozenset({
    'GENERAL_CONVERSATION', 'WEATHER', 'CURRENCY', 'TIME_DATE', 'CALCULATOR',
    'WEB_SEARCH', 'MORNING_BRIEFING', 'EVENING_REPORT', 'ANALYSIS_REPORT',
    'LEARNING_REPORT', 'SCREEN_READ', 'MEDIA_CONTROL',
})


def kanonik_komut(niyet: str, varliklar: dict) -> str:
    """LLM'in tahminini regex yolunun anlayacağı kısa komuta çevirir; olmuyorsa ''."""
    varliklar = varliklar or {}
    if niyet == 'PLAY_MUSIC' and varliklar.get('song_title'):
        return f"{varliklar['song_title']} çal"
    if niyet == 'SYSTEM_CONTROL' and varliklar.get('app_name'):
        return f"{varliklar['app_name']} {varliklar.get('_fiil') or 'aç'}"
    return ''


def tahmin_kapisi(metin: str, niyet: str, kaynak: str, varliklar: dict):
    """Sesle gelen, niyeti LLM'in tahmin ettiği cümle için karar.

    None → engel yok, normal akış. Aksi halde (onay_komutu, mesaj):
    onay_komutu boş değilse "evet" ile o komut yürür; boşsa hiçbir şey yapılmaz.
    """
    if kaynak != 'llm' or niyet in TAHMINDE_YURUYEN_NIYETLER:
        return None
    if niyet == 'SYSTEM_CONTROL':
        from features.actions.system_control import kapatma_istegi_var
        varliklar = dict(varliklar or {})
        varliklar['_fiil'] = 'kapat' if kapatma_istegi_var(metin) else 'aç'
    komut = kanonik_komut(niyet, varliklar)
    if komut:
        return komut, (f"🎙️ Duyduğum: “{metin}”\nBunu **“{komut}”** diye anladım ama emin "
                       f"değilim. Yanlışsa komutu tekrar söyle.")
    return '', (f"🎙️ Duyduğum: “{metin}”\nBunu bir komut olarak tam anlayamadım, hiçbir "
                f"şey yapmadım. Tekrar söyler misin?")
