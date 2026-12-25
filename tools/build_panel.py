# -*- coding: utf-8 -*-
"""Panel verisini tam ogrenim duzenine gore uretir.

Birlesir:
- Buffer sent (TUM paylasimlar: deneme + acik, /reel/ ve /p/)
- MASTER_INDEX.json (hook, soz/ekran/kazanim kaniti, sahne t0-t1, altyazi)
- data/new_batch_state.json (99 yeni QC'li video)
- data/trial_ledger.json (arsiv + deneme tespiti)

Kullanim: python tools/build_panel.py
"""

import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    BASE_DIR,
    LEDGER_PATH,
    LOCAL_TZ,
    PANEL_DATA_PATH,
    Buffer,
    from_iso,
    load_json,
    load_key,
    save_json,
    to_iso,
    utcnow,
)
from new_batch import STATE_PATH  # noqa: E402
from plan_new_batch import INDEX, SOURCE  # noqa: E402
from publishing import audience as classify_audience, load_mode

THRESHOLD = 500
HOOK_TYPES = ["soru", "kalip", "sahne-gag", "bilgi"]
FORMATS = ["hikaye-dizi", "meydan-okuma", "son-dakika", "reklam-kurs", "diger"]
AUDIENCES = ["deneme", "acik", "bilinmiyor"]
EMOJI_RE = re.compile("[\U0001f300-\U0001faff\u2600-\u27bf]")


def series_of(item_id: str) -> str:
    for prefix in ("BL-YENI", "DZ-YENI", "FM-YENI", "ESRA-S", "ONUR-C", "ONUR-S"):
        if item_id.upper().startswith(prefix):
            return "ONUR" if prefix.startswith("ONUR") else prefix
    return item_id.split("-")[0] or "DIGER"


def hook_type_of(hook: str) -> str:
    h = (hook or "").lower()
    if "?" in hook or re.search(r"\b(ne|nasıl|neden|niye|mı|mi|mu|mü|hangi|kaç)\b", h):
        return "soru"
    if re.search(
        r"(\+|dativ|akkusativ|verb|fiil|präposition|praposition|kalıp|kural|ordnung|modal|satır|satir)",
        h,
    ):
        return "kalip"
    if "!" in hook or re.search(
        r"(şok|başladı|basladi|öldürüldü|olduruldu|felaket|sürpriz|surpriz|gizli|asla)",
        h,
    ):
        return "sahne-gag"
    return "bilgi"


def format_of(text: str) -> str:
    t = (text or "").lower()
    if "🚨" in text or "son dakika" in t:
        return "son-dakika"
    if re.search(
        r"(kurs|başlıyor|basliyor|#almancaöğreniyorum|#almancaogreniyorum|kayıt|sinav|sınav)",
        t,
    ):
        return "reklam-kurs"
    if re.search(r"(\bsam\b|almanca dizi|mektup|suç dosyası|suc dosyasi)", t):
        return "hikaye-dizi"
    if "?" in text or re.search(
        r"(ne kadar güveniyorsun|biliyor musun|peki|nasıl|neden)", t
    ):
        return "meydan-okuma"
    return "diger"


def subtitle_of(rec: dict) -> str:
    cues = rec.get("altyazi_cue_sayisi")
    first = rec.get("altyazi_ilk_cue_tr")
    if first:
        return "gomulu TR"
    if isinstance(cues, (int, float)) and cues > 0:
        return "gomulu (diger)"
    if cues == 0:
        return "yok"
    return "bilinmiyor"


def metrics_of(n: dict | None) -> dict:
    if not n:
        return {}
    return {m["type"]: m.get("value") for m in (n.get("metrics") or []) if "type" in m}


def shortcode_of(link: str) -> str | None:
    if not link:
        return None
    m = re.search(r"/(?:reel|p)/([^/?]+)", link)
    return m.group(1) if m else None


def group_stats(rows: list[dict], pub_only: bool = True) -> dict:
    pub = [i for i in rows if i.get("sentAt")] if pub_only else rows
    held = [i for i in pub if i["status"] == "tuttu"]
    vs = [i["views"] for i in pub if i["views"] is not None]
    top = max(pub, key=lambda i: i["views"] or 0, default=None)
    return {
        "planned": len(rows),
        "published": len(pub),
        "measured": len(vs),
        "held": len(held),
        "holdRate": round(len(held) / len(vs), 3) if vs else None,
        "avgViews": round(sum(vs) / len(vs)) if vs else None,
        "topVideo": {
            "id": top["id"],
            "headline": top["headline"],
            "views": top["views"],
        }
        if top
        else None,
    }


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = buf.sent_posts(org["id"], channel["id"])
    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    sched_by_id = {p["id"]: p for p in scheduled}
    sent_by_id = {p["id"]: p for p in sent}

    state = load_json(STATE_PATH, {"planned": []})
    ledger = load_json(LEDGER_PATH, {"items": []})
    index_list = json.loads(INDEX.read_text(encoding="utf-8"))
    index = {r["id"]: r for r in index_list if isinstance(r, dict) and r.get("id")}
    # Basliktan MASTER_INDEX eslestirmesi (ge missions postlar icin)
    index_by_hook = {
        (r.get("hook1") or "").strip().lower(): r
        for r in index_list
        if isinstance(r, dict) and r.get("hook1")
    }

    # Esleden deneme shortcode/baslik seti + planlanan yeni ID'ler
    old_trial_ids = set()
    for it in ledger.get("items", []):
        for a in it.get("attempts", []):
            if a.get("bufferPostId"):
                old_trial_ids.add(a["bufferPostId"])

    planned_ids = {p["id"] for p in state["planned"]}
    planned_by_pid = {
        p["bufferPostId"]: p for p in state["planned"] if p.get("bufferPostId")
    }
    items = []

    def enrich(rec: dict | None, headline: str) -> dict:
        r = rec or index_by_hook.get((headline or "").strip().lower()) or {}
        return {
            "hook1": r.get("hook1"),
            "hook2": r.get("hook2"),
            "lines": r.get("lines") or [],
            "subtitleType": subtitle_of(r) if r else "bilinmiyor",
            "source": r.get("source"),
            "t0": r.get("t0"),
            "t1": r.get("t1"),
            "sozKaniti": r.get("soz_kaniti"),
            "ekranKaniti": r.get("ekran_kaniti"),
            "kazanimKaniti": r.get("kazanim_kaniti"),
            "gerekce": r.get("gerekce"),
        }

    def audience_of(text: str, pid: str, headline: str, is_new: bool = False) -> str:
        return classify_audience(sent_by_id.get(pid), verified_ids=old_trial_ids)

    def build_item(
        item_id,
        series,
        headline,
        full_text,
        m,
        sent_at,
        due,
        ext_link,
        audience,
        rec,
        status,
        kaynak,
    ):
        ex = enrich(rec, headline)
        return {
            "id": item_id,
            "series": series,
            "kaynak": kaynak,
            "audience": audience,
            "headline": headline,
            "fullText": full_text,
            "hook1": ex["hook1"] or headline,
            "hook2": ex["hook2"],
            "lines": ex["lines"],
            "hookType": hook_type_of(headline),
            "format": format_of(full_text),
            "emoji": bool(EMOJI_RE.search(headline)),
            "subtitleType": ex["subtitleType"],
            "source": ex["source"],
            "t0": ex["t0"],
            "t1": ex["t1"],
            "sozKaniti": ex["sozKaniti"],
            "ekranKaniti": ex["ekranKaniti"],
            "kazanimKaniti": ex["kazanimKaniti"],
            "gerekce": ex["gerekce"],
            "status": status,
            "views": m.get("views"),
            "reactions": m.get("reactions"),
            "saves": m.get("saves"),
            "shares": m.get("shares"),
            "reach": m.get("reach"),
            "externalLink": ext_link,
            "dueAt": due,
            "sentAt": sent_at,
        }

    # 1) 99 yeni QC'li video (kuyrukta + yayinlanan)
    for p in state["planned"]:
        pid = p.get("bufferPostId")
        n_sent = sent_by_id.get(pid) if pid else None
        n_sched = sched_by_id.get(pid) if pid else None
        m = metrics_of(n_sent)
        views = m.get("views")
        if n_sent:
            status = (
                "veri-yok"
                if views is None
                else ("tuttu" if views >= THRESHOLD else "bitti")
            )
            sent_at, due, link = n_sent.get("sentAt"), None, n_sent.get("externalLink")
        elif n_sched:
            status, sent_at, due, link = "kuyrukta", None, n_sched.get("dueAt"), None
        else:
            status, sent_at, due, link = "kapatildi", None, None, None
        rec = index.get(p["id"])
        headline = (rec.get("hook1") if rec else None) or p.get("hook") or ""
        full = (n_sent.get("text") if n_sent else None) or p.get("caption") or headline
        items.append(
            build_item(
                p["id"],
                series_of(p["id"]),
                headline,
                full,
                m,
                sent_at,
                due,
                link,
                classify_audience(
                    n_sent or n_sched, recorded=p.get("audience", "deneme")
                ),
                rec,
                status,
                "yeni",
            )
        )

    # 2) Gecmis sent (99 yeniyle ayni post olmayanlar)
    for n in sent:
        pid = n["id"]
        if pid in planned_by_pid:
            continue
        link = n.get("externalLink") or ""
        shortcode = shortcode_of(link)
        if not shortcode or shortcode in planned_ids:
            continue
        text = n.get("text") or ""
        headline = text.strip().splitlines()[0] if text.strip() else "(aciklama yok)"
        m = metrics_of(n)
        views = m.get("views")
        status = (
            "veri-yok"
            if views is None
            else ("tuttu" if views >= THRESHOLD else "bitti")
        )
        audience = audience_of(text, pid, headline)
        rec = index_by_hook.get(headline.strip().lower())
        items.append(
            build_item(
                shortcode,
                "GECMIS-" + audience.upper(),
                headline,
                text,
                m,
                n.get("sentAt"),
                None,
                link,
                audience,
                rec,
                status,
                "gecmis",
            )
        )

    items.sort(key=lambda x: x["dueAt"] or x["sentAt"] or "9999")
    counts = Counter(i["status"] for i in items)
    pub = [i for i in items if i.get("sentAt")]
    held = sorted(
        [i for i in pub if i["status"] == "tuttu"],
        key=lambda i: i["views"] or 0,
        reverse=True,
    )

    def grp(pred):
        return group_stats([i for i in items if pred(i)])

    by_audience = {a: grp(lambda i, a=a: i["audience"] == a) for a in AUDIENCES}
    series_names = sorted({i["series"] for i in items})
    by_series = {s: grp(lambda i, s=s: i["series"] == s) for s in series_names}
    matrix = {}
    for s in series_names:
        matrix[s] = {
            ht: grp(lambda i, s=s, ht=ht: i["series"] == s and i["hookType"] == ht)
            for ht in HOOK_TYPES
        }
    hook_totals = {ht: grp(lambda i, ht=ht: i["hookType"] == ht) for ht in HOOK_TYPES}
    by_format = {f: grp(lambda i, f=f: i["format"] == f) for f in FORMATS}
    emoji_impact = {
        "var": grp(lambda i: i["emoji"]),
        "yok": grp(lambda i: not i["emoji"]),
    }
    top20 = [
        {
            "id": i["id"],
            "headline": i["headline"],
            "series": i["series"],
            "audience": i["audience"],
            "format": i["format"],
            "hookType": i["hookType"],
            "views": i["views"],
            "externalLink": i["externalLink"],
        }
        for i in sorted(
            [i for i in pub if i["views"] is not None],
            key=lambda i: i["views"],
            reverse=True,
        )[:20]
    ]

    # Otomatik tespit ve uretim onerisi
    insight, recommendation = None, None
    if len(held) >= 2:
        n = len(held)
        parts = []
        for key, label in [
            ("audience", "audience"),
            ("format", "format"),
            ("hookType", "hook"),
            ("emoji", "emoji"),
        ]:
            if key == "emoji":
                c = Counter(
                    "emoji'li" if i["emoji"] else "emojisiz" for i in held
                ).most_common(1)[0]
            else:
                c = Counter(i[key] for i in held).most_common(1)[0]
            if c[1] / n >= 0.5:
                parts.append(f"{c[1]}/{n} {label}: **{c[0]}**")
        insight = (
            "Tutan videoların ortak öğesi: " + " · ".join(parts) + "."
            if parts
            else "Tutan videoların belirgin ortak öğesi yok."
        )
        best_a = max(
            AUDIENCES,
            key=lambda a: (
                by_audience[a]["holdRate"] or 0,
                by_audience[a]["avgViews"] or 0,
            ),
        )
        best_f = max(
            FORMATS,
            key=lambda f: (
                by_format[f]["holdRate"] or 0,
                by_format[f]["avgViews"] or 0,
            ),
        )
        best_h = max(
            HOOK_TYPES,
            key=lambda h: (
                hook_totals[h]["holdRate"] or 0,
                hook_totals[h]["avgViews"] or 0,
            ),
        )
        recommendation = (
            f"Gözlemsel sinyal: **{best_f}** format · **{best_h}** hook. "
            "Bu gruplar ayrı karşılaştırmalardır; birlikte başarı veya neden-sonuç kanıtı değildir. "
            "Yayın türü belirsiz kayıtlar nedeniyle açık/deneme üstünlüğü çıkarılmamalı. "
            "Sonraki partide benzer yayın yaşında, yeni içeriklerle küçük bir pilot yap."
        )
    else:
        recommendation = "Henüz yeterli tutan örnek yok; 500+ izlenmeler geldikçe öneri otomatik oluşur."

    archive = [
        {
            "headline": it.get("headline"),
            "status": it.get("status"),
            "firstViews": it["attempts"][0].get("views")
            if it.get("attempts")
            else None,
            "attemptCount": len(it.get("attempts", [])),
            "lastChecked": it.get("lastChecked"),
        }
        for it in ledger.get("items", [])
    ]

    today = utcnow().astimezone(LOCAL_TZ).date()
    today_sent = sum(
        1
        for i in items
        if i["kaynak"] == "yeni"
        and i["sentAt"]
        and from_iso(i["sentAt"]).astimezone(LOCAL_TZ).date() == today
    )
    data = {
        "updatedAt": to_iso(utcnow()),
        "source": str(SOURCE),
        "cadence": {
            "dailyTarget": 20,
            "intervalMinutes": 30,
            "startHour": 12,
            "todaySent": today_sent,
            "date": today.isoformat(),
        },
        "settings": {
            "threshold": THRESHOLD,
            "maxAttempts": 2,
            "oldCycleClosed": True,
            "audienceMode": load_mode(),
        },
        "summary": {
            "total": len(items),
            "kuyrukta": counts["kuyrukta"],
            "tuttu": counts["tuttu"],
            "bitti": counts["bitti"],
            "birakildi": counts["kapatildi"],
            "avgViews": round(
                sum(i["views"] for i in pub if i["views"] is not None)
                / max(1, sum(1 for i in pub if i["views"] is not None))
            ),
            "published": len(pub),
            "measured": sum(i["views"] is not None for i in pub),
            "veri-yok": counts["veri-yok"],
        },
        "analysis": {
            "threshold": THRESHOLD,
            "byAudience": by_audience,
            "bySeries": by_series,
            "matrix": matrix,
            "hookTotals": hook_totals,
            "byFormat": by_format,
            "emojiImpact": emoji_impact,
            "heldVideos": held,
            "top20": top20,
            "insight": insight,
            "recommendation": recommendation,
        },
        "archive": {
            "closed": True,
            "reason": "Instagram benzer içerik uyarısı: eski tekrar-denemeler iptal edildi",
            "total": len(archive),
            "items": archive,
        },
        "items": items,
    }
    save_json(PANEL_DATA_PATH, data)
    print("Panel verisi:", PANEL_DATA_PATH)
    print("Ozet:", data["summary"])
    print(
        "Audience:",
        {a: (v["published"], v["held"], v["avgViews"]) for a, v in by_audience.items()},
    )
    print(
        "Format:",
        {f: (v["published"], v["held"], v["avgViews"]) for f, v in by_format.items()},
    )
    print("Oneri:", recommendation[:220])
    return 0


if __name__ == "__main__":
    sys.exit(main())
