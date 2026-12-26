<p align="center"><img src="assets/logo.png" width="120" alt="HesapKutu"></p>

# HesapKutu — Mekanik Hesap Kutusu

Makine tasarımında sık yapılan hesapları tek pencerede toplayan masaüstü uygulaması. Python + PySide6, ek bağımlılık yok.

![HesapKutu](docs/civata.png)

## Hesaplar
| Sekme | Ne hesaplar |
|---|---|
| Mil | Dolu/boş milde burulma + eğilme, von Mises ve Tresca gerilmesi, güvenlik katsayısı, burulma açısı |
| Cıvata bağlantısı | M5–M30, ISO 898-1 sınıfları (4.6 … 12.9): ön yükleme, sıkma torku, çekme/kesme güvenliği, kopma yükü |
| Basma yayı | Sertlik, Wahl faktörü, kayma gerilmesi, sehim, yük altı boy, güvenlik katsayısı |
| Rulman ömrü | L10, L10h, güvenilirlik düzeltmeli ömür (bilyalı / makaralı) |
| Düz dişli çifti | Çaplar, eksen mesafesi, çevrim, hız, tork, teğetsel/radyal kuvvet, alttan kesilme uyarısı |
| Basit mesnetli kiriş | Orta tekil / yayılı yük: moment, gerilme, sehim (dikdörtgen/dairesel kesit) |
| Birim dönüştürücü | Uzunluk, kuvvet, basınç, tork, güç, açısal hız, kütle, sıcaklık |

Girdiler hatalıysa anlaşılır bir uyarı çıkar; son girilen değerler hatırlanır; sonuçlar panoya kopyalanır ya da CSV'ye kaydedilir.
Güvenlik katsayısı 1'in altındaysa kırmızı uyarı verilir.

## Kurulum
    python -m pip install -r requirements.txt
    python -m hesapkutu

## Test
    python -m pip install pytest
    python -m pytest tests -q
Hesaplar elle doğrulanmış sayılarla sınanır (örn. Ø40 mil 500 N·m → τ = 39.79 MPa, M10 8.8 cıvata Fi = 26.1 kN,
6205 tipi yük oranlarıyla L10, orta yüklü kirişte sehim 2.20 mm).

> Eğitim ve ön tasarım içindir. Yorulma, gerilme yığılması, dinamik etkiler ve standart güvenlik katsayıları dahil değildir;
> kritik tasarımlar için ilgili standart ve bağımsız kontrol esas alınmalıdır.
