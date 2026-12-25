# -*- coding: utf-8 -*-
"""Validated publishing configuration; never changes existing posts."""

from buffer_dongu import BASE_DIR, load_json

CONFIG_PATH = BASE_DIR / "data" / "publishing_settings.json"


def load_mode():
    mode = load_json(CONFIG_PATH, {}).get("audienceMode", "deneme")
    if mode not in ("deneme", "acik"):
        raise ValueError("audienceMode must be deneme or acik")
    return mode


def post_input(channel_id, caption, asset_id, due, mode):
    if mode not in ("deneme", "acik"):
        raise ValueError("Invalid audience mode")
    instagram = {"type": "reel", "shouldShareToFeed": mode == "acik"}
    if mode == "deneme":
        instagram["trialReelGraduationStrategy"] = "manual"
    return {
        "channelId": channel_id,
        "text": caption,
        "assets": [{"video": {"id": asset_id}}],
        "mode": "customScheduled",
        "dueAt": due,
        "schedulingType": "automatic",
        "metadata": {"instagram": instagram},
    }


def audience(node, recorded=None, verified_ids=()):
    if recorded in ("deneme", "acik"):
        return recorded
    metadata = (node or {}).get("metadata") or {}
    if metadata.get("trialReelGraduationStrategy") in ("manual", "automatic"):
        return "deneme"
    text = ((node or {}).get("text") or "").lower()
    if (node or {}).get("id") in verified_ids or "deneme reel" in text:
        return "deneme"
    # Missing strategy is not proof that a post was public (graduation/import).
    return "bilinmiyor"
