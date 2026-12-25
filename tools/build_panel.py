# -*- coding: utf-8 -*-
"""Panel verisini yeni icerik akisina gore uretir.

Kullanim: python tools/build_panel.py
"""

import json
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


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = buf.sent_posts(org["id"], channel["id"])
    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    state = load_json(STATE_PATH, {"planned": []})
    ledger = load_json(LEDGER_PATH, {"items": []})

    sched_by_id = {p["id"]: p for p in scheduled}
    sent_by_id = {p["id"]: p for p in sent}
    items = []
    for p in state["planned"]:
        pid = p.get("bufferPostId")
        if pid and pid in sent_by_id:
            n = sent_by_id[pid]
            views = next(
                (
                    m.get("value")
                    for m in (n.get("metrics") or [])
                    if m.get("type") == "views"
                ),
                None,
            )
            status = "tuttu" if (views or 0) >= 500 else "bitti"
            sent_at = n.get("sentAt")
            due = None
        elif pid and pid in sched_by_id:
            status, views, sent_at = "kuyrukta", None, None
            due = sched_by_id[pid].get("dueAt")
        elif pid:
            status, views, sent_at, due = "kapatildi", None, None, None
        else:
            status, views, sent_at, due = "bekliyor", None, None, None
        items.append(
            {
                "id": p["id"],
                "headline": p["hook"],
                "caption": p.get("caption", ""),
                "status": status,
                "dueAt": due,
                "sentAt": sent_at,
                "views": views,
            }
        )
    items.sort(key=lambda x: x["dueAt"] or x["sentAt"] or "9999")
    counts = Counter(i["status"] for i in items)
    today = utcnow().astimezone(LOCAL_TZ).date()
    today_sent = sum(
        1
        for i in items
        if i["sentAt"] and from_iso(i["sentAt"]).astimezone(LOCAL_TZ).date() == today
    )
    data = {
        "updatedAt": to_iso(utcnow()),
        "source": "E:\\AYDASTUDİO\\07_SHORTS_SERI\\TESLIM_EN_IYI",
        "cadence": {
            "dailyTarget": 20,
            "intervalMinutes": 30,
            "startHour": 12,
            "todaySent": today_sent,
            "date": today.isoformat(),
        },
        "settings": {
            "maxViews": 500,
            "minAgeDays": 3,
            "maxAttempts": 2,
            "oldCycleClosed": True,
            "oldCycleClosedReason": "Instagram benzer icerik erisim kisiti",
        },
        "summary": {
            "total": len(items),
            "kuyrukta": counts["kuyrukta"],
            "tuttu": counts["tuttu"],
            "bitti": counts["bitti"],
            "birakildi": counts["kapatildi"] + counts["bekliyor"],
        },
        "oldCycle": {
            "closed": True,
            "archived": len(ledger.get("items", [])),
            "reason": "Instagram benzer icerik uyariisi: eski tekrar-denemeler iptal edildi",
        },
        "items": items,
    }
    save_json(PANEL_DATA_PATH, data)
    print("Panel verisi yazildi:", PANEL_DATA_PATH)
    print("Ozet:", data["summary"], "| cadence:", data["cadence"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
