# -*- coding: utf-8 -*-
"""
SES KAPISI — mikrofondan duyulan ortam konuşması eylem tetiklememeli.

NEDEN VAR (15 Eki 2026): 24 Eyl – 3 Eki canlı kaydında TV diyalogları komut
sanıldı; planner 18 plan üretti, SCREEN_CLICK / FINANCE_TRACK / SET_VOLUME
tetiklendi. Aşağıdaki cümleler O KAYITTAN alınmıştır (gerçek STT çıktısı).

Üç iddia ayrı ayrı sınanır:
  1. kural (ortam_konusmasi_mi) — gerçek ortam cümlelerini yakalar, gerçek
     komutları yakalamaz
  2. motor — sesle gelen ortam cümlesi araç/plan çalıştırmaz; AYNI cümle
     yazıyla gelirse davranış değişmez (kapı yalnız sese uygulanır)
  3. arayüz — canlı sohbet kapalıyken ortam cümlesi motora hiç gitmez
"""
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from PyQt5 import QtWebEngineWidgets  # noqa: F401  — QApplication'dan ÖNCE (bkz. conftest.py)
from PyQt5.QtWidgets import QApplication

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


app = QApplication.instance() or QApplication(sys.argv)

from features import ses_kapisi  # noqa: E402
from features.duplex import OTURUM  # noqa: E402
from ui import tau_window as tw  # noqa: E402

# ogrenme.db'den — her biri canlıda bir niyeti tetikledi
ORTAM_CUMLELERI = [
    # → SCREEN_CLICK
    "bunu yapıyorsa büyük fabrikalar bizim gözümüzün yaşına bakmaz şimdi bu elemanın "
    "ne yaptığını anlamamız lazım hemen gidip bakalım",
    # → SET_VOLUME
    "öğrencileri her gün bu sessiz çocuğu köşeye sıkıştırıyor harçlığını alıyor sonra "
    "da hiçbir şey olmamış gibi sınıfa giriyorlar",
    # → FINANCE_TRACK + plan
    "yektayı direkt içeri alırlar zaten bu yaştan sonra da oradan çıkması mümkün değil "
    "bir de üstüne 5000 lira borcu var",
    # → CREATE_REMINDER + plan
    "unutma bir 3 kişi şüphesiz eldivenini ortaya atmadık izmarit ile bir ayak iziyle "
    "olay yerinde ne bulduysak onu söyleyeceğiz",
]

GERCEK_KOMUTLAR = [
    "chrome aç", "sesi %50 yap", "türkü çal", "staj raporunu bul ve anneme whatsapptan gönder",
    "zen aç sonra youtube yaz enter bas sonra ekran oku ve 1'e tıkla",
    "ben 22 yaşındayım ve mersin üniversitesi bilişim sistemleri ve teknolojileri bölümünde okuyorum",
]


class KuralTest(unittest.TestCase):

    def test_gercek_ortam_cumleleri_yakalanir(self):
        for c in ORTAM_CUMLELERI:
            self.assertTrue(ses_kapisi.ortam_konusmasi_mi(c), c)

    def test_olculen_gercek_komutlar_yakalanmaz(self):
        for c in GERCEK_KOMUTLAR:
            self.assertFalse(ses_kapisi.ortam_konusmasi_mi(c), c)

    def test_ultron_diye_baslayan_uzun_cumle_komuttur(self):
        c = "ultron " + ORTAM_CUMLELERI[0]
        self.assertFalse(ses_kapisi.ortam_konusmasi_mi(c))
        self.assertFalse(ses_kapisi.ortam_konusmasi_mi("hey ultra " + ORTAM_CUMLELERI[1]))

    def test_bos_metin(self):
        self.assertFalse(ses_kapisi.ortam_konusmasi_mi(""))
        self.assertFalse(ses_kapisi.ortam_konusmasi_mi(None))


def _motor():
    import sqlite3
    from core.engine import UltronCoreEngine
    conn = sqlite3.connect(':memory:')
    cur = conn.cursor()
    with open('database/schema.sql', encoding='utf-8') as f:
        cur.executescript(f.read())
    return UltronCoreEngine(cursor=cur, conn=conn,
                            config={'ai_provider': 'none', 'llm_intent_enabled': False,
                                    'planner_enabled': True})


class MotorTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.motor = _motor()

    def test_sesli_ortam_cumlesi_arac_ve_plan_calistirmaz(self):
        for c in ORTAM_CUMLELERI:
            with patch.object(self.motor, '_plani_kur_ve_calistir') as plan, \
                    patch.object(self.motor.l12_exec, 'process') as yurut:
                ctx = self.motor.process(c, input_type="voice")
            plan.assert_not_called()
            yurut.assert_not_called()
            self.assertEqual(ctx.intent, "GENERAL_CONVERSATION", c)
            self.assertIsNone(ctx.son_arac, c)

    def test_ayni_cumle_yaziyla_gelirse_kapi_uygulanmaz(self):
        """Kapı yalnız mikrofona uygulanır — klavyeden yazılan cümle kullanıcınındır."""
        c = ORTAM_CUMLELERI[0]
        with patch.object(self.motor.l12_exec, 'process',
                          side_effect=lambda ctx, **kw: ctx) as yurut:
            self.motor.process(c, input_type="text")
        yurut.assert_called_once()

    def test_kisa_sesli_komut_normal_calisir(self):
        with patch.object(self.motor.l12_exec, 'process',
                          side_effect=lambda ctx, **kw: ctx) as yurut:
            ctx = self.motor.process("sesi %50 yap", input_type="voice")
        yurut.assert_called_once()
        self.assertEqual(ctx.intent, "SET_VOLUME")


class ArayuzTest(unittest.TestCase):

    def _pencere(self):
        return SimpleNamespace(
            _post_assistant=MagicMock(),
            chat_view=MagicMock(), ultron_focus_view=MagicMock(),
            pending_confirmation_cmd=None,
        )

    def tearDown(self):
        OTURUM.kapat()

    def test_canli_sohbet_kapaliyken_ortam_cumlesi_motora_gitmez(self):
        p = self._pencere()
        with patch.object(tw, 'EngineWorkerThread') as isci:
            tw.TauMainWindow.on_user_send_message(p, ORTAM_CUMLELERI[0], input_type="voice")
        isci.assert_not_called()
        p._post_assistant.assert_called_once()
        self.assertIn('işlemedim', p._post_assistant.call_args[0][0])
        p.chat_view.add_message.assert_not_called()

    def test_canli_sohbette_ortam_cumlesi_motora_SES_olarak_gider(self):
        OTURUM.baslat()
        p = MagicMock()
        p.pending_confirmation_cmd = None
        p.recent_chat_history = []
        p._motora_ver = lambda *a, **k: tw.TauMainWindow._motora_ver(p, *a, **k)
        with patch.object(tw, 'EngineWorkerThread') as isci:
            tw.TauMainWindow.on_user_send_message(p, ORTAM_CUMLELERI[0], input_type="voice")
        isci.assert_called_once()
        self.assertEqual(isci.call_args.kwargs.get('input_type'), "voice")


if __name__ == '__main__':
    unittest.main()


# ---------------------------------------------------------------------------
# TAHMİN KAPISI — yanlış duyulan KISA cümle LLM tahminiyle eyleme dönmez
# ---------------------------------------------------------------------------
class TahminKurallariTest(unittest.TestCase):

    def test_regex_niyeti_hic_engellenmez(self):
        self.assertIsNone(ses_kapisi.tahmin_kapisi("chrome kapat", "SYSTEM_CONTROL", "regex", {}))

    def test_salt_okuma_tahmini_yurur(self):
        for n in ("CURRENCY", "WEATHER", "GENERAL_CONVERSATION", "MEDIA_CONTROL"):
            self.assertIsNone(ses_kapisi.tahmin_kapisi("…", n, "llm", {}), n)

    def test_uygulama_tahmini_onaya_doner_ve_fiili_korur(self):
        komut, mesaj = ses_kapisi.tahmin_kapisi(
            "bilgisayardan düzeni kapatır mısın", "SYSTEM_CONTROL", "llm", {"app_name": "bilgisayar"})
        self.assertEqual(komut, "bilgisayar kapat")
        self.assertIn("düzeni kapatır mısın", mesaj)
        komut, _ = ses_kapisi.tahmin_kapisi(
            "tarayıcıyı açar mısın", "SYSTEM_CONTROL", "llm", {"app_name": "chrome"})
        self.assertEqual(komut, "chrome aç")

    def test_sarki_tahmini_onaya_doner(self):
        komut, _ = ses_kapisi.tahmin_kapisi("bana motivasyon şarkısı koy", "PLAY_MUSIC", "llm",
                                            {"song_title": "motivasyon"})
        self.assertEqual(komut, "motivasyon çal")

    def test_kanonige_cevrilemeyen_eylem_hic_yapilmaz(self):
        komut, mesaj = ses_kapisi.tahmin_kapisi("iş kuruş grubu", "FINANCE_TRACK", "llm", {})
        self.assertEqual(komut, "")
        self.assertIn("hiçbir şey yapmadım", mesaj)


class TahminMotorTest(unittest.TestCase):
    """Motor uçtan uca: LLM niyeti taklit edilir, araç YÜRÜMEMELİ."""

    @classmethod
    def setUpClass(cls):
        cls.motor = _motor()
        cls.motor.config['llm_intent_enabled'] = True
        cls.motor.l3_intent.config = cls.motor.config

    def _isle(self, metin, tahmin, input_type="voice"):
        with patch('features.llm_intent.llm_intent_coz', return_value=tahmin), \
                patch.object(self.motor.l12_exec, 'process',
                             side_effect=lambda ctx, **kw: ctx) as yurut:
            ctx = self.motor.process(metin, input_type=input_type)
        return ctx, yurut

    def test_sesli_tahmin_yurumez_onay_ister(self):
        ctx, yurut = self._isle("bilgisayardan düzeni kapatıyor musun",
                                ("SYSTEM_CONTROL", {"app_name": "bilgisayar"}))
        yurut.assert_not_called()
        self.assertEqual(ctx.security_level, "CONFIRM")
        self.assertEqual(ctx.onay_komutu, "bilgisayar kapat")

    def test_sesli_cevrilemeyen_tahmin_tekrar_istenir(self):
        ctx, yurut = self._isle("iş kuruş grubu yaz", ("NOTE_TAKE", {}))
        yurut.assert_not_called()
        self.assertTrue(ctx.execution_success)
        self.assertIn("Tekrar söyler misin", ctx.final_output)

    def test_yazili_tahmin_eskisi_gibi_yurur(self):
        ctx, yurut = self._isle("tarayıcıyı açıversene",
                                ("SYSTEM_CONTROL", {"app_name": "chrome"}), input_type="text")
        self.assertEqual(ctx.intent_source, "llm")
        yurut.assert_called_once()
