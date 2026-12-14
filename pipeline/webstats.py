"""Weboldal-statisztika a dashboardhoz: látogatók, források, tölcsér (hol esnek ki), rendelések.

Adatforrás: az oldal saját Google Sheetje (Események + Előrendelések fül) egy önálló Apps Script végponton át
(tools/apps_script/weboldal_statisztika.gs). Személyes adat nem jön át, és a nyilvános repóba semmi nem kerül:
az eredmény csak a jelszóval titkosított dashboardba megy.

Oldalanként: web/<oldal>.site.json → "stats_env": "NAGYIMESEI"  ⇒  NAGYIMESEI_STATS_URL + NAGYIMESEI_STATS_KEY secret.
Kézi próba:  python -m pipeline.webstats nagyimesei   (vagy: python -m pipeline.webstats nagyimesei minta.json)
"""
import collections
import datetime as dt
import json
import os
import re
import statistics
import sys
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
TZ = dt.timezone(dt.timedelta(hours=1))  # Budapest (télen); napi bontáshoz elég
DAYS = 30

# A tölcsér lépései: (kulcs, felirat, feltétel a munkamenet eseményeire)
PRODUCT_EV = re.compile(r"^(section_(demo|mesedoboz|tervezd)|lid_open|question_read|recording_|cfg_|book_flip|preset|playback|hero_audio|story_play)")
OFFER_EV = re.compile(r"^(section_(elorendeles|ajandek)|hero_order|sticky_cta|gift_cta|cta_try|giftbox_open|seo_cta)")
STEPS = [
    ("arrived", "Megérkezett", lambda e: True),
    ("stayed", "10 mp-nél tovább maradt", lambda e: any(x.startswith(("time_", "scroll_")) for x in e) or len(e) > 3),
    ("scrolled", "Görgetett (25%+)", lambda e: any(x.startswith("scroll_") for x in e)),
    ("product", "Megnézte a terméket", lambda e: any(PRODUCT_EV.match(x) for x in e)),
    ("offer", "Eljutott az ajánlatig", lambda e: any(OFFER_EV.match(x) for x in e)),
    ("form", "Elkezdte az előrendelést", lambda e: "form_start" in e),
]
SECTIONS = ["demo", "mesedoboz", "tervezd", "ajandek", "videok", "igykeszul", "rolunk", "velemenyek", "elorendeles", "kerdeslista", "gyik"]
SECTION_HU = {"demo": "Kipróbálás", "mesedoboz": "Mesedoboz", "tervezd": "Tervező", "ajandek": "Ajándék", "videok": "Videók",
              "igykeszul": "Így készül", "rolunk": "Rólunk", "velemenyek": "Vélemények", "elorendeles": "Előrendelés",
              "kerdeslista": "50 kérdés", "gyik": "GYIK"}
ACTIONS = {"lid_open": "Kinyitotta a könyvet (demó)", "question_read": "Meghallgatta a kérdést", "recording_start": "Felvételt indított",
           "cfg_go": "Tervezőből tovább", "hero_order": "Felső Előrendelem gomb", "sticky_cta": "Lebegő gomb", "giftbox_show": "Ajándékdoboz feljött",
           "giftbox_open": "Ajándékdobozt kinyitotta", "gift_pdf": "Ajándékkártya PDF", "kerdeslista": "50 kérdés: e-mailt adott",
           "share": "Megosztás", "form_start": "Űrlapot kezdett", "video_tesztlap": "Videó: tesztlap", "video_kulisszak": "Videó: kulisszák",
           "family_open": "Családi oldal", "seo_cta": "Aloldalról tovább a termékhez"}


def _ts(x):
    if not x:
        return None
    s = str(x).strip()
    for f in (lambda v: dt.datetime.fromisoformat(v.replace("Z", "+00:00")),
              lambda v: dt.datetime.strptime(v, "%Y.%m.%d. %H:%M:%S").replace(tzinfo=TZ),
              lambda v: dt.datetime.strptime(v, "%Y.%m.%d %H:%M:%S").replace(tzinfo=TZ)):
        try:
            d = f(s)
            return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
        except Exception:
            pass
    return None


def _col(header, *pats):
    for i, h in enumerate(header):
        if h and any(re.search(p, str(h), re.I) for p in pats):
            return i
    return None


def _source(evs, own=""):
    """Forrás a munkamenet ELSŐ külső 'source' (UTM) és 'page_view' (hivatkozó) eseményéből.
    A saját oldalon belüli lépések (aloldal → főoldal, utm_source=seo) nem írják felül az eredeti forrást."""
    src = med = camp = ""
    for e, d in evs:
        if e == "source":
            q = parse_qs(d or "")
            s_ = (q.get("source") or [""])[0].lower()
            if s_ and s_ != "seo":
                src, med, camp = s_, (q.get("medium") or [""])[0].lower(), (q.get("campaign") or [""])[0]
                break
    if src:
        if src in ("meta", "facebook", "instagram", "fb", "ig"):
            if med in ("paid", "cpc", "ads", ""):
                return "Meta-hirdetés", camp
            return {"facebook": "Facebook", "fb": "Facebook", "instagram": "Instagram", "ig": "Instagram"}.get(src, "Meta") + f" ({med})", camp
        return {"ajanlas": "Ajánlás (megosztott link)", "youtube": "YouTube", "tiktok": "TikTok", "pinterest": "Pinterest",
                "hirlevel": "Hírlevél", "sajto": "Sajtó / cikk", "linkedin": "LinkedIn", "facebook": "Facebook"}.get(src, src.capitalize()) + (f" ({med})" if med and src in ("youtube", "tiktok", "pinterest") else ""), camp
    ref = ""
    for e, d in evs:
        if e == "page_view":
            h = urlparse(d or "").netloc
            if d and not (own and own in h):
                ref = d.lower()
                break
    if not ref:
        return "Közvetlen / ismeretlen", ""
    host = urlparse(ref).netloc or ref
    if "facebook" in host or "instagram" in host or "fb." in host:
        return "Facebook/Instagram (nem hirdetés)", ""
    for k, lbl in (("google", "Google-keresés"), ("bing", "Bing"), ("duckduckgo", "DuckDuckGo"), ("yahoo", "Yahoo"),
                   ("yandex", "Yandex"), ("ecosia", "Ecosia"), ("tiktok", "TikTok"), ("youtube", "YouTube"), ("chatgpt", "ChatGPT"),
                   ("perplexity", "Perplexity")):
        if k in host:
            return lbl, ""
    return host.replace("www.", "")[:40], ""


def analyse(raw, now=None, own="", days=None):
    DAYS = days or globals()["DAYS"]
    now = now or dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(days=DAYS)
    E, O = raw.get("events") or {}, raw.get("orders") or {}
    eh = E.get("header") or []
    ci = {k: _col(eh, *p) for k, p in {"t": [r"^idő|^ido|time|^ts"], "s": [r"munkamenet|session"], "e": [r"esem|event"],
                                        "d": [r"részlet|reszlet|detail"], "p": [r"oldal|page"]}.items()}
    if ci["t"] is None:
        ci.update(t=0, s=1, e=2, d=3, p=4)
    sess = {}
    for r in sorted(E.get("rows") or [], key=lambda r: str(r[ci["t"]]) if ci["t"] is not None and ci["t"] < len(r) else ""):
        g = lambda k: (r[ci[k]] if ci[k] is not None and ci[k] < len(r) else "") or ""
        t = _ts(g("t"))
        if not t or t < start:
            continue
        page = str(g("p"))
        if re.search(r"social-video-auto|localhost|127\.0\.0\.1", page):   # előnézet / teszt
            continue
        sid = str(g("s")) or ("?" + str(t))
        s = sess.setdefault(sid, {"t0": t, "t1": t, "ev": [], "set": set(), "pages": []})
        if page and page not in s["pages"]:
            s["pages"].append(page)
        s["t0"], s["t1"] = min(s["t0"], t), max(s["t1"], t)
        ev, det = str(g("e")), str(g("d"))
        s["ev"].append((ev, det))
        s["set"].add(ev)
    # rendelések
    oh = O.get("header") or []
    ot, os_, ou = _col(oh, r"^idő|^ido|time|^ts|dátum|datum"), _col(oh, r"munkamenet|session"), _col(oh, r"utm|forrás|forras|source")
    ok_ = _col(oh, r"^kind$|típus|tipus")
    orders = []
    for r in O.get("rows") or []:
        t = _ts(r[ot] if ot is not None and ot < len(r) else (r[0] if r else None))
        if not t or t < start:
            continue
        if ok_ is not None and ok_ < len(r) and str(r[ok_]).lower() in ("test", "teszt"):
            continue
        orders.append({"t": t, "session": str(r[os_]) if os_ is not None and os_ < len(r) else "",
                       "utm": str(r[ou]) if ou is not None and ou < len(r) else ""})
    order_sids = {o["session"] for o in orders if o["session"]}

    # munkamenetenként
    rows = []
    for sid, s in sess.items():
        e = s["set"]
        src, camp = _source(s["ev"], own)
        tm = max([int(x[5:-1]) for x in e if re.fullmatch(r"time_\d+s", x)] or [0])
        lv = next((d for ev, d in s["ev"] if ev == "leave"), "")
        m = re.match(r"(\d+)s\s*/\s*(\d+)%", lv or "")
        secs = int(m.group(1)) if m else None
        sc = max([int(x[7:]) for x in e if re.fullmatch(r"scroll_\d+", x)] or [0])
        if m:
            sc = max(sc, int(m.group(2)))
        dur = max(tm, (s["t1"] - s["t0"]).total_seconds())
        if secs is not None and secs < 600:
            dur = max(dur, secs) if tm else min(dur or secs, secs)
        st = {k: f(e) for k, _, f in STEPS}
        st["order"] = sid in order_sids
        rows.append({"sid": sid, "day": s["t0"].astimezone(TZ).date().isoformat(), "src": src, "camp": camp, "steps": st,
                     "dur": round(dur), "scroll": sc, "sections": [x[8:] for x in e if x.startswith("section_")], "ev": e,
                     "landing": (s["pages"] or ["/"])[0]})
    n = len(rows)
    n_orders = len(orders)
    # tölcsér
    funnel = []
    for k, lbl, _ in STEPS:
        funnel.append({"key": k, "label": lbl, "n": sum(1 for r in rows if r["steps"][k])})
    funnel.append({"key": "order", "label": "Előrendelt", "n": max(n_orders, sum(1 for r in rows if r["steps"]["order"]))})
    for i, f in enumerate(funnel):
        prev = funnel[i - 1]["n"] if i else n
        f["pct_all"] = round(f["n"] / n, 4) if n else 0
        f["pct_prev"] = round(f["n"] / prev, 4) if prev else 0
        f["lost"] = max(0, prev - f["n"]) if i else 0
    # források
    by_src = collections.defaultdict(list)
    for r in rows:
        by_src[r["src"]].append(r)
    sources = []
    for src, rs in sorted(by_src.items(), key=lambda kv: -len(kv[1])):
        k = len(rs)
        sources.append({"src": src, "n": k, "stayed": _p(rs, "stayed"), "scrolled": _p(rs, "scrolled"), "product": _p(rs, "product"),
                        "offer": _p(rs, "offer"), "form": sum(1 for r in rs if r["steps"]["form"]),
                        "orders": sum(1 for r in rs if r["steps"]["order"]), "med_dur": _med([r["dur"] for r in rs])})
    camps = collections.Counter(r["camp"] for r in rows if r["camp"])
    # belépő oldalak (melyik oldalra érkeznek: főoldal vagy a kereshető aloldalak)
    by_land = collections.defaultdict(list)
    for r in rows:
        by_land[r["landing"]].append(r)
    landings = [{"page": k, "n": len(v), "offer": _p(v, "offer"), "orders": sum(1 for r in v if r["steps"]["order"]),
                 "search": sum(1 for r in v if r["src"] in ("Google-keresés", "Bing", "DuckDuckGo", "Yahoo", "Yandex", "Ecosia"))}
                for k, v in sorted(by_land.items(), key=lambda kv: -len(kv[1]))][:15]
    # szakaszok elérése (oldal-sorrendben)
    sec = [{"id": s, "label": SECTION_HU.get(s, s), "n": sum(1 for r in rows if s in r["sections"])} for s in SECTIONS]
    for s in sec:
        s["pct"] = round(s["n"] / n, 4) if n else 0
    # görgetési mélység, időtartam
    depth = {str(d): sum(1 for r in rows if r["scroll"] >= d) for d in (0, 25, 50, 75, 100)}
    dur_b = [("< 5 mp", 0, 5), ("5–10 mp", 5, 10), ("10–30 mp", 10, 30), ("30–60 mp", 30, 60), ("1–3 perc", 60, 180), ("3 perc +", 180, 10 ** 9)]
    durs = [{"label": l, "n": sum(1 for r in rows if a <= r["dur"] < b)} for l, a, b in dur_b]
    # műveletek
    cnt = collections.Counter()
    for r in rows:
        for ev in r["ev"]:
            base = ev if ev in ACTIONS else None
            if base:
                cnt[base] += 1
    actions = [{"key": k, "label": ACTIONS[k], "n": cnt[k], "pct": round(cnt[k] / n, 4) if n else 0} for k in ACTIONS if cnt[k]]
    actions.sort(key=lambda a: -a["n"])
    gb = collections.Counter(d or "?" for r in rows for ev, d in sess[r["sid"]]["ev"] if ev == "giftbox_show")
    # napi bontás
    days = [(now.astimezone(TZ).date() - dt.timedelta(days=i)).isoformat() for i in range(DAYS - 1, -1, -1)]
    daily = []
    for d in days:
        rs = [r for r in rows if r["day"] == d]
        daily.append({"date": d, "visits": len(rs), "meta": sum(1 for r in rs if r["src"].startswith("Meta")),
                      "engaged": sum(1 for r in rs if r["steps"]["scrolled"]), "offer": sum(1 for r in rs if r["steps"]["offer"]),
                      "orders": sum(1 for o in orders if o["t"].astimezone(TZ).date().isoformat() == d)})
    engaged = funnel[2]["n"]
    out = {
        "days": DAYS, "visits": n, "orders": n_orders, "conv": round(n_orders / n, 4) if n else None,
        "bounce": round(1 - funnel[1]["n"] / n, 4) if n else None, "engaged": engaged,
        "med_dur": _med([r["dur"] for r in rows]), "leads": cnt["kerdeslista"],
        "funnel": funnel, "sources": sources, "campaigns": camps.most_common(8), "landings": landings, "sections": sec, "depth": depth,
        "durations": durs, "actions": actions, "giftbox": dict(gb), "daily": daily,
    }
    out["insights"] = _insights(out)
    return out


def _p(rs, k):
    return round(sum(1 for r in rs if r["steps"][k]) / len(rs), 4) if rs else 0


def _med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs)) if xs else None


def _insights(w):
    tips = []
    n = w["visits"]
    if n < 20:
        tips.append({"type": "info", "text": f"Az elmúlt {w['days']} napban {n} látogatás volt – ennyiből még óvatosan érdemes következtetni (100+ látogatásnál megbízhatóbb)."})
    if not n:
        return tips
    f = w["funnel"]
    worst = max(f[1:], key=lambda x: x["lost"])
    tips.append({"type": "bad", "text": f"A legtöbb látogatót itt veszítjük el: „{worst['label']}” lépésnél ({worst['lost']} fő, az előző lépés {100 - round(worst['pct_prev'] * 100)}%-a). Ezt érdemes először javítani."})
    if w["bounce"] is not None and w["bounce"] > 0.6:
        tips.append({"type": "bad", "text": f"A látogatók {round(w['bounce'] * 100)}%-a 10 másodpercen belül elmegy: a lap tetejének (cím, kép, ár) kell azonnal meggyőznie, és a hirdetés ígéretének egyeznie kell vele."})
    srcs = [s for s in w["sources"] if s["n"] >= 5]
    if len(srcs) >= 2:
        best = max(srcs, key=lambda s: s["offer"])
        tips.append({"type": "good", "text": f"Az ajánlatig legjobb arányban innen jutnak el: {best['src']} ({round(best['offer'] * 100)}%)."})
    meta = next((s for s in w["sources"] if s["src"] == "Meta-hirdetés"), None)
    if meta and meta["n"] >= 5 and meta["scrolled"] < 0.3:
        tips.append({"type": "bad", "text": f"A Meta-hirdetésből jövők csak {round(meta['scrolled'] * 100)}%-a görget: a hirdetés és az oldal teteje nincs összhangban, vagy rossz a célzás."})
    offer, form = f[4]["n"], f[5]["n"]
    if offer >= 5 and form / offer < 0.2:
        tips.append({"type": "bad", "text": f"Az ajánlatig {offer} fő jutott el, de csak {form} kezdte el az űrlapot: az ár, az ajánlat vagy a bizalom (garancia, szállítás, visszavonhatóság) a gyenge pont."})
    if form >= 3 and f[6]["n"] / form < 0.5:
        tips.append({"type": "bad", "text": f"{form} fő elkezdte az űrlapot, de csak {f[6]['n']} küldte el: az űrlap túl hosszú vagy valami elakasztja."})
    se = sum(s_["n"] for s_ in w["sources"] if s_["src"] in ("Google-keresés", "Bing", "DuckDuckGo", "Yahoo", "Yandex", "Ecosia"))
    tips.append({"type": "trend", "text": f"Keresőből (Google, Bing stb.) {se} látogatás jött ({round(100 * se / n)}%). Ez az ingyenes forgalom; a keresőknek írt aloldalak 1–3 hónap alatt kezdenek hozni."})
    if w["orders"]:
        tips.append({"type": "good", "text": f"{w['orders']} előrendelés az elmúlt {w['days']} napban, konverzió: {str(round(w['conv'] * 100, 1)).replace('.', ',')}%."})
    return tips


def sites():
    """Azok az oldalak, amelyeknek van stats_env beállítása a web/<oldal>.site.json-ban."""
    out = []
    for f in sorted(os.listdir(WEB)) if os.path.isdir(WEB) else []:
        if f.endswith(".site.json"):
            try:
                if json.load(open(os.path.join(WEB, f), encoding="utf-8")).get("stats_env"):
                    out.append(f[:-10])
            except Exception:
                pass
    return out


def fetch(site):
    meta = json.load(open(os.path.join(WEB, f"{site}.site.json"), encoding="utf-8"))
    pre = meta.get("stats_env") or site.upper()
    url, key = os.getenv(f"{pre}_STATS_URL", "").strip(), os.getenv(f"{pre}_STATS_KEY", "").strip()
    if not url or not key:
        print(f"[webstats] {site}: nincs {pre}_STATS_URL / {pre}_STATS_KEY secret – kihagyva")
        return None
    import requests
    r = requests.get(url, params={"key": key}, timeout=120)
    r.raise_for_status()
    d = r.json()
    if d.get("error"):
        raise RuntimeError(d["error"])
    return d


def collect(site, week=False):
    """A dashboardnak: {'site':…, 'url':…, ...elemzés (30 nap), 'week': 7 napos elemzés} vagy None, ha nincs beállítva / hiba van."""
    try:
        raw = fetch(site)
        if raw is None:
            return None
        meta = json.load(open(os.path.join(WEB, f"{site}.site.json"), encoding="utf-8"))
        own = urlparse(meta.get("url") or "").netloc
        out = {"site": site, "url": meta.get("url"), **analyse(raw, own=own)}
        if week:
            w = analyse(raw, own=own, days=7)
            out["week"] = {k: w[k] for k in ("visits", "orders", "conv", "bounce", "funnel", "sources", "landings", "insights", "leads")}
        return out
    except Exception as e:
        print(f"[webstats] {site}: hiba: {str(e)[:200]}")
        return {"site": site, "error": "Az oldal adatai most nem érhetők el."}


if __name__ == "__main__":
    site = sys.argv[1] if len(sys.argv) > 1 else "nagyimesei"
    if len(sys.argv) > 2:
        res = analyse(json.load(open(sys.argv[2], encoding="utf-8")))
    else:
        res = collect(site)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str)[:6000])
