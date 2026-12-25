# AYDA Yeni İçerik Akışı Paneli

Canlı panel: **https://ayda-deneme-paneli.vercel.app**

Instagram `ayda.dil` için yeni üretilen Reel'leri Trial Reel olarak günlük ritimle yayınlar.
Eski tekrar-deneme döngüsü, Instagram'ın *"daha önce paylaştığın bir şeye benzediği için
deneme Reels videon fazla erişim almayacak"* uyarısı nedeniyle **kapatıldı**.

## Yapı

| Yol | Görev |
|---|---|
| `tools/feed_new.py` | Günlük akış: yeni videoları tarar, boş 12:00–21:30/30dk slotlara Trial Reel ekler |
| `tools/build_panel.py` | Panel verisini Buffer'dan tazeler |
| `tools/close_old_cycle.py` | Eski tekrar-denemeleri iptal eden geçmiş betik |
| `data/new_batch_state.json` | 99 yeni videonun plan durumları |
| `data/trial_ledger.json` | Eski döngünün arşivi (kapatıldı) |
| `panel/` | Vite + React paneli (`panel_data.json` dosyasını okur) |

## Kullanım

```bash
python tools/buffer_dongu.py --dry-run   # ne yapacağını göster, hiçbir şey oluşturma
python tools/buffer_dongu.py             # gerçekten çalıştır
python tools/buffer_dongu.py --sync      # çalıştır + sonucu git'e işle
```

Parametreler: `--max-views 1000`, `--min-age-days 3`, `--max-new 20`

## Ayarlar

- İş kuralları: `data/trial_ledger.json` içindeki `settings` alanı
- Buffer API anahtarı: `%USERPROFILE%\.ayda\buffer_key.txt` (repoda **yok**, asla olmayacak)

## Panel

```bash
cd panel
npm install
npm run dev
```

## Otomasyon

Günlük (her gün 09:00) OpenCode otomasyonu `feed_new.py --run --sync` komutunu çalıştırır.
Kaynak: `E:\AYDASTUDİO\07_SHORTS_SERI\TESLIM_EN_IYI` klasörüne yeni eklenen `.mp4` dosyaları.

## Bağımlılıklar

- Python 3.12+ (sadece standart kütüphane)
- `yt-dlp` (medya Buffer'da yoksa Instagram'dan indirmek için)
- Node 20+ (panel)
