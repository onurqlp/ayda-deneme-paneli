# Yayın türü ve ölçüm düzeltmesi

- `data/publishing_settings.json`: `audienceMode` yalnızca `deneme` veya `acik`.
- Ayar yoksa `deneme`; geçersiz ayar yayın başlamadan hata verir.
- Varsayılan **deneme olarak korundu**. Açık yayın kullanıcı onayı olmadan etkinleştirilmez.
- Ayar sadece yeni oluşturulan gönderilere uygulanır; mevcut kuyruk değiştirilmez.
- Yeni kayıtlar yayın türünü saklar. Eski yeni-parti kayıtlarının oluşturulurken Trial olarak gönderildiği biliniyor; bu geçmiş korunur.
- Geçmişte metadata/gerçek kayıt/metin kanıtı olmayanlar `bilinmiyor`; sadece benzer başlık veya eksik trial metadata'sı açık yayın kanıtı değildir.
- Yayınlanmış, metriği eksik kayıtlar `veri-yok`; tutma oranının paydası ölçülebilen kayıt sayısıdır.
- `feed_new.py --run --sync`, yeni video bulunmasa da `build_panel.py` çalıştırıp paneli yeniler.
- Paneli yayın oluşturmadan tazelemek: `python tools/build_panel.py`.
- Ağsız doğrulama: `python -m unittest discover -s tools -p test_publishing.py -v`.
- Açık/deneme karşılaştırması gözlemseldir; eski “açık 10 kat iyi” sonucu güvenilir bir nedensellik/tercih kanıtı değildir.
