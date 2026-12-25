# -*- coding: utf-8 -*-
"""Uctan uca QC: Buffer, panel verisi, analiz toplamlari, uydurma alan kontrolu."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buffer_dongu import (  # noqa: E402
    BASE_DIR,
    LOCAL_TZ,
    PANEL_DATA_PATH,
    Buffer,
    from_iso,
    load_json,
    load_key,
    to_iso,
    utcnow,
)
from new_batch import STATE_PATH  # noqa: E402


def main() -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    sent = buf.sent_posts(org["id"], channel["id"])
    scheduled = buf.scheduled_posts(org["id"], channel["id"])
    state = load_json(STATE_PATH, {"planned": []})
    ledger = load_json(BASE_DIR / "data" / "trial_ledger.json", {"items": []})
    panel = load_json(PANEL_DATA_PATH, {})
    a = panel.get("analysis", {})
    items = panel.get("items", [])

    old_ids = {
        x["bufferPostId"]
        for it in ledger["items"]
        for x in it["attempts"]
        if x.get("bufferPostId")
    }
    new_ids = {p["bufferPostId"] for p in state["planned"]}
    sched_ids = {p["id"] for p in scheduled}
    old_in_queue = len(sched_ids & old_ids)
    new_in_queue = len(sched_ids & new_ids)

    by_day = Counter()
    off_slot = 0
    for p in scheduled:
        d = p.get("dueAt")
        if not d:
            continue
        dt = from_iso(d).astimezone(LOCAL_TZ)
        by_day[dt.date().isoformat()] += 1
        mins = dt.hour * 60 + dt.minute
        if not (720 <= mins <= 1290 and mins % 30 == 0):
            off_slot += 1

    pub = [i for i in items if i.get("sentAt")]
    held = [i for i in items if i["status"] == "tuttu"]
    summary = panel.get("summary", {})
    matrix_sum = sum(
        c["published"] for row in a.get("matrix", {}).values() for c in row.values()
    )
    format_sum = sum(s["published"] for s in a.get("byFormat", {}).values())
    audience_sum = sum(s["published"] for s in a.get("byAudience", {}).values())
    hook_sum = sum(s["published"] for s in a.get("hookTotals", {}).values())
    emoji_sum = sum(s["published"] for s in a.get("emojiImpact", {}).values())
    series_sum = sum(s["published"] for s in a.get("bySeries", {}).values())
    held_ok = all((i.get("views") or 0) >= a.get("threshold", 500) for i in held)
    no_fabrication = all(
        i.get("sozKaniti") is None or isinstance(i["sozKaniti"], str) for i in items
    )
    link_ids = {
        (i.get("externalLink") or "").rstrip("/").split("/")[-1]
        for i in items
        if i.get("externalLink")
    }
    sent_reel_links = {
        (p.get("externalLink") or "").rstrip("/").split("/")[-1]
        for p in sent
        if "/reel/" in (p.get("externalLink") or "")
        or "/p/" in (p.get("externalLink") or "")
    }
    coverage = len(link_ids & sent_reel_links)

    print("=== QC RAPORU", to_iso(utcnow()), "===")
    print(
        f"Buffer: sent={len(sent)} scheduled={len(scheduled)} | yeni kuyruk={new_in_queue}, eski={old_in_queue}, ritim disi={off_slot}"
    )
    print(
        f"Panel: toplam={summary.get('total')} kuyrukta={summary.get('kuyrukta')} tuttu={summary.get('tuttu')} bitti={summary.get('bitti')} ort={summary.get('avgViews')}"
    )
    print(
        f"Yayinlanan: {len(pub)} | toplam kontrol: matrix={matrix_sum} format={format_sum} audience={audience_sum} hook={hook_sum} emoji={emoji_sum} series={series_sum}"
    )
    print(
        f"Tutan esik kontrolu (>=500): {held_ok} | uydurma alan kontrolu: {no_fabrication}"
    )
    print(f"Kapsama (reel+post): {coverage}/{len(sent_reel_links)} | story hariç")
    print(
        "Audience:",
        {
            k: (v["published"], v["held"], v["avgViews"])
            for k, v in a.get("byAudience", {}).items()
        },
    )
    print(
        "Format:",
        {
            k: (v["published"], v["held"], v["avgViews"])
            for k, v in a.get("byFormat", {}).items()
        },
    )
    print(
        "Emoji:",
        {
            k: (v["published"], v["held"], v["avgViews"])
            for k, v in a.get("emojiImpact", {}).items()
        },
    )
    print(
        "Top20:",
        len(a.get("top20", [])),
        "| HeldVideos:",
        len(a.get("heldVideos", [])),
        "| Arsiv:",
        panel.get("archive", {}).get("total"),
    )
    print("Oneri:", (a.get("recommendation") or "")[:220])
    checks = [
        all(
            n == len(pub)
            for n in (
                matrix_sum,
                format_sum,
                audience_sum,
                hook_sum,
                emoji_sum,
                series_sum,
            )
        ),
        len({i["id"] for i in items}) == len(items),
        all(i["status"] == "veri-yok" for i in pub if i["views"] is None),
        held_ok,
        coverage == len(sent_reel_links),
    ]
    print("QC assertions:", checks)
    if not all(checks):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
