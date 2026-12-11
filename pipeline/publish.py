"""Posztolás Upload-Poston keresztül (Instagram Reels, Facebook Reels, TikTok egy hívással).

Próbaüzemben (dry_run) csak kiírja, mit küldene.
UPLOAD_POST_API_KEY kell GitHub Secretsben.
"""
import json
import os

import requests

API = "https://api.upload-post.com/api/upload"


def post_video(mp4, script, series, cfg):
    caption = script["caption"].strip()
    if series.get("satire_label"):
        caption += "\n\n" + series["satire_label"]
    caption += "\n\n" + " ".join(script["hashtags"])
    platforms = series.get("platforms") or cfg["publish"]["platforms"]
    first_line = script["caption"].strip().split("\n")[0]
    payload = {
        "user": series.get("upload_post_user", ""),
        "title": caption[:2200],
        "platform[]": platforms,
        "media_type": "REELS",          # Instagram: Reels
        "share_to_feed": "true",
        "youtube_title": (first_line[:95] + " #shorts")[:100],
        "youtube_description": caption[:4900],
    }
    if series.get("facebook_page_id"):
        payload["facebook_page_id"] = series["facebook_page_id"]   # a Nagyi Meséi HU oldalra, ne a személyes profilra
    if cfg["publish"].get("ai_label"):
        # Upload-Post ezt minden platform saját AI-jelölésére leképezi (TikTok is_aigc, Instagram AI info, YouTube)
        payload["is_ai_generated"] = "true"
    if cfg.get("dry_run") or not os.getenv("UPLOAD_POST_API_KEY"):
        print("[publish] PRÓBAÜZEM – nem posztolok. Ezt küldeném:")
        print(json.dumps({**payload, "video": os.path.basename(mp4)}, ensure_ascii=False, indent=2))
        return {"dry_run": True, **payload}
    with open(mp4, "rb") as fh:
        r = requests.post(API, headers={"Authorization": f"Apikey {os.environ['UPLOAD_POST_API_KEY']}"},
                          data=payload, files={"video": fh}, timeout=600)
    r.raise_for_status()
    return r.json()
