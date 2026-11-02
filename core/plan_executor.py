# -*- coding: utf-8 -*-
"""
ULTRON — PLAN YÜRÜTÜCÜ (Faz 1)

Planner düşünür, burası yapar. Görev kuyruğunu sırayla işler.

    Plan → [Görev1, Görev2, Görev3] → Yürütücü → Araç Defteri → Sonuç

NEDEN AYRI MODÜL:
  Planner araçların NASIL çalıştığını bilmemeli. Araç adını somut çağrıya
  çeviren tek yer burası. Yarın `dosya_ara` ElasticSearch'e geçerse planner
  değişmez, burası bile değişmez — sadece aracın kendisi değişir.

⚠️ HER ADIMDA LLM'E DÖNÜLMEZ.
  Dosyadaki mimari şeması "Sonuçlar → Planner → devam et?" diyordu. Bu tuzak:
  qwen2.5:7b bir çağrıda ~25 saniye sürüyor, 4 adımlı görev 2 dakikayı bulurdu.
  Plan bir kez üretilir, adımlar deterministik ilerler. Bir adım başarısız
  olursa plandaki KOŞULLAR devreye girer; yeniden planlama Faz 4'ün (Recovery
  Engine) işidir.

⚠️ ONAY: riskli araçlar (WhatsApp/mail/dosya gönderimi) kullanıcı onayı olmadan
  YÜRÜTÜLMEZ. Yürütücü o noktada DURUR ve bekleyen görevi geri verir —
  kullanıcının notundaki `AskConfirmationTask` davranışı budur.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from core.planner import (
    ATLANDI, BASARISIZ, BEKLIYOR, BITTI, CALISIYOR, ONAY_BEKLIYOR,
    KOSUL_BASARILI, KOSUL_BASARISIZ, Gorev, Plan,
)
from core.tools import DEFTER, RISK_ONAY


@dataclass
class PlanSonucu:
    plan: Plan
    basarili: bool = False
    # Onay bekleyen görev varsa yürütme burada DURDU
    onay_bekleyen: Optional[Gorev] = None
    # Araçların bağlama bıraktığı veri (screenshot_path, focus_action...)
    veri: Dict[str, Any] = field(default_factory=dict)

    def ozet(self) -> str:
        satirlar = []
        for gorev in self.plan.gorevler:
            simge = {
                BITTI: "✅", BASARISIZ: "❌", ATLANDI: "⏭️",
                ONAY_BEKLIYOR: "🔐", BEKLIYOR: "⏳", CALISIYOR: "⏳",
            }.get(gorev.durum, "•")
            satir = f"{simge} {gorev.id}. {gorev.eylem}"
            if gorev.sonuc:
                satir += f"\n   {gorev.sonuc}"
            satirlar.append(satir)

        if self.onay_bekleyen:
            satirlar.append(
                f"\n🔐 **Onay gerekiyor:** `{self.onay_bekleyen.eylem}` adımı için "
                "izin verirsen devam edeceğim."
            )
        for uyari in self.plan.uyarilar:
            satirlar.append(f"⚠️ {uyari}")
        return "\n".join(satirlar)


class PlanYurutucu:
    """
    Görev kuyruğunu işler.

    `onaylanan_gorevler`: kullanıcının onayladığı görev id'leri. Onay akışı
    ikinci turda buraya dolu gelir ve yürütme kaldığı yerden devam eder.
    """

    def __init__(self, db_cursor=None, db_conn=None, kanal="desktop",
                 onaylanan_gorevler=None):
        self.db_cursor = db_cursor
        self.db_conn = db_conn
        self.kanal = kanal
        self.onaylanan = set(onaylanan_gorevler or ())

    # ---------------------------------------------------------------
    def calistir(self, plan: Plan) -> PlanSonucu:
        sonuc = PlanSonucu(plan=plan)
        durumlar: Dict[int, str] = {}

        for gorev in plan.gorevler:
            # Onay sonrası devam: zaten çalışmış adımlar TEKRAR ÇALIŞMAZ.
            # (Aksi halde onaydan önceki her adımın yan etkisi ikinci kez olur.)
            if gorev.durum in (BITTI, BASARISIZ, ATLANDI):
                durumlar[gorev.id] = gorev.durum
                continue

            if not self._kosul_tutuyor(gorev, durumlar):
                gorev.durum = ATLANDI
                durumlar[gorev.id] = ATLANDI
                continue

            arac = DEFTER.getir(gorev.eylem)
            if arac is None:
                # plani_dogrula bunu elemiş olmalı; yine de savunma
                gorev.durum = BASARISIZ
                gorev.sonuc = f"Araç bulunamadı: {gorev.eylem}"
                durumlar[gorev.id] = BASARISIZ
                continue

            # 🔐 ADIM BAZLI GÜVENLİK — aracın risk etiketi TEK BAŞINA YETMEZ.
            # Motor, çok adımlı cümlelerde tek intent'in onay kartını atlayıp
            # kararı buraya bırakıyor (yoksa plan hiç kurulamıyordu). Ama
            # "chrome'u kapat" adımı `uygulama_calistir` ile yürütülür ve o araç
            # RISK_GUVENLI'dir — güvenlik katmanı ise ona CONFIRM 75 verir.
            # Sadece `arac.risk`e bakmak, o komutu onaysız çalıştırmaktı.
            seviye, guvenlik_mesaji = self._adim_guvenlik(arac, gorev)

            if seviye == "FORBIDDEN":
                # Yasaklı adım onaylanamaz; plan durmaz, adım düşer.
                gorev.durum = BASARISIZ
                gorev.sonuc = guvenlik_mesaji
                durumlar[gorev.id] = BASARISIZ
                continue

            if (arac.risk == RISK_ONAY or seviye == "CONFIRM") and gorev.id not in self.onaylanan:
                gorev.durum = ONAY_BEKLIYOR
                if guvenlik_mesaji:
                    gorev.sonuc = guvenlik_mesaji
                sonuc.onay_bekleyen = gorev
                # Onay alınana kadar SONRAKİ adımlara geçme — sıradaki adım
                # onaylanmamış adımın çıktısına dayanıyor olabilir.
                break

            gorev.durum = CALISIYOR
            arac_sonucu = self._araci_calistir(arac, gorev, birikmis_veri=sonuc.veri)

            if arac_sonucu.veri:
                sonuc.veri.update(arac_sonucu.veri)

            if not arac_sonucu.islendi:
                # Araç üstlenmedi → bu adım başarısız sayılır. (Plan bağlamında
                # "LLM'e düş" diye bir seçenek yok; adımın sonucu belirsiz kalamaz.)
                gorev.durum = BASARISIZ
                gorev.sonuc = arac_sonucu.mesaj or "Bu adım yürütülemedi."
            elif arac_sonucu.basarili:
                gorev.durum = BITTI
                gorev.sonuc = arac_sonucu.mesaj
            else:
                # Başarısız adımda ALTERNATİF ÜRET (Faz 4). Kurtarma yalnızca
                # güvenli araç çalıştırır — "gönderim başarısız, tekrar deneyeyim"
                # aynı mesajı iki kez göndermek olurdu.
                gorev.durum, gorev.sonuc = self._kurtarmayi_dene(gorev, arac_sonucu)

            durumlar[gorev.id] = gorev.durum

        sonuc.basarili = bool(plan.gorevler) and all(
            g.durum in (BITTI, ATLANDI) for g in plan.gorevler
        )
        return sonuc

    # ---------------------------------------------------------------
    def _adim_guvenlik(self, arac, gorev: Gorev) -> tuple[str, str]:
        """
        Adımın KENDİ metnini güvenlik katmanından geçirir → (seviye, mesaj).

        Kuralları burada tekrar yazmıyoruz: `SecurityAnalyzerLayer` tek kaynak.
        Kopyalanan güvenlik kuralı, güncellenmeyen güvenlik kuralıdır.
        """
        metin = self._metin_tahmini(gorev)
        if not metin:
            return "", ""

        try:
            from core.context import UltronContext
            from core.layers.pipeline_layers import SecurityAnalyzerLayer

            alt = UltronContext(raw_input=metin, normalized_input=metin)
            alt.kanal = self.kanal
            # Alan `intentler` (demet). 2 Kas'a kadar `intent` okunuyordu → hep
            # None → KEYBOARD_INPUT / MEDIA_CONTROL kuralları adımda çalışmıyordu.
            intentler = getattr(arac, 'intentler', ()) or ()
            if intentler:
                alt.intent = intentler[0]
            alt = SecurityAnalyzerLayer().process(alt)
        except Exception as e:
            print(f"[Ultron Plan] Adım güvenlik kontrolü yapılamadı: {e}")
            return "", ""

        if alt.security_level == "FORBIDDEN":
            return "FORBIDDEN", alt.security_message
        if alt.security_level in ("CONFIRM", "DOUBLE_CONFIRM"):
            return "CONFIRM", alt.security_message
        return "", ""

    # ---------------------------------------------------------------
    def _kurtarmayi_dene(self, gorev: Gorev, arac_sonucu):
        """Başarısız adım için alternatif üretir → (durum, mesaj)."""
        from core.recovery import kurtar, kurtarma_raporu

        try:
            kurtarma = kurtar(
                gorev.eylem, gorev.parametreler, arac_sonucu,
                db_cursor=self.db_cursor, db_conn=self.db_conn, kanal=self.kanal,
            )
        except Exception as e:
            print(f"[Ultron Plan] Kurtarma çöktü: {e}")
            return BASARISIZ, arac_sonucu.mesaj

        if not kurtarma.denendi:
            return BASARISIZ, arac_sonucu.mesaj

        rapor = kurtarma_raporu(arac_sonucu.mesaj, kurtarma)
        return (BITTI if kurtarma.basarili else BASARISIZ), rapor

    # ---------------------------------------------------------------
    def _kosul_tutuyor(self, gorev: Gorev, durumlar: Dict[int, str]) -> bool:
        if not gorev.kosul:
            return True
        hedef_durum = durumlar.get(gorev.kosul.get("gorev_id"))
        if hedef_durum is None:
            # Referans verilen adım hiç çalışmadıysa koşul tutmaz
            return False
        if gorev.kosul.get("tip") == KOSUL_BASARILI:
            return hedef_durum == BITTI
        if gorev.kosul.get("tip") == KOSUL_BASARISIZ:
            return hedef_durum == BASARISIZ
        return False

    # ---------------------------------------------------------------
    def _araci_calistir(self, arac, gorev: Gorev, birikmis_veri: Dict[str, Any] = None):
        from core.tools import AracSonuc

        argumanlar = dict(gorev.parametreler)
        birikmis = birikmis_veri or {}

        # Önceki adımlardan dosya/nesne bağlamı aktarımı
        if 'bulunan_dosya' in birikmis and ('dosya' not in argumanlar or not argumanlar['dosya']):
            argumanlar['dosya'] = birikmis['bulunan_dosya']

        # Araçlar ham cümleyi de bekler (regex ayrıştırıcılar onu kullanır).
        ham_metin = self._metin_tahmini(gorev)
        if 'bulunan_dosya' in birikmis and ('onu' in ham_metin.lower() or 'o dosyayı' in ham_metin.lower()):
            ham_metin = ham_metin + " " + str(birikmis['bulunan_dosya'])
        argumanlar.setdefault('metin', ham_metin)

        if arac.db_ister:
            argumanlar['db_cursor'] = self.db_cursor
            argumanlar['db_conn'] = self.db_conn
        if arac.ad == 'dosya_gonder':
            argumanlar.setdefault('kanal', self.kanal)

        if arac.ad in ("klavye_tusu", "ekranda_tikla", "ekranda_sec", "ekrani_oku"):
            try:
                from core.world_state import uygun_pencereyi_odakla
                ipucu = (self._metin_tahmini(gorev) + " " + getattr(self.plan, 'hedef', '')).strip()
                uygun_pencereyi_odakla(ipucu)
            except Exception as e:
                print(f"[Ultron Plan] Otomatik pencere odağı hatası: {e}")

        try:
            return arac.calistir(**argumanlar)
        except Exception as e:
            print(f"[Ultron Plan] {arac.ad} çalışırken hata: {e}")
            return AracSonuc.hata(f"{arac.ad} çalıştırılamadı: {e}")

    @staticmethod
    def _metin_tahmini(gorev: Gorev) -> str:
        """
        Araçların regex ayrıştırıcıları ham cümle bekler. Planner parametreleri
        ayırdığı için elimizde cümle yok; parametre değerlerini birleştirip
        makul bir metin kuruyoruz.
        """
        parcalar = [str(d) for d in gorev.parametreler.values() if isinstance(d, (str, int))]
        return " ".join(parcalar).strip()
