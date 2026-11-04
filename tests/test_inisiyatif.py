# -*- coding: utf-8 -*-
"""
İNİSİYATİF MOTORU KİLİTLERİ — features/inisiyatif.py (2 Kas 2026).

Kullanıcının koşulu: "kendi başına bir şeyler yapmak isteyebilsin ama benden
izin alması gereksin". En önemli kilit: hiçbir fonksiyon bir şey YÜRÜTMEZ;
teklif yalnız açık bir "evet" ile çağırana geri verilir. Diğerleri dırdır
freni: günlük sınır, aralık, sessiz saat, reddedilen geri gelmez.

Gerçek veri klasörüne dokunmaz: durum dosyası geçici klasöre yamalanır.
"""
import os
import shutil
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from features import inisiyatif as ini
from features import sohbet

GUNDUZ = datetime(2026, 11, 2, 14, 0)
GECE = datetime(2026, 11, 3, 0, 40)


def _etkinlik(simdi, dk, baslik="Sprint toplantısı", id_=7):
    return {'id': id_, 'baslik': baslik,
            'baslangic': (simdi + timedelta(minutes=dk)).strftime('%Y-%m-%d %H:%M:%S')}


SU_SORUSU = "Bir saat sonrasına su hatırlatması kurayım mı?"

ONERI = {'id': 'zamanlama:WEATHER:08', 'baslik': "Her gün 08:00'de \"hava durumu\" çalıştırayım mı?",
         'gerekce': 'Sabah saatlerinde hava durumu istemişsin (6 kez, %70)'}


class _Temel(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp()
        yol = os.path.join(self.klasor, 'inisiyatif.json')
        self._yama = patch.object(ini, '_dosya_yolu', return_value=yol)
        self._yama.start()
        ini._durumu_sifirla()

    def tearDown(self):
        self._yama.stop()
        ini._durumu_sifirla()
        shutil.rmtree(self.klasor, ignore_errors=True)

    def sor(self, simdi=GUNDUZ, bosta=10.0, **kw):
        kw.setdefault('etkinlikler', [])
        kw.setdefault('oneri', None)
        return ini.siradaki(simdi, bosta, **kw)

    def aralik_gecsin(self):
        veri = ini._durum_yukle()
        veri['son'] = time.time() - ini.ARALIK_SN - 1
        ini._durum_kaydet(veri)


class UretimTest(_Temel):

    def test_mola_teklifi_masaustune_gelir_ve_komutu_hatirlatma(self):
        t = self.sor(mola_gerekli=True)
        self.assertEqual(t['tur'], 'mola')
        self.assertEqual(t['kanal'], 'masaustu')
        self.assertIn('kurayım mı', t['metin'])
        self.assertEqual(t['komut'], '10 dakika sonra mola bitti hatırlat')

    def test_takvim_teklifi_on_dakika_once_mutlak_saat(self):
        t = self.sor(etkinlikler=[_etkinlik(GUNDUZ, 40)])
        self.assertEqual(t['tur'], 'takvim')
        self.assertEqual(t['komut'], "14:30'de Sprint toplantısı hatırlat")

    def test_takvim_cok_yakin_ya_da_uzaksa_sorulmaz(self):
        """15 dk'nın altını var olan 'yaklaşan etkinlik' bildirimi zaten söylüyor."""
        self.assertIsNone(self.sor(etkinlikler=[_etkinlik(GUNDUZ, 15)]))
        self.assertIsNone(self.sor(etkinlikler=[_etkinlik(GUNDUZ, 90)]))

    def test_takvim_basligindaki_zaman_kelimesi_saati_bozmaz(self):
        """'akşam yemeği' başlığı hatırlatma ayrıştırıcısına 09:50'yi 21:50 yaptırırdı."""
        sabah = datetime(2026, 11, 2, 9, 20)
        t = self.sor(sabah, etkinlikler=[_etkinlik(sabah, 40, "Akşam yemeği 2 kişi")])
        self.assertEqual(t['komut'], "09:50'de yemeği kişi hatırlat")
        from features.reminders import hatirlatma_algila
        with patch('features.reminders.datetime') as dt:
            dt.now.return_value = sabah
            dt.strptime = datetime.strptime
            sonuc = hatirlatma_algila(t['komut'])
        self.assertIn('09:50', str(sonuc))

    def test_gece_teklifi_yalniz_gece_yarisindan_sonra_ve_masada(self):
        t = self.sor(GECE)
        self.assertEqual(t['tur'], 'gece')
        self.assertEqual(t['kimlik'], 'gece:2026-11-02')   # akşamın günü
        ini._durumu_sifirla()
        self.assertIsNone(self.sor(GECE, bosta=None))         # ölçülemiyor → yok
        self.assertIsNone(self.sor(datetime(2026, 11, 2, 22, 0)))

    def test_aliskanlik_onerisi_gunduz(self):
        t = self.sor(oneri=ONERI)
        self.assertEqual(t['tur'], 'oneri')
        self.assertIsNone(t['komut'])
        self.assertEqual(t['oneri_id'], ONERI['id'])

    def test_oncelik_takvim_once(self):
        t = self.sor(mola_gerekli=True, oneri=ONERI, etkinlikler=[_etkinlik(GUNDUZ, 40)])
        self.assertEqual(t['tur'], 'takvim')


class KapiTest(_Temel):

    def test_soru_ustune_soru_yok(self):
        self.assertIsNotNone(self.sor(mola_gerekli=True))
        self.aralik_gecsin()
        self.assertIsNone(self.sor(oneri=ONERI))

    def test_iki_teklif_arasi_aralik(self):
        self.assertIsNotNone(self.sor(mola_gerekli=True))
        ini._durumu_sifirla()                                 # cevapsız düştü say
        self.assertIsNone(self.sor(oneri=ONERI))
        self.aralik_gecsin()
        self.assertIsNotNone(self.sor(oneri=ONERI))

    def test_takvim_araliga_takilmaz_ama_gunluk_sinira_takilir(self):
        self.assertIsNotNone(self.sor(mola_gerekli=True))
        ini._durumu_sifirla()
        self.assertIsNotNone(self.sor(etkinlikler=[_etkinlik(GUNDUZ, 40)]))
        ini._durumu_sifirla()
        veri = ini._durum_yukle()
        veri['sayi'] = ini.GUNLUK_AZAMI
        ini._durum_kaydet(veri)
        self.assertIsNone(self.sor(etkinlikler=[_etkinlik(GUNDUZ, 40, id_=8)]))

    def test_gunluk_sayac_ertesi_gun_sifirlanir(self):
        veri = ini._durum_yukle()
        veri.update(gun='2026-11-01', sayi=ini.GUNLUK_AZAMI, sorulan=['mola:x'])
        ini._durum_kaydet(veri)
        self.assertIsNotNone(self.sor(mola_gerekli=True))

    def test_ayni_teklif_ayni_gun_tekrar_sorulmaz(self):
        t = self.sor(etkinlikler=[_etkinlik(GUNDUZ, 40)])
        ini._durumu_sifirla()                                 # cevapsız düştü
        self.assertIsNone(self.sor(etkinlikler=[_etkinlik(GUNDUZ, 40)]))
        self.assertIsNotNone(t)

    def test_masada_degilse_telegram_yoksa_hic(self):
        t = self.sor(bosta=3600, oneri=ONERI, telegram_var=True)
        self.assertEqual(t['kanal'], 'telegram')
        ini._durumu_sifirla()
        self.aralik_gecsin()
        self.assertIsNone(self.sor(bosta=3600, oneri=dict(ONERI, id='b'), telegram_var=False))

    def test_sessiz_saatte_telefona_gitmez(self):
        gece = datetime(2026, 11, 2, 23, 30)
        self.assertIsNone(self.sor(gece, bosta=3600, telegram_var=True,
                                   etkinlikler=[_etkinlik(gece, 40)]))

    def test_mola_masada_degilken_telefona_gitmez(self):
        self.assertIsNone(self.sor(bosta=3600, telegram_var=True, mola_gerekli=True))


class CevapTest(_Temel):

    def test_kisa_cevaplar(self):
        for m in ('evet', 'Olur!', 'tamam kur', 'iyi olur', 'EVET LÜTFEN'):
            self.assertEqual(ini.cevap_coz(m), 'evet', m)
        for m in ('hayır', 'gerek yok', 'Yok, sağol', 'istemiyorum'):
            self.assertEqual(ini.cevap_coz(m), 'hayir', m)
        self.assertEqual(ini.cevap_coz('şimdi değil'), 'sonra')

    def test_cumle_onay_SAYILMAZ(self):
        for m in ('evet ama önce müziği aç', 'olur ama 20 dakika olsun', 'bugün hava nasıl', ''):
            self.assertIsNone(ini.cevap_coz(m), m)

    def test_kabul_teklifi_dondurur_YURUTMEZ(self):
        t = self.sor(mola_gerekli=True)
        with patch('features.reminders.hatirlatma_kaydet') as kaydet:
            alinan = ini.kabul('masaustu')
        kaydet.assert_not_called()
        self.assertEqual(alinan['komut'], t['komut'])
        self.assertIsNone(ini.bekleyen('masaustu'))
        self.assertEqual(ini.durum()['kabul'], 1)

    def test_eski_dugme_yeni_teklifi_onaylamaz(self):
        self.sor(mola_gerekli=True)
        self.assertIsNone(ini.kabul('masaustu', 'baskakimlik'))
        self.assertIsNotNone(ini.bekleyen('masaustu'))

    def test_baska_kanalin_teklifi_alinmaz(self):
        self.sor(mola_gerekli=True)
        self.assertIsNone(ini.kabul('telegram'))

    def test_suresi_dolan_teklif_duser(self):
        self.sor(mola_gerekli=True)
        with patch.object(ini.time, 'time', return_value=time.time() + ini.GECERLILIK_SN + 1):
            self.assertIsNone(ini.kabul('masaustu'))

    def test_reddedilen_bir_daha_gelmez_ve_tur_o_gun_susar(self):
        # reddet() gerçek saati yazar; "o gün" GUNDUZ'ün günü olmalı. Saat
        # sabitlenmeyince test 2 Kas'ta geçti, 4 Kas'ta kırıldı.
        class _SabitSaat(datetime):
            @classmethod
            def now(cls, tz=None):
                return GUNDUZ

        t = self.sor(etkinlikler=[_etkinlik(GUNDUZ, 40)])
        with patch.object(ini, 'datetime', _SabitSaat):
            ini.reddet('masaustu')
        veri = ini._durum_yukle()
        self.assertIn(t['kimlik'], veri['red'])
        self.aralik_gecsin()
        self.assertIsNone(self.sor(etkinlikler=[_etkinlik(GUNDUZ, 45, id_=9)]))
        # ...ama başka tür sorulabilir
        self.assertEqual(self.sor(mola_gerekli=True)['tur'], 'mola')

    def test_uc_ret_turu_yedi_gun_susturur(self):
        veri = ini._durum_yukle()
        veri['tur_red']['mola'] = [(GUNDUZ - timedelta(days=g)).strftime('%Y-%m-%d %H:%M')
                                   for g in (1, 2, 3)]
        ini._durum_kaydet(veri)
        self.assertIsNone(self.sor(mola_gerekli=True))
        self.assertIsNone(self.sor(GUNDUZ + timedelta(days=4), mola_gerekli=True))
        ini._durumu_sifirla()
        self.assertIsNotNone(self.sor(GUNDUZ + timedelta(days=5), mola_gerekli=True))

    def test_oneri_reddi_oneri_motoruna_da_yazilir(self):
        self.sor(oneri=ONERI)
        with patch('features.suggestions._karar_yaz') as yaz:
            ini.reddet('masaustu')
        yaz.assert_called_once_with(ONERI['id'], 'red')

    def test_sonra_ret_sayilmaz(self):
        t = self.sor(mola_gerekli=True)
        ini.ertele('masaustu')
        self.assertNotIn(t['kimlik'], ini._durum_yukle()['red'])
        self.assertIsNone(ini.bekleyen('masaustu'))


class SohbetTeklifiTest(_Temel):

    def test_etiket_ayiklanir_ve_gorunmez(self):
        ham = "Bir saat sonrasına su hatırlatması kurayım mı? [ÖNERİ: 1 saat sonra su iç hatırlat]"
        temiz, komut = sohbet.oneri_ayikla(ham)
        self.assertEqual(komut, '1 saat sonra su iç hatırlat')
        self.assertNotIn('ÖNERİ', sohbet.cevabi_temizle(ham))
        self.assertTrue(sohbet.cevabi_temizle(ham).endswith('kurayım mı?'))

    def test_kucuk_harf_ve_yarim_etiket_de_silinir(self):
        self.assertEqual(sohbet.oneri_ayikla("Tamam. [öneri: sabah 9'da ilaç hatırlat]")[1],
                         "sabah 9'da ilaç hatırlat")
        self.assertEqual(sohbet.cevabi_temizle("Kurayım mı? [ÖNERİ: yarın sab"), "Kurayım mı?")

    def test_etiketsiz_cevapta_komut_yok(self):
        self.assertIsNone(sohbet.oneri_ayikla("Tabii, buradayım.")[1])

    def test_akista_etiketin_basi_gorunmez(self):
        self.assertEqual(sohbet.akista_gizle("Kurayım mı? [ÖN"), "Kurayım mı?")
        self.assertEqual(sohbet.akista_gizle("Kurayım mı? [ÖNERİ: 1 sa"), "Kurayım mı?")
        self.assertEqual(sohbet.akista_gizle("Liste [1] tamam"), "Liste [1] tamam")

    def test_sohbet_teklifi_kapiya_takilmaz_ama_evet_ister(self):
        veri = ini._durum_yukle()
        veri['sayi'] = ini.GUNLUK_AZAMI
        ini._durum_kaydet(veri)
        ini.sohbet_teklifi('masaustu', '1 saat sonra su iç hatırlat', SU_SORUSU)
        t = ini.kabul('masaustu')
        self.assertEqual(t['komut'], '1 saat sonra su iç hatırlat')
        self.assertEqual(ini.durum()['kabul'], 0)            # sohbet teklifi sayılmaz

    def test_sohbet_reddi_kalici_red_yazmaz(self):
        self.assertIsNotNone(ini.sohbet_teklifi('telegram', '30 dakika sonra çay hatırlat',
                                                '30 dakika sonra çay hatırlatayım mı?'))
        self.assertIsNotNone(ini.reddet('telegram'))
        self.assertEqual(ini._durum_yukle()['red'], {})

    def test_gecersiz_etiket_komutu_bekletilmez(self):
        """2 Kas sınavında modelin yazdığı gerçek etiketler."""
        for komut in ("6:00 sabah hafızamı aç", "Melis’in sevdiği bir yazarın kitabı önerilir",
                      "her toplantıdan 15 dakika önce hatırlat", "23:00’da uyku başlatma",
                      "1 hafta boyunca yumurta-patates-peynir menüsü", ""):
            self.assertIsNone(ini.sohbet_teklifi('masaustu', komut, 'Kurayım mı?'), komut)
        self.assertIsNone(ini.bekleyen('masaustu'))

    def test_gorunur_teklif_sorusu_yoksa_etiket_bekletilmez(self):
        """Sınav: tavsiyenin altına soru sormadan etiket — sıradan "tamam"
        hatırlatma kurardı."""
        metin = "Bir şarkı dinle, bir kitap oku ya da dışarıda biraz otur."
        self.assertIsNone(ini.sohbet_teklifi('masaustu', '15 dakika sonra müzik hatırlat', metin))

    def test_soruyla_komutun_saati_uyusmali(self):
        """Sınav: "06:30'da kurayım mı?" ↔ "30 dakika sonra" — olur gece 00:10'a kurardı."""
        soru = "Yatsan iyi olur. Sabah 06:30’da uyanma hatırlatması kurayım mı?"
        self.assertFalse(ini.etiket_kabul_edilir(soru, '30 dakika sonra uyanma hatırlat'))
        self.assertTrue(ini.etiket_kabul_edilir(soru, "6:30'da uyanma hatırlat"))
        self.assertTrue(ini.etiket_kabul_edilir("Çay için hatırlatma kurayım mı?",
                                                "10 dakika sonra çay hatırlat"))

    def test_not_tam_komutu_gosterir(self):
        t = ini.sohbet_teklifi('masaustu', '1 saat sonra su iç hatırlat', SU_SORUSU)
        self.assertIn('1 saat sonra su iç hatırlat', ini.teklif_notu(t))

    def test_gecerli_etiket_komutlari(self):
        for komut in ("5 dakika sonra spor hatırlat", "yarın 09:00'da ilaç hatırlat",
                      "25 dakikalık sayaç kur"):
            self.assertTrue(ini.teklif_komutu_gecerli(komut), komut)
        # sayaç ayrıştırıcısına uyuyor ama sayaç demiyor
        self.assertFalse(ini.teklif_komutu_gecerli("1 saat sonra hafızanı kontrol et"))

    def test_motor_etiketi_baglama_koyar(self):
        from unittest.mock import MagicMock
        from core.context import UltronContext
        from core.layers.pipeline_layers import LLMCoreLayer
        from features import ollama
        c = MagicMock()
        c.status_code = 200
        c.json.return_value = {'message': {'role': 'assistant', 'content':
                               'Kurayım mı? [ÖNERİ: 10 dakika sonra çay hatırlat]'}}
        ctx = UltronContext(raw_input='çayı unutuyorum')
        ctx.intent = 'GENERAL_CONVERSATION'
        ctx.sohbet_mesajlari = sohbet.mesajlari_kur('çayı unutuyorum')
        with patch.object(ollama.requests, 'post', return_value=c):
            ctx = LLMCoreLayer({'ai_provider': 'ollama'}).process(ctx, allow_llm=True)
        self.assertEqual(ctx.llm_response, 'Kurayım mı?')
        self.assertEqual(ctx.sohbet_onerisi, '10 dakika sonra çay hatırlat')


class OneriUygulamaTest(unittest.TestCase):

    def test_kimlikle_kabul_numaraya_bakmaz(self):
        from features import suggestions
        o1 = dict(ONERI, id='a', eylem={'tip': 'kisayol', 'ad': 'x', 'komut': 'x'})
        o2 = dict(ONERI, id='b', eylem={'tip': 'kisayol', 'ad': 'y', 'komut': 'y'})
        with patch.object(suggestions, 'oneriler', return_value=[o1, o2]), \
                patch.object(suggestions, '_uygula', return_value='kuruldu') as uygula:
            self.assertEqual(suggestions.kimlikle_kabul_et('b'), 'kuruldu')
        self.assertEqual(uygula.call_args.args[0]['id'], 'b')

    def test_listede_olmayan_oneri_kurulmaz(self):
        from features import suggestions
        with patch.object(suggestions, 'oneriler', return_value=[]), \
                patch.object(suggestions, '_uygula') as uygula:
            self.assertIn('geçerli değil', suggestions.kimlikle_kabul_et('b'))
        uygula.assert_not_called()


if __name__ == '__main__':
    unittest.main()
