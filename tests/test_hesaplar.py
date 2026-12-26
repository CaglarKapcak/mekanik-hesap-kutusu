import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from hesapkutu import hesaplar as H


def deger(sonuc, etiket):
    for e, v, *_ in sonuc:
        if e.startswith(etiket):
            return v
    raise KeyError(etiket)


def test_mil_saf_burulma():
    s = H.mil(40, 0, 500000, 0, 350)                 # τ = 16T/(π d³) = 39.79 MPa
    assert deger(s, "Burulma gerilmesi") == pytest.approx(39.789, rel=1e-3)
    assert deger(s, "von Mises") == pytest.approx(math.sqrt(3) * 39.789, rel=1e-3)
    assert deger(s, "Güvenlik") == pytest.approx(350 / (math.sqrt(3) * 39.789), rel=1e-3)

def test_mil_saf_egilme_ve_bos_mil():
    assert deger(H.mil(40, 0, 0, 300000, 350), "Eğilme gerilmesi") == pytest.approx(32 * 300000 / (math.pi * 40 ** 3), rel=1e-6)
    dolu, bos = H.mil(40, 0, 1e6, 0, 350), H.mil(40, 30, 1e6, 0, 350)
    assert deger(bos, "Burulma gerilmesi") > deger(dolu, "Burulma gerilmesi")
    with pytest.raises(H.HesapHatasi):
        H.mil(40, 45, 1, 1, 350)

def test_mil_burulma_acisi():
    s = H.mil(40, 0, 500000, 0, 350, G=79300, L=500)
    J = math.pi * 40 ** 4 / 32
    assert deger(s, "Burulma açısı") == pytest.approx(math.degrees(500000 * 500 / (79300 * J)), rel=1e-9)

def test_civata_m10_88():
    s = H.civata("M10", "8.8", 0.75, 0.2, 0, 0)
    assert deger(s, "Ön yükleme") == pytest.approx(0.75 * 600 * 58)                      # 26 100 N
    assert deger(s, "Sıkma torku") == pytest.approx(0.2 * 26100 * 10 / 1000)            # 52.2 N·m
    assert deger(s, "Kopma yükü") == pytest.approx(830 * 58)
    assert deger(s, "Akmaya") == pytest.approx(660 / (26100 / 58), rel=1e-9)
    with pytest.raises(H.HesapHatasi):
        H.civata("M10", "8.8", 1.5, 0.2, 0, 0)

def test_civata_kesme():
    s = H.civata("M12", "10.9", 0.5, 0.2, 0, 10000)
    assert deger(s, "Kesme gerilmesi") == pytest.approx(10000 / 84.3)

def test_yay():
    s = H.yay(2, 16, 8, 79300, 50)
    assert deger(s, "Yay sertliği") == pytest.approx(4.8401, rel=1e-3)
    assert deger(s, "Wahl") == pytest.approx((4 * 8 - 1) / (4 * 8 - 4) + 0.615 / 8, rel=1e-9)   # C=8 → 1.184
    assert deger(s, "Sehim") == pytest.approx(50 / deger(s, "Yay sertliği"))
    with pytest.raises(H.HesapHatasi):
        H.yay(5, 10, 8, 79300, 50)                                                       # C=2

def test_rulman_l10():
    s = H.rulman(14000, 3000, 1500, "Bilyalı", "90")
    assert deger(s, "L10 ömrü") == pytest.approx((14000 / 3000) ** 3)
    assert deger(s, "L10h") == pytest.approx(101.63e6 / (60 * 1500), rel=1e-3)             # ≈ 1129 saat
    assert deger(H.rulman(14000, 3000, 1500, "Makaralı", "90"), "L10 ömrü") == pytest.approx((14000 / 3000) ** (10 / 3))
    assert deger(H.rulman(14000, 3000, 1500, "Bilyalı", "99"), "Düzeltilmiş") == pytest.approx(0.25 * deger(s, "L10h"))

def test_disli():
    s = H.disli(2, 20, 60, 1500, 5, 20)
    assert deger(s, "Eksenler") == pytest.approx(80) and deger(s, "Çevrim") == pytest.approx(3)
    assert deger(s, "Çıkış devri") == pytest.approx(500)
    T1 = 5000 * 60 / (2 * math.pi * 1500)
    assert deger(s, "Giriş torku") == pytest.approx(T1) and deger(s, "Teğetsel") == pytest.approx(2 * T1 * 1000 / 40)
    assert deger(s, "Radyal") == pytest.approx(deger(s, "Teğetsel") * math.tan(math.radians(20)))
    assert any("alttan kesilme" in n for *_, n in H.disli(2, 12, 40, 1500, 5, 20))

def test_kiris_dikdortgen():
    s = H.kiris("Ortada tekil yük (N)", 1000, 1000, "Dikdörtgen", 20, 30, 210000)
    assert deger(s, "Maksimum eğilme momenti") == pytest.approx(250000)
    assert deger(s, "Maksimum eğilme gerilmesi") == pytest.approx(83.333, rel=1e-3)
    assert deger(s, "Maksimum sehim") == pytest.approx(2.2046, rel=1e-3)
    y = H.kiris("Düzgün yayılı (toplam N)", 1000, 1000, "Dikdörtgen", 20, 30, 210000)
    assert deger(y, "Maksimum eğilme momenti") == pytest.approx(125000)
    assert deger(y, "Maksimum sehim") == pytest.approx(5 * 1000 * 1e9 / (384 * 210000 * 45000), rel=1e-9)

def test_kiris_dairesel():
    s = H.kiris("Ortada tekil yük (N)", 1000, 1000, "Dairesel", 30, 0, 210000)
    assert deger(s, "Eylemsizlik") == pytest.approx(math.pi * 30 ** 4 / 64)

@pytest.mark.parametrize("b,d,k,h,beklenen", [
    ("Uzunluk", 1, "inç", "mm", 25.4), ("Kuvvet", 1, "kgf", "N", 9.80665), ("Güç", 1, "kW", "hp (mekanik)", 1.34102),
    ("Basınç / gerilme", 1, "bar", "MPa", 0.1), ("Basınç / gerilme", 14.5038, "psi", "bar", 1.0),
    ("Açısal hız", 2 * math.pi, "rad/s", "dev/dk", 60), ("Tork / moment", 1, "lbf·ft", "N·m", 1.35582),
])
def test_birim(b, d, k, h, beklenen):
    assert H.birim_cevir(b, d, k, h) == pytest.approx(beklenen, rel=1e-3)

def test_sicaklik():
    assert H.sicaklik_cevir(100, "°C", "°F") == pytest.approx(212)
    assert H.sicaklik_cevir(0, "°C", "K") == pytest.approx(273.15)
    assert H.sicaklik_cevir(-40, "°F", "°C") == pytest.approx(-40)

def test_kayit_varsayilanlari_hatasiz_calisir():
    for h in H.HESAPLAR:
        sonuc = H.hesapla(h, {})
        assert sonuc and all(math.isfinite(v) or v == math.inf for _, v, *_ in sonuc)

def test_dogrulama():
    h = H.HESAPLAR[0]
    with pytest.raises(H.HesapHatasi):
        H.hesapla(h, {"d": "abc"})
    with pytest.raises(H.HesapHatasi):
        H.hesapla(h, {"d": 0})
    with pytest.raises(H.HesapHatasi):
        H.hesapla(h, {"Sy": float("nan")})
