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


def _col(head, *pats):
    import re
    for i, h in enumerate(head):
        if h and any(re.search(p, str(h), re.I) for p in pats):
            return i
    return None


def nagyi_orders(raw):
    """Nagyi előrendelések + hírlevél-feliratkozók a CRM-be (Csongor, 2026-12-24).
    Személyes adat NEM megy át: az Apps Script végpont eleve csak a biztonságos oszlopokat adja (név, e-mail, cím, üzenet nélkül);
    a CRM-ben az Ügyfél mező csak egy hivatkozás a Nagyi-táblára. A régi sorok a 'Külső azonosító' alapján nem duplázódnak."""
    import re
    if not raw:
        return None
    O, E = raw.get("orders") or {}, raw.get("events") or {}
    oh = O.get("header") or []
    c = {k: _col(oh, *p) for k, p in {
        "id": [r"^id$", r"azonos"], "t": [r"^idő|^ido|time|^ts$|dátum|datum"], "plan": [r"plan|csomag"], "qty": [r"qty|darab|mennyis"],
        "src": [r"utm|forrás|forras|source"], "status": [r"státusz|statusz|status"], "price": [r"ár$|price|összeg|osszeg"],
        "kind": [r"^kind$|típus|tipus"], "gift": [r"^gift$|ajándék$|ajandek$"], "for": [r"^for$|kinek"], "news": [r"news|hírlevél|hirlevel"],
        "cover": [r"cover|borító|borito"], "color": [r"color|szín|szin|ink|tinta"], "fmt": [r"format"]}.items()}
    g = lambda r, k: (r[c[k]] if c[k] is not None and c[k] < len(r) and r[c[k]] not in (None, "") else "")
    orders, n_news, n_all = [], 0, 0
    for r in O.get("rows") or []:
        if str(g(r, "kind")).lower() in ("test", "teszt"):
            continue
        t = str(g(r, "t"))[:19].replace("T", " ")
        if not t:
            continue
        n_all += 1
        news = bool(re.match(r"^(true|igen|1|yes)$", str(g(r, "news")), re.I))
        n_news += news
        ext = "nm-" + (str(g(r, "id")) or re.sub(r"\D", "", t))
        termek = " · ".join(str(x) for x in ("Nagyi meséi előrendelés", g(r, "plan"), g(r, "cover"), g(r, "color"), g(r, "fmt")) if x)
        if g(r, "qty"):
            termek += f" × {g(r, 'qty')}"
        megj = "; ".join(x for x in (("ajándék" if str(g(r, "gift")).lower() in ("true", "igen", "1", "yes") else ""),
                                       (f"kinek: {g(r, 'for')}" if g(r, "for") else ""), ("hírlevél: igen" if news else "")) if x)
        orders.append({"Dátum": t[:10], "Platform": "weboldal" + (f" ({g(r, 'src')})" if g(r, "src") else ""),
                       "Ügyfél": "lásd Nagyi-tábla (Előrendelések)", "Termék": termek, "Összeg": g(r, "price") or 0,
                       "Állapot": g(r, "status") or "Előrendelt (szállítás 2027 tavasz)", "Megjegyzés": megj, "Külső azonosító": ext})
    # 50 kérdés lista + értesítést kért (az e-mail a részletből már ki van szűrve) – munkamenetenként egyszer
    eh = E.get("header") or []
    ie, idt, isn = _col(eh, r"esem|event"), _col(eh, r"részlet|reszlet|detail"), _col(eh, r"munkamenet|session")
    lead = set()
    for r in E.get("rows") or []:
        if ie is not None and ie < len(r) and str(r[ie]) == "kerdeslista" and idt is not None and "ertesites:igen" in str(r[idt] or ""):
            lead.add(str(r[isn]) if isn is not None and isn < len(r) else str(len(lead)))
    m = {"Előrendelés (összes, 120 nap)": n_all, "Hírlevél-feliratkozó (120 nap, becslés)": n_news + len(lead)}
    print(f"[crm] Nagyi: {n_all} előrendelés, {n_news} hírlevél (űrlap) + {len(lead)} (50 kérdés)")
    return push("nagyimesei", metrics=m, orders=orders, forras="nagyi-weboldal")
