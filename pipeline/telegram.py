"""Telegram: előnézet küldése és jóváhagyás ("/ok <id>" vagy "/no <id>").

TELEGRAM_BOT_TOKEN és TELEGRAM_CHAT_ID kell (ugyanaz a bot jó, mint a piaci összefoglalónál).
"""
import json
import os

import requests


def _api(method):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"


def use_channel(name):
    """Sorozatonkénti Telegram: a Ferzi-videók a Ferzi botra mennek, nem a Nagyi meséire."""
    if name == "ferzi" and os.getenv("FERZI_TELEGRAM_BOT_TOKEN") and os.getenv("FERZI_TELEGRAM_CHAT_ID"):
        os.environ["TELEGRAM_BOT_TOKEN"] = os.environ["FERZI_TELEGRAM_BOT_TOKEN"].strip()
        os.environ["TELEGRAM_CHAT_ID"] = os.environ["FERZI_TELEGRAM_CHAT_ID"].strip()
        return True
    if name == "ferzi":       # nincs Ferzi bot beállítva: inkább ne menjen sehova, mint a Nagyi csatornára
        os.environ.pop("TELEGRAM_BOT_TOKEN", None)
        return False
    return False


def enabled():
    return bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"))


def send_preview(mp4, vid, script):
    if not enabled():
        print("[telegram] nincs beállítva, előnézet kihagyva")
        return
    text = (f"🎬 Új videó: {vid}\n\n{script['caption'].strip()}\n{' '.join(script['hashtags'])}\n\n"
            f"Ha jó, nyomd meg a ✅ Mehet gombot, és bekerül a posztolási sorba.")
    with open(mp4, "rb") as fh:
        kb = {"inline_keyboard": [[{"text": "✅ Mehet", "callback_data": f"ok:{vid}"},
                                    {"text": "❌ Nem kell", "callback_data": f"no:{vid}"}]]}
        data = {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": text[:1024],
                "reply_markup": json.dumps(kb), "supports_streaming": "true", **_dims(mp4)}
        requests.post(_api("sendVideo"), data=data, files={"video": fh}, timeout=300).raise_for_status()


def _dims(mp4):
    """Méret + hossz a Telegramnak – enélkül a függőleges videót négyzetesre torzítva mutathatja."""
    import subprocess
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", mp4],
                             capture_output=True, text=True, check=True).stdout
        j = json.loads(out)
        st = j["streams"][0]
        return {"width": st["width"], "height": st["height"], "duration": int(float(j["format"]["duration"]) + 0.5)}
    except Exception:
        return {"width": 1080, "height": 1920}


def send_audio(path, caption=""):
    if not enabled():
        return
    with open(path, "rb") as fh:
        requests.post(_api("sendAudio"), data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": caption[:1024]},
                      files={"audio": fh}, timeout=120).raise_for_status()


def send_text(text):
    if not enabled():
        return
    requests.post(_api("sendMessage"), data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text},
                  timeout=60).raise_for_status()


def decisions():
    """Visszaadja a {vid: 'ok'|'no'} döntéseket az utolsó üzenetekből."""
    if not enabled():
        return {}
    r = None
    for _ in range(3):   # a Telegram néha bontja a kapcsolatot – újrapróbálás, és ha akkor sem megy, most kihagyjuk
        try:
            r = requests.get(_api("getUpdates"), params={"timeout": 0, "allowed_updates": json.dumps(["message", "callback_query"])},
                             timeout=60)
            break
        except requests.exceptions.RequestException as e:
            print("[telegram] getUpdates hiba, újrapróbálom:", e)
            import time; time.sleep(5)
    if r is None:
        return {}
    out = {}
    res = r.json().get("result", [])
    print(f"[telegram] {len(res)} frissítés:", [(list(u.keys())[1], (u.get("message") or {}).get("text"),
                                                 (u.get("callback_query") or {}).get("data")) for u in res][-15:])
    for u in res:
        if "callback_query" in u:
            print("[telegram] gomb:", u["callback_query"].get("data"), u["callback_query"].get("message", {}).get("chat", {}).get("id"))
        cq = u.get("callback_query")
        if cq and str(cq.get("message", {}).get("chat", {}).get("id")) == str(os.environ["TELEGRAM_CHAT_ID"]):
            data = cq.get("data") or ""
            if data.startswith("web:"):  # weboldal-élesítés (pipeline/web.py)
                out.setdefault("_web", []).append(data)
                continue
            dec, _, vid = data.partition(":")
            if dec in ("ok", "no") and vid:
                out[vid] = dec
            continue
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id")) != str(os.environ["TELEGRAM_CHAT_ID"]):
            continue
        txt = (msg.get("text") or "").strip().lower()
        if txt in ("/okall", "mind mehet", "mindet mehet", "mind ok", "mehet mind"):
            out["*"] = "ok"
            continue
        parts = (msg.get("text") or "").split()
        if len(parts) == 2 and parts[0] in ("/ok", "/no"):
            out[parts[1]] = parts[0][1:]
    if res:  # nyugtázás: a feldolgozott frissítések ne jöjjenek újra (a "mind mehet" se hasson a későbbi videókra)
        requests.get(_api("getUpdates"), params={"offset": res[-1]["update_id"] + 1, "timeout": 0}, timeout=60)
    return out
