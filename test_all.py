import os
import unittest

import klasik
import sifrele


class Testler(unittest.TestCase):
    def test_sezar(self):
        self.assertEqual(klasik.sezar_coz(klasik.sezar_sifrele("Merhaba Dunya", 5), 5), "MERHABADUNYA")

    def test_vigenere(self):
        s = klasik.vigenere_sifrele("ATTACKATDAWN", "LEMON")
        self.assertEqual(s, "LXFOPVEFRNHR")  # bilinen test vektoru
        self.assertEqual(klasik.vigenere_coz(s, "LEMON"), "ATTACKATDAWN")

    def test_sezar_kirma(self):
        metin = "it was the best of times it was the worst of times " * 5
        k, _ = klasik.sezar_kir(klasik.sezar_sifrele(metin, 9))
        self.assertEqual(k, 9)

    def test_sezar_kirma_turkce(self):
        metin = ("Bilgisayar mühendisliği öğrencileri bu dönem şifreleme sistemleri üzerine "
                 "bir proje hazırladılar ve yanlış parola girildiğinde çözme reddediliyor. ") * 3
        k, _ = klasik.sezar_kir(klasik.sezar_sifrele(metin, 17), dil="tr")
        self.assertEqual(k, 17)

    def test_vigenere_kirma(self):
        from benchmark import UZUN_EN, UZUN_TR  # tekrarsiz uzun metinler
        for metin, gercek in [(UZUN_EN, "SECRET"), (UZUN_TR, "ANAHTAR")]:
            anahtar, cozulen = klasik.vigenere_kir(klasik.vigenere_sifrele(metin, gercek))
            self.assertEqual(anahtar, gercek)
            self.assertEqual(cozulen, klasik.temizle(metin))

    def test_aes_gidis_donus(self):
        veri = os.urandom(5000)
        self.assertEqual(sifrele.veriyi_coz(sifrele.veriyi_sifrele(veri, "abc123"), "abc123"), veri)

    def test_yanlis_parola(self):
        paket = sifrele.veriyi_sifrele(b"gizli", "dogru")
        with self.assertRaises(ValueError):
            sifrele.veriyi_coz(paket, "yanlis")

    def test_degistirilmis_dosya(self):
        paket = bytearray(sifrele.veriyi_sifrele(b"gizli mesaj", "p"))
        paket[-1] ^= 1  # tek bit boz
        with self.assertRaises(ValueError):
            sifrele.veriyi_coz(bytes(paket), "p")

    def test_ayni_veri_farkli_cikti(self):
        self.assertNotEqual(sifrele.veriyi_sifrele(b"x", "p"), sifrele.veriyi_sifrele(b"x", "p"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
