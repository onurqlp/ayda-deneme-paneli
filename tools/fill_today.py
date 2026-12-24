# -*- coding: utf-8 -*-
"""Bugunun kalan 12:00-21:30 slotlarini doldurur (sonraki gunlerden post ceker).

Kullanim: python tools/fill_today.py
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    Buffer,
    LEDGER_PATH,
    LOCAL_TZ,
    PANEL_DATA_PATH,
    build_panel_data,
    from_iso,
    load_key,
    load_json,
    save_json,
    to_iso,
    utcnow,
)

EDIT_MUTATION = """
mutation EditPost($input: EditPostInput!) {
  editPost(input: $input) {
    __typename
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}
"""


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    now_local = utcnow().astimezone(LOCAL_TZ)
    today = now_local.date()
    slots = [
        (datetime(2000, 1, 1, 12, 0) + timedelta(minutes=30 * i)).strftime("%H:%M")
        for i in range(20)
    ]

    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    used = {
        from_iso(p["dueAt"]).astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
        for p in scheduled
        if p.get("dueAt")
    }
    free = []
    for s in slots:
        hh, mm = s.split(":")
        dt = datetime(
            today.year, today.month, today.day, int(hh), int(mm), tzinfo=LOCAL_TZ
        )
        if (
            dt > now_local + timedelta(minutes=3)
            and dt.strftime("%Y-%m-%d %H:%M") not in used
        ):
            free.append(dt)
    print(f"Bugun bos slot: {len(free)} -> {[d.strftime('%H:%M') for d in free]}")
    if not free:
        return 0

    ledger = load_json(LEDGER_PATH, None)
    tracked = {
        a["bufferPostId"]: it
        for it in (ledger or {}).get("items", [])
        for a in it["attempts"]
        if a.get("bufferPostId")
    }
    # En erken gelecekten(post tomorrow) al
    pool = sorted(
        (p for p in scheduled if p["id"] in tracked and p.get("dueAt")),
        key=lambda p: p["dueAt"],
    )
    moved = 0
    for dt in free:
        p = pool[moved]
        if not p:
            break
        due_iso = to_iso(dt)
        r = buf.gql(
            EDIT_MUTATION,
            {"input": {"id": p["id"], "dueAt": due_iso, "mode": "customScheduled"}},
        )
        if (r.get("editPost") or {}).get("__typename") == "PostActionSuccess":
            for a in tracked[p["id"]]["attempts"]:
                if a.get("bufferPostId") == p["id"]:
                    a["dueAt"] = due_iso
            moved += 1
            print(f"  {p['id']} -> {dt.strftime('%H:%M')}")
        else:
            print("HATA:", r)
    save_json(LEDGER_PATH, ledger)
    sent = buf.sent_posts(org["id"], channel["id"])
    today_sent = sum(
        1
        for n in sent
        if n.get("sentAt")
        and "/reel/" in (n.get("externalLink") or "")
        and from_iso(n["sentAt"]).astimezone(LOCAL_TZ).date() == today
    )
    save_json(PANEL_DATA_PATH, build_panel_data(ledger, today_sent=today_sent))
    print(f"Bugune cekilen: {moved}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
