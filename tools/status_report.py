# -*- coding: utf-8 -*-
"""Kayit defterindeki her videonun somut Buffer durumunu raporlar.

Kullanim: python tools/status_report.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import Buffer, load_key, load_ledger, metric  # noqa: E402


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = {n["id"]: n for n in buf.sent_posts(org["id"], channel["id"])}
    scheduled = {n["id"]: n for n in buf.scheduled_posts(org["id"], channel["id"])}
    ledger = load_ledger()

    rows = []
    for item in ledger["items"]:
        last = item["attempts"][-1]
        pid = last.get("bufferPostId")
        views = None
        due = None
        if pid and pid in sent:
            state = "yayinlandi"
            views = metric(sent[pid], "views")
        elif pid and pid in scheduled:
            state = "kuyrukta"
            due = scheduled[pid].get("dueAt")
        elif pid:
            state = "bulunamadi"
        elif last.get("cancelled"):
            state = "iptal"
        else:
            state = "deneme-yok"
        rows.append(
            {
                "headline": item["headline"],
                "status": item["status"],
                "attempts": len(item["attempts"]),
                "state": state,
                "views": views,
                "dueAt": due,
            }
        )

    counts = {}
    for r in rows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    dues = sorted(r["dueAt"] for r in rows if r["dueAt"])
    print(f"Toplam kayit: {len(rows)}")
    print("Durum dagilimi:", counts)
    if dues:
        print(f"Kuyruk tarih araligi: {dues[0]} -> {dues[-1]}")
    published = [r for r in rows if r["state"] == "yayinlandi"]
    if published:
        print("\nYayinlanan 2. denemeler (izlenme):")
        for r in sorted(published, key=lambda x: x["views"] or 0):
            print(f"  {r['views']:>6}  {r['headline'][:60]}")
    missing = [r for r in rows if r["state"] == "bulunamadi"]
    if missing:
        print("\nBuffer'da bulunamayanlar:")
        for r in missing:
            print("  " + r["headline"][:60])

    queued = sorted(
        (r for r in rows if r["state"] == "kuyrukta"), key=lambda x: x["dueAt"]
    )
    print(f"\nKuyruktakiler ({len(queued)}):")
    for r in queued:
        print(f"  {r['dueAt'][:10]}  {r['headline'][:55]}")

    pending = [r for r in rows if r["state"] == "deneme-yok"]
    if pending:
        print(f"\nHenuz kuyruga alinmayanlar ({len(pending)}):")
        for r in pending:
            print("  " + r["headline"][:55])
    return 0


if __name__ == "__main__":
    sys.exit(main())
