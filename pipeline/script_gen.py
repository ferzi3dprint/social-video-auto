"""Forgatókönyv-generálás: brief -> voiceover + jelenetek + posztszöveg + hashtagek.

provider = "anthropic": Claude API (ANTHROPIC_API_KEY környezeti változó)
provider = "offline":   a brief fájl "script" részét használja (próbaüzem)
"""
import json
import os
import re

import requests

SHOTS = ["wide", "close", "product", "low", "prop"]
ACTIONS = ["talk", "lean_in", "shrug", "show_product", "wave", "laugh", "point", "point_prop", "think", "nod"]

SYSTEM = """Te egy magyar rövidvideós (TikTok, Reels, Shorts) szövegíró vagy, aki megállítja a görgetést.
12-18 másodperces, függőleges, 3D animált videók forgatókönyvét írod (rövidebb = magasabb végignézési arány).

AZ ELSŐ 3 MÁSODPERC A LEGFONTOSABB. A néző 1,5-2 mp alatt dönt.
- A voiceover első mondata a HOOK: max. 8 szó, azonnal feszültséget kelt.
  Válassz egyet: kíváncsiság-rés ("Ezt senki nem mondta el…"), merész állítás / ellentmondás
  ("Mindenki rosszul csinálja…"), ismerős fájdalompont ("Ha a nagyid mesél, és te nem figyelsz…"),
  kérdés, ami személyesen érint, vagy meglepő tény.
- hook_text: a képernyőre írt nagy szöveg az első 3 mp-ben, max. 6 szó. NEM ugyanaz, mint a kimondott
  hook, hanem kiegészíti / kiélezi (pl. kimondva: "Tudod, mi vész el a legkönnyebben?",
  kiírva: "EZT MAJD MEGBÁNOD").
- Az első beat legyen rövid (max. 2,5 mp), dinamikus shot ("close" vagy "low"), és erős akció.

SZERKEZET (reklámcélú sorozatnál): Hook -> Probléma -> Termék / megoldás (az 5. mp előtt látsszon) ->
Érték vagy bizonyíték -> CTA, ami baráti tanácsnak hangzik, nem kiabálós eladásnak.
Szórakoztató sorozatnál: Hook -> felvezetés -> fordulat -> csattanó (a vége vihet vissza az elejére, loop).

NÉZETTSÉG-SZABÁLYOK (a 200-as „tesztkör” áttöréséhez – a platformok a végignézést, az elhúzást, a mentést és a megosztást mérik):
- Az első kimondott szó azonnal szóljon (nincs bevezető csend, köszönés, név, logó); az első képkockán már mozgás legyen.
- A téma kulcsszavai (pl. nagymama/nagyi, mesék, emlékek, család, ajándék) az első 2 mondatban hangozzanak el ÉS a hook_text-ben is legyenek – a platform a beszédből és a feliratból sorolja be a videót.
- Legyen benne EGY konkrét, elmenthető dolog (pl. egy kérdés, amit fel lehet tenni a nagyinak, egy apró ötlet) – emiatt mentik el.
- A vége kössön vissza az elejére (loop), hogy sokan kétszer nézzék meg.
- caption: az első mondat kulcsszavas hook; a végén egy rövid megosztásra hívás (pl. „Küldd el a testvérednek, akinek a nagyija még mesél.”) – a kommentkérdést a zárókép adja.
TEMPÓ: 4-6 beat, mindegyik 1,5-3,5 mp. Minden beatnél váltson a shot. Ne ismételd ugyanazt a shotot kétszer egymás után.
NYELV: természetes, beszélt magyar, rövid mondatok, semmi reklámszag, semmi töltelék. 25-38 szó összesen.

Minden beat: "say" (a voiceover szó szerinti része, sorrendben), "shot" (egyike: %s),
"action" (egyike: %s). A beatek "say" részei együtt pontosan a teljes voiceovert adják ki.
caption: 1-2 mondat, az első 80 karakter maga is hook legyen; emoji mértékkel.
hashtags: pontosan %%d darab, #-tel kezdődő, kisbetűs, MAGYAR ÉKEZETEKKEL (pl. #nagymama #család #emlékek); 1 márka (#nagyimeséi) + 2 széles + 2 témás.
Csak érvényes JSON-t adj vissza, magyarázat nélkül:
{"hook_type": str, "hook_text": str, "voiceover": str, "beats": [{"say": str, "shot": str, "action": str}], "caption": str, "hashtags": [str]}
""" % (", ".join(SHOTS), ", ".join(ACTIONS))


def _validate(script: dict, n_tags: int) -> dict:
    beats = script.get("beats") or []
    if not beats:
        raise ValueError("A forgatókönyvben nincs beat")
    for b in beats:
        b["shot"] = b.get("shot") if b.get("shot") in SHOTS else "wide"
        b["action"] = b.get("action") if b.get("action") in ACTIONS else "talk"
    ht = (script.get("hook_text") or "").strip()
    script["hook_text"] = " ".join(ht.split()[:6])
    for i, b in enumerate(beats):
        if i > 0 and b["shot"] == beats[i - 1]["shot"] and b.get("speaker") == beats[i - 1].get("speaker"):
            b["shot"] = next(x for x in SHOTS if x != beats[i - 1]["shot"])
    if not script.get("voiceover"):
        script["voiceover"] = " ".join(b["say"] for b in beats)
    tags = [t if t.startswith("#") else "#" + t for t in script.get("hashtags", [])]
    tags = [re.sub(r"\s+", "", t.lower()) for t in tags]
    tags = list(dict.fromkeys(tags))
    if len(tags) != n_tags:
        tags = (tags + ["#reels", "#magyar", "#tiktokhu", "#3danimacio", "#rovidvideo"])[:n_tags]
        tags = list(dict.fromkeys(tags))[:n_tags]
    script["hashtags"] = tags
    return script


def generate(brief: dict, series: dict, cfg: dict) -> dict:
    if brief.get("script"):            # kész, jóváhagyott forgatókönyv: nincs MI-generálás
        return _validate(dict(brief["script"]), int(series.get("hashtags_count", 5)))
    return _generate(brief, series, cfg)


def _generate(brief: dict, series: dict, cfg: dict) -> dict:
    n_tags = int(series.get("hashtags_count", 5))
    provider = cfg["script"]["provider"]

    if provider == "offline" or cfg.get("dry_run") and not os.getenv("ANTHROPIC_API_KEY"):
        if "script" not in brief:
            raise RuntimeError("Offline módban a brief fájlnak tartalmaznia kell a 'script' részt")
        return _validate(dict(brief["script"]), n_tags)

    rules = ""
    if series.get("satire_label"):
        rules = ("\nSZABÁLY: szatíra, csak a megadott kitalált szereplőkkel. Valós, létező személy, párt vagy cég "
                 "nevét ne írd le, és senkinek ne adj a szájába mondatot. A téma lehet közéleti jelenség.\n"
                 "Szereplők: " + "; ".join(c["role"] for c in series.get("cast", {}).values()))
    if series.get("cast") and not series.get("satire_label"):
        rules += "\nSzereplők: " + "; ".join(c["role"] for c in series["cast"].values())
    if series.get("style_rules"):
        rules += "\nStílusszabályok:\n" + series["style_rules"]
    if series.get("used_topics"):
        rules += ("\nEzek a témák már futottak (ugyanezt a poént ne ismételd, de a stílusuk a minta):\n- "
                  + "\n- ".join(series["used_topics"]))
    user = (
        f"Sorozat: {series['title']}\nHangnem: {series.get('tone', '')}{rules}\n"
        f"Felhívás a végén (ha van): {series.get('cta', '')}\n\nBrief:\n{brief['brief']}"
    )
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": cfg["script"]["model"],
            "max_tokens": 2000,
            "system": SYSTEM % n_tags,
            "messages": [{"role": "user", "content": user}],
        },
        timeout=120,
    )
    r.raise_for_status()
    text = "".join(c.get("text", "") for c in r.json()["content"])
    text = text[text.find("{"): text.rfind("}") + 1]
    return _validate(json.loads(text), n_tags)
