# -*- coding: utf-8 -*-
"""
Google Takvim (iki yönlü) testleri — features/google_calendar.py + takvim köprüsü.

EN KRİTİK TESTLER — hepsi "sessizce yanlış" bir davranışı kilitler:

  • `test_google_hatasinda_yerele_yazar_ve_soyler` — Google'a yazılamadığında
    "eklendi" deyip susmak: kullanıcı telefonunda arar, bulamaz.
  • `test_google_silme_reddedilirse_yerel_satir_kalir` — Google reddettiği hâlde
    yerelden silmek, sonraki senkronda geri gelen bir "sildim" yalanıdır.
  • `test_senkron_hatasi_eski_satirlari_silmez` — ağ kopunca brifing boşalmamalı.
  • `test_google_bagliyken_google_ics_atlanir` — aynı takvim iki kez gelirse
    brifingde her toplantı çift görünür.
  • `test_saat_dilimi_ofseti_gonderilir` / `test_utc_yerel_saate_cevrilir` —
    ofsetsiz saat Google'da 3 saat kayar.
  • `test_state_tutmazsa_token_alinmaz` — başka sayfanın gönderdiği kod kabul edilmez.

İZOLASYON: ağ yok (sahte requests), token/istemci dosyaları geçici dizinde.
"""

import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
import urllib.request
from datetime import datetime, timedelta, timezone
from unittest import mock
from urllib.parse import urlparse, parse_qs

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir

from features import calendar_tools as tk
from features import google_calendar as gc


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


SIMDI = datetime(2026, 8, 5, 10, 0, 0)   # Çarşamba


class _Cevap:
    def __init__(self, durum=200, veri=None):
        self.status_code = durum
        self._veri = veri if veri is not None else {}
        self.content = b'' if durum == 204 else json.dumps(self._veri).encode()

    def json(self):
        return self._veri

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class SahteGoogle:
    """Kayıt tutan sahte `requests`. Yanıtlar `yanitlar` sözlüğünden gelir."""

    class RequestException(Exception):
        pass

    def __init__(self):
        self.cagrilar = []
        self.olaylar = {}
        self.sayac = 0
        self.liste_sayfalari = None
        self.hata = None   # (yontem, durum) → o yöntem bu kodla döner
        self.token_durum = 200

    def post(self, url, data=None, timeout=None, **_):
        self.cagrilar.append(('POST', url, data))
        if url == gc.TOKEN_ADRESI:
            if self.token_durum != 200:
                return _Cevap(self.token_durum, {'error': 'invalid_grant'})
            veri = {'access_token': 'erisim-yeni', 'expires_in': 3600}
            if data.get('grant_type') == 'authorization_code':
                veri['refresh_token'] = 'yenileme-1'
            return _Cevap(200, veri)
        return _Cevap(200, {})

    def request(self, yontem, url, headers=None, json=None, params=None, timeout=None):
        self.cagrilar.append((yontem, url, json if json is not None else params))
        if self.hata and self.hata[0] == yontem:
            if self.hata[1] == 'ag':
                raise self.RequestException('baglanti yok')
            return _Cevap(self.hata[1], {})
        if yontem == 'POST':
            self.sayac += 1
            oid = f'g{self.sayac}'
            self.olaylar[oid] = json
            return _Cevap(200, {'id': oid, 'htmlLink': f'https://cal/{oid}'})
        if yontem == 'DELETE':
            return _Cevap(204)
        if yontem == 'GET':
            if self.liste_sayfalari:
                return _Cevap(200, self.liste_sayfalari.pop(0))
            return _Cevap(200, {'items': []})
        return _Cevap(400)


class GoogleTemeli(unittest.TestCase):
    """Geçici dizinde istemci + token dosyası, sahte Google, bellek içi DB."""

    bagli = True

    def setUp(self):
        self.dizin = tempfile.mkdtemp(prefix='ultron_gtest_')
        self.istemci = os.path.join(self.dizin, 'client.json')
        self.token = os.path.join(self.dizin, 'token.json')
        with open(self.istemci, 'w', encoding='utf-8') as f:
            json.dump({'installed': {'client_id': 'kimlik', 'client_secret': 'sir'}}, f)
        if self.bagli:
            with open(self.token, 'w', encoding='utf-8') as f:
                json.dump({'refresh_token': 'yenileme-0', 'access_token': 'erisim-0',
                           'bitis': time.time() + 3000}, f)
        self.google = SahteGoogle()
        self.yamalar = [
            mock.patch.object(gc, '_istemci_yolu', lambda: self.istemci),
            mock.patch.object(gc, '_token_yolu', lambda: self.token),
            mock.patch.object(gc, 'requests', self.google),
            mock.patch.object(gc, '_config', return_value={}),
            mock.patch.object(tk, '_config', return_value={}),
            mock.patch.object(tk, '_son_google_senkron', None),
        ]
        for y in self.yamalar:
            y.start()

        self.conn = sqlite3.connect(':memory:')
        self.cursor = self.conn.cursor()
        self.cursor.execute("""
            CREATE TABLE hatirlatmalar (
                id INTEGER PRIMARY KEY AUTOINCREMENT, metin TEXT NOT NULL,
                hedef_tarih TIMESTAMP, olusturma_tarihi TIMESTAMP,
                durum TEXT DEFAULT 'bekliyor')
        """)
        tk.tabloyu_hazirla(self.cursor, self.conn)

    def tearDown(self):
        for y in reversed(self.yamalar):
            y.stop()
        self.conn.close()
        shutil.rmtree(self.dizin, ignore_errors=True)

    def satirlar(self):
        self.cursor.execute("SELECT baslik, baslangic, kaynak, dis_uid FROM takvim_etkinlikleri")
        return self.cursor.fetchall()

    def api_cagrilari(self, yontem):
        return [c for c in self.google.cagrilar
                if c[0] == yontem and c[1].startswith(gc.API_KOKU)]


# ---------------------------------------------------------------------------
class BaglantiDurumu(GoogleTemeli):
    def test_bagli(self):
        self.assertTrue(gc.bagli_mi())

    def test_token_yoksa_bagli_degil(self):
        os.remove(self.token)
        self.assertFalse(gc.bagli_mi())
        self.assertTrue(gc.kurulum_var_mi())

    def test_gecerli_token_yenilenmez(self):
        self.assertEqual(gc._erisim_tokeni(), 'erisim-0')
        self.assertEqual(self.google.cagrilar, [])

    def test_suresi_dolan_token_yenilenir_ve_yazilir(self):
        with open(self.token, 'w') as f:
            json.dump({'refresh_token': 'yenileme-0', 'access_token': 'eski', 'bitis': 0}, f)
        self.assertEqual(gc._erisim_tokeni(), 'erisim-yeni')
        with open(self.token) as f:
            self.assertEqual(json.load(f)['access_token'], 'erisim-yeni')

    def test_iptal_edilmis_token_turkce_hata(self):
        with open(self.token, 'w') as f:
            json.dump({'refresh_token': 'yenileme-0', 'bitis': 0}, f)
        self.google.token_durum = 400
        with self.assertRaises(gc.GoogleTakvimHatasi) as h:
            gc._erisim_tokeni()
        self.assertIn('google takvimi bağla', str(h.exception))

    def test_baglantiyi_kes_tokeni_siler(self):
        gc.baglantiyi_kes()
        self.assertFalse(os.path.exists(self.token))
        self.assertFalse(gc.bagli_mi())


# ---------------------------------------------------------------------------
class ZamanDonusumu(GoogleTemeli):
    def test_saat_dilimi_ofseti_gonderilir(self):
        gc.etkinlik_olustur('Toplantı', datetime(2026, 8, 6, 15, 0))
        govde = self.api_cagrilari('POST')[0][2]
        bas = govde['start']['dateTime']
        self.assertRegex(bas, r'^2026-08-06T15:00:00[+-]\d{2}:\d{2}$')
        self.assertTrue(govde['end']['dateTime'].startswith('2026-08-06T16:00:00'))

    def test_tum_gun_bitisi_haric(self):
        gc.etkinlik_olustur('Doğum günü', datetime(2026, 8, 6), tum_gun=True)
        govde = self.api_cagrilari('POST')[0][2]
        self.assertEqual(govde['start'], {'date': '2026-08-06'})
        self.assertEqual(govde['end'], {'date': '2026-08-07'})

    def test_utc_yerel_saate_cevrilir(self):
        utc = datetime(2026, 8, 6, 12, 0, tzinfo=timezone.utc)
        beklenen = utc.astimezone().replace(tzinfo=None)
        self.assertEqual(gc._yerel_saf('2026-08-06T12:00:00Z'), beklenen)
        self.assertEqual(gc._yerel_saf('2026-08-06T15:00:00+03:00'),
                         datetime(2026, 8, 6, 15, 0, tzinfo=timezone(timedelta(hours=3)))
                         .astimezone().replace(tzinfo=None))

    def test_listeleme_iptal_edileni_atlar_ve_sayfalar(self):
        self.google.liste_sayfalari = [
            {'items': [
                {'id': 'a', 'summary': 'Sunum', 'start': {'dateTime': '2026-08-06T10:00:00Z'},
                 'end': {'dateTime': '2026-08-06T11:00:00Z'}},
                {'id': 'b', 'status': 'cancelled'},
            ], 'nextPageToken': 'p2'},
            {'items': [{'id': 'c', 'start': {'date': '2026-08-07'},
                        'end': {'date': '2026-08-08'}}]},
        ]
        sonuc = gc.etkinlikleri_listele(SIMDI, SIMDI + timedelta(days=5))
        self.assertEqual([e['uid'] for e in sonuc], ['a', 'c'])
        self.assertTrue(sonuc[1]['tum_gun'])
        self.assertEqual(sonuc[1]['baslik'], '(başlıksız)')
        self.assertEqual(self.api_cagrilari('GET')[1][2]['pageToken'], 'p2')


# ---------------------------------------------------------------------------
class TakvimKoprusu(GoogleTemeli):
    def ekle(self, cumle):
        return tk.takvim_komutu_algila(cumle, self.cursor, self.conn, now=SIMDI)

    def test_ekleme_google_a_gider(self):
        islendi, cevap = self.ekle("yarın 3'te toplantı ekle")
        self.assertTrue(islendi)
        self.assertIn("Google Takvim'e eklendi", cevap)
        govde = self.api_cagrilari('POST')[0][2]
        self.assertEqual(govde['summary'].lower(), 'toplantı')
        self.assertTrue(govde['start']['dateTime'].startswith('2026-08-06T15:00'))
        self.assertEqual(self.satirlar(),
                         [('toplantı', '2026-08-06 15:00:00', 'google', 'g1')])

    def test_google_hatasinda_yerele_yazar_ve_soyler(self):
        self.google.hata = ('POST', 'ag')
        islendi, cevap = self.ekle("yarın 15:00 toplantı ekle")
        self.assertTrue(islendi)
        self.assertIn("yalnız Ultron'da", cevap)
        self.assertIn("Google Takvim'e yazılamadı", cevap)
        self.assertEqual(self.satirlar()[0][2], 'yerel')

    def test_google_eklenen_hatirlatma_alir(self):
        with mock.patch.object(tk, 'datetime', wraps=datetime) as dt:
            dt.now.return_value = SIMDI
            self.ekle("yarın 15:00 toplantı ekle")
        self.cursor.execute("SELECT hedef_tarih FROM hatirlatmalar")
        self.assertEqual(self.cursor.fetchall(), [('2026-08-06 14:45:00',)])

    def test_google_silme(self):
        self.ekle("yarın 15:00 toplantı ekle")
        islendi, cevap = tk.takvim_komutu_algila("takvimden 1'i sil", self.cursor, self.conn)
        self.assertIn("Google Takvim'den silindi", cevap)
        self.assertTrue(self.api_cagrilari('DELETE')[0][1].endswith('/events/g1'))
        self.assertEqual(self.satirlar(), [])

    def test_google_silme_reddedilirse_yerel_satir_kalir(self):
        self.ekle("yarın 15:00 toplantı ekle")
        self.google.hata = ('DELETE', 403)
        _, cevap = tk.takvim_komutu_algila("takvimden 1'i sil", self.cursor, self.conn)
        self.assertIn('silinemedi', cevap)
        self.assertEqual(len(self.satirlar()), 1)

    def test_listeleme_google_dan_tazeler(self):
        yarin = (datetime.now() + timedelta(days=1)).replace(hour=9, minute=0, second=0,
                                                             microsecond=0)
        self.google.liste_sayfalari = [{'items': [
            {'id': 'x', 'summary': 'Diş randevusu',
             'start': {'dateTime': gc._rfc3339(yarin)},
             'end': {'dateTime': gc._rfc3339(yarin + timedelta(hours=1))}}]}]
        _, cevap = tk.takvim_komutu_algila("yarın ne var", self.cursor, self.conn)
        self.assertIn('Diş randevusu', cevap)

    def test_senkron_hatasi_eski_satirlari_silmez(self):
        self.ekle("yarın 15:00 toplantı ekle")
        self.google.hata = ('GET', 'ag')
        sayi, hatalar = tk.dis_takvimleri_senkronize(self.cursor, self.conn)
        self.assertEqual(sayi, 0)
        self.assertTrue(any('Google' in h for h in hatalar))
        self.assertEqual(len(self.satirlar()), 1)

    def test_tazeleme_hatasi_not_olarak_gorunur(self):
        self.google.hata = ('GET', 'ag')
        _, cevap = tk.takvim_komutu_algila("bugün ne var", self.cursor, self.conn)
        self.assertIn('tazelenemedi', cevap)

    def test_google_bagliyken_google_ics_atlanir(self):
        adres = 'https://calendar.google.com/calendar/ical/x/private-abc/basic.ics'
        self.cursor.execute("INSERT INTO takvim_etkinlikleri (baslik, baslangic, kaynak, dis_uid) "
                            "VALUES ('eski kopya', '2026-08-06 10:00:00', ?, 'u1')",
                            (tk._kaynak_adi(adres, 0),))
        self.conn.commit()
        with mock.patch.object(tk, 'ics_kaynaklari', return_value=[adres]), \
                mock.patch.object(tk, 'ics_senkronize') as ics:
            tk.dis_takvimleri_senkronize(self.cursor, self.conn)
        ics.assert_not_called()
        self.assertEqual(self.satirlar(), [])

    def test_brifing_google_etkinligini_gosterir(self):
        from features import briefing
        bugun = datetime.now().replace(hour=23, minute=30, second=0, microsecond=0)
        self.google.liste_sayfalari = [{'items': [
            {'id': 'y', 'summary': 'Proje sunumu',
             'start': {'dateTime': gc._rfc3339(bugun)},
             'end': {'dateTime': gc._rfc3339(bugun + timedelta(minutes=20))}}]}]
        metin = briefing._bugunku_etkinlikler(self.cursor)
        self.assertIn('Proje sunumu', metin)
        self.assertIn('23:30', metin)


class BagliDegilken(GoogleTemeli):
    bagli = False

    def test_ekleme_yerel_kalir_ve_ipucu_verir(self):
        _, cevap = tk.takvim_komutu_algila("yarın 15:00 toplantı ekle",
                                           self.cursor, self.conn, now=SIMDI)
        self.assertEqual(self.google.cagrilar, [])
        self.assertIn('google takvimi bağla', cevap)
        self.assertEqual(self.satirlar()[0][2], 'yerel')

    def test_kurulum_yoksa_rehber_verir(self):
        os.remove(self.istemci)
        _, cevap = tk.takvim_komutu_algila("google takvimi bağla", self.cursor, self.conn)
        self.assertIn('Masaüstü uygulaması', cevap)
        self.assertIn(self.istemci, cevap)

    def test_kurulum_yoksa_ekleme_ipucu_vermez(self):
        os.remove(self.istemci)
        _, cevap = tk.takvim_komutu_algila("yarın 15:00 toplantı ekle",
                                           self.cursor, self.conn, now=SIMDI)
        self.assertNotIn('google', cevap.lower())


# ---------------------------------------------------------------------------
class OAuthAkisi(GoogleTemeli):
    """Gerçek loopback sunucusu; 'tarayıcı' yönlendirme adresine istek atar."""
    bagli = False

    def _tarayici(self, durum_bozuk=False, hata=None):
        def ac(adres):
            q = parse_qs(urlparse(adres).query)
            self.yetki = q
            donus = q['redirect_uri'][0]
            state = 'baska' if durum_bozuk else q['state'][0]
            sorgu = f"error={hata}&state={state}" if hata else f"code=KOD&state={state}"

            def git():
                time.sleep(0.05)
                urllib.request.urlopen(f"{donus}/?{sorgu}", timeout=5).read()
            threading.Thread(target=git, daemon=True).start()
        return ac

    def test_baglan_tokeni_kaydeder(self):
        cevap = gc.baglan(tarayici_ac=self._tarayici(), bekleme_sn=5)
        self.assertIn('bağlandı', cevap)
        self.assertTrue(gc.bagli_mi())
        self.assertEqual(self.yetki['code_challenge_method'], ['S256'])
        self.assertEqual(self.yetki['access_type'], ['offline'])
        self.assertEqual(self.yetki['scope'], [gc.KAPSAM])
        takas = [c for c in self.google.cagrilar if c[0] == 'POST'][0][2]
        self.assertEqual(takas['code'], 'KOD')
        self.assertTrue(takas['code_verifier'])

    def test_state_tutmazsa_token_alinmaz(self):
        with self.assertRaises(gc.GoogleTakvimHatasi):
            gc.baglan(tarayici_ac=self._tarayici(durum_bozuk=True), bekleme_sn=5)
        self.assertFalse(gc.bagli_mi())
        self.assertEqual(self.google.cagrilar, [])

    def test_reddedilen_izin(self):
        with self.assertRaises(gc.GoogleTakvimHatasi) as h:
            gc.baglan(tarayici_ac=self._tarayici(hata='access_denied'), bekleme_sn=5)
        self.assertIn('access_denied', str(h.exception))

    def test_sure_dolarsa_hata(self):
        with self.assertRaises(gc.GoogleTakvimHatasi):
            gc.baglan(tarayici_ac=lambda _a: None, bekleme_sn=1)


class Zirh(unittest.TestCase):
    def test_zirh_gercek_tokeni_okumaz_ve_aga_cikmaz(self):
        self.assertNotIn('AppData', gc._token_yolu())
        self.assertFalse(gc.bagli_mi())
        with self.assertRaises(Exception):
            gc.requests.post(gc.TOKEN_ADRESI, data={})


if __name__ == '__main__':
    unittest.main()
