"""Klasik sifreler (karsilastirma icin): Sezar, Vigenere ve kirma yontemleri.

- Sezar kirma: frekans analizi (ki-kare), Ingilizce veya Turkce harf sikliklariyla.
- Vigenere kirma: once anahtar uzunlugu (Friedman / indeks-of-coincidence),
  sonra her sutun ayri bir Sezar gibi frekans analiziyle kirilir.
Sadece A-Z harflerle calisir; Turkce karakterler once ASCII'ye cevrilir.
"""
import string
from collections import Counter

ALFABE = string.ascii_uppercase
_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

# Harf sikliklari (%), A..Z
INGILIZCE_FREKANS = [8.17, 1.49, 2.78, 4.25, 12.70, 2.23, 2.02, 6.09, 6.97, 0.15, 0.77, 4.03, 2.41,
                     6.75, 7.51, 1.93, 0.10, 5.99, 6.33, 9.06, 2.76, 0.98, 2.36, 0.15, 1.97, 0.07]
# Turkce sikliklar, Turkce harfler ASCII karsiligina katilmis halde (c+ç, g+ğ, i+ı, o+ö, s+ş, u+ü).
# Q, W, X Turkcede yok; ki-kare'de sifira bolmemek icin cok kucuk deger verildi.
TURKCE_FREKANS = [11.92, 2.84, 2.11, 4.71, 8.91, 0.46, 2.38, 1.21, 13.71, 0.03, 4.68, 5.92, 3.75,
                  7.49, 3.26, 0.89, 0.01, 6.72, 4.81, 3.01, 5.08, 0.95, 0.01, 0.01, 3.37, 1.50]
FREKANSLAR = {"en": INGILIZCE_FREKANS, "tr": TURKCE_FREKANS}


def temizle(metin: str) -> str:
    return "".join(c for c in metin.translate(_TR).upper() if c in ALFABE)


def sezar_sifrele(metin: str, anahtar: int) -> str:
    return "".join(ALFABE[(ALFABE.index(c) + anahtar) % 26] for c in temizle(metin))


def sezar_coz(metin: str, anahtar: int) -> str:
    return sezar_sifrele(metin, -anahtar)


def vigenere_sifrele(metin: str, anahtar: str) -> str:
    m, k = temizle(metin), temizle(anahtar)
    return "".join(ALFABE[(ALFABE.index(c) + ALFABE.index(k[i % len(k)])) % 26] for i, c in enumerate(m))


def vigenere_coz(metin: str, anahtar: str) -> str:
    m, k = temizle(metin), temizle(anahtar)
    return "".join(ALFABE[(ALFABE.index(c) - ALFABE.index(k[i % len(k)])) % 26] for i, c in enumerate(m))


def _ki_kare(metin: str, frekans: list[float]) -> float:
    """Metnin harf dagilimi ile dilin beklenen dagilimi arasindaki ki-kare uzakligi."""
    sayac = Counter(metin)
    n = len(metin)
    toplam = sum(frekans)
    return sum((sayac.get(ALFABE[i], 0) - n * frekans[i] / toplam) ** 2 / (n * frekans[i] / toplam)
               for i in range(26))


def _sezar_en_iyi(sifreli: str, frekans: list[float]) -> tuple[int, float]:
    skorlar = [(_ki_kare(sezar_coz(sifreli, k), frekans), k) for k in range(26)]
    skor, k = min(skorlar)
    return k, skor


def sezar_kir(sifreli: str, dil: str = "otomatik") -> tuple[int, str]:
    """Frekans analiziyle (ki-kare) en olasi Sezar anahtarini bulur.

    dil: "en", "tr" ya da "otomatik" (iki dili de dener, daha iyi uyani secer).
    """
    sifreli = temizle(sifreli)
    diller = list(FREKANSLAR) if dil == "otomatik" else [dil]
    k, _ = min((_sezar_en_iyi(sifreli, FREKANSLAR[d]) for d in diller), key=lambda x: x[1])
    return k, sezar_coz(sifreli, k)


def indeks_of_coincidence(metin: str) -> float:
    """Rastgele secilen iki harfin ayni olma olasiligi (IoC).
    Dogal dil ~0.065 (Ingilizce), duzgun rastgele metin ~0.038."""
    n = len(metin)
    if n < 2:
        return 0.0
    return sum(v * (v - 1) for v in Counter(metin).values()) / (n * (n - 1))


def _ortalama_ioc(sifreli: str, L: int) -> float:
    return sum(indeks_of_coincidence(sifreli[i::L]) for i in range(L)) / L


def anahtar_uzunlugu_adaylari(sifreli: str, en_fazla: int = 20) -> list[int]:
    """Friedman yontemi: dogru uzunlukta sutunlara bolunen metnin her sutunu tek bir
    Sezar'dir, bu yuzden sutunlarin IoC ortalamasi dogal dile yaklasir.
    IoC'si en iyinin %70'ine ulasan uzunluklari aday olarak dondurur."""
    sifreli = temizle(sifreli)
    # Her sutunda en az ~20 harf kalmali; daha kisa sutunlarda frekans analizi guvenilmez.
    en_fazla = max(1, min(en_fazla, len(sifreli) // 20))
    ortalamalar = {L: _ortalama_ioc(sifreli, L) for L in range(1, en_fazla + 1)}
    en_iyi = max(ortalamalar.values())
    return [L for L, v in ortalamalar.items() if v >= 0.7 * en_iyi]


def _en_kisa_tekrar(anahtar: str) -> str:
    """'SECRETSECRET' gibi tekrar eden anahtari 'SECRET'e indirger."""
    for p in range(1, len(anahtar) + 1):
        if len(anahtar) % p == 0 and anahtar[:p] * (len(anahtar) // p) == anahtar:
            return anahtar[:p]
    return anahtar


def vigenere_kir(sifreli: str, dil: str = "otomatik", en_fazla: int = 20) -> tuple[str, str]:
    """Anahtari bilmeden Vigenere'i kirar: (bulunan anahtar, cozulmus metin).

    1) IoC ile olasi anahtar uzunluklari secilir.
    2) Her aday uzunlukta her sutun frekans analiziyle (Sezar gibi) kirilir.
    3) Cozulen metni dile en cok benzeyen (ki-kare en dusuk) aday kazanir.
       Dogru uzunlugun katlari ayni metni verir; yakin skorlarda en kisa anahtar secilir.
    """
    sifreli = temizle(sifreli)
    diller = list(FREKANSLAR) if dil == "otomatik" else [dil]
    adaylar = []
    for L in anahtar_uzunlugu_adaylari(sifreli, en_fazla):
        for d in diller:
            anahtar = _en_kisa_tekrar("".join(ALFABE[_sezar_en_iyi(sifreli[i::L], FREKANSLAR[d])[0]]
                                              for i in range(L)))
            skor = _ki_kare(vigenere_coz(sifreli, anahtar), FREKANSLAR[d])
            adaylar.append((skor, len(anahtar), anahtar))
    # Uzun anahtarlar az harfli sutunlarda ki-kare'yi yapay olarak dusurur (asiri uyum);
    # en iyi skora %50 yakin adaylar (yanlis anahtar katlarca kotu skor verir) arasindan en kisa anahtari sec.
    en_iyi = min(a[0] for a in adaylar)
    _, _, anahtar = min((a for a in adaylar if a[0] <= 1.5 * en_iyi), key=lambda a: (a[1], a[0]))
    return anahtar, vigenere_coz(sifreli, anahtar)
