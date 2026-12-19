# -*- coding: utf-8 -*-
"""Birakildi isaretli kayitlari tekrar denenebilir hale getirir.

Kullanim:
    python tools/requeue_abandoned.py
    python tools/buffer_dongu.py --sync
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import LEDGER_PATH, load_json, save_json  # noqa: E402


def main() -> int:
    ledger = load_json(LEDGER_PATH, None)
    if not ledger:
        print("Kayit defteri bulunamadi")
        return 1
    count = 0
    for item in ledger["items"]:
        if item["status"] != "birakildi":
            continue
        item["attempts"] = [a for a in item["attempts"] if not a.get("cancelled")]
        item["status"] = "kuyrukta"
        count += 1
    save_json(LEDGER_PATH, ledger)
    print(f"{count} kayit tekrar denenebilir hale getirildi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
