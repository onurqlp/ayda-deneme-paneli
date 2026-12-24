# -*- coding: utf-8 -*-
"""Kuyruktaki yeniden-denemeleri gunluk 20 / 30 dk ritmine planlar.

Baslangic: her gun 12:00 (Turkiye saati), 30 dakika arayla 20 slot
(12:00 ... 21:30). Ilk slot bugun 12:00; bugun saat 12:00 gecmisse yarin 12:00.

Kullanim:
    python tools/plan_schedule.py
    python tools/plan_schedule.py --sync
"""

import argparse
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
    git_sync,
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


def slot_times(start_hour: int = 12, step_min: int = 30, count: int = 20):
    base = datetime(2000, 1, 1, start_hour, 0)
    return [
        (base + timedelta(minutes=step_min * i)).strftime("%H:%M") for i in range(count)
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sync", action="store_true")
    parser.add_argument("--start-hour", type=int, default=12)
    parser.add_argument("--per-day", type=int, default=20)
    parser.add_argument("--step-minutes", type=int, default=30)
    args = parser.parse_args()

    buf = Buffer(
        Path.home()
        .joinpath(".ayda", "buffer_key.txt")
        .read_text(encoding="utf-8")
        .strip()
    )
    org, channel = buf.org_and_channel()
    ledger = load_json(LEDGER_PATH, None)
    if not ledger:
        print("Kayit defteri bulunamadi")
        return 1

    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    tracked = {}
    for item in ledger["items"]:
        for a in item["attempts"]:
            if a.get("bufferPostId"):
                tracked[a["bufferPostId"]] = item
    trial_posts = [p for p in scheduled if p["id"] in tracked]
    trial_posts.sort(key=lambda p: p.get("dueAt") or "9999")
    print(f"Yeniden planlanacak trial post: {len(trial_posts)}")

    slots = slot_times(args.start_hour, args.step_minutes, args.per_day)
    now_local = utcnow().astimezone(LOCAL_TZ)
    start_day = now_local.date()
    if now_local.strftime("%H:%M") >= slots[0]:
        start_day += timedelta(days=1)

    idx = 0
    ok = 0
    for post in trial_posts:
        day = start_day + timedelta(days=idx // len(slots))
        hh, mm = slots[idx % len(slots)].split(":")
        local_dt = datetime(
            day.year, day.month, day.day, int(hh), int(mm), tzinfo=LOCAL_TZ
        )
        due_iso = to_iso(local_dt)
        r = buf.gql(
            EDIT_MUTATION,
            {"input": {"id": post["id"], "dueAt": due_iso, "mode": "customScheduled"}},
        )
        payload = r.get("editPost") or {}
        if payload.get("__typename") != "PostActionSuccess":
            print(f"HATA {post['id']}: {payload}")
            continue
        pid = post["id"]
        if pid in tracked:
            for a in tracked[pid]["attempts"]:
                if a.get("bufferPostId") == pid:
                    a["dueAt"] = due_iso
            tracked[pid]["status"] = "kuyrukta"
        ok += 1
        idx += 1

    ledger["updatedAt"] = to_iso(utcnow())
    today_sent = sum(
        1
        for n in buf.sent_posts(org["id"], channel["id"])
        if n.get("sentAt")
        and "/reel/" in (n.get("externalLink") or "")
        and from_iso(n["sentAt"]).astimezone(LOCAL_TZ).date() == now_local.date()
    )
    save_json(LEDGER_PATH, ledger)
    save_json(PANEL_DATA_PATH, build_panel_data(ledger, today_sent=today_sent))
    print(
        f"Yeniden planlanan: {ok} | ilk: {start_day} {slots[0]} | son: {slots[(ok - 1) % len(slots)]}"
    )
    if args.sync:
        git_sync(f"kuyruk ritmi: {ok} post 12:00 30dk/gun20 ({to_iso(utcnow())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
