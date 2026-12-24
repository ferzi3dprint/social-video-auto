"""Statisztika: az Upload-Post analitikájából videónkénti és platformonkénti számok, napi előzmény,
értékelés (mi működik), dashboard-adat és napi Telegram-összesítő.

    python -m pipeline.stats            # lekérés + stats/ frissítés + dashboard build
    python -m pipeline.stats --telegram # ugyanez + napi összesítő Telegramra
"""
import datetime as dt
import glob
import json
import os
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

import requests
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = os.path.join(ROOT, "stats")
HIST = os.path.join(STATS, "history.json")
LATEST = os.path.join(STATS, "latest.json")
API = "https://api.upload-post.com/api"
TZ = ZoneInfo("Europe/Budapest")
PLATFORMS = ["instagram", "facebook", "tiktok", "youtube"]
PLAT_HU = {"instagram": "Instagram", "facebook": "Facebook", "tiktok": "TikTok", "youtube": "YouTube"}
CAST_HU = {"bence": "Bence", "nagyi": "Nagyi", "lili": "Lili", "papa": "Papa", "anya": "Anya", "apa": "Apa"}
MOOD_HU = {"reggel": "reggel", "delutan": "délután", "este": "este", "ejjel": "éjjel"}

# a platformok eltérő mezőnevei -> egységes kulcsok
KEYS = {
    "views": ["views", "video_views", "play_count", "plays", "impressions"],
    "reach": ["reach", "unique_views"],
    "likes": ["likes", "like_count", "reactions"],
    "comments": ["comments", "comment_count"],
    "shares": ["shares", "share_count"],
    "saves": ["saves", "favorites", "collects", "saved"],
}


def _h():
    return {"Authorization": f"Apikey {os.environ['UPLOAD_POST_API_KEY']}"}


def norm(m):
    out = {}
    for k, alts in KEYS.items():
        for a in alts:
            v = (m or {}).get(a)
            if isinstance(v, (int, float)):
                out[k] = int(v)
                break
        else:
            out[k] = 0
    return out


def _videos():
    """A kiposztolt videók és a hozzájuk tartozó request_id-k, téma- és jelenetadatok."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "output", "*", "status.json"))):
        st = json.load(open(p, encoding="utf-8"))
        if st.get("state") != "posted":
            continue
        wd = os.path.dirname(p)
        rids = [x for x in [(st.get("result") or {}).get("request_id")] if x]
        rids += [(e.get("result") or {}).get("request_id") for e in st.get("extra_posts", []) if (e.get("result") or {}).get("request_id")]
        script = {}
        if os.path.exists(os.path.join(wd, "script.json")):
            script = json.load(open(os.path.join(wd, "script.json"), encoding="utf-8"))
        brief = {}
        bp = os.path.join(ROOT, "briefs", "done", (st.get("order") or "").split(".yaml")[0] + ".yaml")
        if os.path.exists(bp):
            try:
                brief = yaml.safe_load(open(bp, encoding="utf-8")) or {}
            except Exception:
                brief = {}
        scene = brief.get("scene") or {}
        beats = script.get("beats") or []
        speakers = sorted({b.get("speaker") for b in beats if b.get("speaker")}) or (scene.get("cast") or ["nagyi"])
        posted = st.get("posted_at", "")
        try:  # a posted_at UTC
            local = dt.datetime.strptime(posted, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc).astimezone(TZ)
        except ValueError:
            local = None
        out.append({
            "id": st["id"], "title": brief.get("brief") or st["id"], "series": st.get("series"),
            "posted_local": local.strftime("%Y-%m-%d %H:%M") if local else posted,
            "slot": ("délben" if local and local.hour < 15 else "este") if local else "?",
            "weekday": ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"][local.weekday()] if local else "?",
            "cast": speakers, "props": scene.get("props") or [], "mood": scene.get("mood") or "delutan",
            "decor": scene.get("decor"), "hook_text": script.get("hook_text", ""),
            "hook_words": len((beats[0].get("say") if beats else "").split()),
            "words": len((script.get("voiceover") or "").split()), "caption": script.get("caption", ""),
            "hashtags": script.get("hashtags", []), "request_ids": rids, "product": scene.get("product") or "",
        })
    # külön (post-file) posztok – pl. a Ferzi-videók
    ep = os.path.join(STATS, "posts_extra.json")
    for e in (json.load(open(ep, encoding="utf-8")) if os.path.exists(ep) else []):
        if not e.get("request_id"):
            continue
        try:
            local = dt.datetime.strptime(e["posted_at"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc).astimezone(TZ)
        except (ValueError, KeyError):
            local = None
        out.append({"id": e["id"], "title": (e.get("caption") or e["id"]).split("\n")[0][:90], "series": e.get("series"),
                    "posted_local": local.strftime("%Y-%m-%d %H:%M") if local else e.get("posted_at", ""),
                    "slot": ("délben" if local and local.hour < 15 else "este") if local else "?",
                    "weekday": ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"][local.weekday()] if local else "?",
                    "cast": ["csongor"], "props": [], "mood": "delutan", "decor": None, "hook_text": e.get("hook_text", ""),
                    "hook_words": 0, "words": 0, "caption": e.get("caption", ""), "hashtags": e.get("hashtags", []),
                    "request_ids": [e["request_id"]], "product": e.get("product", ""), "profile": e.get("profile")})
    return out


def fetch_post(rid):
    r = requests.get(f"{API}/uploadposts/post-analytics/{rid}", headers=_h(), timeout=90)
    if r.status_code != 200:
        print(f"[stats] {rid}: HTTP {r.status_code} {r.text[:200]}")
        return {}
    res = {}
    for plat, d in (r.json().get("platforms") or {}).items():
        if not isinstance(d, dict):
            continue
        if d.get("post_metrics_error"):
            print(f"[stats] {rid}/{plat}: {d.get('post_metrics_error')}")
        res[plat] = {"url": d.get("post_url"), "metrics": norm(d.get("post_metrics")),
                     "raw": d.get("post_metrics") or {}, "followers": (d.get("profile_snapshot_latest") or {}).get("followers")}
    return res


def fetch_profile(cfg, series_id="nagyi_mesei", user=None):
    ser = cfg["series"][series_id]
    user = user or ser.get("upload_post_user") or "default"
    out = {}
    for plat in PLATFORMS:
        params = {"platforms": plat}
        if plat == "facebook" and ser.get("facebook_page_id"):
            params["page_id"] = ser["facebook_page_id"]
        try:
            r = requests.get(f"{API}/analytics/{user}", headers=_h(), params=params, timeout=90)
            d = (r.json() or {}).get(plat) or {}
        except Exception as e:
            print(f"[stats] profil {plat}: {e}")
            continue
        if not isinstance(d, dict) or d.get("error"):
            print(f"[stats] profil {plat}: {str(d)[:200]}")
            continue
        out[plat] = {"followers": d.get("followers"), "reach": d.get("reach"), "views": d.get("views"),
                     "impressions": d.get("impressions"), "profile_views": d.get("profileViews"),
                     "watch_minutes": d.get("watch_time_minutes"), "avg_view_sec": d.get("average_view_duration_seconds")}
    return out


# --- értékelés ----------------------------------------------------------------

def _n(x):
    return f"{x:,}".replace(",", " ")


def _tot(m):
    return sum(m.get(k, 0) for k in ("likes", "comments", "shares", "saves"))


def _avg_by(videos, keyf):
    g = defaultdict(list)
    for v in videos:
        for k in keyf(v):
            g[k].append(v["total"]["views"])
    return {k: {"n": len(x), "avg": round(sum(x) / len(x))} for k, x in g.items()}


def insights(videos, profile, kind="nagyi"):
    """Szabályalapú, magyar nyelvű következtetések. Kevés adatnál óvatos."""
    tips, ready = [], [v for v in videos if v.get("age_h", 0) >= 24]
    if len(ready) < 3:
        tips.append({"type": "info", "text": f"Még kevés a legalább 1 napos videó ({len(ready)} db). "
                     "Megbízható következtetés kb. 8–10 videó után lesz; addig csak a nyers számokat érdemes nézni."})
        base = ready or videos
    else:
        base = ready
    if not base:
        return tips, {}
    avg = sum(v["total"]["views"] for v in base) / len(base)
    best = max(base, key=lambda v: v["total"]["views"])
    worst = min(base, key=lambda v: v["total"]["views"])
    if len(base) >= 2 and avg > 0:
        ratio = f"{best['total']['views'] / avg:.1f}".replace(".", ",")
        tips.append({"type": "good", "text": f"Legjobb: „{best['title']}” – {_n(best['total']['views'])} megtekintés "
                     f"(az átlag {ratio}-szerese). Érdemes hasonló témát/szereplőt/hookot hozni."})
        if worst["id"] != best["id"]:
            tips.append({"type": "bad", "text": f"Leggyengébb: „{worst['title']}” – {worst['total']['views']:,} megtekintés. "
                         f"Hook: „{worst['hook_text']}”. Ilyen nyitást/témát ritkábban.".replace(",", " ")})
    if kind == "ferzi":
        groups = {
            "Termék": _avg_by(base, lambda v: [v.get("product") or "?"]),
            "Szereplők": _avg_by(base, lambda v: ["párbeszéd (főnök/anyós)" if len(v["cast"]) > 1 else "monológ"]),
            "Időpont": _avg_by(base, lambda v: [v["slot"]]),
            "Nap": _avg_by(base, lambda v: [v["weekday"]]),
        }
    else:
        groups = {
            "Szereplő": _avg_by(base, lambda v: [CAST_HU.get(c, c) for c in v["cast"] if c != "nagyi"] or ["csak Nagyi"]),
            "Időpont": _avg_by(base, lambda v: [v["slot"]]),
            "Napszak a jelenetben": _avg_by(base, lambda v: [MOOD_HU.get(v["mood"], v["mood"])]),
            "Nap": _avg_by(base, lambda v: [v["weekday"]]),
        }
    if len(base) >= 4:
        for name, g in groups.items():
            cand = [(k, x) for k, x in g.items() if x["n"] >= 2]
            if len(cand) >= 2:
                hi = max(cand, key=lambda kv: kv[1]["avg"])
                lo = min(cand, key=lambda kv: kv[1]["avg"])
                if lo[1]["avg"] and hi[1]["avg"] >= 1.3 * lo[1]["avg"]:
                    tips.append({"type": "trend", "text": f"{name}: „{hi[0]}” átlag {hi[1]['avg']:,} vs. „{lo[0]}” {lo[1]['avg']:,} megtekintés "
                                 f"→ több „{hi[0]}” legyen.".replace(",", " ")})
    # platformok
    pv = defaultdict(int)
    for v in base:
        for p, d in v["platforms"].items():
            pv[p] += d["metrics"]["views"]
    if pv:
        top = max(pv, key=pv.get)
        share = pv[top] / max(1, sum(pv.values()))
        tips.append({"type": "trend", "text": f"Legerősebb platform: {PLAT_HU.get(top, top)} – a megtekintések {share:.0%}-a innen jön. "
                     "Az ottani trendekhez (hang, hossz, hook) érdemes igazítani."})
    # mentés/megosztás = a „hasznos/szerethető” jel
    sv = sorted(base, key=lambda v: (v["total"]["saves"] + v["total"]["shares"]) / max(1, v["total"]["views"]), reverse=True)
    if sv and sv[0]["total"]["views"] >= 50 and (sv[0]["total"]["saves"] + sv[0]["total"]["shares"]):
        tips.append({"type": "good", "text": f"Legtöbb mentés+megosztás arányosan: „{sv[0]['title']}”. "
                     "Ez mutatja, mit tartanak a nézők hasznosnak vagy továbbküldésre méltónak – ebből jöhet folytatás."})
    return tips, groups


# --- fő folyamat ---------------------------------------------------------------

def is_ferzi(v):
    return str(v.get("series") or "").startswith("ferzi")


def collect(cfg, kind="nagyi"):
    """kind = "nagyi" (Nagyi meséi, a régi kimenetek) vagy "ferzi" (Ferzi-videók → stats/ferzi_*.json, a Ferzi dashboardnak)."""
    os.makedirs(STATS, exist_ok=True)
    HIST_, LATEST_ = (HIST, LATEST) if kind == "nagyi" else (os.path.join(STATS, "ferzi_history.json"), os.path.join(STATS, "ferzi_latest.json"))
    hist = json.load(open(HIST_, encoding="utf-8")) if os.path.exists(HIST_) else {}
    today = dt.datetime.now(TZ).strftime("%Y-%m-%d")
    now = dt.datetime.now(TZ)
    videos = [v for v in _videos() if is_ferzi(v) == (kind == "ferzi")]
    for v in videos:
        plats = {}
        for rid in v["request_ids"]:
            for p, d in fetch_post(rid).items():
                if p not in plats or d["metrics"]["views"] >= plats[p]["metrics"]["views"]:
                    plats[p] = d
        v["platforms"] = plats
        v["total"] = {k: sum(d["metrics"][k] for d in plats.values()) for k in KEYS}
        v["engagement"] = _tot(v["total"])
        v["eng_rate"] = round(v["engagement"] / v["total"]["views"], 4) if v["total"]["views"] else None
        try:
            v["age_h"] = round((now - dt.datetime.strptime(v["posted_local"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)).total_seconds() / 3600, 1)
        except ValueError:
            v["age_h"] = 0
        hist.setdefault(today, {})[v["id"]] = {p: d["metrics"] for p, d in plats.items()}
    profile = fetch_profile(cfg) if kind == "nagyi" else fetch_profile(cfg, "ferzi_bemutato", "ferzi_hu")
    profile_en = fetch_profile(cfg, "ferzi_bemutato", "Ferzi_eng") if kind == "ferzi" else {}
    hist.setdefault("_profile", {})[today] = {p: {"followers": d.get("followers")} for p, d in profile.items()}
    json.dump(hist, open(HIST_, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # napi sorozat: összes megtekintés platformonként, napra
    days = sorted(d for d in hist if not d.startswith("_"))
    series = []
    for d in days:
        row = {"date": d, **{p: 0 for p in PLATFORMS}}
        for vid, plats in hist[d].items():
            for p, m in plats.items():
                row[p] = row.get(p, 0) + m.get("views", 0)
        prev = series[-1] if series else None
        row["total"] = sum(row[p] for p in PLATFORMS)
        row["new"] = row["total"] - (prev["total"] if prev else 0)
        series.append(row)
    followers = [{"date": d, **{p: (x or {}).get("followers") for p, x in fs.items()}} for d, fs in sorted(hist.get("_profile", {}).items())]

    tips, groups = insights(videos, profile, kind)
    totals = {k: sum(v["total"][k] for v in videos) for k in KEYS}
    by_plat = {p: {k: sum(v["platforms"].get(p, {}).get("metrics", {}).get(k, 0) for v in videos) for k in KEYS} for p in PLATFORMS}
    for p in PLATFORMS:
        by_plat[p]["followers"] = (profile.get(p) or {}).get("followers")
        by_plat[p]["videos"] = sum(1 for v in videos if p in v["platforms"])
    queue = []
    for p in sorted(glob.glob(os.path.join(ROOT, "output", "*", "status.json"))):
        st = json.load(open(p, encoding="utf-8"))
        if st.get("state") in ("approved", "awaiting_approval") and str(st.get("series") or "").startswith("ferzi") == (kind == "ferzi"):
            queue.append({"id": st["id"], "state": st["state"], "approved_at": st.get("approved_at")})
    data = {
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        "totals": {**totals, "engagement": _tot(totals), "videos": len(videos),
                   "followers": sum((profile.get(p) or {}).get("followers") or 0 for p in PLATFORMS)
                                + sum((profile_en.get(p) or {}).get("followers") or 0 for p in PLATFORMS),
                   "eng_rate": round(_tot(totals) / totals["views"], 4) if totals["views"] else None},
        "by_platform": by_plat, "profile": profile, "series": series, "followers": followers,
        "videos": sorted([{k: v[k] for k in v if k not in ("request_ids",)} for v in videos],
                         key=lambda v: v["posted_local"], reverse=True),
        "insights": tips, "groups": groups, "queue": queue,
        "by_lang": ({lg: {"videos": len(vs), "views": sum(v["total"]["views"] for v in vs), "likes": sum(v["total"]["likes"] for v in vs),
                          "comments": sum(v["total"]["comments"] for v in vs),
                          "followers": sum(((profile_en if lg == "EN" else profile).get(p) or {}).get("followers") or 0 for p in PLATFORMS)}
                     for lg, vs in (("HU", [v for v in videos if v.get("profile") != "Ferzi_eng"]), ("EN", [v for v in videos if v.get("profile") == "Ferzi_eng"]))}
                    if kind == "ferzi" else None),
    }
    for v in data["videos"]:
        for d in v["platforms"].values():
            d.pop("raw", None)
    json.dump(data, open(LATEST_, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return data


def telegram_summary(data, url):
    from . import telegram
    t, s = data["totals"], data["series"]
    new = s[-1]["new"] if s else 0
    fmt = lambda x: f"{x:,}".replace(",", " ")
    lines = [f"📊 Nagyi meséi – napi összesítő",
             f"👁 Össz megtekintés: {fmt(t['views'])} (+{fmt(max(0, new))} tegnap óta)",
             f"❤️ {fmt(t['likes'])}  💬 {fmt(t['comments'])}  🔁 {fmt(t['shares'])}  🔖 {fmt(t['saves'])}",
             f"👥 Követők összesen: {fmt(t['followers'])}  ·  🎬 {t['videos']} videó kint"]
    for p in PLATFORMS:
        b = data["by_platform"][p]
        if b["videos"]:
            lines.append(f"  {PLAT_HU[p]}: {fmt(b['views'])} megtekintés, {fmt(b['likes'])} lájk" +
                         (f", {fmt(b['followers'])} követő" if b.get("followers") is not None else ""))
    if data["videos"]:
        top = max(data["videos"], key=lambda v: v["total"]["views"])
        lines.append(f"🏆 Top: {top['title']} – {fmt(top['total']['views'])}")
    for tip in data["insights"][:2]:
        lines.append("💡 " + tip["text"])
    for w in data.get("web") or []:
        if w.get("visits") is not None:
            f = {x["key"]: x["n"] for x in w["funnel"]}
            lines.append(f"🌐 Weboldal ({w['days']} nap): {fmt(w['visits'])} látogatás → {fmt(f['scrolled'])} görgetett → "
                         f"{fmt(f['offer'])} ajánlatig → {fmt(f['form'])} űrlap → {fmt(w['orders'])} előrendelés")
            bad = next((t for t in w["insights"] if t["type"] == "bad"), None)
            if bad:
                lines.append("🔎 " + bad["text"])
    if url:
        lines.append(f"🔗 Dashboard: {url}")
    telegram.send_text("\n".join(lines))


def weekly_summary(data, url):
    """Hétfőnként: a hét egy üzenetben – videók, weboldal (7 nap), honnan jöttek, hol estek ki, javaslatok."""
    from . import telegram
    fmt = lambda x: f"{x:,}".replace(",", " ") if isinstance(x, (int, float)) else "–"
    S = data.get("series") or []
    wk = sum(max(0, r.get("new", 0)) for r in S[-7:])
    lines = ["🗓 Nagyi meséi – heti összefoglaló", f"🎬 Videók: +{fmt(wk)} megtekintés a héten, összesen {fmt(data['totals']['views'])}; {data['totals']['videos']} videó kint"]
    if data["videos"]:
        week_vids = data["videos"][:14]
        top = max(week_vids, key=lambda v: v["total"]["views"])
        lines.append(f"🏆 A hét legjobbja: {top['title']} – {fmt(top['total']['views'])}")
    for w in data.get("web") or []:
        k = w.get("week")
        if not k:
            continue
        f = {x["key"]: x["n"] for x in k["funnel"]}
        lines.append(f"🌐 Weboldal (7 nap): {fmt(k['visits'])} látogatás → {fmt(f.get('scrolled', 0))} görgetett → {fmt(f.get('offer', 0))} ajánlatig → "
                     f"{fmt(f.get('form', 0))} űrlap → {fmt(k['orders'])} előrendelés; 50 kérdés: {fmt(k.get('leads', 0))} e-mail")
        src = ", ".join(f"{s['src']} {s['n']}" for s in k["sources"][:5])
        if src:
            lines.append(f"📍 Honnan: {src}")
        worst = max(k["funnel"][1:], key=lambda x: x["lost"]) if k["funnel"] else None
        if worst and worst["lost"]:
            lines.append(f"🔎 Legnagyobb kiesés: „{worst['label']}” ({worst['lost']} fő)")
        for t in [t for t in k["insights"] if t["type"] in ("bad", "good")][:2]:
            lines.append("💡 " + t["text"])
    lines.append("➡️ Következő hét: a legnagyobb kiesés javítása, és több abból a témából, ami a legtöbb látogatót hozta.")
    if url:
        lines.append(f"🔗 Dashboard: {url}")
    telegram.send_text("\n".join(lines))


def main():
    sys.path.insert(0, ROOT)
    from .main import load_cfg
    cfg = load_cfg()
    data = collect(cfg)
    try:   # Ferzi-videók külön (stats/ferzi_latest.json – a Ferzi3D_models dashboardja olvassa)
        fz = collect(cfg, "ferzi")
        print(f"[stats] Ferzi: {fz['totals']['videos']} videó, {fz['totals']['views']} megtekintés")
    except Exception as e:
        print("[stats] Ferzi hiba:", e)
    # weboldal-statisztika: csak a titkosított dashboardba megy, a nyilvános stats/latest.json-ba nem
    from . import webstats
    monday = dt.datetime.now(dt.timezone(dt.timedelta(hours=1))).weekday() == 0
    data["web"] = [w for w in (webstats.collect(s, week=monday) for s in webstats.sites()) if w]
    try:
        from . import health
        health.run(alert=True)
    except Exception as e:
        print("[health] hiba:", e)
    from . import dashboard
    url = dashboard.build_and_publish(data, cfg)
    try:
        from . import crm
        crm.from_stats(data)
        try:
            crm.nagyi_orders(webstats.fetch("nagyimesei"))
        except Exception as e:
            print("[crm] előrendelés-szinkron hiba:", str(e)[:200])
    except Exception as e:
        print("[crm] hiba:", e)
    if "--telegram" in sys.argv:
        telegram_summary(data, url)
        if monday:
            weekly_summary(data, url)
    print(f"[stats] {data['totals']['videos']} videó, {data['totals']['views']} megtekintés")


if __name__ == "__main__":
    main()
