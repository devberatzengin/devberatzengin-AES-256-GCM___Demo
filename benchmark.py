"""Klasik ve modern sifrelemenin karsilastirmasi -> sonuclar.csv + karsilastirma.png

Olcumler: (1) sifreleme hizi, (2) anahtar uzayi, (3) frekans analiziyle kirilabilirlik.

Not: AES tarafinda iki sure ayri olculur:
  - pbkdf2_sn  : paroladan anahtar turetme (metin boyutundan bagimsiz, kasitli yavas)
  - aes_gcm_sn : yalnizca AES-256-GCM sifreleme (hazir anahtarla)
Boylece "AES yavas" yanilgisi olusmaz; yavas olan PBKDF2'dir.
"""
import csv
import math
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import klasik
import sifrele

# Dogal Ingilizce metin (frekans analizi anlamli olsun diye tekrarli uzun metin)
ORNEK = ("It was the best of times it was the worst of times it was the age of wisdom "
         "it was the age of foolishness it was the epoch of belief it was the epoch of incredulity "
         "it was the season of light it was the season of darkness it was the spring of hope "
         "it was the winter of despair we had everything before us we had nothing before us ")

# Dogal Turkce metin (Turkce frekans analizini gostermek icin)
ORNEK_TR = ("Bilgisayar mühendisliği öğrencileri bu dönem şifreleme sistemleri üzerine bir proje "
            "hazırladılar. Proje dosyaları parola ile korunuyor ve yanlış parola girildiğinde çözme "
            "işlemi reddediliyor. Klasik yöntemler tarihsel olarak önemlidir ancak günümüzde birkaç "
            "saniye içinde kırılabilir. Modern şifreleme ise hem gizlilik hem bütünlük sağlar. ")

# Vigenere kirma icin TEKRARSIZ uzun metinler. Ayni paragrafi tekrarlamak metne yapay bir
# periyot ekler ve anahtar uzunlugu tahminini yaniltir (IoC tum bolenlerde sisar).
UZUN_EN = ("Encryption protects information by transforming readable data into a form that only "
           "authorized parties can reverse. Early ciphers such as the shift cipher replaced every letter "
           "with another letter a fixed distance away in the alphabet, which made them easy to use by hand "
           "but also easy to break. A patient analyst only needed to count how often each symbol appeared "
           "and compare those counts with the usual frequencies of the language. Polyalphabetic ciphers "
           "tried to hide these patterns by changing the shift for every position according to a secret "
           "keyword. For several centuries people believed this method could not be broken, yet once the "
           "length of the keyword is known the message splits into separate columns, and each column "
           "behaves like a simple shift cipher again. Modern block ciphers follow a completely different "
           "design. They mix and substitute bits over many rounds so that changing one bit of the key or "
           "the input changes about half of the output, leaving no statistical trace for an attacker.")
UZUN_TR = ("Şifreleme, okunabilir bilgiyi yalnızca yetkili kişilerin geri çevirebileceği bir biçime "
           "dönüştürerek verileri korur. Eski dönemlerde kullanılan kaydırma yöntemleri her harfi alfabede "
           "belirli bir uzaklıktaki başka bir harfle değiştirirdi. Bu yöntemler elle kolayca uygulanabiliyordu "
           "fakat kırılmaları da bir o kadar kolaydı. Sabırlı bir çözümleyici her harfin metinde kaç kez "
           "geçtiğini sayar ve bu sayıları dilin bilinen harf sıklıklarıyla karşılaştırırdı. Çok alfabeli "
           "yöntemler gizli bir anahtar kelimeye göre her konumda farklı bir kaydırma kullanarak bu izleri "
           "saklamaya çalıştı. Uzun yıllar boyunca bu yöntemin kırılamayacağı düşünüldü. Ancak anahtar "
           "kelimenin uzunluğu bulunduğunda metin ayrı sütunlara bölünür ve her sütun yeniden basit bir "
           "kaydırma şifresi gibi davranır. Günümüzdeki blok şifreleri tamamen farklı bir tasarıma sahiptir. "
           "Bitleri birçok tur boyunca karıştırır ve yer değiştirir, böylece anahtarın tek bir biti "
           "değiştiğinde çıktının yaklaşık yarısı değişir ve saldırgana istatistiksel bir iz kalmaz.")


def sure(fn, tekrar=3):
    en_iyi = float("inf")
    for _ in range(tekrar):
        t = time.perf_counter()
        fn()
        en_iyi = min(en_iyi, time.perf_counter() - t)
    return en_iyi


def main():
    boyutlar = [1_000, 10_000, 100_000, 1_000_000]
    anahtar = sifrele.anahtar_uret("parola", os.urandom(sifrele.SALT_LEN))
    aes = AESGCM(anahtar)
    nonce = os.urandom(sifrele.NONCE_LEN)  # yalnizca hiz olcumu; gercek kullanimda her sifrelemede yeni nonce

    satirlar = []
    for boyut in boyutlar:
        metin = (ORNEK * (boyut // len(ORNEK) + 1))[:boyut]
        veri = metin.encode()
        satirlar.append({
            "boyut_karakter": boyut,
            "sezar_sn": sure(lambda: klasik.sezar_sifrele(metin, 7)),
            "vigenere_sn": sure(lambda: klasik.vigenere_sifrele(metin, "KEY")),
            "aes_gcm_sn": sure(lambda: aes.encrypt(nonce, veri, sifrele.MAGIC), tekrar=10),
            "pbkdf2_sn": sure(lambda: sifrele.anahtar_uret("parola", b"\0" * sifrele.SALT_LEN)),
        })

    # Anahtar uzayi (bit). AES anahtari 256 bit ama parolayla turetildiginde
    # gercek guvenlik parolanin entropisiyle sinirlidir.
    anahtar_uzayi = {
        "Sezar": math.log2(26),
        "Vigenere\n(6 harf)": 6 * math.log2(26),
        "Parola\n(8 kucuk harf)": 8 * math.log2(26),
        "Parola\n(12 karakter,\n94 sembol)": 12 * math.log2(94),
        "AES-256\nanahtari": 256,
    }

    # Kirilabilirlik: anahtar bilinmeden bulunabiliyor mu?
    sezar_en, _ = klasik.sezar_kir(klasik.sezar_sifrele(ORNEK * 2, 11))
    sezar_tr, _ = klasik.sezar_kir(klasik.sezar_sifrele(ORNEK_TR, 11))
    vig_en, _ = klasik.vigenere_kir(klasik.vigenere_sifrele(UZUN_EN, "SECRET"))
    vig_tr, _ = klasik.vigenere_kir(klasik.vigenere_sifrele(UZUN_TR, "ANAHTAR"))
    print(f"Sezar (EN)    gercek anahtar=11      bulunan={sezar_en}")
    print(f"Sezar (TR)    gercek anahtar=11      bulunan={sezar_tr}")
    print(f"Vigenere (EN) gercek anahtar=SECRET  bulunan={vig_en}")
    print(f"Vigenere (TR) gercek anahtar=ANAHTAR bulunan={vig_tr}")

    with open("sonuclar.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.5))
    x = [s["boyut_karakter"] for s in satirlar]
    for ad, alan, stil in [("Sezar (saf Python)", "sezar_sn", "-o"),
                           ("Vigenere (saf Python)", "vigenere_sn", "-o"),
                           ("AES-256-GCM (yalnizca sifreleme)", "aes_gcm_sn", "-o"),
                           ("PBKDF2 anahtar turetme (sabit)", "pbkdf2_sn", "--s")]:
        a1.plot(x, [s[alan] for s in satirlar], stil, label=ad)
    a1.set_xscale("log"); a1.set_yscale("log")
    a1.set_xlabel("Metin boyutu (karakter)"); a1.set_ylabel("Sure (sn)")
    a1.set_title("Sifreleme suresi"); a1.legend(fontsize=8); a1.grid(alpha=.3)

    renkler = ["#c44", "#e90", "#999", "#6a9", "#2a7"]
    cubuklar = a2.bar(list(anahtar_uzayi), list(anahtar_uzayi.values()), color=renkler)
    a2.bar_label(cubuklar, fmt="%.0f", fontsize=8)
    a2.set_ylabel("Anahtar uzayi (bit)"); a2.set_title("Anahtar uzayi")
    a2.tick_params(axis="x", labelsize=8)
    plt.tight_layout(); plt.savefig("karsilastirma.png", dpi=150)

    print(f"{'boyut':>9} {'sezar':>10} {'vigenere':>10} {'aes-gcm':>10} {'pbkdf2':>10}")
    for s in satirlar:
        print(f"{s['boyut_karakter']:>9} {s['sezar_sn']:>10.5f} {s['vigenere_sn']:>10.5f} "
              f"{s['aes_gcm_sn']:>10.5f} {s['pbkdf2_sn']:>10.5f}")
    for k, v in anahtar_uzayi.items():
        print(f"{k.replace(chr(10), ' ')}: {v:.1f} bit")
    print("Not: AES-GCM sifrelemenin kendisi klasik sifrelerden hizlidir (donanim hizlandirmasi).")
    print("     Yavas olan PBKDF2'dir; parola tahminini pahali yapmak icin kasitli olarak yavastir.")
    print("     Parolayla sifrelenen dosyanin gercek guvenligi parolanin entropisiyle sinirlidir.")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()
