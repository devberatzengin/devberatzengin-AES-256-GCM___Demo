"""Projenin web arayuzu: sifreleme demolari, klasik sifreler, birim testler ve benchmark.

Calistirma:
    python web.py
Sonra tarayicida: http://127.0.0.1:5000

Sunucu yalnizca bu bilgisayardan erisilebilir (127.0.0.1). Tum islemler projenin kendi
modulleriyle (sifrele.py, klasik.py, test_all.py, benchmark.py) yapilir.
"""
import contextlib
import importlib
import io
import os
import time
import unittest

from flask import Flask, jsonify, render_template, request, send_file

PROJE = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJE)  # benchmark.py ciktilarini proje klasorune yazar

import benchmark  # noqa: E402
import klasik  # noqa: E402
import sifrele  # noqa: E402
import test_all  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB; arac tum dosyayi bellege okur


def hata(mesaj, kod=400):
    return jsonify({"hata": mesaj}), kod


def paketi_parcala(paket: bytes) -> dict:
    """Paketi dosya bicimindeki parcalarina ayirir (hex)."""
    s, n = sifrele.SALT_LEN, sifrele.NONCE_LEN
    return {
        "magic": paket[:4].hex(),
        "salt": paket[4:4 + s].hex(),
        "nonce": paket[4 + s:4 + s + n].hex(),
        "veri": paket[4 + s + n:-16].hex(),
        "etiket": paket[-16:].hex(),
    }


@app.get("/")
def ana_sayfa():
    return render_template("index.html")


@app.get("/karsilastirma.png")
def grafik():
    return send_file(os.path.join(PROJE, "karsilastirma.png"), max_age=0)


# --- Modern sifreleme: metin -------------------------------------------------

@app.post("/api/metin/sifrele")
def metin_sifrele():
    v = request.get_json(force=True)
    if not v.get("parola"):
        return hata("Parola bos olamaz.")
    t = time.perf_counter()
    paket = sifrele.veriyi_sifrele(v.get("metin", "").encode("utf-8"), v["parola"])
    return jsonify({"hex": paket.hex(), "parcalar": paketi_parcala(paket),
                    "sure_ms": round((time.perf_counter() - t) * 1000, 1)})


@app.post("/api/metin/coz")
def metin_coz():
    v = request.get_json(force=True)
    try:
        paket = bytes.fromhex(v.get("hex", ""))
    except ValueError:
        return hata("Gecersiz hex verisi.")
    try:
        veri = sifrele.veriyi_coz(paket, v.get("parola", ""))
    except ValueError as e:
        return hata(str(e))
    return jsonify({"metin": veri.decode("utf-8", errors="replace")})


# --- Modern sifreleme: dosya -------------------------------------------------

@app.post("/api/dosya/<islem>")
def dosya(islem):
    f, parola = request.files.get("dosya"), request.form.get("parola", "")
    if not f or not f.filename:
        return hata("Dosya secilmedi.")
    if not parola:
        return hata("Parola bos olamaz.")
    veri = f.read()
    ad = os.path.basename(f.filename)
    if islem == "sifrele":
        cikti, cikti_ad = sifrele.veriyi_sifrele(veri, parola), ad + ".enc"
    elif islem == "coz":
        try:
            cikti = sifrele.veriyi_coz(veri, parola)
        except ValueError as e:
            return hata(str(e))
        cikti_ad = ad[:-4] if ad.endswith(".enc") else ad + ".dec"
    else:
        return hata("Bilinmeyen islem.", 404)
    return send_file(io.BytesIO(cikti), as_attachment=True, download_name=cikti_ad,
                     mimetype="application/octet-stream")


# --- Klasik sifreler ---------------------------------------------------------

@app.post("/api/klasik")
def klasik_api():
    v = request.get_json(force=True)
    islem, metin = v.get("islem"), v.get("metin", "")
    anahtar, dil = str(v.get("anahtar", "")).strip(), v.get("dil", "otomatik")
    if not klasik.temizle(metin):
        return hata("Metinde A-Z harfi yok.")
    try:
        if islem in ("sezar_sifrele", "sezar_coz"):
            k = int(anahtar)
            sonuc = getattr(klasik, islem)(metin, k)
            return jsonify({"sonuc": sonuc})
        if islem in ("vigenere_sifrele", "vigenere_coz"):
            if not klasik.temizle(anahtar):
                return hata("Vigenere anahtari en az bir harf icermeli.")
            return jsonify({"sonuc": getattr(klasik, islem)(metin, anahtar)})
        if islem == "sezar_kir":
            k, cozulen = klasik.sezar_kir(metin, dil)
            return jsonify({"sonuc": cozulen, "anahtar": k})
        if islem == "vigenere_kir":
            if len(klasik.temizle(metin)) < 100:
                return hata("Vigenere kirmak icin en az ~100 harflik sifreli metin gerekir.")
            k, cozulen = klasik.vigenere_kir(metin, dil)
            return jsonify({"sonuc": cozulen, "anahtar": k})
    except ValueError:
        return hata("Sezar anahtari bir tam sayi olmali.")
    return hata("Bilinmeyen islem.")


# --- Birim testler -----------------------------------------------------------

class _Sonuc(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.kayitlar = []

    def startTest(self, test):
        super().startTest(test)
        self._t = time.perf_counter()

    def _ekle(self, test, durum, mesaj=""):
        self.kayitlar.append({"ad": test._testMethodName,
                              "aciklama": (test.shortDescription() or ""),
                              "durum": durum, "mesaj": mesaj,
                              "sure_ms": round((time.perf_counter() - self._t) * 1000, 1)})

    def addSuccess(self, test):
        super().addSuccess(test); self._ekle(test, "gecti")

    def addFailure(self, test, err):
        super().addFailure(test, err); self._ekle(test, "basarisiz", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err); self._ekle(test, "hata", self._exc_info_to_string(err, test))


@app.post("/api/testler")
def testler():
    # Kod degistiyse en guncel halini test et
    for m in (klasik, sifrele, benchmark, test_all):
        importlib.reload(m)
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_all)
    sonuc = _Sonuc()
    t = time.perf_counter()
    suite.run(sonuc)
    return jsonify({"testler": sonuc.kayitlar, "toplam": sonuc.testsRun,
                    "basarili": sonuc.wasSuccessful(),
                    "sure_ms": round((time.perf_counter() - t) * 1000, 1)})


# --- Benchmark ---------------------------------------------------------------

@app.post("/api/benchmark")
def benchmark_api():
    importlib.reload(klasik); importlib.reload(sifrele); importlib.reload(benchmark)
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti):
        benchmark.main()
    import csv
    with open(os.path.join(PROJE, "sonuclar.csv")) as f:
        satirlar = [{k: float(v) for k, v in s.items()} for s in csv.DictReader(f)]
    return jsonify({"satirlar": satirlar, "cikti": cikti.getvalue(),
                    "grafik": f"/karsilastirma.png?t={int(time.time())}"})


if __name__ == "__main__":
    print("Arayuz: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
