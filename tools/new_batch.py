# -*- coding: utf-8 -*-
"""99 yeni videodan paylasilmayanlari bulur ve 15 dk / 20 slot bugun planini yapar.

Kullanim:
    python tools/new_batch.py --plan     # sadece plan gosterir
    python tools/new_batch.py --run      # Buffer'a yukle + Trial Reel olarak planla
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    BASE_DIR,
    LEDGER_PATH,
    LOCAL_TZ,
    Buffer,
    from_iso,
    load_json,
    load_key,
    save_json,
    to_iso,
    utcnow,
)
from plan_new_batch import INDEX, SOURCE  # noqa: E402

STATE_PATH = BASE_DIR / "data" / "new_batch_state.json"
CREATE_MUTATION = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    __typename
    ... on PostActionSuccess { post { id status dueAt } }
    ... on MutationError { message }
  }
}
"""


def norm(s: str) -> str:
    return " ".join((s or "").strip().lower().split())[:60]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--date", default=None, help="Bugun icin tarih YYYY-MM-DD")
    ap.add_argument("--start", default="18:15")
    ap.add_argument("--step", type=int, default=15)
    ap.add_argument("--count", type=int, default=20)
    args = ap.parse_args()

    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = buf.sent_posts(org["id"], channel["id"])
    ledger = load_json(LEDGER_PATH, {"items": []})
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    state = load_json(STATE_PATH, {"planned": []})

    # Paylasilmis basliklar (sent + ledger)
    published = set()
    for n in sent:
        t = (
            (n.get("text") or "").strip().splitlines()[0]
            if (n.get("text") or "").strip()
            else ""
        )
        if t:
            published.add(norm(t))
    for it in ledger["items"]:
        published.add(norm(it.get("headline")))
    for p in state.get("planned", []):
        published.add(norm(p["hook"]))

    by_id = {r["id"]: r for r in index if isinstance(r, dict) and r.get("id")}
    candidates = []
    for f in sorted(SOURCE.glob("*.mp4")):
        rec = by_id.get(f.stem, {})
        hook = rec.get("hook1") or ""
        hook2 = rec.get("hook2") or ""
        text = "\n".join(x for x in [hook, hook2] if x)
        candidates.append(
            {
                "id": f.stem,
                "path": str(f),
                "hook": hook,
                "caption": text,
                "status": rec.get("karar", "PASS"),
                "alreadyShared": norm(hook) in published,
            }
        )
    unshared = [c for c in candidates if not c["alreadyShared"]]
    print(
        f"Toplam: {len(candidates)} | Paylasilmamis: {len(unshared)} | Daha once planlanan: {len(state.get('planned', []))}"
    )

    today = (
        datetime.strptime(args.date, "%Y-%m-%d").date()
        if args.date
        else utcnow().astimezone(LOCAL_TZ).date()
    )
    hh, mm = args.start.split(":")
    base = datetime(
        today.year, today.month, today.day, int(hh), int(mm), tzinfo=LOCAL_TZ
    )
    slots = [base + timedelta(minutes=args.step * i) for i in range(args.count)]
    print(
        f"Slotlar: {slots[0].strftime('%H:%M')} ... {slots[-1].strftime('%H:%M')} ({len(slots)} adet)"
    )

    batch = unshared[: len(slots)]
    for i, (c, dt) in enumerate(zip(batch, slots), 1):
        due = to_iso(dt)
        print(f"  {i:>2}. {dt.strftime('%H:%M')}  {c['id']:<14} {c['hook'][:55]}")
        if args.run:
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
                print("   HATA:", p)
                continue
            state["planned"].append(
                {**c, "dueAt": due, "bufferPostId": p["post"]["id"]}
            )
            save_json(STATE_PATH, state)
            print(f"      -> {p['post']['id']} ({p['post'].get('dueAt')})")
    if not args.run:
        print("[PLAN] Hicbir post olusturulmadi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
