# -*- coding: utf-8 -*-
"""Paylasilmamis yeni videolarin kalanini ortak 12:00-21:30 slotlarina sıraya alir.

Eski 72 denemenin dolu slotlarini atlar; ayrı liste (new_batch_state.json) tutar.
Kullanim: python tools/queue_new_rest.py [--limit N] [--sync]
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    BASE_DIR,
    Buffer,
    LOCAL_TZ,
    from_iso,
    git_sync,
    load_json,
    load_key,
    save_json,
    to_iso,
    utcnow,
)
from new_batch import CREATE_MUTATION, STATE_PATH, norm  # noqa: E402
from plan_new_batch import INDEX, SOURCE  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--limit", type=int, default=999, help="Bu calismada en fazla kac video"
    )
    ap.add_argument("--sync", action="store_true")
    args = ap.parse_args()

    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    state = load_json(STATE_PATH, {"planned": []})
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    by_id = {r["id"]: r for r in index if isinstance(r, dict) and r.get("id")}
    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    used = {
        from_iso(p["dueAt"]).astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
        for p in scheduled
        if p.get("dueAt")
    }
    slots = [
        (datetime(2000, 1, 1, 12, 0) + timedelta(minutes=30 * i)).strftime("%H:%M")
        for i in range(20)
    ]

    def next_slot():
        now_local = utcnow().astimezone(LOCAL_TZ)
        day = now_local.date()
        for _ in range(365):
            for s in slots:
                hh, mm = s.split(":")
                dt = datetime(
                    day.year, day.month, day.day, int(hh), int(mm), tzinfo=LOCAL_TZ
                )
                key = dt.strftime("%Y-%m-%d %H:%M")
                if key not in used and dt > now_local + timedelta(minutes=10):
                    used.add(key)
                    return to_iso(dt)
            day += timedelta(days=1)
        return None

    planned_hooks = {norm(p["hook"]) for p in state.get("planned", [])}
    rest = []
    for f in sorted(SOURCE.glob("*.mp4")):
        rec = by_id.get(f.stem, {})
        hook = rec.get("hook1") or ""
        if norm(hook) in planned_hooks:
            continue
        rest.append(
            {
                "id": f.stem,
                "path": str(f),
                "hook": hook,
                "caption": "\n".join(x for x in [hook, rec.get("hook2") or ""] if x),
            }
        )
    print(f"Kalan paylasilmamis yeni video: {len(rest)}")

    done = 0
    for c in rest[: args.limit]:
        due = next_slot()
        if not due:
            break
        try:
            asset = buf.upload_video(Path(c["path"]), org["id"])
            r = buf.gql(
                CREATE_MUTATION,
                {
                    "input": {
                        "channelId": channel["id"],
                        "text": c["caption"],
                        "assets": [{"video": {"id": asset}}],
                        "mode": "customScheduled",
                        "dueAt": due,
                        "schedulingType": "automatic",
                        "metadata": {
                            "instagram": {
                                "type": "reel",
                                "shouldShareToFeed": False,
                                "trialReelGraduationStrategy": "manual",
                            }
                        },
                    }
                },
            )
            p = r.get("createPost") or {}
            if p.get("__typename") != "PostActionSuccess":
                print("HATA:", c["id"], p)
                continue
            state["planned"].append(
                {**c, "dueAt": due, "bufferPostId": p["post"]["id"]}
            )
            save_json(STATE_PATH, state)
            done += 1
            print(f"  {done:>2}. {due[:16]}Z  {c['id']:<14} {c['hook'][:45]}")
        except Exception as exc:  # noqa: BLE001
            print("HATA:", c["id"], exc)
    print(f"Siraya alinan: {done}")
    if args.sync and done:
        git_sync(f"yeni parti: {done} video siraya alindi ({to_iso(utcnow())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
