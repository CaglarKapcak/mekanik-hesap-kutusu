"""Mekanik hesaplar. Birimler: mm, N, MPa, N·mm, dev/dk (aksi belirtilmedikçe).

Her hesap bir `Hesap` kaydıdır: girdi tanımları + bir fonksiyon. Arayüz bu kayıtlardan otomatik form üretir.
Fonksiyonlar sözlük (anahtar → değer) alır, [(etiket, değer, birim, not)] listesi döndürür.
"""
import math
from dataclasses import dataclass, field


class HesapHatasi(ValueError):
    """Girdi geçersiz olduğunda fırlatılır; mesaj kullanıcıya gösterilir."""


@dataclass
class Girdi:
    ad: str
    etiket: str
    varsayilan: float | str = 0.0
    birim: str = ""
    secenekler: list | None = None          # doluysa açılır liste
    alt: float = 0.0                        # izin verilen en küçük değer
    ust: float = 1e12


@dataclass
class Hesap:
    ad: str
    aciklama: str
    girdiler: list
    fonksiyon: object
    notlar: str = ""


def pozitif(v, ad):
    if not v > 0:
        raise HesapHatasi(f"{ad} sıfırdan büyük olmalı.")
    return v


# ---------------------------------------------------------------- mil
def mil(d, ic_cap, T, M, Sy, G=0.0, L=0.0):
    """Dolu/boş milde birleşik burulma + eğilme: von Mises ve Tresca gerilmesi, güvenlik katsayısı."""
    pozitif(d, "Dış çap"); pozitif(Sy, "Akma dayanımı")
    if not 0 <= ic_cap < d:
        raise HesapHatasi("İç çap 0 ile dış çap arasında olmalı.")
    I = math.pi * (d ** 4 - ic_cap ** 4) / 64           # eylemsizlik momenti
    J = 2 * I                                           # kutupsal
    W = I / (d / 2)
    tau = T * (d / 2) / J
    sigma = M / W
    vm = math.sqrt(sigma ** 2 + 3 * tau ** 2)
    tresca = math.sqrt(sigma ** 2 + 4 * tau ** 2)
    sonuc = [("Eğilme gerilmesi σ", sigma, "MPa", ""), ("Burulma gerilmesi τ", tau, "MPa", ""),
             ("von Mises eşdeğer gerilme", vm, "MPa", "σ' = √(σ² + 3τ²)"), ("Tresca eşdeğer gerilme", tresca, "MPa", "√(σ² + 4τ²)"),
             ("Güvenlik katsayısı (von Mises)", Sy / vm if vm > 0 else math.inf, "", "n = Sy / σ'"),
             ("Alan eylemsizlik momenti I", I, "mm⁴", ""), ("Kutupsal eylemsizlik J", J, "mm⁴", "")]
    if G > 0 and L > 0 and J > 0:
        sonuc.append(("Burulma açısı", math.degrees(T * L / (G * J)), "derece", "θ = T·L/(G·J)"))
    return sonuc


# ------------------------------------------------------------------ cıvata
CIVATA_ALANI = {"M5": 14.2, "M6": 20.1, "M8": 36.6, "M10": 58.0, "M12": 84.3, "M14": 115, "M16": 157,
                "M20": 245, "M24": 353, "M30": 561}                   # gerilme alanı At (mm²), kaba diş
CIVATA_CAPI = {"M5": 5, "M6": 6, "M8": 8, "M10": 10, "M12": 12, "M14": 14, "M16": 16, "M20": 20, "M24": 24, "M30": 30}
SINIFLAR = {"4.6": (400, 240, 225), "4.8": (420, 340, 310), "5.8": (520, 420, 380), "8.8": (830, 660, 600),
            "10.9": (1040, 940, 830), "12.9": (1220, 1100, 970)}       # (Sut, Sy, Sp) MPa — ISO 898-1 tipik değerler


def civata(olcu, sinif, onyuk_orani, K, dis_kuvvet, kesme):
    """Ön yükleme, sıkma torku, çekme ve kesme güvenlik katsayıları (ISO 898-1 kalite sınıfı değerleriyle)."""
    At, d = CIVATA_ALANI[olcu], CIVATA_CAPI[olcu]
    Sut, Sy, Sp = SINIFLAR[sinif]
    if not 0 < onyuk_orani <= 1:
        raise HesapHatasi("Ön yük oranı 0–1 arasında olmalı (örn. 0.75).")
    pozitif(K, "Sürtünme katsayısı K")
    Fi = onyuk_orani * Sp * At                              # ön yükleme (N)
    T = K * Fi * d / 1000                                   # N·m
    cekme = (Fi + dis_kuvvet) / At
    tau = kesme / At if kesme else 0.0
    sonuc = [("Gerilme alanı At", At, "mm²", ""), ("Kanıt dayanımı Sp", Sp, "MPa", f"sınıf {sinif}"),
             ("Ön yükleme Fi", Fi, "N", f"{onyuk_orani:.0%} · Sp · At"), ("Sıkma torku", T, "N·m", "T = K·Fi·d"),
             ("Çekme gerilmesi (ön yük + dış)", cekme, "MPa", ""),
             ("Akmaya güvenlik katsayısı", Sy / cekme if cekme > 0 else math.inf, "", "Sy / σ"),
             ("Kopma yükü", Sut * At, "N", "Sut · At")]
    if kesme:
        sonuc.append(("Kesme gerilmesi", tau, "MPa", "F / At (diş kesitinden)"))
        sonuc.append(("Kesmeye güvenlik katsayısı", 0.577 * Sy / tau if tau > 0 else math.inf, "", "0.577·Sy / τ"))
    return sonuc


# --------------------------------------------------------------------- yay
YAY_G = {"Yay çeliği (müzik teli / SH)": 79300, "Paslanmaz çelik 302": 69000, "Fosfor bronzu": 41400}


def yay(d, D, n, G, F, L0=0.0, Ssy=0.0):
    """Helisel silindirik basma yayı: sertlik, Wahl faktörü, kayma gerilmesi, sehim."""
    pozitif(d, "Tel çapı"); pozitif(D, "Ortalama sarım çapı"); pozitif(n, "Aktif sarım sayısı"); pozitif(G, "G")
    C = D / d
    if C < 3:
        raise HesapHatasi("Yay indeksi C = D/d en az 3 olmalı (imalat için tipik 4–12).")
    k = G * d ** 4 / (8 * D ** 3 * n)
    Kw = (4 * C - 1) / (4 * C - 4) + 0.615 / C
    tau = 8 * F * D * Kw / (math.pi * d ** 3)
    sonuc = [("Yay indeksi C", C, "", "D/d"), ("Yay sertliği k", k, "N/mm", "G·d⁴ / (8·D³·n)"),
             ("Wahl düzeltme faktörü Kw", Kw, "", "(4C−1)/(4C−4) + 0.615/C"),
             ("Kayma gerilmesi τ", tau, "MPa", "8·F·D·Kw / (π·d³)"), ("Sehim", F / k, "mm", "δ = F/k")]
    if Ssy > 0:
        sonuc.append(("Güvenlik katsayısı", Ssy / tau if tau > 0 else math.inf, "", "Ssy / τ"))
    if L0 > 0:
        sonuc.append(("Yük altındaki boy", L0 - F / k, "mm", ""))
    return sonuc


# ------------------------------------------------------------------ rulman
def rulman(C, P, devir, tip, guvenilirlik):
    """Nominal L10 ömrü ve düzeltilmiş ömür (güvenilirlik katsayısı a1)."""
    pozitif(C, "Dinamik yük sayısı C"); pozitif(P, "Eşdeğer yük P"); pozitif(devir, "Devir")
    p = 3.0 if tip == "Bilyalı" else 10 / 3
    L10 = (C / P) ** p                                        # milyon devir
    a1 = {"90": 1.0, "95": 0.64, "96": 0.55, "97": 0.47, "98": 0.37, "99": 0.25}[guvenilirlik]
    saat = L10 * 1e6 / (60 * devir)
    return [("L10 ömrü", L10, "milyon devir", f"(C/P)^{p:.3g}"), ("L10h ömrü", saat, "saat", "L10·10⁶ / (60·n)"),
            (f"Düzeltilmiş ömür (güvenilirlik %{guvenilirlik})", saat * a1, "saat", f"a1 = {a1}"),
            ("C / P oranı", C / P, "", "genelde ≥ 3 istenir")]


# ------------------------------------------------------------------- dişli
def disli(m, z1, z2, n1, P_kW, aci):
    """Düz dişli çifti: geometri, çevrim, hız, tork, kuvvetler."""
    pozitif(m, "Modül"); pozitif(n1, "Giriş devri"); pozitif(P_kW, "Güç")
    if z1 < 6 or z2 < 6:
        raise HesapHatasi("Diş sayısı en az 6 olmalı.")
    d1, d2 = m * z1, m * z2
    i = z2 / z1
    v = math.pi * d1 * n1 / 60000                           # m/s
    T1 = P_kW * 1e3 * 60 / (2 * math.pi * n1)               # N·m
    Ft = 2 * T1 * 1000 / d1                                 # N
    Fr = Ft * math.tan(math.radians(aci))
    zmin = 2 / math.sin(math.radians(aci)) ** 2
    s = [("Bölüm dairesi çapı d1", d1, "mm", "m·z1"), ("Bölüm dairesi çapı d2", d2, "mm", "m·z2"),
         ("Eksenler arası mesafe", (d1 + d2) / 2, "mm", ""), ("Çevrim oranı i", i, "", "z2/z1"),
         ("Çıkış devri", n1 / i, "dev/dk", ""), ("Çevre hızı", v, "m/s", ""),
         ("Giriş torku T1", T1, "N·m", ""), ("Çıkış torku T2", T1 * i, "N·m", "verimsiz (η=1)"),
         ("Teğetsel kuvvet Ft", Ft, "N", ""), ("Radyal kuvvet Fr", Fr, "N", "Ft·tan(α)"),
         ("Diş üstü çapı da1", d1 + 2 * m, "mm", ""), ("Diş dibi çapı df1", d1 - 2.5 * m, "mm", "")]
    if z1 < zmin:
        s.append(("Uyarı: diş sayısı z1", z1, "", f"z < {zmin:.1f}: alttan kesilme riski"))
    return s


# ------------------------------------------------------------------- kiriş
def kiris(durum, L, F, kesit, b, h, E):
    """Basit mesnetli kiriş (tekil orta yük ya da düzgün yayılı yük) — dikdörtgen/dairesel kesit."""
    pozitif(L, "Boy"); pozitif(E, "Elastisite modülü")
    if kesit == "Dikdörtgen":
        pozitif(b, "Genişlik b"); pozitif(h, "Yükseklik h"); I = b * h ** 3 / 12; c = h / 2
    else:
        pozitif(b, "Çap"); I = math.pi * b ** 4 / 64; c = b / 2
    if durum == "Ortada tekil yük (N)":
        M, sehim, R = F * L / 4, F * L ** 3 / (48 * E * I), F / 2
    else:                                                    # F = toplam yayılı yük (N)
        M, sehim, R = F * L / 8, 5 * F * L ** 3 / (384 * E * I), F / 2
    sigma = M * c / I
    return [("Mesnet tepkisi (her biri)", R, "N", ""), ("Maksimum eğilme momenti", M, "N·mm", ""),
            ("Eylemsizlik momenti I", I, "mm⁴", ""), ("Maksimum eğilme gerilmesi", sigma, "MPa", "σ = M·c/I"),
            ("Maksimum sehim", sehim, "mm", ""), ("L / sehim", L / sehim if sehim else math.inf, "", "genelde ≥ 300")]


# -------------------------------------------------------- birim dönüştürücü
BIRIMLER = {
    "Uzunluk": {"mm": 1.0, "cm": 10.0, "m": 1000.0, "inç": 25.4, "ft": 304.8, "µm": 1e-3},
    "Kuvvet": {"N": 1.0, "kN": 1000.0, "kgf": 9.80665, "lbf": 4.4482216152605},
    "Basınç / gerilme": {"Pa": 1.0, "kPa": 1e3, "MPa": 1e6, "bar": 1e5, "atm": 101325.0, "psi": 6894.757293168, "kgf/cm²": 98066.5},
    "Tork / moment": {"N·m": 1.0, "N·mm": 1e-3, "kgf·m": 9.80665, "lbf·ft": 1.3558179483314, "lbf·in": 0.112984829},
    "Güç": {"W": 1.0, "kW": 1e3, "hp (mekanik)": 745.69987158227, "PS (beygir)": 735.49875},
    "Açısal hız": {"dev/dk": 1.0, "rad/s": 60 / (2 * math.pi), "Hz": 60.0, "derece/s": 60 / 360},
    "Kütle": {"kg": 1.0, "g": 1e-3, "ton": 1e3, "lb": 0.45359237},
}


def birim_cevir(buyukluk, deger, kaynak, hedef):
    tablo = BIRIMLER[buyukluk]
    return deger * tablo[kaynak] / tablo[hedef]


def sicaklik_cevir(deger, kaynak, hedef):
    c = {"°C": deger, "K": deger - 273.15, "°F": (deger - 32) * 5 / 9}[kaynak]
    return {"°C": c, "K": c + 273.15, "°F": c * 9 / 5 + 32}[hedef]


# ------------------------------------------------------------------- kayıt
HESAPLAR = [
    Hesap("Mil (burulma + eğilme)", "Dolu ya da boş milde birleşik yükleme; von Mises / Tresca güvenlik katsayısı.", [
        Girdi("d", "Dış çap", 40, "mm"), Girdi("ic_cap", "İç çap (dolu mil için 0)", 0, "mm"),
        Girdi("T", "Burulma momenti", 500000, "N·mm"), Girdi("M", "Eğilme momenti", 300000, "N·mm"),
        Girdi("Sy", "Akma dayanımı Sy", 350, "MPa"), Girdi("G", "Kayma modülü G (isteğe bağlı)", 79300, "MPa"),
        Girdi("L", "Mil boyu (burulma açısı için)", 500, "mm")], mil),
    Hesap("Cıvata bağlantısı", "Ön yükleme, sıkma torku ve çekme/kesme güvenliği (ISO 898-1 sınıf değerleri).", [
        Girdi("olcu", "Cıvata ölçüsü (kaba diş)", "M10", "", list(CIVATA_ALANI)),
        Girdi("sinif", "Mukavemet sınıfı", "8.8", "", list(SINIFLAR)),
        Girdi("onyuk_orani", "Ön yük oranı (Fi / Sp·At)", 0.75, "", alt=0.01, ust=1),
        Girdi("K", "Sürtünme (tork) katsayısı K", 0.2, ""), Girdi("dis_kuvvet", "Dış eksenel kuvvet", 5000, "N"),
        Girdi("kesme", "Kesme kuvveti", 0, "N")], civata),
    Hesap("Basma yayı", "Helisel silindirik basma yayı: sertlik, Wahl faktörü, gerilme, sehim.", [
        Girdi("d", "Tel çapı d", 2.0, "mm"), Girdi("D", "Ortalama sarım çapı D", 16, "mm"),
        Girdi("n", "Aktif sarım sayısı", 8, ""), Girdi("G", "Kayma modülü G", 79300, "MPa"),
        Girdi("F", "Yük F", 50, "N"), Girdi("L0", "Serbest boy (isteğe bağlı)", 60, "mm"),
        Girdi("Ssy", "Kayma akma dayanımı (isteğe bağlı)", 800, "MPa")], yay),
    Hesap("Rulman ömrü", "ISO 281 nominal L10 ve güvenilirlik düzeltmeli ömür.", [
        Girdi("C", "Dinamik yük sayısı C", 14000, "N"), Girdi("P", "Eşdeğer dinamik yük P", 3000, "N"),
        Girdi("devir", "Devir", 1500, "dev/dk"), Girdi("tip", "Rulman tipi", "Bilyalı", "", ["Bilyalı", "Makaralı"]),
        Girdi("guvenilirlik", "Güvenilirlik %", "90", "", ["90", "95", "96", "97", "98", "99"])], rulman),
    Hesap("Düz dişli çifti", "Geometri, çevrim, hız, tork ve kuvvetler.", [
        Girdi("m", "Modül m", 2, "mm"), Girdi("z1", "Pinyon diş sayısı z1", 20, ""), Girdi("z2", "Çark diş sayısı z2", 60, ""),
        Girdi("n1", "Pinyon devri", 1500, "dev/dk"), Girdi("P_kW", "İletilen güç", 5, "kW"), Girdi("aci", "Basınç açısı", 20, "derece")], disli),
    Hesap("Basit mesnetli kiriş", "Orta tekil yük ya da yayılı yük: moment, gerilme, sehim.", [
        Girdi("durum", "Yükleme", "Ortada tekil yük (N)", "", ["Ortada tekil yük (N)", "Düzgün yayılı (toplam N)"]),
        Girdi("L", "Boy L", 1000, "mm"), Girdi("F", "Yük (toplam)", 1000, "N"),
        Girdi("kesit", "Kesit", "Dikdörtgen", "", ["Dikdörtgen", "Dairesel"]),
        Girdi("b", "Genişlik b (dairesel için çap)", 20, "mm"), Girdi("h", "Yükseklik h", 30, "mm"),
        Girdi("E", "Elastisite modülü E", 210000, "MPa")], kiris),
]


def hesapla(hesap: Hesap, degerler: dict):
    """Girdi sözlüğünü doğrulayıp hesabı çalıştırır. Hata durumunda HesapHatasi fırlatır."""
    temiz = {}
    for g in hesap.girdiler:
        v = degerler.get(g.ad, g.varsayilan)
        if g.secenekler is None:
            try:
                v = float(v)
            except (TypeError, ValueError):
                raise HesapHatasi(f"'{g.etiket}' için geçerli bir sayı girin.")
            if not math.isfinite(v):
                raise HesapHatasi(f"'{g.etiket}' sonlu bir sayı olmalı.")
            if v < g.alt:
                raise HesapHatasi(f"'{g.etiket}' en az {g.alt:g} olmalı.")
            if v > g.ust:
                raise HesapHatasi(f"'{g.etiket}' en çok {g.ust:g} olabilir.")
        temiz[g.ad] = v
    try:
        return hesap.fonksiyon(**temiz)
    except ZeroDivisionError:
        raise HesapHatasi("Girdilerden biri sıfır olduğu için hesaplanamadı.")
