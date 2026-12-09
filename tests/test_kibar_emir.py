# -*- coding: utf-8 -*-
"""
🎙️ KİBAR SESLİ EMİR — "kapat" denince uygulama AÇILMAMALI.

Canlı ölçüm (2 Kas, Canlı Konuş): "bilgisayardan Zen'i kapatır mısın" →
"🚀 Bilgisayar uygulaması başlatılıyor". Zincir:
  1. niyet regex'i yalnız çıplak `kapat` tanıyordu → cümle LLM'e düştü,
  2. LLM yalnız uygulama ADINI döndürdü,
  3. `uygulama_calistir` komutu her zaman "X aç" diye kurdu.
Söylerken emir hep kibar geldiği için sesle yönetimin en sık hatasıydı.
"""

import unittest
from unittest import mock

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


class KibarEmirSadelestirmeTest(unittest.TestCase):
    def test_kibar_bicimler_ciplak_fiile_iner(self):
        from features.actions.system_control import kibar_emri_sadelestir as k
        self.assertEqual(k("Zen'i kapatır mısın"), "zen'i kapat")
        self.assertEqual(k("chrome'u kapatsana"), "chrome'u kapat")
        self.assertEqual(k("discord'u kapatabilir misiniz"), "discord'u kapat")
        self.assertEqual(k("spotify'ı kapa"), "spotify'ı kapat")
        self.assertEqual(k("chrome'u açar mısın lütfen"), "chrome'u aç")
        self.assertEqual(k("steam'i başlatır mısın"), "steam'i başlat")
        self.assertEqual(k("ekranı kilitler misin"), "ekranı kilitle")

    def test_benzer_kelimelere_dokunmaz(self):
        from features.actions.system_control import kibar_emri_sadelestir as k
        for cumle in ("bunu açıklar mısın", "neler yapabilirsin", "bir açığını buluruz",
                      "kapak resmi", "zen kapat"):
            self.assertEqual(k(cumle), cumle)

    def test_kapatma_fiili(self):
        from features.actions.system_control import kapatma_istegi_var as v
        self.assertTrue(v("bilgisayardan düzeni kapatır mısın"))
        self.assertTrue(v("şunu kapa"))
        self.assertFalse(v("chrome aç"))
        self.assertFalse(v("kapak resmini aç"))


class UygulamaAraciFiilTest(unittest.TestCase):
    """LLM'in verdiği uygulama adıyla kurulan komut, cümlenin FİİLİNİ korur."""

    def _calistir(self, metin, uygulama):
        from core import builtin_tools
        with mock.patch('core.builtin_tools.sistem_komutu_algila',
                        return_value=(False, None), create=True) as m:
            # Araç fonksiyonu içeriden import ediyor olabilir: iki yolu da yakala
            with mock.patch('features.actions.system_control.sistem_komutu_algila',
                            m):
                sonuc = builtin_tools.uygulama_calistir(metin=metin, uygulama=uygulama)
        return m, sonuc

    def test_kapat_denince_ac_kurulmaz(self):
        m, sonuc = self._calistir("bilgisayardan düzeni kapatır mısın", "bilgisayar")
        self.assertEqual(m.call_args[0][0], "bilgisayar kapat")
        # Tanınmayan uygulama: LLM'e düşmez, açıkça söylenir
        self.assertTrue(sonuc.islendi)
        self.assertIn("kapatmadım", sonuc.mesaj)

    def test_ac_hala_ac(self):
        m, sonuc = self._calistir("tarayıcıyı açar mısın", "chrome")
        self.assertEqual(m.call_args[0][0], "chrome aç")
        self.assertFalse(sonuc.islendi)

    def test_tanidik_uygulama_gercekten_kapanir(self):
        from features.actions.system_control import sistem_komutu_algila
        with mock.patch('features.actions.system_control.surec_kapat',
                        return_value=(True, "kapandı")) as kapat, \
             mock.patch('features.actions.system_control.uyg_bul_ve_ac') as ac:
            self.assertEqual(sistem_komutu_algila("Zen'i kapatır mısın"), (True, "kapandı"))
            kapat.assert_called_once()
            ac.assert_not_called()

    def test_kapatma_cumlesi_uygulama_acmaz(self):
        from features.actions.system_control import sistem_komutu_algila
        with mock.patch('features.actions.system_control.uyg_bul_ve_ac',
                        return_value=(True, "açıldı")) as ac, \
             mock.patch('features.background_apps.arka_plan_komutu_isle', return_value=None):
            sistem_komutu_algila("açık olan telegram'ı kapat")
            ac.assert_not_called()


if __name__ == '__main__':
    unittest.main()
