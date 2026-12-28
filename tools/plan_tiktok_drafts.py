# -*- coding: utf-8 -*-
"""TikTok taslaklarini gunde 5 post olarak planlar.

Kaynak: status=[draft], channel=ayda.dil1 (60 taslak, hepsi video'lu)
Saatler (Europe/Istanbul): 09:30, 13:00, 16:00, 18:30, 21:00
Kullanim:
    python tools/plan_tiktok_drafts.py --plan
    python tools/plan_tiktok_drafts.py --run
"""

import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import Buffer, LOCAL_TZ, load_key, to_iso, utcnow  # noqa: E402

CHANNEL_ID = "6b214197b77058c040d11631"
ORG_ID = "677eeac61ac03b55bd5f842c"
SLOTS = ["09:30", "13:00", "16:00", "18:30", "21:00"]

EDIT_MUTATION = """
mutation EditPost($input: EditPostInput!) {
  editPost(input: $input) {
    __typename
    ... on PostActionSuccess { post { id status dueAt } }
    ... on MutationError { message }
  }
}
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()

    buf = Buffer(load_key())
    r = buf.gql(f"""query {{
      posts(first: 100, input: {{ organizationId: "{ORG_ID}", filter: {{ status: [draft], channelIds: ["{CHANNEL_ID}"] }} }}) {{
        edges {{ node {{ id text createdAt assets {{ id mimeType }} }} }}
      }}
    }}""")
    drafts = [e["node"] for e in (r.get("posts") or {}).get("edges", [])]
    drafts.sort(key=lambda n: n.get("createdAt") or "")
    print(f"Taslak: {len(drafts)} | gunde {len(SLOTS)} post")
    now_local = utcnow().astimezone(LOCAL_TZ)
    day = now_local.date()
    if now_local.strftime("%H:%M") >= SLOTS[-1]:
        day += timedelta(days=1)

    slot_no = sum(1 for s in SLOTS if now_local.strftime("%H:%M") >= s)
    ok = 0
    for d in drafts:
        day = now_local.date() + timedelta(days=slot_no // len(SLOTS))
        hh, mm = SLOTS[slot_no % len(SLOTS)].split(":")
        dt = datetime(day.year, day.month, day.day, int(hh), int(mm), tzinfo=LOCAL_TZ)
        due = to_iso(dt)
        slot_no += 1
        head = (d.get("text") or "").splitlines()[0][:55]
        if args.run:
            res = buf.gql(
                EDIT_MUTATION,
                {
                    "input": {
                        "id": d["id"],
                        "dueAt": due,
                        "mode": "customScheduled",
                        "saveToDraft": False,
                    }
                },
            )
            p = res.get("editPost") or {}
            if p.get("__typename") != "PostActionSuccess":
                print(f"HATA {d['id']}: {p}")
                continue
        ok += 1
        print(f"  {ok:>2}. {due[:16]}Z  {head}")
    print(f"[{'RUN' if args.run else 'PLAN'}] Planlanan: {ok}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
