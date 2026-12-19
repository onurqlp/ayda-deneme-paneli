# AYDA Deneme Döngüsü Paneli

Canlı panel: **https://ayda-deneme-paneli.vercel.app**

Instagram deneme (Trial Reel) paylaşımlarını takip eden küçük bir sistem:

- Tutmayan denemeleri tespit eder (son 30 gün, 3+ gün önce paylaşılmış, 1.000 altı izlenme)
- Her videoyu **en fazla 2 kez** dener; ikinci deneme de tutmazsa bırakır
- Canlı panelde (Vercel) durumları gösterir

## Yapı

| Yol | Görev |
|---|---|
| `tools/buffer_dongu.py` | Haftalık döngü: tarar, karar verir, 2. denemeyi kuyruğa ekler, panel verisini yazar |
| `tools/seed_ledger.py` | Tek seferlik: kayıt defterini mevcut durumdan tohumlar |
| `data/trial_ledger.json` | Kayıt defteri: her videonun deneme geçmişi |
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

Haftalık (pazartesi 09:00) OpenCode otomasyonu `buffer_dongu.py --sync` komutunu çalıştırır.

## Bağımlılıklar

- Python 3.12+ (sadece standart kütüphane)
- `yt-dlp` (medya Buffer'da yoksa Instagram'dan indirmek için)
- Node 20+ (panel)
