# AYDA Paneli — Claude'a Geliştirme Devri (Handoff MD)

> **Düzeltme:** Aşağıdaki eski veri kesitinde “açık” etiketi, eksik metadata nedeniyle güvenilir değildi.
> “Açık 10 kat iyi” sonucunu kullanmayın. Güncel kurallar için `docs/publishing-update.md` okuyun.
> Yayın türü ayarı eklendi; varsayılan `deneme` korundu. Yeni video olmayan günlerde de panel yenilenir.

> Tarih: 25 Aralık 2026 · Proje: `C:\Users\Pc\Documents\ayda-deneme-paneli`
> Canlı: https://ayda-deneme-paneli.vercel.app · Repo: https://github.com/onurqlp/ayda-deneme-paneli (public)
> Vercel proje ID: `prj_BaUkjq3ged41NhMM69L8PKmc4MT1` · Team: `team_LnJqXLiIg3couXodPZvt2qsr`

---

## 1. Proje Nedir

Instagram `ayda.dil` kanalındaki **tüm paylaşımların** (hem deneme / Trial Reel hem herkese açık / feed) izlenme performansını takip eden ve **"hangi içerik neyi tuttu?"** sorusunu yanıtlayan canlı panel + günlük otomasyon.

- Koyu temalı, mobil öncelikli Vite + React (JavaScript) panel, 4 sekme
- Python 3.12 (sadece stdlib) veri birleştirme + Buffer GraphQL API
- GitHub → Vercel otomatik deploy (her push production)
- Günlük OpenCode otomasyonu: her gün 09:00 `feed_new.py --run --sync`

---

## 2. Şu Anki Durum (doğrulanmış)

| Ölçü | Değer |
|---|---|
| Panel kaydı | **340** (262 geçmiş reel/post + 99 yeni QC'li) |
| Kuyruk | **72** yeni video, 0 eski tekrar-deneme, 12:00–21:30 / 30 dk |
| Tutan (500+) | **74** · Ortalama izlenme **996** |
| Kapsama | Buffer sent reel/post **262/262 = %100** (story hariç) |
| QC | Tüm analiz toplamları 262 ile eşleşiyor, uydurma alan yok |
| Son commit | `c3e211e` · Vercel `READY` |

### En önemli iş bulgusu
| Yayın türü | Yayınlanan | Tutan | Tutma | Ort. izlenme |
|---|---|---|---|---|
| **Açık** | 139 | 69 | **%49,6** | **1.643** |
| **Deneme (Trial)** | 123 | 5 | %4,1 | 163 |

Açık paylaşımlar denemeden **~10 kat iyi tutuyor**. Emojili başlıklar: %41 tutma / 2.382 ort. vs emojisiz %24 / 529.
En yüksek: *"ALMANCA BİLGİNE NE KADAR GÜVENİYORSUN? 🕵️🇩🇪"* → 30.260.

---

## 3. Dosya Yapısı

```
ayda-deneme-paneli/
├── README.md
├── .gitignore
├── data/
│   ├── trial_ledger.json        # Eski döngü arşivi (104 kayıt, kapatıldı)
│   ├── new_batch_state.json     # 99 yeni videonun Buffer planı
│   └── new_batch_plan.json      # Kaynak tarama özeti
├── tools/
│   ├── buffer_dongu.py          # Ortak çekirdek: Buffer sınıfı, ayarlar, yardımcılar
│   ├── build_panel.py           # ★ Panel verisini üretir (ana veri boru hattı)
│   ├── feed_new.py              # Günlük akış: yeni mp4 → 12:00–21:30/30dk Trial Reel
│   ├── qc.py                    # Uçtan uca doğrulama
│   ├── new_batch.py             # 99 yeni partinin yükleme/plan betiği
│   ├── plan_new_batch.py        # MASTER_INDEX + klasör yolu sabitleri
│   ├── queue_new_rest.py        # Kalan 79'u sıraya alma (geçmiş betik)
│   ├── close_old_cycle.py       # Eski 72'yi iptal etme (geçmiş betik)
│   └── status_report.py         # Eski durum raporu (geçmiş)
└── panel/
    ├── package.json             # react 19, react-dom 19, vite 7
    ├── public/panel_data.json   # ★ Panelin okuduğu canlı veri
    └── src/
        ├── App.jsx              # ★ 4 sekmeli arayüz
        ├── main.jsx
        └── styles.css           # Koyu tema + amber vurgu
```

---

## 4. Veri Akışı

```
Buffer GraphQL (api.buffer.com)  ─┐
MASTER_INDEX.json (E:\AYDASTUDİO\07_SHORTS_SERI\TESLIM_EN_IYI) ─┼→ tools/build_panel.py
new_batch_state.json (99 video)  ─┤        ↓
trial_ledger.json (arsiv)        ─┘  panel/public/panel_data.json
                                          ↓ (git push → Vercel)
                                  https://ayda-deneme-paneli.vercel.app
```

**Kritik kaynak dosyalar:**
- `E:\AYDASTUDİO\07_SHORTS_SERI\TESLIM_EN_IYI\MASTER_INDEX.json` — 160 kayıt; `hook1`, `hook2`, `lines`, `t0`, `t1`, `source`, `soz_kaniti`, `ekran_kaniti`, `kazanim_kaniti`, `altyazi_cue_sayisi`, `altyazi_ilk_cue_tr`
- Buffer API anahtarı: `C:\Users\Pc\.ayda\buffer_key.txt` (**repoda yok, asla commit etme**)
- Buffer: org `677eeac61ac03b55bd5f842c`, Instagram kanal `6b21114eb77058c040ce9f6d` (`ayda.dil`), timezone `Europe/Istanbul`

**Sınıflandırma (deterministik, `build_panel.py`):**
- `threshold: 500` → `tuttu` / `bitti`
- `audience`: `deneme` / `acik` / `bilinmiyor` (eski ledger + "deneme Reels" metni + metadata)
- `hookType`: soru / kalip / sahne-gag / bilgi
- `format`: hikaye-dizi / meydan-okuma / son-dakika / reklam-kurs / diger
- `emoji`: başlıkta Unicode emoji var/yok
- Eşleşmeyen `MASTER_INDEX` alanları `null` — **uydurma yok**

---

## 5. Panel (4 sekme, hash ile)

| Hash | Sekme | İçerik |
|---|---|---|
| `#akis` | Akış | 4 özet kartı, günlük ritim çubuğu (20/30dk/12:00), 5 durum çipi + arama + 4 sıralama, 9 sütunlu tablo (Deneme/Açık + Kaynak kolonları), üretim önerisi bandı |
| `#tutanlar` | Tutanlar & Neyi Tuttu? | `insight` kutusu, 74 tutan kart (`<details>`: hook1/hook2, lines, sahne `t0–t1`, kanıtlar, metrikler, link), yayın türü karşılaştırması, seri çubukları, en iyi 20 |
| `#matris` | Seri × Hook + Format | Isı haritalı seri×hook matrisi, format çubukları, deneme/açık ve emoji etkisi |
| `#arsiv` | Arşiv | Kapatılan 104 kayıtlık eski tekrar-deneme döngüsü + kapatılma nedeni |

---

## 6. Geliştirme İçin Açık Fırsatlar (Claude'a öneriler)

1. **Erken sinyal:** Buffer metrikleri günlük (~24s gecikmeli). Yayından sonraki ilk 1–3 saatteki beğeni/kaydetme oranını yakalamak için saatlik metrik çekimi + `firstSignal` alanı eklenebilir.
2. **Açık yayın kararı:** Veri açık paylaşımların 10 kat iyi tuttuğunu gösteriyor. `feed_new.py` şu an hepsini `deneme` olarak gönderiyor; bir ayar (`audienceMode: "acik" | "deneme" | "mix"`) ile açık yayına geçilebilir (önce kullanıcı onayı alınmalı).
3. **Seri × Format × Hook üçlü cross-tab:** Şu an seri×hook ve format ayrı; üçlü kombinasyon "hangi seride hangi format+hook" sorusunu net yanıtlar.
4. **Görsel kanıt önizlemesi:** Tutan kartlarda `source + t0` ile o sahnenin tek karesi (ffmpeg ile thumbnail) üretip göstermek.
5. **Haftalık özet e-postası / bildirim:** Tutma oranı ve yeni öneri değiştiğinde özet.
6. **Arama/analiz iyileştirmesi:** `format` filtresi, `audience` filtresi, tutma oranına göre sıralama.
7. **UI:** Mobilde matris tablosunun yatay kaydırma deneyimi, grafik kütüphanesi olmadan SVG sparkline (zaman içi izlenme trendi).

---

## 7. Komutlar (doğrulama)

```bash
cd C:\Users\Pc\Documents\ayda-deneme-paneli
python tools\build_panel.py      # panel_data.json üret
cd panel && npm run build && cd ..
python tools\qc.py               # kapsama, toplamlar, eşik, uydurma kontrolü
git add -A && git commit -m "..." && git push   # Vercel otomatik deploy
```

**Git kimliği** (yerel repo): `onurqlp` / `onurqlp@users.noreply.github.com`.

---

## 8. Kurallar / Dikkat

- `panel_data.json` elle düzenlenmez; `tools/build_panel.py` üretir
- API anahtarı repoya asla girmez; `.gitignore` `*key*.txt` içerir
- Yeni sekme eklenirse hash yönlendirmesi ve mobil geri tuşu korunmalı
- `bySeries`, `matrix`, `byFormat`, `byAudience`, `hookTotals`, `emojiImpact` toplamları **yayınlanan sayıya (262)** eşit olmalı — `qc.py` bunu denetler
- Eski tekrar-deneme döngüsü **kapatıldı** (Instagram benzer içerik erişim kısıtı); tekrar etkinleştirilmemeli
- Günlük akış `feed_new.py --run --sync` ile çalışır; kaynak klasöre yeni `.mp4` düştüğünde otomatik yakalar
