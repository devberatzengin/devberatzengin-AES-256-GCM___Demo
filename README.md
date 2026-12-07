# Parola ile Dosya Şifreleme Aracı ve Klasik/Modern Şifreleme Karşılaştırması

Yazılım mühendisliği dersi proje konusu: **Şifreleme sistemleri** (konu 2).

## Kurulum
```
pip install -r requirements.txt
```

## Kullanım
```
python sifrele.py sifrele rapor.pdf        # rapor.pdf.enc üretir
python sifrele.py coz rapor.pdf.enc        # rapor.pdf geri gelir
python benchmark.py                        # sonuclar.csv ve karsilastirma.png üretir
python test_all.py                         # birim testler
python web.py                              # web arayüzü: http://127.0.0.1:5000
```

## Web arayüzü
`python web.py` çalıştırıp tarayıcıda `http://127.0.0.1:5000` adresini aç. Sekmeler:
- **Bütünlük demosu:** metni şifrele, şifreli paketin baytlarına tıklayıp boz, çözmeyi dene (salt, nonce, veri ve etiket renkli gösterilir).
- **Dosya şifrele / çöz:** `sifrele.py` ile aynı işlem, dosya yükle ve `.enc` indir.
- **Klasik şifreler:** Sezar/Vigenère ile şifrele, sonra anahtarsız kır (Türkçe/İngilizce).
- **Birim testler:** `test_all.py` testlerini çalıştırır, sonuçları tablo halinde gösterir.
- **Benchmark:** `benchmark.py`'yi çalıştırır, tabloyu ve grafiği gösterir.

Sunucu yalnızca bu bilgisayardan erişilebilir (127.0.0.1); yüklenen dosyalar saklanmaz.

## Dosyalar
| Dosya | Görev |
|---|---|
| `sifrele.py` | AES-256-GCM + PBKDF2 ile dosya şifreleme/çözme (komut satırı) |
| `klasik.py` | Sezar, Vigenère; Sezar'ı frekans analiziyle (İngilizce/Türkçe), Vigenère'i indeks-of-coincidence + frekans analiziyle kırma |
| `benchmark.py` | Hız (AES-GCM ve PBKDF2 ayrı ölçülür), anahtar uzayı (parola entropisi dahil) ve kırılabilirlik karşılaştırması |
| `web.py`, `templates/index.html` | Web arayüzü (Flask): demolar, testler ve benchmark tarayıcıdan |
| `test_all.py` | 9 birim test (yanlış parola, bozulmuş dosya, Türkçe Sezar kırma, Vigenère kırma dahil) |

## Tasarım kararları
- **AES-256-GCM:** hem gizlilik hem bütünlük sağlar (AEAD). Dosyada tek bit değişirse çözme reddedilir.
- **PBKDF2-HMAC-SHA256, 600.000 iterasyon:** zayıf paroladan güçlü anahtar türetir, kaba kuvvet saldırısını yavaşlatır.
- **Rastgele salt (16 bayt) ve nonce (12 bayt):** aynı dosya aynı parolayla iki kez şifrelense de çıktı farklıdır.
- Dosya biçimi: `SIF1 | salt | nonce | şifreli veri + etiket`

## Sunum iskeleti (8 slayt)
1. Başlık ve amaç
2. Şifreleme neden gerekli? Klasik vs modern ayrımı
3. Klasik şifreler: Sezar, Vigenère (çalışma mantığı)
4. Klasik şifrelerin kırılması: frekans analizi (demo: Sezar ve Vigenère anahtarı otomatik bulunur, Türkçe metinde de)
5. Modern yaklaşım: AES-256-GCM, PBKDF2, salt/nonce
6. Uygulama mimarisi ve dosya biçimi
7. Sonuçlar: `karsilastirma.png` (hız: AES-GCM'in kendisi hızlı, yavaş olan kasıtlı PBKDF2; anahtar uzayı: gerçek sınır parola entropisi), canlı demo (şifrele, yanlış parola, bozulmuş dosya)
8. Sonuç ve olası geliştirmeler (RSA ile hibrit şifreleme, Argon2, GUI)

## Sonuçları yorumlarken
- **Hız:** AES-256-GCM şifrelemenin kendisi saf Python'daki Sezar/Vigenère'den çok daha hızlıdır (donanım hızlandırması). Ölçülen ~0,1 sn PBKDF2 anahtar türetmesinden gelir, metin boyutundan bağımsızdır ve parola tahminini pahalı yapmak için bilinçli olarak yavaştır.
- **Anahtar uzayı:** AES anahtarı 256 bittir ama paroladan türetildiği için gerçek güvenlik parolanın entropisiyle sınırlıdır (8 küçük harf ≈ 38 bit, 12 karakter karışık ≈ 79 bit). PBKDF2 her denemeyi yavaşlatarak bu açığı kısmen kapatır.

## Sınırlar
Eğitim amaçlı bir projedir. Tüm dosyayı belleğe okur, büyük dosyalar (GB) için parçalı şifreleme gerekir. Klasik şifreler yalnızca A-Z harflerle çalışır.
