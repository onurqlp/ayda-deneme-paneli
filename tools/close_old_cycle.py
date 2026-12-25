# -*- coding: utf-8 -*-
"""Eski 72 tekrar-denemeyi Buffer'dan siler ve kayit defterini kapatir.

Instagram 'daha once paylastigin birseye benzedigi icin erisim almayacak' uyariisi
sonrasi eski tekrar-deneme dongusu kapatildi.

Kullanim: python tools/close_old_cycle.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    LEDGER_PATH,
    PANEL_DATA_PATH,
    Buffer,
    build_panel_data,
    load_json,
    load_key,
    save_json,
    to_iso,
    utcnow,
)

DELETE_MUTATION = 'mutation { deletePost(input: { id: "%s" }) { __typename } }'


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    scheduled = {p["id"]: p for p in buf.scheduled_posts(org["id"], channel["id"])}
    ledger = load_json(LEDGER_PATH, None)
    if not ledger:
        print("Kayit defteri yok")
        return 1

    deleted, missing = 0, 0
    for it in ledger["items"]:
        if it["status"] in ("tuttu", "bitti", "kapatildi"):
            continue
        pids = [a["bufferPostId"] for a in it["attempts"] if a.get("bufferPostId")]
        if not pids:
            it["status"] = "kapatildi"
            continue
        # Kuyrukta duran 2. denemeyi sil
        pid = pids[-1]
        if pid in scheduled:
            r = buf.gql(DELETE_MUTATION % pid)
            outcome = (r.get("deletePost") or {}).get("__typename")
            if outcome == "DeletePostSuccess":
                deleted += 1
                it["attempts"][-1]["cancelled"] = True
                it["attempts"][-1]["cancelReason"] = "benzer_icerik_uyarisi"
            else:
                print("SILINEMEDI:", pid, outcome)
                continue
        else:
            missing += 1
        it["status"] = "kapatildi"

    ledger["updatedAt"] = to_iso(utcnow())
    save_json(LEDGER_PATH, ledger)
    save_json(PANEL_DATA_PATH, build_panel_data(ledger))
    print(f"Silinen kuyruk postu: {deleted} | zaten kuyrukta olmayan: {missing}")
    print(
        "Durumlar:",
        {
            s: sum(1 for i in ledger["items"] if i["status"] == s)
            for s in set(i["status"] for i in ledger["items"])
        },
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
