# Tek Duzen Hesap Plani Entegrasyon Plani

## Faz 1 - Taslak Muhasebe Fisi

- Cekirdek tek duzen hesaplari sisteme seed edilir.
- Belge onaylandiginda otomatik taslak muhasebe fisi uretilir.
- Alis belgeleri icin 320, 191 ve gider/stok hesaplari kullanilir.
- Satis belgeleri icin 120, 600 ve 391 hesaplari kullanilir.
- Belge listesi hesap kodu ile filtrelenebilir.

## Faz 2 - Hesap Kodu Duzenleme

- Belge detayinda satir bazli hesap kodu degistirme eklenir.
- Fis dengesi borc/alacak toplamiyla zorunlu kontrol edilir.
- Kullanici onayindan once dengesiz fis muhasebe aktarimina kapatilir.

## Faz 3 - Cari Alt Hesaplar

- Cari kartlara otomatik alt hesap kodu uretilir.
- Musteri carileri 120 altinda, tedarikci carileri 320 altinda izlenir.
- Cari detay ekraninda hesap kodu ve muhasebe hareketleri birlikte gosterilir.

## Faz 4 - Irsaliye Esleme

- Irsaliyeler muhasebe fisi uretmeden bekleyen belge olarak izlenir.
- Fatura ile eslestiginde stok/mal hareketi ve muhasebe fisi birlikte olusturulur.

## Faz 5 - Muhasebe Aktarimi

- Logo, Mikro veya Parasut aktarim payload'ina hesap kodlari eklenir.
- Sadece dengeli ve onayli fisler aktarilabilir.
- Aktarim gecmisi hesap kodlariyla denetlenebilir hale gelir.
