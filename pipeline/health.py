"""Hibafigyelés: minden weboldal (web/*.site.json) betölt-e, és él-e az előrendelő végpont (Apps Script).
A stats workflow futtatja (naponta kétszer, posztolás után); hiba esetén Telegram-riasztás.
Kézi próba:  python -m pipeline.health"""
import json
import os
import re

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")


def check_site(site):
    meta = json.load(open(os.path.join(WEB, f"{site}.site.json"), encoding="utf-8"))
    url = (meta.get("url") or "").rstrip("/")
    problems = []
    if not url:
        return problems
    try:
        r = requests.get(url + "/", timeout=30)
        if r.status_code != 200 or len(r.text) < 2000:
            problems.append(f"a főoldal nem tölt be rendesen ({r.status_code})")
    except Exception as e:
        problems.append(f"a főoldal nem érhető el ({type(e).__name__})")
    # néhány aloldal a sitemapből
    sm = os.path.join(WEB, site, "sitemap.xml")
    if os.path.exists(sm):
        for u in re.findall(r"<loc>([^<]+)</loc>", open(sm, encoding="utf-8").read())[1:4]:
            try:
                if requests.get(u, timeout=30).status_code >= 400:
                    problems.append(f"nem tölt be: {u}")
            except Exception:
                problems.append(f"nem érhető el: {u}")
    # előrendelő végpont (Apps Script) – a számláló-lekérdezésnek JSON-t kell adnia
    idx = os.path.join(WEB, site, "index.html")
    m = re.search(r'endpoint:\s*"([^"]+)"', open(idx, encoding="utf-8").read()) if os.path.exists(idx) else None
    if m:
        try:
            r = requests.get(m.group(1), params={"count": 1}, timeout=60)
            d = r.json()
            if not isinstance(d, dict) or ("count" not in d and "error" not in d):
                problems.append("az előrendelő végpont furcsa választ ad")
        except Exception as e:
            problems.append(f"az előrendelő végpont nem válaszol ({type(e).__name__}) – az új előrendelések elveszhetnek!")
    return problems


def run(alert=True):
    sites = sorted(f[:-10] for f in os.listdir(WEB) if f.endswith(".site.json")) if os.path.isdir(WEB) else []
    found = {s: check_site(s) for s in sites}
    bad = {s: p for s, p in found.items() if p}
    if bad and alert:
        from . import telegram
        telegram.send_text("🚨 Weboldal-hiba!\n" + "\n".join(f"• {s}: {x}" for s, ps in bad.items() for x in ps) +
                           "\nNézd meg az oldalt; ha az űrlap a hibás, szólj Claude-nak.")
    print("[health]", "OK" if not bad else bad)
    return bad


if __name__ == "__main__":
    run(alert=os.getenv("TELEGRAM_BOT_TOKEN") is not None)
