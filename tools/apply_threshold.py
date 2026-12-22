# -*- coding: utf-8 -*-
"""Izlenme esigini degistirir ve mevcut kayitlari yeni kurala gore duzenler.

- settings.maxViews guncellenir.
- Ilk denemesi yeni esigin UZERINDE olan videolar "tuttu" sayilir;
  kuyrukta bekleyen 2. deneme kopyalari Buffer'dan silinir.

Kullanim: python tools/apply_threshold.py 500 [--sync]
"""

import argparse
import sys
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
    load_key,
    load_json,
    metric,
    save_json,
    to_iso,
    utcnow,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("value", type=int, help="Yeni izlenme esigi")
    parser.add_argument("--sync", action="store_true")
    args = parser.parse_args()

    ledger = load_json(LEDGER_PATH, None)
    if not ledger:
        print("Kayit defteri bulunamadi")
        return 1
    old = ledger["settings"].get("maxViews")
    ledger["settings"]["maxViews"] = args.value
    print(f"Eşik: {old} -> {args.value}")

    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = {n["id"]: n for n in buf.sent_posts(org["id"], channel["id"])}
    scheduled = {n["id"]: n for n in buf.scheduled_posts(org["id"], channel["id"])}

    now = utcnow()
    marked, deleted = 0, 0
    for item in ledger["items"]:
        if item["status"] in ("tuttu", "bitti", "birakildi"):
            continue
        best = max((a.get("views") or 0) for a in item["attempts"])
        for a in item["attempts"]:
            if a.get("bufferPostId") in sent:
                best = max(best, metric(sent[a["bufferPostId"]], "views") or 0)
        if best < args.value:
            continue
        last = item["attempts"][-1]
        pid = last.get("bufferPostId")
        if pid and pid in scheduled:
            r = buf.gql(
                f'mutation {{ deletePost(input: {{ id: "{pid}" }}) {{ __typename }} }}'
            )
            outcome = r["deletePost"]["__typename"]
            if outcome == "DeletePostSuccess":
                deleted += 1
                last["deleted"] = True
                print(f"Kuyruktan silindi: {item['headline'][:50]}")
            else:
                print(f"Silinemedi ({outcome}): {item['headline'][:50]}")
                continue
        item["status"] = "tuttu"
        item["lastChecked"] = to_iso(now)
        marked += 1

    ledger["updatedAt"] = to_iso(now)
    today = now.astimezone(LOCAL_TZ).date()
    today_sent = sum(
        1
        for n in sent.values()
        if n.get("sentAt")
        and "/reel/" in (n.get("externalLink") or "")
        and from_iso(n["sentAt"]).astimezone(LOCAL_TZ).date() == today
    )
    save_json(LEDGER_PATH, ledger)
    save_json(PANEL_DATA_PATH, build_panel_data(ledger, today_sent=today_sent))
    print(f"Tuttu isaretlenen: {marked}, kuyruktan silinen kopya: {deleted}")
    if args.sync:
        git_sync(
            f"esik {args.value}: {marked} tuttu, {deleted} kopya iptal ({to_iso(now)})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
