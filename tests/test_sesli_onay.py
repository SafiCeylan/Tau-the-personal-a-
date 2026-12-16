# -*- coding: utf-8 -*-
"""
SESLE ONAY — onay kartına sözle cevap (features/sesli_onay.py).

NEDEN VAR (16 Ara 2026): sesle verilen riskli komutun kartı sessizce ekranda
kalıyordu; canlı sohbet dinlemeye dönmüyor, "tamam"/"iptal" oturumu kapatıyor,
"hayır" yeni komut sayılıyordu. Pencere metotları sahte `self` ile çağrılır
(bkz. test_duplex_dongusu.py) — sınanan kod gerçek metot gövdesidir.
"""
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from PyQt5 import QtWebEngineWidgets  # noqa: F401  — QApplication'dan ÖNCE
from PyQt5.QtWidgets import QApplication

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


app = QApplication.instance() or QApplication(sys.argv)

from features import sesli_onay  # noqa: E402
from features.duplex import DuplexOturumu, OTURUM  # noqa: E402
from ui import tau_window as tw  # noqa: E402

Pencere = tw.TauMainWindow


class OnayCevabiTest(unittest.TestCase):

    def test_onay_sozleri(self):
        for s in ["evet", "Evet.", "tamam", "olur", "evet yap", "evet lütfen",
                  "onaylıyorum", "aynen", "Ultron evet", "hey ultron evet", "EVET!"]:
            self.assertEqual(sesli_onay.onay_cevabi(s, "chrome kapat"), "onay", s)

    def test_ret_sozleri(self):
        for s in ["hayır", "Hayır.", "iptal", "iptal et", "vazgeç", "yapma",
                  "gerek yok", "boş ver", "istemiyorum", "yanlış", "hayır ultron"]:
            self.assertEqual(sesli_onay.onay_cevabi(s, "chrome kapat"), "ret", s)

    def test_onay_arti_ayni_komut_onaydir(self):
        self.assertEqual(sesli_onay.onay_cevabi("evet chrome kapat", "Chrome kapat"), "onay")

    def test_ek_istek_tasiyan_cumle_onay_DEGILDIR(self):
        # Güvenlik kapısı: onay sözüyle başlayan başka iş onay sayılmaz.
        for s in ["evet ama önce müziği aç", "evet spotify kapat", "tamam hava nasıl",
                  "müziği durdur", "hayır spotify'ı kapat", ""]:
            self.assertIsNone(sesli_onay.onay_cevabi(s, "chrome kapat"), s)

    def test_masaustu_eski_onay_sozleri_korunur(self):
        # tau_window.CONFIRM_PHRASES eskiden bu kümeydi; daralma yazılı onayı bozar.
        eski = {"onaylıyorum", "onayliyorum", "onayla", "evet", "evet onaylıyorum", "çalıştır",
                "tamam", "izin veriyorum", "izin verdim", "izin ver", "kabul",
                "kabul ediyorum", "ok", "okay", "peki", "olur", "devam", "başlat", "baslat"}
        self.assertTrue(eski <= set(tw.CONFIRM_PHRASES))
        self.assertFalse(set(sesli_onay.ONAY_SOZLERI) & set(sesli_onay.RET_SOZLERI))

    def test_soru_kisa_ve_cevap_yolunu_soyler(self):
        soru = sesli_onay.onay_sorusu("bilgisayarı kapat")
        self.assertIn("bilgisayarı kapat", soru)
        self.assertIn("Evet ya da hayır", soru)
        uzun = sesli_onay.onay_sorusu("x " * 200)
        self.assertLess(len(uzun), 160)
        self.assertIn("Evet ya da hayır", sesli_onay.onay_sorusu(None))


class DuplexOnayTest(unittest.TestCase):

    def test_onay_beklerken_tamam_oturumu_KAPATMAZ(self):
        o = DuplexOturumu()
        o.baslat()
        for s in ["tamam", "iptal", "iptal et"]:
            eylem, _ = o.kullanici_konustu(s, bekleyen_onay="chrome kapat")
            self.assertEqual(eylem, "isle", s)
            self.assertTrue(o.aktif_mi())

    def test_onay_yokken_tamam_eskisi_gibi_kapatir(self):
        o = DuplexOturumu()
        o.baslat()
        eylem, _ = o.kullanici_konustu("tamam")
        self.assertEqual(eylem, "kapat")

    def test_onay_beklerken_dur_yine_kapatir(self):
        # "dur" karta cevap değil — oturumu kapatma isteği olarak kalır.
        o = DuplexOturumu()
        o.baslat()
        eylem, _ = o.kullanici_konustu("dur", bekleyen_onay="chrome kapat")
        self.assertEqual(eylem, "kapat")


def _sahte_pencere(bekleyen="chrome kapat", config=None):
    p = SimpleNamespace(
        controller=SimpleNamespace(config=dict(config or {})),
        pending_confirmation_cmd=bekleyen,
        wake_worker=None,
        listen_worker=None,
        chat_view=MagicMock(),
        ultron_focus_view=MagicMock(),
        _post_assistant=MagicMock(),
        _set_ai_state=MagicMock(),
        _execute_pending_confirmation=MagicMock(),
        _cancel_pending_confirmation=MagicMock(),
        _motora_ver=MagicMock(),
        _speak=MagicMock(),
        _on_wake_detected=MagicMock(),
        _konusma_bitince_duplex_devam=MagicMock(),
        on_user_send_message=MagicMock(),
    )
    p._onay_icin_dinle = lambda: Pencere._onay_icin_dinle(p)
    return p


class PencereOnayTest(unittest.TestCase):

    def setUp(self):
        self._ini = patch.object(tw, 'inisiyatif')
        ini = self._ini.start()
        ini.bekleyen.return_value = None

    def tearDown(self):
        self._ini.stop()
        OTURUM.kapat()

    def test_sesle_evet_komutu_yurutur(self):
        p = _sahte_pencere()
        Pencere.on_user_send_message(p, "evet", input_type="voice")
        p._execute_pending_confirmation.assert_called_once()
        p._motora_ver.assert_not_called()

    def test_hayir_iptal_eder_ve_motora_GITMEZ(self):
        p = _sahte_pencere()
        Pencere.on_user_send_message(p, "hayır", input_type="voice")
        p._cancel_pending_confirmation.assert_called_once_with(sesli_onay.IPTAL_MESAJI)
        p._motora_ver.assert_not_called()
        p._execute_pending_confirmation.assert_not_called()

    def test_baska_cumle_eskisi_gibi_iptal_edip_isler(self):
        p = _sahte_pencere()
        Pencere.on_user_send_message(p, "hava nasıl", input_type="text")
        p._cancel_pending_confirmation.assert_called_once()
        p._execute_pending_confirmation.assert_not_called()
        p._motora_ver.assert_called_once()

    def test_sesle_gelen_onay_karti_sesle_sorulur(self):
        p = _sahte_pencere(bekleyen=None)
        p._sesli_onay_sor = MagicMock()
        p.pending_confirmation_timer = MagicMock()
        ctx = SimpleNamespace(security_level="CONFIRM", security_message="Onay?",
                              onay_komutu="chrome kapat", input_type="voice")
        Pencere._on_engine_result(p, "chrome'u kapatır mısın", ctx)
        p._sesli_onay_sor.assert_called_once()
        self.assertEqual(p.pending_confirmation_cmd, "chrome kapat")

    def test_yazili_onay_karti_sesle_SORULMAZ(self):
        p = _sahte_pencere(bekleyen=None)
        p._sesli_onay_sor = MagicMock()
        p.pending_confirmation_timer = MagicMock()
        ctx = SimpleNamespace(security_level="CONFIRM", security_message="Onay?",
                              onay_komutu=None, input_type="text")
        Pencere._on_engine_result(p, "chrome kapat", ctx)
        p._sesli_onay_sor.assert_not_called()

    def test_tek_seferlik_seste_soru_bitince_bir_kez_dinlenir(self):
        p = _sahte_pencere()
        Pencere._sesli_onay_sor(p)
        p._speak.assert_called_once()
        soru = p._speak.call_args[0][0]
        self.assertIn("chrome kapat", soru)
        sonra = p._speak.call_args[1]["sonra"]
        with patch.object(tw.QTimer, 'singleShot') as tek_atis:
            sonra()
        tek_atis.assert_called_once()
        self.assertIs(tek_atis.call_args[0][1], p._onay_icin_dinle)
        self.assertTrue(hasattr(Pencere, '_onay_icin_dinle'))

    def test_canli_sohbette_soru_oturuma_birakilir(self):
        OTURUM.baslat()
        p = _sahte_pencere()
        Pencere._sesli_onay_sor(p)
        p._speak.assert_called_once()
        self.assertNotIn("sonra", p._speak.call_args[1])

    def test_onay_icin_dinle_onay_dusmusse_dinlemez(self):
        p = _sahte_pencere(bekleyen=None)
        Pencere._onay_icin_dinle(p)
        p._on_wake_detected.assert_not_called()

    def test_onay_icin_dinle_bekleyen_varsa_dinler(self):
        p = _sahte_pencere()
        with patch.object(tw, 'SPEECH_AVAILABLE', True):
            Pencere._onay_icin_dinle(p)
        p._on_wake_detected.assert_called_once()

    def test_tts_kapaliyken_sonra_kancasi_yine_calisir(self):
        p = _sahte_pencere(config={'tts_enabled': False})
        sonra = MagicMock()
        Pencere._speak(p, "soru", sonra=sonra)
        sonra.assert_called_once()

    def test_canli_sohbette_tamam_karta_gider(self):
        OTURUM.baslat()
        p = _sahte_pencere()
        Pencere._on_wake_command(p, "tamam")
        p.on_user_send_message.assert_called_once_with("tamam", input_type="voice")
        self.assertTrue(OTURUM.aktif_mi())


if __name__ == "__main__":
    unittest.main()
