"""Deney: frekans analiziyle kirma basarisinin metin uzunluguna ve dil tablosuna gore degisimi.

Her deneme: kaynak metinden (Turkce / Ingilizce, tekrarsiz) rastgele bir pencere secilir,
rastgele anahtarla sifrelenir, anahtar bilinmeden kirilmaya calisilir. Basari = anahtarin
tam olarak bulunmasi. Sonuc: deney_sonuclar.csv
"""
import csv
import os
import random

import klasik
from benchmark import UZUN_EN, UZUN_TR

DENEME = 200
TOHUM = 2026  # tekrarlanabilirlik icin sabit


def pencere(metin, n, rnd):
    t = klasik.temizle(metin)
    b = rnd.randrange(0, len(t) - n + 1)
    return t[b:b + n]


def main():
    rnd = random.Random(TOHUM)
    kaynaklar = {"tr": UZUN_TR, "en": UZUN_EN}
    satirlar = []

    # Sezar: uzunluk x metin dili x frekans tablosu
    for n in [10, 20, 30, 50, 100, 200]:
        for metin_dili, kaynak in kaynaklar.items():
            denemeler = [(pencere(kaynak, n, rnd), rnd.randrange(1, 26)) for _ in range(DENEME)]
            for tablo in ["tr", "en", "otomatik"]:
                basari = sum(klasik.sezar_kir(klasik.sezar_sifrele(m, k), tablo)[0] == k for m, k in denemeler)
                satirlar.append({"sifre": "sezar", "metin_dili": metin_dili, "tablo": tablo,
                                 "uzunluk": n, "basari_orani": basari / DENEME})

    # Vigenere: 5 harfli rastgele anahtar, uzunluk x metin dili (otomatik tablo)
    for n in [50, 100, 200, 400, 800]:
        for metin_dili, kaynak in kaynaklar.items():
            basari = 0
            for _ in range(DENEME):
                m = pencere(kaynak, n, rnd)
                k = "".join(rnd.choice(klasik.ALFABE) for _ in range(5))
                basari += klasik.vigenere_kir(klasik.vigenere_sifrele(m, k))[0] == k
            satirlar.append({"sifre": "vigenere", "metin_dili": metin_dili, "tablo": "otomatik",
                             "uzunluk": n, "basari_orani": basari / DENEME})

    with open("deney_sonuclar.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    for s in satirlar:
        print(f"{s['sifre']:9} metin={s['metin_dili']} tablo={s['tablo']:8} n={s['uzunluk']:4} "
              f"basari={s['basari_orani']:.1%}")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()
