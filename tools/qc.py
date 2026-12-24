# -*- coding: utf-8 -*-
"""Uctan uca QC raporu: Buffer, kayit defteri, panel verisi, ritim."""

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
    metric,
    to_iso,
    utcnow,
)


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = buf.sent_posts(org["id"], channel["id"])
    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    ledger = load_json(LEDGER_PATH, None)
    panel = load_json(PANEL_DATA_PATH, None)

    tracked_ids = {
        a["bufferPostId"]
        for it in (ledger or {}).get("items", [])
        for a in it["attempts"]
        if a.get("bufferPostId")
    }
    trial_sched = [p for p in scheduled if p["id"] in tracked_ids]
    by_day, by_time = Counter(), Counter()
    for p in trial_sched:
        d = p.get("dueAt")
        if not d:
            continue
        dt = from_iso(d).astimezone(LOCAL_TZ)
        by_day[dt.date().isoformat()] += 1
        by_time[dt.strftime("%H:%M")] += 1
    expected_times = [
        (datetime(2000, 1, 1, 12, 0) + timedelta(minutes=30 * i)).strftime("%H:%M")
        for i in range(20)
    ]
    off_schedule = [
        p
        for p in trial_sched
        if p.get("dueAt")
        and from_iso(p["dueAt"]).astimezone(LOCAL_TZ).strftime("%H:%M")
        not in expected_times
    ]

    ledger_status = Counter(it["status"] for it in (ledger or {}).get("items", []))
    attempts = Counter(len(it["attempts"]) for it in (ledger or {}).get("items", []))
    panel_status = (panel or {}).get("summary", {})

    over_threshold = []
    for it in (ledger or {}).get("items", []):
        if it["status"] == "tuttu":
            continue
        for a in it["attempts"]:
            pid = a.get("bufferPostId")
            if pid:
                p = next((n for n in sent if n["id"] == pid), None)
                if p and (metric(p, "views") or 0) >= ledger["settings"]["maxViews"]:
                    over_threshold.append((it["headline"][:40], metric(p, "views")))

    print("=== QC RAPORU", to_iso(utcnow()), "===")
    print(
        f"Buffer: sent={len(sent)} scheduled={len(scheduled)} | tracked scheduled trial={len(trial_sched)}"
    )
    print(
        f"Kanal: {channel.get('displayName')} ({channel.get('service')}), paused={channel.get('isQueuePaused')}"
    )
    print(f"Ayarlar: {ledger['settings']}")
    print(f"Panel cadence: {(panel or {}).get('cadence')}")
    print(
        f"Ledger: toplam={len((ledger or {}).get('items', []))} durum={dict(ledger_status)} deneme_sayisi={dict(attempts)}"
    )
    print(f"Panel summary: {panel_status}")
    print(f"Gunluk dagilim: {dict(sorted(by_day.items()))}")
    print(f"Saat dagilimi: {dict(sorted(by_time.items()))}")
    print(f"Ritim disi (12:00-21:30/30dk) post: {len(off_schedule)}")
    for p in off_schedule[:10]:
        print("   ", p["id"], p.get("dueAt"))
    print(
        f"Esik ustu ama tuttu isaretlenmemis: {len(over_threshold)}", over_threshold[:5]
    )
    print(
        f"Ledger/Panel esit: {len((ledger or {}).get('items', [])) == panel_status.get('total')}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
