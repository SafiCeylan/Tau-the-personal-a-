# -*- coding: utf-8 -*-
"""
TTS YEDEĞİ — edge-tts düşünce ses tamamen kaybolmasın.

NEDEN: 2 Kas'ta edge-tts 7.2.8 Microsoft'tan 403 almaya başladı; masaüstü
`seslendir` gTTS'e düştüğü için fark edilmedi, ama Canlı Konuş (`mp3_uret`) ve
Telegram sesli yanıtı (`sesli_yanit_dosyasi_uret`) yedeksizdi → telefonda ses
hiç çalmadı. Bu dosya iki yolun da gTTS'e düştüğünü sınar.

Ağa çıkmaz: edge_tts modülü ve gTTS taklit edilir.
"""
import os
import sys
import types
import unittest
from unittest.mock import patch

from features import speech


def _bozuk_edge():
    m = types.ModuleType('edge_tts')

    class Communicate:
        def __init__(self, *a, **k):
            raise RuntimeError('403, Invalid response status')

    m.Communicate = Communicate
    return m


def _calisan_edge(veri=b'edge-sesi'):
    m = types.ModuleType('edge_tts')

    class Communicate:
        def __init__(self, *a, **k):
            pass

        async def stream(self):
            yield {"type": "WordBoundary"}
            if veri:
                yield {"type": "audio", "data": veri}

    m.Communicate = Communicate
    return m


class Mp3UretYedekTest(unittest.TestCase):

    def test_edge_dusunce_gtts_sesi_doner(self):
        with patch.dict(sys.modules, {'edge_tts': _bozuk_edge()}), \
                patch.object(speech, '_gtts_mp3', return_value=b'yedek') as g:
            self.assertEqual(speech.mp3_uret('Merhaba.'), b'yedek')
        g.assert_called_once()

    def test_edge_bos_donerse_gtts(self):
        with patch.dict(sys.modules, {'edge_tts': _calisan_edge(b'')}), \
                patch.object(speech, '_gtts_mp3', return_value=b'yedek'):
            self.assertEqual(speech.mp3_uret('Merhaba.'), b'yedek')

    def test_edge_calisirsa_gtts_cagrilmaz(self):
        with patch.dict(sys.modules, {'edge_tts': _calisan_edge()}), \
                patch.object(speech, '_gtts_mp3') as g:
            self.assertEqual(speech.mp3_uret('Merhaba.'), b'edge-sesi')
        g.assert_not_called()

    def test_ikisi_de_duserse_none(self):
        with patch.dict(sys.modules, {'edge_tts': _bozuk_edge()}), \
                patch.object(speech, '_gtts_mp3', return_value=None):
            self.assertIsNone(speech.mp3_uret('Merhaba.'))

    def test_bos_metin_ses_uretmez(self):
        with patch.object(speech, '_gtts_mp3') as g:
            self.assertIsNone(speech.mp3_uret('   '))
        g.assert_not_called()


class SesliYanitYedekTest(unittest.TestCase):

    def test_edge_dusunce_gtts_dosyasi_doner(self):
        with patch.dict(sys.modules, {'edge_tts': _bozuk_edge()}), \
                patch.object(speech, '_gtts_mp3', return_value=b'yedek'):
            yol = speech.sesli_yanit_dosyasi_uret('Merhaba.')
        self.assertIsNotNone(yol)
        try:
            self.assertTrue(os.path.exists(yol))
            if yol.endswith('.mp3'):  # sahte bayt OGG'ye çevrilemez → mp3 kalır
                with open(yol, 'rb') as f:
                    self.assertEqual(f.read(), b'yedek')
        finally:
            os.remove(yol)

    def test_ikisi_de_duserse_none_ve_dosya_kalmaz(self):
        once = set(os.listdir(speech.tempfile.gettempdir()))
        with patch.dict(sys.modules, {'edge_tts': _bozuk_edge()}), \
                patch.object(speech, '_gtts_mp3', return_value=None):
            self.assertIsNone(speech.sesli_yanit_dosyasi_uret('Merhaba.'))
        yeni = set(os.listdir(speech.tempfile.gettempdir())) - once
        self.assertFalse([a for a in yeni if a.startswith('ultron_sesli_yanit_')])


if __name__ == '__main__':
    unittest.main()
