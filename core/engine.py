"""
ULTRON CORE ENGINE v1.0 — Central Pipeline Orchestration Engine
Executes all 14 layers in strict architecture order with zero hallucination & interactive security.
"""

from core.context import UltronContext
from core.layers.pipeline_layers import (
    InputCaptureLayer, NormalizationLayer, IntentAnalyzerLayer,
    EntityExtractionLayer, MemoryContextLayer, SecurityAnalyzerLayer,
    TaskPlannerLayer, ToolSelectionEngineLayer, PromptGeneratorLayer,
    LLMCoreLayer, ActionPlannerLayer, ExecutionEngineLayer,
    ResultCheckerLayer, ResponseBuilderLayer
)
from core.layers.routine_engine import RoutineEngine
from core.layers.self_reflection import SelfReflectionEngine
from core.context_manager import BAGLAM
from core.plan_executor import PlanYurutucu
from core.planner import BEKLIYOR, ONAY_BEKLIYOR, cok_adimli_olabilir, plan_uret
from core.reflection import yansit


# Onay bekleyen planlar kanal başına tutulur. Telefondan başlatılan bir planın
# onayı masaüstünde verilmemeli (dosya arama sonuçlarındaki kanal ayrımıyla
# aynı gerekçe).
_ONAY_KELIMELERI = (
    "evet", "onaylıyorum", "onayliyorum", "onayla", "tamam", "olur", "yap", "devam",
    "izin veriyorum", "izin verdim", "izin ver", "kabul", "kabul ediyorum",
    "ok", "okay", "peki", "başlat", "baslat", "çalıştır", "calistir"
)
_RET_KELIMELERI = (
    "hayır", "hayir", "iptal", "vazgeç", "vazgec", "dur", "yapma",
    "verme", "vermiyorum", "istemiyorum", "reddet"
)


class UltronCoreEngine:
    def __init__(self, db_manager=None, cursor=None, conn=None, config=None):
        self.db = db_manager
        self.cursor = cursor
        self.conn = conn
        self.config = config or {}
        # {kanal: (Plan, onaylanan_gorev_idleri)}
        self.bekleyen_planlar = {}

        # Initialize 14 layers
        self.l1_capture = InputCaptureLayer()
        self.l2_norm = NormalizationLayer()
        self.l3_intent = IntentAnalyzerLayer(self.config)
        self.l4_entity = EntityExtractionLayer()
        self.l5_memory = MemoryContextLayer(db_manager, self.config)
        self.l6_security = SecurityAnalyzerLayer()
        self.l7_planner = TaskPlannerLayer()
        self.l8_tools = ToolSelectionEngineLayer()
        self.l9_prompt = PromptGeneratorLayer(self.config)
        self.l10_llm = LLMCoreLayer(self.config)
        self.l11_action = ActionPlannerLayer()
        self.l12_exec = ExecutionEngineLayer()
        self.l13_checker = ResultCheckerLayer()
        self.l14_response = ResponseBuilderLayer()

        # Autonomous Engines
        self.routine_engine = RoutineEngine(db_manager)
        self.self_reflection = SelfReflectionEngine()

        # 🧠 Öğrenme arşivi: `sohbet_gecmisi`ndeki konuşmalar bir kez içeri alınır.
        # Artımlıdır (son id `meta`da) — ikinci açılışta yalnızca yeni satırlar
        # okunur, dolayısıyla her başlatmada çağrılması ucuzdur.
        self._ogrenme_arsivini_hazirla()

    def _ogrenme_arsivini_hazirla(self):
        try:
            yol = getattr(self.db, 'db_path', None)
            if not yol:
                return
            from features import chat_learning
            chat_learning.gecmisi_iceri_al(yol)
        except Exception as e:
            print(f"[ULTRON Ogrenme] Arsiv hazirlanamadi: {e}")

    def update_config(self, config: dict):
        """Ayarlar kaydedilince yeni config'i canlı uygular (yeniden başlatma gerekmez)."""
        self.config = config or {}
        self.l3_intent.config = self.config
        self.l5_memory.config = self.config
        self.l9_prompt.config = self.config   # ekran okuma gizlilik sınırı buna bakar
        self.l10_llm.config = self.config

    def process(self, raw_input: str, input_type: str = "text", recent_context: list = None,
                allow_llm: bool = False, kanal: str = "desktop") -> UltronContext:
        """
        Executes the 14-layer pipeline sequentially for every user prompt.

        allow_llm: True ise LLM cevabı da engine İÇİNDE üretilir (final_output hazır
        gelir) — zamanlanmış görevler ve Telegram bunu kullanır. False ise (masaüstü)
        enriched_prompt bırakılır; UI streaming worker'ıyla cevabı kendisi akıtır.

        kanal: komutun geldiği yer ("desktop" veya Telegram chat_id). Dosya arama
        sonuçları kanal başına tutulur — telefondaki "2'yi gönder" masaüstünde
        yapılmış aramanın dosyasını göndermesin.

        SQLite bağlantıları thread'ler arasında paylaşılamadığı için her çağrıda
        (worker thread'de çalışsa bile güvenli olacak şekilde) kendi bağlantısını açar.
        """
        own_conn = None
        cursor, conn = self.cursor, self.conn
        if self.db is not None:
            try:
                own_conn = self.db.get_connection()
                conn = own_conn
                cursor = conn.cursor()
            except Exception as e:
                print(f"[Ultron Engine] DB bağlantısı açılamadı, mevcut bağlantı kullanılacak: {e}")
                own_conn = None

        try:
            ctx = self._run_pipeline(raw_input, input_type, recent_context, cursor, conn,
                                     allow_llm, kanal)
            # Öğrenme kaydı BURADA: `_run_pipeline`ın erken dönüşleri var
            # (güvenlik kartı, rutin, plan onayı) — hepsi buradan geçer.
            self._ogrenmeyi_kaydet(ctx)
            return ctx
        finally:
            if own_conn is not None:
                try:
                    own_conn.close()
                except Exception:
                    pass

    def _run_pipeline(self, raw_input, input_type, recent_context, cursor, conn,
                      allow_llm=False, kanal="desktop") -> UltronContext:
        # 1. Input Capture
        ctx = self.l1_capture.process(raw_input, input_type)
        ctx.kanal = kanal or "desktop"
        if recent_context:
            ctx.recent_context = recent_context

        # 2. Input Normalization (Fixes typos: chorome -> chrome)
        ctx = self.l2_norm.process(ctx)

        # 2.4 CONTEXT MANAGER (Faz 2) — eksik referansları doldur.
        #     Niyet analizinden ÖNCE olmalı: "onu anneme gönder" cümlesinde
        #     dosya adı yoksa FILE_TRANSFER regex'i eşleşmez ve komut sohbete düşer.
        ctx = self._baglami_uygula(ctx)

        # 2.5 Onay bekleyen bir plan varsa, bu mesaj onay/ret cevabı olabilir.
        #     Niyet analizinden ÖNCE bakılır: "evet" tek başına anlamsız bir
        #     cümledir, boru hattı onu sohbete yollar ve plan sonsuza kadar asılı kalır.
        if ctx.kanal in self.bekleyen_planlar:
            cevaplandi, ctx = self._bekleyen_plani_isle(ctx, cursor, conn)
            if cevaplandi:
                return self.l14_response.process(ctx)

        # 2.6 SESLİ TAKİP — "ne dedin", "bir daha", "biraz daha kıs".
        #     Önceki tura dayanan kısa cümleler niyet analizinden ÖNCE çözülür:
        #     yoksa "sesi biraz daha aç" FILE_TRANSFER'a, "bir daha" sohbete düşer
        #     (features/sesli_takip.py). Komuta çevrilen cümle normal akıştan
        #     geçer ve ikame kullanıcıya bağlam notu olarak yazılır.
        takip = self._takibi_coz(ctx)
        if takip is not None:
            return takip

        # 3. Intent Analyzer
        ctx = self.l3_intent.process(ctx)

        # 3.1 SES KAPISI — mikrofondan duyulan ortam konuşması (TV, yan oda)
        #     hiçbir araç/plan/rutin çalıştıramaz; en fazla sohbet cevabı alır.
        #     Canlı kayıtta TV diyaloğu 18 plan ve ekrana tıklama tetikledi.
        ortam = False
        if input_type == "voice":
            from features.ses_kapisi import ortam_konusmasi_mi
            ortam = ortam_konusmasi_mi(raw_input)
            if ortam:
                ctx.intent = "GENERAL_CONVERSATION"
                ctx.intent_source = "ses_kapisi"

        # 4. Entity Extraction
        ctx = self.l4_entity.process(ctx)

        # 5. Memory Context
        ctx = self.l5_memory.process(ctx)

        if ortam:
            ctx = self.l9_prompt.process(ctx)
            ctx = self.l10_llm.process(ctx, allow_llm=allow_llm)
            return self.l14_response.process(ctx)

        # 5.5 TAHMİN KAPISI — sesle gelen cümlede niyeti regex değil LLM bulduysa
        #     bu bir tahmindir (çoğu kez yanlış duyulmuş cümle). Salt okuma
        #     dışındaki niyetler yürümez: ya onay sorulur ya tekrar istenir.
        #     (features/ses_kapisi.py — "…iş kuruş grubu" → döviz, "düzeni kapatır
        #     mısın" → Bilgisayar uygulaması başlatıldı.)
        if input_type == "voice":
            from features.ses_kapisi import tahmin_kapisi
            karar = tahmin_kapisi(raw_input, ctx.intent, ctx.intent_source, ctx.llm_entities)
            if karar is not None:
                komut, mesaj = karar
                ctx.execution_result = mesaj
                if komut:
                    ctx.security_level = "CONFIRM"
                    ctx.security_score = 60
                    ctx.security_message = mesaj
                    ctx.onay_komutu = komut
                    ctx.execution_success = False
                else:
                    # "Başarılı" çıktı: mesaj kullanıcıya gösterilir, LLM'e düşmez
                    # (düşerse model komutu yapmış gibi anlatabilir).
                    ctx.execution_success = True
                return self.l14_response.process(ctx)

        # 6. Security Analyzer (0-100+ Risk Rating)
        ctx = self.l6_security.process(ctx)

        # SECURITY INTERCEPT: If confirmation is needed or forbidden, STOP IMMEDIATELY!
        #
        # ⚠️ Çok adımlı cümleler hariç: regex sadece BİR intent seçti ama cümlede
        # birden fazla iş var. Tek intent'in güvenlik kartı tüm pipeline'ı keser ve
        # planner'a hiç ulaşılamaz.
        #
        # Kartı atlamak onayı ATLAMAK DEĞİLDİR: `PlanYurutucu._adim_guvenlik` her
        # adımın kendi metnini aynı SecurityAnalyzerLayer'dan geçirir; CONFIRM
        # çıkan adım ONAY_BEKLIYOR olur, FORBIDDEN çıkan adım düşer. (Yalnızca
        # `arac.risk`e bakmak yetmiyordu — "chrome'u kapat" güvenli etiketli bir
        # araçla yürütülüyor ama güvenlik katmanı ona CONFIRM veriyor.)
        # Cümlenin tamamı FORBIDDEN ise burada her zaman durulur.
        guvenlik_plana_birakildi = False
        if ctx.security_level in ("CONFIRM", "DOUBLE_CONFIRM", "FORBIDDEN"):
            if ctx.security_level != "FORBIDDEN" and \
               self.config.get('planner_enabled', True) and \
               cok_adimli_olabilir(ctx.normalized_input):
                guvenlik_plana_birakildi = True
            else:
                ctx.execution_success = False
                ctx.execution_result = ctx.security_message
                return self.l14_response.process(ctx)

        # Routine Engine Check (Autonomous Workflows)
        is_routine, routine_output = self.routine_engine.check_and_execute_routine(ctx)
        if is_routine:
            ctx.execution_success = True
            ctx.execution_result = routine_output
            ctx.verification_passed = True
            return self.l14_response.process(ctx)

        # 7. Task Planner
        ctx = self.l7_planner.process(ctx)

        # 8. Tool Selection Engine
        ctx = self.l8_tools.process(ctx)

        # 12. PLANNER (Faz 1) → yoksa Execution Engine
        #
        # ⚠️ SIRA NEDEN BÖYLE: planner'ı yürütmeden SONRA çalıştırmak işe yaramaz.
        # Canlı testte "önce hava durumuna bak, sonra dövizi söyle, en son not al"
        # cümlesini regex `NOTE_TAKE` sandı, içeriği "al" olan saçma bir not
        # kaydetti ve "başarılı" olduğu için planner kapısı hiç açılmadı.
        # Çok adımlı bir cümlede tek bir intent'in kazanması ZATEN hatadır.
        #
        # "Deterministik önce" kuralı bozulmuyor: kapı yalnızca cümlede açık
        # sıralama/koşul ifadesi varsa açılır ("sonra", "bulamazsan"...).
        # "chrome aç" gibi tek komutlar bu kapıdan geçmez, planner'ı görmez.
        planlandi = False
        ajan_acik = self.config.get('ajan_modu', 'kapali') in ('yerel', 'hibrit')
        if ajan_acik and cok_adimli_olabilir(ctx.normalized_input):
            # 🤖 Ajan açıkken çok adımlı cümleyi JSON planner değil ajan yürütür:
            # her adımın sonucunu görüp sonraki adıma karar verir. Güvenlik her
            # araç çağrısında ayrıca uygulanır (core/ajan.py).
            ctx, planlandi = self._ajani_calistir(ctx, cursor, conn)
            if ctx.security_level in ("CONFIRM", "DOUBLE_CONFIRM") and ctx.onay_komutu:
                return self.l14_response.process(ctx)
        elif self.config.get('planner_enabled', True) and cok_adimli_olabilir(ctx.normalized_input):
            ctx, planlandi = self._plani_kur_ve_calistir(ctx, cursor, conn)

        if not planlandi:
            # Planner başarısız olduysa ve güvenlik kontrolü atlanmıştı →
            # şimdi güvenliği uygula (tek intent'in kartını göster).
            if guvenlik_plana_birakildi:
                ctx.execution_success = False
                ctx.execution_result = ctx.security_message
                return self.l14_response.process(ctx)
            ctx = self.l12_exec.process(ctx, db_cursor=cursor, db_conn=conn)
            # 12.6 RECOVERY (Faz 4) — hedefe ulaşılamadıysa alternatif üret.
            #
            # İki tetikleyici var, ikisi de gerekli:
            #   • hata_tipi işaretli → araç düzgün çalıştı ama aradığını bulamadı
            #     ("dosya bulunamadı" başarılı bir çıktıdır, hedefe ulaşmaz)
            #   • basarili=False + mesaj var → araç denedi ve hata verdi
            #
            # "Üstlenmedi" (execution_result boş) durumunda kurtarma YAPILMAZ:
            # orada bir hata yok, komut zaten sohbete ait.
            if ctx.son_arac and ctx.execution_result and (
                getattr(ctx.son_arac_sonucu, 'hata_tipi', None)
                or not ctx.execution_success
            ):
                ctx = self._kurtarmayi_dene(ctx, cursor, conn)

            # 12.7 ARAMA DARALTMA — "26 dosya buldum, hangisi?" sorusuna gelen
            #      cevabı yakala. LLM'e düşmeden ÖNCEKİ SON DURAK: hiçbir intent
            #      üstlenmediyse ve daraltma gerçekten dosya buluyorsa devral.
            if not ctx.execution_success and not ctx.execution_result:
                ctx = self._aramayi_daralt(ctx)

            # 12.8 🤖 AJAN — regex hiçbir araca bağlayamadı ("sohbet" sandı).
            #      Eskiden burası serbest sohbetti ve kullanıcının işi hiç
            #      yapılmıyordu (canlı kayıtta 329 sohbet turunun 314'ü başarısız).
            if ajan_acik and not ctx.execution_success and not ctx.execution_result \
                    and ctx.intent in ("GENERAL_CONVERSATION", "UNKNOWN"):
                ctx, _ = self._ajani_calistir(ctx, cursor, conn)
                if ctx.security_level in ("CONFIRM", "DOUBLE_CONFIRM") and ctx.onay_komutu:
                    return self.l14_response.process(ctx)

        # Self-Reflection Check (Auto-Correction & Self-Retry on failure)
        if not ctx.execution_success and ctx.intent == "FILE_OPERATION":
            reflected, corrected_output = self.self_reflection.reflect_and_retry(ctx)
            if reflected:
                ctx.execution_success = True
                ctx.execution_result = corrected_output
                ctx.verification_passed = True

        # 9. Prompt Generator (Builds enriched prompt with live web data and multi-turn chat history)
        ctx = self.l9_prompt.process(ctx)

        # 10. LLM Core (allow_llm=True ise cevabı burada üretir)
        ctx = self.l10_llm.process(ctx, allow_llm=allow_llm)

        # 11. Action Planner
        ctx = self.l11_action.process(ctx)

        # 12.9 REFLECTION (Faz 8) — "gerçekten oldu mu?"
        #      LLM'e sorulmaz (eylemi uyduran model kontrolü de uydurur);
        #      kanıt aranır: ekran görüntüsü diskte mi, kayıt DB'de mi.
        #      Ayrıca hiçbir araç çalışmamışken LLM "açtım/gönderdim" diyorsa
        #      kullanıcı uyarılır.
        try:
            ctx = yansit(ctx, cursor)
        except Exception as e:
            print(f"[Ultron Yansıma] {e}")

        # 13. Result Checker
        ctx = self.l13_checker.process(ctx)

        # Bağlamdan doldurulan referansı kullanıcıya BİLDİR. Sessiz tahmin,
        # yanlış dosyanın fark edilmeden gönderilmesi demektir.
        if ctx.baglam_notlari and ctx.execution_result:
            ctx.execution_result = (
                f"_(bağlamdan: {', '.join(ctx.baglam_notlari)})_\n\n"
                f"{ctx.execution_result}"
            )

        # Öğrenilmiş kalıp devreye girdiyse SÖYLE. Sessiz uygulanan bir kalıp,
        # yanlış öğrenilmişse kullanıcının fark edemeyeceği bir hatadır —
        # görürse "şunu unut: ..." diyebilir.
        if ctx.ogrenme_notu and ctx.execution_result:
            ctx.execution_result = (
                f"_(🧠 {ctx.ogrenme_notu})_\n\n{ctx.execution_result}"
            )

        # Bağlamı güncelle — bir sonraki "onu gönder" bunu kullanacak
        self._baglami_kaydet(ctx)

        # 14. Response Builder
        ctx = self.l14_response.process(ctx)

        return ctx

    # =====================================================================
    # ÖĞRENME YARDIMCISI
    # =====================================================================
    def _ogrenmeyi_kaydet(self, ctx):
        """
        Turu öğrenme arşivine yazar (features/chat_learning.py).

        Kullanıcının HAM cümlesi saklanır, bağlamla doldurulmuş hâli değil:
        düzeltmeden öğrenme "kullanıcı gerçekte ne yazdı" sorusuna bakar.

        `basarili` alanı kritiktir — düzeltme tespiti buna dayanır:
        başarısız tur + hemen ardından gelen başarılı tur = öğrenme fırsatı.
        """
        try:
            from features import chat_learning
        except Exception as e:
            print(f"[ULTRON Ogrenme] Modul yuklenemedi: {e}")
            return
        try:
            cevap = ctx.execution_result if ctx.execution_success else ""
            if not cevap and getattr(ctx, 'llm_generated', False):
                cevap = ctx.llm_response
            etiketler = {}
            if ctx.intent in ("WHATSAPP_MESSAGE", "EMAIL_MESSAGE"):
                # Kimle konuşuluyor — "en sık mesajlaştığın kişi" örüntüsü için.
                etiketler['kisi'] = self._aliciyi_coz(ctx)
            if ctx.intent == "SYSTEM_CONTROL" and (ctx.entities or {}).get('app_name'):
                etiketler['uygulama'] = ctx.entities['app_name']
            chat_learning.kaydet(
                ctx.raw_input, cevap or "", intent=ctx.intent,
                basarili=bool(ctx.execution_success), kanal=ctx.kanal,
                etiketler=etiketler,
                ruh_hali=getattr(ctx, 'ruh_hali', '') or None,
            )
        except Exception as e:
            print(f"[ULTRON Ogrenme] Tur kaydedilemedi: {e}")

    # =====================================================================
    # RECOVERY YARDIMCISI (Faz 4)
    # =====================================================================
    def _kurtarmayi_dene(self, ctx, cursor, conn):
        """Tek adımlı komut başarısız olduğunda alternatif üretir."""
        from core.recovery import kurtar, kurtarma_raporu

        try:
            kurtarma = kurtar(
                ctx.son_arac, ctx.son_arac_argumanlari, ctx.son_arac_sonucu,
                db_cursor=cursor, db_conn=conn, kanal=ctx.kanal,
            )
        except Exception as e:
            print(f"[Ultron Kurtarma] {e}")
            return ctx

        if not kurtarma.denendi:
            return ctx

        ctx.execution_result = kurtarma_raporu(ctx.execution_result, kurtarma)
        # ⚠️ AŞAĞI ÇEKME YOK. Araç zaten başarılıysa (örn. "bulunamadı" mesajı)
        # kurtarma başarısız diye False yaparsak arayüz mesajı göstermeyi
        # bırakır ve cevabı LLM üretir → Ultron olmayan dosyayı anlatır.
        ctx.execution_success = kurtarma.basarili or ctx.execution_success
        return ctx

    # =====================================================================
    # AJAN (Faz 1 — core/ajan.py)
    # =====================================================================
    def _ajani_calistir(self, ctx, cursor, conn):
        """Ajanı çalıştırır → (ctx, islendi).

        Sağlayıcıya ulaşılamazsa ctx DEĞİŞMEDEN döner ve eski akış (sohbet)
        devam eder — ajan, var olan davranışı asla kötüleştirmemeli."""
        try:
            from core.ajan import Ajan, iz_satiri
            from features.ajan_saglayici import saglayici_sec
            birincil, yedek = saglayici_sec(self.config)
            if birincil is None:
                return ctx, False
            ajan = Ajan(birincil, self.config, db_cursor=cursor, db_conn=conn,
                        kanal=ctx.kanal, yedek_saglayici=yedek)
            sonuc = ajan.calistir(ctx.normalized_input or ctx.raw_input,
                                  gecmis=ctx.recent_context, hafiza=ctx.user_memories)
        except Exception as e:
            print(f"[Ultron Ajan] Çalıştırılamadı: {e}")
            return ctx, False

        if sonuc.hata:
            print(f"[Ultron Ajan] {sonuc.saglayici}: {sonuc.hata}")
            return ctx, False

        ctx.ajan_izi = sonuc.adimlar
        ctx.intent_source = "ajan"
        if sonuc.son_arac:
            ctx.son_arac = sonuc.son_arac
            ctx.son_arac_argumanlari = sonuc.son_arac_argumanlari
            ctx.son_arac_sonucu = sonuc.son_arac_sonucu
        if sonuc.veri:
            ctx.entities.update(sonuc.veri)

        iz = iz_satiri(sonuc)
        if sonuc.onay_gerekli:
            onceki = f"{sonuc.metin}\n\n" if sonuc.metin else ""
            ctx.security_level = "CONFIRM"
            ctx.security_message = f"{onceki}{sonuc.onay_mesaji}" + (f"\n\n{iz}" if iz else "")
            ctx.onay_komutu = sonuc.onay_komutu
            ctx.execution_success = False
            ctx.execution_result = ctx.security_message
            return ctx, True

        if not sonuc.metin and not sonuc.adimlar:
            return ctx, False
        ctx.execution_success = True
        ctx.execution_result = sonuc.metin + (f"\n\n{iz}" if iz else "")
        return ctx, True

    def _aramayi_daralt(self, ctx):
        """
        Çok sonuçlu aramadan sonra gelen kısa cevabı arama terimi olarak dener.

        Cümle ancak GERÇEKTEN dosya bulunursa sahiplenilir; aksi halde
        "teşekkürler" gibi masum mesajlar arama sanılır ve kullanıcı sohbet
        edemez hale gelir.
        """
        try:
            from features.file_send import daraltma_denemesi
            islendi, cevap = daraltma_denemesi(ctx.normalized_input, ctx.kanal)
        except Exception as e:
            print(f"[Ultron Daraltma] {e}")
            return ctx
        if islendi:
            ctx.intent = "FILE_TRANSFER"
            ctx.execution_success = True
            ctx.execution_result = cevap
        return ctx

    # =====================================================================
    # CONTEXT MANAGER YARDIMCILARI (Faz 2)
    # =====================================================================
    def _baglami_uygula(self, ctx):
        """Cümledeki eksik referansları bağlamdan doldurur."""
        try:
            cozulmus, notlar = BAGLAM.coz(ctx.normalized_input, ctx.kanal)
        except Exception as e:
            print(f"[Ultron Baglam] Referans çözülemedi: {e}")
            return ctx
        if notlar:
            ctx.normalized_input = cozulmus
            ctx.baglam_notlari = notlar
        return ctx

    def _takibi_coz(self, ctx):
        """Takip cümlesi doğrudan cevaplandıysa bitmiş ctx, değilse None.
        Komuta çevrildiyse ctx yerinde değiştirilir ve None döner."""
        try:
            from features import sesli_takip
            baglam = BAGLAM.getir(ctx.kanal)
            karar = sesli_takip.coz(
                ctx.normalized_input,
                son_intent=getattr(baglam, 'son_intent', None),
                son_komut=getattr(baglam, 'son_komut', None),
                gecmis=ctx.recent_context,
            )
        except Exception as e:
            print(f"[Ultron Takip] Çözülemedi: {e}")
            return None
        if karar is None:
            return None
        if karar[0] == 'komut':
            _, komut, not_ = karar
            ctx.normalized_input = komut
            ctx.baglam_notlari = list(ctx.baglam_notlari or []) + [not_]
            return None
        ctx.intent = "REPEAT_LAST"
        ctx.intent_source = "takip"
        ctx.execution_result = karar[1]
        # "Başarılı" çıktı: gösterilir/söylenir, LLM'e düşmez.
        ctx.execution_success = True
        return self.l14_response.process(ctx)

    def _baglami_kaydet(self, ctx):
        """
        Konuşmanın durumunu günceller.

        Sadece BAŞARILI komutlar bağlamı değiştirir: başarısız bir komutun
        konusu "en son konuşulan şey" sayılmamalı.
        """
        if not ctx.execution_success:
            return
        try:
            alanlar = {'son_intent': ctx.intent}

            # Son dosya: arama TEK sonuç verdiyse o dosyadır. Birden fazlaysa
            # kullanıcı henüz seçmemiştir — tahmin etme.
            if ctx.intent in ("FILE_SEARCH", "FILE_TRANSFER", "FILE_INDEX"):
                from features import file_index
                sonuclar = file_index.son_sonuclari_al(ctx.kanal)
                if len(sonuclar) == 1:
                    alanlar['son_dosya'] = sonuclar[0].get('ad') or sonuclar[0].get('yol')

            if ctx.intent in ("WHATSAPP_MESSAGE", "EMAIL_MESSAGE"):
                alici = self._aliciyi_coz(ctx)
                if alici:
                    alanlar['son_kisi'] = alici

            # "bir daha" ile yinelenebilecek son komut (yalnız güvenli niyetler)
            from features.sesli_takip import TEKRARLANABILIR
            if ctx.intent in TEKRARLANABILIR and ctx.normalized_input:
                alanlar['son_komut'] = ctx.normalized_input

            if ctx.intent == "SYSTEM_CONTROL" and ctx.entities.get('app_name'):
                alanlar['son_uygulama'] = ctx.entities['app_name']

            BAGLAM.hatirla(ctx.kanal, **alanlar)
        except Exception as e:
            print(f"[Ultron Baglam] Bağlam kaydedilemedi: {e}")

    @staticmethod
    def _aliciyi_coz(ctx):
        metin = ctx.normalized_input
        try:
            from features.actions.whatsapp_control import whatsapp_gonderim_ayristir
            wa = whatsapp_gonderim_ayristir(metin)
            if wa:
                return wa[0]
        except Exception:
            pass
        try:
            from features.email_control import email_gonderim_ayristir
            ep = email_gonderim_ayristir(metin)
            if ep:
                return ep[0]
        except Exception:
            pass
        return None

    # =====================================================================
    # PLANNER YARDIMCILARI (Faz 1)
    # =====================================================================
    def _plani_kur_ve_calistir(self, ctx, cursor, conn):
        """
        Plan üretir, yürütür ve sonucu bağlama yazar → (ctx, planlandi).

        `planlandi=False` ise akış normal tek-adımlı yürütmeye düşer: Ollama
        kapalıysa, plan boş çıktıysa ya da model hata verdiyse Ultron çalışmaya
        devam etmeli — planner bir iyileştirmedir, tek nokta arıza değil.
        """
        plan, hata = plan_uret(ctx.normalized_input, self.config)
        if hata:
            print(f"[Ultron Planner] Plan üretilemedi: {hata}")
            return ctx, False
        if plan is None or not plan.gorevler:
            return ctx, False

        ctx.subtasks = [g.eylem for g in plan.gorevler]
        sonuc = PlanYurutucu(
            db_cursor=cursor, db_conn=conn, kanal=ctx.kanal
        ).calistir(plan)
        return self._plan_sonucunu_isle(ctx, plan, sonuc, onaylananlar=set()), True

    def _plan_sonucunu_isle(self, ctx, plan, sonuc, onaylananlar):
        if sonuc.veri:
            ctx.entities.update(sonuc.veri)

        if sonuc.onay_bekleyen:
            # Planı askıya al; kullanıcının bir sonraki mesajı onay/ret olabilir.
            # DİKKAT: onay kümesine SADECE kullanıcının açıkça onayladığı adımlar
            # girer. "Henüz sırası gelmemiş" riskli bir adımı onaylanmış saymak,
            # ikinci turda o adımın sorulmadan yürütülmesine yol açardı.
            self.bekleyen_planlar[ctx.kanal] = (plan, set(onaylananlar))
            ctx.execution_success = True   # LLM'e DÜŞMEMELİ, soruyu biz soruyoruz
            ctx.execution_result = f"{plan.ozet()}\n\n{sonuc.ozet()}"
            return ctx

        self.bekleyen_planlar.pop(ctx.kanal, None)
        # Plan çalıştırıldı → sonucu HER ZAMAN göster. Kısmi başarısızlıkta
        # execution_success=False yaparsak UI plan sonucunu yok sayıp LLM'e düşer
        # ve model "yaptım" diye uydurur. Plan özeti zaten ✅/❌ ile hangi adımın
        # başarılı/başarısız olduğunu gösteriyor — halüsinasyondan çok daha faydalı.
        ctx.execution_success = True
        ctx.execution_result = f"{plan.ozet()}\n\n{sonuc.ozet()}"
        return ctx

    def _bekleyen_plani_isle(self, ctx, cursor, conn):
        """
        Askıdaki planın onay/ret cevabını işler → (cevaplandi, ctx).

        Onay/ret dışında bir şey yazıldıysa plan DÜŞÜRÜLÜR: kullanıcı konuyu
        değiştirmiştir, üç mesaj sonra gelen "evet" eski planı tetiklememeli.
        """
        plan, onaylananlar = self.bekleyen_planlar[ctx.kanal]
        kucuk = (ctx.normalized_input or "").lower().strip(" .!?")

        if any(k in kucuk for k in _RET_KELIMELERI):
            self.bekleyen_planlar.pop(ctx.kanal, None)
            ctx.execution_success = True
            ctx.execution_result = "❌ Plan iptal edildi."
            return True, ctx

        if not any(k in kucuk for k in _ONAY_KELIMELERI):
            # Konu değişti — planı düşür ve mesajı normal akışa bırak
            self.bekleyen_planlar.pop(ctx.kanal, None)
            return False, ctx

        bekleyen = next((g for g in plan.gorevler if g.durum == ONAY_BEKLIYOR), None)
        if bekleyen is None:
            self.bekleyen_planlar.pop(ctx.kanal, None)
            return False, ctx

        onaylananlar = set(onaylananlar) | {bekleyen.id}
        # Adım artık onaylı — bekleme durumundan çıkar ki yürütücü onu çalıştırsın
        bekleyen.durum = BEKLIYOR
        sonuc = PlanYurutucu(
            db_cursor=cursor, db_conn=conn, kanal=ctx.kanal,
            onaylanan_gorevler=onaylananlar,
        ).calistir(plan)
        return True, self._plan_sonucunu_isle(ctx, plan, sonuc, onaylananlar)
