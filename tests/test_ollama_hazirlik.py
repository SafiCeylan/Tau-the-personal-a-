# -*- coding: utf-8 -*-
"""
OLLAMA HAZIRLIK VE DAYANIKLILIK KİLİTLERİ (2 Kas 2026).

ÖLÇÜLEN (qwen3:4b-instruct, RTX 3050 4 GB): soğuk ilk cevap 26,8 sn, sıcak
~1 sn. Telegram arşivinde 54 tur Ollama zaman aşımı / bağlantı hatasıyla
bitti ve ham hata metni ("HTTPConnectionPool... Read timed out") kullanıcıya
CEVAP olarak gitti. Bu dosya:
  • Ultron açıkken modelin hazır tutulmasını (keep_alive=-1),
  • kapalı sunucunun başlatılıp tek kez yeniden denenmesini,
  • zaman aşımının TEKRARLANMAMASINI,
  • hata metninin cevap sayılmamasını ve niyet önbelleğine yazılmamasını,
  • Telegram'da "yazıyor…" durumunu kilitler.

Ağa çıkmaz, süreç başlatmaz: `requests` ve `subprocess` taklit edilir.
"""
import threading
import unittest
from unittest.mock import MagicMock, patch

from features import llm_gateway, llm_intent, ollama, telegram_bridge


def _cevap(govde=None, kod=200):
    c = MagicMock()
    c.status_code = kod
    c.json.return_value = govde if govde is not None else {'response': 'tamam'}
    if kod >= 400:
        c.raise_for_status.side_effect = ollama.requests.exceptions.HTTPError(str(kod))
    return c


BAGLANTI_YOK = ollama.requests.exceptions.ConnectionError('HTTPConnectionPool(host=...)')
ZAMAN_ASIMI = ollama.requests.exceptions.ReadTimeout('Read timed out. (read timeout=60)')


class HazirTutmaTest(unittest.TestCase):

    def test_varsayilan_suresiz_tutar(self):
        self.assertEqual(ollama.keep_alive_sec({}), -1)
        self.assertEqual(ollama.keep_alive_sec(None), -1)

    def test_eski_config_degeri_hazir_tutmayi_EZMEZ(self):
        """config.example.json yıllardır "ollama_keep_alive": "30m" taşıyor —
        bu satır yüzünden yeni davranış sessizce devre dışı kalmamalı."""
        self.assertEqual(ollama.keep_alive_sec({'ollama_keep_alive': '30m'}), -1)

    def test_kapatilinca_eski_davranis(self):
        cfg = {'ollama_hazir_tut': False, 'ollama_keep_alive': '10m'}
        self.assertEqual(ollama.keep_alive_sec(cfg), '10m')
        self.assertEqual(ollama.keep_alive_sec({'ollama_hazir_tut': False}),
                         ollama.VARSAYILAN_KEEP_ALIVE)

    def test_sohbet_cagrisi_hazir_tutma_degerini_gonderir(self):
        with patch.object(ollama.requests, 'post', return_value=_cevap()) as post:
            llm_gateway.llm_uret('ollama', 'selam', {'ollama_keep_alive': '30m'})
        self.assertEqual(post.call_args.kwargs['json']['keep_alive'], -1)

    def test_niyet_cagrisi_hazir_tutma_degerini_gonderir(self):
        llm_intent.onbellegi_temizle()
        with patch.object(ollama.requests, 'post',
                          return_value=_cevap({'response': '{"intent":"UNKNOWN"}'})) as post:
            llm_intent.llm_intent_coz('bir şey yap', {'ollama_model': 'm'})
        self.assertEqual(post.call_args.kwargs['json']['keep_alive'], -1)
        llm_intent.onbellegi_temizle()


class YenidenDenemeTest(unittest.TestCase):

    def test_baglanti_yoksa_sunucu_baslatilip_bir_kez_daha_denenir(self):
        with patch.object(ollama.requests, 'post', side_effect=[BAGLANTI_YOK, _cevap()]) as post, \
                patch.object(ollama, 'sunucuyu_baslat', return_value=True) as baslat:
            cevap, _ = ollama.ollama_generate('selam')
        self.assertEqual(cevap, 'tamam')
        self.assertEqual(post.call_count, 2)
        baslat.assert_called_once()

    def test_sunucu_baslamazsa_tekrar_denenmez_ve_anlasilir_mesaj_doner(self):
        with patch.object(ollama.requests, 'post', side_effect=BAGLANTI_YOK) as post, \
                patch.object(ollama, 'sunucuyu_baslat', return_value=False):
            cevap, _ = ollama.ollama_generate('selam')
        self.assertEqual(post.call_count, 1)
        self.assertTrue(ollama.hata_mesaji_mi(cevap))
        self.assertNotIn('HTTPConnectionPool', cevap)

    def test_ikinci_deneme_de_duserse_iki_cagridan_fazla_olmaz(self):
        with patch.object(ollama.requests, 'post', side_effect=BAGLANTI_YOK) as post, \
                patch.object(ollama, 'sunucuyu_baslat', return_value=True):
            cevap, _ = ollama.ollama_generate('selam')
        self.assertEqual(post.call_count, 2)
        self.assertEqual(cevap, ollama.ULASILAMIYOR)

    def test_sunucu_hatasinda_bir_kez_daha_denenir(self):
        with patch.object(ollama.requests, 'post', side_effect=[_cevap(kod=500), _cevap()]) as post, \
                patch.object(ollama.time, 'sleep'):
            cevap, _ = ollama.ollama_generate('selam')
        self.assertEqual(cevap, 'tamam')
        self.assertEqual(post.call_count, 2)

    def test_zaman_asimi_TEKRARLANMAZ(self):
        """60 sn bekletmiş bir isteği yeniden göndermek kullanıcıyı 120 sn bekletir."""
        with patch.object(ollama.requests, 'post', side_effect=ZAMAN_ASIMI) as post, \
                patch.object(ollama, 'sunucuyu_baslat') as baslat:
            cevap, _ = ollama.ollama_generate('selam', timeout=60)
        self.assertEqual(post.call_count, 1)
        baslat.assert_not_called()
        self.assertTrue(ollama.hata_mesaji_mi(cevap))
        self.assertIn('60 saniyede', cevap)
        self.assertNotIn('read timeout', cevap)

    def test_planner_da_baglantida_yeniden_dener(self):
        with patch.object(ollama.requests, 'post',
                          side_effect=[BAGLANTI_YOK, _cevap({'response': '{"a": 1}'})]), \
                patch.object(ollama, 'sunucuyu_baslat', return_value=True):
            sozluk, hata = ollama.ollama_json('plan', {'type': 'object'})
        self.assertEqual(sozluk, {'a': 1})
        self.assertIsNone(hata)


class HataCevapSayilmazTest(unittest.TestCase):

    def test_llm_katmani_hata_metnini_uretilmis_saymaz(self):
        from core.context import UltronContext
        from core.layers.pipeline_layers import LLMCoreLayer
        ctx = UltronContext(raw_input='selam')
        ctx.intent = 'GENERAL_CONVERSATION'
        with patch.object(llm_gateway, 'ollama_generate', return_value=(ollama.ULASILAMIYOR, None)):
            ctx = LLMCoreLayer({'ai_provider': 'ollama'}).process(ctx, allow_llm=True)
        self.assertEqual(ctx.llm_response, ollama.ULASILAMIYOR)
        self.assertFalse(ctx.llm_generated)

    def test_gercek_cevap_uretilmis_sayilir(self):
        from core.context import UltronContext
        from core.layers.pipeline_layers import LLMCoreLayer
        ctx = UltronContext(raw_input='selam')
        ctx.intent = 'GENERAL_CONVERSATION'
        with patch.object(llm_gateway, 'ollama_generate', return_value=('Merhaba!', [])):
            ctx = LLMCoreLayer({'ai_provider': 'ollama'}).process(ctx, allow_llm=True)
        self.assertTrue(ctx.llm_generated)

    def test_niyet_onbellegine_hata_YAZILMAZ(self):
        """Ollama düştüğü anda sorulan cümle, Ollama geri gelince yine sorulabilmeli."""
        llm_intent.onbellegi_temizle()
        cfg = {'ollama_model': 'm'}
        with patch.object(ollama, 'ollama_generate',
                          side_effect=[(ollama.ULASILAMIYOR, None),
                                       ('{"intent":"PLAY_MUSIC","sarki":"x"}', [])]) as uret:
            self.assertIsNone(llm_intent.llm_intent_coz('şarkı koy', cfg))
            self.assertIsNotNone(llm_intent.llm_intent_coz('şarkı koy', cfg))
        self.assertEqual(uret.call_count, 2)
        llm_intent.onbellegi_temizle()


class SunucuBaslatmaTest(unittest.TestCase):

    def test_ayaktaysa_hicbir_sey_baslatilmaz(self):
        with patch.object(ollama, 'sunucu_ayakta_mi', return_value=True), \
                patch.object(ollama.subprocess, 'Popen') as popen:
            self.assertTrue(ollama.sunucuyu_baslat())
        popen.assert_not_called()

    def test_uzak_sunucu_baslatilmaya_calisilmaz(self):
        with patch.object(ollama, 'sunucu_ayakta_mi', return_value=False), \
                patch.object(ollama.subprocess, 'Popen') as popen:
            self.assertFalse(ollama.sunucuyu_baslat('http://192.168.1.20:11434'))
        popen.assert_not_called()

    def test_kapaliysa_pencere_acmadan_serve_baslatilir(self):
        durumlar = iter([False, False, True])
        with patch.object(ollama, 'sunucu_ayakta_mi', side_effect=lambda *a, **k: next(durumlar)), \
                patch.object(ollama, '_ollama_exe', return_value=r'C:\x\ollama.exe'), \
                patch.object(ollama.subprocess, 'Popen') as popen:
            self.assertTrue(ollama.sunucuyu_baslat(bekle=5))
        self.assertEqual(popen.call_args.args[0], [r'C:\x\ollama.exe', 'serve'])
        pencere_yok = getattr(ollama.subprocess, 'CREATE_NO_WINDOW', 0)
        self.assertEqual(popen.call_args.kwargs['creationflags'] & pencere_yok, pencere_yok)

    def test_exe_yoksa_false(self):
        with patch.object(ollama, 'sunucu_ayakta_mi', return_value=False), \
                patch.object(ollama, '_ollama_exe', return_value=None), \
                patch.object(ollama.subprocess, 'Popen') as popen:
            self.assertFalse(ollama.sunucuyu_baslat())
        popen.assert_not_called()


class IsitmaBirakmaTest(unittest.TestCase):

    def test_isitma_tek_token_uretir_ve_suresiz_tutar(self):
        with patch.object(ollama, 'sunucuyu_baslat', return_value=True), \
                patch.object(ollama.requests, 'post', return_value=_cevap()) as post:
            ok, mesaj = ollama.modeli_isit({'ollama_model': 'qwen3:4b-instruct'})
        self.assertTrue(ok, mesaj)
        govde = post.call_args.kwargs['json']
        self.assertEqual(govde['options']['num_predict'], 1)
        self.assertEqual(govde['keep_alive'], -1)
        self.assertEqual(govde['model'], 'qwen3:4b-instruct')

    def test_sunucu_yoksa_anlasilir_hata(self):
        with patch.object(ollama, 'sunucuyu_baslat', return_value=False), \
                patch.object(ollama.requests, 'post') as post:
            ok, mesaj = ollama.modeli_isit({})
        self.assertFalse(ok)
        self.assertTrue(ollama.hata_mesaji_mi(mesaj))
        post.assert_not_called()

    def test_baska_saglayicida_isitma_yok(self):
        with patch.object(ollama, 'sunucuyu_baslat') as baslat:
            ok, _ = ollama.modeli_isit({'ai_provider': 'gemini'})
        self.assertTrue(ok)
        baslat.assert_not_called()

    def test_birakma_keep_alive_sifir_gonderir(self):
        with patch.object(ollama.requests, 'post', return_value=_cevap()) as post:
            ollama.modeli_birak({'ollama_model': 'm'})
        self.assertEqual(post.call_args.kwargs['json']['keep_alive'], 0)
        self.assertLessEqual(post.call_args.kwargs['timeout'], 2)

    def test_birakma_hatasi_cikisi_bozmaz(self):
        with patch.object(ollama.requests, 'post', side_effect=BAGLANTI_YOK):
            ollama.modeli_birak({})  # istisna yükselmemeli

    def test_hazir_tutma_kapaliysa_birakilmaz(self):
        """Kullanıcı eski süreli davranışı seçtiyse model kendi süresiyle yaşasın."""
        with patch.object(ollama.requests, 'post') as post:
            ollama.modeli_birak({'ollama_hazir_tut': False})
        post.assert_not_called()


class TelegramMesgulTest(unittest.TestCase):

    def test_sohbet_eylemi_gonderilir(self):
        with patch.object(telegram_bridge, 'api_call', return_value=True) as api:
            self.assertTrue(telegram_bridge.send_chat_action('T', 42, 'record_voice'))
        self.assertEqual(api.call_args.args[1], 'sendChatAction')
        self.assertEqual(api.call_args.kwargs['action'], 'record_voice')
        self.assertEqual(api.call_args.kwargs['chat_id'], 42)

    def test_mesgul_is_bitince_durur(self):
        from ui import tau_window as tw
        tg = MagicMock()
        ilk = threading.Event()
        tg.send_chat_action.side_effect = lambda *a: ilk.set()
        isci = tw.TelegramWorkerThread.__new__(tw.TelegramWorkerThread)
        with isci._mesgul(tg, 'T', 42):
            self.assertTrue(ilk.wait(2), '"yazıyor…" hiç gönderilmedi')
        sayi = tg.send_chat_action.call_count
        threading.Event().wait(0.2)
        self.assertEqual(tg.send_chat_action.call_count, sayi, 'iş bitince durmadı')
        tg.send_chat_action.assert_called_with('T', 42, 'typing')


if __name__ == '__main__':
    unittest.main()
