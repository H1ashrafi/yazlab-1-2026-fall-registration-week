# Kayıt Haftası Rezervasyon Sunucusu

Kocaeli Üniversitesi, Yazılım Laboratuvarı I, 2026–2027 Güz, Proje II.
Python 3.11 veya üstü yeterlidir. Ek kütüphane, veritabanı veya kurulum gerekmez.

## Çalıştırma

Komut satırı (gizli testler bu yolla çalışır):

    ./calistir.sh baslangic.json talepler.jsonl > sonuclar.jsonl
    ./calistir.sh baslangic.json talepler.jsonl --canli > gunluk.jsonl
    calistir.bat baslangic.json talepler.jsonl > sonuclar.jsonl
    calistir.bat baslangic.json talepler.jsonl --canli > gunluk.jsonl

Web arayüzü:

    calistir.bat            (veya: python sunucu.py)

Sunucu `http://127.0.0.1:8000` adresinde açılır ve tarayıcı kendiliğinden açılır.
8000 doluysa sıradaki boş port kullanılır, adres konsola yazılır. Durdurmak için konsolda Ctrl+C.

Kendi testlerimiz (örnek + 8 senaryo, simülasyon satırları ve canlı mod günlük tutarlılığı):

    python sunucu.py test

Hem GIL'li Python 3.14 hem de GIL'siz (free-threaded) Python 3.14t ile test edilmiştir.

## Arayüz

- Politika üst çubuktaki anahtarla seçilir; dosyalar sol paneldeki kutulardan seçilir ya da pencereye sürüklenip bırakılır.
- Politika veya bir parametre değişince simülasyon kendiliğinden yeniden çalışır, dört politikanın karşılaştırması da hazırlanır.
- Bir talebin üzerine gelince bütün parçaları, tablo satırı ve kullanıcısının slotları vurgulanır. Tıklanınca ayrıntı kartında süreler, parçalar ve sonuç kodunun anlamı görünür.
- Ctrl + K komut paletini açar: politika, tema, dil, senaryo, indirme, canlı mod ve talepler (#5, u2, KOTA_DOLU…) aranıp Enter ile çalıştırılır.
- Yakınlaştırınca çizelgenin üstünde genel görünüm çıkar; sürükleyerek kaydırılır. Çizelge ile alt bölüm arasındaki ayırıcı sürüklenerek boyutlandırılır, çift tıklayınca altın orana döner.
- Talep tablosunda arama ve kabul/red süzgeci vardır; sonuclar.jsonl, CSV ve gunluk.jsonl indirilebilir.
- Bütün ölçüler Fibonacci sayılarıdır (13 px yazı, 21 px satır aralığı, 34 px denetim, 55 px üst çubuk, 233 px sol panel); ana renk firuzedir, diğerleri Persian renklerdir.
- Açık/koyu tema, Arial/Times New Roman yazı tipi ve Türkçe/İngilizce/Farsça dil seçeneği vardır; seçimler tarayıcıda hatırlanır.

Klavye kısayolları:

    Boşluk          oynat / durdur
    ← / →           önceki / sonraki olay
    Shift + ← / →   1 ms geri / ileri
    1 2 3 4         FCFS, SJF, ONCELIK, RR
    W / S, + / −    yakınlaştır / uzaklaştır (Ctrl + tekerlek de çalışır)
    A / D           sola / sağa kaydır
    0 / F           sığdır / seçilen talebe odaklan
    /               tabloda ara
    Ctrl + K        komut paleti
    T               tema
    ?               kısayollar
    Esc             seçimi kaldır / pencereyi kapat

## Dosyalar

    sunucu.py        sunucunun tamamı: kurallar (K1–K9), simülasyon, canlı mod, komut satırı, web sunucusu
    arayuz.html      web arayüzü (yalnızca görüntüleme; zamanlama ve rezervasyon kuralı içermez)
    calistir.sh/bat  komut satırı betikleri
    ornek/           PDF'teki 8 taleplik örnek ve beklenen sonuçlar
    testler/         kendi senaryolarımız (her klasörde baslangic.json, talepler.jsonl, beklenen.jsonl)

## Test senaryoları

    ornek_fcfs, ornek_sjf, ornek_oncelik   PDF örneği diğer üç politikayla (elle hesaplandı, PDF'teki tabloyla aynı)
    dogrulama        K8'deki bütün hata kodları ve sıraları, kota sınırı, iptal sonrası kotanın düşmesi
    yaslanma         ONCELIK: yaşlanma, eşitlikte varış zamanı, tanımsız kullanıcının önceliği 0
    rr_kenar         RR: aynı anda varış ve kuyruğa dönüş, en küçük boş işçi, aynı talebe dönüşte bağlam yok,
                     aynı anda biten taleplerin numara sırasıyla sonuçlanması, sırasız talep dosyası
    canli_yaris      canlı modda art arda çalıştırmalarda kabul sayısının değişmesi (simülasyonda hepsi TAMAM)
    kalabalik        150 talep, 4 işçi: çok talepte zaman çizelgesinin okunabilirliği

## Varsayımlar

- `baglam_ms` 0 olsa da işçinin başka bir talebe geçmesi bağlam değişimi olarak sayılır (süresi 0'dır).
- Kullanıcının kendi elindeki slotu yeniden istemesi de SLOT_DOLU'dur (slot boş değildir).
- Talep dosyasındaki boş satırlar talep sayılmaz.
