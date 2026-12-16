# 🔴 CLAUDE.md — ULTRON Neural Core | Proje Hafızası

> Bu dosya, Claude ile her oturuma hızlı başlamak içindir.
> **Her gün sonunda "Oturum Günlüğü" + "Durum" bölümleri güncellenir.**

---

## 📌 Kimlik

| | |
|---|---|
| **Proje** | ULTRON Neural Core v3.0 (eski adı TAU) — native PyQt5 masaüstü AI asistanı |
| **Yol** | `C:\Users\memoc\OneDrive\Desktop\Projeler\tau` |
| **Geliştirici** | Mehmet Safi Ceylan (SafiCeylan / memoc) |
| **Yığın** | Python + PyQt5 (QPainter, web view YOK) + SQLite + Ollama |
| **Varsayılan model** | Ollama **`qwen3:4b-instruct`** (22 Eyl'de ölçülerek seçildi — bkz. Durum). Kurulu ama kullanılmayanlar: `qwen2.5:7b` (yavaş, 4 GB VRAM'e sığmıyor), `qwen2.5:3b`, `qwen3:4b` (düşünen sürüm, elendi). Prompt kuralları küçük modele göre yazılı — **gevşetilmemeli** |
| **Çalıştırma** | `python main.py` · `start_tau.bat` · exe: **`C:\Users\memoc\UltronApp\ULTRON\ULTRON.exe`** (OneDrive DIŞINDA — masaüstü/Başlat menüsü/Başlangıç kısayolları buraya bakar) |
| **Otomatik başlatma** | Başlangıç klasöründeki kısayol `--tray` argümanıyla çalışır → pencere açılmaz, doğrudan sistem tepsisine iner |
| **Diğer dokümanlar** | `KOMUTLAR.md` (kullanıcı kopya kağıdı) · `KURULUM.md` · `README.md` |

---

## 🏗️ Mimari

```
main.py  ── tek-kopya kilidi (QLocalServer) → DatabaseManager → TauMainWindow
   │
   ▼
ui/tau_window.py  ── pencere + tray + TÜM worker thread'ler
   │   AIWorkerThread / StreamWorkerThread / EngineWorkerThread
   │   WakeWordThread / ListenWorkerThread / TelegramWorkerThread / FuncWorkerThread
   │   AssistantController  ← UI ile çekirdek arasındaki köprü
   ▼
core/engine.py  UltronCoreEngine.process()  ── 14 KATMANLI ARDIŞIK BORU HATTI
   │
   L1 InputCapture → L2 Normalization → L3 IntentAnalyzer → L4 EntityExtraction
   → L5 MemoryContext (RAG) → L6 SecurityAnalyzer → L7 TaskPlanner → L8 ToolSelection
   → L12 ExecutionEngine → L9 PromptGenerator → L10 LLMCore → L11 ActionPlanner
   → L13 ResultChecker → L14 ResponseBuilder
   │
   ▼
features/*  ── yetenek modülleri (aşağıdaki haritaya bak)
database/bilgiler.db (SQLite)
```

**Akışın iki modu var:**
- **Masaüstü:** `process(allow_llm=False)` → `enriched_prompt` bırakılır, UI `StreamWorkerThread` ile cevabı akıtır (streaming imleç).
- **Telegram / zamanlanmış görev:** `process(allow_llm=True)` → LLM cevabı engine içinde üretilir, `final_output` hazır gelir.

**Deterministik önce, LLM sonra:** Bir komut regex/execution katmanında karşılanıyorsa LLM'e HİÇ gitmez. Regex kaçırırsa `features/llm_intent.py` devreye girer (LLM sınıflandırıcı). O da bulamazsa serbest sohbet.

---

## 📁 Dosya Haritası

```
main.py                      Giriş noktası + tek kopya kilidi (ULTRON_NEURAL_CORE_SINGLE_INSTANCE)
core/
  engine.py                  14 katmanı sırayla çalıştırır; update_config() ile canlı ayar
  context.py                 UltronContext — katmanlar arası taşınan tek veri nesnesi
  paths.py                   📁 TEK veri dizini (%APPDATA%\ULTRON) + eski konumdan göç
  tools.py                   🧰 ARAÇ DEFTERİ — Arac / AracSonuc / DEFTER (Faz 0)
  builtin_tools.py           24 yeteneğin araç kaydı (eski if/elif zinciri buraya taşındı)
  planner.py                 🧠 PLANNER (Faz 1) — cümleyi göreve böler, YÜRÜTMEZ
  plan_executor.py           ▶️ Görev kuyruğunu işler, koşulları çözer, onay bekletir
  context_manager.py         🧭 CONTEXT MANAGER (Faz 2) — "onu gönder" hangi dosya?
  recovery.py                🛟 RECOVERY ENGINE (Faz 4) — başarısızlıkta alternatif üretir
  aliases.py                 🧠 TAKMA ADLAR (Faz 3) — "patronum" → Ahmet Kaya
  world_state.py             🌍 WORLD STATE (Faz 6) — ne açık, pil, internet
  reflection.py              🔍 REFLECTION (Faz 8) — kanıt kontrolü + halüsinasyon freni
  ajan.py                    🤖 AJAN (15 Eki) — regex'in bıraktığını model + defterdeki
                             araçlarla yapar; her çağrı SecurityAnalyzer'dan geçer,
                             riskli araçta durup onay kartına devreder
  layers/pipeline_layers.py  14 katmanın tamamı (intent regex'leri burada; execution
                             artık deftere dağıtım yapıyor, ~260 satır zincir kalktı)
  layers/routine_engine.py   Modlar/rutinler (çalışma modu, dinlenme modu…)
  layers/self_reflection.py  Öz-değerlendirme
  interaction/               AIP — ULTRON Interaction Engine (fare/klavye SON çare)
    decision_engine.py       Fallback zinciri + capability_cache.json
    level1_native.py         URI / AppID ile doğrudan (en makbul yol)
    level2_uia.py            pywinauto UI Automation
    level4_input.py          ODAK KORUMALI klavye (en son çare)
features/
  llm_gateway.py             LLM sağlayıcı seçimi — TEK KAPI (UI'dan bağımsız)
  llm_intent.py              Regex'in kaçırdığını LLM ile sınıflandırır (Ollama yoksa None).
                             Ajan açıkken ÇALIŞMAZ (aynı işi ajan yapıyor)
  ajan_saglayici.py          🤖 Ajan sağlayıcıları: Ollama /api/chat tools + Claude (anthropic
                             SDK). `saglayici_sec` → kapali / yerel / hibrit
  ses_kapisi.py              🎙️ Mikrofondan duyulan ORTAM konuşması (TV) eylem tetiklemez
  sesli_onay.py              🎙️ Onay kartına sözle cevap (evet/hayır kuralı + sesli soru)
  sesli_takip.py             🎙️ "ne dedin" / "bir daha" / "biraz daha kıs" — önceki tura dayanan cümle
  memory_rag.py              Mesaja EN ALAKALI hafızaları getirir (offline skor + ops. embedding)
  chat_learning.py           🧠 ÖĞRENME KATMANI — geçmiş sohbet arşivi (ayrı ogrenme.db):
                             FTS5 geri çağırma · örüntü çıkarımı · düzeltmeden öğrenme
                             · ruh hâli damgası (tur ile aynı satırda)
  suggestions.py             💡 ÖNERİ MOTORU — örüntüyü "kurayım mı?" sorusuna çevirir
                             (zamanlanmış görev / kısayol). Kararlar oneriler.json'da.
  custom_shortcuts.py        Kullanıcının canlı eklediği özel kısayollar (JSON)
  confirmed_executor.py      Onaylanan komutu DOĞRU modüle yönlendirir (WA/mail/sistem)
  quick_tools.py             Hesap makinesi (AST, eval YOK) · saat/tarih · sayaç · notlar
  actions/system_control.py  Ses, uygulama aç/kapat, süreç, telemetri, UWP (shell:AppsFolder),
                             pencere odaklama/listeleme (`pencereye_gec`, EnumWindows)
  actions/media_deep.py      🎵 WinRT medya oturumu (çalan şarkı) + Spotify URI + lrclib sözler
  background_apps.py         📱 Arka plan uygulama listesi + numarayla/isimle kapatma.
                             Katil SADECE açık kapatma komutuyla çalışır (tuzaklara bak)
  screen_watcher.py          👁️ Ekranda metin belirince/kaybolunca uyarır (OCR + pencere başlığı)
  finance_tracker.py         💰 Harcama kaydı + bütçe özeti. Para KURUŞ (INTEGER) saklanır,
                             Türkçe binlik ayracı özel ayrıştırılır (tuzaklara bak)
  proactive_events.py        🔔 Yaklaşan takvim etkinliği + mola uyarısı. `_autonomous_tick`'ten
                             çağrılır; mola sayacı GERÇEK hareketsizliğe bakar (GetLastInputInfo)
  webhook_api.py             🌐 Yerel HTTP API (iOS Kısayollar / Tasker / Home Assistant)
  canli_konus.py             🎙️ CANLI KONUŞ: telefona sesli konuşma sayfası sunan HTTP sunucusu.
                             YALNIZ 127.0.0.1 (`tailscale serve` taşır), token bellekte.
                             `CanliOturum` çok turlu; onay/teklif sesle. Sayfa: `canli_konus_sayfa.py`
  actions/whatsapp_control.py  whatsapp://send + UIA "Gönder" + odak korumalı Enter + doğrulama
  email_control.py           Gmail SMTP + email_kisiler rehberi
  telegram_bridge.py         Saf requests long-polling (kütüphanesiz), whitelist, inline onay
  speech.py                  TTS (edge-tts tr-TR-AhmetNeural varsayılan) + STT (Google, internet
                             yoksa Vosk) + wake word kararı (`uyandirma_sonucu_mu`) +
                             Telegram sesli not üretimi (`sesli_yanit_dosyasi_uret`) +
                             Canlı Konuş mp3'ü bellekte (`mp3_uret`); edge düşerse gTTS
  mic_devices.py             🎙️ Mikrofon seçimi: hoparlör kaydı (Stereo Karışımı) ASLA mikrofon
                             sayılmaz, aygıt ADIYLA saklanıp o anki numaraya çözülür
  duplex.py                  🎙️ CANLI SESLİ SOHBET OTURUMU — durum makinesi (saf mantık):
                             kapatma kuralı, sessizlik/hata sayacı, süre tavanı. Arayüz
                             yalnız olay bildirir, kararı buradan alır.
  briefing.py                Sabah brifingi (hava + döviz + hatırlatmalar)
  scheduler.py               zamanli_gorevler tablosu + akşam raporu
  auto_memory.py             "en sevdiğim dizi Dark" gibi cümlelerden otomatik hafıza
  file_finder.py             Klasör+tür+isim ile dosya bulma (SADECE üst seviye, os.listdir)
  file_index.py              📇 Tüm PC'yi indeksler (alt klasörler dahil, ayrı file_index.db)
  file_send.py               📎 "bul ve gönder" beyni: ayrıştırma + Telegram/mail/WhatsApp hedefleri
  clipboard_tools.py         Pano oku/özetle/çevir/açıkla
  web_search.py              Wikipedia + DDG Instant Answer + Google News RSS
  screenshot_tool.py         mss ile ekran görüntüsü
  mood.py                    Ağırlıklı TR duygu sözlüğü + olumsuzlama + emoji
  ollama.py / gemini.py / kobold.py / tau_backend.py   LLM sağlayıcıları
ui/
  tau_window.py              Ana pencere + tüm thread'ler + AssistantController (~70 KB, en büyük dosya)
  components/                chat_view, sidebar, settings_view, stats_view, mood_view,
                             memory_view, reminders_view, modes_view, ultron_focus_view,
                             floating_avatar (masaüstü avatarı + hızlı eylem barı),
                             floating_chat_bubble
  focus_web/avatar.html      Avatarın 3D WebGL sahnesi (three_core.js; durum
                             `window.ultronCoreState` ile verilir)
  styles/theme.py            ULTRON kırmızı tema (#ff1a26 / #060305)
  ai_core_widget.py          QPainter holografik çekirdek animasyonu
database/schema.sql          bilgiler · kategoriler · sohbet_gecmisi · ogrenme_metrikleri ·
                             memory · hatirlatmalar · custom_routines · ruh_hali_gecmisi ·
                             zamanli_gorevler · notlar
archive/                     Ölü modüller ve eski web-view arayüzler (kullanılmıyor)
scripts/ses_testi.py         🎙️ MİKROFONSUZ ses ölçümü: edge-tts (2 ses × 3 hız) → wake word +
                             Google/Vosk STT → niyet. Ağ ister, ~5 dk. Ses kodu değişince çalıştır.
scripts/canli_gecikme.py     ⏱️ Canlı konuşma gecikmesi: edge-tts cümle → STT / model / TTS ayrı
                             + /api/konus uçtan uca. config.json okumaz (model argüman).
tests/ses_ornekleri/         Çevrimdışı Vosk testlerinin WAV kayıtları (`--ornek-kaydet` üretir)
tests/test_olu_referans.py   AST ile sınıfta TANIMSIZ `self._x` çağrılarını yakalar (Qt yutar!)
```

---

## 🎯 Intent Listesi (`pipeline_layers.py`)

`PLAY_MUSIC` · `MEDIA_CONTROL` · `SYSTEM_CONTROL` · `SET_VOLUME` · `WEB_SEARCH` · `WEATHER` ·
`CURRENCY` · `CREATE_REMINDER` · `SCHEDULE_TASK` · `WHATSAPP_MESSAGE` · `EMAIL_MESSAGE` ·
`FILE_TRANSFER` · `FILE_INDEX` · `FILE_SEARCH` · `FILE_OPERATION` · `SCREENSHOT` · `CLIPBOARD` ·
`FOCUS_MODE` · `NOTE_TAKE` · `TIMER` · `CALCULATOR` · `TIME_DATE` · `KEYBOARD_INPUT` ·
`SCREEN_READ` · `SCREEN_SELECT` · `SCREEN_CLICK` · `SCREEN_WATCH` · `DUPLEX_VOICE` ·
`WINDOW_FOCUS` · `CALENDAR` · `MORNING_BRIEFING` · `EVENING_REPORT` · `ANALYSIS_REPORT` ·
`LEARNING_REPORT` · `FINANCE_TRACK` · `REPEAT_LAST` (motor 2.6, regex dışı) · `GENERAL_CONVERSATION`

> **Sıra önemlidir.**
> • `LEARNING_REPORT` ("ne öğrendin", "şunu unut: …", "önerilerin", "1. öneriyi uygula")
>   dosya niyetinden ÖNCE bakılır — "öğrendiklerini göster" cümlesindeki "göster"
>   fiili dosya aramasına benziyor.
> • `WINDOW_FOCUS`, `FILE_TRANSFER`'dan ÖNCE gelir — "Telegram'a geç" dosya gönderme
>   niyetine benziyor ve oraya düşüyordu. Kapı dar (`pencere_odak_niyeti_mi`): hedef ya
>   "pencere" kelimesi taşır ya da BİLİNEN bir uygulamadır. Yoksa "şarkıyı geç" de
>   pencere komutu sayılırdı.
> • `FILE_SEARCH`, `SYSTEM_CONTROL`'dan ÖNCE gelmeli (yoksa "pdf aç" uygulama açmaya çalışır).
> • `FILE_TRANSFER`, `WHATSAPP_MESSAGE`/`EMAIL_MESSAGE`'dan ÖNCE bakılır — "staj raporunu
>   anneme mail at" ikisine birden benziyor. Çakışmayı `dosya_niyeti_coz` çözer: cümlede
>   güçlü dosya sinyali yoksa (dosya/tür/numara/klasör kelimesi) karar **indekse** sorulur;
>   eşleşme yoksa niyet ALINMAZ ve mesaj akışı bozulmaz. `:` veya "mesaj" geçen cümleler
>   zaten dosya komutu sayılmaz.
> • `SCREEN_WATCH` ve `DUPLEX_VOICE`, `MEDIA_CONTROL`'den ÖNCE bakılır. İkisi de çok
>   kelimeli açık kalıplar; medya komutu çalamazlar. Tersi doğru değildi (bkz. tuzaklar:
>   "Medya listesine çıplak fiil yazma").
>
> **Sıra testle kilitli:** `tests/test_intent_routing.py` — cümle → beklenen niyet
> tablosu. Yeni kalıp eklerken başkasının cümlesini çalıyorsan orada görürsün.

---

## ⚙️ Config (`config.json` — git'te YOK, `config.example.json`'dan kopyalanır)

`ai_provider` · `ollama_url` · `ollama_model` · `ollama_keep_alive` (vars. 30m) ·
`ollama_dusunme` (qwen3 vb. için, vars. kapalı) · `duplex_max_sessizlik` / `duplex_max_hata` /
`duplex_max_dakika` · `gemini_api_key` · `tau_backend_url` ·
`smtp_user` / `smtp_pass` · `telegram_token` / `telegram_chat_id` ·
`tts_enabled` / `tts_engine` (edge|gtts|sapi) · `wake_enabled` ·
`mic_device_name` (esas) / `mic_device_index` (yedek) · `telegram_voice_reply` (varsayılan açık) ·
`llm_intent_enabled` · `reminder_lead_minutes` ·
`webhook_enabled` / `webhook_port` / `webhook_token` ·
`canli_konus_acik` (vars. açık) / `canli_konus_port` (8898) / `canli_konus_adres` (boşsa
Tailscale'den okunur) · `inisiyatif_acik` (vars. açık) ·
`ajan_modu` (kapali|yerel|hibrit, vars. **kapali**) · `ajan_max_adim` (5) ·
`claude_api_key` (boşsa `ANTHROPIC_API_KEY`) · `claude_model` (vars. `claude-opus-5-5`) ·
`claude_effort` (vars. `low` — gecikme) · `ajan_num_ctx` (8192) · `ajan_zaman_asimi` (90 sn)

Git izlemesinde OLMAYAN dosyalar: `config.json`, `user_data.json`, `app_cache.json`,
`capability_cache.json`, `bilgiler.db`, `models/` (Vosk TR modeli ~50MB), `dist/`, `build/`.

---

## 🚨 ÖNEMLİ TUZAKLAR (acı çekerek öğrenildi — tekrar düşme)

| Konu | Kural |
|------|-------|
| **Testler** | Artık `tests/safety.py` zırhı var (27 Tem): OS'a dokunan son adım (subprocess, pycaw, keybd_event, psutil.kill, startfile, webbrowser) taklitle değiştirilir. **Yeni test modülü açarken `setUpModule`'de zırhı kurmayı unutma** — yoksa test gerçekten Chrome kapatır, ses değiştirir. |
| **PyInstaller** | 23 Tem'de OneDrive içindeki `dist` kilitlenip PermissionError verdi → `--distpath C:\Users\memoc\UltronApp --workpath C:\Users\memoc\ultron_build_tmp` ile dışarı alınmıştı. 25 Tem'de tekrar proje içi `dist/`'e derlendi ve sorun çıkmadı. Kilit hatası alırsan yolu yine dışarı taşı. |
| **Uygulama yeri** | 27 Tem'de exe **OneDrive dışına** taşındı: `C:\Users\memoc\UltronApp\ULTRON` (~371 MB). Sebep: OneDrive "İsteğe Bağlı Dosyalar" exe'yi buluta çekerse açılışta otomatik başlatma kırılır. Derleme hâlâ proje içi `dist/`'e çıkar → **derledikten sonra yeni klasörü UltronApp'e taşımayı unutma**, yoksa kısayollar eski sürüme bakar. |
| **exe verisi taşınması** | `pyinstaller --noconfirm` COLLECT'ten önce `dist/ULTRON`'u **komple siler** — exe'nin `_internal` içindeki `config.json`/`bilgiler.db`/`file_index.db` her derlemede yok olur. Taşıdıktan sonra proje kökünden yeniden kopyala (`config.json` exe'nin YANINA, DB'ler `_internal` içine). Kalıcı çözüm: veriyi `%APPDATA%\ULTRON`'a al — **henüz yapılmadı.** |
| **dist boyutu** | Derleme çıktısı ~375 MB. `build/` (~71 MB) hâlâ OneDrive içinde. Git'te değil (`.gitignore`). |
| **Dosya indeksi** | `file_index.db` (~47 MB, 134k dosya) telefondan erişilebilir. Sır taşıyan dosyalar (`GIZLI_ADLAR`/`GIZLI_UZANTILAR`/`GIZLI_KALIPLAR`) indekse HİÇ girmez — bu listeyi zayıflatma. Yeni kök klasör eklerken AppData/Program Files'ı asla ekleme. |
| **Kanal ayrımı** | Dosya arama sonuçları `kanal` başına tutulur (`desktop` / Telegram chat_id). `engine.process(..., kanal=)` geçilmezse telefondaki "2'yi gönder" masaüstünde yapılmış aramanın dosyasını gönderir. |
| **PyInstaller excludes** | sklearn/scipy/pandas/networkx ortamdan sızıp 1GB yapıyordu → excludes. Ama **setuptools DIŞLANAMAZ** (pygame pkg_resources → jaraco çöker). |
| **exe verisi** | exe kendi `_internal` klasöründe yaşar — config/DB python sürümüyle **paylaşılmaz**. |
| **aiodns** | `aiodns 4.0.0` Windows'ta "Could not contact DNS servers" ile edge-tts'i kırar. **requirements'a EKLEME.** |
| **Klasör yolları** | Masaüstü/Belgeler/Resimler OneDrive'da ve **yerelleştirilmiş adlı** ("Belgeler"). Ev dizini varsayma → registry `User Shell Folders`'tan çöz. |
| **Türkçe kesme işareti** | Tek tırnak alıntı SAYILMAZ ("pdf'i", "masaüstündeki'deki") — alıntı regex'ini kandırır. |
| **Wake word** | Vosk sözlüğünde "ultron" YOK → gramer `["hey ultra","ultra","[unk]"]` ile fonetik komşudan yakalanıyor. |
| **Mikrofon** | BT kulaklık "Invalid number of channels" (PaError -9998) verebilir → sistem varsayılanına fallback, dinleyici çökmemeli. |
| **Tek kopya** | Tray'de yaşayan eski kopya + yeni kopya aynı Telegram botunu dinleyince "Conflict: terminated by other getUpdates". Kilit `main.py`'de. |
| **PowerShell commit** | Çok satırlı commit mesajında here-string bozulur → `git commit -F dosya` kullan. |
| **Küçük model** | qwen2.5:3b eylemi yapmış gibi rol yapar. PromptGenerator'daki katı kurallar ("ASLA yapmış gibi anlatma") silinmemeli. |
| **Planner sırası** | Planner, ExecutionEngine'den **ÖNCE** çalışır. Sonraya koymak işe yaramaz: canlı testte "önce hava durumuna bak, sonra dövizi söyle, **en son not al**" cümlesini regex `NOTE_TAKE` sanıp içeriği "al" olan saçma bir not kaydetti ve "başarılı" saydığı için planner kapısı hiç açılmadı. **Çok adımlı cümlede tek intent'in kazanması zaten hatadır.** |
| **Planner gecikmesi** | qwen2.5:7b bir plan için ~25 sn harcıyor. Kapı (`cok_adimli_olabilir`) yalnızca açık sıralama/koşul ifadesinde ("sonra", "bulamazsan", "önce") açılır. **Virgülü tetikleyici yapma** — "iyi günler, nasılsın" planlamaya girer. Plan BİR KEZ üretilir; her adımdan sonra LLM'e dönülmez (4 adım = 2 dakika olurdu). |
| **Bağlam ikamesi** | Context Manager referansı METİN İKAMESİYLE çözer ("onu gönder" → "ULTRON.spec dosyasını gönder"), çünkü tüm araçlar ham cümlede regex çalıştırıyor. Dosya ikamesine **"dosyasını" eki şart**: çıplak dosya adı hiçbir dosya aracına gitmiyor, `SYSTEM_CONTROL`'a düşüp "ULTRON.spec adlı uygulamayı aç" sanılıyor (canlı testte görüldü). |
| **Bağlam sessiz olamaz** | Her ikame kullanıcıya bildirilir (`_(bağlamdan: 'onu' → X)_`). Sessiz tahmin, yanlış dosyanın fark edilmeden gönderilmesi demektir. Bağlam bayatsa (15 dk) ÇÖZÜLMEZ — sorulur. |
| **"aç" fiili çakışması** | `file_send`'de `ac` işlemi var ama **yalnızca güçlü dosya sinyalinde** üretilir. Bu koşul kalkarsa "chrome aç" indekste chrome.exe bulup dosya açmaya kalkar ve uygulama başlatma bozulur. `tests/test_dosya_ac.py` bunu kilitler. |
| **sadelestir & Türkçe** | `file_send` kalıpları `file_index.sadelestir()` ÇIKTISI üzerinde çalışır: `aç`→`ac`, `göster`→`goster`. **Kalıplara Türkçe harf yazma, eşleşmez.** (`_ARAMA_FIILLERI` içindeki `'göster'` bu yüzden ölü kalıp — düzeltilirse "göster" komutu yeni davranış kazanır, bilerek dokunulmadı.) Çıplak `ac` alt dizisi "ihtiyac"/"acele" içinde geçtiği için kelime sınırı (`\bac\b`) şart. |
| **"başarılı" ≠ "hedefe ulaştı"** | `AracSonuc` üç sinyal taşır: `islendi` (üstlendim mi), `basarili` (düzgün çalıştım mı), `hata_tipi` (hedefe ulaştım mı). **"Dosya bulunamadı" BAŞARILI bir çıktıdır** — `ui/tau_window.py` mesajı sadece `execution_success=True` iken gösterir; başarısız yaparsan mesaj kaybolur ve cevabı LLM üretir → Ultron olmayan dosyayı bulmuş gibi anlatır. Kurtarma `hata_tipi`'ne bakar. Motorda **başarıyı aşağı çekme** (`kurtarma.basarili or ctx.execution_success`). |
| **Kurtarma riskli araç çalıştıramaz** | `core/recovery.py` yalnızca `RISK_GUVENLI` araç çağırır. "Gönderim başarısız, tekrar deneyeyim" aynı dosyayı iki kez göndermektir. Riskli araç başarısızsa kurtarma sadece TEŞHİS yapar (`teshis=True`) — bulur, gösterir, kararı kullanıcıya bırakır. |
| **Yansıma sonucu tersine çevirmez** | `core/reflection.py` yalnızca KESİN kanıtla (dosya diskte yok) başarıyı başarısıza çevirir; belirsizlikte sadece not düşer. Belirsiz kanıtla "aslında olmadı" demek, çalışan işi başarısız göstermektir — hiç kontrol etmemekten kötü. **Doğrulayıcı listesine "belki" niteliğinde kanıt EKLEME.** |
| **Yansıma LLM'e sormaz** | "Gerçekten oldu mu?" sorusunu modele sormak işe yaramaz: eylemi uyduran model kontrolü de uydurur. Deterministik kanıt aranır (dosya var mı, kayıt DB'de mi). |
| **"Zaten açık" komutu iptal etmez** | World State yalnızca MESAJI değiştirir; başlatıcı yine çağrılır (Windows'ta mevcut pencereyi öne getirir). "Zaten açık" deyip hiçbir şey yapmamak kullanıcının komutunu sessizce yutmaktır — yanlış tespitte Ultron bozulmuş görünür. **Şüphedeysen işi yap.** |
| **İnternet kontrolü alan adıyla** | `internet_var_mi` ham IP'ye (8.8.8.8) bağlanmayı DENEMEZ: bu makinede ağ doğrudan IP'yi engelliyor, alan adı 0.05 sn'de geçiyor. İlk sürüm "internet YOK" dedi, oysa vardı. İnternet varken "yok" demek Ultron'un çalışan araçlardan vazgeçmesine yol açar. |
| **Takma adda bulanık eşleşme YASAK** | `core/aliases.py` yalnızca tam eşleşme + Türkçe yönelme eki çözer. Dosyada bulanık eşleşme yanlış dosya gösterir (rahatsız edici); **kişide yanlış insana mesaj gönderir (telafisi yok)**. `patron`, `patronumun`, `patronlar` → çözülmez. |
| **Takma ad sohbetten öğrenilmez** | Sadece açık öğretim ("X Y demek", "X = Y", "X aslında Y", "X Y'dir"). "Bugün patronla tartıştım, Ahmet sinirliydi" cümlesinden patron=Ahmet çıkarmak, bir gün yanlış kişiye mesaj göndermektir. **Kalıp eklerken "kullanıcı bunu kasten mi söyledi?" sorusunu geçmeli.** |
| **Rehber takma addan önce** | `kisi_coz`/`email_coz` önce rehbere bakar; takma ad SON ÇARE. Doğrudan kayıt daha açık bir niyettir. |
| **Kimlik onay kartında görünür** | `kimlik_zinciri()` onay kartına "patronuma → **Ahmet Kaya**" yazar. Bu süs değil güvenlik özelliğidir: kullanıcı onaylamadan önce KİMİN kastedildiğini görmeli. Kartlardan bu satırı kaldırma. |
| **Daraltma sahiplenmesi** | "Hangisi?" sorusuna gelen kısa cevap arama terimi sayılır — ama **yalnızca gerçekten dosya bulunursa**. Bulamazsa cümle sahiplenilmez, LLM'e düşer; yoksa "teşekkürler" arama sanılır ve kullanıcı sohbet edemez. Bayrak (`daraltma_bekliyor`) **başarısız denemede de düşer**: yoksa konuşma boyunca her kısa cümle arama terimi sanılır. |
| **Seçim numarası GENEL sıradır** | Sayfalamada 2. sayfa 11'den başlar. `sonuctan_sec` saklanan `offset`i düşer; düşmezse "12'yi gönder" **yanlış dosyayı gönderir** — sessiz ve tehlikeli. `tests/test_sayfalama.py` bunu kilitler. |
| **Gösterilen ≠ toplam** | `sonuclari_bicimle`'ye `toplam` geçilmezse gösterilen sayıyı toplam sanar. Önceden 26 eşleşmede "10 sonuç" yazıyor, kalan 16'yı gizliyordu. Yeni arama yolu ekleyeceksen `file_index.sonuc_sayisi()` ile toplamı da geçir. |
| **Gevşetmeyi indeks seçer** | Kurtarmanın "adı gevşet" adımı hangi kelimeyle arayacağına **indekse sorarak** karar verir. Saf metin sezgisi ("en uzun kelime") canlıda İKİ KEZ yanlış seçti: önce `dosyasını` (Türkçe ı, ASCII listeyle eşleşmedi), sonra `falan` (dolgu kelimesi, "staj"dan uzun). Zayıf kelime listesi ASCII yazılır, karşılaştırma `sadelestir()` çıktısında yapılır. |
| **indeks_ara neden var** | Kurtarmanın "adı gevşetip tekrar ara" adımı `dosya_ara`yı KULLANAMAZ (o klasör bazlı `file_finder`, indekse gitmez) ve `dosya_gonder`i de kullanamaz (RISK_ONAY). Bu yüzden salt-okunur `indeks_ara` aracı eklendi. |
| **os.startfile = çalıştır** | `.exe/.bat/.ps1/.msi/.lnk` "açmak" onları ÇALIŞTIRIR. `calistirilabilir_mi()` bunları yakalar, güvenlik katmanı CONFIRM verir. Onaylı çağrı `dosya_komutu_isle(..., onaylandi=True)` ile gelmeli — yoksa file_send tekrar onay ister ve **sonsuz onay döngüsü** olur. |
| **Öğrenme arşivi sızıntı yoludur** | `ogrenme.db` içeriği prompt'a, prompt da Telegram'a dönüyor. `SIR_KALIPLARI` (şifre/PIN/token) filtresi bu yüzden var — **zayıflatma**. `level4_input.pin_maskele` ile aynı gerekçe. |
| **Öğrenilen kalıp sessiz olamaz** | Öğrenilmiş bir kalıp niyeti belirlediyse cevabın başına `_(🧠 öğrenilmiş kalıp: …)_` yazılır. Sessiz uygulanan yanlış kalıp, kullanıcının fark edemeyeceği bir hatadır — görürse `şunu unut: …` diyebilir. |
| **Mesaj gönderen niyet öğrenilmez** | `OGRENILEBILIR_INTENTLER` listesinde WhatsApp/mail/dosya/klavye/hatırlatma YOK. Yanlış kalıp burada **yanlış kişiye mesaj** demektir (telafisi yok) — `core/aliases.py` bulanık eşleşme yasağıyla aynı gerekçe. |
| **Tek gözlem alışkanlık değildir** | Kalıp 2 gözlemde aktifleşir, örüntü 3 gözlemde rapora girer. Aynı ifade iki farklı niyete bağlanırsa kalıp **düşürülür** (kararsız kalıp = yanlış komut). |
| **Kanal öneki komutun parçası değil** | Telegram mesajları `[Telegram] ` önekiyle geliyor. `chat_learning.sadelestir` bunu atar; atmazsa aynı komut iki ayrı komut sayılır, "telegram" en sık konu görünür (gerçek ölçümde 66 kez) ve telefonda öğrenilen kalıp masaüstünde eşleşmez. |
| **Testler kalıcı veriyi de kirletir** | `tests/safety.py` artık `chat_learning._db_yolu`'nu geçici dizine yönlendiriyor. Zırhsız çalıştırılan testler kullanıcının GERÇEK öğrenme arşivine test cümlesi yazıyordu (233 KB'lık kirlenme yaşandı). **Zırh yalnızca OS'u değil kalıcı veriyi de korur.** |
| **Geçmiş niyeti tahminidir** | Eski `sohbet_gecmisi` satırlarında niyet/başarı tutulmuyordu; göç sırasında bugünkü regex zinciriyle (`arsiv_niyeti_tahmin_et`, `hafif=True`) tahmin edilir, başarı ise cevaptaki hata izlerinden okunur. Sezgidir — kesin veri gibi sunma. |
| **Planner JSON** | `ollama_json` `format` alanına şema verir (grammar-constrained). Şemasız serbest metinden JSON ayıklamaya DÖNME — "plan üretti ama JSON bozuk" hata sınıfı geri gelir. Sağlayıcı Ollama değilse planner kendini kapatır. |
| **Öneri kendiliğinden uygulanmaz** | `features/suggestions.py` hiçbir şey KURMAZ, sorar. Kullanıcı "uygula" demeden görev/kısayol oluşmaz — sessiz uygulanan yanlış çıkarım, fark edilemeyen hatadır (öğrenilmiş kalıp ve takma ad yasaklarıyla aynı gerekçe). Belirsiz seçimde ("kabul et", 2 öneri var) tahmin YOK, sorulur. |
| **Doğrulanamayan öneri sunulmaz** | Zamanlama önerisi ancak kurulu görevler OKUNABİLDİĞİNDE üretilir. `_mevcut_gorevler` hata hâlinde boş küme değil **None** döner: "bilmiyorum" ile "hiç yok" karıştırılırsa kullanıcıya ikinci kopya kurdurulur. |
| **Öneri numarası GÖSTERİLEN sıradır** | "2. öneriyi uygula" `oneriler.json`'daki `son_liste`'den çözülür. Yeniden üretilen sıraya uygulamak, arşiv değiştiğinde YANLIŞ öneriyi sessizce kurar — `file_send` sayfalamasındaki dersin aynısı. |
| **Reddedilen geri gelmez** | Karar kalıcıdır. Aynı şeyi tekrar sormak asistanı dırdıra çevirir; kabul edilen zaten kurulu olduğu için üretimden de düşer. |
| **Ekrana `sade` basma** | `sik_komut['sade']` ASCII'dir ("hava nasil") ve hem raporda bozuk görünür hem de komut olarak geri oynatılırsa Türkçe harfli niyet regex'lerine EŞLEŞMEZ. Kullanıcıya gösterilen/geri oynatılan metin `ornek` sütunundan gelir — ama **ham `kullanici` sütunu kanal önekini taşır**, bu yüzden `ornek` her zaman `kanalsiz()`'den geçer. Canlı testte (3 Ağu) tam bu yüzden öneriye "[Telegram] Ekran görüntüsü" sızdı; kabul edilseydi hiçbir niyete eşleşmeyen bir kısayol kurulacaktı. |
| **Aynı iş için tek öneri** | "Ekran görüntüsü" (49 kez) ve "ekran görüntüsü al" (17 kez) aynı şeyin iki söyleyişi; ikisini birden sormak listeyi çöpe çevirir. Kısayol önerisi **niyet başına bir tane** (en sık söyleyiş kazanır), zamanlama önerisi varsa kısayol hiç sorulmaz. |
| **Ruh hâli prompt'a girmez** | Arşivdeki duygu damgası RAPORA girer, `profil_satirlari`'na (prompt) girmez. Modele "kullanıcı gergin" demek onu terapiste çevirir; küçük model zaten yoruma hevesli. Yoğunlaşma yoksa (dilim payı <%50) örüntü olarak da sunulmaz. |
| **Zırh JSON'u da korur** | `tests/safety.py` artık `suggestions._dosya_yolu` ve `custom_shortcuts._dosya_yolu` yamalıyor. Öğrenme raporu öneri ürettiği için raporu çağıran her test gösterilen listeyi diske yazıyordu; kısayol önerisini kabul eden bir test kullanıcının menüsüne gerçek buton ekliyordu. |
| **Birim testi yönlendirmeyi KANITLAMAZ** | 12 Ağu'da 8 yeni özelliğin testleri yeşildi ama yarısı çalışmıyordu: testler fonksiyonu DOĞRUDAN çağırıyordu, hata ise cümlenin o fonksiyona ULAŞMASINDAydı. **Yeni yetenek eklerken `tests/test_intent_routing.py` tablosuna satır ekle** — "fonksiyon doğru çalışıyor" ile "komut oraya gidiyor" ayrı iki iddiadır. |
| **Medya listesine çıplak fiil yazma** | `medya_komutu_algila` listesine çıplak `"başlat"`/`"oynat"` eklenmişti. MEDIA_CONTROL zincirde SCREEN_WATCH/DUPLEX_VOICE/SYSTEM_CONTROL'den ÖNCE bakıldığı için "chrome başlat", "ekran takibini başlat", "canlı sesli sohbeti başlat" hepsi medyaya kaçtı (üstelik eskiden çalışan uygulama açma bozuldu). Bağlamlı yaz: "müziği başlat", "şarkıyı oynat". |
| **"Bekleyen soru" bayrağı KALICI olamaz** | Arka plan katilinde bayrak bir kez açılınca SYSTEM_CONTROL'e düşen HER mesaj katile giriyordu; içeride de cümledeki herhangi bir 1-2 haneli sayı liste indeksi sayılıyordu. Ölçülen sonuç: **"saat 3'te hatırlat" → listedeki 3. uygulama (ChatGPT) kapandı**; "chrome aç" (Chrome açıkken) Chrome'u öldürdü. Kural: bayrak TEK TURLUK, sayı yalnız kapatma fiiliyle geçerli, cümlede açma fiili varsa katil hiç denenmez. `tests/test_background_apps.py::test_masum_cumle_uygulama_oldurmez` kilitler. |
| **`intent=`siz araç ÖLÜDÜR** | `@arac_kaydet(...)` çağrısında intent verilmezse `DEFTER.intent_ile()` o aracı asla bulamaz — kod var, ona giden yol yok. `pencereye_gec` böyle yazılmıştı: "Zen penceresine geç" GENERAL_CONVERSATION'a düştü. Araç yalnızca planner'ın seçmesi için varsa bunu yorumla belirt. |
| **Dolgu temizliğinde kelime sınırı ŞART** | `send_keyboard_input` adım 3'ün deseni sınırsız + `.*$` idi: `bas` ⊂ **bas**it, `yap` ⊂ **yap**abilir. "yaz: basit bir deneme" → `yaz:` (metin tamamen uçtu). Ayrıca `yaz:` önekli cümlelerde metin KULLANICININ — dolgu temizliği hiç uygulanmaz. |
| **Klavye kapısı geniş olamaz** | `.*\byaz\b.*\b(enter\|bas\|yap\|gönder)\b` kalıbı "bana bir şiir yaz ve gönder" cümlesini KEYBOARD_INPUT yaptı → Ultron şiiri yazmak yerine cümleyi aktif pencereye tuşladı. Serbest metin kalıbı **tuş adıyla bitmeli**. |
| **Worker thread'de QTimer ateşlemez** | Duplex ses döngüsü `QTimer.singleShot`'ı `FuncWorkerThread` içinde kuruyordu; `run()` `exec()` çağırmadığı için o thread'de event loop yok → timer HİÇ çalışmadı (üstelik hedef slot UI'ye dokunuyor). UI'ye dönecek her tetik `finished_signal` ile ana thread'e taşınır. |
| **Ekran takipçisi kendi ekranını okur** | Tam ekran OCR, Ultron'un sohbet penceresini de okur; kullanıcının komutu ("ekranda Claude açılınca haber ver") ve Ultron'un cevabı orada YAZILI durur → takip ilk taramada kendini tetikliyordu. İki koruma: eşleşme koordinatı Ultron penceresi içindeyse yok sayılır, ve alarm DURUMDA değil GEÇİŞTE verilir (ilk tarama temel çekimdir). |
| **Süreç kapatmada tam ad** | `surec_kapat` alt dizi eşleşiyordu: "zen" → `citizen.exe`. Eşleşme tam addır; alt dizi yalnızca `parcali=True` ile (Docker gibi süreç aileleri) açılır. `taskkill`'de `/T` de kaldırıldı — hedefin başlattığı alakasız süreçleri götürüyordu. |
| **Türkçe binlik ayracı** | Türkçede binlik ayracı NOKTA, ondalık VİRGÜLDÜR. Naif `replace(",", ".")` ölçülen şu hataları verdi: `"1.200 TL"` → **1,20 TL** · `"12.500 TL"` → **12,50 TL** · `"1.250,75"` → **250,75**. Sessiz para hatasıdır — kullanıcı yanlış bütçeyi doğru sanar. `finance_tracker.turkce_para_coz` bu yüzden var, `tests/test_finance_tracker.py` biçimleri kilitler. |
| **Para kuruş saklanır** | `REAL` ile 0.1+0.2 != 0.3; yüzlerce kayıtta toplam ile kalemler tutmaz ve bütçe rakamı güvenilmez olur. DB'ye `miktar_kurus` (INTEGER) yazılır, ekrana TL basılır. Kullanıcının Kese projesindeki kuralla aynı. |
| **`with sqlite3.connect()` KAPATMAZ** | O bağlam yöneticisi işlemi (transaction) yönetir, bağlantıyı **kapatmaz**. `proactive_events` otonom döngüden 30 sn'de bir çağrılıyor → günde binlerce açık dosya tanıtıcısı. Windows'ta açık tanıtıcı ayrıca dosya silmeyi engeller (testte `PermissionError [WinError 32]` olarak yakalandı). `try/finally: conn.close()` kullan. |
| **Prompt'a yalnız CANLIDA BAĞLI yetenek yazılır** | PromptGenerator'daki "GERÇEK YETENEKLERİN" listesine "Webhook API ile iOS Kısayollar/Tasker entegrasyonu" satırı eklenmişti, oysa `features/webhook_api.py` hiçbir yerden başlatılmıyordu. Model o satırı okuyup sahip olmadığı özelliği anlatıyordu. **Projenin tüm halüsinasyon frenleri, prompt'un kendisi yalan söylerse boşa gider.** Yeni satır eklerken "bu bugün canlıda çalışıyor mu?" sorusunu geçmeli. |
| **Regex sabitini birleştirirken gruplama ŞART** | `_SAYI` sabiti `A|B` biçimindeydi ve başka desenlere eklenerek birleştiriliyordu. `|` ÜST SEVİYEDE böldüğü için desen "herhangi bir sayı"ya dönüştü → **"3'ü kapat" FINANCE_TRACK'e düştü** (uygulama kapatma bozuldu). Birleştirilecek her sabit `(?:...)` ile sarılır. `tests/test_intent_routing.py` kilitler. |
| **Proaktif uyarı ÖLÇÜME dayanmalı** | Mola sayacı modül **import anında** başlıyordu: uygulama sabah açıldıysa kullanıcı bilgisayarın başında olmasa bile 2 saat sonra "2 saattir kesintisiz çalışıyorsun" diyordu — söylediği şey ölçülmüş bir gerçek değil, açılıştan beri geçen süreydi. Artık `GetLastInputInfo` okunur; ölçülemiyorsa (Windows dışı) uyarı **hiç verilmez**. Yanlış zamanlı sağlık uyarısı asistanı dırdıra çevirir ("reddedilen geri gelmez" ile aynı gerekçe). |
| **Webhook üç kapıyla korunur** | Yerel HTTP API Ultron'a KOMUT ÇALIŞTIRIR. Token tek başına YETMEZ: zararlı bir web sayfası `fetch(..., {mode:"no-cors"})` ile isteği gönderebilir (cevabı okuyamaz ama komut çalışır). Bu yüzden üç bağımsız kapı var — **token** (`hmac.compare_digest`), **`Content-Type: application/json`** (HTML formu bu türü gönderemez), **`Origin`/`Referer` yokluğu** (tarayıcı her siteler-arası istekte yollar; Tasker/Kısayollar yollamaz). Ayrıca yalnız 127.0.0.1, varsayılan KAPALI, token yoksa sunucu hiç başlamaz. `tests/test_webhook_api.py` üçünü de kilitler — **hiçbirini gevşetme.** |
| **Reddedilen POST'un gövdesi de okunur** | Gövdeyi okumadan hata cevabı yazıp bağlantıyı kapatmak, istemciye 415/401 yerine "connection reset" gösterir (Windows'ta `WinError 10053`) — yani hata mesajın hiç ulaşmaz. `do_POST` gövdeyi her hâlükârda boşaltır; koruma `AZAMI_GOVDE` sınırıdır, okumamak değil. |
| **Testi olmayan ekran sessizce bozulur** | `settings_view.save_settings` 5 Ağu'dan (`cf31002`) beri hiç TANIMLANMAMIŞ bir metodu (`_pozitif_sayi`) çağırıyordu: Ayarlar'da **"Kaydet"e basmak `AttributeError` fırlatıyor**, `config_saved` sinyali gönderilmiyor ve "kaydedildi" onayı bile çıkmıyordu — yani **~6 hafta boyunca hiçbir ayar kaydedilemedi.** Slot içindeki istisnayı Qt yutuyor, uygulama çökmüyor, kullanıcı sadece "bir şey olmadı" görüyor. Sebep: ekranın HİÇ testi yoktu. Yeni bir UI ekranı/alanı eklerken en az bir çizim + kaydetme duman testi yaz (`tests/test_settings_view.py`). |
| **Aynı sınıfta çift metot** | `tau_window.py`'de `_set_ai_state` İKİ kez tanımlıydı; Python sessizce ikincisini kullanır. Davranış "doğru" görünür ama biri ölü koddur ve bir sonraki oturumda yanlışını düzenlersin. Yeni metot eklerken adını dosyada ara. |
| **Qt, slot içindeki AttributeError'ı YUTAR** | Aynı hata sınıfı iki kez haftalarca yaşadı: `save_settings` → tanımsız `_pozitif_sayi` (Kaydet 6 hafta çalışmadı) ve `_konusma_bitince_duplex_devam` → tanımsız `_on_wake_word` (canlı sesli sohbet 13 Ağu'dan 16 Eyl'e kadar ilk cevaptan sonra dinlemeye HİÇ dönmedi). Uygulama çökmez, kullanıcı "bir şey olmadı" görür. `tests/test_olu_referans.py` kodu AST ile okuyup tanımsız `self._x` erişimlerini yakalar — iki eski hatayı da git geçmişindeki dosyada yakaladığı doğrulandı. **Bu testi gevşetme.** |
| **Mikrofon NUMARAYLA saklanmaz** | 16 Eyl: config `mic_device_index: 1` "Stereo Karışımı"nı gösteriyordu — mikrofon değil, hoparlörden çıkan sesin kaydı. Wake word kullanıcıyı hiç duymadı; kullanıcı PC'de mikrofon olmadığını sandı (dahili "Mikrofon Dizisi" çalışıyordu: hoparlörden çalınan 1 kHz bip mikrofonda 12 kat sinyal verdi). Numara BT kulaklık takılıp çıktıkça kayar ve yanlış aygıt hata vermeden AÇILDIĞI için "açılamazsa varsayılana düş" yedeği devreye girmez. Kural: `mic_device_name` esas, her kullanımda `mic_devices.mikrofon_sec()` ile çözülür; hoparlör kaydı listede yok ve seçiliyse uyarı verilir. Dinleyicilere `config['mic_device_index']`'i DOĞRUDAN verme — `_mikrofon_aygiti()` kullan. |
| **Uyandırma "hey"+"ultra" ART ARDA ister** | Gramer kilidi her sesi `hey ultra`/`ultra`/`[unk]`'a zorlar; tek başına "ultra" yeterken sıradan cümlelerin %13'ü uyandırıyordu ("dolar kaç lira" iki seste de). **Güven puanı ayırt etmiyor** — yanlış tetikler de conf 1.0. Art arda kuralı: "Hey Ultron" 12/12 korundu, yanlış tetik 17/131 → 4/126. Bedeli: tek başına "Ultron" uyandırmaz (belgelenmemişti, zaten 4/6). Grameri ölçmeden değiştirme; `scripts/ses_testi.py` ile karşılaştır. |
| **Google "anlamadı" ≠ Google'a ulaşılamadı** | `pcm_yaziya_cevir` yalnız `RequestError`'da (internet yok/429) Vosk'a düşer. `UnknownValueError`'da Vosk'a SORULMAZ: Google'ın anlamadığı sesten Vosk'un ürettiği metin çoğunlukla uydurma komuttur. Vosk kullanıldığında kullanıcıya "📴 çevrimdışı tanındı: …" notu düşülür (sessiz olamaz — daha az isabetli). Ölçüm: Google 32/32, Vosk 26/32 doğru niyet (sentetik sesle, üst sınır). |
| **Ses ölçümünde beklenen niyet ELLE yazılır** | `ses_testi.py`'nin ilk sürümü beklenen niyeti cümlenin yazılı hâlinden türetiyordu → "25 dakika odaklan" hem yazılıda hem seste WINDOW_FOCUS'a gittiği için "doğru" sayıldı. Taban çizgisini ölçülen sistemden türetmek, sistemin hatasını beklenti yapar. |
| **Çıplak "odaklan" pencere komutu DEĞİL** | `_ONE_GETIR`'de `\bodaklan\b` vardı → "25 dakika odaklan" (pomodoro, KOMUTLAR.md'de yazılı) WINDOW_FOCUS'a düşüyordu. `test_tools` aracı doğrudan çağırdığı için yeşildi; cümle araca hiç ulaşmıyordu. Artık "odaklan" yalnız "pencere" kelimesiyle ya da BİLİNEN uygulamayla ("Chrome'a odaklan") pencere komutu. |
| **Model GPU'ya SIĞMALI** | Bu makinede RTX 3050 **4 GB**. Ölçüm (21 Eyl): `qwen2.5:7b` (4,7 GB) sığmıyor → `ollama ps` **%55 CPU / %45 GPU**, **10 token/sn**, soğuk yükleme 11,7 sn. `qwen2.5:3b` (2,2 GB) → **%100 GPU, 74 token/sn**, yükleme 2,8 sn. Aynı sohbet cevabı: 7b 6,7 sn, 3b 0,9 sn. **Yavaşlık şikâyetinin kaynağı burası** — prompt kısaltmak, token tavanı koymak bu farkın yanında gürültü. Model seçerken önce "VRAM'e sığıyor mu" diye bak (`ollama ps` PROCESSOR sütunu). |
| **İki modeli KARIŞTIRMA** | 7b yüklüyken 3b istemek 6,5 sn model takası demek (ölçüldü). "Niyet için küçük model, sohbet için büyük model" fikri bu yüzden ÇÖP — her turda iki takas olur. Tek model kullan. |
| **`keep_alive` olmadan her seferinde yükleme** | Ollama modeli 5 dakika sonra bellekten atar; arada bir konuşan kullanıcı her mesajda 11,7 sn (7b) bekler. Tüm çağrılara `keep_alive` (vars. 30 dk) gönderilir. Belleği sıkışan makinede config'ten kısalt. |
| **HİBRİT "düşünen" model kullanma** | qwen3:4b ölçüldü (22 Eyl, Ollama 0.34): ① alan göndermezsen düşünür → **ilk kelime 77 sn** ② `think:false` düşünmeyi kapatmaz, düşünceyi **İngilizce olarak CEVABIN İÇİNE** yazar ("Okay, the user is feeling tired…") ③ `/no_think` içeriği temizler ama düşünce yine üretilir. Üçü de kullanılamaz → **düşünmeyen sürüm seç** (`qwen3:4b-instruct`). `dusunme_alani()` artık config açıkça istemedikçe `think` alanını GÖNDERMEZ. |
| **Canlı hata avı: `ogrenme.db`** | Kullanıcı "eyleme geçtiğinde tam yapamıyor" dediğinde tahmin etme — `%APPDATA%\ULTRON\ogrenme.db` → `konusma` tablosunda her tur **niyet + başarılı** bilgisiyle duruyor. 22 Eyl'de üç gerçek hata oradan çıktı (`sohbet_gecmisi` tablosu 27 Tem'den beri boş, ona bakma). |
| **Uygulama adındaki harf tekrarı komutu kaybettirir** | Ölçülen: "seyit e **whatssapptan** … mesaj gönder" → SYSTEM_CONTROL (mesaj hiç gitmedi); aynı cümle "whatsapptan" yazılınca WHATSAPP_MESSAGE. `NormalizationLayer` artık gövdeyi düzeltir (`wh?a+t+s+a+p+` → whatsapp; telegram/instagram aynı), **Türkçe ek korunur**. Desen yazarken "istatistik"/"telegraf" gibi masum kelimeleri yakalamadığını teste ekle. |
| **Her para cümlesi harcama DEĞİLDİR** | Finans kapısını genişletirken `KATEGORI_KALIPLARI` da bağlama eklenmişti → **"bu telefon 5000 tl" harcama sanıldı** ("telefon" fatura kategorisinde). Sessiz yanlış kayıt = projenin en pahalı hata sınıfı. Kural: tutar + HARCAMA FİİLİ ("ödedim/verdim/harcadım") ya da "alışveriş"; kategori kelimesi yalnız tutarın hemen önündeyse sayılır ("markete 300 tl"). |
| **Ayarlar model listesi bayatlar** | Liste yalnız ekran kurulurken (uygulama açılışında) çekiliyordu; kullanıcı `ollama pull` ile indirdiği modeli menüde bulamadı ("Ultron'da seçemedim"). `showEvent` artık her açılışta tazeliyor. Menü düzenlenebilir: listede olmayan model adı elle de yazılabilir. |
| **Niyet çağrısı cevabın ÖNÜNDE ödenir** | Regex kaçırdığında LLM'e "bu komut mu?" sorulur; 7b ile 2,2 sn ve kullanıcı daha ilk harfi görmeden bekler. Ölçüldü: token tavanı + JSON zorlaması hız KAZANDIRMADI (çıktı zaten kısa), kazanç ÖNBELLEKTE (tekrar eden cümle 0 ms). Önbellek anahtarı modeli içerir — model değişince eski sınıflandırma geçersizdir. |
| **Sesli sohbeti kapatan söz "komut" olabilir** | Eski kural cümlede "durdur/kapat/iptal" görmeyi yeterli sayıyordu: **"müziği durdur" canlı sesli sohbeti kapatıyordu** (komut da çalışmıyordu). `duplex.kapatma_istegi_mi` yalnız (1) tek başına söylenen kapatma sözünü ya da (2) açıkça "sesli sohbet"ten bahseden cümleyi kabul eder. |
| **Tek sessizlik/hata oturumu kapatmaz** | Ardışık 2 sessizlik, 2 hata ya da 10 dk süre tavanı kapatır. Tek bir ağ kesintisinde kapatmak kullanıcıyı sohbeti baştan açmaya zorlar; hiç kapatmamak da mikrofonu saatlerce açık bırakır. Tavanlar config'te. |
| **Ultron kendi sesiyle uyanabilir** | Ölçüm (21 Eyl): Ultron'un 20 cevabından 18'i uyandırma kelimesini tetiklemedi, ama **"Hey, bu komutu anlayamadım…" diye başlayan cevap iki hızda da kendini uyandırdı**. Bu yüzden konuşurken mikrofon KAPALI ve "sesle sözünü kesme" yok. Eklemek istersen önce bu ölçümü tekrarla (`scratchpad` betiği CLAUDE.md günlüğünde). |
| **Duplex bildirimi SESLENDİRİLMEZ** | "Tekrar dinliyorum" gibi mesajlar `speak=False` gider. Seslendirilirse konuşma bitişi yeniden dinlemeyi tetikler → oturum kendi kuyruğunu kovalar. `tests/test_duplex_dongusu.py` kilitler. |
| **Önbellek dönüş tipini değiştirince ÇAĞIRANLARI ara** | 15 Eyl'de `_doviz()` önbellek için `(metin, yaş)` ikilisine çevrildi; `sabah_brifingi_olustur` ikiliyi doğrudan `join`'e veriyordu → **zamanlanmış 08:00 brifingi bir ay boyunca her sabah TypeError ile çöktü**, akış LLM'e düştü ve model "Sabah brifingi kurabilirim, hangi konular?" diye uydurdu. Önbellek testleri yeşildi çünkü hiçbiri brifingin KENDİSİNİ çağırmıyordu. `tests/test_brifing_onbellek.py::SabahBrifingiTest` kilitler. |
| **`CURRENT_TIMESTAMP` UTC'dir** | SQLite varsayılanı UTC yazar; uygulamanın geri kalanı yerel saat. İki ölçülen sonuç: **(1)** `sohbet_gecmisi` öğrenme arşivine 3 saat kayık girdi (saat alışkanlığı yanlış dilime düştü); **(2)** gece 00:00–03:00 arası girilen harcama DÜNÜN özetine düştü (`finance_tracker._donem_kosulu`, test o saatte koşunca yakalandı). Sorguda `date(tarih,'localtime')`, Python'da `_utc_yerele` kullan. |
| **Göç kaynağı canlıyken göç DURMALI** | `gecmisi_iceri_al` tek seferlik göç sanılıyordu ama arayüz `sohbet_gecmisi`ne yazmaya DEVAM ediyor → her açılışta canlı turlar arşive İKİNCİ kez girdi (1264 geçmiş satırın 635'i ikizdi; alışkanlık/öneri sayıları iki katıydı). Artık canlı kaydın başladığı andan sonraki satırlar alınmıyor; eski ikizler yedek alınıp bir kez temizleniyor (`gecmis_duzeltme_v1`). |
| **Telegram'da yazılı onay** | Onay beklerken gelen HER mesaj onayı iptal edip yeni komut sayılıyordu: "Evet bilgisayarı kapat" yazan kullanıcı yeniden kart gördü, komut hiç çalışmadı. `telegram_bridge.yazili_onay_coz` SIKI: tek başına onay kelimesi ya da onay + bekleyen komutun AYNISI. "evet ama önce müziği aç" onay DEĞİLDİR. |
| **edge-tts sessizce eskir (403)** | 2 Kas: 7.2.8 Microsoft'tan `403 Invalid response status` aldı. Masaüstü `seslendir` gTTS'e düştüğü için kimse fark etmedi (ses yalnız "farklı" geldi); Canlı Konuş ve Telegram sesli yanıtı yedeksizdi → telefonda ses HİÇ çalmadı. 7.3.1'e yükseltildi (requirements `>=7.3.1`), iki yola da gTTS yedeği (`tests/test_tts_yedek.py`). Ses kadın/robot gibi gelirse ÖNCE `pip show edge-tts` ile PyPI'daki son sürümü karşılaştır. |
| **Mikrofondan gelen her cümle komut değildir** | 24 Eyl–3 Eki: TV diyalogları STT'den komut olarak geldi (wake ve canlı sohbet kapalıydı; **kaynak 2 Kas'ta doğrulandı:** odak ekranında kutu boşken Enter → tarayıcının örtük gönderimi formun varsayılan düğmesine, yani mikrofon olan `#btn-submit`'e TIKLAMA yollar → dinleme açılır. `ui/focus_web/js/app.js` boş kutuda Enter'ı yutar; `tests/test_odak_enter.py`). Planner 18 plan üretti, ekrana tıklama/harcama/ses niyetleri tetiklendi. `features/ses_kapisi.py`: sesle gelen, "Ultron" diye başlamayan, **15 kelimeden uzun** cümle hiçbir araç/plan çalıştırmaz (eşik ölçüldü: gerçek komutların en uzunu 13 kelime, ortam cümlelerinin 38/48'i >15). Canlı sohbet kapalıyken hiç işlenmez. **Kapı yalnız sese uygulanır** — yazılan cümle kullanıcınındır. |
| **Araçta alan `intentler` (demet), `intent` YOK** | `getattr(arac, 'intent', None)` hata vermez, hep None döner → sessiz güvenlik açığı. 2 Kas'a kadar `PlanYurutucu._adim_guvenlik` böyle okuyordu: güvenlik katmanının niyete bağlı kuralları (KEYBOARD_INPUT riskli tuş, MEDIA_CONTROL istisnası) plan adımında hiç çalışmadı → çok adımlı komuttaki `klavye_tusu` Alt+F4 ONAYSIZ basılıyordu (araç RISK_GUVENLI, onayı kurala bırakıyor). Ajan (`core/ajan.py`) doğru okuyordu. Kilit: `test_planner` riskli/zararsız tuş + medya adımı. |
| **Ajan riskli aracı ASLA kendisi çalıştırmaz** | `RISK_ONAY` araçları ve SecurityAnalyzer'ın CONFIRM verdiği her çağrı → ajan DURUR, kartı motora verir, onaylanınca `ctx.onay_komutu` (ajanın kanonik cümlesi) çalışır. Onaydan SONRAKİ adımlar yürütülmez: model onay sonucunu bilmeden devam ederse "gönderdim" der. Güvenlik ölçülemezse (istisna) iş YAPILMAZ, sorulur. |
| **Buluta ekran/pano/dosya içeriği gitmez** | Hibrit modda `BULUTA_KAPALI` araçları (ekrani_oku, pano_isle, dosya_oku, ekranda_sec/tikla, ekran_takip) Claude'a HİÇ verilmez — OCR içeriğinin Gemini'ye gitmemesi kuralının ajan karşılığı. Kullanıcı bunları isterse komut zaten regex yolunda yerelde karşılanır. |
| **Claude (Opus 5.5) istek kuralları** | Zorlanmış `tool_choice` (any/tool) **400** döner — kullanılmaz. Düşünme kapatılamaz; hız için `effort: low`. Asistan içeriği (thinking blokları dahil) OLDUĞU GİBİ geri eklenir, konuşma yalnız sona eklenir (bloklar konuşmaya bağlı). Sistem talimatı bayt bayt sabit — saat/hafıza KULLANICI mesajında (önbellek). Reddetme için `fallbacks: "default"` açık. |
| **Ollama araç şeması bağlamı taşırır** | ~38 araç şeması ≈4k token; varsayılan bağlam penceresinde Ollama BAŞTAN keser ve sistem talimatı sessizce kaybolur. Ajan isteği `num_ctx` 8192 gönderir. |
| **QtWebEngineWidgets QApplication'dan ÖNCE** | `ui.tau_window` import eden test modülleri, başka modül QApplication'ı önceden kurduysa toplanamıyor. `tests/conftest.py` WebEngine'i her şeyden önce yükler; `unittest` ile tek modül koşarken diye modülün başında da import edilir. |
| **Kibar sesli emir LLM'e düşerse ters iş yapar** | Söylerken emir kibar gelir ("Zen'i kapatır mısın", "chrome'u açar mısın"); niyet regex'i yalnız çıplak `kapat`/`aç` tanıyordu → cümle LLM'e düştü, LLM yalnız uygulama ADI döndürdü, `uygulama_calistir` komutu hep "X aç" kurdu. Canlı Konuş'ta (2 Kas) "bilgisayardan Zen'i kapatır mısın" → **Bilgisayar uygulaması BAŞLATILDI**. Artık `system_control.kibar_emri_sadelestir` kibar biçimi çıplak fiile indirir (niyet + araç), LLM yolunda fiil kullanıcının cümlesinden okunur, kapatma fiilli cümle HİÇBİR koşulda uygulama açmaz, tanınmayan uygulamada "hiçbir şeyi kapatmadım" denir. Kalıpları AÇIK yaz: çıplak `aç\w*` "açıkla/açığını" yakalar. `tests/test_kibar_emir.py` + yönlendirme tablosu kilitler. |
| **Sesle gelen LLM tahmini eylem DEĞİLDİR** | Kısa ama yanlış duyulmuş cümle ortam kapısından (15 kelime) geçer; regex tanımayınca LLM niyet çözücü yine bir niyet UYDURUR ("…iş kuruş grubu" → CURRENCY). `ses_kapisi.tahmin_kapisi` (motorda 5.5): sesle gelen + `intent_source == 'llm'` + salt okuma/medya dışı niyet → YÜRÜMEZ. Kanonik komuta çevrilebiliyorsa (`X aç/kapat`, `X çal`) onay sorulur, `onay_komutu` o cümledir; çevrilemiyorsa "hiçbir şey yapmadım, tekrar söyler misin". Yazılı cümleye uygulanmaz. `TAHMINDE_YURUYEN_NIYETLER`'e yazan/gönderen/tıklayan niyet EKLEME. `tests/test_ses_kapisi.py` Tahmin* testleri kilitler. |
| **Konuşma dilinde niyet doğru, iş yanlış olabilir** | 16 Ara: 55 doğal sesli komutta 9 kaçak ölçüldü; en kötüleri niyeti "doğru" görünüp YANLIŞ İŞ yapanlardı: "önceki şarkıyı aç" → `önceki şarkıyı` adlı UYGULAMA açılmaya çalışıldı; "biraz müzik aç" → indekste `biraz` arandı (sonra "biraz müzik" uygulaması); "not al yarın toplantı var" → takvime etkinlik yazıldı. Kural: müzik isteği (müzik/şarkı + aç/çal) dosya komutuna ve uygulama açmaya gitmez; dolgu ("biraz", "bana"…) şarkı adı değildir; `not al` takvimden önce gelir. `tests/test_konusma_dili.py` aracın YAPTIĞINI sınar — yönlendirme tablosu tek başına yetmez. |
| **Sesle başlayan iş sesle bitmeli** | 16 Ara (kod okunarak): sesle verilen riskli komutun onay KARTI seslendirilmiyordu ve devam tetiği yalnız seslendirmeden sonra kurulduğu için canlı sesli sohbet karttan sonra dinlemeye HİÇ dönmüyordu; "tamam"/"iptal" tek başına kapatma sözü olduğu için onay yerine OTURUMU kapatıyordu; "hayır" "yeni komut girildi" diye bildirilip motora da veriliyordu. Artık `features/sesli_onay.py`: kart sesle sorulur (tek seferlik seste mikrofon bir kez açılır), onay beklerken `kullanici_konustu(bekleyen_onay=)` "tamam/iptal"i karta bırakır, ret temiz iptal edilir. Onay kuralı SIKI kalır (onay sözü ya da onay + aynı komut). `tests/test_sesli_onay.py` kilitler. |
| **Takip cümlesi önceki tura dayanır** | 16 Ara: 24 sesli takip cümlesinin ("ne dedin", "bir daha", "biraz daha kıs") 21'i yanlış yere gidiyordu — sohbete düşüyordu; "sesi biraz daha aç" FILE_TRANSFER'a, "biraz daha aç" uygulama açmaya. Ölçerken **"sesi aç"ın kendisinin de FILE_TRANSFER'a düştüğü** bulundu ("ses" indekste aranıyordu). `features/sesli_takip.py` niyetten ÖNCE çözer (motorda 2.6): son cevabı tekrar söyler (`REPEAT_LAST`, araç çalışmaz), göreli sesi `sesi kıs/aç`a çevirir (çıplak "daha" cümlesi yalnız son komut ses ise), "bir daha" yalnız `TEKRARLANABILIR` niyeti yineler. **Bu listeye mesaj/mail/dosya gönderen ya da uygulama açıp kapatan niyet EKLEME** — yanlış duyulmuş "bir daha" ikinci mesaj demektir. İkame bağlam notuyla yazılır. `tests/test_sesli_takip.py` kilitler. |

---

## 📏 Geliştirme Kuralları

1. **Deterministik yol her zaman LLM'den önce gelir.** Yeni bir yetenek eklerken önce regex/intent, sonra LLM fallback.
2. **Fare/klavye son çaredir** (AIP felsefesi): URI/AppID → UIA → odak korumalı klavye.
3. **Riskli her eylem onay kartından geçer** (SecurityAnalyzer skoru, tam eşleşme + 60sn timeout). Onaylanan komut **`confirmed_executor`** üzerinden yürütülür.
4. **SQLite thread'ler arası paylaşılamaz** — her çağrı kendi bağlantısını açar.
5. Yeni özellik → `features/` altında ayrı modül, `pipeline_layers.py`'de intent,
   **`core/builtin_tools.py`'de `@arac_kaydet` ile araç kaydı**, `KOMUTLAR.md`'de satır.
6. **Araç yazarken üç durumu karıştırma:** `AracSonuc.islenmedi()` = üstlenmedim, akış
   LLM'e düşsün · `AracSonuc.hata(mesaj)` = denedim olmadı, mesajım kullanıcıya dönsün.
   İkisini karıştırırsan "dosya bulunamadı" LLM'e düşer ve Ultron cevap uydurur.
7. Değişiklikten sonra **bu dosyayı ve `KOMUTLAR.md`'yi güncelle.**

---

## 📊 Durum (son güncelleme: 16 Ara 2026 — sesle yönetim düzeltmeleri; exe derlendi 16 Ara 18:49)

### 🎙️ 10 Ara — Sesle yönetim: kibar emir "kapat"ı "aç"a çeviriyordu
Ses durumunun dökümü: config'te `wake_enabled`/`tts_enabled` KAPALI (masaüstünde "Hey Ultron" ve sesli cevap yok);
arşivde son tur 13 Kas, Canlı Konuş'ta yalnız 5 tur (2 Kas). O 5 turun ikisi yanlış eylemdi:
"bilgisayardan düzeni (Zen'i) kapatır mısın" → Bilgisayar uygulaması açıldı; "…iş kuruş grubu" (bozuk STT) → döviz.
İlki düzeltildi (tuzaklar tablosu, "Kibar sesli emir").
İkincisi için **tahmin kapısı** eklendi: sesle gelen cümlede niyeti LLM tahmin ettiyse salt okuma/medya dışındaki
eylemler yürümez — onay sorulur ya da tekrar istenir (tuzaklar tablosu).
Üçüncü tur: doğal söyleyişler ölçüldü (55 cümlede 9 kaçak → düzeltildi, tuzaklar tablosu "Konuşma dilinde"). **1141 test yeşil.**
Seste onay: sesle gelen komutun onay kartı artık sesle soruluyor ve sözle cevaplanıyor (tuzaklar tablosu "Sesle başlayan iş"). **1161 test yeşil.**
Sesli takip: "ne dedin", "bir daha", "biraz daha kıs" önceki tura göre çözülüyor; "sesi aç" dosya komutuna düşmüyor (tuzaklar tablosu "Takip cümlesi"). **1176 test yeşil.**
exe 16 Ara 18:49 temiz main kopyasından derlenip UltronApp'e dağıtıldı (başka işin commit'siz panel dosyaları içinde YOK); yeni kod PYZ'de doğrulandı. ⚠️ Gerçek sesle canlıda denenmedi.

### ⚙️ 4 Kas — Çekirdek Ayarları ekranı sıfırdan (bölümler + arama)
Kullanıcı: "ayarlar ekranını sıfırdan yaz, parça parça alanlara böl, istediğim şeyi tek
seferde bulabilmek istiyorum". Eski ekran 30+ alanı TEK uzun formda diziyordu (kaydırma
alanı bile yoktu).
* `ui/components/settings_view.py` yeniden yazıldı: solda 7 bölümlük menü (Yapay Zekâ,
  Davranış, Ses ve Mikrofon, Telegram, Takvim, E-posta, Yerel API), sağda kaydırılan kartlar
  (menüye tıkla → karta kayar; kaydırdıkça menü işaretlenir; sayfa 720 px'ten darsa menü
  gizlenir). Üstte **arama** (Ctrl+F, Esc): başlık + açıklama + bölüm adı + anahtar
  kelimelerde arar, Türkçe harf katlar ("sifre" → "şifre"), çok kelimede hepsi geçmeli.
  Yalnız SEÇİLİ sağlayıcının alanları görünür; Claude alanları yalnız hibrit ajanda.
  Aç/kapa ayarlar kayan anahtar (`Anahtar`, QCheckBox alt sınıfı; satıra tıklamak da
  çevirir). Gizli alanlarda 👁. Alt çubukta **değişiklik sayacı**, "Geri al", Kaydet (Ctrl+S).
  Açılır pencere (QMessageBox) YOK — sonuçlar satırda/alt çubukta. Bağlantı denemesi arka
  planda (arayüz donmaz); Gemini anahtarı artık URL'de değil `x-goog-api-key` başlığında.
* Ekrana yeni gelen ayarlar (önce yalnız config.json'dan): `inisiyatif_acik`,
  `canli_konus_acik`, `canli_konus_port`, `ollama_hazir_tut`, `reminder_lead_minutes`.
* Yan düzeltmeler: takvim ön-uyarısında "0 = kapalı" yazıyordu ama `_pozitif_sayi` 0'ı 15'e
  çeviriyordu → artık sayı kutusu, 0 = "Kapalı". `check_upcoming_reminders` da `or 10` ile
  0'ı 10 yapıyordu → düzeldi. `canli_konus.ayar_degisti()`: Canlı Konuş ayardan kapatılınca
  ya da portu değişince AÇIK sunucu durur (eskiden Ultron kapanana dek çalışıyordu).
  config.json yazılamazsa pencere `settings_view.kayit_basarisiz()` çağırır, ekran
  "Kaydedildi" demez. Sayfa açılınca değişiklik yoksa form config'ten tazelenir.
* Görsel doğrulama: ekran sahte config + uygulama temasıyla PNG'ye çizildi (860 ve 620 px,
  arama, boş sonuç, değişiklik sayacı). İlk çizimde kartların arkası BEYAZDI: `QScrollArea.
  setWidget` içeriğe autoFillBackground veriyor → `#ayarIcerik` saydam yapıldı.
* `test_inisiyatif` red testi tarihe bağlıydı (reddet gerçek saati yazıyor, test 2 Kas'ı
  bekliyordu) → 4 Kas'ta kırıldı; testte saat sabitlendi.
* exe 4 Kas 21:34 derlendi + UltronApp'e dağıtıldı; yeni kod PYZ arşivinde doğrulandı.
  ⚠️ Kullanıcı gerçek uygulamada henüz açıp denemedi.

### 👆 2 Kas (6) — Canlı Konuş telefonda denendi: dokun-konuş + sesli kısa cevap
Kullanıcı iPhone'da denedi (Tailscale kuruldu): "güzel çalışıyor ama sürekli dinleme anlama
döngüsünde, ben istediğim zaman dinlemeye geçsin; fazla düşünüyor ama sağlıklı düşünüyor".
* Sayfa (`canli_konus_sayfa.py`): varsayılan **dokun-konuş**. Yeni durum `hazir`: mikrofon açık
  (izin bir kez) ama ses İŞLENMEZ, hiçbir şey gönderilmez. Küre: hazır→dinle, dinlerken→vazgeç,
  konuşurken→sessizliği beklemeden gönder, Ultron konuşurken→sustur ve dinle. 10 sn ses yoksa
  hazıra döner, hazırda 3 dk sonra mikrofon kapanır. "Sürekli dinle" kutusu eski döngü
  (sesle söz kesme yalnız orada), seçim localStorage `ultron_surekli`. Tarayıcıda sahte
  mikrofonla (osilatör) doğrulandı: tam tur, hazırda 1,5 sn ses → 0 istek, konuşurken dokunma
  → 36 ms'de gönderim, 10 sn → hazır, sürekli kipte cevaptan sonra kendiliğinden dinler.
* `sohbet.SESLI_KURAL` (sistem mesajının SONUNA): sesli turda en fazla 2 kısa cümle, liste
  yok. Yalnız `input_type='voice'` ve kanal `desktop`/`canli` — Telegram sesli mesajında cevap
  yazılı da gittiği için YOK (kanal orada chat_id).
* **Ölçüm** (4 sohbet cümlesi): kullanıcının ayarı **qwen2.5:7b** çıktı (seçilen 4b değil!) →
  model 9,9 sn / 27 kelime, Türkçe yine bozuk ("yinelemeninizi bulabilirsiniz"). 7b + kısa
  kural 7,4 sn / 22 kelime. **qwen3:4b-instruct + kısa kural 3,3 sn / 19 kelime.** Asıl kazanç
  model: kullanıcıya Çekirdek Ayarları'ndan 4b'ye geçmesi söylendi (config.json'a dokunulmaz).
* edge-tts süresi DEĞİŞKEN: tek kısa cümle 1,8–4 sn; art arda 12 sentezde 20–25 sn'lik
  sapmalar görüldü (Microsoft tarafı; DNS 0,07 sn, TCP 0,11 sn — Tailscale/MagicDNS DEĞİL).
  Algılanan gecikmeyi azaltmanın sıradaki yolu: metni önce gönder, sesi ayrı istekle getir.
* exe 3 Kas 00:26 derlendi; sayfa, `SESLI_KURAL` ve kanal koşulu PYZ'de doğrulandı. ⚠️ Telefonda yeni
  sürüm henüz denenmedi.

### 🔐 2 Kas (5) — Faz D: plan adımında niyet geçmiyordu + TV sesinin kaynağı bulundu
* `core/plan_executor._adim_guvenlik` `arac.intent` okuyordu, alan `intentler` → intent hep
  None. Etki ölçüldü (araç tablosu): onayı güvenlik KURALINA bırakan tek araç `klavye_tusu`
  (RISK_GUVENLI + KEYBOARD_INPUT) → plan içindeki Alt+F4 / Ctrl+W onaysız basılıyordu.
  dosya/WhatsApp/e-posta araçları RISK_ONAY olduğu için etkilenmedi. Ters yönde: medya
  adımı ("spotify durdur") gereksiz onay kartı açıyordu. Düzeltme `intentler[0]`; önce
  kırılan 3 test yazıldı (`test_planner`).
* TV sesi (24 Eyl–3 Eki): şüphe tarayıcıda gerçek Enter ile doğrulandı — boş kutuda Enter
  örtük gönderim yapıp `#btn-submit`'e (mikrofon) tıklıyor. Kopya sayfada eski kod 1 kez
  mikrofon açtı, düzeltme 0; gerçek `focus_web` sayfasında boş Enter ×2 → mikrofon yok,
  fareyle tıklama → mikrofon yolu, dolu Enter → gönderim. Klasik sohbet görünümünde
  (`chat_view`) bu yol yok. `ses_kapisi` ikinci kat olarak kalıyor.
* exe derlendi (`python build_and_deploy.py`).
* ⚠️ Canlıda denenmedi: inisiyatif kartları, Canlı Konuş (Tailscale 2 Kas'ta bilgisayarda
  KURULU DEĞİLDİ — kullanıcı kuracak), odak ekranı Enter düzeltmesi.

### 🎙️ 2 Kas (4) — Canlı Konuş: telefonda Ultron'la sesli konuşma (Tailscale)
Kullanıcı: "telefonda canlı konuşma", "yerel kalsın", "her yerden (Tailscale)". Telegram bot
API sesli arama yapamaz → Ultron telefona bir web sayfası sunar.
* `features/canli_konus.py`: `ThreadingHTTPServer` **yalnız 127.0.0.1**; telefona
  `tailscale serve --bg 8898` taşır (HTTPS'i Tailscale verir — telefon tarayıcısı mikrofonu
  yalnız HTTPS'e açar). Kapılar: token (bellekte, dosyaya YAZILMAZ, her açılışta değişir;
  adresin `#t=` parçasıyla gider, `X-Ultron-Token` başlığıyla döner, `hmac.compare_digest`),
  Origin/Host, içerik türü (octet-stream / json), ≤30 sn ses, aynı anda tek cümle (429).
  Uçlar: `GET /` (CSP'li sayfa), `GET /api/durum`, `POST /api/konus` (16 kHz PCM →
  `pcm_yaziya_cevir`), `POST /api/yaz`. Cevap `{duydum, cevap, not, kapat, ses(mp3 b64)}`.
* `CanliOturum.isle`: önce bekleyen güvenlik onayı (`yazili_onay_coz`, masaüstüyle aynı sıkı
  kural), sonra bekleyen inisiyatif teklifi ("tamam" hem evet hem kapatma sözü — teklif
  önce), sonra `kapatma_istegi_mi`, sonra motor (`input_type='voice'`, kanal `canli`, çok
  turlu; `ses_kapisi` TV koruması aynen geçerli). Masaüstü sohbetine "🎙️ [Canlı] …" düşer.
* Sayfa (`canli_konus_sayfa.py`): RMS ses algılama, 300 ms ön tampon, 0,9 sn sessizlik
  cümleyi bitirir, AudioContext ile çalma, sözünü kesme (yüksek eşik, 300 ms sürekli),
  "Ya da yaz…" kutusu, 3 dk boşta kapanır, wakeLock. Token `localStorage`'a alınıp adres
  çubuğundan silinir.
* Telegram: `/canli` komutu + ana menüde "🎙️ Canlı Konuş" → `baglanti_iste()` sunucuyu
  tembel başlatır, Tailscale adresini `tailscale status --json` → `Self.DNSName`'den okur
  (Tailscale ayarına DOKUNMAZ), yoksa kurulum adımlarını yazar. Ayarlar: `canli_konus_acik`,
  `canli_konus_port`, `canli_konus_adres`.
* **edge-tts 403** bulundu ve düzeltildi (bkz. tuzaklar): 7.2.8 → 7.3.1 + gTTS yedeği.
* **Ölçüm** (`scripts/canli_gecikme.py qwen3:4b-instruct 2`, 3 cümle × 2): STT 0,76 sn
  (6/6 birebir) · model 2,95 sn · TTS 2,44 sn · `/api/konus` uçtan uca ort 7,5 sn
  (5,4–10,3); telefonda + 0,9 sn sessizlik + ağ. TTS'yi cümlelere bölüp PARALEL sentezlemek
  denendi: 1,98 → 1,90 sn, değmez — edge-tts'in bağlantı maliyeti ~1,4 sn (tek kısa cümle
  1,5 sn). Gerçek kazanç ancak model akışı + ilk cümleyi erken seslendirmekle gelir (yapılmadı).
* Tarayıcıda doğrulandı (sahte motor): sayfa açılıyor, token adres çubuğundan siliniyor,
  yazılı tur çalışıyor, mp3 `decodeAudioData` ile çözülüyor (5,6 sn), yanlış token 401.
  Testler `tests/test_canli_konus.py` (27), `tests/test_tts_yedek.py` (7).
* ⚠️ GERÇEK TELEFONDA DENENMEDİ: mikrofon, HTTPS üzerinden Tailscale, sözünü kesme. Sıradaki:
  Faz D (`plan_executor._adim_guvenlik` `intent` okuyor ama `Arac` `intentler` taşıyor; TV
  sesi dinlemeyi neyin açtığı sorusu), sonra exe.

### 💡 2 Kas (3) — İzinli inisiyatif: Ultron bir iş TEKLİF eder, "evet" demeden yapmaz
Kullanıcı: "kendi başına bir şeyler yapmak isteyebilsin ama benden izin alması
gereksin". Seçimler: **daha aktif** (günde ≤8 teklif), masaüstü + Telegram.
* `features/inisiyatif.py`: teklif üreticileri (saf fonksiyon) + kapı + bekleyen
  teklif. **Hiçbir fonksiyon yürütmez**; `kabul` teklifi çağırana verir, komut NORMAL
  motor yolundan geçer (riskliyse yine güvenlik onayı ister).
  - Üreticiler (öncelik sırası): **takvim** (25–60 dk sonra başlayan etkinlik →
    "10 dk önce, HH:MM'de hatırlatayım mı?" — başlıktaki "akşam/gece/rakam" komuttan
    silinir, yoksa ayrıştırıcı 09:50'yi 21:50 yapardı), **mola** (2 saat kesintisiz →
    "10 dk mola sayacı kurayım mı?"; inisiyatif açıkken düz mola uyarısının YERİNE —
    `proactive_events.mola_gerekli_mi`), **gece** (00:30–04:00 hâlâ masadaysa),
    **alışkanlık önerisi** (`suggestions.oneriler` → `kimlikle_kabul_et`; numara
    `son_liste` üzerinden ÇÖZÜLMEZ).
  - Kapı: günde `GUNLUK_AZAMI`=8, iki teklif arası 30 dk (takvim hariç), aynı anda tek
    teklif, 23:00–08:00 telefona hiç gitmez, masada değilse (bosta ≥5 dk) Telegram,
    mola/gece telefona gitmez. Reddedilen kimlik bir daha gelmez + tür o gün susar;
    7 günde 3 ret → tür 7 gün susar. Cevapsız teklif 10 dk'da düşer, aynı gün sorulmaz.
    Durum `%APPDATA%\ULTRON\inisiyatif.json`.
  - Cevap: kart/inline düğme (`teklif_evet|hayir|sonra:<kisa>` — eski mesajın düğmesi
    yeni teklifi onaylamaz) ya da `cevap_coz`: cümlenin TAMAMI "evet/olur/tamam kur…"
    ise. "olur ama 20 dk olsun" → teklif sessizce düşer (ret SAYILMAZ), cümle normal
    işlenir. Güvenlik onayı her zaman önce gelir.
* Sohbetten teklif: kişilik kuralı 11 → model hatırlatma teklif ederse sonuna
  `[ÖNERİ: <ne zaman> <ne> hatırlat]` yazar. `sohbet.oneri_ayikla` / `akista_gizle`
  (akış sırasında da görünmez). `inisiyatif.etiket_kabul_edilir`: görünür cevapta teklif
  SORUSU olmalı, komut ayrıştırılabilen hatırlatma/sayaç olmalı ("her", "önce" yok),
  soruda saat/süre varsa komutta da aynısı. Kabul edilen teklifin komutu balonun
  altında yazar: "_(Evet dersen kurulacak: …)_".
  **Sınav gerçeği:** 4B model etiketi çoğu kez yanlış yazıyor (sorusuz tavsiye altına,
  "06:30'da kurayım mı?" ↔ "30 dakika sonra", "kitabı önerilir"). Filtre bunların
  hiçbirini bekletmiyor; yani sohbetten teklif nadiren devreye girer ama yanlış şey
  kurmaz. Güvenilir kısım deterministik teklifler.
* UI: `ConfirmationCardWidget(etiketler=)` — teklif kartı "💡 ULTRON'UN ÖNERİSİ".
  `_motora_ver` (on_user_send_message'ın motor kısmı), `check_initiative` (30 sn döngü,
  üretim FuncWorkerThread'de), `_teklifi_sun`, `_teklife_cevap` (masaüstü ve Telegram).
  Ayar: `inisiyatif_acik` (varsayılan açık).
* Sınav: `scripts/sohbet_sinavi.py qwen3:4b-instruct` → 15–16/20 (yeni `teklif_calismaz`
  kuralıyla; kalan hatalar değişken: İngilizce, çok soru, beklenen yok). Testler
  `tests/test_inisiyatif.py` (39) + `test_telegram_onay` TeklifBaglantisiTest (5).
* ⚠️ Uygulamada canlı DENENMEDİ (kart, toast, Telegram düğmesi). Sıradaki: Faz C (canlı
  konuşma: masaüstü duplex ölçümü + telefonda "Canlı Konuş" sayfası, Tailscale), Faz D
  (`plan_executor._adim_guvenlik` `intent` okuyor ama `Arac` `intentler` taşıyor; TV sesi
  dinlemeyi neyin açtığı sorusu), sonra exe.

### 💬 2 Kas (2) — Gerçek çok turlu sohbet modu (commit `50f8702`)
`features/sohbet.py`: kişilik (samimi, bedeni yok, yapmış gibi anlatmaz, "kurayım mı?"),
gerçek user/assistant turları (10 tur / 600 krk), hafıza+alışkanlık+saat sistem
mesajında; emoji ve sondaki "Ne dersin?" KODLA silinir (`cevabi_temizle`). Ollama
`/api/chat` (`ollama_chat`, `ollama_chat_stream(mesajlar=)`); motor, masaüstü akışı ve
Telegram aynı mesajları kullanır. `scripts/sohbet_sinavi.py`: 20 sohbet, 7/20 → 17–18/20.
qwen2.5:7b 3 kat yavaş + Türkçesi bozuk → elendi. `gemma3:4b` (3,3 GB) indirilmedi —
kullanıcı onayı yok.

### ⚡ 2 Kas — "anlama yavaş, stabil değil" ÖLÇÜLDÜ ve düzeltildi (commit `bf67f34`)
15 Eki işi commit edildi (`858a25e`) ve pushlandı; exe derlemesi kullanıcı isteğiyle
İPTAL edildi (önce yeni özellikler) — **masaüstü kısayolu hâlâ 22 Eyl exe'si.**
Telegram arşivi (224 tur): başarısızlıkların kaynağı (1) eski exe'deki yazılı onay
hatası (`alt+f4`/`win+l`/"bilgisayarı kapat" onayda takıldı — Faz 0'da düzeltildi,
exe'de yok), (2) **Ollama**: 54 tur zaman aşımı/500/bağlantı hatası.
Ölçüm (qwen3:4b-instruct, RTX 3050): soğuk ilk cevap **26,8 sn**, sıcak **~1 sn**,
model %34 CPU / %66 GPU. Yavaşlık = soğuk başlangıç (30 dk keep_alive dolunca).
* `features/ollama.py`: `keep_alive_sec` — `ollama_hazir_tut` (varsayılan açık) → -1
  (eski `ollama_keep_alive` satırı bunu EZMEZ); `sunucuyu_baslat` (yerel, pencere
  açmadan `ollama serve`), `modeli_isit` (1 token, main.py'den), `modeli_birak`
  (`_quit_app`, ≤1,5 sn); `_dayanikli_post`: bağlantı yoksa başlat+1 deneme, 5xx'te
  1 sn+1 deneme, **zaman aşımı tekrarlanmaz**; hata metni `HATA_ONEKI` ile başlar,
  ham `HTTPConnectionPool…` kullanıcıya gitmez; `llm_generated` hatada False.
* `llm_intent`: Ollama hatası niyet önbelleğine YAZILMIYOR (eskiden o cümle oturum boyu
  bir daha sınıflandırılmıyordu).
* Telegram: `send_chat_action` + `_mesgul` — komut/onay/ses çözümü/sesli yanıt
  sürerken "yazıyor…" / "ses kaydediyor…". Komutlar BİLEREK sırayla işlenir.
* Canlı: boşalt → ısıt 7,0 sn ("Forever") → ilk soru **3,1 sn** → bırak ✓.
  Ollama kapalıyken otomatik başlatma canlıda DENENMEDİ (testle kilitli).
* İstek sırası: kullanıcı **telefondan gerçek zamanlı sesli konuşma** istiyor (Telegram
  bot API sesli arama yapamaz → öneri: Ultron'un sunduğu "Canlı Konuş" sayfası +
  Tailscale) ve birkaç yeni özellik daha söyleyecek. `tests/test_ollama_hazirlik.py` (26).

### 🤖 (15 Eki durumu aşağıda)


### 🤖 15 Eki — "Ultron'u tam asistana çevireceğiz": analiz → Faz 0 → Faz 1
Analiz canlı arşivden yapıldı (`ogrenme.db`, 1.902 tur): en çok kullanılanlar uygulama
aç/kapat, klavye, medya, ekran görüntüsü, ses — yani **uzaktan kumanda**. Serbest
cümlede 329 sohbet turunun 314'ü başarısız. Kullanıcı kararı: **hibrit** — hızlı
komutlar yerelde kalır, ajan işleri için isteğe bağlı Claude API.

**Faz 0 — canlıdan çıkan hatalar (hepsi testle kilitli):**
1. **Sabah brifingi 15 Eyl'den beri her sabah çöküyordu** (`_doviz` ikilisi `join`'e) → `_doviz_satiri`.
2. **Arşive çift kayıt + 3 saat UTC kayması** → göç canlı kayıttan sonrasını almıyor;
   635 ikiz yedek alınıp bir kez temizlenir (gerçek arşivin KOPYASINDA doğrulandı:
   1264 → 629 geçmiş satır, ikinci açılışta tekrar çalışmıyor). Gerçek arşiv uygulama
   ilk açıldığında onarılır, yedeği `ogrenme.db.yedek-<tarih>`.
3. **Telegram yazılı onay hiç çalışmıyordu** → `yazili_onay_coz` (sıkı kural).
4. **TV sesi komut olarak işlendi** → `features/ses_kapisi.py` (eşik 15 kelime, ölçülerek).
   ⚠️ Dinlemeyi neyin açtığı KESİNLEŞMEDİ — kullanıcıya sorulmalı.
5. (yan bulgu) Harcama özeti gece 00–03 arası UTC yüzünden dünün gününe düşüyordu.

**Faz 1 — ajan çekirdeği** (`core/ajan.py`, `features/ajan_saglayici.py`):
regex'in sohbete bıraktığı ve çok adımlı cümleler (ajan açıkken planner yerine) ajana
gider. Defterdeki araçlar şemaya otomatik çevrilir (`metin` = kısa komut cümlesi;
araçların kendi ayrıştırıcıları yeniden kullanılır). Güvenlik kuralları tuzaklar
tablosunda. Ayarlar'da **Ajan Modu** (varsayılan **kapalı**), Claude anahtarı ve modeli.
Cevabın altına iz satırı düşer (`🤖 yerel · model: hava_durumu✓`) — sessiz ajan yok.
`tests/test_ajan.py` (37), `test_ses_kapisi.py`, `test_telegram_onay.py`.

**Ölçüm — yerel ajan (`scripts/ajan_olcum.py`, kuru çalıştırma, arşivden 30 bilinen + 12 kaçan cümle):**
qwen3:4b-instruct ilk turda **8/30** doğru araç, ort. 9,4 sn; araç çağırmadan "basıldı" dedi (halüsinasyon).
Bağlam notu kullanıcı cümlesinin önünden alınıp düzeltme turu eklenince **10/30**, ort. 8,7 sn;
"Tab+1 bas" artık aracı çağırıyor. Etiketlerin ~6'sı arşivde zaten yanlış/ulaşılamaz (öneri araçları ajana kapalı),
yine de **4B yerel model ajan için yetersiz**: çoğu komutta araç hiç çağırmıyor. 8192 bağlamla model %42 CPU'da.
Sonuç: ajan varsayılan KAPALI kalmalı; gerçek kullanım için hibrit (Claude) ölçülmeli — ücretli, anahtar gerekir.

**Açık kalanlar:**
* Ajan **canlıda denenmedi**; Claude ile ölçüm YAPILMADI; masaüstünde ajan cevabı akmaz (streaming yok) — tek parça gelir.
* `plan_executor._adim_guvenlik` `getattr(arac, 'intent')` okuyor ama `Arac`'ta alan
  `intentler` → planner adımlarının güvenliği niyetsiz değerlendiriliyor (ajan bunu
  doğru yapıyor; planner için ayrı düzeltme).
* exe yeniden DERLENMEDİ — masaüstü kısayolu hâlâ 22 Eyl sürümünü açar.


### 🎙️ 21 Eyl — canlı sesli sohbet komple elden geçirildi
Kurallar `tau_window`'daki üç slot'tan alınıp **`features/duplex.py`** içinde bir durum
makinesine taşındı (saf mantık, `tests/test_duplex.py` donanımsız sınar):
* **Kapatma kuralı düzeltildi:** "müziği durdur" artık komuttur, sohbeti kapatmaz.
* Ardışık **2 sessizlik / 2 hata / 10 dk** tavanı; tek sessizlik ya da tek hata kapatmaz.
* Kapanışta özet ("3 konuşma, 74 sn") ve sebep yazılır; bildirimler seslendirilmez.
* `speech.is/set_duplex_voice_active` artık ikinci bir bayrak tutmuyor, oturuma bakıyor.
* **Sesle sözünü kesme EKLENMEDİ** — ölçümde Ultron'un "Hey…" diye başlayan cevabı
  kendi kendini uyandırdı (tuzaklar tablosu).

### ⚡ 21 Eyl — "çok yavaş cevap veriyor" ölçüldü
Kök neden **model/donanım uyumsuzluğu**: RTX 3050 4 GB, `qwen2.5:7b` 4,7 GB → %55'i
işlemciden çalışıyor (10 token/sn). Ölçülen sohbet turu: **niyet 3,75 sn + cevap 6,7 sn**.
`qwen2.5:3b` aynı işi 0,96 + 0,86 sn'de yapıyor ama Türkçesi belirgin bozuk
("Umarım bugünün size uygun olmayan bir gün olduğunu hissetmiyor").
Kod tarafında yapılanlar (modelden bağımsız):
* Tüm Ollama çağrılarına **`keep_alive` 30 dk** — 11,7 sn'lik yeniden yüklemeler bitti.
* **Niyet önbelleği** — tekrar eden cümle 0 ms (ölçüm: token tavanı/JSON zorlaması hız
  kazandırmadı, dürüstçe not edildi).
* **`think: false`** düşünen modellere (qwen3 vb.) — model değişince hazır.

**exe 22 Eyl 09:45'te yeniden derlenip dağıtıldı** (masaüstü kısayolu bu sürümü açar;
Ayarlar'daki model listesi tazeleme düzeltmesi dahil).

### 🧪 22 Eyl — qwen3:4b denendi, ELENDİ
Kullanıcı indirdi, ölçüldü: 26 token/sn (7b'nin 3 katı) ama **%33'ü işlemcide**
(3,5 GB, 4 GB VRAM'e sığmıyor) ve asıl sorun düşünme modu — üç susturma yolunun
üçü de başarısız (tuzaklar tablosu). **Bu haliyle kullanılamaz.**

Ölçülen tablo (aynı soru, soğuk yükleme dahil):
| model | token/sn | GPU | not |
|-------|----------|-----|-----|
| qwen2.5:7b | 8,1 | %45 | Türkçesi en iyisi, yavaş |
| qwen3:4b | 26,5 | %67 | düşünce cevaba sızıyor → elendi |
| qwen2.5:3b | 70,4 | %100 | hızlı, Türkçesi zayıf (ölçümde konuyu kaçırdı) |

### ✅ 22 Eyl — MODEL DEĞİŞTİ: `qwen3:4b-instruct`
ULTRON'un GERÇEK promptuyla, uygulamanın kendi boru hattından ölçüldü
(`scratchpad/gercek_yol.py` — motor + akış ayrı ayrı):

| | qwen3:4b-instruct | qwen2.5:7b (eski) |
|---|---|---|
| "nasılsın" → ilk kelime | **0,99 sn** | 2,28 sn |
| cevabın tamamı | 2,8–3,9 sn | 4,6–12,6 sn |
| token/sn | 31,9 | 12,7 |
| niyet (10 vaka) | 10/10, ort 0,82 sn | 10/10, ort 2,08 sn |
| kimlik ("kendini tanıt") | ✅ "Ben ULTRON'um" | ✅ ama… |

**7b'nin elenme sebebi yalnız hız değil:** bir cevabın ortasına ÇİNCE meta-yorum
karıştırdı ("…bugün biraz yorgun了他的回复不符合ULTRON的角色设定…").
qwen3:4b-instruct'ta ne Çince ne İngilizce sızıntı görüldü.

Config (`%APPDATA%\ULTRON\config.json`) güncellendi, yedeği `.yedek-2026-09-22`.
Not: instruct sürümü de VRAM'e TAM sığmıyor (3,5 GB → %33 işlemci) ama 7b'nin
yarısı kadar CPU'ya düşüyor. Tam sığan tek model `qwen2.5:3b` (Türkçesi zayıf).

### 🐞 22 Eyl — CANLI KULLANIMDAN ÇIKAN 2 HATA (ogrenme.db'den)
Kullanıcı yeni modelle "cevaplar hızlandı ama eyleme geçince tam yapamıyor" dedi.
`konusma` tablosundaki başarısız turlar okundu, iki kök neden bulundu ve düzeltildi:
1. **"300 tl alışveriş yaptım" → GENERAL_CONVERSATION** (kayıt hiç yapılmadı).
   Tutar vardı ama fiil 'harca' gövdesinde değildi. Kapı genişletildi;
   genişletirken oluşan yan etki (**"bu telefon 5000 tl"** harcama sanıldı)
   ölçümde yakalandı ve kural daraltıldı.
2. **"seyit e whatssapptan … mesaj gönder" → SYSTEM_CONTROL** (mesaj gitmedi).
   Sebep çift harf yazımı; normalizasyona uygulama adı düzeltmesi eklendi.
Yedi yeni satır `tests/test_intent_routing.py`'ye kilitlendi. **847 test yeşil.**

⚠️ **İndirme tuzağı:** aynı anda İKİ `ollama pull` çalıştırma. 22 Eyl'de kullanıcı
ve asistan aynı blob'u indirdi → "rename … dosya başka bir işlem tarafından
kullanılıyor" ve ardından "remove …-partial-0: dosya bulunamıyor" ile kilitlendi;
çözüm `blobs/sha256-<hash>*` yarım dosyalarını silip tek seferde yeniden indirmek.

### 🎙️ 16 Eyl — ses katmanı (mikrofonsuz ölçülerek)

Kullanıcının test edecek mikrofonu yoktu; ses boru hattı **edge-tts ile üretilen
konuşmayla** ölçüldü (`scripts/ses_testi.py`). Bulunan ve düzeltilen:
1. **Mikrofon yanlıştı:** config "Stereo Karışımı"nı (hoparlör kaydı) gösteriyordu →
   `features/mic_devices.py` (ad ile saklama, hoparlör kaydı filtresi, uyarı), Ayarlar'da
   canlı seviye çubuğu. Kullanıcının `%APPDATA%\ULTRON\config.json`'ı "Mikrofon Dizisi
   (Realtek)"e çekildi (yedeği: `config.json.yedek-2026-09-16`).
2. **Canlı sesli sohbet hiç dönmüyordu:** tanımsız `_on_wake_word` → `_on_wake_detected`;
   TTS kapalıyken de döngü devam eder; ses gelmezse döngü kapanır ve söylenir;
   aynı anda iki dinleyici açılmaz.
3. **Yanlış uyanma %13 → %3:** kural "hey ultra" art arda (tuzaklar tablosu).
4. **İnternetsiz sesli komut:** Google'a ulaşılamazsa Vosk (diskteki 56 MB model). Önceden
   sesli komut sessizce hiçbir şey yapmıyordu; dinleme hataları da artık kullanıcıya söyleniyor.
5. **Telegram sesli yanıt:** sesli mesaja yazılı cevaba ek olarak OGG/Opus sesli not
   (`telegram_bridge.send_voice`, Ayarlar'da anahtar). Yazılı komuta sesli not gitmez.
6. **Pomodoro yönlendirmesi:** "25 dakika odaklan" pencere komutuna düşüyordu (yazılıda da).
7. **`tests/test_olu_referans.py`:** Qt'nin yuttuğu tanımsız metot hatalarını AST ile yakalar.

Son ölçüm (sentetik ses, üst sınır): yazılı 16/16 · "Hey Ultron" 12/12 · yanlış uyanma
4/126 · Google 32/32 · Vosk 26/32. **797 test yeşil** (önce 727).

**exe 16 Eyl 18:18'de yeniden derlenip `C:\Users\memoc\UltronApp\ULTRON`'a dağıtıldı** —
masaüstü kısayolu bugünkü kodu açar.

⚠️ **Canlıda denenmedi** — hiçbiri gerçek insan sesiyle doğrulanmadı.
Kullanıcının denemesi gerekenler: Ayarlar → Test Et (çubuk dolmalı) · "Hey Ultron" ·
"canlı sesli sohbeti başlat" (cevaptan sonra tekrar dinlemeli) · Telegram'a sesli mesaj.

### 🆕 15 Eyl — komple elden geçirme
Bir aydır commit edilmeden duran tüm iş (`ad399c4`, 40 dosya / +4137 satır) commit edildi.
Denetimde **ölçülen** 6 hata düzeltildi: Türkçe para ayrıştırma, zaman penceresiz harcama
özeti, yarım kategori filtresi, SQLite bağlantı sızıntısı, prompt'taki olmayan yetenek,
mola sayacının import anında başlaması. Ölü kod temizlendi (Telegram sesli yanıt üçlüsü).
**`features/proactive_events.py` canlıya bağlandı.** 684 test yeşil.

5 Ağu'dan kalan **CLAUDE.md ↔ AGENTS.md ikiz borcu kapatıldı**: OCR ve Takvim bölümleri ile 4/5/6 Ağu ve 1 Eyl günlük satırları yalnızca AGENTS.md'de duruyordu, artık ikisi de aynı.

### 🖥️ exe — 15 Eyl'de yeniden derlendi (16 Eyl'de tekrar — bkz. yukarı)
`python build_and_deploy.py` ile derlenip `C:\Users\memoc\UltronApp\ULTRON`'a
dağıtıldı (OneDrive dışında derlenir: `--workpath C:\Users\memoc\ultron_build_tmp`,
`--distpath C:\Users\memoc\ultron_dist_tmp`). **Eski "exe 28 Tem'den kalma"
uyarısı yanlıştı** — 1 Eyl oturumu da derlemiş; doğrusu artık 15 Eyl.

⚠️ **Boyut:** uygulama ~585 MB (exe 21 MB + `_internal` 564 MB). Ama hedef
klasörde 12 Ağu'dan kalma **iç içe bir `ULTRON\ULTRON\` kopyası** (585 MB)
duruyor ve toplamı 1,2 GB'a çıkarıyor. Ölü ağırlıktır, hiçbir şey onu
kullanmıyor; silinebilir. `deploy_build` sadece dist'te BULUNAN girdileri
üzerine yazar, fazlalıkları temizlemez.

### 🌐 WEBHOOK API — canlıya bağlandı (15 Eyl)
`features/webhook_api.py` artık üç kapıyla korunuyor (token · Content-Type ·
Origin yokluğu), yalnız `127.0.0.1`'e bağlanıyor ve **varsayılan KAPALI**.
Ayarlar'da açılır; token "Üret" düğmesiyle oluşturulur, token yoksa sunucu
hiç başlamaz. Telefon tarafında istek başlığı: `X-Ultron-Token: <token>`.
Riskli komutlar onay kartında durur ve cevapta `onay_bekliyor: true` döner —
çağıran işin yapıldığını sanmasın.

⚠️ `tests/test_all_features.py::test_search_execution_wikipedia` **ağa çıkıyor** ve yük
altında kırılgan; izole çalıştığında geçiyor. "684 yeşil" derken bunu hesaba kat.

### ✅ Çalışan ve canlıda doğrulanmış
WhatsApp gönderimi · Gmail gönderimi · Telegram köprüsü (@Ultrontau_bot: metin, sesli mesaj,
ekran görüntüsü, dosya alma, hızlı butonlar + slash komutlar) · uzaktan klavye/tuş emülasyonu ·
özel kısayollar · TTS (edge, erkek ses) + wake word · sabah brifingi + akşam raporu ·
zamanlanmış görevler · otomatik hafıza · dosya bulucu · pano sihirbazı · pomodoro ·
streaming LLM yanıtı · istatistik sayfası · system tray · tek kopya kilidi · installer/exe ·
**öğrenme katmanı (geçmiş sohbet arşivi + alışkanlık + düzeltmeden öğrenme)** ·
**öneri motoru (alışkanlıktan zamanlanmış görev / kısayol)** ·
**👁️ OCR ekran okuma & tıklama (Windows.Media.Ocr)** ·
**📅 Takvim entegrasyonu (Yerel DB + Keysiz ICS aboneliği)**.

### 🆕 12 Ağu özellik paketi — düzeltildi, **canlı doğrulama kullanıcıda**
Arka plan uygulama yönetimi · pencere geçişi/listeleme · derin medya (WinRT çalan şarkı,
Spotify URI, lrclib sözler) · akıllı ekran takipçisi · canlı çift yönlü sesli sohbet ·
masaüstü avatarı + 1-tık hızlı eylem barı · donanım seviyesi yazma/kısayollar.

13 Ağu'da tamamı incelendi; 13 bulgunun hepsi düzeltildi ve `tests/test_intent_routing.py`
ile kilitlendi (658 test yeşil). **Ama bunlar henüz kullanıcı tarafından canlıda
denenmedi** — "test yeşil" ile "canlıda çalışıyor" bu projede ayrı iki iddia
(12 Ağu paketinin testleri de yeşildi, özelliklerin yarısı çalışmıyordu).


### 📅 TAKVİM — `features/calendar_tools.py` (5 Ağu 2026)

Üç parçalı takvim altyapısı:
1. **Yerel Takvim:** `takvim_etkinlikleri` SQLite tablosu. İnternetsiz ekle/sil/sorgula.
2. **ICS Aboneliği:** Google Calendar / Outlook "gizli iCal adresi" üzerinden tek yönlü okuma (OAuth/API key gerektirmez). `tau_window.py` içinde 30 dakikada bir otomatik arka plan senkronizasyonu.
3. **ICS Dışa Aktarım:** Yerel etkinlikleri `.ics` dosyası yapıp dışa aktarabilme.
4. **Hatırlatma Köprüsü:** Etkinlik eklenince `hatirlatmalar` tablosuna N dakika öncesine kayıt yazılır — mevcut bildirim/Telegram/toast sistemi doğrudan kullanılır.

### 👁️ OCR EKRAN OKUMA & SEÇME — `features/screen_reader.py`, `screen_context.py`, `level3_ocr.py` (4 Ağu 2026)

Windows yerleşik OCR motoru (`Windows.Media.Ocr`) kullanılarak 0.2 saniyede model indirmesiz ve internetsiz ekran anlama:
- Ultron'un arkasındaki pencereyi yakalar.
- Kelime çöplüğü yerine uzamsal yakınlığa göre numaralı seçilebilir öğe listesi sunar ("ekranda ne var" → "3'ü aç").
- Gizlilik: Ekran içeriği **sadece yerel modellere** (Ollama/Kobold) iletilir, Gemini'ye gönderilmez.
- AIP Level 3 Vision: Düğme koordinatını tespit edip güvenli tıklama sağlar (çakışma/pencere kayması durumunda tıklamayı iptal eder).

### 🧠 ÖĞRENME KATMANI — `features/chat_learning.py` (3 Ağu 2026)

Ultron'un hafızası üç parçaydı ve üçü de kısaydı: `memory` (sadece açıkça öğretilenler),
`recent_context` (son 6 mesaj, pencere kapanınca uçar), `sohbet_gecmisi` (300+ kayıt ama
**hiçbir yerde okunmuyordu**). Artık ayrı bir arşiv (`%APPDATA%\ULTRON\ogrenme.db`) var:

| Sütun | Ne yapar | Nerede devrede |
|-------|----------|----------------|
| **Epizodik geri çağırma** | Mesaja en alakalı geçmiş konuşmaları FTS5 + BM25 ile bulur, prompt'a `[GEÇMİŞ KONUŞMA ARŞİVİ]` bloğu olarak koyar | `MemoryContextLayer` → yalnızca `GENERAL_CONVERSATION` / `WEB_SEARCH` (deterministik komut arşive sorgu atmaz) |
| **Örüntü çıkarımı** | Sık komutlar, saat alışkanlıkları, sık kişi/uygulama, sık konular — saf SQL toplaması, LLM yok | `profil_satirlari()` → prompt'taki `[ULTRON'UN GÖZLEMLERİ]`; `ogrenme_raporu()` → "ne öğrendin" |
| **Düzeltmeden öğrenme** | Anlaşılmayan cümlenin ardından kullanıcı aynı şeyi başka türlü söyleyip başardıysa, eski ifade o niyete bağlanır (2 gözlem şart) | `IntentAnalyzerLayer` → LLM niyet çözücüden ÖNCE |

Kayıt akışı: `engine.process()` her turu `kaydet()` ile yazar (ham cümle + niyet + başarı +
kanal + etiket); masaüstünde cevap streaming olduğu için `AssistantController.log()`
`cevabi_tamamla()` ile cevabı sonradan doldurur. Açılışta `gecmisi_iceri_al()` eski
`sohbet_gecmisi`ni **artımlı** olarak arşive alır (296/304 kayıt; kalanlar sır/kontrol filtresi).

Komutlar: `ne öğrendin` · `hakkımda ne biliyorsun` · `şunu unut: <ifade>` · `öğrendiklerini unut`.

### 💡 ÖNERİ MOTORU — `features/suggestions.py` (3 Ağu 2026, 2. tur)

Öğrenme katmanı alışkanlığı çıkarıyordu ama çıktısı RAPORDA kalıyordu; kullanıcının
onu kendi eliyle göreve çevirmesi gerekiyordu. Öğrenmenin işe dönüştüğü yer burası.

| Öneri tipi | Kaynak örüntü | Kabul edilince |
|-----------|---------------|----------------|
| **Zamanlama** | `oruntuler()['zaman']` — dilim payı ≥%50, **≥5 gözlem**, en yoğun SAAT | `scheduler.gorev_ekle` (her gün HH:00) |
| **Kısayol** | `oruntuler()['sik_komut']` — ≥5 tekrar, ≤60 karakter | `custom_shortcuts.ekle` |

Komutlar: `önerilerin` · `bekleyen öneri var mı` · `1. öneriyi uygula` · `1. öneriyi reddet`.
Öneriler `ne öğrendin` raporunun sonuna da eklenir (keşif tek komuta bağlı kalmasın).

**Güvenlik kapıları (hepsi tuzaklar tablosunda gerekçeli):** kendiliğinden uygulama YOK ·
belirsiz seçimde tahmin YOK · reddedilen bir daha sorulmaz · zaten kurulu olan
önerilmez · doğrulanamıyorsa (cursor yok) öneri üretilmez · beyaz liste
`chat_learning.OGRENILEBILIR_INTENTLER` ile ORTAK (mesaj gönderen niyet öneriye dönüşmez) ·
yanlızca tek komutla geri alınabilir eylemler.

Zamanlanabilir niyetler `ZAMANLANABILIR` sözlüğünde: brifing, akşam raporu, hava, döviz,
analiz raporu. **`PLAY_MUSIC` bilerek YOK** — kullanıcı uyanmadan müzik başlatmak
istenmeyen bir yan etkidir.

### 🔨 Eksik kalanlar / Raftakiler
1. Öneri motoru sonraki adım: önerinin **proaktif** sunulması (şu an kullanıcı sormalı
   ya da raporu açmalı). Akşam raporuna tek satır iliştirmek doğal yer olur —
   ama dırdır sınırı (aynı öneri kaç günde bir) önce kararlaştırılmalı.

### ✔️ 28 Tem'de kapatılanlar & doğrulananlar
* **Dosya Gönderim Doğrulaması:** Kullanıcı canlıda test etti, WhatsApp/Telegram/Mail dosya gönderiminin sorunsuz çalıştığını onayladı.
* **Veri Yolu Birleştirmesi (`2e4369a`):** Tüm veriler `%APPDATA%\ULTRON` altında toplandı (`user_memory.py` ve `tau_backend.py` dahil). Exe ve Python ortamları tamamen senkronize.
* **Git Sync:** Tüm yerel commit'ler GitHub (`origin/main`) deposuna pushlandı. 345 testin tamamı yeşil.

---

## 📅 Oturum Günlüğü

| Tarih | Yapılan | Sonuç |
|-------|---------|-------|
| 4 Kas | **⚙️ ÇEKİRDEK AYARLARI SIFIRDAN.** Kullanıcı aradığını tek seferde bulmak istedi. 7 bölümlük menü + kaydırılan kartlar + arama (Türkçe harf katlamalı) + değişiklik sayacı / Geri al / Ctrl+S; yalnız seçili sağlayıcının alanları; 5 ayar ekrana geldi; takvim/hatırlatma ön-uyarısında 0 artık kapatıyor; Canlı Konuş kapatılınca açık sunucu duruyor | ✅ **1082 test yeşil** · ekran PNG'ye çizilip bakıldı · exe 4 Kas 21:34 |
| 2 Kas (6) | **👆 CANLI KONUŞ DOKUN-KONUŞ + SESLİ KISA CEVAP.** Kullanıcı iPhone'da denedi: çalışıyor ama sürekli dinleme döngüsü istemiyor, cevap gecikmesi uzun. Sayfa varsayılanı dokun-konuş (`hazir` durumu: mikrofon açık, ses işlenmez), "Sürekli dinle" seçenek. Sesli turda `SESLI_KURAL` (≤2 cümle; Telegram hariç). Ölçüm: kullanıcının modeli qwen2.5:7b → 9,9 sn; qwen3:4b-instruct + kısa kural → 3,3 sn | ✅ **1048 test yeşil** (önce 1046) · tarayıcıda sahte mikrofonla doğrulandı · exe derlendi (3 Kas 00:26) |
| 2 Kas (5) | **🔐 FAZ D.** (1) `plan_executor._adim_guvenlik` `arac.intent` okuyordu (alan `intentler`) → niyete bağlı güvenlik kuralları plan adımında ölüydü; çok adımlı komutta `klavye_tusu` Alt+F4 onaysız basılıyordu, medya adımı gereksiz onay istiyordu. (2) TV sesinin kaynağı doğrulandı: odak ekranında boş kutuda Enter → örtük gönderim → mikrofon düğmesine tıklama. `app.js` boş Enter'ı yutar. İkisi de önce kırılan testle kilitli | ✅ **1046 test yeşil** (önce 1040) · tarayıcıda gerçek Enter ile doğrulandı · exe derlendi |
| 2 Kas (4) | **🎙️ CANLI KONUŞ (Faz C).** Telefonda Ultron'la sesli konuşma: `features/canli_konus.py` (yalnız 127.0.0.1, `tailscale serve` taşır, bellekte token, Origin/içerik/boyut/tek-cümle kapıları) + mobil sayfa (ses algılama, sözünü kesme, yazı kutusu). Telegram `/canli` + menü düğmesi. Onay ve teklif sesle, `ses_kapisi` geçerli. edge-tts 7.2.8 → 403 (masaüstünde gTTS yedeği yüzünden görünmüyordu) → 7.3.1 + Canlı Konuş/Telegram sesli yanıta gTTS yedeği. `scripts/canli_gecikme.py`: STT 0,8 · model 3,0 · TTS 2,4 sn, uçtan uca ort 7,5 sn | ✅ **1040 test yeşil** (önce 1006) · tarayıcıda sahte motorla doğrulandı · ⚠️ gerçek telefonda denenmedi, exe yok |
| 2 Kas (3) | **💡 İZİNLİ İNİSİYATİF + SOHBET MODU.** Faz A: gerçek çok turlu sohbet (`features/sohbet.py`, `/api/chat`, emoji/kalıp soru kodla temizlenir, sınav 7/20 → 17–18/20; commit `50f8702`). Faz B: `features/inisiyatif.py` — takvim/mola/gece/alışkanlık teklifleri, günde ≤8, 30 dk aralık, 23–08 sessiz, ret geri gelmez, masada değilse Telegram düğmesi; sohbetten `[ÖNERİ: …]` etiketi sıkı filtreyle (görünür soru + ayrıştırılabilir + saat uyumu). Evet demeden hiçbir şey yürümez | ✅ **1006 test yeşil** (önce 962) · sınav 15–16/20 · ⚠️ canlı denenmedi, exe yok |
| 2 Kas | **⚡ OLLAMA HAZIR TUTMA + DAYANIKLILIK.** Faz 0+1 commit `858a25e` + push; exe derlemesi iptal. Arşiv + ölçüm: yavaşlık soğuk başlangıç (26,8 sn → sıcak 1 sn), kararsızlık Ollama hataları + eski exe'deki onay hatası. Hazır tutma (-1, açılışta ısıt, çıkışta bırak), otomatik `ollama serve`, tek yeniden deneme (zaman aşımı hariç), anlaşılır hata metni, niyet önbelleği hatayı tutmuyor, Telegram "yazıyor…" | ✅ **942 test yeşil** (önce 916) · canlı: ilk soru 3,1 sn · ⚠️ exe derlenmedi, commit yok |
| 21 Eyl | **🎙️ CANLI SESLİ SOHBET + ⚡ GECİKME.** Kullanıcı "canlı sesli sohbeti komple elden geçir, bir de çok yavaş cevap veriyor" dedi. **(1)** Oturum kuralları `features/duplex.py`'ye taşındı (durum makinesi): "müziği durdur" artık sohbeti kapatmıyor, 2 sessizlik/2 hata/10 dk tavanı, kapanış özeti, tek gerçek kaynak. `tests/test_duplex.py` (36 test) + arayüz bağlantı testleri yeniden yazıldı. **(2)** Yavaşlık ÖLÇÜLDÜ: `ollama ps` 7b'nin %55'inin işlemcide çalıştığını gösterdi (4 GB VRAM'e sığmıyor) → 10 token/sn; 3b %100 GPU, 74 token/sn. Katman ölçümü: sohbet turunda niyet katmanı 2,1 sn (LLM çağrısı), uygulama açmadaki 1,2 sn ise ölçüm yan etkisi (pencere bekleme tavanı). Kod tarafında `keep_alive` 30 dk, niyet önbelleği, düşünen modellere `think:false`; token tavanı/JSON zorlamasının hız kazandırmadığı dürüstçe not edildi. Kullanıcı `qwen3:4b`'yi seçti, indirme ağ hatasıyla takıldı, kendisi indirecek | ✅ **838 test yeşil** (önce 797) · ⚠️ canlıda denenmedi, model değişimi bekliyor |
| 16 Eyl | **🎙️ SES KATMANI — MİKROFONSUZ ÖLÇÜM + 7 DÜZELTME.** Kullanıcı "sesli yönetimi kullanacağız" dedi ama mikrofonu yoktu. Teşhis ölçümüyle PC'de çalışan dahili mikrofon bulundu (hoparlörden 1 kHz bip → mikrofonda 12 kat sinyal); config ise "Stereo Karışımı"na ayarlıydı. Kod okunurken canlı sesli sohbetin tanımsız `_on_wake_word` çağırdığı görüldü (13 Ağu'dan beri ölü). `scripts/ses_testi.py` yazıldı: edge-tts (Ahmet/Emel × 3 hız) → Vosk wake word + Google/Vosk STT → gerçek niyet zinciri. İlk çalıştırma **yazılı komutta da** bir hata buldu ("25 dakika odaklan" → WINDOW_FOCUS) ve yanlış uyanmayı ölçtü (%13). Güven puanı ayırt etmedi; "hey"+"ultra" art arda kuralı 150 örnekte karşılaştırılıp seçildi. Yeni: `features/mic_devices.py`, Google→Vosk yedeği, Telegram sesli yanıt (`send_voice` — 15 Eyl'de ölü kod diye silinmişti, bu kez bağlantı testle kilitli), Ayarlar'da canlı seviye çubuğu, `tests/test_olu_referans.py` (git geçmişindeki iki eski hatayı yakaladığı doğrulandı), `tests/conftest.py`. Testler: `test_mic_devices`, `test_ses_tanima` (gerçek WAV'larla çevrimdışı Vosk dahil), `test_telegram_sesli_yanit`, `test_duplex_dongusu`, Ayarlar mikrofon testleri, yönlendirme tablosuna 9 pomodoro/pencere satırı | ✅ **797 test yeşil** (önce 727) · ölçüm: "Hey Ultron" 12/12, yanlış uyanma 17/131 → 4/126, Google 32/32, Vosk 26/32 · exe derlenip dağıtıldı · ⚠️ canlıda denenmedi, commit yok |
| 1 Eyl | **🚀 GÜNLÜK HAYAT ENTEGRASYON PAKETİ & 6 YENİ YETENEK + OTOMATİK DERLEME.** Kullanıcının "hepsini ekle, her adımda test et açıklarını bul ve düzelterek ekle" talimatı üzerine 6 yeni modül ve sistem entegrasyonu aşamalı inşa edildi. **(1) Finans & Bütçe Takibi (`features/finance_tracker.py`):** `harcamalar` tablosu, `FINANCE_TRACK` niyeti, harcama kaydı ("markete 350 TL harcadım"), Türkçe ek toleransı (`\w*`) ve harcama özeti. **(2) Derleme & Dağıtım Otomasyonu (`build_and_deploy.py`):** `pyinstaller ULTRON.spec` derlemesini otomatize edip OneDrive dışındaki `C:\Users\memoc\UltronApp\ULTRON` klasörüne kopyalama. **(3) Yerel HTTP Webhook API (`features/webhook_api.py`):** iOS Shortcuts/Android Tasker/Home Assistant entegrasyonu için harici kütüphanesiz HTTP sunucusu (`8899` portu, `/api/command`, `/api/status`). **(4) Proaktif Olay Motoru (`features/proactive_events.py`):** Takvimde başlayacak toplantıya 15 dk kala otomatik bildirim, mola ve su içme uyarısı. **(5) Proaktif Öneri Entegrasyonu (`features/suggestions.py` & `briefing.py`):** Akşam ve sabah raporlarının sonuna tek satırlık aktif öneri kartı (`tek_satir_oneri_sun`). **(6) Telegram Çift Yönlü Sesli Yanıt (`features/telegram_bridge.py` & `speech.py`):** Telegram sesli mesajlarına Edge-TTS ile üretilen ses notu (`send_voice`) ile yanıt verme + `Optional` tip tanımı fiksi. **(7) Otomatik Süreç-Rutin Tetikleyici (`core/layers/routine_engine.py`):** VS Code (`code.exe`) / PyCharm açılınca çalışma moduna geçiş. ⚠️ **15 EYL DÜZELTMESİ:** bu oturumun işi commit EDİLMEDİ ve yazılan üç modülden ikisi (`webhook_api`, `proactive_events`) uygulamadan hiç çağrılmıyordu — testleri yeşildi ama özellik yoktu. Telegram sesli yanıt üçlüsü de (`send_voice`, `metni_sese_cevir_dosya`, `toggle_duplex_voice`) hiçbir yerden çağrılmıyordu. Ayrıca finans modülü Türkçe binlik ayracını yanlış okuyordu ("1.200 TL" → 1,20 TL). Hepsi 15 Eyl denetiminde yakalandı. | ⚠️ 671 test yeşildi ama **iddia ≠ gerçek** — bkz. 15 Eyl |
| 15 Eyl (3) | **🐞 6 HAFTALIK SESSİZ HATA + exe.** Ayarlar ekranına webhook alanları eklerken ona ilk kez test yazıldı (`tests/test_settings_view.py`) ve test hemen **mevcut bir hatayı** ortaya çıkardı: `save_settings`, 5 Ağu'dan (`cf31002`) beri hiç tanımlanmamış olan `_pozitif_sayi`'yı çağırıyordu → **"Kaydet" düğmesi `AttributeError` fırlatıyor, hiçbir ayar kaydedilmiyordu.** Qt slot istisnasını yuttuğu için uygulama çökmüyor, kullanıcı yalnızca "bir şey olmadı" görüyordu. Metot yazıldı (geçersiz/boş girdi varsayılana düşer), 9 test kilitledi. **exe yeniden derlenip dağıtıldı** — 1 Eyl'den beri ilk kez, bugünkü tüm düzeltmeler dahil | ✅ **727 test yeşil** (önce 718) |
| 15 Eyl (2) | **⚡ PERFORMANS + 🌐 WEBHOOK CANLIYA.** Ölçülerek üç darboğaz kapatıldı: **(1)** ağır ses bağımlılıkları tembel import edildi — açılış importu **2.784 ms → 678 ms** (%76); pygame tek başına 1.671 ms tutuyordu ve numpy + pkg_resources zincirini çekiyordu, üçü de yalnız fonksiyon içinde kullanılıyordu. **(2)** uygulama açmadaki sabit `time.sleep(1.2)` yoklamaya çevrildi ("chrome aç" 1212 ms'in 1200'ü uykuydu); yeni pencere VEYA odak değişimi beklenir, tavan yine 1,2 sn yani en kötü durum eskisiyle aynı. **(3)** hava/döviz 10 dk önbelleğe alındı (1134 ms / 1011 ms → 0 ms) ve çevrimdışıyken bayat değer **yaşıyla birlikte** dönüyor — brifingin o bölümü artık internet yokken tamamen düşmüyor. **Webhook API canlıya bağlandı:** üç bağımsız kapı (token / Content-Type / Origin yokluğu), yalnız 127.0.0.1, varsayılan kapalı, tokensiz başlamaz; Ayarlar'a açma anahtarı + port + token üreteci eklendi; `do_POST` reddettiği isteğin gövdesini de boşaltıyor (yoksa istemci hata mesajı yerine bağlantı kopması görüyordu). Yeni testler: `test_acilis_hizi.py` (süre değil SEBEP ölçer — ağır kütüphane açılışta yükleniyor mu), `test_pencere_bekleme.py`, `test_brifing_onbellek.py`, `test_webhook_api.py` yeniden yazıldı | ✅ **718 test yeşil** (önce 684) |
| 15 Eyl | **🧹 KOMPLE ELDEN GEÇİRME + BİR AYLIK İŞİN COMMIT'İ.** Ulaşılabilirlik denetimi (import grafiği uygulamanın giriş noktasından yürütüldü): `webhook_api` ve `proactive_events` yazılmış, testleri yeşil, **uygulamadan hiç çağrılmıyordu** — 12 Ağu'daki hata sınıfının aynısı. Ölçülen bulgular: **(1)** prompt LLM'e olmayan webhook yeteneğini gerçek diye söylüyordu; **(2)** Türkçe binlik ayracı sessiz para hatası veriyordu (`"1.200 TL"` → 1,20 TL); **(3)** harcama özeti zaman penceresizdi (`tarih` sütunu + indeksi duruyordu, hiçbir sorgu kullanmıyordu); **(4)** kategori filtresi toplama uygulanıp dağılıma uygulanmıyordu; **(5)** `with sqlite3.connect()` bağlantı kapatmıyordu (30 sn'lik döngü → günde binlerce tanıtıcı); **(6)** mola sayacı import anında başlıyordu. Para kuruşa (INTEGER) geçirildi. Proaktif olaylar `_autonomous_tick`'e bağlandı (sohbet + toast + Telegram), mola `GetLastInputInfo` ile gerçek hareketsizliğe bağlandı. Ölü kod silindi: `telegram_bridge.send_voice`, `speech.metni_sese_cevir_dosya`, `speech.toggle_duplex_voice`. **Düzeltme sırasında kendi eklediğim regresyon** (`_SAYI` gruplanmamış → "3'ü kapat" FINANCE_TRACK'e düştü) yönlendirme tablosu tarafından yakalandı ve kilitlendi. Performans ölçüldü: açılış importu 2,78 sn (%62'si pygame), niyet yönlendirme 1,2 ms (sağlam), `chrome aç` 1212 ms'in 1200'ü sabit `sleep`, hava durumu 955 ms önbelleksiz | ✅ **684 test yeşil**, commit `ad399c4` |
| 13 Ağu | **🔍 12 AĞU ÖZELLİK PAKETİNİN İNCELEMESİ + 13 DÜZELTME.** 8 yeni özellik (arka plan yönetimi, pencere geçişi, derin medya, ekran takibi, canlı sesli sohbet, avatar hızlı bar, donanım klavyesi, ekran özetleyici) okundu ve iddialar **ölçülerek** doğrulandı. 3 kritik + 3 yüksek + 7 orta bulgu çıktı, hepsi düzeltildi: **(1)** arka plan katili masum cümlede uygulama öldürüyordu (ölçüm: "saat 3'te hatırlat" → ChatGPT kapandı; "chrome aç" → Chrome öldü) → tek turluk bayrak + katı komut kalıbı + tek giriş noktası `arka_plan_komutu_isle`; **(2)** medya listesindeki çıplak "başlat"/"oynat" 4 komutu kaçırıyordu ("chrome başlat" dahil — eski özellik regresyonu); **(3)** klavye dolgu temizliği metni kesiyordu ("yaz: basit bir deneme" → "yaz:") ve "bana bir şiir yaz ve gönder" aktif pencereye tuşlanıyordu; **(4)** pencere geçişi özelliği tümüyle ölüydü (araç `intent=`siz kaydedilmiş, 5 komutun 5'i GENERAL_CONVERSATION/FILE_TRANSFER'a düşüyordu) → `WINDOW_FOCUS` niyeti; **(5)** duplex ses döngüsü worker thread'de QTimer kurduğu için hiç dönmüyordu + "hava **dur**umu" sohbeti kapatıyordu; **(6)** ekran takipçisi Ultron'un kendi sohbetini okuyup kendini tetikliyordu; ayrıca WinRT play/pause ayrımı, `surec_kapat` tam ad eşleşmesi, çift `_set_ai_state`, avatar `set_state`'in WebEngine'de sessiz kalması, 30 FPS boş timer, liste gürültüsü/numara kayması, ikiz mantık. **Yeni: `tests/test_intent_routing.py`** — cümle → niyet tablosu (30 satır). CLAUDE.md ↔ AGENTS.md ikizleri o gün hâlâ ayrıktı (OCR/Takvim bölümleri yalnızca AGENTS.md'deydi) — **15 Eyl'de senkronlandı** | ✅ **658 test yeşil** (önce 647), yönlendirme 30/30 |

| 5 Ağu (2) | **📦 GIT SYNC + README:** 4–5 Ağu'nun commit'siz duran tüm işi commit edildi (`cf31002`: takvim, planner revizyonu, pencere odaklama, OCR fiksleri, koyu başlık çubuğu — 26 dosya / +2579 satır) ve `origin/main`'e pushlandı. `README.md` v3.0 durumuna göre baştan yazıldı (`d01897d`): yetenek listesi, 14 katmanlı mimari, AIP fallback zinciri, config tablosu, test talimatı. **NOT: CLAUDE.md ↔ AGENTS.md ikizleri ayrıştı** — AGENTS.md'deki OCR/Takvim bölümleri ve 4 Ağu satırı CLAUDE.md'de yoktu (15 Eyl'de kapatıldı) | ✅ Repo temiz, 631 test yeşil |
| 6 Ağu | **👾 MASAÜSTÜ CANLI AVATAR (FLOATING HOLOGRAPHIC WIDGET):** `ui/components/floating_avatar.py` & `floating_chat_bubble.py` — masaüstünde süzülen, şeffaf arka planlı, sürüklenebilir, Odak Modu holografik çekirdeği (dış kutu kılıfı yok). Tek tıkla hızlı komut baloncuk girişi, çift tıkla ana pencere toggle, sağ tık tema/odak menüsü. `tau_window.py` ve sistem tepsisi entegrasyonu (`👾 Masaüstü Avatarı (Aç/Kapat)`). `tests/test_floating_avatar.py` (4 test) | ✅ **635 test yeşil** (20 sn) |
| 5 Ağu | **🧠 PLANNER MOTORU REVİZYONU, TAKVİM, ODAK & OCR FİKSİ:** `core/planner.py` — `cok_adimli_olabilir` kapısına eylemsel bağlaç (`aç ve`, `yaz ve`, `oku ve`), sıra kelimeleri ve numaralı liste regex'leri eklendi. `PLANNER_ISTEMI` prompt'una 2/3 adımlı few-shot JSON örnekleri entegre edildi. `plan_executor.py` adımlar arası dinamik bağlam aktarımı (`birikmis_veri` → `bulunan_dosya` ikamesi). `features/calendar_tools.py` ICS senkronu. **🖥️ Pencere Odaklama Motoru (`core/world_state.py`):** `acik_pencereleri_listele`, `pencereyi_one_getir`, `uygun_pencereyi_odakla`. **👁️ Vision OCR Fiksi:** `metni_bul` yönelme ekleri ('1'yi aç' → '1'e'/'1') ve rakamlı hedeflerde ilk adaya (`sira=0`) otomatik tıklama kuralı. `KOMUTLAR.md` güncellemesi | ✅ **631 test yeşil** (20 sn) |
| 4 Ağu | **👁️ OCR & ODAK FIX & DOĞAL DİL:** `features/screen_reader.py`, `screen_context.py`, `level3_ocr.py` (Windows.Media.Ocr ile model/internetsiz 0.2sn ekran okuma, "ekranda ne var" numaralı seçim listesi, yerel model gizlilik kuralı, AIP Level 3 Vision tıklama). Odak modu Web Overlay qwebchannel protocol fix + Chromium 83 CSS uyumu. Doğal dil niyet regex'leri & araç içi ayrıştırma düzeltmeleri (%75 → %100 niyet routing) | ✅ 455+ test yeşil + canlı doğrulandı |
| 3 Ağu (2) | **💡 ÖĞRENME KATMANI FAZ 2:** `features/suggestions.py` — örüntüden zamanlanmış görev / kısayol önerisi (sorar, kurmaz; reddedilen geri gelmez; numara gösterilen sıradan çözülür). Arşive **ruh hâli damgası** + rapora ruh hâli bölümü (prompt'a girmez). İstatistik sayfasına 3 öğrenme kartı. `chat_learning`'e `ornek`/`saat` alanları — rapor artık ASCII değil kullanıcının kendi cümlesini gösteriyor. Zırha JSON durum dosyaları eklendi. `tests/test_suggestions.py` (26 test) + 6 ruh hâli testi. **Kullanıcının canlı testinde iki hata çıktı ve düzeltildi:** (1) `[Telegram] ` kanal öneki `ornek` üzerinden öneriye sızıyordu → `kanalsiz()`; (2) aynı iş için iki kısayol öneriliyordu → niyet başına tek. İkisi de teste bağlandı | ✅ **455 test yeşil** + canlı: alışkanlık → öneri → kabul → görev kuruldu, kurulan tekrar sorulmadı, "film önerilerin var mı" komuta dönüşmedi |
| 3 Ağu | **🧠 ÖĞRENME KATMANI:** `features/chat_learning.py` — ayrı `ogrenme.db` (FTS5+BM25 geri çağırma, örüntü çıkarımı, düzeltmeden öğrenme, sır filtresi). Motor/niyet/prompt/UI entegrasyonu, `LEARNING_REPORT` niyeti + `ogrenme_raporu` aracı, `IntentAnalyzerLayer(hafif=)` ile geçmiş sınıflandırma, `tests/safety.py`'ye kalıcı veri koruması, `tests/test_chat_learning.py` (53 test) | ✅ **423 test yeşil** + canlı: 296 geçmiş konuşma arşive alındı (0.6 sn), geri çağırma 1-3 ms, qwen2.5:7b "kedinin adı Pamuk"/"Dark dizisini seviyorsunuz" diye HATIRLADI |
| 31 Tem (3) | **🔊 Akıllı Ses Kontrolü & Yazım/Kalıp İyileştirmesi:** `system_control.py` + `pipeline_layers.py`; `yao`→`yap`, `yüksel`→`yükselt`, `arttir`→`artır` yazım hataları ve `en yüksek`, `fulle`, `kökle`, `son ses` seviye ifadeleri eklendi (Codex oturumu) | ✅ 352 test yeşil + canlı doğrulandı |
| 31 Tem (2) | **⭐ Dinamik Özel Kısayol Yöneticisi:** `features/custom_shortcuts.py` (%APPDATA%\ULTRON\custom_shortcuts.json), `kısayol ekle/sil` komutları, dinamik Telegram menüsü (Codex oturumu) | ✅ 351 test yeşil |
| 31 Tem | **📱 Telegram Hızlı Erişim Butonları & Slash Komutlar:** `hizli_klavye` + `set_bot_commands`, `/ekran` `/enter` `/brifing` `/menu` … (Codex oturumu) | ✅ 348 test yeşil |
| 30 Tem | **⌨️ Uzaktan Klavye / Tuş Emülasyonu:** `level4_input.send_keyboard_input` (pywinauto + ctypes fallback), `klavye_tusu` aracı, `KEYBOARD_INPUT` niyeti ve güvenlik seviyesi (Codex oturumu) | ✅ 348 test yeşil |
| 28 Tem | Proje baştan sona analiz edildi · Tüm commit'ler GitHub'a pushlandı (`846a100`) · `user_memory.py` ve `tau_backend.py` veri yolları `%APPDATA%\ULTRON` olarak güncellendi (`2e4369a`) · proje hafızası (CLAUDE.md / AGENTS.md) güncellendi | ✅ 345 test yeşil, repo temiz ve güncel |
|-------|---------|-------|
| 22 Tem | Backend/thread/onay fixleri, UWP açma, tray, saat parser'ı, AIP kuruldu, WhatsApp gönderimi, sohbet kalıcılığı, brifing, e-posta, istatistikler, Telegram köprüsü, TTS+wake word, halüsinasyon frenleri, STT insanileştirme, internet/hava/döviz düzeltmeleri | ✅ Canlı doğrulandı |
| 23 Tem | Otonom üçlü (zamanlanmış görevler + otomatik hafıza + dosya bulucu), tek kopya kilidi, mikrofon fallback, streaming, pano, pomodoro, tema cilası, **installer (371MB exe)**, Telegram süper paketi (ekran görüntüsü/sesli mesaj/dosya), KOMUTLAR.md | ✅ Commit `ef7cd79`'a kadar |
| 24–25 Tem | `llm_gateway` (LLM UI'dan söküldü — Telegram/görevler artık LLM cevabı alıyor), `llm_intent` (LLM niyet sınıflandırıcı), `memory_rag` (alakaya göre hafıza), `confirmed_executor` (onaylı WA/mail gönderilmiyordu — fix), `quick_tools` (hesap/saat/sayaç/not), `mood.py` yeniden yazıldı, engine'e canlı config, chat_view (girdi geçmişi, kod bloğu, hızlı öneriler, medya butonları) | ⚠️ **Commit edilmedi** |
| 27 Tem | CLAUDE.md yazıldı · 24–25 Tem'in işi commit edildi (`43e0103`) · KOMUTLAR.md'ye 5 yeni bölüm · **`tests/safety.py` güvenlik zırhı** — testler artık Chrome kapatmıyor/ses değiştirmiyor, zırhı kilitleyen 3 test eklendi | ✅ 52 test yeşil (2.9 sn) |
| 27 Tem (13) | **🔍 Faz 8 — REFLECTION:** `core/reflection.py`. İki deterministik kontrol: (1) kanıt — ekran görüntüsü diskte mi, kayıt DB'de mi; (2) **halüsinasyon freni** — hiçbir araç çalışmamışken LLM "açtım/gönderdim" diyorsa uyarı eklenir. `CLAUDE.md`'de yasak vardı ama doğrulayan yoktu. `tests/test_reflection.py` (21 test) | ✅ **345 test yeşil** |
| 27 Tem (12) | **🌍 Faz 6 — WORLD STATE:** `core/world_state.py`. Çalışan uygulama tespiti (temkinli eşleşme, 3 sn önbellek), pil, internet. "Spotify aç" → "zaten açıktı, öne getiriyorum". `tests/test_world_state.py` (23 test) | ✅ **324 test yeşil** + canlı: WhatsApp açık tespit edildi, internet kontrolü düzeltildi |
| 27 Tem (11) | **🧠 Faz 3 — TAKMA ADLAR:** `core/aliases.py`. "patronum Ahmet Kaya demek" → `kisi_coz`/`email_coz` rehberde bulamazsa takma ada sorar. Bulanık eşleşme YOK, sohbetten çıkarım YOK, rehber önce gelir, kimlik onay kartında görünür. `tests/test_aliases.py` (25 test) | ✅ **301 test yeşil** + canlı: açık öğretim kaydedildi, sohbet cümlesi kaydedilmedi, `patron` bulanık çözülmedi |
| 27 Tem (10) | **🔒 Gizli dosya filtresi kilitlendi:** `tests/test_gizli_dosyalar.py` (21 test). İki savunma hattı (indeksleme + gönderim), yanlış pozitif kontrolü, liste zayıflatma koruması. Öğrenilen: `.env` iki bağımsız mekanizmayla korunuyormuş | ✅ 276 test yeşil |
| 27 Tem (9) | **📄 Sayfalama + daraltma:** `sonuc_sayisi()`, `ara(offset=)`, sayfa başına 10, "devamını göster" komutu, sayfalar arası doğru seçim (offset düşülür). Kullanıcı geri bildirimi: "daha fazla dosya bulduysa diğerlerine bakmak isterdim". `tests/test_sayfalama.py` (19 test) | ✅ **246 test yeşil** + canlı: "rapor dosyalarını bul" → 26 dosya, 1-10 arası, "devamını göster" → 11-20 |
| 27 Tem (8) | **🛟 Faz 4 — RECOVERY ENGINE:** `core/recovery.py`. Başarısızlıkta deterministik alternatif zinciri (LLM yok, ~ms). Dosya bulunamadı → adı gevşetip tekrar ara → indeks bayatsa yenile → kullanıcıya sor. Ağ hatasında tek tekrar. `AracSonuc.hata_tipi` eklendi ("başarılı ama hedefe ulaşmadı"). Salt-okunur `indeks_ara` aracı. `tests/test_recovery.py` (31 test) | ✅ **214 test yeşil** + canlı: "ULTRON yedek spec bul" → bulunamadı → `ultron` diye gevşetip 10 dosya listeledi |
| 27 Tem (7) | **📂 Dosya açma:** `file_send`'e `ac` işlemi + `dosya_ac` aracı + `calistirilabilir_mi`. Belge sorusuz açılır, program onay kartından geçer (skor 80). "onu aç" artık çalışıyor. `tests/test_dosya_ac.py` (18 test) | ✅ **183 test yeşil** + canlı: "onu ac" doğru dosyayı açtı, "chrome ac" etkilenmedi |
| 27 Tem (6) | **🧭 Faz 2 — CONTEXT MANAGER:** `core/context_manager.py`. Kanal başına son dosya/kişi/uygulama/konu takibi (15 dk TTL), deiktik referans çözümü ("onu", "ona", çıplak "dosyayı"). Niyet analizinden ÖNCE çalışır. Sadece BAŞARILI komutlar bağlamı günceller. `tests/test_context_manager.py` (27 test, çoğu "çözMEMEsi gereken" durumlar) | ✅ **165 test yeşil** + canlı test: "ULTRON.spec bul" → "onu bana gönder" doğru dosyaya bağlandı |
| 27 Tem (5) | **🧠 Faz 1 — PLANNER:** `core/planner.py` (şemaya zorlanmış plan üretimi, doğrulama, kapı) + `core/plan_executor.py` (görev kuyruğu, koşullar, onay bekletme) + `ollama_json` (grammar-constrained JSON). Motor entegrasyonu: planner yürütmeden ÖNCE, sadece çok adımlı cümlede. Kanal başına onay akışı (evet/iptal/konu değişince düş). `tests/test_planner.py` (38 test) | ✅ **138 test yeşil** + canlı 7b testi: "önce hava, sonra döviz" → 2 adımlı plan, ikisi de yürüdü (24.5 sn); "chrome aç" planner'ı görmedi (2.5 sn) |
| 27 Tem (4) | **🧰 Faz 0 — ARAÇ DEFTERİ:** `core/tools.py` + `core/builtin_tools.py`. `ExecutionEngineLayer`'ın ~260 satırlık if/elif zinciri 24 isimli araca bölündü; katman artık sadece intent→araç dağıtımı yapıyor. Üç durumlu `AracSonuc` (islenmedi / hata / ok) eski zincirin iki ayrı başarısızlık anlamını koruyor. `tests/test_tools.py` (37 test) | ✅ **98 test yeşil** + uçtan uca duman testi (saat, hesap, not, odak, chrome aç, ses kıs) |
| 27 Tem (3) | **🖥️ Gerçek uygulama haline getirildi:** exe yeniden derlendi (dosya gönderimi dahil), `main.py`'ye `--tray` bayrağı (açılışta pencere değil tepsi), uygulama OneDrive dışına `C:\Users\memoc\UltronApp\ULTRON`'a taşındı, **3 kısayol** kuruldu (Masaüstü / Başlat menüsü / Başlangıç klasörü), veri dosyaları exe tarafına kopyalandı | ✅ Tepsi modunda çalıştığı doğrulandı (PID canlı, pencere açılmadı) |
| 27 Tem (2) | **📎 Telefondan dosya bul & gönder:** `file_index.py` (134k dosya, 12 sn, alt klasörler dahil, sır filtresi), `file_send.py` (ayrıştırma + Telegram/mail/WhatsApp), `sendDocument`, mail eki (MIMEMultipart), WhatsApp'a pano CF_HDROP + odak korumalı Ctrl+V, `FILE_TRANSFER`/`FILE_INDEX` intent'leri, başkasına gönderimde onay kartı, kanal ayrımı (`ctx.kanal`), 6 saatlik otomatik indeks tazeleme | ✅ **Kullanıcı canlıda doğruladı — "hepsi mis gibi çalışıyor"** (WhatsApp pano yolu dahil). Testler sonraya. |

---

*Bu dosyayı her gün sonunda güncelle — yarın buradan devam edeceğiz.*
