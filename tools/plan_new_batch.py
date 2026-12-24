# -*- coding: utf-8 -*-
"""TESLIM_EN_IYI icindeki 99 videodan Buffer/Instagram'da paylasilmayanlari tespit eder.

Kullanim: python tools/plan_new_batch.py
Cikti: data/new_batch_plan.json + konsol ozeti
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    BASE_DIR,
    Buffer,
    LEDGER_PATH,
    LOCAL_TZ,
    load_key,
    load_json,
    save_json,
    to_iso,
    utcnow,
)

SOURCE = Path(r"E:\AYDASTUDİO\07_SHORTS_SERI\TESLIM_EN_IYI")
INDEX = SOURCE / "MASTER_INDEX.json"
PLAN_PATH = BASE_DIR / "data" / "new_batch_plan.json"


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = buf.sent_posts(org["id"], channel["id"])
    ledger = load_json(LEDGER_PATH, {"items": []})
    known_texts = set()
    for it in ledger["items"]:
        known_texts.add((it.get("headline") or "").strip()[:40])
    sent_heads = set()
    for n in sent:
        t = (
            (n.get("text") or "").strip().splitlines()[0][:40]
            if (n.get("text") or "").strip()
            else ""
        )
        if t:
            sent_heads.add(t)

    files = sorted(SOURCE.glob("*.mp4"))
    index = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {}
    print(f"Klasorde mp4: {len(files)} | MASTER_INDEX tipi: {type(index).__name__}")
    if isinstance(index, dict):
        print("Index anahtarlari:", list(index.keys())[:8])
    elif isinstance(index, list):
        print(
            "Index ilk kayit:",
            json.dumps(index[0], ensure_ascii=False)[:400] if index else "bos",
        )

    plan = {
        "createdAt": to_iso(utcnow()),
        "source": str(SOURCE),
        "totalFiles": len(files),
        "files": [
            {"name": f.name, "path": str(f), "size": f.stat().st_size} for f in files
        ],
        "indexPreview": index
        if isinstance(index, dict)
        else (index[:3] if isinstance(index, list) else None),
    }
    save_json(PLAN_PATH, plan)
    print(f"Plan yazildi: {PLAN_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
