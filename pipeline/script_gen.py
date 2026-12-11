"""Forgatókönyv-generálás: brief -> voiceover + jelenetek + posztszöveg + hashtagek.

provider = "anthropic": Claude API (ANTHROPIC_API_KEY környezeti változó)
provider = "offline":   a brief fájl "script" részét használja (próbaüzem)
"""
import json
import os
import re

import requests

SHOTS = ["wide", "close", "product", "low"]
ACTIONS = ["talk", "lean_in", "shrug", "show_product", "wave", "laugh", "point"]

SYSTEM = """Te egy magyar social media videós szövegíró vagy. 15-20 másodperces,
függőleges (9:16) 3D animált rövidvideók forgatókönyvét írod egy karakternek.
Szabályok:
- A voiceover legyen 30-45 szó, természetes, beszélt magyar nyelven, erős nyitómondattal (hook).
- Bontsd 3-6 beatre. Minden beat: "say" (a voiceover szó szerinti része, sorrendben),
  "shot" (egyike: %s), "action" (egyike: %s).
- A beatek "say" részei együtt pontosan a teljes voiceovert adják ki.
- caption: 1-3 mondatos posztszöveg, emojival mértékkel.
- hashtags: pontosan %%d darab, #-tel kezdődő, ékezet nélküli, kisbetűs.
- Csak érvényes JSON-t adj vissza, magyarázat nélkül:
{"voiceover": str, "beats": [{"say": str, "shot": str, "action": str}], "caption": str, "hashtags": [str]}
""" % (", ".join(SHOTS), ", ".join(ACTIONS))


def _validate(script: dict, n_tags: int) -> dict:
    beats = script.get("beats") or []
    if not beats:
        raise ValueError("A forgatókönyvben nincs beat")
    for b in beats:
        b["shot"] = b.get("shot") if b.get("shot") in SHOTS else "wide"
        b["action"] = b.get("action") if b.get("action") in ACTIONS else "talk"
    if not script.get("voiceover"):
        script["voiceover"] = " ".join(b["say"] for b in beats)
    tags = [t if t.startswith("#") else "#" + t for t in script.get("hashtags", [])]
    tags = [re.sub(r"\s+", "", t.lower()) for t in tags]
    tags = list(dict.fromkeys(tags))
    if len(tags) != n_tags:
        tags = (tags + ["#reels", "#magyar", "#tiktokhu", "#3danimacio", "#rovidvideo"])[:n_tags]
        tags = list(dict.fromkeys(tags))[:n_tags]
    script["hashtags"] = tags
    return script


def generate(brief: dict, series: dict, cfg: dict) -> dict:
    n_tags = int(series.get("hashtags_count", 5))
    provider = cfg["script"]["provider"]

    if provider == "offline" or cfg.get("dry_run") and not os.getenv("ANTHROPIC_API_KEY"):
        if "script" not in brief:
            raise RuntimeError("Offline módban a brief fájlnak tartalmaznia kell a 'script' részt")
        return _validate(dict(brief["script"]), n_tags)

    rules = ""
    if series.get("satire_label"):
        rules = ("\nSZABÁLY: szatíra, csak a megadott kitalált szereplőkkel. Valós, létező személy, párt vagy cég "
                 "nevét ne írd le, és senkinek ne adj a szájába mondatot. A téma lehet közéleti jelenség.\n"
                 "Szereplők: " + "; ".join(c["role"] for c in series.get("cast", {}).values()))
    user = (
        f"Sorozat: {series['title']}\nHangnem: {series.get('tone', '')}{rules}\n"
        f"Felhívás a végén (ha van): {series.get('cta', '')}\n\nBrief:\n{brief['brief']}"
    )
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": cfg["script"]["model"],
            "max_tokens": 1500,
            "system": SYSTEM % n_tags,
            "messages": [{"role": "user", "content": user}],
        },
        timeout=120,
    )
    r.raise_for_status()
    text = "".join(c.get("text", "") for c in r.json()["content"])
    text = text[text.find("{"): text.rfind("}") + 1]
    return _validate(json.loads(text), n_tags)
