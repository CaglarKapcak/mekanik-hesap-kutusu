import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import pytest
pytest.importorskip("PySide6")
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QFileDialog
from hesapkutu.arayuz import AnaPencere, uygulama_olustur


@pytest.fixture
def pencere(tmp_path):
    app = uygulama_olustur(); p = AnaPencere(QSettings(str(tmp_path / "a.ini"), QSettings.IniFormat)); p.show()
    yield p
    p.close(); app.processEvents()


def test_tum_sekmeler_hesaplar(pencere):
    assert pencere.sekmeler.count() == 7
    for s in pencere.hesap_sekmeleri:
        assert s.tablo.rowCount() > 0 and s.l_hata.text() == ""


def test_hata_mesaji_ve_duzelme(pencere):
    mil = pencere.hesap_sekmeleri[0]
    mil.alanlar["d"].setText("abc"); assert mil.hesapla() is False and "geçerli" in mil.l_hata.text()
    mil.alanlar["d"].setText("40,5"); assert mil.hesapla() is True            # virgüllü ondalık kabul
    mil.alanlar["T"].setText("5e8"); mil.hesapla()
    assert any("⚠" in (mil.tablo.item(i, 3).text()) for i in range(mil.tablo.rowCount()))   # güvenlik <1 uyarısı


def test_kopyala_ve_kaydet(pencere, tmp_path, monkeypatch):
    s = pencere.hesap_sekmeleri[3]
    s.kopyala(); assert "L10" in QApplication.clipboard().text()
    y = str(tmp_path / "r.csv"); monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (y, ""))
    s.kaydet(); assert "L10 ömrü" in open(y, encoding="utf-8-sig").read()


def test_birim_sekmesi(pencere):
    b = pencere.birim
    b.e_deger.setText("1"); b.c_kaynak.setCurrentText("mm"); b.c_hedef.setCurrentText("inç")
    assert "0.0394" in b.l_sonuc.text()
    b.c_bq.setCurrentText("Sıcaklık"); b.e_deger.setText("100"); b.c_kaynak.setCurrentText("°C"); b.c_hedef.setCurrentText("°F")
    assert "212" in b.l_sonuc.text()


def test_ayar_kalicilik(tmp_path):
    app = uygulama_olustur(); yol = str(tmp_path / "k.ini")
    p = AnaPencere(QSettings(yol, QSettings.IniFormat)); p.hesap_sekmeleri[0].alanlar["d"].setText("55"); p.hesap_sekmeleri[0].hesapla(); p.close()
    p2 = AnaPencere(QSettings(yol, QSettings.IniFormat))
    assert p2.hesap_sekmeleri[0].alanlar["d"].text() == "55"; p2.close()
