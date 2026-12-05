# -*- coding: utf-8 -*-
"""
📬 SABAH BRİFİNGİ — GELEN KUTUSU BÖLÜMÜ.

Ağa çıkmaz: IMAP sunucusu sahte nesneyle değiştirilir. Kilitlenen kurallar:
  • mailler OKUNDU işaretlenmez (readonly + BODY.PEEK),
  • gövde çekilmez, yalnız başlık,
  • doğrulama kodu / şifre taşıyan konu maskelenir,
  • "mail yok" ≠ "okunamadı"; kimlik yoksa bölüm hiç görünmez,
  • brifingin kendisi bölümü taşır (fonksiyon değil, YOL test edilir).
"""
import imaplib
import unittest
from unittest.mock import patch

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir
from features import inbox_summary as ib
from features import briefing


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


AYAR = {'kullanici': 'ben@gmail.com', 'sifre': 'abcd', 'acik': True,
        'gun': 1, 'adet': 2}


def _baslik(gonderen, konu, tarih='Sat, 05 Dec 2026 07:15:00 +0300'):
    return (f"From: {gonderen}\r\nSubject: {konu}\r\nDate: {tarih}\r\n\r\n"
            ).encode('utf-8')


class SahteImap:
    def __init__(self, mailler, gmail=True):
        self.mailler = mailler            # {b'1': bytes, ...}
        self.capabilities = ('IMAP4REV1', 'X-GM-EXT-1') if gmail else ('IMAP4REV1',)
        self.select_args = None
        self.fetch_parcalari = []
        self.arama = None
        self.cikti = False

    def select(self, kutu, readonly=False):
        self.select_args = (kutu, readonly)
        return 'OK', [b'3']

    def search(self, charset, *kriter):
        self.arama = kriter
        return 'OK', [b' '.join(sorted(self.mailler))]

    def fetch(self, kimlik, parca):
        self.fetch_parcalari.append(parca)
        return 'OK', [(b'1 (BODY[HEADER] {10}', self.mailler[kimlik]), b')']

    def logout(self):
        self.cikti = True


class GelenKutusuBolumuTest(unittest.TestCase):

    def _calistir(self, sunucu, ayar=AYAR):
        with patch.object(ib, '_ayarlar', lambda: dict(ayar)), \
             patch.object(ib, '_imap_baglan', lambda u, s: sunucu):
            return ib.gelen_kutusu_bolumu()

    def test_mailler_okundu_isaretlenmez(self):
        s = SahteImap({b'1': _baslik('Ali <a@x.com>', 'Toplantı')})
        self._calistir(s)
        self.assertEqual(s.select_args, ('INBOX', True), 'klasör yazılabilir açıldı')
        self.assertTrue(s.fetch_parcalari)
        for p in s.fetch_parcalari:
            self.assertIn('BODY.PEEK', p, 'PEEK yok → mail okundu işaretlenir')
            self.assertIn('HEADER.FIELDS', p, 'gövde de çekiliyor')
        self.assertTrue(s.cikti, 'bağlantı kapatılmadı')

    def test_gmail_onemli_ve_okunmamis_arar(self):
        s = SahteImap({b'1': _baslik('a@x.com', 'x')})
        self._calistir(s)
        self.assertEqual(s.arama[0], 'X-GM-RAW')
        self.assertIn('is:unread', s.arama[1])
        self.assertIn('is:important', s.arama[1])
        self.assertIn('newer_than:1d', s.arama[1])

    def test_gmail_disi_sunucuda_yalniz_okunmamis(self):
        s = SahteImap({b'1': _baslik('a@x.com', 'x')}, gmail=False)
        metin = self._calistir(s)
        self.assertEqual(s.arama[0], 'UNSEEN')
        self.assertNotIn('önemli', metin)

    def test_en_yeni_once_ve_kalan_sayisi(self):
        s = SahteImap({
            b'1': _baslik('Eski <e@x.com>', 'eski konu'),
            b'2': _baslik('Orta <o@x.com>', 'orta konu'),
            b'3': _baslik('=?utf-8?q?=C3=96zge?= <oz@x.com>', '=?utf-8?q?G=C3=BCnayd=C4=B1n?='),
        })
        metin = self._calistir(s)
        self.assertIn('3 okunmamış önemli', metin)
        self.assertIn('Özge: Günaydın', metin, 'MIME başlığı çözülmedi')
        self.assertLess(metin.index('Özge'), metin.index('Orta'), 'en yeni önce değil')
        self.assertNotIn('Eski', metin, 'adet sınırı aşıldı')
        self.assertIn('1 tane daha', metin)

    def test_hic_mail_yoksa_kutlama_okunamadi_degil(self):
        metin = self._calistir(SahteImap({}))
        self.assertIn('mail yok', metin)
        self.assertNotIn('okunamadı', metin)

    def test_kimlik_yoksa_bolum_hic_gorunmez(self):
        cagri = []
        with patch.object(ib, '_ayarlar', lambda: dict(AYAR, sifre='')), \
             patch.object(ib, '_imap_baglan', lambda u, s: cagri.append(1)):
            self.assertIsNone(ib.gelen_kutusu_bolumu())
        self.assertEqual(cagri, [], 'kimlik yokken bağlanmaya çalıştı')

    def test_kapaliysa_bolum_hic_gorunmez(self):
        with patch.object(ib, '_ayarlar', lambda: dict(AYAR, acik=False)):
            self.assertIsNone(ib.gelen_kutusu_bolumu())

    def test_giris_reddi_anlasilir_mesaj(self):
        def red(u, s):
            raise imaplib.IMAP4.error('AUTHENTICATIONFAILED')
        with patch.object(ib, '_ayarlar', lambda: dict(AYAR)), \
             patch.object(ib, '_imap_baglan', red):
            metin = ib.gelen_kutusu_bolumu()
        self.assertIn('okunamadı', metin)
        self.assertIn('uygulama şifresi', metin)

    def test_ag_hatasi_cokmez(self):
        def kopuk(u, s):
            raise OSError('ag yok')
        with patch.object(ib, '_ayarlar', lambda: dict(AYAR)), \
             patch.object(ib, '_imap_baglan', kopuk):
            metin = ib.gelen_kutusu_bolumu()
        self.assertIn('okunamadı (OSError)', metin)

    def test_markdown_bozan_karakter_temizlenir(self):
        s = SahteImap({b'1': _baslik('kod_ustasi <k@x.com>', '*acil* [rapor]_v2')})
        metin = self._calistir(s)
        satir = metin.splitlines()[1]
        for c in '*_[]`':
            self.assertNotIn(c, satir)


class KonuMaskelemeTest(unittest.TestCase):

    def test_dogrulama_kodu_maskelenir(self):
        self.assertNotIn('482913', ib.konuyu_maskele('Doğrulama kodunuz: 482913'))
        self.assertNotIn('7731', ib.konuyu_maskele('Your verification code is 7731'))

    def test_sifre_iceren_konu_gizlenir(self):
        self.assertIn('gizlendi', ib.konuyu_maskele('Yeni şifreniz hazır'))
        self.assertIn('gizlendi', ib.konuyu_maskele('Reset your password'))

    def test_masum_sayi_korunur(self):
        # Kod bağlamı yoksa sayı içeriktir (sipariş no, tutar, yıl).
        self.assertEqual(ib.konuyu_maskele('2026 bütçe toplantısı'), '2026 bütçe toplantısı')
        self.assertEqual(ib.konuyu_maskele('Sipariş 123456 kargoda'), 'Sipariş 123456 kargoda')


class BrifingYoluTest(unittest.TestCase):
    """Fonksiyonun çalışması ≠ brifingin onu göstermesi (12 Ağu dersi)."""

    def setUp(self):
        briefing.onbellegi_temizle()

    def test_brifing_gelen_kutusunu_tasir(self):
        s = SahteImap({b'1': _baslik('Hoca <h@x.com>', 'Staj raporu')})
        with patch.object(ib, '_ayarlar', lambda: dict(AYAR)), \
             patch.object(ib, '_imap_baglan', lambda u, p: s), \
             patch.object(briefing, '_doviz_ham', return_value='💵 d'), \
             patch.object(briefing, '_hava_ozet_veri_ham', return_value=None):
            metin = briefing.sabah_brifingi_olustur(None)
        self.assertIn('📬', metin)
        self.assertIn('Hoca: Staj raporu', metin)

    def test_kimlik_yoksa_brifingde_iz_yok(self):
        # Zırh varsayılanı: kimlik yok.
        with patch.object(briefing, '_doviz_ham', return_value='💵 d'), \
             patch.object(briefing, '_hava_ozet_veri_ham', return_value=None):
            metin = briefing.sabah_brifingi_olustur(None)
        self.assertNotIn('📬', metin)
        self.assertNotIn('Gelen kutusu', metin)


if __name__ == '__main__':
    unittest.main()
