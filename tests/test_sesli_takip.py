# -*- coding: utf-8 -*-
"""
SESLİ TAKİP — "ne dedin", "bir daha", "biraz daha kıs" (features/sesli_takip.py).

NEDEN VAR (16 Ara 2026): 24 takip cümlesinin 21'i yanlış yere gidiyordu —
sohbete düşüyordu; "sesi biraz daha aç" FILE_TRANSFER'a, "biraz daha aç"
uygulama açmaya gidiyordu. Motor testleri aracın ne ÇALIŞTIRDIĞINI sınar.
"""
import unittest
from unittest.mock import patch

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


from features import sesli_takip as st  # noqa: E402


class KaliplarTest(unittest.TestCase):

    def test_tekrar_soyle(self):
        for c in ["ne dedin", "Ne dedin?", "ne dedin anlamadım", "tekrar söyler misin",
                  "bir daha söyle", "tekrarlar mısın", "söylediğini tekrarla",
                  "pardon ne dedin", "duyamadım", "Ultron tekrar söyler misin"]:
            self.assertTrue(st.tekrar_soyle_mi(c), c)

    def test_tekrar_soyle_olmayanlar(self):
        for c in ["ne dedin ona", "annem ne dedi", "bir daha söyleme bunu ona",
                  "hava nasıl", "anlamadım bu konuyu açıklar mısın"]:
            self.assertFalse(st.tekrar_soyle_mi(c), c)

    def test_tekrar_yap(self):
        for c in ["bir daha", "bir daha yap", "tekrarla", "tekrar yap", "aynısını yap",
                  "son komutu tekrarla", "yine yap", "bir daha bas"]:
            self.assertTrue(st.tekrar_yap_mi(c), c)

    def test_tekrar_yap_olmayanlar(self):
        for c in ["bir daha asla yapma", "bir daha mesaj at", "tekrar eden rüyalar",
                  "aynısını anneme gönder"]:
            self.assertFalse(st.tekrar_yap_mi(c), c)

    def test_goreli_ses_ses_kelimesiyle(self):
        self.assertEqual(st.goreli_ses("sesi biraz daha aç"), "aç")
        self.assertEqual(st.goreli_ses("sesi biraz daha kıs"), "kıs")
        self.assertEqual(st.goreli_ses("sesi biraz yükselt"), "aç")
        self.assertEqual(st.goreli_ses("sesi daha yüksek"), "aç")

    def test_goreli_ses_baglamla(self):
        for c, yon in [("biraz daha kıs", "kıs"), ("daha da kıs", "kıs"),
                       ("biraz daha aç", "aç"), ("biraz daha yükselt", "aç"),
                       ("daha yüksek", "aç"), ("daha kısık", "kıs"), ("bi tık kıs", "kıs")]:
            self.assertEqual(st.goreli_ses(c, "SET_VOLUME"), yon, c)

    def test_baglamsiz_goreli_cumle_ses_DEGILDIR(self):
        # Son komut ses değilse "biraz daha aç" ses komutu sayılmaz.
        for c in ["biraz daha aç", "daha yüksek", "biraz daha kıs"]:
            self.assertIsNone(st.goreli_ses(c, "WEATHER"), c)
            self.assertIsNone(st.goreli_ses(c, None), c)
        # Çıplak fiil ses bağlamında bile ses komutu değildir ("aç" = uygulama?)
        self.assertIsNone(st.goreli_ses("aç", "SET_VOLUME"))
        self.assertIsNone(st.goreli_ses("chrome aç", "SET_VOLUME"))

    def test_gonderen_niyet_yinelenmez(self):
        karar = st.coz("bir daha", son_intent="WHATSAPP_MESSAGE",
                       son_komut="sesi kıs")
        self.assertEqual(karar[0], "cevap")
        self.assertIn("tekrarlamıyorum", karar[1])
        self.assertNotIn("WHATSAPP_MESSAGE", st.TEKRARLANABILIR)
        self.assertNotIn("EMAIL_MESSAGE", st.TEKRARLANABILIR)
        self.assertNotIn("FILE_TRANSFER", st.TEKRARLANABILIR)
        self.assertNotIn("SYSTEM_CONTROL", st.TEKRARLANABILIR)

    def test_son_cevap_gecmisten(self):
        gecmis = [{"role": "user", "text": "hava"}, {"role": "assistant", "text": "20 derece"},
                  {"role": "user", "text": "ne dedin"}]
        self.assertEqual(st.coz("ne dedin", gecmis=gecmis), ("cevap", "20 derece"))
        self.assertEqual(st.coz("ne dedin", gecmis=[])[0], "cevap")


def _motor():
    from tests.test_ses_kapisi import _motor as m
    return m()


class MotorTest(unittest.TestCase):

    def setUp(self):
        from core.context_manager import BAGLAM
        BAGLAM.hepsini_temizle()
        self.motor = _motor()

    def tearDown(self):
        from core.context_manager import BAGLAM
        BAGLAM.hepsini_temizle()

    def _isle(self, metin, gecmis=None, input_type="voice"):
        with patch('core.builtin_tools.sistem_komutu_algila',
                   return_value=(True, "🔉 Sistem sesi kısıldı.")) as sistem:
            ctx = self.motor.process(metin, recent_context=gecmis, input_type=input_type)
        return ctx, sistem

    def test_ne_dedin_son_cevabi_soyler_arac_calismaz(self):
        gecmis = [{"role": "assistant", "text": "Hava 20 derece, güneşli."}]
        with patch.object(self.motor.l12_exec, 'process') as yurut:
            ctx = self.motor.process("ne dedin", recent_context=gecmis, input_type="voice")
        yurut.assert_not_called()
        self.assertTrue(ctx.execution_success)
        self.assertIn("Hava 20 derece", ctx.final_output)

    def test_sesi_biraz_daha_ac_ses_komutuna_gider(self):
        ctx, sistem = self._isle("sesi biraz daha aç")
        self.assertEqual(ctx.intent, "SET_VOLUME")
        self.assertEqual(sistem.call_args[0][0], "sesi aç")

    def test_ses_kisildiktan_sonra_biraz_daha_kis(self):
        self._isle("sesi kıs")
        ctx, sistem = self._isle("biraz daha kıs")
        self.assertEqual(ctx.intent, "SET_VOLUME")
        self.assertEqual(sistem.call_args[0][0], "sesi kıs")
        self.assertIn("bağlamdan", ctx.final_output)

    def test_bir_daha_son_guvenli_komutu_yineler(self):
        self._isle("sesi kıs")
        ctx, sistem = self._isle("bir daha")
        self.assertEqual(ctx.intent, "SET_VOLUME")
        self.assertEqual(sistem.call_count, 1)
        self.assertIn("sesi kıs", ctx.final_output)

    def test_bir_daha_baglam_yokken_hicbir_sey_yapmaz(self):
        with patch.object(self.motor.l12_exec, 'process') as yurut:
            ctx = self.motor.process("bir daha", input_type="voice")
        yurut.assert_not_called()
        self.assertIn("yakın bir komut yok", ctx.final_output)

    def test_baglamsiz_biraz_daha_ac_uygulama_acmaz(self):
        # Ses bağlamı yokken "biraz daha aç" ses komutuna çevrilmez.
        with patch.object(self.motor.l12_exec, 'process', side_effect=lambda c, **k: c):
            ctx = self.motor.process("biraz daha aç", input_type="voice")
        self.assertNotEqual(ctx.intent, "SET_VOLUME")


if __name__ == "__main__":
    unittest.main()
