# -*- coding: utf-8 -*-
"""Tek seferlik: mevcut Buffer durumundan kayit defterini tohumlar.

- Kuyrukta duran yeniden-denemeler  -> status: kuyrukta, attempts: [1, 2]
- Iptal edilen yeniden-denemeler     -> status: birakildi, attempts: [1]
"""

import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    LEDGER_PATH,
    Buffer,
    default_ledger_settings,
    find_item,
    load_key,
    save_json,
    shortcode_of,
    headline_of,
    metric,
    to_iso,
    utcnow,
    from_iso,
)


def main() -> int:
    if LEDGER_PATH.exists():
        print(f"Kayit defteri zaten var, dokunmuyorum: {LEDGER_PATH}")
        return 1

    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    now = utcnow()
    window_start = now - timedelta(days=30)
    min_age = timedelta(days=3)

    posts = buf.sent_posts(org["id"], channel["id"])
    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    print(f"sent={len(posts)} scheduled={len(scheduled)}")

    ledger = {"version": 1, "updatedAt": to_iso(now), "settings": default_ledger_settings(), "items": []}
    ambiguous = []
    for node in posts:
        ts = node.get("sentAt") or node.get("dueAt")
        if not ts:
            continue
        sent_at = from_iso(ts)
        if sent_at < window_start or now - sent_at < min_age:
            continue
        link = node.get("externalLink") or ""
        if "/reel/" not in link:
            continue
        views = metric(node, "views")
        if views is None or views >= 1000:
            continue
        if find_item(ledger, shortcode=shortcode_of(link)):
            continue

        matches = [s for s in scheduled if s.get("text") == node.get("text")]
        attempts = [{"n": 1, "checkedAt": to_iso(now), "views": views}]
        if len(matches) == 1:
            status = "kuyrukta"
            attempts.append(
                {"n": 2, "checkedAt": to_iso(now), "bufferPostId": matches[0]["id"], "dueAt": matches[0].get("dueAt")}
            )
        elif len(matches) == 0:
            status = "birakildi"
            attempts.append({"n": 2, "checkedAt": to_iso(now), "cancelled": True})
        else:
            ambiguous.append({"link": link, "matchCount": len(matches)})
            continue

        ledger["items"].append(
            {
                "shortcode": shortcode_of(link),
                "originalPostId": node["id"],
                "link": link,
                "headline": headline_of(node.get("text")),
                "text": node.get("text") or "",
                "status": status,
                "attempts": attempts,
                "lastChecked": to_iso(now),
            }
        )

    save_json(LEDGER_PATH, ledger)
    counts = {}
    for it in ledger["items"]:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    print(f"Kayit defteri yazildi: {LEDGER_PATH}")
    print("Durumlar:", counts)
    if ambiguous:
        print("BELIRSIZ (elle bak):", ambiguous)
    return 0


if __name__ == "__main__":
    sys.exit(main())
