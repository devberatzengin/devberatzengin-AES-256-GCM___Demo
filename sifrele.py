"""Parola ile dosya sifreleme araci (AES-256-GCM + PBKDF2-HMAC-SHA256).

Kullanim:
    python sifrele.py sifrele  dosya.txt            -> dosya.txt.enc
    python sifrele.py coz      dosya.txt.enc        -> dosya.txt
Parola komut satirinda sorulur (ekranda gorunmez).

Dosya bicimi:  MAGIC(4) | SALT(16) | NONCE(12) | SIFRELI_VERI + GCM_ETIKETI(16)
"""
import argparse
import getpass
import os
import sys

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b"SIF1"
SALT_LEN = 16
NONCE_LEN = 12
ITERATIONS = 600_000  # OWASP onerisi (PBKDF2-HMAC-SHA256)


def anahtar_uret(parola: str, salt: bytes) -> bytes:
    """Paroladan 256 bit AES anahtari turetir."""
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITERATIONS)
    return kdf.derive(parola.encode("utf-8"))


def veriyi_sifrele(veri: bytes, parola: str) -> bytes:
    salt = os.urandom(SALT_LEN)
    nonce = os.urandom(NONCE_LEN)
    anahtar = anahtar_uret(parola, salt)
    sifreli = AESGCM(anahtar).encrypt(nonce, veri, MAGIC)  # MAGIC = ek dogrulanan veri
    return MAGIC + salt + nonce + sifreli


def veriyi_coz(paket: bytes, parola: str) -> bytes:
    if paket[:4] != MAGIC:
        raise ValueError("Gecersiz dosya bicimi.")
    salt = paket[4:4 + SALT_LEN]
    nonce = paket[4 + SALT_LEN:4 + SALT_LEN + NONCE_LEN]
    sifreli = paket[4 + SALT_LEN + NONCE_LEN:]
    anahtar = anahtar_uret(parola, salt)
    try:
        return AESGCM(anahtar).decrypt(nonce, sifreli, MAGIC)
    except InvalidTag:
        raise ValueError("Parola yanlis ya da dosya degistirilmis (butunluk hatasi).")


def main():
    ap = argparse.ArgumentParser(description="AES-256-GCM dosya sifreleme araci")
    ap.add_argument("islem", choices=["sifrele", "coz"])
    ap.add_argument("dosya")
    ap.add_argument("-o", "--cikti", help="cikti dosya adi (istege bagli)")
    a = ap.parse_args()

    parola = getpass.getpass("Parola: ")
    if a.islem == "sifrele":
        if getpass.getpass("Parola (tekrar): ") != parola:
            sys.exit("Parolalar eslesmiyor.")
        cikti = a.cikti or a.dosya + ".enc"
        with open(a.dosya, "rb") as f:
            veri = f.read()
        with open(cikti, "wb") as f:
            f.write(veriyi_sifrele(veri, parola))
    else:
        cikti = a.cikti or (a.dosya[:-4] if a.dosya.endswith(".enc") else a.dosya + ".dec")
        with open(a.dosya, "rb") as f:
            paket = f.read()
        try:
            veri = veriyi_coz(paket, parola)
        except ValueError as e:
            sys.exit(f"Hata: {e}")
        with open(cikti, "wb") as f:
            f.write(veri)
    print(f"Tamam -> {cikti}")


if __name__ == "__main__":
    main()
