"""Telegram: előnézet küldése és jóváhagyás ("/ok <id>" vagy "/no <id>").

TELEGRAM_BOT_TOKEN és TELEGRAM_CHAT_ID kell (ugyanaz a bot jó, mint a piaci összefoglalónál).
"""
import os

import requests


def _api(method):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"


def enabled():
    return bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"))


def send_preview(mp4, vid, script):
    if not enabled():
        print("[telegram] nincs beállítva, előnézet kihagyva")
        return
    text = (f"🎬 Új videó: {vid}\n\n{script['caption'].strip()}\n{' '.join(script['hashtags'])}\n\n"
            f"Jóváhagyás a posztolási sorba: /ok {vid}   Elvetés: /no {vid}")
    with open(mp4, "rb") as fh:
        requests.post(_api("sendVideo"), data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": text[:1024]},
                      files={"video": fh}, timeout=300).raise_for_status()


def send_text(text):
    if not enabled():
        return
    requests.post(_api("sendMessage"), data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text},
                  timeout=60).raise_for_status()


def decisions():
    """Visszaadja a {vid: 'ok'|'no'} döntéseket az utolsó üzenetekből."""
    if not enabled():
        return {}
    r = requests.get(_api("getUpdates"), params={"timeout": 0}, timeout=60)
    out = {}
    for u in r.json().get("result", []):
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id")) != str(os.environ["TELEGRAM_CHAT_ID"]):
            continue
        parts = (msg.get("text") or "").split()
        if len(parts) == 2 and parts[0] in ("/ok", "/no"):
            out[parts[1]] = parts[0][1:]
    return out
