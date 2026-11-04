# -*- coding: utf-8 -*-
"""
CANLI KONUŞ KİLİTLERİ — features/canli_konus.py (2 Kas 2026).

Sunucu Ultron'a komut çalıştırır; kapıların her biri burada kilitli: token,
yabancı köken, içerik türü, ses biçimi/boyutu, aynı anda tek cümle. Konuşma
mantığı (sesli güvenlik onayı, sohbet teklifi, kapatma) motor taklit edilerek
sınanır. Ağa ve mikrofona çıkmaz: STT/TTS taklit, sunucu 127.0.0.1'de rastgele
kapıda açılır.
"""
import base64
import http.client
import json
import os
import shutil
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from features import canli_konus as ck
from features import inisiyatif


class SahteMotor:
    def __init__(self, cevaplar=None):
        self.cagrilar = []
        self.cevaplar = list(cevaplar or [])

    def process(self, metin, input_type="text", recent_context=None, allow_llm=False, kanal="desktop"):
        self.cagrilar.append(dict(metin=metin, input_type=input_type, kanal=kanal,
                                  gecmis=list(recent_context or [])))
        if self.cevaplar:
            return self.cevaplar.pop(0)
        return _ctx(f"cevap: {metin}")


def _ctx(cevap="tamam", seviye="SAFE", oneri=None, onay_komutu=None, mesaj=""):
    return SimpleNamespace(final_output=cevap, security_level=seviye, sohbet_onerisi=oneri,
                           onay_komutu=onay_komutu, security_message=mesaj)


class _InisiyatifYalitimi(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp()
        self._yama = patch.object(inisiyatif, '_dosya_yolu',
                                  return_value=os.path.join(self.klasor, 'i.json'))
        self._yama.start()
        inisiyatif._durumu_sifirla()

    def tearDown(self):
        self._yama.stop()
        inisiyatif._durumu_sifirla()
        shutil.rmtree(self.klasor, ignore_errors=True)


# ---------------------------------------------------------------------------
class OturumTest(_InisiyatifYalitimi):

    def test_ses_motora_voice_olarak_canli_kanalindan_gider(self):
        m = SahteMotor()
        sonuc = ck.CanliOturum(m).isle("hava nasıl")
        self.assertEqual(sonuc['cevap'], "cevap: hava nasıl")
        self.assertEqual(m.cagrilar[0]['input_type'], 'voice')   # ses kapısı (TV) uygulanır
        self.assertEqual(m.cagrilar[0]['kanal'], 'canli')

    def test_gecmis_cok_turlu_ve_sinirli(self):
        m = SahteMotor()
        o = ck.CanliOturum(m)
        for i in range(15):
            o.isle(f"soru {i}")
        self.assertEqual(m.cagrilar[1]['gecmis'][0], {'role': 'user', 'text': 'soru 0'})
        self.assertLessEqual(len(o.gecmis), ck.AZAMI_TUR * 2)

    def test_riskli_komut_sesle_evet_ister(self):
        m = SahteMotor([_ctx(seviye='CONFIRM', mesaj='Bilgisayar kapatılsın mı?',
                             onay_komutu='bilgisayarı kapat')])
        yurut = MagicMock(return_value=(True, 'kapatılıyor'))
        o = ck.CanliOturum(m, yurutucu=yurut)
        self.assertIn('evet', o.isle("bilgisayarı kapat")['cevap'])
        yurut.assert_not_called()
        self.assertEqual(o.isle("evet")['cevap'], 'kapatılıyor')
        yurut.assert_called_once_with('bilgisayarı kapat', kanal='canli')

    def test_onay_beklerken_baska_cumle_onaylamaz(self):
        m = SahteMotor([_ctx(seviye='CONFIRM', onay_komutu='bilgisayarı kapat')])
        yurut = MagicMock()
        o = ck.CanliOturum(m, yurutucu=yurut)
        o.isle("bilgisayarı kapat")
        o.isle("evet ama önce müziği aç")
        yurut.assert_not_called()
        self.assertEqual(m.cagrilar[-1]['metin'], "evet ama önce müziği aç")
        self.assertIsNone(o.bekleyen_onay)

    def test_iptal_ve_suresi_dolmus_onay_yurutmez(self):
        yurut = MagicMock()
        o = ck.CanliOturum(SahteMotor([_ctx(seviye='CONFIRM', onay_komutu='x')]), yurutucu=yurut)
        o.isle("x")
        self.assertIn('iptal', o.isle("iptal")['cevap'])
        o = ck.CanliOturum(SahteMotor([_ctx(seviye='CONFIRM', onay_komutu='x')]), yurutucu=yurut)
        o.isle("x")
        o.bekleyen_onay = ('x', time.time() - 1)
        self.assertIn('dolmuştu', o.isle("evet")['cevap'])
        yurut.assert_not_called()

    def test_yasak_komut_mesaji_doner(self):
        o = ck.CanliOturum(SahteMotor([_ctx(seviye='FORBIDDEN', mesaj='Bu yasak.')]))
        self.assertEqual(o.isle("format at")['cevap'], 'Bu yasak.')

    def test_dur_dinlemeyi_kapatir_motora_gitmez(self):
        m = SahteMotor()
        sonuc = ck.CanliOturum(m).isle("dur")
        self.assertTrue(sonuc['kapat'])
        self.assertEqual(m.cagrilar, [])

    def test_sohbet_teklifine_tamam_kapatmaz_komutu_isler(self):
        """'tamam' hem kapatma sözü hem onay — bekleyen teklif varken onaydır."""
        soru = "Bir saat sonrasına su hatırlatması kurayım mı?"
        m = SahteMotor([_ctx(soru, oneri='1 saat sonra su iç hatırlat')])
        o = ck.CanliOturum(m)
        ilk = o.isle("su içmeyi unutuyorum")
        self.assertIn('1 saat sonra su iç hatırlat', ilk['not'])
        sonuc = o.isle("tamam")
        self.assertFalse(sonuc['kapat'])
        self.assertEqual(m.cagrilar[-1]['metin'], '1 saat sonra su iç hatırlat')
        self.assertEqual(m.cagrilar[-1]['input_type'], 'text')    # kullanıcının cümlesi değil

    def test_masaustune_bildirir(self):
        bildir = MagicMock()
        ck.CanliOturum(SahteMotor(), bildir=bildir).isle("selam")
        bildir.assert_called_once_with("selam", "cevap: selam")


# ---------------------------------------------------------------------------
class SunucuTest(_InisiyatifYalitimi):

    def setUp(self):
        super().setUp()
        self.motor = SahteMotor()
        self.stt = MagicMock(return_value=("merhaba ultron", "google", None))
        self.tts = MagicMock(return_value=b"MP3")
        self.s = ck.CanliKonusSunucusu(ck.CanliOturum(self.motor), port=0, stt=self.stt,
                                       tts=self.tts, taban_adres="https://pc.tailnet.ts.net")
        self.assertTrue(self.s.baslat())

    def tearDown(self):
        self.s.durdur()
        super().tearDown()

    def istek(self, yontem, yol, govde=b"", basliklar=None, token=True):
        b = {}
        if token:
            b['X-Ultron-Token'] = self.s.token if token is True else token
        b.update(basliklar or {})
        c = http.client.HTTPConnection('127.0.0.1', self.s.port, timeout=10)
        c.request(yontem, yol, body=govde, headers=b)
        r = c.getresponse()
        veri = r.read()
        c.close()
        return r, veri

    def ses(self, pcm=b"\x00\x01" * 1600, **ek):
        b = {'Content-Type': 'application/octet-stream', 'X-Ornekleme': '16000'}
        b.update(ek)
        return self.istek('POST', '/api/konus', pcm, b)

    def test_sayfa_tokensiz_gelir_ve_disaridan_bir_sey_yuklemez(self):
        r, veri = self.istek('GET', '/', token=False)
        self.assertEqual(r.status, 200)
        self.assertIn("default-src 'self'", r.getheader('Content-Security-Policy'))
        self.assertIn('CANLI KONUŞ', veri.decode('utf-8'))
        self.assertNotIn('http', veri.decode('utf-8').split('<script>')[1].replace('https://', ''))

    def test_tokensiz_ya_da_yanlis_tokenla_401(self):
        self.assertEqual(self.istek('POST', '/api/konus', b"\x00\x00", token=False)[0].status, 401)
        self.assertEqual(self.ses(**{'X-Ultron-Token': 'yanlis'})[0].status, 401)
        self.motor.cagrilar.clear()
        self.assertEqual(self.istek('GET', '/api/durum', token='yanlis')[0].status, 401)
        self.stt.assert_not_called()

    def test_yabanci_koken_403_token_olsa_bile(self):
        r, _ = self.ses(Origin='https://kotu-site.example')
        self.assertEqual(r.status, 403)
        self.stt.assert_not_called()

    def test_kendi_kokeni_kabul(self):
        self.assertEqual(self.ses(Origin='https://pc.tailnet.ts.net')[0].status, 200)
        self.assertEqual(self.ses(Origin=f'http://127.0.0.1:{self.s.port}')[0].status, 200)

    def test_icerik_turu_ve_bicim(self):
        self.assertEqual(self.ses(**{'Content-Type': 'text/plain'})[0].status, 415)
        self.assertEqual(self.ses(**{'X-Ornekleme': '1000'})[0].status, 400)
        self.assertEqual(self.ses(pcm=b"\x00\x01\x02")[0].status, 400)       # tek bayt fazla

    def test_uzun_ses_413(self):
        r, _ = self.ses(pcm=b"\x00" * (16000 * 2 * ck.AZAMI_SES_SN + 2))
        self.assertEqual(r.status, 413)
        self.stt.assert_not_called()

    def test_tur_stt_motor_tts(self):
        r, veri = self.ses()
        self.assertEqual(r.status, 200)
        j = json.loads(veri)
        self.assertEqual(j['duydum'], 'merhaba ultron')
        self.assertEqual(j['cevap'], 'cevap: merhaba ultron')
        self.assertEqual(base64.b64decode(j['ses']), b"MP3")
        self.assertEqual(self.stt.call_args.args[1:], (16000, 2))
        self.assertEqual(self.motor.cagrilar[0]['input_type'], 'voice')

    def test_anlasilmayan_ses_sessizce_yeniden_dinler(self):
        self.stt.return_value = (None, 'google', None)
        j = json.loads(self.ses()[1])
        self.assertEqual((j['cevap'], j['ses']), ('', None))
        self.assertEqual(self.motor.cagrilar, [])

    def test_yazi_ucu(self):
        r, veri = self.istek('POST', '/api/yaz', json.dumps({'metin': 'selam'}).encode(),
                             {'Content-Type': 'application/json'})
        self.assertEqual(json.loads(veri)['cevap'], 'cevap: selam')
        self.assertEqual(self.motor.cagrilar[0]['input_type'], 'text')

    def test_ayni_anda_tek_cumle(self):
        self.s.mesgul.acquire()
        try:
            self.assertEqual(self.ses()[0].status, 429)
        finally:
            self.s.mesgul.release()

    def test_cors_on_kontrolu_cevaplanmaz(self):
        self.assertGreaterEqual(self.istek('OPTIONS', '/api/konus', token=False)[0].status, 400)

    def test_baglanti_tokeni_parcada_tasir(self):
        url = self.s.baglanti("https://pc.tailnet.ts.net/")
        self.assertEqual(url, f"https://pc.tailnet.ts.net/#t={self.s.token}")
        self.assertNotEqual(self.s.token, ck.CanliKonusSunucusu(None).token)


# ---------------------------------------------------------------------------
class BaglantiIsteTest(unittest.TestCase):

    def setUp(self):
        self._eski = dict(ck._HAZIRLIK)
        ck._HAZIRLIK.clear()

    def tearDown(self):
        ck.durdur()
        ck._HAZIRLIK.clear()
        ck._HAZIRLIK.update(self._eski)

    def test_hazirlanmadiysa(self):
        metin, url = ck.baglanti_iste()
        self.assertIsNone(url)
        self.assertIn('hazır değil', metin)

    def test_adres_yoksa_kurulum_anlatilir(self):
        ck.hazirla(SahteMotor(), lambda: {})
        with patch.object(ck, 'tailscale_adresi', return_value=None):
            metin, url = ck.baglanti_iste()
        self.assertIsNone(url)
        self.assertIn('tailscale serve --bg 8898', metin)

    def test_kapaliysa_acilmaz(self):
        ck.hazirla(SahteMotor(), lambda: {'canli_konus_acik': False, 'canli_konus_adres': 'https://x'})
        self.assertIsNone(ck.baglanti_iste()[1])
        self.assertIsNone(ck._SUNUCU)

    def test_ilk_istekte_sunucu_acilir_ayarlar_guncel_okunur(self):
        ayar = {'canli_konus_adres': 'https://pc.tailnet.ts.net'}
        ck.hazirla(SahteMotor(), lambda: ayar)
        with patch.object(ck, 'VARSAYILAN_PORT', 0):
            metin, url = ck.baglanti_iste()
            self.assertTrue(url.startswith('https://pc.tailnet.ts.net/#t='))
            self.assertTrue(ck._SUNUCU.calisiyor_mu())
            ayar['canli_konus_adres'] = 'https://yeni.tailnet.ts.net'     # ayar kaydedildi
            self.assertTrue(ck.baglanti_iste()[1].startswith('https://yeni.tailnet.ts.net/#t='))

    def test_ayardan_kapatilinca_acik_sunucu_durur(self):
        """3 Kas: eskiden kapatmak yalnız YENİ /canli'yi reddediyordu, açık
        bağlantı Ultron kapanana dek çalışıyordu."""
        ayar = {'canli_konus_adres': 'https://pc.tailnet.ts.net'}
        ck.hazirla(SahteMotor(), lambda: ayar)
        with patch.object(ck, 'VARSAYILAN_PORT', 0):
            ck.baglanti_iste()
            self.assertFalse(ck.ayar_degisti(dict(ayar)))           # değişiklik yok → açık kalır
            self.assertIsNotNone(ck._SUNUCU)
            self.assertTrue(ck.ayar_degisti(dict(ayar, canli_konus_acik=False)))
            self.assertIsNone(ck._SUNUCU)

    def test_port_degisince_sunucu_durur(self):
        ayar = {'canli_konus_adres': 'https://pc.tailnet.ts.net'}
        ck.hazirla(SahteMotor(), lambda: ayar)
        with patch.object(ck, 'VARSAYILAN_PORT', 0):
            ck.baglanti_iste()
            self.assertTrue(ck.ayar_degisti(dict(ayar, canli_konus_port=8999)))
            self.assertIsNone(ck._SUNUCU)

    def test_sunucu_yoksa_ayar_degisti_bir_sey_yapmaz(self):
        self.assertFalse(ck.ayar_degisti({'canli_konus_acik': False}))
        self.assertFalse(ck.ayar_degisti(None))

    def test_tailscale_adresi_kendi_dns_adindan(self):
        cikti = SimpleNamespace(stdout=json.dumps({'Self': {'DNSName': 'pc.tail1234.ts.net.'},
                                                   'Peer': {'x': {'DNSName': 'telefon.ts.net.'}}}))
        with patch.object(ck.shutil, 'which', return_value='tailscale'):
            self.assertEqual(ck.tailscale_adresi(lambda *a, **k: cikti), 'https://pc.tail1234.ts.net')
        with patch.object(ck.shutil, 'which', return_value=None), \
                patch.object(ck.os.path, 'exists', return_value=False):
            self.assertIsNone(ck.tailscale_adresi())


class TelegramKomutuTest(unittest.TestCase):

    def test_canli_komutu_dugmeyle_cevaplar(self):
        import sys
        from PyQt5 import QtWebEngineWidgets  # noqa: F401  — QApplication'dan ÖNCE
        from PyQt5.QtWidgets import QApplication
        QApplication.instance() or QApplication(sys.argv)
        from ui.tau_window import TelegramWorkerThread
        from features import telegram_bridge

        tg = MagicMock()
        tg.canli_konus_dugmesi = telegram_bridge.canli_konus_dugmesi
        w = TelegramWorkerThread(SimpleNamespace(config={'telegram_chat_id': '1'}))
        with patch.object(ck, 'baglanti_iste', return_value=("hazır", "https://pc/#t=abc")), \
                patch.object(TelegramWorkerThread, '_process_command') as isle:
            w._handle_text_command(tg, 'TOKEN', 1, "🎙️ Canlı Konuş")
        isle.assert_not_called()
        dugme = tg.send_message.call_args.kwargs['reply_markup']['inline_keyboard'][0][0]
        self.assertEqual(dugme['url'], "https://pc/#t=abc")


if __name__ == '__main__':
    unittest.main()
