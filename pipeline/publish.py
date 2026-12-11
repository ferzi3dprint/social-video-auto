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
    payload = {
        "user": series.get("upload_post_user", ""),
        "title": caption[:2200],
        "platform[]": cfg["publish"]["platforms"],
    }
    if cfg["publish"].get("ai_label"):
        # TikTok: AI-generált tartalom jelölése; Meta oldalon a felirat is jelzi
        payload["is_aigc"] = "true"  # paraméternév az Upload-Post doksi szerint ellenőrizendő
    if cfg.get("dry_run") or not os.getenv("UPLOAD_POST_API_KEY"):
        print("[publish] PRÓBAÜZEM – nem posztolok. Ezt küldeném:")
        print(json.dumps({**payload, "video": os.path.basename(mp4)}, ensure_ascii=False, indent=2))
        return {"dry_run": True, **payload}
    with open(mp4, "rb") as fh:
        r = requests.post(API, headers={"Authorization": f"Apikey {os.environ['UPLOAD_POST_API_KEY']}"},
                          data=payload, files={"video": fh}, timeout=600)
    r.raise_for_status()
    return r.json()
