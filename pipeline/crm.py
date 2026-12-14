"""Adatküldés a Házi CRM-be (ferzi3dprint.github.io/crm, motor: Google Apps Script).
Secretek: CRM_URL (a motor /exec címe), CRM_KEY (a KEY). Ha nincsenek beállítva, csendben kihagyja.
A stats workflow hívja: a Nagyi meséi napi mutatói (videók, követők, weboldal) a CRM „Mutatók” lapjára kerülnek."""
import os

import requests


def push(vallalkozas, metrics=None, orders=None, money=None, events=None, forras="social-video-auto"):
    url, key = os.getenv("CRM_URL", "").strip(), os.getenv("CRM_KEY", "").strip()
    if not url or not key:
        print("[crm] nincs CRM_URL / CRM_KEY – kihagyva")
        return None
    body = {"key": key, "action": "import", "vallalkozas": vallalkozas, "forras": forras}
    for k, v in (("metrics", metrics), ("orders", orders), ("money", money), ("events", events)):
        if v:
            body[k] = v
    try:
        r = requests.post(url, json=body, headers={"Content-Type": "text/plain;charset=utf-8"}, timeout=120)
        d = r.json()
        print("[crm]", d)
        return d
    except Exception as e:
        print("[crm] hiba:", str(e)[:200])
        return None


def from_stats(data):
    t = data["totals"]
    m = {"Videómegtekintés (össz)": t.get("views"), "Követők (4 platform)": t.get("followers"), "Kint lévő videók": t.get("videos"),
         "Lájkok (össz)": t.get("likes"), "Kommentek (össz)": t.get("comments")}
    for w in data.get("web") or []:
        if w.get("visits") is not None:
            f = {x["key"]: x["n"] for x in w["funnel"]}
            m.update({"Weboldal-látogatás (30 nap)": w["visits"], "Ajánlatig jutott (30 nap)": f.get("offer"),
                      "Előrendelés (30 nap)": w["orders"], "50 kérdés feliratkozó (30 nap)": w.get("leads")})
    return push("nagyimesei", metrics={k: v for k, v in m.items() if v is not None})
