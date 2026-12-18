"""Upload-Post fiókellenőrzés: érvényes-e a kulcs, és melyik profilhoz milyen platform van bekötve."""
import json
import os

import requests

from . import telegram

r = requests.get("https://api.upload-post.com/api/uploadposts/users",
                 headers={"Authorization": f"Apikey {os.environ.get('UPLOAD_POST_API_KEY', '')}"}, timeout=60)
print(r.status_code, r.text[:3000])
try:   # tömör összesítő a logba: profil → platform: név (@handle), újrakötés kell?
    for prof in r.json().get("profiles", []):
        print("PROFIL", prof.get("username"), "| FB oldal:", prof.get("facebook_page_name"))
        for k, v in (prof.get("social_accounts") or {}).items():
            if isinstance(v, dict):
                print("   ", k, "|", v.get("display_name"), "|", v.get("handle"), "| újrakötés:", v.get("reauth_required"))
except Exception as e:
    print("összesítő hiba:", e)
if r.status_code != 200:
    telegram.send_text(f"⛔️ Upload-Post kulcs ellenőrzése sikertelen ({r.status_code}): {r.text[:300]}")
else:
    lines = []
    data = r.json()
    for prof in data.get("profiles", data if isinstance(data, list) else []):
        name = prof.get("username") or prof.get("user") or "?"
        socials = prof.get("social_accounts") or {}
        connected = [k for k, v in socials.items() if v]
        lines.append(f"• {name}: {', '.join(connected) or 'nincs bekötött platform'}")
    telegram.send_text("✅ Upload-Post kulcs rendben.\n" + ("\n".join(lines) or json.dumps(data)[:800]))
