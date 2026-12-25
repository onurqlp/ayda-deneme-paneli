# -*- coding: utf-8 -*-
"""AYDA deneme dongusu.

Buffer'daki Instagram deneme (Trial Reel) paylasimlarini takip eder:
- son 30 gunde paylasilmis, en az 3 gun once yayina girmis, 1.000 alti izlenen Reel'leri bulur,
- bunlari en fazla BIR kez daha deneme olarak kuyruga ekler,
- 2. denemeden sonra bir daha denemez ("bitti" isaretler),
- panel verisini gunceller.

Kullanim:
    python tools/buffer_dongu.py --dry-run
    python tools/buffer_dongu.py --sync
"""

from __future__ import annotations

import argparse
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LEDGER_PATH = DATA_DIR / "trial_ledger.json"
PANEL_DATA_PATH = BASE_DIR / "panel" / "public" / "panel_data.json"
KEY_PATH = Path.home() / ".ayda" / "buffer_key.txt"

API_URL = "https://api.buffer.com"
UPLOADS_URL = "https://uploads.buffer.com/uploads"

TERMINAL_STATUSES = ("tuttu", "bitti", "birakildi")

DEFAULT_SETTINGS = {
    "maxViews": 1000,
    "minAgeDays": 3,
    "maxAttempts": 2,
    "scanWindowDays": 30,
    "maxNewPerRun": 20,
    "dailyTarget": 20,
    "intervalMinutes": 30,
    "startHour": 12,
}

LOCAL_TZ = timezone(timedelta(hours=3))  # Turkiye saati (yaz saati uygulamasi yok)

SENT_QUERY = """
query Sent($org: OrganizationId!, $channel: ChannelId!, $after: String) {
  posts(first: 100, after: $after, input: {
    organizationId: $org
    filter: { status: [sent], channelIds: [$channel] }
  }) {
    edges {
      node {
        id
        text
        sentAt
        dueAt
        externalLink
        metrics { type value }
        metadata { ... on InstagramPostMetadata { type trialReelGraduationStrategy } }
        assets { id mimeType }
      }
    }
    pageInfo { endCursor hasNextPage }
  }
}
"""

SCHEDULED_QUERY = """
query Scheduled($org: OrganizationId!, $channel: ChannelId!, $after: String) {
  posts(first: 100, after: $after, input: {
    organizationId: $org
    filter: { status: [scheduled], channelIds: [$channel] }
  }) {
    edges { node { id text dueAt } }
    pageInfo { endCursor hasNextPage }
  }
}
"""

CREATE_MUTATION = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    __typename
    ... on PostActionSuccess { post { id status dueAt } }
    ... on MutationError { message }
  }
}
"""


# ---------------------------------------------------------------- yardimcilar


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def default_ledger_settings() -> dict:
    return dict(DEFAULT_SETTINGS)


def slot_times(start_hour: int = 12, step_min: int = 30, count: int = 20) -> list[str]:
    base = datetime(2000, 1, 1, start_hour, 0)
    return [
        (base + timedelta(minutes=step_min * i)).strftime("%H:%M") for i in range(count)
    ]


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_key() -> str:
    if not KEY_PATH.exists():
        sys.exit(f"Buffer API anahtari bulunamadi: {KEY_PATH}")
    return KEY_PATH.read_text(encoding="utf-8").strip()


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def shortcode_of(link: str):
    if not link or "/reel/" not in link:
        return None
    return link.split("/reel/")[1].rstrip("/")


def headline_of(text: str, limit: int = 70) -> str:
    line = (
        (text or "").strip().splitlines()[0]
        if (text or "").strip()
        else "(aciklama yok)"
    )
    return line[:limit]


def metric(node: dict, name: str):
    for m in node.get("metrics") or []:
        if m.get("type") == name:
            return m.get("value")
    return None


def http_post(
    url: str, headers: dict, body: bytes, timeout: int = 120
) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


# ---------------------------------------------------------------- Buffer API


class Buffer:
    def __init__(self, key: str):
        self.key = key

    def gql(self, query: str, variables: dict | None = None) -> dict:
        status, raw = http_post(
            API_URL,
            {"Content-Type": "application/json", "Authorization": "Bearer " + self.key},
            json.dumps({"query": query, "variables": variables or {}}).encode(),
        )
        if status >= 400:
            raise RuntimeError(f"HTTP {status}: {raw[:300]!r}")
        body = json.loads(raw)
        if body.get("errors") and not body.get("data"):
            raise RuntimeError(f"GraphQL hatasi: {body['errors']}")
        if body.get("errors"):
            print("UYARI: kismi GraphQL hatalari:", body["errors"])
        return body.get("data") or {}

    def org_and_channel(self):
        data = self.gql("query { account { organizations { id name } } }")
        orgs = data["account"]["organizations"]
        if not orgs:
            raise RuntimeError("Buffer organizasyonu bulunamadi")
        org = orgs[0]
        data = self.gql(
            "query Chan($org: OrganizationId!) { channels(input: { organizationId: $org }) { id displayName service } }",
            {"org": org["id"]},
        )
        channels = [c for c in data["channels"] if c["service"] == "instagram"]
        if not channels:
            raise RuntimeError("Instagram kanali bulunamadi")
        return org, channels[0]

    def _all_pages(self, query: str, org_id: str, channel_id: str) -> list[dict]:
        nodes, after = [], None
        while True:
            data = self.gql(
                query, {"org": org_id, "channel": channel_id, "after": after}
            )
            conn = data["posts"]
            nodes.extend(edge["node"] for edge in conn["edges"])
            if not conn["pageInfo"]["hasNextPage"]:
                return nodes
            after = conn["pageInfo"]["endCursor"]

    def sent_posts(self, org_id: str, channel_id: str) -> list[dict]:
        return self._all_pages(SENT_QUERY, org_id, channel_id)

    def scheduled_posts(self, org_id: str, channel_id: str) -> list[dict]:
        return self._all_pages(SCHEDULED_QUERY, org_id, channel_id)

    def create_trial_post(
        self, channel_id: str, text: str, asset_id: str, due_at: str | None = None
    ) -> dict:
        data = self.gql(
            CREATE_MUTATION,
            {
                "input": {
                    "channelId": channel_id,
                    "text": text,
                    "assets": [{"video": {"id": asset_id}}],
                    "mode": "customScheduled" if due_at else "addToQueue",
                    "schedulingType": "automatic",
                    **({"dueAt": due_at} if due_at else {}),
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
        payload = data["createPost"]
        if payload.get("__typename") != "PostActionSuccess":
            raise RuntimeError(
                f"Post olusturulamadi: {payload.get('__typename')} {payload.get('message', '')}"
            )
        return payload["post"]

    def upload_video(self, file_path: Path, org_id: str) -> str:
        size = file_path.stat().st_size
        if size > 100 * 1024 * 1024:
            raise RuntimeError(
                f"Dosya 100 MB'dan buyuk, tus istemcisi gerekir: {file_path}"
            )
        name = base64.b64encode(file_path.name.encode()).decode()
        org = base64.b64encode(org_id.encode()).decode()
        headers = {
            "Authorization": "Bearer " + self.key,
            "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream",
            "Upload-Length": str(size),
            "Upload-Metadata": f"filename {name},organizationId {org}",
        }
        status, raw = http_post(
            UPLOADS_URL, headers, file_path.read_bytes(), timeout=600
        )
        if status != 201:
            raise RuntimeError(f"Yukleme hatasi {status}: {raw[:300]!r}")
        return json.loads(raw)["id"]


def download_reel(url: str, dest_dir: Path) -> Path:
    out = dest_dir / (url.rstrip("/").split("/")[-1] + ".mp4")
    if out.exists():
        return out
    exe = shutil.which("yt-dlp")
    cmd = [exe] if exe else [sys.executable, "-m", "yt_dlp"]
    subprocess.run(
        cmd + ["--no-playlist", "-q", "--no-warnings", "-o", str(out), url],
        check=True,
        timeout=600,
    )
    if not out.exists():
        raise RuntimeError(f"Indirme basarisiz: {url}")
    return out


# ---------------------------------------------------------------- kayit defteri


def load_ledger() -> dict:
    return load_json(
        LEDGER_PATH,
        {
            "version": 1,
            "updatedAt": to_iso(utcnow()),
            "settings": dict(DEFAULT_SETTINGS),
            "items": [],
        },
    )


def find_item(
    ledger: dict, *, shortcode: str | None = None, buffer_post_id: str | None = None
):
    for item in ledger["items"]:
        if buffer_post_id and any(
            a.get("bufferPostId") == buffer_post_id for a in item["attempts"]
        ):
            return item
        if shortcode and item["shortcode"] == shortcode:
            return item
    return None


def build_panel_data(ledger: dict, today_sent: int = 0) -> dict:
    items = []
    for it in ledger["items"]:
        attempts = it["attempts"]
        items.append(
            {
                "shortcode": it["shortcode"],
                "link": it["link"],
                "headline": it["headline"],
                "status": it["status"],
                "attemptCount": len(attempts),
                "firstViews": attempts[0].get("views"),
                "lastViews": attempts[-1].get("views"),
                "dueAt": attempts[-1].get("dueAt"),
                "lastChecked": it.get("lastChecked"),
            }
        )
    summary = {
        "total": len(items),
        "tuttu": sum(1 for i in items if i["status"] == "tuttu"),
        "kuyrukta": sum(1 for i in items if i["status"] == "kuyrukta"),
        "bitti": sum(1 for i in items if i["status"] == "bitti"),
        "birakildi": sum(1 for i in items if i["status"] == "birakildi"),
    }
    cadence = {
        "dailyTarget": ledger["settings"].get("dailyTarget", 20),
        "intervalMinutes": ledger["settings"].get("intervalMinutes", 30),
        "startHour": ledger["settings"].get("startHour", 12),
        "todaySent": today_sent,
        "date": utcnow().astimezone(LOCAL_TZ).date().isoformat(),
    }
    return {
        "updatedAt": to_iso(utcnow()),
        "settings": ledger["settings"],
        "cadence": cadence,
        "summary": summary,
        "items": items,
    }


def git_sync(message: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=BASE_DIR, check=True)
    commit = subprocess.run(["git", "commit", "-m", message], cwd=BASE_DIR)
    if commit.returncode == 0:
        subprocess.run(["git", "push"], cwd=BASE_DIR, check=True)
    else:
        print("Commit edilecek degisiklik yok, push atlandi.")


# ---------------------------------------------------------------- ana akis


def run(args) -> int:
    buf = Buffer(load_key())
    org, channel = buf.org_and_channel()
    ledger = load_ledger()
    settings = ledger.setdefault("settings", dict(DEFAULT_SETTINGS))
    for key, value in DEFAULT_SETTINGS.items():
        settings.setdefault(key, value)

    max_views = args.max_views if args.max_views is not None else settings["maxViews"]
    min_age = (
        args.min_age_days if args.min_age_days is not None else settings["minAgeDays"]
    )
    max_attempts = settings["maxAttempts"]
    budget = args.max_new if args.max_new is not None else settings["maxNewPerRun"]
    slots = slot_times(
        settings.get("startHour", 12),
        settings.get("intervalMinutes", 30),
        settings.get("dailyTarget", 20),
    )
    queued = buf.scheduled_posts(org["id"], channel["id"])
    used = set()
    for p in queued:
        d = p.get("dueAt")
        if not d:
            continue
        dt = from_iso(d).astimezone(LOCAL_TZ)
        used.add(dt.strftime("%Y-%m-%d %H:%M"))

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

    now = utcnow()
    window_start = now - timedelta(days=settings["scanWindowDays"])
    posts = buf.sent_posts(org["id"], channel["id"])
    print(f"Taranan sent post: {len(posts)}")
    today = now.astimezone(LOCAL_TZ).date()
    today_sent = sum(
        1
        for node in posts
        if node.get("sentAt")
        and "/reel/" in (node.get("externalLink") or "")
        and from_iso(node["sentAt"]).astimezone(LOCAL_TZ).date() == today
    )
    print(f"Bugun paylasilan deneme: {today_sent} / {settings['dailyTarget']}")

    # 1) Tarama ve kayit
    for node in posts:
        ts_raw = node.get("sentAt") or node.get("dueAt")
        if not ts_raw:
            continue
        sent_at = from_iso(ts_raw)
        if sent_at < window_start:
            continue
        link = node.get("externalLink") or ""
        if "/reel/" not in link:
            continue
        views = metric(node, "views")
        if views is None:
            continue
        sc = shortcode_of(link)
        item = find_item(ledger, shortcode=sc, buffer_post_id=node["id"])
        if item is None:
            age_ok = now - sent_at >= timedelta(days=min_age)
            if views >= max_views or not age_ok:
                continue
            item = {
                "shortcode": sc,
                "originalPostId": node["id"],
                "link": link,
                "headline": headline_of(node.get("text")),
                "text": node.get("text") or "",
                "status": "kuyrukta",
                "attempts": [{"n": 1, "checkedAt": to_iso(now), "views": views}],
                "lastChecked": to_iso(now),
            }
            ledger["items"].append(item)
        attempt = next(
            (a for a in item["attempts"] if a.get("bufferPostId") == node["id"]), None
        )
        if attempt is not None:
            attempt["views"] = views
            attempt["checkedAt"] = to_iso(now)
        elif item["shortcode"] == sc:
            item["attempts"][0]["views"] = views
            item["attempts"][0]["checkedAt"] = to_iso(now)

    # 2) Kararlar
    queued = 0
    for item in ledger["items"]:
        if item["status"] in TERMINAL_STATUSES:
            continue
        latest = item["attempts"][-1]
        latest_views = latest.get("views")

        # 2. deneme henüz kuyrukta (ya da yayınlanmadı): bekle
        if latest.get("bufferPostId") and latest_views is None:
            continue

        if latest_views is not None and latest_views >= max_views:
            item["status"] = "tuttu"
            print(f"TUTTU: {item['headline']}")
            continue

        if len(item["attempts"]) >= max_attempts:
            item["status"] = "bitti"
            print(f"BITTI (2. deneme de tutmadi): {item['headline']}")
            continue

        if budget <= 0:
            continue

        try:
            asset_id = None
            for node in posts:
                if node["id"] == item["originalPostId"]:
                    video = next(
                        (
                            a
                            for a in (node.get("assets") or [])
                            if a.get("mimeType") == "video/mp4"
                        ),
                        None,
                    )
                    asset_id = (video or {}).get("id")
                    break

            if args.dry_run:
                print(
                    f"[DRY-RUN] 2. deneme kuyruga eklenebilirdi: {item['headline']} (asset={asset_id or 'YENIDEN YUKLEME'})"
                )
                budget -= 1
                continue

            if not asset_id:
                with tempfile.TemporaryDirectory() as tmp:
                    local = download_reel(item["link"], Path(tmp))
                    asset_id = buf.upload_video(local, org["id"])

            post = buf.create_trial_post(
                channel["id"], item["text"], asset_id, due_at=next_slot()
            )
            item["attempts"].append(
                {
                    "n": len(item["attempts"]) + 1,
                    "checkedAt": to_iso(now),
                    "bufferPostId": post["id"],
                    "dueAt": post.get("dueAt"),
                }
            )
            item["status"] = "kuyrukta"
            budget -= 1
            queued += 1
            print(
                f"KUYRUGA EKLENDI: {item['headline']} -> {post['id']} ({post.get('dueAt')})"
            )
        except Exception as exc:  # noqa: BLE001 - tek kayit patlarsa dongu devam etsin
            print(f"HATA ({item['headline']}): {exc}")

        item["lastChecked"] = to_iso(now)

    # 3) Kaydet
    ledger["updatedAt"] = to_iso(now)
    apply = not args.dry_run
    if apply:
        save_json(LEDGER_PATH, ledger)
        save_json(PANEL_DATA_PATH, build_panel_data(ledger, today_sent=today_sent))
        print(f"Yeni kuyruga eklenen: {queued}")
        if args.sync:
            git_sync(f"dongu: {queued} yeni deneme ({to_iso(now)})")
    else:
        print("[DRY-RUN] Kayit defteri ve panel verisi yazilmadi.")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="AYDA deneme dongusu")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Hicbir post olusturma, sadece ne yapacagini yaz",
    )
    parser.add_argument(
        "--sync", action="store_true", help="Bitince git commit + push yap"
    )
    parser.add_argument(
        "--max-views",
        type=int,
        default=None,
        help="Dusuk izlenme esigi (varsayilan 1000)",
    )
    parser.add_argument(
        "--min-age-days", type=int, default=None, help="Minimum yas, gun (varsayilan 3)"
    )
    parser.add_argument(
        "--max-new",
        type=int,
        default=None,
        help="Bu calismada en fazla kac yeni deneme",
    )
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
