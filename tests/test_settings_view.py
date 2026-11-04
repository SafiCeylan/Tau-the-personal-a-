# -*- coding: utf-8 -*-
"""
AYARLAR EKRANI — çizim ve kaydetme duman testi.

Bu ekranın hiç testi yoktu; alan eklerken bir yazım hatası yapmak uygulamayı
AÇILIŞTA çökertir ve bunu ancak canlıda fark edersin. Testler ağır değil:
ekran kuruluyor mu, webhook alanları config'e doğru gidiyor mu, kötü girdi
(boş port, harf) çökertiyor mu?
"""
import sys
import unittest

from PyQt5.QtWidgets import QApplication

from tests.safety import guvenlik_zirhi_kur, guvenlik_zirhi_kaldir


def setUpModule():
    guvenlik_zirhi_kur()


def tearDownModule():
    guvenlik_zirhi_kaldir()


app = QApplication.instance() or QApplication(sys.argv)

from ui.components.settings_view import SettingsViewWidget  # noqa: E402


TEMEL_CONFIG = {
    "ai_provider": "ollama",
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_model": "qwen2.5:7b",
    "webhook_enabled": False,
    "webhook_port": 8899,
    "webhook_token": "",
}


class AyarlarCizimTest(unittest.TestCase):

    def setUp(self):
        self.w = SettingsViewWidget(dict(TEMEL_CONFIG))

    def tearDown(self):
        self.w.deleteLater()

    def test_ekran_kuruluyor(self):
        self.assertIsNotNone(self.w)

    def test_webhook_alanlari_var(self):
        for alan in ('webhook_check', 'webhook_port_in',
                     'webhook_token_in', 'webhook_token_btn'):
            self.assertTrue(hasattr(self.w, alan), f'{alan} eksik')

    def test_webhook_varsayilani_KAPALI(self):
        """Bu sunucu komut çalıştırıyor — varsayılan açık olamaz."""
        self.assertFalse(self.w.webhook_check.isChecked())

    def test_token_alani_gizli_baslar(self):
        from PyQt5.QtWidgets import QLineEdit
        self.assertEqual(self.w.webhook_token_in.echoMode(), QLineEdit.Password)

    def test_mevcut_config_alanlara_yansir(self):
        cfg = dict(TEMEL_CONFIG)
        cfg.update({"webhook_enabled": True, "webhook_port": 9100,
                    "webhook_token": "abcdefghijklmnop"})
        w = SettingsViewWidget(cfg)
        try:
            self.assertTrue(w.webhook_check.isChecked())
            self.assertEqual(w.webhook_port_in.text(), "9100")
            self.assertEqual(w.webhook_token_in.text(), "abcdefghijklmnop")
        finally:
            w.deleteLater()


class ModelListesiTazelemeTest(unittest.TestCase):
    """22 Eyl: yeni indirilen model menüde görünmüyordu (liste yalnız açılışta çekiliyordu)."""

    def test_sayfa_acilinca_liste_yeniden_cekilir(self):
        from unittest.mock import patch
        with patch.object(SettingsViewWidget, '_list_ollama_models',
                          return_value=['qwen2.5:7b']):
            w = SettingsViewWidget(dict(TEMEL_CONFIG))
        self.addCleanup(w.deleteLater)
        self.assertEqual(w.ollama_model_combo.count(), 1)

        # Kullanıcı bu sırada `ollama pull qwen3:4b-instruct` çalıştırdı
        with patch.object(SettingsViewWidget, '_list_ollama_models',
                          return_value=['qwen2.5:7b', 'qwen3:4b-instruct']):
            w.show()
            w.hide()
        adlar = [w.ollama_model_combo.itemText(i) for i in range(w.ollama_model_combo.count())]
        self.assertIn('qwen3:4b-instruct', adlar)

    def test_secili_model_tazelemede_korunur(self):
        from unittest.mock import patch
        with patch.object(SettingsViewWidget, '_list_ollama_models',
                          return_value=['qwen2.5:7b', 'qwen2.5:3b']):
            w = SettingsViewWidget(dict(TEMEL_CONFIG))
            self.addCleanup(w.deleteLater)
            w.show()
            w.hide()
        self.assertEqual(w.ollama_model_combo.currentText(), 'qwen2.5:7b')

    def test_ollama_kapaliysa_cokmez(self):
        from unittest.mock import patch
        with patch.object(SettingsViewWidget, '_list_ollama_models', return_value=[]):
            w = SettingsViewWidget(dict(TEMEL_CONFIG))
            self.addCleanup(w.deleteLater)
            w.show()
            w.hide()
        # Kayıtlı model yazı olarak korunur ki "Kaydet" onu silmesin
        self.assertEqual(w.ollama_model_combo.currentText(), 'qwen2.5:7b')


class AyarlarKaydetmeTest(unittest.TestCase):

    def setUp(self):
        self.w = SettingsViewWidget(dict(TEMEL_CONFIG))
        self.kaydedilen = []
        self.w.config_saved.connect(self.kaydedilen.append)

    def tearDown(self):
        self.w.deleteLater()

    def _kaydet(self):
        # 3 Kas'tan beri açılır pencere yok — sonuç alt çubukta yazar
        self.assertTrue(self.w.save_settings())
        self.assertTrue(self.kaydedilen, 'config_saved sinyali hiç gelmedi')
        return self.kaydedilen[-1]

    def test_webhook_ayarlari_kaydedilir(self):
        self.w.webhook_check.setChecked(True)
        self.w.webhook_port_in.setText("9300")
        self.w.webhook_token_in.setText("bu-token-yeterince-uzundur")

        cfg = self._kaydet()
        self.assertTrue(cfg["webhook_enabled"])
        self.assertEqual(cfg["webhook_port"], 9300)
        self.assertEqual(cfg["webhook_token"], "bu-token-yeterince-uzundur")

    def test_ajan_varsayilani_KAPALI_ve_anahtar_gizli(self):
        """Ajan davranışı değiştirir (sohbet cevabı akmaz, araç çağırır) —
        kullanıcı açmadan açık gelemez. Anahtar ekranda görünmemeli."""
        from PyQt5.QtWidgets import QLineEdit
        self.assertEqual(self.w.ajan_modu_combo.currentData(), "kapali")
        self.assertEqual(self.w.claude_key_in.echoMode(), QLineEdit.Password)

    def test_ajan_ayarlari_kaydedilir(self):
        self.w.ajan_modu_combo.setCurrentIndex(self.w.ajan_modu_combo.findData("hibrit"))
        self.w.claude_key_in.setText("  sk-ant-test  ")
        self.w.claude_model_in.setText("claude-sonnet-5-5")
        cfg = self._kaydet()
        self.assertEqual(cfg["ajan_modu"], "hibrit")
        self.assertEqual(cfg["claude_api_key"], "sk-ant-test")
        self.assertEqual(cfg["claude_model"], "claude-sonnet-5-5")

    def test_kayitli_ajan_modu_yansir(self):
        cfg = dict(TEMEL_CONFIG, ajan_modu="yerel")
        w = SettingsViewWidget(cfg)
        self.addCleanup(w.deleteLater)
        self.assertEqual(w.ajan_modu_combo.currentData(), "yerel")

    def test_bozuk_port_varsayilana_duser(self):
        """Harf girilirse çökmemeli, 8899'a düşmeli."""
        self.w.webhook_port_in.setText("port yok")
        cfg = self._kaydet()
        self.assertEqual(cfg["webhook_port"], 8899)

    def test_bos_port_varsayilana_duser(self):
        self.w.webhook_port_in.setText("")
        cfg = self._kaydet()
        self.assertEqual(cfg["webhook_port"], 8899)

    def test_token_ureteci_uzun_token_yazar_ve_gosterir(self):
        from PyQt5.QtWidgets import QLineEdit
        from features.webhook_api import ASGARI_TOKEN_UZUNLUGU
        self.w._webhook_token_uret()
        self.assertGreaterEqual(len(self.w.webhook_token_in.text()),
                                ASGARI_TOKEN_UZUNLUGU)
        # kopyalanabilsin diye görünür; kaydedince yeniden gizlenir
        self.assertEqual(self.w.webhook_token_in.echoMode(), QLineEdit.Normal)
        self._kaydet()
        self.assertEqual(self.w.webhook_token_in.echoMode(), QLineEdit.Password)


# 16 Eyl 2026'da bu makinede ölçülen MME giriş aygıtları
OLCULEN_AYGITLAR = [
    (0, 'Microsoft Ses Eşleştiricisi - Input'),
    (1, 'Stereo Karışımı (Realtek(R) Aud'),
    (2, 'Mikrofon Dizisi (Realtek(R) Aud'),
]


class AyarlarMikrofonTest(unittest.TestCase):
    """Hoparlör kaydı listede yok, aygıt adıyla saklanır, eski yanlış ayar görünür uyarı verir."""

    def _ekran(self, config_eki=None, aygitlar=OLCULEN_AYGITLAR):
        from unittest.mock import patch
        cfg = dict(TEMEL_CONFIG)
        cfg.update(config_eki or {})
        with patch('features.mic_devices.giris_aygitlari', return_value=aygitlar):
            w = SettingsViewWidget(cfg)
        self.addCleanup(w.deleteLater)
        return w

    def _menudeki_adlar(self, w):
        return [w.mic_combo.itemText(i) for i in range(w.mic_combo.count())]

    def test_hoparlor_kaydi_menude_YOK(self):
        adlar = self._menudeki_adlar(self._ekran())
        self.assertFalse(any('Stereo Karışımı' in a for a in adlar), adlar)
        self.assertFalse(any('Eşleştiricisi' in a for a in adlar), adlar)
        self.assertTrue(any('Mikrofon Dizisi' in a for a in adlar), adlar)

    def test_16_eyl_yanlis_ayari_gorunur_uyari_verir(self):
        w = self._ekran({'mic_device_index': 1})
        self.assertEqual(w.mic_combo.currentData(), -1)
        self.assertFalse(w.mic_uyari_lbl.isHidden())
        self.assertIn('mikrofon değil', w.mic_uyari_lbl.text())

    def test_kayitli_ad_numara_kaysa_da_secilir(self):
        kaymis = [(0, 'Microsoft Ses Eşleştiricisi - Input'),
                  (4, 'Mikrofon Dizisi (Realtek(R) Aud')]
        w = self._ekran({'mic_device_index': 2,
                         'mic_device_name': 'Mikrofon Dizisi (Realtek(R) Aud'}, kaymis)
        self.assertEqual(w.mic_combo.currentData(), 4)
        self.assertTrue(w.mic_uyari_lbl.isHidden())

    def test_kaydetme_adi_da_yazar(self):
        w = self._ekran()
        w.mic_combo.setCurrentIndex(w.mic_combo.findData(2))
        kaydedilen = []
        w.config_saved.connect(kaydedilen.append)
        w.save_settings()
        self.assertEqual(kaydedilen[-1]['mic_device_index'], 2)
        self.assertEqual(kaydedilen[-1]['mic_device_name'], 'Mikrofon Dizisi (Realtek(R) Aud')
        self.assertEqual(w.mic_combo.currentData(), 2)     # kayıttan sonra seçim yerinde

    def test_sistem_varsayilani_kaydedilince_ad_bos(self):
        w = self._ekran({'mic_device_name': 'Mikrofon Dizisi (Realtek(R) Aud'})
        w.mic_combo.setCurrentIndex(0)
        kaydedilen = []
        w.config_saved.connect(kaydedilen.append)
        w.save_settings()
        self.assertEqual(kaydedilen[-1]['mic_device_index'], -1)
        self.assertEqual(kaydedilen[-1]['mic_device_name'], '')

    def test_seviye_cubugu_ve_telegram_sesli_yanit_alani_var(self):
        w = self._ekran()
        for alan in ('mic_level_bar', 'mic_durum_lbl', 'mic_test_btn', 'tg_voice_reply_check'):
            self.assertTrue(hasattr(w, alan), f'{alan} eksik')
        self.assertTrue(w.tg_voice_reply_check.isChecked())  # varsayılan açık

    def test_mikrofon_testi_sonucu_yazar_ve_dugmeyi_geri_acar(self):
        """Gerçek mikrofona dokunmadan test bitişi: tepe %25 → 'hazır'."""
        w = self._ekran()
        w.mic_test_btn.setEnabled(False)
        w._mic_tepe_max = 0.25
        w._mikrofon_testini_bitir()
        self.assertTrue(w.mic_test_btn.isEnabled())
        self.assertIn('hazır', w.mic_durum_lbl.text())
        self.assertEqual(w.mic_level_bar.value(), 0)


# ---------------------------------------------------------------------------
# 3 Kas 2026: ekran sıfırdan yazıldı — bölümler, arama, değişiklik sayacı
# ---------------------------------------------------------------------------
def _ekran_kur(test, config=None, modeller=('qwen3:4b-instruct',)):
    from unittest.mock import patch
    with patch.object(SettingsViewWidget, '_list_ollama_models', return_value=list(modeller)):
        w = SettingsViewWidget(dict(config if config is not None else TEMEL_CONFIG))
    test.addCleanup(w.deleteLater)
    return w


def _goster_gizle(w):
    """showEvent'i Ollama'ya gitmeden çalıştır."""
    from unittest.mock import patch
    with patch.object(SettingsViewWidget, '_list_ollama_models', return_value=[]):
        w.show()
        QApplication.processEvents()
        w.hide()


class BolumVeAramaTest(unittest.TestCase):
    """Kullanıcı: "parça parça alanlara böl, istediğim şeyi tek seferde bulayım"."""

    def setUp(self):
        self.w = _ekran_kur(self)

    def _basliklar(self):
        return [s.baslik for b in self.w._bolumler for s in b.satirlar if not s.kutu.isHidden()]

    def test_yedi_bolum_menude(self):
        adlar = [self.w.menu.item(i).text() for i in range(self.w.menu.count())]
        self.assertEqual(len(adlar), 7, adlar)
        for ad in ('Yapay Zekâ', 'Davranış', 'Ses ve Mikrofon', 'Telegram',
                   'Takvim', 'E-posta', 'Yerel API'):
            self.assertTrue(any(ad in a for a in adlar), ad)
        # Menü adı kısa ama tam başlık ipucunda
        self.assertEqual(self.w.menu.item(3).toolTip(), 'Telegram ve Telefon')

    def test_her_alan_bir_bolum_kartinda(self):
        for alan in ('provider_combo', 'ollama_model_combo', 'ajan_modu_combo', 'tts_check',
                     'mic_combo', 'tg_token_in', 'canli_check', 'takvim_ics_in',
                     'smtp_pass_in', 'webhook_token_in'):
            w = getattr(self.w, alan)
            ata = w.parentWidget()
            while ata is not None and ata.objectName() != 'ayarKarti':
                ata = ata.parentWidget()
            self.assertIsNotNone(ata, f'{alan} bir bölüm kartında değil')

    def test_arama_yalniz_eslesenleri_gosterir_bos_bolumu_gizler(self):
        self.w.arama_in.setText("mikrofon")
        b = self._basliklar()
        self.assertIn("Mikrofon", b)
        self.assertNotIn("Sağlayıcı", b)
        yapay_zeka = self.w._bolumler[0]
        self.assertTrue(yapay_zeka.kart.isHidden())
        self.assertTrue(yapay_zeka.menu_ogesi.isHidden())

    def test_arama_turkce_harfleri_katlar(self):
        for sorgu in ("sifre", "ŞİFRE", "Şifre"):
            self.w.arama_in.setText(sorgu)
            self.assertIn("Uygulama şifresi", self._basliklar(), sorgu)

    def test_birden_cok_kelime_hepsi_gecmeli(self):
        self.w.arama_in.setText("canlı port")
        self.assertEqual(self._basliklar(), ["Canlı Konuş portu"])

    def test_bolum_adi_butun_bolumu_getirir(self):
        self.w.arama_in.setText("telegram")
        b = self._basliklar()
        for baslik in ("Bot token", "Chat ID", "Sesli mesaja sesli cevap", "Canlı Konuş (/canli)"):
            self.assertIn(baslik, b)

    def test_sonuc_yoksa_mesaj_temizleyince_hepsi_doner(self):
        toplam = len(self._basliklar())
        self.w.arama_in.setText("zzzqqq")
        self.assertEqual(self._basliklar(), [])
        self.assertFalse(self.w.bos_sonuc_lbl.isHidden())
        self.assertIn("zzzqqq", self.w.bos_sonuc_lbl.text())
        self.w.arama_in.clear()
        self.assertEqual(len(self._basliklar()), toplam)
        self.assertTrue(self.w.bos_sonuc_lbl.isHidden())

    def test_yalniz_secili_saglayicinin_alanlari_gorunur(self):
        b = self._basliklar()
        self.assertIn("Model", b)
        self.assertNotIn("Gemini API anahtarı", b)
        self.w.provider_combo.setCurrentIndex(self.w.provider_combo.findData("gemini"))
        b = self._basliklar()
        self.assertIn("Gemini API anahtarı", b)
        self.assertNotIn("Model", b)
        self.assertNotIn("Ollama adresi", b)

    def test_aramada_secili_olmayan_saglayici_alani_cikmaz_secim_satiri_cikar(self):
        self.w.arama_in.setText("gemini")
        b = self._basliklar()
        self.assertIn("Sağlayıcı", b)
        self.assertNotIn("Gemini API anahtarı", b)

    def test_claude_alanlari_yalniz_hibrit_ajanda(self):
        self.assertNotIn("Claude API anahtarı", self._basliklar())
        self.w.ajan_modu_combo.setCurrentIndex(self.w.ajan_modu_combo.findData("hibrit"))
        self.assertIn("Claude API anahtarı", self._basliklar())

    def test_kapali_ozelligin_alanlari_pasif(self):
        self.assertFalse(self.w.webhook_port_in.isEnabled())
        self.assertFalse(self.w.webhook_token_btn.isEnabled())
        self.w.webhook_check.setChecked(True)
        self.assertTrue(self.w.webhook_port_in.isEnabled())
        self.assertTrue(self.w.canli_port_in.isEnabled())      # Canlı Konuş varsayılan açık
        self.w.canli_check.setChecked(False)
        self.assertFalse(self.w.canli_port_in.isEnabled())

    def test_bolume_git(self):
        self.assertTrue(self.w.bolume_git("telefon"))
        self.assertEqual(self.w.menu.currentRow(), 3)
        self.assertFalse(self.w.bolume_git("yok-boyle-bolum"))

    def test_cizilir_dar_pencerede_menu_gizlenir(self):
        from unittest.mock import patch
        with patch.object(SettingsViewWidget, '_list_ollama_models', return_value=[]):
            self.w.resize(1000, 700)
            self.w.show()
            QApplication.processEvents()
            self.assertFalse(self.w.grab().isNull())
            self.assertTrue(self.w.menu.isVisible())
            self.w.resize(600, 700)
            QApplication.processEvents()
            self.assertFalse(self.w.menu.isVisible())
            self.w.hide()


class DegisiklikSayaciTest(unittest.TestCase):

    def setUp(self):
        self.w = _ekran_kur(self)
        self.kaydedilen = []
        self.w.config_saved.connect(self.kaydedilen.append)

    def test_acilista_degisiklik_yok(self):
        self.assertEqual(self.w.degisiklik_sayisi(), 0)
        self.assertFalse(self.w.geri_al_btn.isEnabled())
        self.assertIn("kayıtlı", self.w.durum_lbl.text())

    def test_degisiklik_sayilir_geri_al_son_kayda_doner(self):
        self.w.tts_check.setChecked(True)
        self.w.tg_chat_in.setText("123")
        self.assertEqual(self.w.degisiklik_sayisi(), 2)
        self.assertIn("2 değişiklik", self.w.durum_lbl.text())
        self.assertTrue(self.w.geri_al_btn.isEnabled())
        self.w.geri_al()
        self.assertFalse(self.w.tts_check.isChecked())
        self.assertEqual(self.w.tg_chat_in.text(), "")
        self.assertEqual(self.w.degisiklik_sayisi(), 0)
        self.assertEqual(self.kaydedilen, [])               # geri almak kaydetmez

    def test_kayittan_sonra_temiz_ve_alt_cubukta_onay(self):
        self.w.wake_check.setChecked(True)
        self.assertTrue(self.w.save_settings())
        self.assertTrue(self.kaydedilen[-1]["wake_enabled"])
        self.assertEqual(self.w.degisiklik_sayisi(), 0)
        self.assertIn("Kaydedildi", self.w.durum_lbl.text())

    def test_pencere_yazamazsa_kaydedildi_demez(self):
        self.w.config_saved.connect(lambda cfg: self.w.kayit_basarisiz("disk dolu"))
        self.w.tts_check.setChecked(True)
        self.assertFalse(self.w.save_settings())
        self.assertIn("Kaydedilemedi", self.w.durum_lbl.text())
        self.assertIn("disk dolu", self.w.durum_lbl.text())
        self.assertEqual(self.w.degisiklik_sayisi(), 1)      # değişiklik kaybolmadı
        self.assertFalse(self.w.config.get("tts_enabled"))

    def test_disarida_degisen_ayar_sayfa_acilinca_gorunur(self):
        self.w.config["telegram_chat_id"] = "555"            # pencere aynı sözlüğü tutuyor
        _goster_gizle(self.w)
        self.assertEqual(self.w.tg_chat_in.text(), "555")

    def test_kaydedilmemis_degisiklik_sayfa_acilinca_silinmez(self):
        self.w.tg_chat_in.setText("999")
        self.w.config["telegram_chat_id"] = "555"
        _goster_gizle(self.w)
        self.assertEqual(self.w.tg_chat_in.text(), "999")

    def test_kaydet_ayni_sozlugu_paylasir(self):
        """Pencere config'i kayıttan sonra da settings ile aynı nesne olmalı."""
        self.w.save_settings()
        self.assertIs(self.w.config, self.kaydedilen[-1])


class YeniAyarAlanlariTest(unittest.TestCase):
    """Eskiden yalnız config.json'dan değişebilen ayarlar artık ekranda."""

    def test_config_te_yoksa_kodun_varsayilanlari(self):
        w = _ekran_kur(self)
        self.assertTrue(w.inisiyatif_check.isChecked())
        self.assertTrue(w.canli_check.isChecked())
        self.assertEqual(w.canli_port_in.text(), "8898")
        self.assertTrue(w.ollama_hazir_check.isChecked())
        self.assertEqual(w.takvim_hatirlatma_in.value(), 15)
        self.assertEqual(w.hatirlatma_on_in.value(), 10)

    def test_kaydedilir_sifir_kapali_demek(self):
        w = _ekran_kur(self)
        kaydedilen = []
        w.config_saved.connect(kaydedilen.append)
        w.inisiyatif_check.setChecked(False)
        w.canli_check.setChecked(False)
        w.canli_port_in.setText("8900")
        w.ollama_hazir_check.setChecked(False)
        w.takvim_hatirlatma_in.setValue(0)
        w.hatirlatma_on_in.setValue(0)
        self.assertEqual(w.takvim_hatirlatma_in.text(), "Kapalı")
        w.save_settings()
        cfg = kaydedilen[-1]
        self.assertIs(cfg["inisiyatif_acik"], False)
        self.assertIs(cfg["canli_konus_acik"], False)
        self.assertEqual(cfg["canli_konus_port"], 8900)
        self.assertIs(cfg["ollama_hazir_tut"], False)
        # Eskiden _pozitif_sayi 0'ı 15'e çeviriyordu: "0 = kapalı" yazıyordu ama kapanmıyordu
        self.assertEqual(cfg["takvim_hatirlatma_dk"], 0)
        self.assertEqual(cfg["reminder_lead_minutes"], 0)

    def test_canli_port_varsayilani_modulle_ayni(self):
        from features.canli_konus import VARSAYILAN_PORT
        from ui.components.settings_view import VARSAYILAN_CANLI_PORT
        self.assertEqual(VARSAYILAN_CANLI_PORT, VARSAYILAN_PORT)

    def test_ics_listesi_virgulle_birlesir(self):
        w = _ekran_kur(self, dict(TEMEL_CONFIG, takvim_ics_url=["https://a/x.ics", "https://b/y.ics"]))
        self.assertEqual(w.takvim_ics_in.text(), "https://a/x.ics, https://b/y.ics")

    def test_gizli_alanlar_gizli_baslar_goz_acar_geri_al_kapatir(self):
        from PyQt5.QtWidgets import QLineEdit
        w = _ekran_kur(self)
        alanlar = (w.gemini_key_in, w.tau_key_in, w.claude_key_in, w.tg_token_in,
                   w.takvim_ics_in, w.smtp_pass_in, w.webhook_token_in)
        for alan in alanlar:
            self.assertEqual(alan.echoMode(), QLineEdit.Password)
        w._gozler[0].setChecked(True)
        self.assertEqual(w.gemini_key_in.echoMode(), QLineEdit.Normal)
        w.geri_al()
        self.assertEqual(w.gemini_key_in.echoMode(), QLineEdit.Password)


class AnahtarTest(unittest.TestCase):

    def test_qcheckbox_gibi_davranir_ve_cizilir(self):
        from ui.components.settings_view import Anahtar
        a = Anahtar()
        self.addCleanup(a.deleteLater)
        gelen = []
        a.toggled.connect(gelen.append)
        a.setChecked(True)
        self.assertTrue(a.isChecked())
        self.assertEqual(gelen, [True])
        self.assertEqual(a.konum, 1.0)              # görünmüyorken canlandırma yok
        self.assertFalse(a.grab().isNull())

    def test_satirin_herhangi_bir_yerine_tiklamak_cevirir(self):
        from PyQt5.QtCore import QPoint, Qt
        from PyQt5.QtTest import QTest
        w = _ekran_kur(self)
        satir = next(s for b in w._bolumler for s in b.satirlar if s.baslik == "Cevapları sesli oku")
        onceki = w.tts_check.isChecked()
        QTest.mouseClick(satir.kutu, Qt.LeftButton, Qt.NoModifier, QPoint(12, 12))
        self.assertNotEqual(w.tts_check.isChecked(), onceki)


class BaglantiDenemeTest(unittest.TestCase):

    @staticmethod
    def _cevap(kod=200, govde=None):
        from types import SimpleNamespace
        return SimpleNamespace(status_code=kod, json=lambda: govde or {})

    def test_ollama_model_sayisini_soyler(self):
        get = lambda url, **kw: self._cevap(200, {"models": [{}, {}, {}]})   # noqa: E731
        ok, mesaj = SettingsViewWidget.baglanti_dene("ollama", {"ollama_url": "http://x"}, get=get)
        self.assertTrue(ok)
        self.assertIn("3 model", mesaj)

    def test_gemini_anahtari_adreste_degil_baslikta(self):
        yakalanan = {}

        def get(url, **kw):
            yakalanan.update(kw, url=url)
            return self._cevap(200)

        ok, _ = SettingsViewWidget.baglanti_dene("gemini", {"gemini_api_key": "AIzaGIZLI"}, get=get)
        self.assertTrue(ok)
        self.assertNotIn("AIzaGIZLI", yakalanan["url"])
        self.assertEqual(yakalanan["headers"]["x-goog-api-key"], "AIzaGIZLI")

    def test_anahtar_ya_da_adres_yoksa_istek_atmaz(self):
        from unittest.mock import Mock
        get = Mock()
        for prov in ("gemini", "kobold", "tau_backend"):
            ok, mesaj = SettingsViewWidget.baglanti_dene(prov, {}, get=get)
            self.assertFalse(ok)
            self.assertIn("Önce", mesaj)
        get.assert_not_called()

    def test_ulasilamazsa_anlasilir_mesaj(self):
        import requests

        def get(url, **kw):
            raise requests.exceptions.ConnectionError(
                "HTTPConnectionPool(host='127.0.0.1', port=11434): Max retries exceeded")

        ok, mesaj = SettingsViewWidget.baglanti_dene("ollama", {}, get=get)
        self.assertFalse(ok)
        self.assertIn("ulaşılamadı", mesaj)
        self.assertNotIn("HTTPConnectionPool", mesaj)


if __name__ == '__main__':
    unittest.main()
