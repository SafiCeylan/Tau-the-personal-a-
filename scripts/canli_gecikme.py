# -*- coding: utf-8 -*-
"""
CANLI KONUŞMA GECİKMESİ — "sustum → Ultron konuşmaya başladı" ne kadar sürüyor?

    python scripts/canli_gecikme.py                    # qwen3:4b-instruct
    python scripts/canli_gecikme.py gemma3:4b 5        # model, tekrar sayısı

Masaüstü duplex ve telefon (Canlı Konuş) aynı üç adımdan geçer: STT (Google,
yoksa Vosk) → sohbet modeli (Ollama) → TTS (edge-tts, yoksa gTTS). Betik
deneme cümlelerini edge-tts ile SESE çevirir, 16 kHz PCM'e indirir ve:
  1. her adımı ayrı ayrı ölçer,
  2. aynı sesi gerçek Canlı Konuş sunucusuna (/api/konus, 127.0.0.1, rastgele
     port) gönderip uçtan uca süreyi ölçer.
config.json OKUNMAZ (model argümandan); motor yerine sohbet mesajlarını
Ollama'ya veren küçük bir motor kullanılır — komut yönlendirmesi ölçülmez.
Ağ gerekir: Google STT ve edge-tts internete çıkar.
"""
import http.client
import io
import json
import statistics
import sys
import time
from types import SimpleNamespace
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from features import canli_konus, ollama, sohbet, speech   # noqa: E402

CUMLELER = [
    "merhaba ultron nasılsın",
    "bugün çok yoruldum ya",
    "akşam ne yesem bilemedim",
]
URL = "http://127.0.0.1:11434"


def pcm16k(mp3: bytes) -> bytes:
    """mp3 → 16 kHz mono 16 bit PCM (telefon sayfasının gönderdiği biçim)."""
    import numpy as np
    import soundfile as sf
    veri, hz = sf.read(io.BytesIO(mp3), dtype='float32', always_2d=True)
    tek = veri.mean(axis=1)
    n = int(len(tek) * 16000 / hz)
    yeni = np.interp(np.linspace(0, len(tek) - 1, n), np.arange(len(tek)), tek)
    return (np.clip(yeni, -1, 1) * 32767).astype('<i2').tobytes()


def sure(f, *a):
    t = time.perf_counter()
    sonuc = f(*a)
    return sonuc, time.perf_counter() - t


class SohbetMotoru:
    """Motorun sohbet yolu: KISILIK + sesli kısa cevap kuralı + cümle → Ollama."""

    def __init__(self, model):
        self.model = model

    def process(self, metin, input_type="text", recent_context=None, allow_llm=False, kanal=""):
        ham, _ = ollama.ollama_chat(sohbet.mesajlari_kur(metin, sesli=True), ollama_url=URL,
                                    model=self.model, keep_alive="10m")
        return SimpleNamespace(final_output=sohbet.cevabi_temizle(ham), security_level="SAFE",
                               sohbet_onerisi=None, onay_komutu=None, security_message="")


def konus_istegi(port, token, pcm):
    b = http.client.HTTPConnection("127.0.0.1", port, timeout=90)
    b.request("POST", "/api/konus", body=pcm,
              headers={"Content-Type": "application/octet-stream",
                       "X-Ultron-Token": token, "X-Ornekleme": "16000"})
    y = b.getresponse()
    govde = json.loads(y.read() or b"{}")
    b.close()
    return y.status, govde


def ozet(ad, degerler):
    if not degerler:
        return f"  {ad:<26} —"
    return (f"  {ad:<26} ort {statistics.mean(degerler):5.2f} sn · "
            f"en az {min(degerler):5.2f} · en çok {max(degerler):5.2f}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    model = sys.argv[1] if len(sys.argv) > 1 else "qwen3:4b-instruct"
    tekrar = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    if not ollama.sunucu_ayakta_mi(URL):
        print("Ollama kapalı — önce Ollama'yı başlat.")
        return 1

    print(f"Model: {model} · tekrar: {tekrar}\nDeneme sesleri üretiliyor…")
    sesler = []
    for c in CUMLELER:
        mp3 = speech.mp3_uret(c)
        if not mp3:
            print("Deneme sesi üretilemedi (edge-tts ve gTTS ikisi de düştü).")
            return 1
        sesler.append((c, pcm16k(mp3)))

    ollama.ollama_chat([{"role": "user", "content": "merhaba"}], ollama_url=URL,
                       model=model, keep_alive="10m")      # ısınma — ölçüme girmesin
    speech.mp3_uret("ısınma")

    stt, llm, tts, uc = [], [], [], []
    yanlis = 0
    motor = SohbetMotoru(model)
    sunucu = canli_konus.CanliKonusSunucusu(canli_konus.CanliOturum(motor), port=0)
    if not sunucu.baslat():
        return 1
    try:
        for i in range(tekrar):
            for beklenen, pcm in sesler:
                (metin, kaynak, hata), t = sure(speech.pcm_yaziya_cevir, pcm, 16000)
                stt.append(t)
                if (metin or "").lower() != beklenen:
                    yanlis += 1
                    print(f"  STT [{kaynak}] '{beklenen}' → '{metin}' {hata or ''}")
                sonuc, t = sure(motor.process, metin or beklenen)
                llm.append(t)
                _, t = sure(speech.mp3_uret, sonuc.final_output)
                tts.append(t)
                (durum, govde), t = sure(konus_istegi, sunucu.port, sunucu.token, pcm)
                uc.append(t)
                if i == 0:
                    print(f"  '{beklenen}' → {durum} · {(govde.get('cevap') or '')[:70]}")
    finally:
        sunucu.durdur()

    print("\nSonuç:")
    print(ozet("STT (konuşma → yazı)", stt))
    print(ozet("Sohbet modeli", llm))
    print(ozet("TTS (yazı → mp3)", tts))
    print(ozet("Adımların toplamı", [a + b + c for a, b, c in zip(stt, llm, tts)]))
    print(ozet("/api/konus uçtan uca", uc))
    print(f"  STT doğruluğu: {len(stt) - yanlis}/{len(stt)} birebir")
    print("Not: telefonda buna ~0,9 sn sessizlik bekleme ve ağ süresi eklenir.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
