"""Posztolás Upload-Poston keresztül (Instagram Reels, Facebook Reels, TikTok egy hívással).

Próbaüzemben (dry_run) csak kiírja, mit küldene.
UPLOAD_POST_API_KEY kell GitHub Secretsben.
"""
import json
import os

import requests

API = "https://api.upload-post.com/api/upload"


def post_video(mp4, script, series, cfg):
    if "LINK_KITOLTENDO" in json.dumps(script, ensure_ascii=False):   # ALAPSZABÁLY: kitöltetlen letöltési link nem mehet ki
        raise RuntimeError("A posztban még LINK_KITOLTENDO helykitöltő van – előbb a valódi letöltési linket kell beírni.")
    caption = script["caption"].strip()
    if series.get("satire_label"):
        caption += "\n\n" + series["satire_label"]
    if series.get("link_line") and series["link_line"] not in caption:
        caption += "\n\n" + series["link_line"]
    caption += "\n\n" + " ".join(script["hashtags"])
    platforms = series.get("platforms") or cfg["publish"]["platforms"]
    first_line = script["caption"].strip().split("\n")[0]
    payload = {
        "user": series.get("upload_post_user", ""),
        "title": caption[:2200],
        "platform[]": platforms,
        "media_type": "REELS",          # Instagram: Reels
        "share_to_feed": "true",
        "youtube_title": (first_line[:95] + " #shorts")[:100],
        "youtube_description": caption[:4900],
    }
    if series.get("pinterest_board_id"):
        # Pinterest: a pin a weboldalra mutat (UTM-mel), így a pinek hónapokig hoznak látogatót.
        # Feltétel: Pinterest-fiók bekötve az Upload-Post profilba + tábla-azonosító a sorozat yaml-jében.
        platforms = list(platforms) + (["pinterest"] if "pinterest" not in platforms else [])
        payload["platform[]"] = platforms
        payload["pinterest_board_id"] = str(series["pinterest_board_id"])
        payload["pinterest_title"] = first_line[:100]
        payload["pinterest_description"] = caption[:500]
        if series.get("site_url"):
            payload["pinterest_link"] = series["site_url"].rstrip("/") + "/?utm_source=pinterest&utm_medium=pin&utm_campaign=" + str(script.get("id") or "video")
        if cfg["publish"].get("ai_label"):
            payload["pinterest_ai_disclosures"] = "AI_MODIFIED"
    # automatikus első komment (pl. letöltési link) – Upload-Post: Instagram, Facebook, YouTube, TikTok (újrakötött fiókkal)
    vid = str(script.get("id") or "video")
    fill = lambda t: str(t).replace("{id}", vid)
    # link-teszt: a teszt napjain felváltva link nélküli kérdés-komment megy (series.comment_test)
    variant = "link"
    ct = series.get("comment_test") or {}
    if ct.get("start"):
        import datetime as _dt
        day = (_dt.date.today() - _dt.date.fromisoformat(str(ct["start"]))).days
        if 0 <= day < int(ct.get("days", 4)) and day % 2 == 1:
            variant = "no_link"
            series = dict(series, first_comment=ct.get("no_link_comment"), first_comments={})
            script = {k: v for k, v in script.items() if k not in ("first_comment", "first_comments")}
    print(f"[publish] komment-változat: {variant}")
    fc = script.get("first_comment") or series.get("first_comment")
    if fc:
        payload["first_comment"] = fill(fc)
    # platformonkénti első komment (más-más UTM-es rövid link → mérhető, honnan jön a látogató);
    # ha a rövid link még nem él (nincs élesítve), az általános kommentet használjuk
    fcs = dict(series.get("first_comments") or {})      # sorozatszintű (minden videóhoz), {id} = a videó azonosítója
    fcs.update(script.get("first_comments") or {})       # a videó saját kommentje felülírja
    for plat, txt in fcs.items():
        if plat not in platforms:
            continue
        txt = fill(txt)
        import re
        link = (re.findall(r"https?://\S+", txt) or [None])[0]
        try:
            ok = not link or requests.head(link, allow_redirects=True, timeout=15).status_code < 400
        except Exception:
            ok = False
        if ok:
            payload[f"{plat}_first_comment"] = txt
        else:
            print(f"[publish] {plat}: a rövid link még nem él ({link}) – az általános komment megy")
    if series.get("facebook_page_id"):
        payload["facebook_page_id"] = series["facebook_page_id"]   # a Nagyi Meséi HU oldalra, ne a személyes profilra
    if cfg["publish"].get("ai_label"):
        # Upload-Post ezt minden platform saját AI-jelölésére leképezi (TikTok is_aigc, Instagram AI info, YouTube)
        payload["is_ai_generated"] = "true"
    if cfg.get("dry_run") or not os.getenv("UPLOAD_POST_API_KEY"):
        print("[publish] PRÓBAÜZEM – nem posztolok. Ezt küldeném:")
        print(json.dumps({**payload, "video": os.path.basename(mp4)}, ensure_ascii=False, indent=2))
        return {"dry_run": True, **payload}
    with open(mp4, "rb") as fh:
        r = requests.post(API, headers={"Authorization": f"Apikey {os.environ['UPLOAD_POST_API_KEY']}"},
                          data=payload, files={"video": fh}, timeout=600)
    r.raise_for_status()
    res = r.json()
    # sztori is (Csongor kérése, 2026-12-18): ahol az API engedi – Instagram és Facebook –, a videó azonnal sztoriba is kimegy.
    # Külön kérés kell (egy platformra egy hívásban csak egy formátum mehet); hiba esetén a fő poszt ettől még rendben van.
    st_plats = [p for p in ("instagram", "facebook") if p in platforms]
    if series.get("stories", cfg["publish"].get("stories", True)) and st_plats:
        try:
            sp = {"user": payload["user"], "title": first_line[:200], "platform[]": st_plats,
                  "media_type": "STORIES", "facebook_media_type": "STORIES"}
            if series.get("facebook_page_id"):
                sp["facebook_page_id"] = series["facebook_page_id"]
            if cfg["publish"].get("ai_label"):
                sp["is_ai_generated"] = "true"
            with open(mp4, "rb") as fh:
                r2 = requests.post(API, headers={"Authorization": f"Apikey {os.environ['UPLOAD_POST_API_KEY']}"},
                                   data=sp, files={"video": fh}, timeout=600)
            res["stories"] = r2.json() if r2.ok else {"error": r2.status_code, "text": r2.text[:300]}
            print("[publish] sztori:", json.dumps(res["stories"], ensure_ascii=False)[:400])
        except Exception as e:
            res["stories"] = {"error": str(e)[:300]}
            print("[publish] sztori hiba:", e)
    if isinstance(res, dict):
        res["comment_variant"] = variant
    return res


def post_split(mp4, script, series, cfg, tt_mp4=None):
    """TikTok-kísérlet: ha van külön TikTok-vágás, a TikTok azt kapja, a többi platform a teljes videót.
    A TikTok-poszt UTM-azonosítója `<id>-tt`, így a statisztikában külön mérhető."""
    platforms = list(series.get("platforms") or cfg["publish"]["platforms"])
    if not tt_mp4 or not os.path.exists(tt_mp4) or "tiktok" not in platforms:
        return post_video(mp4, script, series, cfg)
    rest = [p for p in platforms if p != "tiktok"]
    res = {}
    if rest:
        res = post_video(mp4, script, dict(series, platforms=rest), cfg) or {}
    tt_series = {k: v for k, v in series.items() if k != "pinterest_board_id"}
    tt_series.update(platforms=["tiktok"], stories=False)
    tt_script = dict(script, id=str(script.get("id") or "video") + "-tt")
    res_tt = post_video(tt_mp4, tt_script, tt_series, cfg) or {}
    if not res:
        return dict(res_tt, tt_cut=True)
    res = dict(res)
    res["tiktok_cut"] = res_tt
    res["tt_cut"] = True
    if not (res.get("request_id") or res.get("success")):
        res["request_id"] = res_tt.get("request_id")
    return res
