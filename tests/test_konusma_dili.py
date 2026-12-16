# -*- coding: utf-8 -*-
"""
🎙️ KONUŞMA DİLİ — sesle söylenen yaygın komutlar DOĞRU İŞE gitmeli.

Yönlendirme tablosu niyeti kilitler; burada aracın gerçekte NE YAPTIĞI
sınanır (16 Ara ölçümü: niyet doğru görünen cümlelerde bile yanlış iş vardı):
  • "biraz müzik aç"           → "biraz müzik" adlı UYGULAMA açılmaya çalışılıyordu
  • "yarın sabah 9'da beni uyar" → hatırlatma metni "sabah beni" kaydediliyordu
"""

import unittest
from unittest import mock

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


class MuzikIstegiTest(unittest.TestCase):

    def _algila(self, cumle):
        from features.actions import system_control as sc
        with mock.patch.object(sc, 'uyg_bul_ve_ac', return_value=(True, "UYGULAMA")) as ac, \
             mock.patch.object(sc, 'sarki_otomatik_baslat', return_value=(True, "SARKI")) as cal:
            sonuc = sc.sistem_komutu_algila(cumle)
        return sonuc, ac, cal

    def test_dolgulu_muzik_istegi_uygulama_acmaz_sarki_aramaz(self):
        sonuc, ac, cal = self._algila("biraz müzik aç")
        ac.assert_not_called()
        cal.assert_not_called()
        self.assertIn("YouTube Music", sonuc[1])

    def test_adli_sarki_hala_calinir(self):
        sonuc, ac, cal = self._algila("tarkan şarkı çal")
        ac.assert_not_called()
        cal.assert_called_once()

    def test_uygulama_acma_bozulmadi(self):
        sonuc, ac, _ = self._algila("spotify aç")
        ac.assert_called_once()


class HatirlatmaMetniTest(unittest.TestCase):

    def test_konusma_dolgusu_metne_girmez(self):
        from features.reminders import hatirlatma_algila
        sonuc = hatirlatma_algila("yarın sabah 9'da ilacımı içmem gerektiğini beni uyar")
        self.assertIsNotNone(sonuc)
        self.assertNotIn("beni", sonuc['metin'])
        self.assertNotIn("sabah", sonuc['metin'])
        self.assertIn("ilacımı", sonuc['metin'])
        self.assertTrue(sonuc['tarih'].endswith("09:00:00"))


class MedyaKontroluTest(unittest.TestCase):

    def test_onceki_sonraki_sarkiyi_ac_kontroldur(self):
        from features.actions.system_control import medya_komutu_algila
        self.assertEqual(medya_komutu_algila("önceki şarkıyı aç"), "prev")
        self.assertEqual(medya_komutu_algila("sonraki şarkıyı açar mısın"), "next")
        self.assertIsNone(medya_komutu_algila("tarkan şarkısı aç"))


if __name__ == '__main__':
    unittest.main()
