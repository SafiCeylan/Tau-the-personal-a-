import json
import os
import shutil
import subprocess
import threading
import time
from urllib.parse import urlparse

try:
    import requests
except ImportError:
    requests = None


# 🕒 MODELİ BELLEKTE TUT. Ollama'nın varsayılanı 5 dakikadır; bu süre dolunca
# model bellekten atılır ve sonraki ilk cümle yüklemeyi bekler.
# ÖLÇÜLDÜ (21 Eyl 2026, RTX 3050 4 GB): qwen2.5:7b soğuk yükleme **11,7 sn**,
# qwen2.5:3b **2,8 sn**. Yani 5 dakikada bir konuşan kullanıcı her seferinde
# bu bedeli ödüyordu. 30 dakika, "arada bir soru soruyorum" kullanımını
# tamamen kapsar. Bellek sıkışırsa config'ten kısaltılabilir (`ollama_keep_alive`).
VARSAYILAN_KEEP_ALIVE = '30m'


# ⚡ ULTRON AÇIKKEN MODEL HAZIR BEKLESİN.
# ÖLÇÜLDÜ (2 Kas 2026, qwen3:4b-instruct, RTX 3050 4 GB): soğuk ilk cevap
# **26,8 sn** (15,8 sn yükleme + 10,2 sn ilk işlem), sıcak cevap **~1 sn**.
# Telegram'ı aralıklı kullanan biri 30 dakika dolduğu için neredeyse her ilk
# komutta bu bedeli ödüyordu; arşivde 54 tur Ollama zaman aşımı/bağlantı
# hatasıyla bitti. Çözüm: Ultron açıkken süresiz tut (-1), açılışta ısıt
# (`modeli_isit`), tamamen kapanınca bırak (`modeli_birak`) — ekran kartı
# oyunlara kalsın. Eski davranış için config: `"ollama_hazir_tut": false`.
def keep_alive_sec(config: dict = None):
    """Çağrılarda gönderilecek keep_alive: hazır tutma açıksa -1 (süresiz)."""
    config = config or {}
    if config.get('ollama_hazir_tut', True):
        return -1
    return config.get('ollama_keep_alive') or VARSAYILAN_KEEP_ALIVE


# 🛟 HATA METNİ CEVAP GİBİ GÖRÜNMESİN. Eskiden "Ollama hatası:
# HTTPConnectionPool(host=...) Read timed out" kullanıcıya cevap olarak
# gidiyor ve arşive öyle yazılıyordu. Tüm Ollama hataları bu önekle başlar;
# `hata_mesaji_mi` LLM katmanının bunu cevap saymamasını sağlar.
HATA_ONEKI = "⚠️ Yerel model (Ollama)"
ULASILAMIYOR = (f"{HATA_ONEKI} şu an yanıt vermiyor. Uygulama, tuş, ses ve ekran "
                "komutları çalışmaya devam ediyor; sohbet için biraz sonra tekrar dene.")


def hata_mesaji_mi(metin) -> bool:
    return isinstance(metin, str) and metin.startswith(HATA_ONEKI)


def _yerel_mi(ollama_url: str) -> bool:
    return (urlparse(ollama_url).hostname or '') in ('127.0.0.1', 'localhost', '::1')


def sunucu_ayakta_mi(ollama_url='http://127.0.0.1:11434', zaman_asimi=1.5) -> bool:
    if requests is None:
        return False
    try:
        return requests.get(f"{ollama_url.rstrip('/')}/api/version",
                            timeout=zaman_asimi).ok
    except Exception:
        return False


def _ollama_exe():
    yol = shutil.which('ollama')
    if yol:
        return yol
    aday = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Ollama', 'ollama.exe')
    return aday if os.path.exists(aday) else None


_BASLATMA_KILIDI = threading.Lock()


def sunucuyu_baslat(ollama_url='http://127.0.0.1:11434', bekle=15.0) -> bool:
    """Ollama kapalıysa `ollama serve`'ü pencere açmadan başlatır → ayakta mı.

    Yalnız YEREL adres için: uzak sunucuyu buradan başlatmanın yolu yok.
    Kilit: Telegram ve masaüstü aynı anda düşerse iki sunucu açılmasın."""
    if sunucu_ayakta_mi(ollama_url):
        return True
    if not _yerel_mi(ollama_url):
        return False
    with _BASLATMA_KILIDI:
        if sunucu_ayakta_mi(ollama_url):
            return True
        exe = _ollama_exe()
        if not exe:
            print("[Ollama] ollama.exe bulunamadı — başlatılamadı.")
            return False
        bayrak = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | \
            getattr(subprocess, 'DETACHED_PROCESS', 0)
        try:
            subprocess.Popen([exe, 'serve'], creationflags=bayrak, close_fds=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        except Exception as e:
            print(f"[Ollama] Başlatılamadı: {e}")
            return False
        son = time.monotonic() + bekle
        while time.monotonic() < son:
            if sunucu_ayakta_mi(ollama_url):
                print("[Ollama] Sunucu Ultron tarafından başlatıldı.")
                return True
            time.sleep(0.3)
        return False


def modeli_isit(config: dict) -> tuple:
    """Sunucuyu ayağa kaldırır ve modeli belleğe alır → (basarili, mesaj).

    Boş prompt yalnız yükler; ölçümdeki 10 sn'lik "ilk işlem" bedeli ancak
    gerçek bir üretimle ödenir, bu yüzden tek token ürettirilir."""
    config = config or {}
    if config.get('ai_provider', 'ollama') != 'ollama':
        return True, "Sağlayıcı Ollama değil — ısıtma atlandı."
    url = config.get('ollama_url', 'http://127.0.0.1:11434').rstrip('/')
    model = config.get('ollama_model', 'gemma3:4b')
    if not sunucuyu_baslat(url):
        return False, (f"{HATA_ONEKI} başlatılamadı. Sohbet cevapları gelmeyecek; "
                       "uygulama/tuş/ses komutları çalışır.")
    t0 = time.perf_counter()
    try:
        r = requests.post(f"{url}/api/generate", json={
            "model": model, "prompt": ".", "stream": False,
            "options": {"num_predict": 1},
            "keep_alive": keep_alive_sec(config),
        }, timeout=180)
        r.raise_for_status()
    except Exception as e:
        return False, f"{HATA_ONEKI} modeli yükleyemedi ({model}): {e}"
    return True, f"{model} {time.perf_counter() - t0:.1f} sn'de hazır."


def modeli_birak(config: dict):
    """Ultron tamamen kapanırken modeli bellekten bırakır (keep_alive=0).
    Çıkışı bekletmesin diye kısa zaman aşımı; hata yutulur."""
    config = config or {}
    if config.get('ai_provider', 'ollama') != 'ollama' or \
            not config.get('ollama_hazir_tut', True) or requests is None:
        return
    url = config.get('ollama_url', 'http://127.0.0.1:11434').rstrip('/')
    try:
        requests.post(f"{url}/api/generate", json={
            "model": config.get('ollama_model', 'gemma3:4b'), "keep_alive": 0,
        }, timeout=1.5)
    except Exception:
        pass

# 🧠 `think` ALANI VARSAYILAN OLARAK GÖNDERİLMEZ.
#
# ÖLÇÜLDÜ (22 Eyl 2026, Ollama 0.34, qwen3:4b — "düşünen/hibrit" model):
#   • hiçbir şey göndermeyince: model düşünüyor → ilk kelime **77 sn**, cevap 80 sn.
#   • `think: false`: düşünme alanı boş geliyor AMA model düşüncesini İNGİLİZCE
#     olarak CEVABIN İÇİNE yazıyor ("Okay, the user is feeling tired…").
#     Yani alan düşünmeyi kapatmıyor, sadece saklandığı yeri değiştiriyor.
#   • prompt sonuna `/no_think`: içerik temiz ama düşünce yine üretiliyor (774 krk).
# Üç yolun üçü de kötü → **hibrit düşünen modeller bu projeye uygun değil.**
# Düşünmeyen sürüm kullan (örn. `qwen3:4b-instruct`), o zaman bu alana hiç
# gerek kalmaz. Yine de denemek isteyen config'e `"ollama_dusunme": false/true`
# yazarak alanı açıkça gönderebilir.
def dusunme_alani(model: str = None, dusunme: bool = None) -> dict:
    """Config açıkça belirtmediyse BOŞ döner — `think` alanı gönderilmez."""
    if dusunme is None:
        return {}
    return {'think': bool(dusunme)}


def ollama_chat_stream(prompt, ollama_url='http://127.0.0.1:11434',
                       model='gemma3:4b', on_token=None, keep_alive=None,
                       dusunme=None, mesajlar=None):
    """
    Modern /api/chat endpoint'i ile STREAMING üretim.
    Her gelen parça için on_token(delta) çağrılır; tam metin döner.

    `mesajlar` verilirse (features/sohbet.py) GERÇEK çok turlu konuşma gider:
    sistem kişiliği + önceki turlar ayrı mesajlar olarak. Verilmezse eski yol:
    tek kullanıcı mesajı içinde zenginleştirilmiş prompt.
    """
    if requests is None:
        raise RuntimeError("'requests' kütüphanesi eksik.")

    url = f"{ollama_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "messages": mesajlar or [{"role": "user", "content": prompt}],
        "stream": True,
        # Düşük sıcaklık: küçük modellerde (3B-4B) Türkçe tutarlılığı artırır
        "options": {"temperature": 0.5, "top_p": 0.9},
        "keep_alive": keep_alive or VARSAYILAN_KEEP_ALIVE,
    }
    payload.update(dusunme_alani(model, dusunme))

    parcalar = []
    # Yeniden deneme yalnız bağlantı kurulurken olur — akış başladıktan sonra
    # tekrar istemek yarım cevabı iki kez yazdırırdı.
    with _dayanikli_post(url, ollama_url, payload, (10, 300), stream=True) as r:
        for line in r.iter_lines():
            if not line:
                continue
            try:
                data = json.loads(line)
            except Exception:
                continue
            delta = (data.get('message') or {}).get('content', '')
            if delta:
                parcalar.append(delta)
                if on_token:
                    on_token(delta)
            if data.get('done'):
                break
    return ''.join(parcalar)

def ollama_chat(mesajlar, ollama_url='http://127.0.0.1:11434', model='gemma3:4b',
                temperature=0.5, keep_alive=None, timeout=60, dusunme=None):
    """Akışsız /api/chat — Telegram ve motor içi sohbet cevabı.
    Dönüş `ollama_generate` ile aynı sözleşme: (metin, bağlam|None); hata
    metni `HATA_ONEKI` ile başlar."""
    if requests is None:
        return "Hata: 'requests' kütüphanesi eksik.", None
    payload = {
        "model": model,
        "messages": mesajlar,
        "stream": False,
        "options": {"temperature": temperature, "top_p": 0.9},
        "keep_alive": keep_alive or VARSAYILAN_KEEP_ALIVE,
    }
    payload.update(dusunme_alani(model, dusunme))
    try:
        cevap = _dayanikli_post(f"{ollama_url.rstrip('/')}/api/chat", ollama_url,
                                payload, timeout)
        metin = ((cevap.json() or {}).get('message') or {}).get('content', '')
        return metin.strip(), []
    except requests.exceptions.ConnectionError:
        return ULASILAMIYOR, None
    except requests.exceptions.Timeout:
        return (f"{HATA_ONEKI} {timeout} saniyede cevap vermedi. Komutlar çalışmaya "
                "devam ediyor; sohbet için biraz sonra tekrar dene."), None
    except Exception as e:
        print(f"[Ollama] Sohbet hatası: {e}")
        return ULASILAMIYOR, None


def ollama_json(prompt, sema, ollama_url='http://127.0.0.1:11434',
                model='qwen2.5:7b', timeout=180, keep_alive=None):
    """
    ŞEMAYA ZORLANMIŞ JSON üretimi (planner'ın omurgası).

    Ollama'nın `format` alanına bir JSON şeması verilirse model çıktıyı o şemaya
    UYMAYA ZORLANIR (grammar-constrained decoding). Serbest metin isteyip sonra
    JSON ayıklamaya çalışmaktan çok daha güvenilirdir: "plan üretti ama JSON
    bozuk" hata sınıfının tamamı ortadan kalkar.

    Sıcaklık 0: plan üretimi yaratıcılık değil, ayrıştırma işidir.

    Zaman aşımı sohbetten UZUN tutulur — 7B model soğuk başlangıçta uzun bir
    planı 60 saniyede yetiştiremeyebilir.

    Dönüş: (sozluk, hata_mesaji). Başarıda hata None'dır.
    """
    if requests is None:
        return None, "'requests' kütüphanesi eksik."

    url = f"{ollama_url.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": sema,
        "options": {"temperature": 0},
        "keep_alive": keep_alive or VARSAYILAN_KEEP_ALIVE,
    }

    try:
        cevap = _dayanikli_post(url, ollama_url, payload, timeout)
        ham = cevap.json().get('response', '')
    except requests.exceptions.ConnectionError:
        return None, "Ollama'ya bağlanılamadı (çalışıyor mu?)."
    except requests.exceptions.Timeout:
        return None, f"Ollama {timeout} saniyede cevap vermedi."
    except Exception as e:
        return None, f"Ollama hatası: {e}"

    try:
        return json.loads(ham), None
    except Exception as e:
        # Şema zorlamasına rağmen bozuk çıktı — model şemayı desteklemiyor olabilir
        return None, f"JSON ayrıştırılamadı: {e} — ham çıktı: {ham[:200]}"


def ollama_generate(prompt, ollama_url='http://127.0.0.1:11434', model='gemma3:4b',
                    context=None, temperature=0.5, keep_alive=None,
                    num_predict=None, bicim=None, timeout=60, dusunme=None):
    """
    Ollama API'sine istek gönderir ve cevabı döner.

    Args:
        prompt (str): Kullanıcı girdisi
        ollama_url (str): Ollama sunucu adresi
        model (str): Kullanılacak model adı (örn: llama3, mistral)
        context (list): Konuşma bağlamı (hafıza için)
        temperature (float): Düşük değer (0.3-0.6) küçük modellerde tutarlılığı
            artırır, saçmalama/şahıs karışıklığını azaltır.

    Returns:
        str: Modelin cevabı
    """
    if requests is None:
        return "Hata: 'requests' kütüphanesi eksik. Lütfen `pip install requests` komutunu çalıştırın."

    url = f"{ollama_url.rstrip('/')}/api/generate"

    secenekler = {"temperature": temperature, "top_p": 0.9}
    if num_predict:
        # Üretilecek token tavanı. Sınıflandırma gibi KISA çıktılarda model
        # bazen açıklama eklemeye devam eder; her fazladan token doğrudan
        # bekleme süresidir (7b bu makinede ~10 token/sn).
        secenekler["num_predict"] = int(num_predict)

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": secenekler,
        "keep_alive": keep_alive or VARSAYILAN_KEEP_ALIVE,
    }
    if bicim:
        payload["format"] = bicim
    payload.update(dusunme_alani(model, dusunme))

    if context:
        payload["context"] = context

    try:
        response = _dayanikli_post(url, ollama_url, payload, timeout)
        data = response.json()

        # Ollama /api/generate endpoint'i 'response' anahtarı döner
        if 'response' in data:
            return data['response'], data.get('context', [])
        else:
            return f"{HATA_ONEKI} beklenmeyen format döndü: {list(data.keys())}", None

    except requests.exceptions.ConnectionError:
        return ULASILAMIYOR, None
    except requests.exceptions.Timeout:
        return (f"{HATA_ONEKI} {timeout} saniyede cevap vermedi. Komutlar çalışmaya "
                "devam ediyor; sohbet için biraz sonra tekrar dene."), None
    except Exception as e:
        print(f"[Ollama] Hata: {e}")
        return ULASILAMIYOR, None


def _dayanikli_post(url, ollama_url, payload, timeout, **kw):
    """POST + tek yeniden deneme. Bağlantı yoksa sunucu başlatılıp, 5xx'te
    1 sn beklenip bir kez daha denenir. Zaman aşımı TEKRARLANMAZ — kullanıcıyı
    iki kat bekletir. Başarısızlıkta istisna yükselir (çağıran mesajı seçer)."""
    for deneme in (1, 2):
        try:
            cevap = requests.post(url, json=payload, timeout=timeout, **kw)
        except requests.exceptions.ConnectionError:
            if deneme == 1 and sunucuyu_baslat(ollama_url):
                continue
            raise
        if cevap.status_code >= 500 and deneme == 1:
            print(f"[Ollama] {cevap.status_code} — 1 sn sonra yeniden deneniyor.")
            time.sleep(1)
            continue
        cevap.raise_for_status()
        return cevap
