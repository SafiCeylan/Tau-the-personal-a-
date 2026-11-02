# -*- coding: utf-8 -*-
"""
ODAK EKRANI — boş kutuda Enter mikrofonu AÇMAMALI.

NEDEN: Odak ekranında gönder düğmesi aynı zamanda mikrofon düğmesi
(`#btn-submit`, type="submit"; kutu boşken tıklama sesli komutu başlatır).
Tarayıcı, metin kutusunda Enter'ı "örtük gönderim" sayar ve formun varsayılan
düğmesine TIKLAMA olayı yollar → kutu boşken Enter mikrofonu açıyordu.
24 Eyl–3 Eki'de TV diyaloglarının komut olarak gelmesinin kaynağı buydu
(wake ve canlı sohbet kapalıydı). 2 Kas'ta tarayıcıda gerçek Enter ile
doğrulandı: eski kod 1 kez mikrofon açtı, düzeltilmiş kod 0; fareyle tıklama
ve dolu kutuda Enter çalışmaya devam etti.

JS test altyapısı yok; bu dosya korumanın SİLİNMEDİĞİNİ ve hâlâ GEREKTİĞİNİ
(düğme hâlâ varsayılan düğme mi) metin üzerinden sınar.
"""
import os
import re
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(KOK, 'ui', 'focus_web')


def _oku(*yol):
    with open(os.path.join(WEB, *yol), encoding='utf-8') as f:
        return f.read()


class OdakEnterTest(unittest.TestCase):

    def test_bos_kutuda_enter_engellenir(self):
        js = _oku('js', 'app.js')
        koruma = re.search(
            r"cmdInput\.addEventListener\(\s*'keydown'.*?"
            r"e\.key\s*===\s*'Enter'\s*&&\s*!cmdInput\.value\.trim\(\)\s*\)\s*e\.preventDefault\(\)",
            js, re.S)
        self.assertIsNotNone(koruma, "boş kutuda Enter → örtük gönderim → mikrofon açılır")

    def test_mikrofon_dugmesi_kutu_doluyken_acilmaz(self):
        js = _oku('js', 'app.js')
        self.assertRegex(js, r"(?s)btnSubmit\.addEventListener\('click'.*?"
                             r"if \(cmdInput && cmdInput\.value\.trim\(\)\) return;")

    def test_koruma_hala_gerekli(self):
        """Düğme type="submit" olmaktan çıkarsa örtük gönderim ona tıklamaz;
        o gün bu test kırılır ve koruma yeniden değerlendirilir."""
        html = _oku('index.html')
        dugme = re.search(r'<button[^>]*id="btn-submit"[^>]*>', html)
        self.assertIsNotNone(dugme)
        self.assertIn('type="submit"', dugme.group(0))


if __name__ == '__main__':
    unittest.main()
