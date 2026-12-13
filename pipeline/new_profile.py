"""Új Upload-Post profil (pl. ferzi_hu) + egyszer használatos bekötő link Telegramra.
A linket NEM írjuk a (nyilvános) logba, csak Telegramon küldjük el."""
import os
import sys

import requests

API = "https://api.upload-post.com/api/uploadposts/users"
H = {"Authorization": f"Apikey {os.environ['UPLOAD_POST_API_KEY']}"}
user = os.environ["PROFILE"].strip()
title = os.environ.get("TITLE", user)

r = requests.post(API, headers=H, json={"username": user}, timeout=60)
print("profil létrehozás:", r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]))
r = requests.post(API + "/generate-jwt", headers=H, timeout=60, json={
    "username": user, "connect_title": title,
    "connect_description": "Kösd be a fiókokat ehhez a profilhoz (Instagram, Facebook-oldal, TikTok, YouTube).",
})
data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
url = data.get("access_url") or data.get("url")
print("bekötő link:", r.status_code, "megvan" if url else f"HIBA {str(data)[:300]}")
if not url:
    sys.exit(1)
tok, chat = os.environ.get("TG_TOKEN", "").strip(), os.environ.get("TG_CHAT", "").strip()
requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", timeout=30, json={
    "chat_id": chat, "parse_mode": "HTML",
    "text": f"🔗 <b>Upload-Post bekötés: {title}</b>\nProfil: <code>{user}</code>\nA link kb. 1 óráig érvényes. Jelentkezz be a fiókokba, és kösd be őket.",
    "reply_markup": {"inline_keyboard": [[{"text": "Fiókok bekötése", "url": url}]]},
}).raise_for_status()
print("link elküldve Telegramra")
