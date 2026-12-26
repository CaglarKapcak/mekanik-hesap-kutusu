"""HesapKutu arayüzü: her hesap için otomatik form + sonuç tablosu, birim dönüştürücü."""
import csv
import math
from datetime import datetime

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from . import __version__, hesaplar as H

STIL = """
QWidget { font-size: 13px; }
QPushButton { padding: 6px 14px; }
QPushButton#birincil { background: #b45309; color: white; border-radius: 4px; }
QPushButton#birincil:hover { background: #d06a0f; }
QHeaderView::section { background: #78350f; color: white; padding: 5px; border: 0; font-weight: 600; }
QGroupBox { font-weight: 600; margin-top: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
"""


def uygulama_olustur():
    app = QApplication.instance()
    if app is None:
        app = QApplication([]); app.setStyle("Fusion"); app.setStyleSheet(STIL)
    return app


def sayi_bicimi(v):
    if v == math.inf:
        return "∞"
    if v != v:
        return "—"
    if v != 0 and (abs(v) >= 1e7 or abs(v) < 1e-3):
        return f"{v:.4e}"
    return f"{v:,.4f}".rstrip("0").rstrip(".").replace(",", " ") if abs(v) < 1e5 else f"{v:,.1f}".replace(",", " ")


class HesapSekmesi(QWidget):
    def __init__(self, hesap: H.Hesap, ayarlar: QSettings):
        super().__init__()
        self.hesap, self.ayarlar = hesap, ayarlar
        self.alanlar = {}
        form = QFormLayout()
        for g in hesap.girdiler:
            if g.secenekler:
                w = QComboBox(); w.addItems([str(s) for s in g.secenekler])
                w.setCurrentText(str(self.ayarlar.value(f"{hesap.ad}/{g.ad}", g.varsayilan)))
                w.currentIndexChanged.connect(lambda *_: self.hesapla())
            else:
                w = QLineEdit(str(self.ayarlar.value(f"{hesap.ad}/{g.ad}", g.varsayilan)))
                w.setAlignment(Qt.AlignRight); w.returnPressed.connect(self.hesapla)
                w.editingFinished.connect(self.hesapla)
            self.alanlar[g.ad] = w
            satir = QHBoxLayout(); satir.addWidget(w, 1)
            if g.birim:
                b = QLabel(g.birim); b.setMinimumWidth(52); b.setStyleSheet("color:#666"); satir.addWidget(b)
            form.addRow(g.etiket + ":", satir)
        kutu = QGroupBox("Girdiler"); kutu.setLayout(form); kutu.setFixedWidth(430)
        self.l_hata = QLabel(""); self.l_hata.setWordWrap(True); self.l_hata.setStyleSheet("color:#b3261e; font-weight:600")
        b_hesap = QPushButton("Hesapla"); b_hesap.setObjectName("birincil"); b_hesap.clicked.connect(self.hesapla)
        self.tablo = QTableWidget(0, 4); self.tablo.setHorizontalHeaderLabels(["Sonuç", "Değer", "Birim", "Formül / not"])
        self.tablo.verticalHeader().setVisible(False); self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setAlternatingRowColors(True); self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        h = self.tablo.horizontalHeader(); h.setSectionResizeMode(0, QHeaderView.Stretch); h.setSectionResizeMode(3, QHeaderView.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents); h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        b_kopya = QPushButton("Sonuçları kopyala"); b_kopya.clicked.connect(self.kopyala)
        b_kaydet = QPushButton("CSV olarak kaydet…"); b_kaydet.clicked.connect(self.kaydet)
        sol = QVBoxLayout(); sol.addWidget(kutu); sol.addWidget(b_hesap); sol.addWidget(self.l_hata); sol.addStretch()
        sag = QVBoxLayout(); a = QLabel(hesap.aciklama); a.setStyleSheet("color:#555"); a.setWordWrap(True)
        sag.addWidget(a); sag.addWidget(self.tablo, 1)
        alt = QHBoxLayout(); alt.addWidget(b_kopya); alt.addWidget(b_kaydet); alt.addStretch(); sag.addLayout(alt)
        lay = QHBoxLayout(self); lay.addLayout(sol); lay.addLayout(sag, 1)
        self.sonuc = []
        self.hesapla()

    def girdiler(self):
        d = {}
        for g in self.hesap.girdiler:
            w = self.alanlar[g.ad]
            d[g.ad] = w.currentText() if g.secenekler else w.text().strip().replace(",", ".")
        return d

    def hesapla(self):
        d = self.girdiler()
        try:
            self.sonuc = H.hesapla(self.hesap, d)
        except H.HesapHatasi as e:
            self.l_hata.setText(str(e)); return False
        self.l_hata.setText("")
        for k, v in d.items():
            self.ayarlar.setValue(f"{self.hesap.ad}/{k}", v)
        self.tablo.setRowCount(len(self.sonuc))
        for i, (etiket, deger, birim, not_) in enumerate(self.sonuc):
            hs = [QTableWidgetItem(etiket), QTableWidgetItem(sayi_bicimi(deger)), QTableWidgetItem(birim), QTableWidgetItem(not_)]
            hs[1].setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            f = hs[1].font(); f.setBold(True); hs[1].setFont(f)
            if etiket.startswith("Uyarı"):
                for h in hs:
                    h.setForeground(QColor("#b3261e"))
            if "Güvenlik katsayısı" in etiket or "güvenlik katsayısı" in etiket:
                kritik = deger < 1.0
                hs[1].setForeground(QColor("#b3261e" if kritik else "#1b7f3b"))
                if kritik:
                    hs[3].setText((not_ + "  ").lstrip() + "⚠ 1'in altında: yetersiz")
            for j, h in enumerate(hs):
                self.tablo.setItem(i, j, h)
        return True

    def metin(self):
        sat = [f"{self.hesap.ad} — {datetime.now():%d.%m.%Y %H:%M}", "", "Girdiler:"]
        for g in self.hesap.girdiler:
            sat.append(f"  {g.etiket}: {self.girdiler()[g.ad]} {g.birim}".rstrip())
        sat += ["", "Sonuçlar:"] + [f"  {e}: {sayi_bicimi(v)} {b}".rstrip() for e, v, b, _ in self.sonuc]
        return "\n".join(sat)

    def kopyala(self):
        QApplication.clipboard().setText(self.metin())

    def kaydet(self):
        yol, _ = QFileDialog.getSaveFileName(self, "Kaydet", f"{self.hesap.ad.split()[0].lower()}_hesap.csv", "CSV (*.csv)")
        if not yol:
            return
        with open(yol, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Girdi", "Değer", "Birim"])
            d = self.girdiler()
            for g in self.hesap.girdiler:
                w.writerow([g.etiket, d[g.ad], g.birim])
            w.writerow([]); w.writerow(["Sonuç", "Değer", "Birim", "Not"])
            for e, v, b, n in self.sonuc:
                w.writerow([e, repr(v) if v != math.inf else "sonsuz", b, n])


class BirimSekmesi(QWidget):
    def __init__(self):
        super().__init__()
        self.c_bq = QComboBox(); self.c_bq.addItems(list(H.BIRIMLER) + ["Sıcaklık"])
        self.e_deger = QLineEdit("1"); self.e_deger.setAlignment(Qt.AlignRight)
        self.c_kaynak, self.c_hedef = QComboBox(), QComboBox()
        self.tablo = QTableWidget(0, 2); self.tablo.setHorizontalHeaderLabels(["Birim", "Değer"])
        self.tablo.verticalHeader().setVisible(False); self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.horizontalHeader().setStretchLastSection(True)
        self.l_sonuc = QLabel(""); self.l_sonuc.setStyleSheet("font-size:20px; font-weight:700; color:#b45309")
        form = QFormLayout()
        form.addRow("Büyüklük:", self.c_bq); form.addRow("Değer:", self.e_deger)
        form.addRow("Kaynak birim:", self.c_kaynak); form.addRow("Hedef birim:", self.c_hedef)
        kutu = QGroupBox("Dönüştürücü"); kl = QVBoxLayout(kutu); kl.addLayout(form); kl.addWidget(self.l_sonuc); kl.addStretch()
        kutu.setFixedWidth(430)
        t = QGroupBox("Tüm birimlerde"); tl = QVBoxLayout(t); tl.addWidget(self.tablo)
        lay = QHBoxLayout(self); lay.addWidget(kutu); lay.addWidget(t, 1)
        self.c_bq.currentIndexChanged.connect(self.birimleri_doldur)
        for w in (self.c_kaynak, self.c_hedef):
            w.currentIndexChanged.connect(self.hesapla)
        self.e_deger.textChanged.connect(self.hesapla)
        self.birimleri_doldur()

    def birimler(self):
        b = self.c_bq.currentText()
        return ["°C", "K", "°F"] if b == "Sıcaklık" else list(H.BIRIMLER[b])

    def birimleri_doldur(self):
        for w in (self.c_kaynak, self.c_hedef):
            w.blockSignals(True); w.clear(); w.addItems(self.birimler()); w.blockSignals(False)
        self.c_hedef.setCurrentIndex(1 if self.c_hedef.count() > 1 else 0)
        self.hesapla()

    def cevir(self, v, k, h):
        return H.sicaklik_cevir(v, k, h) if self.c_bq.currentText() == "Sıcaklık" else H.birim_cevir(self.c_bq.currentText(), v, k, h)

    def hesapla(self):
        try:
            v = float(self.e_deger.text().replace(",", "."))
        except ValueError:
            self.l_sonuc.setText("—"); self.tablo.setRowCount(0); return
        k, h = self.c_kaynak.currentText(), self.c_hedef.currentText()
        if not k or not h:
            return
        self.l_sonuc.setText(f"{sayi_bicimi(v)} {k} = {sayi_bicimi(self.cevir(v, k, h))} {h}")
        bs = self.birimler(); self.tablo.setRowCount(len(bs))
        for i, b in enumerate(bs):
            self.tablo.setItem(i, 0, QTableWidgetItem(b)); self.tablo.setItem(i, 1, QTableWidgetItem(sayi_bicimi(self.cevir(v, k, b))))


class AnaPencere(QMainWindow):
    def __init__(self, ayarlar=None):
        super().__init__()
        self.setWindowTitle(f"HesapKutu — Mekanik Hesap Kutusu  v{__version__}")
        self.resize(1200, 700)
        self.ayarlar = ayarlar or QSettings("HesapKutu", "HesapKutu")
        self.sekmeler = QTabWidget()
        self.hesap_sekmeleri = []
        for h in H.HESAPLAR:
            s = HesapSekmesi(h, self.ayarlar); self.hesap_sekmeleri.append(s)
            self.sekmeler.addTab(s, h.ad.split(" (")[0])
        self.birim = BirimSekmesi(); self.sekmeler.addTab(self.birim, "Birim dönüştürücü")
        self.setCentralWidget(self.sekmeler)
        self.statusBar().showMessage("Eğitim ve ön tasarım içindir; kritik tasarımlarda standart ve kontrol hesabı esas alınmalıdır.")
        m = self.menuBar().addMenu("&Dosya")
        a = QAction("Çıkış", self); a.triggered.connect(self.close); m.addAction(a)
        y = self.menuBar().addMenu("&Yardım")
        a = QAction("Varsayımlar", self); a.triggered.connect(self.varsayimlar); y.addAction(a)

    def varsayimlar(self):
        QMessageBox.information(self, "Varsayımlar", "• Birimler: mm, N, MPa, N·mm (aksi belirtilmedikçe).\n"
                                "• Mil: statik birleşik yükleme; yorulma ve gerilme yığılması dahil değildir.\n"
                                "• Cıvata: ISO 898-1 tipik dayanım değerleri; kaba diş gerilme alanları.\n"
                                "• Yay: statik gerilme; yorulma ve burkulma kontrolü yoktur.\n"
                                "• Rulman: ISO 281 nominal ömür; a1 güvenilirlik katsayısı.\n"
                                "• Dişli: verimsiz (η=1) kuvvet hesabı; diş dibi/yüzey dayanımı hesaplanmaz.\n"
                                "• Kiriş: doğrusal elastik, küçük sehim, basit mesnet.")
