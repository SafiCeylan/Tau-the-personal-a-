# -*- coding: utf-8 -*-
"""
SOHBET MODU KİLİTLERİ — features/sohbet.py (2 Kas 2026).

Modelin cevap KALİTESİ burada ölçülmez (o iş scripts/sohbet_sinavi.py'nin,
gerçek Ollama ile). Burada mesajların doğru KURULDUĞU kilitlenir: sistem
kişiliği başta, geçmiş gerçek user/assistant turları olarak, bugünkü cümle
tek kez ve en sonda; emoji ve içi boş kalıp soru temizliği.

Ağa çıkmaz: `requests` taklit edilir.
"""
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

from features import llm_gateway, ollama, sohbet

SIMDI = datetime(2026, 11, 2, 23, 40)


def _tur(rol, metin):
    return {'role': rol, 'text': metin}


class MesajKurulumuTest(unittest.TestCase):

    def test_sistem_basta_cumle_sonda(self):
        m = sohbet.mesajlari_kur('canım sıkkın', simdi=SIMDI)
        self.assertEqual([x['role'] for x in m], ['system', 'user'])
        self.assertEqual(m[-1]['content'], 'canım sıkkın')
        self.assertIn("ULTRON", m[0]['content'])
        self.assertIn("Pazartesi 2 Kasım 2026, saat 23:40", m[0]['content'])

    def test_gecmis_gercek_turlar_olarak_gider(self):
        gecmis = [_tur('user', 'adım Mehmet'), _tur('assistant', 'Memnun oldum!')]
        m = sohbet.mesajlari_kur('adımı hatırlıyor musun?', gecmis, simdi=SIMDI)
        self.assertEqual([x['role'] for x in m], ['system', 'user', 'assistant', 'user'])
        self.assertEqual(m[1]['content'], 'adım Mehmet')

    def test_masaustu_gecmisindeki_bugunku_cumle_IKI_KEZ_gitmez(self):
        """Masaüstü cümleyi motor çağrılmadan önce geçmişe ekler."""
        gecmis = [_tur('user', 'selam'), _tur('assistant', 'Selam!'), _tur('user', 'nasılsın')]
        m = sohbet.mesajlari_kur('nasılsın', gecmis, simdi=SIMDI)
        self.assertEqual(sum(1 for x in m if x['content'] == 'nasılsın'), 1)
        self.assertEqual([x['role'] for x in m], ['system', 'user', 'assistant', 'user'])

    def test_ardisik_ayni_rol_birlesir(self):
        gecmis = [_tur('user', 'a'), _tur('assistant', 'b'), _tur('assistant', 'c'), _tur('user', 'd'),
                  _tur('assistant', 'e')]
        m = sohbet.mesajlari_kur('f', gecmis, simdi=SIMDI)
        roller = [x['role'] for x in m]
        for i in range(1, len(roller)):
            self.assertNotEqual(roller[i], roller[i - 1], roller)
        self.assertIn('b\nc', m[2]['content'])

    def test_gecmis_asistanla_baslamaz_ve_cevapsiz_kullanici_atilir(self):
        gecmis = [_tur('assistant', 'Günaydın!'), _tur('user', 'x'), _tur('assistant', 'y'),
                  _tur('user', 'cevapsız kalmış')]
        m = sohbet.mesajlari_kur('yeni', gecmis, simdi=SIMDI)
        self.assertEqual([x['role'] for x in m], ['system', 'user', 'assistant', 'user'])
        self.assertEqual(m[-1]['content'], 'yeni')

    def test_tur_sayisi_ve_uzunlugu_sinirli(self):
        gecmis = []
        for i in range(40):
            gecmis += [_tur('user', f'soru {i}'), _tur('assistant', 'x' * 5000)]
        m = sohbet.mesajlari_kur('son', gecmis, simdi=SIMDI)
        self.assertLessEqual(len(m), sohbet.AZAMI_TUR + 2)
        for x in m[1:]:
            self.assertLessEqual(len(x['content']), sohbet.AZAMI_TUR_KARAKTER + 2)

    def test_hafiza_ve_aliskanlik_sisteme_girer(self):
        m = sohbet.mesajlari_kur('selam', hafiza=['ad: Mehmet'], profil=['sabahları brifing ister'],
                                 gecmisten='[GEÇMİŞTEN] kedinin adı Pamuk', simdi=SIMDI)
        s = m[0]['content']
        self.assertIn('ad: Mehmet', s)
        self.assertIn('sabahları brifing ister', s)
        self.assertIn('kedinin adı Pamuk', s)

    def test_ek_baglam_bugunku_cumlenin_onune_gider_sisteme_degil(self):
        m = sohbet.mesajlari_kur('özetle', ek_baglam='[PANO İÇERİĞİ]: uzun metin', simdi=SIMDI)
        self.assertNotIn('PANO', m[0]['content'])
        self.assertTrue(m[-1]['content'].startswith('[PANO İÇERİĞİ]'))
        self.assertTrue(m[-1]['content'].endswith('Kullanıcı: özetle'))

    def test_sesli_turda_kisa_cevap_kurali_sistemin_sonunda(self):
        sesli = sohbet.mesajlari_kur('canım sıkkın', simdi=SIMDI, sesli=True)[0]['content']
        yazili = sohbet.mesajlari_kur('canım sıkkın', simdi=SIMDI)[0]['content']
        self.assertTrue(sesli.endswith(sohbet.SESLI_KURAL))
        self.assertIn('En fazla 2 kısa cümle', sesli)
        self.assertNotIn('SESLİ KONUŞUYORSUNUZ', yazili)

    def test_motor_sesli_kurali_yalniz_okunan_kanalda_ekler(self):
        """Canlı Konuş / masaüstü mikrofon: cevap okunur → kısa. Telegram sesli
        mesajında cevap yazılı da gider (kanal = chat_id) → kural YOK."""
        from core.context import UltronContext
        from core.layers.pipeline_layers import PromptGeneratorLayer

        def sistem(input_type, kanal):
            ctx = UltronContext(raw_input='canım sıkkın', input_type=input_type)
            ctx.normalized_input = 'canım sıkkın'
            ctx.intent = 'GENERAL_CONVERSATION'
            ctx.kanal = kanal
            return PromptGeneratorLayer({}).process(ctx).sohbet_mesajlari[0]['content']

        self.assertIn('SESLİ KONUŞUYORSUNUZ', sistem('voice', 'canli'))
        self.assertIn('SESLİ KONUŞUYORSUNUZ', sistem('voice', 'desktop'))
        self.assertNotIn('SESLİ KONUŞUYORSUNUZ', sistem('voice', '12345'))
        self.assertNotIn('SESLİ KONUŞUYORSUNUZ', sistem('text', 'canli'))
        self.assertNotIn('SESLİ KONUŞUYORSUNUZ', sistem('text', 'desktop'))

    def test_kisilik_kalip_soruyu_ORNEK_VERMEZ(self):
        """Kuralda örnek olarak yazınca model ifadeyi öğreniyor (2. sınav: 17/20)."""
        self.assertNotIn('Ne dersin', sohbet.KISILIK)


class TemizlikTest(unittest.TestCase):

    def test_emoji_silinir(self):
        self.assertEqual(sohbet.cevabi_temizle('Tabii, buradayım. 😊🌙'), 'Tabii, buradayım.')
        self.assertEqual(sohbet.cevabi_temizle('Koşu 🏃‍♂️ iyi gelir'), 'Koşu iyi gelir')

    def test_sondaki_kalip_soru_silinir(self):
        for son in ('\nNe dersin?', ' Ne dersin?', '\n\nSen ne dersin?', ' Başka bir şey var mı?'):
            with self.subTest(son=son):
                self.assertEqual(sohbet.cevabi_temizle('Bir kitap hediye edebilirsin.' + son),
                                 'Bir kitap hediye edebilirsin.')

    def test_virgulle_bagli_kalip_da_silinir_nokta_korunur(self):
        self.assertEqual(sohbet.cevabi_temizle('Kitap alabilirsin, ne dersin?'), 'Kitap alabilirsin')
        self.assertEqual(sohbet.cevabi_temizle('Buradayım. Ne dersin?'), 'Buradayım.')

    def test_konuya_ozel_soru_KALIR(self):
        metin = 'Tabii, buradayım. Seni en çok ne sıktı bugün?'
        self.assertEqual(sohbet.cevabi_temizle(metin), metin)

    def test_cevabin_kendisi_kalipsa_dokunulmaz(self):
        self.assertEqual(sohbet.cevabi_temizle('Ne dersin?'), 'Ne dersin?')

    def test_akis_parcasinda_bosluk_KORUNUR(self):
        self.assertEqual(sohbet.emoji_sil(' '), ' ')
        self.assertEqual(sohbet.emoji_sil(' iyi😊'), ' iyi')


class SaglayiciYoluTest(unittest.TestCase):

    def _cevap(self, metin='Merhaba!'):
        c = MagicMock()
        c.status_code = 200
        c.json.return_value = {'message': {'role': 'assistant', 'content': metin}}
        return c

    def test_mesajlar_varsa_chat_ucu_ve_mesajlar_gider(self):
        mesajlar = sohbet.mesajlari_kur('selam', simdi=SIMDI)
        with patch.object(ollama.requests, 'post', return_value=self._cevap()) as post:
            cevap, _ = llm_gateway.llm_uret('ollama', 'eski prompt', {}, mesajlar=mesajlar)
        self.assertEqual(cevap, 'Merhaba!')
        self.assertTrue(post.call_args.args[0].endswith('/api/chat'))
        self.assertEqual(post.call_args.kwargs['json']['messages'], mesajlar)
        self.assertEqual(post.call_args.kwargs['json']['keep_alive'], -1)

    def test_mesajsiz_eski_yol_bozulmaz(self):
        c = MagicMock()
        c.status_code = 200
        c.json.return_value = {'response': 'ok'}
        with patch.object(ollama.requests, 'post', return_value=c) as post:
            llm_gateway.llm_uret('ollama', 'eski prompt', {})
        self.assertTrue(post.call_args.args[0].endswith('/api/generate'))

    def test_chat_baglanti_hatasi_anlasilir_mesaj(self):
        with patch.object(ollama.requests, 'post',
                          side_effect=ollama.requests.exceptions.ConnectionError('x')), \
                patch.object(ollama, 'sunucuyu_baslat', return_value=False):
            cevap, _ = ollama.ollama_chat([{'role': 'user', 'content': 'a'}])
        self.assertEqual(cevap, ollama.ULASILAMIYOR)

    def test_motor_sohbet_mesajlarini_kurar_ve_cevabi_temizler(self):
        from core.context import UltronContext
        from core.layers.pipeline_layers import LLMCoreLayer, PromptGeneratorLayer
        ctx = UltronContext(raw_input='canım sıkkın')
        ctx.normalized_input = 'canım sıkkın'
        ctx.intent = 'GENERAL_CONVERSATION'
        ctx.recent_context = [_tur('user', 'selam'), _tur('assistant', 'Selam!')]
        ctx = PromptGeneratorLayer({}).process(ctx)
        self.assertEqual([x['role'] for x in ctx.sohbet_mesajlari],
                         ['system', 'user', 'assistant', 'user'])
        with patch.object(ollama.requests, 'post',
                          return_value=self._cevap('Buradayım. 😊\nNe dersin?')):
            ctx = LLMCoreLayer({'ai_provider': 'ollama'}).process(ctx, allow_llm=True)
        self.assertEqual(ctx.llm_response, 'Buradayım.')
        self.assertTrue(ctx.llm_generated)

    def test_hata_mesajinin_isareti_temizlenmez(self):
        from core.context import UltronContext
        from core.layers.pipeline_layers import LLMCoreLayer
        ctx = UltronContext(raw_input='selam')
        ctx.intent = 'GENERAL_CONVERSATION'
        ctx.sohbet_mesajlari = sohbet.mesajlari_kur('selam', simdi=SIMDI)
        with patch.object(llm_gateway, 'ollama_chat', return_value=(ollama.ULASILAMIYOR, None)):
            ctx = LLMCoreLayer({'ai_provider': 'ollama'}).process(ctx, allow_llm=True)
        self.assertTrue(ctx.llm_response.startswith('⚠️'))
        self.assertFalse(ctx.llm_generated)


if __name__ == '__main__':
    unittest.main()
