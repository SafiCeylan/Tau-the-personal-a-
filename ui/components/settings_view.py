# -*- coding: utf-8 -*-
"""
⚙️ ÇEKİRDEK AYARLARI — bölümlü, aramalı ekran (3 Kas 2026'da sıfırdan yazıldı).

Eski ekran 30'dan fazla alanı tek bir uzun forma diziyordu; aranan ayarı
bulmak için listeyi baştan sona okumak gerekiyordu. Kullanıcının isteği:
"parça parça alanlara böl, istediğim şeyi tek seferde bulabilmek istiyorum".

    ┌ ⚙️ Çekirdek Ayarları ─────────────── [🔍 Ayar ara…   Ctrl+F] ┐
    │ 🧠 Yapay Zekâ   │ ┌ 🧠 Yapay Zekâ ─────────────────────────┐ │
    │ 🤖 Davranış     │ │ Başlık                          [ ⬤ ] │ │
    │ 🎙️ Ses …        │ │ kısa açıklama                         │ │
    │ …               │ └───────────────────────────────────────┘ │
    └ ● 2 değişiklik kaydedilmedi              [↩ Geri al] [💾 Kaydet] ┘

* Soldaki menüde bölüme tıkla → o karta kayar. Kaydırdıkça menü kendini
  işaretler. Pencere darsa menü gizlenir, kartlar genişler.
* Arama satırın başlığında, açıklamasında, bölüm adında ve ek anahtar
  kelimelerde arar. Türkçe harfler katlanır ("sifre" → "şifre"). Birden çok
  kelime yazılırsa hepsi geçmeli. Eşleşmeyen satır ve boş kalan bölüm gizlenir.
* Yalnız SEÇİLİ sağlayıcının alanları görünür: Ollama seçiliyken Gemini
  anahtarı kalabalık etmez. Claude alanları yalnız hibrit ajanda görünür.
* Kaydedilmemiş değişiklikler sayılır. "Geri al" son kaydedilene döner,
  Ctrl+S kaydeder. Açılır pencere YOK: sonuç alt çubukta yazar.
* Gizli alanlarda 👁 düğmesi var. Kaydedince ya da geri alınca hepsi yeniden
  gizlenir.

Alan adları (provider_combo, webhook_port_in, mic_combo…) testler ve eski
çağrılar için korunmuştur. config.json burada OKUNMAZ; sözlüğü pencere verir
ve kayıt `config_saved` sinyaliyle pencereye gider.
"""
import threading

from PyQt5.QtCore import (QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer,
                          pyqtProperty, pyqtSignal)
from PyQt5.QtGui import QColor, QIntValidator, QKeySequence, QPainter, QPen
from PyQt5.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QProgressBar, QPushButton, QScrollArea, QShortcut, QSizePolicy,
    QSpinBox, QVBoxLayout, QWidget,
)

# Mikrofon testi: kaç ms dinlenir, çubuk kaç ms'de bir tazelenir
MIKROFON_TEST_SURESI_MS = 3000
MIKROFON_CUBUK_ARALIGI_MS = 50

VARSAYILAN_OLLAMA_URL = "http://127.0.0.1:11434"
VARSAYILAN_OLLAMA_MODELI = "qwen2.5:3b"
VARSAYILAN_WEBHOOK_PORT = 8899
VARSAYILAN_CANLI_PORT = 8898        # features/canli_konus.VARSAYILAN_PORT ile aynı (test kilitler)
DAR_EKRAN_PX = 720                  # sayfa bundan darsa bölüm menüsü gizlenir
KAYIT_MESAJI_MS = 4000              # "✓ Kaydedildi" alt çubukta bu kadar kalır

RENKLER = {
    "bilgi": "#8f777c",
    "tamam": "#4ade80",
    "uyari": "#ffb020",
    "hata": "#ff4d58",
}

# Arama için Türkçe harf katlama: "Şifre", "sifre", "ŞİFRE" aynı şeyi bulur.
_KATLAMA = str.maketrans("ıİIşŞğĞüÜöÖçÇâÂîÎûÛ", "iiissgguuooccaaiiuu")


def katla(metin: str) -> str:
    return (metin or "").translate(_KATLAMA).lower()


SAYFA_STILI = """
/* QScrollArea.setWidget içeriğe autoFillBackground verir → açık gri zemin.
   Kartlar yarı saydam olduğu için arkası beyaz görünüyordu. */
QWidget#ayarIcerik { background: transparent; }
/* Tema kaydırma çubuğunun boş kısmını tanımlamıyor → Qt kareli desen çiziyordu */
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
QLabel#sayfaBaslik { color: #ff4d58; font-size: 22px; font-weight: 800; letter-spacing: 1px; }
QLabel#sayfaAlt { color: #a88e93; font-size: 12px; }

QLineEdit#aramaKutusu {
    background-color: rgba(22, 7, 11, 0.95);
    border: 1px solid rgba(255, 26, 38, 0.45);
    border-radius: 17px;
    padding: 8px 16px;
    font-size: 13px;
}
QLineEdit#aramaKutusu:focus { border: 1px solid #ff1a26; }

QListWidget#ayarMenu {
    background-color: rgba(12, 4, 7, 0.65);
    border: 1px solid rgba(255, 26, 38, 0.18);
    border-radius: 14px;
    padding: 8px 6px;
    outline: none;
}
QListWidget#ayarMenu::item {
    color: #a88e93;
    padding: 10px 10px;
    margin: 1px 0px;
    border-radius: 9px;
    border: 1px solid transparent;
}
QListWidget#ayarMenu::item:hover { background-color: rgba(255, 26, 38, 0.10); color: #f5e6e8; }
QListWidget#ayarMenu::item:selected {
    background-color: rgba(255, 26, 38, 0.22);
    border: 1px solid rgba(255, 26, 38, 0.45);
    color: #ffffff;
}

QFrame#ayarKarti {
    background-color: rgba(22, 7, 11, 0.88);
    border: 1px solid rgba(255, 26, 38, 0.22);
    border-radius: 14px;
}
QLabel#kartSimge {
    background-color: rgba(255, 26, 38, 0.13);
    border: 1px solid rgba(255, 26, 38, 0.30);
    border-radius: 11px;
    font-size: 19px;
}
QLabel#kartBaslik { color: #f5e6e8; font-size: 15px; font-weight: 800; letter-spacing: 0.5px; }
QLabel#kartAciklama { color: #a88e93; font-size: 12px; }

QFrame#ayarSatiri { background-color: transparent; border-radius: 10px; }
QFrame#ayarSatiri:hover { background-color: rgba(255, 26, 38, 0.06); }
QLabel#satirBaslik { color: #f5e6e8; font-size: 13px; font-weight: 600; }
QLabel#satirAciklama { color: #8f777c; font-size: 11px; }

QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {
    color: #6b5559;
    border-color: rgba(255, 26, 38, 0.14);
}

QSpinBox {
    background-color: rgba(14, 4, 7, 0.95);
    border: 1px solid rgba(255, 26, 38, 0.35);
    border-radius: 8px;
    padding: 6px 8px;
    color: #f5e6e8;
}
QSpinBox:focus { border: 1px solid #ff1a26; }
QSpinBox::up-button, QSpinBox::down-button { width: 18px; border: none; background: transparent; }
QSpinBox::up-arrow {
    width: 0px; height: 0px;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-bottom: 5px solid #ff4d58;
}
QSpinBox::down-arrow {
    width: 0px; height: 0px;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 5px solid #ff4d58;
}

QPushButton#gozDugmesi, QPushButton#kucukDugme {
    background-color: rgba(255, 26, 38, 0.08);
    border: 1px solid rgba(255, 26, 38, 0.35);
    border-radius: 8px;
    color: #ff4d58;
    padding: 0px;
}
QPushButton#gozDugmesi:hover, QPushButton#kucukDugme:hover {
    background-color: rgba(255, 26, 38, 0.22);
    color: #ffffff;
}
QPushButton#gozDugmesi:checked { background-color: rgba(255, 26, 38, 0.30); color: #ffffff; }

QProgressBar#seviyeCubugu {
    background: #14060a;
    border: 1px solid rgba(255, 26, 38, 0.35);
    border-radius: 4px;
}
QProgressBar#seviyeCubugu::chunk { background: #ff1a26; border-radius: 3px; }

QFrame#altCubuk {
    background-color: rgba(12, 4, 7, 0.92);
    border: 1px solid rgba(255, 26, 38, 0.22);
    border-radius: 12px;
}
QLabel#bosSonuc { color: #a88e93; font-size: 13px; padding: 40px 10px; }
"""


def _karistir(a: QColor, b: QColor, t: float) -> QColor:
    return QColor(int(a.red() + (b.red() - a.red()) * t),
                  int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t))


class Anahtar(QCheckBox):
    """Aç/kapa anahtarı. QCheckBox'ın kendisidir: isChecked/setChecked/toggled
    aynı kalır, yalnız çizimi farklıdır (kayan topuz)."""

    GENISLIK, YUKSEKLIK = 44, 24

    def __init__(self, parent=None):
        super().__init__(parent)
        self._konum = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(self.GENISLIK, self.YUKSEKLIK)
        self._anim = QPropertyAnimation(self, b"konum", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._kay)

    def sizeHint(self):
        return QSize(self.GENISLIK, self.YUKSEKLIK)

    def hitButton(self, nokta):
        return self.rect().contains(nokta)

    def _kay(self, acik):
        hedef = 1.0 if acik else 0.0
        self._anim.stop()
        if not self.isVisible():
            self.konum = hedef           # görünmüyorsa canlandırmaya gerek yok
            return
        self._anim.setStartValue(self._konum)
        self._anim.setEndValue(hedef)
        self._anim.start()

    def _konum_al(self):
        return self._konum

    def _konum_yaz(self, deger):
        self._konum = float(deger)
        self.update()

    konum = pyqtProperty(float, _konum_al, _konum_yaz)

    def paintEvent(self, _olay):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        k = self._konum
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        yaricap = r.height() / 2

        zemin = _karistir(QColor(52, 24, 30), QColor(255, 26, 38), k)
        if not self.isEnabled():
            zemin.setAlpha(90)
        if self.hasFocus():
            p.setPen(QPen(QColor(255, 120, 128), 1.5))
        else:
            p.setPen(QPen(QColor(255, 26, 38, int(120 * (1 - k))), 1))
        p.setBrush(zemin)
        p.drawRoundedRect(r, yaricap, yaricap)

        cap = r.height() - 6
        x = r.left() + 3 + k * (r.width() - cap - 6)
        topuz = _karistir(QColor(168, 142, 147), QColor(255, 255, 255), k)
        if not self.isEnabled():
            topuz.setAlpha(120)
        p.setPen(Qt.NoPen)
        p.setBrush(topuz)
        p.drawEllipse(QRectF(x, r.top() + 3, cap, cap))
        p.end()


class _SatirKutusu(QFrame):
    """Bir ayar satırı. Anahtarlı satırda satırın herhangi bir yerine
    tıklamak anahtarı çevirir (küçük topuzu hedeflemek gerekmez)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("ayarSatiri")
        self.anahtar = None

    def mousePressEvent(self, olay):
        if self.anahtar is not None and olay.button() == Qt.LeftButton:
            olay.accept()                 # bırakma olayı da bu satıra gelsin
            return
        super().mousePressEvent(olay)

    def mouseReleaseEvent(self, olay):
        if (self.anahtar is not None and self.anahtar.isEnabled()
                and olay.button() == Qt.LeftButton and self.rect().contains(olay.pos())):
            self.anahtar.toggle()
        super().mouseReleaseEvent(olay)


class _Satir:
    def __init__(self, baslik, kutu, arama, kosul=None, aciklama_lbl=None):
        self.baslik = baslik
        self.kutu = kutu
        self.arama = arama
        self.kosul = kosul
        self.aciklama_lbl = aciklama_lbl


class _Bolum:
    def __init__(self, anahtar, baslik, kart, duzen, menu_ogesi, arama):
        self.anahtar = anahtar
        self.baslik = baslik
        self.kart = kart
        self.duzen = duzen
        self.menu_ogesi = menu_ogesi
        self.arama = arama
        self.satirlar = []


class SettingsViewWidget(QWidget):
    config_saved = pyqtSignal(dict)
    # Bağlantı denemesi arka planda koşar; sonuç bu sinyalle ana thread'e döner
    _baglanti_sonucu = pyqtSignal(bool, str)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("ayarlarSayfasi")
        # Pencere ile AYNI sözlük (kopya değil): pencere config'e başka yerden
        # bir şey yazarsa Kaydet onu silmesin.
        self.config = config if config is not None else {}
        self._bolumler = []
        self._gozler = []
        self._kayitli = None            # son kaydedilen form değerleri (değişiklik sayımı)
        self._kayit_hatasi = None
        self._gecici = None             # (metin, tür) — "✓ Kaydedildi" gibi
        self._menu_programatik = False
        self._menu_kilit = False

        self._mic_stream = None
        self._mic_tepe_anlik = 0.0
        self._mic_tepe_max = 0.0
        self._mic_adlari = {}

        # Arama/yerleşim değişince menü işareti, yerleşim oturduktan sonra tazelenir
        self._isaret_timer = QTimer(self)
        self._isaret_timer.setSingleShot(True)
        self._isaret_timer.setInterval(0)
        self._isaret_timer.timeout.connect(self._kaydirinca)

        self._arayuzu_kur()
        self._izlemeyi_bagla()

        self._mic_cubuk_timer = QTimer(self)
        self._mic_cubuk_timer.setInterval(MIKROFON_CUBUK_ARALIGI_MS)
        self._mic_cubuk_timer.timeout.connect(self._mic_cubugu_tazele)
        self._mesaj_timer = QTimer(self)
        self._mesaj_timer.setSingleShot(True)
        self._mesaj_timer.timeout.connect(self._gecici_mesaji_sil)
        self._baglanti_sonucu.connect(self._baglanti_sonucunu_goster)

        self._populate_ollama_models(
            self.config.get("ollama_url") or VARSAYILAN_OLLAMA_URL,
            self.config.get("ollama_model") or VARSAYILAN_OLLAMA_MODELI,
        )
        self._formu_doldur(self.config)

    # ==================================================================
    # İSKELET
    # ==================================================================
    def _arayuzu_kur(self):
        self.setStyleSheet(SAYFA_STILI)
        kok = QVBoxLayout(self)
        kok.setContentsMargins(22, 18, 22, 16)
        kok.setSpacing(14)

        # --- başlık + arama -------------------------------------------
        ust = QHBoxLayout()
        ust.setSpacing(16)
        yazilar = QVBoxLayout()
        yazilar.setSpacing(2)
        baslik = QLabel("⚙️ Çekirdek Ayarları")
        baslik.setObjectName("sayfaBaslik")
        alt = QLabel("Aradığını yaz ya da soldan bölüm seç.")
        alt.setObjectName("sayfaAlt")
        yazilar.addWidget(baslik)
        yazilar.addWidget(alt)

        self.arama_in = QLineEdit()
        self.arama_in.setObjectName("aramaKutusu")
        self.arama_in.setPlaceholderText("🔍  Ayar ara…   Ctrl+F")
        self.arama_in.setClearButtonEnabled(True)
        self.arama_in.setMinimumWidth(220)
        self.arama_in.setMaximumWidth(360)
        self.arama_in.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.arama_in.setToolTip("Ctrl+F — Esc temizler")
        self.arama_in.textChanged.connect(self._ara)

        ust.addLayout(yazilar, 1)
        ust.addWidget(self.arama_in, 1, Qt.AlignVCenter | Qt.AlignRight)
        kok.addLayout(ust)

        # --- gövde: menü + kaydırılan kartlar -----------------------------
        govde = QHBoxLayout()
        govde.setSpacing(16)
        self.menu = QListWidget()
        self.menu.setObjectName("ayarMenu")
        self.menu.setFixedWidth(190)
        self.menu.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.menu.setCursor(Qt.PointingHandCursor)
        self.menu.currentRowChanged.connect(self._menuden_git)     # klavye
        self.menu.itemClicked.connect(                               # zaten seçiliyse de kay
            lambda oge: self._menuden_git(self.menu.row(oge)))

        self.kaydirma = QScrollArea()
        self.kaydirma.setWidgetResizable(True)
        self.kaydirma.setFrameShape(QFrame.NoFrame)
        self.kaydirma.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        icerik = QWidget()
        icerik.setObjectName("ayarIcerik")
        self._icerik_duzen = QVBoxLayout(icerik)
        self._icerik_duzen.setContentsMargins(0, 0, 10, 4)
        self._icerik_duzen.setSpacing(14)
        self.kaydirma.setWidget(icerik)
        self.kaydirma.verticalScrollBar().valueChanged.connect(self._kaydirinca)

        self._kaydir_anim = QPropertyAnimation(self.kaydirma.verticalScrollBar(), b"value", self)
        self._kaydir_anim.setDuration(260)
        self._kaydir_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._kaydir_anim.finished.connect(self._kaydirma_bitti)

        govde.addWidget(self.menu)
        govde.addWidget(self.kaydirma, 1)
        kok.addLayout(govde, 1)

        # --- bölümler ---------------------------------------------------
        self._yapay_zeka_bolumu()
        self._davranis_bolumu()
        self._ses_bolumu()
        self._telefon_bolumu()
        self._takvim_bolumu()
        self._eposta_bolumu()
        self._webhook_bolumu()

        self.bos_sonuc_lbl = QLabel()
        self.bos_sonuc_lbl.setObjectName("bosSonuc")
        self.bos_sonuc_lbl.setAlignment(Qt.AlignCenter)
        self.bos_sonuc_lbl.setWordWrap(True)
        self.bos_sonuc_lbl.hide()
        self._icerik_duzen.addWidget(self.bos_sonuc_lbl)
        self._icerik_duzen.addStretch(1)

        # --- alt çubuk ----------------------------------------------------
        cubuk = QFrame()
        cubuk.setObjectName("altCubuk")
        cd = QHBoxLayout(cubuk)
        cd.setContentsMargins(16, 10, 10, 10)
        cd.setSpacing(10)
        self.durum_lbl = QLabel()
        self.durum_lbl.setObjectName("durumYazi")
        self.geri_al_btn = QPushButton("↩  Geri al")
        self.geri_al_btn.setProperty("class", "secondaryBtn")
        self.geri_al_btn.setCursor(Qt.PointingHandCursor)
        self.geri_al_btn.setToolTip("Kaydedilmemiş değişiklikleri at, son kaydedilene dön")
        self.geri_al_btn.clicked.connect(self.geri_al)
        self.kaydet_btn = QPushButton("💾  Kaydet")
        self.kaydet_btn.setProperty("class", "primaryBtn")
        self.kaydet_btn.setCursor(Qt.PointingHandCursor)
        self.kaydet_btn.setToolTip("Ctrl+S")
        self.kaydet_btn.clicked.connect(self.save_settings)
        cd.addWidget(self.durum_lbl, 1)
        cd.addWidget(self.geri_al_btn)
        cd.addWidget(self.kaydet_btn)
        kok.addWidget(cubuk)

        # --- kısayollar ---------------------------------------------------
        for tus, is_ in (("Ctrl+F", self._aramaya_odaklan), (QKeySequence.Save, self.save_settings)):
            kisayol = QShortcut(QKeySequence(tus), self)
            kisayol.setContext(Qt.WidgetWithChildrenShortcut)
            kisayol.activated.connect(is_)
        esc = QShortcut(QKeySequence(Qt.Key_Escape), self.arama_in)
        esc.setContext(Qt.WidgetShortcut)
        esc.activated.connect(self.arama_in.clear)

    # ------------------------------------------------------------------
    # Yapı taşları
    # ------------------------------------------------------------------
    def _bolum(self, anahtar, simge, baslik, aciklama, anahtar_kelimeler="", menu_adi=None):
        kart = QFrame()
        kart.setObjectName("ayarKarti")
        duzen = QVBoxLayout(kart)
        duzen.setContentsMargins(18, 16, 18, 12)
        duzen.setSpacing(2)

        bas = QHBoxLayout()
        bas.setSpacing(12)
        s = QLabel(simge)
        s.setObjectName("kartSimge")
        s.setAlignment(Qt.AlignCenter)
        s.setFixedSize(40, 40)
        yazilar = QVBoxLayout()
        yazilar.setSpacing(1)
        b = QLabel(baslik)
        b.setObjectName("kartBaslik")
        a = QLabel(aciklama)
        a.setObjectName("kartAciklama")
        a.setWordWrap(True)
        yazilar.addWidget(b)
        yazilar.addWidget(a)
        bas.addWidget(s, 0, Qt.AlignTop)
        bas.addLayout(yazilar, 1)
        duzen.addLayout(bas)
        duzen.addSpacing(8)

        oge = QListWidgetItem(f"{simge}   {menu_adi or baslik}")
        oge.setToolTip(baslik)
        oge.setSizeHint(QSize(0, 40))
        self.menu.addItem(oge)
        self._icerik_duzen.addWidget(kart)
        bolum = _Bolum(anahtar, baslik, kart, duzen, oge, f"{baslik} {aciklama} {anahtar_kelimeler}")
        self._bolumler.append(bolum)
        return bolum

    def _satir(self, bolum, baslik, aciklama, kontrol, anahtar_kelimeler="",
               kosul=None, genis=True):
        """Satır: solda başlık + açıklama, sağda kontrol.
        genis=False → kontrol sağa yaslanır (anahtar, sayı kutusu)."""
        kutu = _SatirKutusu()
        hb = QHBoxLayout(kutu)
        hb.setContentsMargins(10, 9, 10, 9)
        hb.setSpacing(18)

        yazilar = QVBoxLayout()
        yazilar.setSpacing(2)
        b = QLabel(baslik)
        b.setObjectName("satirBaslik")
        b.setWordWrap(True)
        yazilar.addWidget(b)
        a = None
        if aciklama:
            a = QLabel(aciklama)
            a.setObjectName("satirAciklama")
            a.setWordWrap(True)
            yazilar.addWidget(a)
        hb.addLayout(yazilar, 1)

        if genis:
            # Kontrol sütunu metinden geniş (3'e 2): seçim kutuları kırpılmasın
            kontrol.setMinimumWidth(220)
            kontrol.setMaximumWidth(440)
            hb.setStretch(0, 2)
            hb.addWidget(kontrol, 3, Qt.AlignVCenter)
        else:
            hb.addWidget(kontrol, 0, Qt.AlignRight | Qt.AlignVCenter)
        if isinstance(kontrol, Anahtar):
            kontrol.setAccessibleName(baslik)
            kutu.anahtar = kontrol
            kutu.setCursor(Qt.PointingHandCursor)

        bolum.duzen.addWidget(kutu)
        satir = _Satir(baslik, kutu,
                       katla(f"{baslik} {aciklama} {anahtar_kelimeler} {bolum.arama}"), kosul, a)
        bolum.satirlar.append(satir)
        return satir

    @staticmethod
    def _yan_yana(*parcalar):
        """İlk parça genişler, diğerleri (düğmeler) doğal boyunda kalır."""
        w = QWidget()
        hb = QHBoxLayout(w)
        hb.setContentsMargins(0, 0, 0, 0)
        hb.setSpacing(8)
        for i, p in enumerate(parcalar):
            hb.addWidget(p, 1 if i == 0 else 0)
        return w

    @staticmethod
    def _alt_alta(*parcalar):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        for p in parcalar:
            v.addWidget(p)
        return w

    @staticmethod
    def _not_etiketi():
        """Kontrolün altındaki küçük durum yazısı. Boşken gizli: yer kaplayıp
        satırı kaydırmasın."""
        lbl = QLabel("")
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color: {RENKLER['bilgi']}; font-size: 11px;")
        lbl.setVisible(False)
        return lbl

    @staticmethod
    def _renkli(lbl, metin, tur="bilgi"):
        lbl.setText(metin)
        lbl.setStyleSheet(f"color: {RENKLER.get(tur, RENKLER['bilgi'])}; font-size: 11px;")
        lbl.setVisible(bool(metin))

    def _gizli(self, alan, *ekler):
        """Şifre alanı + 👁 göster/gizle düğmesi (+ varsa ek düğmeler)."""
        alan.setEchoMode(QLineEdit.Password)
        goz = QPushButton("👁")
        goz.setObjectName("gozDugmesi")
        goz.setCheckable(True)
        goz.setCursor(Qt.PointingHandCursor)
        goz.setToolTip("Göster / gizle")
        goz.setFixedSize(36, 34)
        goz.toggled.connect(
            lambda acik, a=alan: a.setEchoMode(QLineEdit.Normal if acik else QLineEdit.Password))
        self._gozler.append(goz)
        return self._yan_yana(alan, goz, *ekler), goz

    @staticmethod
    def _sayi_kutusu(azami, son_ek, kapali_yazisi="Kapalı"):
        kutu = QSpinBox()
        kutu.setRange(0, azami)
        kutu.setSuffix(son_ek)
        kutu.setSpecialValueText(kapali_yazisi)   # 0 → "Kapalı"
        kutu.setFixedWidth(150)
        kutu.setMinimumHeight(32)
        return kutu

    @staticmethod
    def _port_kutusu(ornek):
        alan = QLineEdit()
        alan.setValidator(QIntValidator(1, 65535))
        alan.setPlaceholderText(str(ornek))
        return alan

    # ==================================================================
    # BÖLÜMLER
    # ==================================================================
    def _yapay_zeka_bolumu(self):
        b = self._bolum("yapay_zeka", "🧠", "Yapay Zekâ",
                        "Cevapları hangi model üretiyor, nereye bağlanıyor.", "ai llm model")

        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Ollama (yerel, internetsiz)", "ollama")
        self.provider_combo.addItem("Google Gemini (bulut, API anahtarı)", "gemini")
        self.provider_combo.addItem("KoboldCPP (yerel)", "kobold")
        self.provider_combo.addItem("TAU Backend (sunucu)", "tau_backend")
        self.provider_combo.currentIndexChanged.connect(self._ara)
        self._satir(b, "Sağlayıcı", "Yerel olanlar internetsiz ve ücretsiz çalışır.",
                    self.provider_combo, "provider saglayici ollama gemini kobold tau backend bulut")

        ollama = lambda: self.provider_combo.currentData() == "ollama"     # noqa: E731
        self.ollama_url_in = QLineEdit()
        self.ollama_url_in.setPlaceholderText(VARSAYILAN_OLLAMA_URL)
        self._satir(b, "Ollama adresi", "Genelde değiştirmen gerekmez.", self.ollama_url_in,
                    "url sunucu server 11434", kosul=ollama)

        # Yüklü modelleri Ollama'dan çeken düzenlenebilir menü (elle ad da yazılabilir)
        self.ollama_model_combo = QComboBox()
        self.ollama_model_combo.setEditable(True)
        self.ollama_model_combo.setMinimumHeight(34)
        self.ollama_model_combo.setToolTip("Ollama'da yüklü modeller. Listede yoksa 🔄'e bas.")
        yenile = QPushButton("🔄")
        yenile.setObjectName("kucukDugme")
        yenile.setCursor(Qt.PointingHandCursor)
        yenile.setFixedSize(38, 34)
        yenile.setToolTip("Ollama'daki modelleri yeniden listele")
        yenile.clicked.connect(lambda: self._populate_ollama_models(
            self.ollama_url_in.text().strip() or VARSAYILAN_OLLAMA_URL,
            self.ollama_model_combo.currentText().strip(),
            notify=True,
        ))
        self.model_bilgi_lbl = self._not_etiketi()
        self._satir(b, "Model",
                    "Önerilen: qwen3:4b-instruct — hızlı, Türkçesi düzgün. "
                    "Yeni indirdiğin model görünmüyorsa 🔄'e bas.",
                    self._alt_alta(self._yan_yana(self.ollama_model_combo, yenile),
                                   self.model_bilgi_lbl),
                    "ollama model qwen gemma llama indir pull", kosul=ollama)

        self.ollama_hazir_check = Anahtar()
        self._satir(b, "Modeli hazır tut",
                    "Ultron açıkken model ekran kartında bekler, ilk cevap yarım dakika "
                    "sürmez. Kapatırsan 30 dk boşta kalınca boşaltılır (oyun için).",
                    self.ollama_hazir_check, "keep alive bellek vram ekran karti gpu oyun hiz",
                    kosul=ollama, genis=False)

        gemini = lambda: self.provider_combo.currentData() == "gemini"     # noqa: E731
        self.gemini_key_in = QLineEdit()
        self.gemini_key_in.setPlaceholderText("AIzaSy...")
        kutu, _ = self._gizli(self.gemini_key_in)
        self._satir(b, "Gemini API anahtarı", "Google AI Studio'dan alınır.", kutu,
                    "google gemini key anahtar", kosul=gemini)
        self.gemini_model_in = QLineEdit()
        self.gemini_model_in.setPlaceholderText("gemini-1.5-flash")
        self._satir(b, "Gemini modeli", "", self.gemini_model_in, "google gemini model",
                    kosul=gemini)

        kobold = lambda: self.provider_combo.currentData() == "kobold"     # noqa: E731
        self.kobold_url_in = QLineEdit()
        self.kobold_url_in.setPlaceholderText("http://localhost:5001")
        self._satir(b, "KoboldCPP adresi", "", self.kobold_url_in, "kobold url sunucu",
                    kosul=kobold)

        tau = lambda: self.provider_combo.currentData() == "tau_backend"   # noqa: E731
        self.tau_url_in = QLineEdit()
        self.tau_url_in.setPlaceholderText("https://sunucun.com/api")
        self._satir(b, "TAU Backend adresi", "", self.tau_url_in, "tau backend url sunucu",
                    kosul=tau)
        self.tau_key_in = QLineEdit()
        kutu, _ = self._gizli(self.tau_key_in)
        self._satir(b, "TAU API anahtarı", "", kutu, "tau backend key anahtar", kosul=tau)

        self.baglanti_btn = QPushButton("🔌  Dene")
        self.baglanti_btn.setProperty("class", "secondaryBtn")
        self.baglanti_btn.setCursor(Qt.PointingHandCursor)
        self.baglanti_btn.clicked.connect(self.test_connection)
        self.baglanti_lbl = self._not_etiketi()
        dugme_satiri = QWidget()
        ds = QHBoxLayout(dugme_satiri)
        ds.setContentsMargins(0, 0, 0, 0)
        ds.addWidget(self.baglanti_btn)
        ds.addStretch(1)
        self._satir(b, "Bağlantıyı dene", "Seçili sağlayıcıya şu an ulaşılıyor mu?",
                    self._alt_alta(dugme_satiri, self.baglanti_lbl),
                    "test baglanti ping kontrol calisiyor mu")

    def _davranis_bolumu(self):
        b = self._bolum("davranis", "🤖", "Davranış",
                        "Ultron seni nasıl anlasın, ne kadar inisiyatif alsın.", "zeka akil")

        self.llm_intent_check = Anahtar()
        self._satir(b, "Doğal dil komut anlama",
                    "Kalıba uymayan cümleleri de model yorumlar. Biraz yavaş, çok daha akıllı.",
                    self.llm_intent_check, "llm niyet intent akilli komut anlama", genis=False)

        self.inisiyatif_check = Anahtar()
        self._satir(b, "Kendiliğinden öneri getirsin",
                    "Arada bir iş teklif eder; sen “evet” demeden hiçbir şey yapmaz.",
                    self.inisiyatif_check, "inisiyatif oneri teklif proaktif izin", genis=False)

        # 🤖 Ajan (core/ajan.py): regex'in anlamadığı işi model araçlarla yapar.
        self.ajan_modu_combo = QComboBox()
        self.ajan_modu_combo.addItem("Kapalı (yalnız hızlı komutlar)", "kapali")
        self.ajan_modu_combo.addItem("Yerel (Ollama)", "yerel")
        self.ajan_modu_combo.addItem("Hibrit (Claude, yoksa Ollama)", "hibrit")
        self.ajan_modu_combo.currentIndexChanged.connect(self._ara)
        self._satir(b, "Ajan modu",
                    "Anlaşılmayan ya da çok adımlı istekleri ajan araçlarla çözer. "
                    "Hızlı komutlar her modda yerelde kalır.",
                    self.ajan_modu_combo, "agent ajan claude hibrit yerel arac")

        hibrit = lambda: self.ajan_modu_combo.currentData() == "hibrit"   # noqa: E731
        self.claude_key_in = QLineEdit()
        self.claude_key_in.setPlaceholderText("sk-ant-...")
        kutu, _ = self._gizli(self.claude_key_in)
        self._satir(b, "Claude API anahtarı",
                    "Boşsa ANTHROPIC_API_KEY ortam değişkeni kullanılır. Ekran, pano ve "
                    "dosya içeriği okuyan araçlar buluta verilmez.",
                    kutu, "anthropic claude key anahtar", kosul=hibrit)
        self.claude_model_in = QLineEdit()
        self.claude_model_in.setPlaceholderText("claude-opus-5-5")
        self._satir(b, "Claude modeli", "Boş bırakırsan claude-opus-5-5.", self.claude_model_in,
                    "anthropic claude model", kosul=hibrit)

    def _ses_bolumu(self):
        b = self._bolum("ses", "🎙️", "Ses ve Mikrofon",
                        "Sesli cevap, uyandırma kelimesi ve hangi mikrofonun dinleneceği.",
                        "audio")

        self.tts_check = Anahtar()
        self._satir(b, "Cevapları sesli oku", "Masaüstünde her cevap yüksek sesle okunur.",
                    self.tts_check, "tts seslendirme konusma hoparlor", genis=False)

        self.tts_engine_combo = QComboBox()
        self.tts_engine_combo.addItem("Edge — Ahmet (doğal)", "edge")
        self.tts_engine_combo.addItem("Google (kadın sesi)", "gtts")
        self.tts_engine_combo.addItem("Windows SAPI (internetsiz)", "sapi")
        self._satir(b, "Ses motoru",
                    "Edge en doğal ses, internet ister. Windows SAPI için Türkçe ses paketi gerekir.",
                    self.tts_engine_combo, "tts edge gtts sapi ahmet ses tonu")

        self.wake_check = Anahtar()
        self._satir(b, "“Hey Ultron” ile uyandır",
                    "Uyandırma kelimesi bilgisayarda dinlenir (Vosk); ses dışarı gitmez.",
                    self.wake_check, "wake word uyandirma vosk hey", genis=False)

        # Mikrofon seçici — hoparlör kaydı (Stereo Karışımı) listede YOK, aygıt
        # ADIYLA saklanır (numara Bluetooth kulaklık takılıp çıkınca kayar).
        # Bkz. features/mic_devices.py
        self.mic_combo = QComboBox()
        self.mic_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.mic_combo.setMinimumContentsLength(14)
        self.mic_combo.addItem("Sistem varsayılanı", -1)
        for idx, ad in self._list_microphones():
            self.mic_combo.addItem(f"[{idx}] {ad}", idx)
            self._mic_adlari[idx] = ad
        self.mic_test_btn = QPushButton("Test et")
        self.mic_test_btn.setProperty("class", "secondaryBtn")
        self.mic_test_btn.setCursor(Qt.PointingHandCursor)
        self.mic_test_btn.clicked.connect(self.test_microphone)

        self.mic_uyari_lbl = QLabel("")
        self.mic_uyari_lbl.setWordWrap(True)
        self.mic_uyari_lbl.setStyleSheet(f"color: {RENKLER['uyari']}; font-size: 11px;")
        self.mic_uyari_lbl.setVisible(False)

        # Canlı seviye çubuğu: test sırasında konuştukça dolar
        self.mic_level_bar = QProgressBar()
        self.mic_level_bar.setObjectName("seviyeCubugu")
        self.mic_level_bar.setRange(0, 100)
        self.mic_level_bar.setValue(0)
        self.mic_level_bar.setTextVisible(False)
        self.mic_level_bar.setFixedHeight(8)
        self.mic_durum_lbl = self._not_etiketi()
        self._renkli(self.mic_durum_lbl, "Test et'e bas ve 3 saniye konuş — çubuk sesinle dolmalı.")

        self._satir(b, "Mikrofon",
                    "Hoparlör kaydı listede yer almaz. Seçim aygıt adıyla saklanır; Bluetooth "
                    "kulaklık takıp çıkarınca kaymaz.",
                    self._alt_alta(self._yan_yana(self.mic_combo, self.mic_test_btn),
                                   self.mic_uyari_lbl, self.mic_level_bar, self.mic_durum_lbl),
                    "mic mikrofon giris kulaklik test seviye")

    def _telefon_bolumu(self):
        b = self._bolum("telefon", "📱", "Telegram ve Telefon",
                        "Ultron'a telefondan yaz, sesli mesaj at ya da canlı konuş.",
                        "mobil iphone android", menu_adi="Telegram")

        self.tg_token_in = QLineEdit()
        self.tg_token_in.setPlaceholderText("123456:ABC-…")
        kutu, _ = self._gizli(self.tg_token_in)
        self._satir(b, "Bot token", "@BotFather'dan alınır.", kutu,
                    "telegram bot token botfather anahtar")

        self.tg_chat_in = QLineEdit()
        self.tg_chat_in.setPlaceholderText("örn. 123456789")
        self._satir(b, "Chat ID",
                    "Bota bir mesaj at, Ultron sana chat ID'ni söyler. Bot yalnız bu "
                    "sohbetten gelen komutları dinler.",
                    self.tg_chat_in, "telegram chat id kimlik yetki")

        self.tg_voice_reply_check = Anahtar()
        self._satir(b, "Sesli mesaja sesli cevap",
                    "Telegram'dan sesli mesaj atınca cevap sesli not olarak da gelir.",
                    self.tg_voice_reply_check, "telegram sesli not voice", genis=False)

        self.canli_check = Anahtar()
        self.canli_check.toggled.connect(self._bagimlilari_tazele)
        self._satir(b, "Canlı Konuş (/canli)",
                    "Telefondan Ultron'la sesli konuşma sayfası (Tailscale ile). "
                    "Kapatırsan açık bağlantı da kapanır.",
                    self.canli_check, "canli konus tailscale telefon sesli sohbet", genis=False)

        self.canli_port_in = self._port_kutusu(VARSAYILAN_CANLI_PORT)
        self._satir(b, "Canlı Konuş portu",
                    "Değiştirirsen bilgisayarda bir kez “tailscale serve --bg <yeni port>” çalıştır.",
                    self.canli_port_in, "canli konus port tailscale serve 8898")

    def _takvim_bolumu(self):
        b = self._bolum("takvim", "📅", "Takvim ve Hatırlatmalar",
                        "Takvimini okusun; etkinlik ve hatırlatmalardan önce seni uyarsın.",
                        "ajanda calendar", menu_adi="Takvim")

        self.takvim_ics_in = QLineEdit()
        self.takvim_ics_in.setPlaceholderText("https://calendar.google.com/…/basic.ics")
        kutu, _ = self._gizli(self.takvim_ics_in)
        self._satir(b, "Takvim adresi (ICS)",
                    "Google Takvim → Ayarlar → “iCal biçimindeki gizli adres”. Birden fazlaysa "
                    "virgülle ayır. Ultron yalnız okur.",
                    kutu, "google calendar ical ics abonelik")

        self.takvim_hatirlatma_in = self._sayi_kutusu(1440, " dk önce")
        self._satir(b, "Etkinlik uyarısı", "Takvimdeki etkinlikten ne kadar önce haber vereyim.",
                    self.takvim_hatirlatma_in, "takvim on uyari dakika hatirlat", genis=False)

        self.hatirlatma_on_in = self._sayi_kutusu(1440, " dk önce")
        self._satir(b, "Hatırlatma ön-uyarısı",
                    "Kurduğun hatırlatmalar için “10 dk kaldı” uyarısı.",
                    self.hatirlatma_on_in, "hatirlatma reminder on uyari dakika", genis=False)

    def _eposta_bolumu(self):
        b = self._bolum("eposta", "✉️", "E-posta",
                        "Ultron Gmail hesabından e-posta gönderebilsin.", "mail gmail smtp")

        self.smtp_user_in = QLineEdit()
        self.smtp_user_in.setPlaceholderText("ornek@gmail.com")
        self._satir(b, "Gmail adresi", "", self.smtp_user_in, "mail adres hesap")

        self.smtp_pass_in = QLineEdit()
        self.smtp_pass_in.setPlaceholderText("16 haneli uygulama şifresi")
        kutu, _ = self._gizli(self.smtp_pass_in)
        self._satir(b, "Uygulama şifresi",
                    "Normal Gmail şifren DEĞİL: Google Hesabı → Güvenlik → Uygulama şifreleri.",
                    kutu, "sifre parola password app")

    def _webhook_bolumu(self):
        b = self._bolum("webhook", "🔗", "Yerel API (Webhook)",
                        "iOS Kısayollar, Tasker ya da Home Assistant Ultron'a komut göndersin.",
                        "entegrasyon otomasyon", menu_adi="Yerel API")

        # VARSAYILAN KAPALI: bu sunucu Ultron'a komut çalıştırır; token olmadan açılmaz.
        self.webhook_check = Anahtar()
        self.webhook_check.toggled.connect(self._bagimlilari_tazele)
        self._satir(b, "Yerel HTTP API",
                    "Yalnız bu bilgisayardan (127.0.0.1) erişilir, token olmadan açılmaz.",
                    self.webhook_check, "webhook api http ios kisayollar tasker home assistant",
                    genis=False)

        self.webhook_port_in = self._port_kutusu(VARSAYILAN_WEBHOOK_PORT)
        self._satir(b, "Port", "", self.webhook_port_in, "webhook port 8899")

        self.webhook_token_in = QLineEdit()
        self.webhook_token_in.setPlaceholderText("En az 16 karakter")
        self.webhook_token_btn = QPushButton("Üret")
        self.webhook_token_btn.setProperty("class", "secondaryBtn")
        self.webhook_token_btn.setCursor(Qt.PointingHandCursor)
        self.webhook_token_btn.setToolTip("Yeni rastgele token üretir")
        self.webhook_token_btn.clicked.connect(self._webhook_token_uret)
        kutu, self.webhook_goz = self._gizli(self.webhook_token_in, self.webhook_token_btn)
        self.webhook_not_lbl = self._not_etiketi()
        self._satir(b, "Token",
                    "İstekte X-Ultron-Token başlığıyla gönderilir.",
                    self._alt_alta(kutu, self.webhook_not_lbl), "webhook token anahtar guvenlik")

    # ==================================================================
    # FORM ⇄ CONFIG
    # ==================================================================
    @staticmethod
    def _tam_sayi(deger, varsayilan: int) -> int:
        try:
            return int(deger)
        except (TypeError, ValueError):
            return varsayilan

    @staticmethod
    def _pozitif_sayi(metin, varsayilan: int) -> int:
        """Metni pozitif tam sayıya çevirir; olmuyorsa varsayılana düşer.

        ⚠️ 5 Ağu'dan (cf31002) 16 Eyl'e kadar bu metot YOKTU ama `save_settings`
        onu çağırıyordu: "Kaydet" `AttributeError` fırlatıyor, ayarlar ~6 hafta
        kaydedilemedi. `tests/test_settings_view.py` kilitliyor.
        """
        try:
            deger = int(str(metin).strip())
        except (TypeError, ValueError):
            return varsayilan
        return deger if deger > 0 else varsayilan

    def _formu_doldur(self, cfg: dict):
        """config → alanlar. Kurulumda, "Geri al"da ve sayfa açılınca (değişiklik
        yoksa) çağrılır; sonunda "kayıtlı hâl" anlık görüntüsü alınır."""
        self._kayitli = None           # dolarken değişiklik sayma

        def sec(combo, deger, varsayilan):
            i = combo.findData(deger)
            if i < 0:
                i = combo.findData(varsayilan)
            combo.setCurrentIndex(max(i, 0))

        def yazi(deger):
            return "" if deger is None else str(deger)

        sec(self.provider_combo, cfg.get("ai_provider", "ollama"), "ollama")
        self.ollama_url_in.setText(cfg.get("ollama_url") or VARSAYILAN_OLLAMA_URL)
        model = cfg.get("ollama_model") or VARSAYILAN_OLLAMA_MODELI
        i = self.ollama_model_combo.findText(model)
        if i >= 0:
            self.ollama_model_combo.setCurrentIndex(i)
        else:
            self.ollama_model_combo.setEditText(model)
        self.ollama_hazir_check.setChecked(bool(cfg.get("ollama_hazir_tut", True)))
        self.gemini_key_in.setText(yazi(cfg.get("gemini_api_key")))
        self.gemini_model_in.setText(yazi(cfg.get("gemini_model", "gemini-1.5-flash")))
        self.kobold_url_in.setText(yazi(cfg.get("kobold_url", "http://localhost:5001")))
        self.tau_url_in.setText(yazi(cfg.get("tau_backend_url")))
        self.tau_key_in.setText(yazi(cfg.get("tau_api_key")))

        self.llm_intent_check.setChecked(bool(cfg.get("llm_intent_enabled")))
        self.inisiyatif_check.setChecked(bool(cfg.get("inisiyatif_acik", True)))
        sec(self.ajan_modu_combo, cfg.get("ajan_modu", "kapali"), "kapali")
        self.claude_key_in.setText(yazi(cfg.get("claude_api_key")))
        self.claude_model_in.setText(yazi(cfg.get("claude_model")))

        self.tts_check.setChecked(bool(cfg.get("tts_enabled")))
        sec(self.tts_engine_combo, cfg.get("tts_engine", "edge"), "edge")
        self.wake_check.setChecked(bool(cfg.get("wake_enabled")))
        self._kayitli_mikrofonu_sec(cfg)

        self.tg_token_in.setText(yazi(cfg.get("telegram_token")))
        self.tg_chat_in.setText(yazi(cfg.get("telegram_chat_id")))
        self.tg_voice_reply_check.setChecked(bool(cfg.get("telegram_voice_reply", True)))
        self.canli_check.setChecked(cfg.get("canli_konus_acik", True) is not False)
        self.canli_port_in.setText(str(self._pozitif_sayi(
            cfg.get("canli_konus_port"), VARSAYILAN_CANLI_PORT)))

        ics = cfg.get("takvim_ics_url") or ""
        if isinstance(ics, (list, tuple)):
            ics = ", ".join(str(p) for p in ics)
        self.takvim_ics_in.setText(ics)
        self.takvim_hatirlatma_in.setValue(self._tam_sayi(cfg.get("takvim_hatirlatma_dk", 15), 15))
        self.hatirlatma_on_in.setValue(self._tam_sayi(cfg.get("reminder_lead_minutes", 10), 10))

        self.smtp_user_in.setText(yazi(cfg.get("smtp_user")))
        self.smtp_pass_in.setText(yazi(cfg.get("smtp_pass")))

        self.webhook_check.setChecked(bool(cfg.get("webhook_enabled", False)))
        self.webhook_port_in.setText(str(cfg.get("webhook_port", VARSAYILAN_WEBHOOK_PORT)))
        self.webhook_token_in.setText(yazi(cfg.get("webhook_token")))
        self._renkli(self.webhook_not_lbl, "")

        for goz in self._gozler:          # gösterilen şifreler yeniden gizlenir
            goz.setChecked(False)
        self._bagimlilari_tazele()
        self._ara()
        self._kayitli = self._formu_oku()
        self._durumu_yaz()

    def _formu_oku(self) -> dict:
        mic_no = self.mic_combo.currentData()
        return {
            "ai_provider": self.provider_combo.currentData(),
            "ollama_url": self.ollama_url_in.text().strip(),
            "ollama_model": self.ollama_model_combo.currentText().strip(),
            "ollama_hazir_tut": self.ollama_hazir_check.isChecked(),
            "gemini_api_key": self.gemini_key_in.text().strip(),
            "gemini_model": self.gemini_model_in.text().strip(),
            "kobold_url": self.kobold_url_in.text().strip(),
            "tau_backend_url": self.tau_url_in.text().strip(),
            "tau_api_key": self.tau_key_in.text().strip(),
            "llm_intent_enabled": self.llm_intent_check.isChecked(),
            "inisiyatif_acik": self.inisiyatif_check.isChecked(),
            "ajan_modu": self.ajan_modu_combo.currentData(),
            "claude_api_key": self.claude_key_in.text().strip(),
            # Boş bırakılırsa sağlayıcı varsayılanı (claude-opus-5-5) kullanılır.
            "claude_model": self.claude_model_in.text().strip(),
            "tts_enabled": self.tts_check.isChecked(),
            "tts_engine": self.tts_engine_combo.currentData(),
            "wake_enabled": self.wake_check.isChecked(),
            # Numara Bluetooth aygıtları takılıp çıktıkça kayar → esas olan AD.
            # Numara eski sürümler/yedek için yine yazılır.
            "mic_device_index": mic_no,
            "mic_device_name": self._mic_adlari.get(mic_no, ""),
            "telegram_token": self.tg_token_in.text().strip(),
            "telegram_chat_id": self.tg_chat_in.text().strip(),
            "telegram_voice_reply": self.tg_voice_reply_check.isChecked(),
            "canli_konus_acik": self.canli_check.isChecked(),
            "canli_konus_port": self._pozitif_sayi(self.canli_port_in.text(),
                                                   VARSAYILAN_CANLI_PORT),
            "takvim_ics_url": self.takvim_ics_in.text().strip(),
            # 0 = kapalı (calendar_tools 0'da hatırlatma kurmaz)
            "takvim_hatirlatma_dk": self.takvim_hatirlatma_in.value(),
            "reminder_lead_minutes": self.hatirlatma_on_in.value(),
            "smtp_user": self.smtp_user_in.text().strip(),
            "smtp_pass": self.smtp_pass_in.text().strip(),
            "webhook_enabled": self.webhook_check.isChecked(),
            "webhook_port": self._pozitif_sayi(self.webhook_port_in.text(),
                                               VARSAYILAN_WEBHOOK_PORT),
            "webhook_token": self.webhook_token_in.text().strip(),
        }

    # ==================================================================
    # KAYDET / GERİ AL / DEĞİŞİKLİK SAYACI
    # ==================================================================
    def degisiklik_sayisi(self) -> int:
        if self._kayitli is None:
            return 0
        simdi = self._formu_oku()
        return sum(1 for k, v in simdi.items() if self._kayitli.get(k) != v)

    def _degisti(self, *_):
        if self._kayitli is not None:
            self._durumu_yaz()

    def _durumu_yaz(self):
        n = self.degisiklik_sayisi()
        self.geri_al_btn.setEnabled(n > 0)
        if self._gecici and (n == 0 or self._gecici[1] == "hata"):
            metin, tur = self._gecici         # kayıt hatası sayacın arkasında kalmasın
        elif n:
            metin, tur = f"●  {n} değişiklik kaydedilmedi", "uyari"
        else:
            metin, tur = "✓  Tüm ayarlar kayıtlı", "bilgi"
        self.durum_lbl.setText(metin)
        self.durum_lbl.setStyleSheet(
            f"color: {RENKLER[tur]}; font-size: 12px; font-weight: 600;")

    def _gecici_mesaj(self, metin, tur):
        self._gecici = (metin, tur)
        self._durumu_yaz()
        self._mesaj_timer.start(KAYIT_MESAJI_MS)

    def _gecici_mesaji_sil(self):
        self._gecici = None
        self._durumu_yaz()

    def save_settings(self):
        yeni = dict(self.config)
        yeni.update(self._formu_oku())
        yeni.setdefault("tau_timeout", 30)
        yeni.setdefault("tau_endpoint", "/chat")
        self._kayit_hatasi = None
        self.config_saved.emit(yeni)      # pencere eşzamanlı yazar; olmazsa kayit_basarisiz()
        if self._kayit_hatasi:
            self._gecici_mesaj(f"✗  Kaydedilemedi: {self._kayit_hatasi}", "hata")
            return False
        self.config = yeni
        self._formu_doldur(yeni)
        self._gecici_mesaj("✓  Kaydedildi ve uygulandı", "tamam")
        return True

    def kayit_basarisiz(self, neden: str):
        """Pencere config.json'ı yazamazsa `config_saved` içinden çağırır."""
        self._kayit_hatasi = neden or "bilinmeyen hata"

    def geri_al(self):
        self._gecici = None
        self._formu_doldur(self.config)

    # ==================================================================
    # ARAMA, GÖRÜNÜRLÜK, MENÜ
    # ==================================================================
    def _aramaya_odaklan(self):
        self.arama_in.setFocus(Qt.ShortcutFocusReason)
        self.arama_in.selectAll()

    def _ara(self, *_):
        kelimeler = katla(self.arama_in.text()).split()
        toplam = 0
        for b in self._bolumler:
            gorunen = 0
            for s in b.satirlar:
                uygun = (s.kosul is None or s.kosul()) and all(k in s.arama for k in kelimeler)
                s.kutu.setHidden(not uygun)
                gorunen += uygun
            b.kart.setHidden(gorunen == 0)
            b.menu_ogesi.setHidden(gorunen == 0)
            toplam += gorunen

        if kelimeler and not toplam:
            self.bos_sonuc_lbl.setText(
                f"🔍  “{self.arama_in.text().strip()}” ile eşleşen ayar yok.\n"
                "Şunları dene: model, mikrofon, telegram, şifre, takvim, port")
            self.bos_sonuc_lbl.show()
        else:
            self.bos_sonuc_lbl.hide()
        if kelimeler:
            self.kaydirma.verticalScrollBar().setValue(0)
        self._isaret_timer.start()                # yerleşim oturunca menüyü işaretle

    def _bagimlilari_tazele(self, *_):
        self.canli_port_in.setEnabled(self.canli_check.isChecked())
        acik = self.webhook_check.isChecked()
        for w in (self.webhook_port_in, self.webhook_token_in, self.webhook_token_btn):
            w.setEnabled(acik)

    def _menuden_git(self, satir):
        if self._menu_programatik or not (0 <= satir < len(self._bolumler)):
            return
        sb = self.kaydirma.verticalScrollBar()
        hedef = min(max(0, self._bolumler[satir].kart.y() - 2), sb.maximum())
        self._menu_kilit = True
        self._kaydir_anim.stop()
        self._kaydir_anim.setStartValue(sb.value())
        self._kaydir_anim.setEndValue(hedef)
        self._kaydir_anim.start()

    def _kaydirma_bitti(self):
        self._menu_kilit = False

    def _kaydirinca(self, *_):
        """Kaydırdıkça menüde o an okunan bölümü işaretle."""
        if self._menu_kilit:
            return
        gorunen = [i for i, b in enumerate(self._bolumler) if not b.kart.isHidden()]
        if not gorunen:
            return
        sb = self.kaydirma.verticalScrollBar()
        secili = gorunen[0]
        for i in gorunen:
            if self._bolumler[i].kart.y() - 40 <= sb.value():
                secili = i
        if 0 < sb.maximum() <= sb.value() + 2:
            secili = gorunen[-1]          # en alttaysan son bölüm
        if self.menu.currentRow() != secili:
            self._menu_programatik = True
            self.menu.setCurrentRow(secili)
            self._menu_programatik = False

    def bolume_git(self, anahtar: str):
        """Başka ekrandan belli bir bölümü açmak için (ör. "telefon")."""
        for i, b in enumerate(self._bolumler):
            if b.anahtar == anahtar:
                self.menu.setCurrentRow(i)
                return True
        return False

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        self.menu.setVisible(self.width() >= DAR_EKRAN_PX)

    def showEvent(self, olay):
        """Sayfa her açıldığında: değişiklik yoksa formu config'ten tazele,
        Ollama model listesini yeniden çek.

        ⚠️ 22 Eyl 2026: liste yalnızca ekran KURULURKEN dolduruluyordu; kullanıcı
        `ollama pull` ile indirdiği modeli menüde göremedi. Tazeleme yerel bir HTTP
        çağrısı (~ms); Ollama kapalıysa sessizce eski liste kalır.
        """
        super().showEvent(olay)
        try:
            if self.degisiklik_sayisi() == 0:
                self._formu_doldur(self.config)
            self._populate_ollama_models(
                self.ollama_url_in.text().strip() or VARSAYILAN_OLLAMA_URL,
                self.ollama_model_combo.currentText().strip(),
            )
        except Exception as e:
            print(f"[Ayarlar] Sayfa tazelenemedi: {e}")

    # ==================================================================
    # OLLAMA MODELLERİ
    # ==================================================================
    @staticmethod
    def _list_ollama_models(url):
        """Ollama /api/tags'tan yüklü model adlarını çeker. Ulaşılamazsa boş liste."""
        models = []
        try:
            import requests
            r = requests.get(url.rstrip('/') + '/api/tags', timeout=3)
            if r.status_code == 200:
                for m in r.json().get('models', []):
                    name = m.get('name') or m.get('model')
                    if name and name not in models:
                        models.append(name)
        except Exception as e:
            print(f"[Ayarlar] Ollama model listesi alınamadı: {e}")
        return models

    def _populate_ollama_models(self, url, current, notify=False):
        """Menüyü Ollama'daki modellerle doldurur; seçili/yazılı modeli korur
        (listede yoksa da yazı olarak kalır — özel model olabilir).
        notify=True: kullanıcı 🔄'e bastı, sonuç model satırında yazar."""
        models = self._list_ollama_models(url)
        self.ollama_model_combo.clear()
        self.ollama_model_combo.addItems(models)
        if current:
            idx = self.ollama_model_combo.findText(current)
            if idx >= 0:
                self.ollama_model_combo.setCurrentIndex(idx)
            else:
                self.ollama_model_combo.setEditText(current)
        if models:
            self._renkli(self.model_bilgi_lbl,
                         f"✓ Liste yenilendi — Ollama'da {len(models)} model var."
                         if notify else f"Ollama'da {len(models)} model yüklü.",
                         "tamam" if notify else "bilgi")
        else:
            self._renkli(self.model_bilgi_lbl,
                         "⚠ Ollama'dan liste alınamadı — Ollama açık mı, adres doğru mu?",
                         "uyari")
        return models

    # ==================================================================
    # BAĞLANTI DENEMESİ (arka planda — arayüz donmaz)
    # ==================================================================
    def test_connection(self):
        prov = self.provider_combo.currentData()
        ayar = self._formu_oku()
        self.baglanti_btn.setEnabled(False)
        self._renkli(self.baglanti_lbl, "⏳ Deneniyor…", "bilgi")

        def _is():
            ok, mesaj = self.baglanti_dene(prov, ayar)
            try:
                self._baglanti_sonucu.emit(ok, mesaj)
            except RuntimeError:
                pass                          # ekran bu sırada kapandı

        threading.Thread(target=_is, daemon=True, name="AyarBaglantiTesti").start()

    def _baglanti_sonucunu_goster(self, ok, mesaj):
        self.baglanti_btn.setEnabled(True)
        self._renkli(self.baglanti_lbl, mesaj if ok else f"✗ {mesaj}", "tamam" if ok else "hata")

    @staticmethod
    def baglanti_dene(prov, ayar, get=None):
        """(başarılı mı, mesaj). Ağ çağrısı `get` ile değiştirilebilir (testler)."""
        import requests
        get = get or requests.get
        try:
            if prov == "ollama":
                url = (ayar.get("ollama_url") or VARSAYILAN_OLLAMA_URL).rstrip("/")
                r = get(url + "/api/tags", timeout=4)
                if r.status_code == 200:
                    n = len((r.json() or {}).get("models", []))
                    return True, f"✓ Ollama çalışıyor — {n} model yüklü."
                return False, f"Ollama yanıt verdi ama durum kodu {r.status_code}."
            if prov == "gemini":
                anahtar = (ayar.get("gemini_api_key") or "").strip()
                if not anahtar:
                    return False, "Önce Gemini API anahtarını gir."
                # Anahtar URL'de değil başlıkta: adres günlüklere düşebilir
                r = get("https://generativelanguage.googleapis.com/v1beta/models",
                        headers={"x-goog-api-key": anahtar}, timeout=6)
                if r.status_code == 200:
                    return True, "✓ Gemini anahtarı geçerli."
                return False, f"Gemini {r.status_code} döndü — anahtarı kontrol et."
            if prov == "kobold":
                url = (ayar.get("kobold_url") or "").rstrip("/")
                if not url:
                    return False, "Önce KoboldCPP adresini gir."
                r = get(url + "/v1/models", timeout=4)
                if r.status_code == 200:
                    return True, "✓ KoboldCPP çalışıyor."
                return False, f"KoboldCPP yanıt verdi ama durum kodu {r.status_code}."
            if prov == "tau_backend":
                url = (ayar.get("tau_backend_url") or "").strip()
                if not url:
                    return False, "Önce TAU Backend adresini gir."
                r = get(url, timeout=6)
                if r.status_code < 500:
                    return True, f"✓ Sunucuya ulaşıldı (durum {r.status_code})."
                return False, f"Sunucu {r.status_code} döndü."
            return False, "Bilinmeyen sağlayıcı."
        except requests.exceptions.Timeout:
            return False, "Zaman aşımı — sunucu cevap vermedi."
        except requests.exceptions.ConnectionError:
            return False, "Sunucuya ulaşılamadı — açık mı, adres doğru mu?"
        except Exception as e:
            return False, f"Bağlanılamadı: {str(e)[:140]}"

    # ==================================================================
    # MİKROFON
    # ==================================================================
    @staticmethod
    def _list_microphones():
        """Yalnız GERÇEK mikrofonlar (hoparlör kaydı ve varsayılan takma adı hariç)."""
        from features.mic_devices import mikrofonlari_listele
        return mikrofonlari_listele()

    def _kayitli_mikrofonu_sec(self, cfg=None):
        """Kayıtlı mikrofonu menüde seçer: önce ADA, yoksa numaraya bakar.

        Kayıtlı aygıt listede yoksa (hoparlör kaydıydı ya da şu an bağlı değil)
        "Sistem varsayılanı" seçilir ve NEDENİ uyarı satırında gösterilir —
        sessizce başka bir aygıta geçmek, kullanıcının fark edemeyeceği hatadır.
        """
        from features.mic_devices import aygit_coz, giris_aygitlari
        cfg = self.config if cfg is None else cfg
        self.mic_uyari_lbl.setText("")
        self.mic_uyari_lbl.setVisible(False)
        kayitli_ad = (cfg.get("mic_device_name") or "").strip()
        kayitli_no = cfg.get("mic_device_index", -1)

        hedef = None
        if kayitli_ad:
            hedef = next((no for no, ad in self._mic_adlari.items() if ad == kayitli_ad), None)
        elif kayitli_no not in (None, -1, ""):
            hedef = kayitli_no if kayitli_no in self._mic_adlari else None

        if hedef is not None:
            self.mic_combo.setCurrentIndex(self.mic_combo.findData(hedef))
            return

        self.mic_combo.setCurrentIndex(0)
        if not kayitli_ad and kayitli_no in (None, -1, ""):
            return  # zaten sistem varsayılanı
        try:
            _, uyari = aygit_coz(giris_aygitlari(), kayitli_ad, kayitli_no)
        except Exception:
            uyari = None
        if uyari:
            self.mic_uyari_lbl.setText(uyari)
            self.mic_uyari_lbl.setVisible(True)

    def test_microphone(self):
        """Seçili mikrofonu 3 sn dinler; seviye çubuğu CANLI dolar (arayüz donmaz)."""
        if self._mic_stream is not None:
            return  # test zaten sürüyor
        try:
            import sounddevice as sd
        except ImportError:
            self._renkli(self.mic_durum_lbl, "❌ sounddevice kurulu değil.", "hata")
            return

        device = self.mic_combo.currentData()
        device = None if device in (None, -1) else device
        self._mic_tepe_anlik = 0.0
        self._mic_tepe_max = 0.0

        def _cb(indata, frames, t, status):
            # PortAudio thread'i — yalnız sayı yazar, arayüze DOKUNMAZ
            if frames:
                # int32'ye çevir: int16'da abs(-32768) taşar ve tam kırpılmış ses 0 görünür
                tepe = float(abs(indata.astype('int32')).max()) / 32768.0
                self._mic_tepe_anlik = tepe
                if tepe > self._mic_tepe_max:
                    self._mic_tepe_max = tepe

        try:
            self._mic_stream = sd.InputStream(samplerate=16000, channels=1, dtype='int16',
                                              device=device, callback=_cb)
            self._mic_stream.start()
        except Exception as e:
            self._mic_stream = None
            self._renkli(self.mic_durum_lbl, f"❌ Mikrofon açılamadı: {e}", "hata")
            return

        self.mic_test_btn.setEnabled(False)
        self.mic_test_btn.setText("Dinliyorum…")
        self._renkli(self.mic_durum_lbl, "🎙️ Şimdi konuş (3 sn)…", "bilgi")
        self._mic_cubuk_timer.start()
        QTimer.singleShot(MIKROFON_TEST_SURESI_MS, self._mikrofon_testini_bitir)

    def _mic_cubugu_tazele(self):
        self.mic_level_bar.setValue(round(min(1.0, self._mic_tepe_anlik) * 100))

    def _mikrofon_testini_bitir(self):
        from features.mic_devices import seviye_yorumla
        self._mic_cubuk_timer.stop()
        if self._mic_stream is not None:
            try:
                self._mic_stream.stop()
                self._mic_stream.close()
            except Exception:
                pass
            self._mic_stream = None
        self.mic_level_bar.setValue(0)
        self.mic_test_btn.setEnabled(True)
        self.mic_test_btn.setText("Test et")
        _, mesaj = seviye_yorumla(self._mic_tepe_max)
        self._renkli(self.mic_durum_lbl, mesaj, "bilgi")

    # ==================================================================
    # WEBHOOK TOKEN
    # ==================================================================
    def _webhook_token_uret(self):
        """Rastgele token yazar ve GÖSTERİR (kopyalanabilsin). Kaydedince gizlenir."""
        from features.webhook_api import token_uret
        self.webhook_token_in.setText(token_uret())
        self.webhook_goz.setChecked(True)
        self._renkli(self.webhook_not_lbl,
                     "Yeni token yazıldı: kopyala, kısayola X-Ultron-Token başlığıyla ekle, "
                     "sonra Kaydet'e bas.", "uyari")

    # ------------------------------------------------------------------
    def _izlemeyi_bagla(self):
        """Her alan değişince alt çubuktaki sayaç tazelenir."""
        for w in self.findChildren(QWidget):
            if w is self.arama_in:
                continue
            if isinstance(w, QCheckBox):
                w.toggled.connect(self._degisti)
            elif isinstance(w, QComboBox):
                w.currentIndexChanged.connect(self._degisti)
                if w.isEditable():
                    w.currentTextChanged.connect(self._degisti)
            elif isinstance(w, QSpinBox):
                w.valueChanged.connect(self._degisti)
            elif isinstance(w, QLineEdit) and not isinstance(w.parent(), (QComboBox, QSpinBox)):
                w.textChanged.connect(self._degisti)
