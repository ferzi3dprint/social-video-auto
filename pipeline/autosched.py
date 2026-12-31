"""Gyártás utáni automatikus lépések a brief `auto:` blokkja alapján (Csongor, 2026-12-28: a jóváhagyott heti
témacsomag videói jóváhagyás nélkül sorba állnak / beütemeződnek).

Nagyi (sor alapú posztolás, publish.yml 17:30):
  auto: {approve: true, approved_at: "2026-12-28 00:01"}   # az approved_at sorrendje = a posztolás sorrendje

Ferzi (dátumra ütemezett, scheduled-posts.yml):
  auto:
    sched:
      date: 2026-12-28
      at: "19:00"
      product: swingdock
      hu: {profile: ferzi_hu, platforms: [...], first_comment: ..., first_comments: {...}}
      en: {profile: Ferzi_eng, platforms: [...], first_comment: ..., first_comments: {...},
           revoice: {new_id, hook_text, beats, cta, caption, hashtags}}   # angol hang ugyanazokra a képkockákra

Futtatás: a daily-video finish jobjában, a `finish` után: python -m pipeline.autosched --id <id>
"""
import argparse
import glob
import json
import os
import shutil
import subprocess

import yaml

from . import telegram
from .main import ROOT, load_cfg


def _brief(vid):
    for p in sorted(glob.glob(os.path.join(ROOT, "briefs/done/*.yaml")) + glob.glob(os.path.join(ROOT, "briefs/queue/*.yaml"))):
        b = yaml.safe_load(open(p, encoding="utf-8")) or {}
        if b.get("id") == vid:
            return b
    return None


def _sched_entry(day_dir, name, mp4, caption, hashtags, hook, side, product, series, at):
    os.makedirs(day_dir, exist_ok=True)
    shutil.copy(mp4, os.path.join(day_dir, f"{name}.mp4"))
    d = {"id": name, "caption": caption, "hashtags": hashtags,
         "first_comment": side.get("first_comment") or next(iter((side.get("first_comments") or {}).values()), ""),
         "product": product, "hook_text": hook, "first_comments": side.get("first_comments") or {},
         "_profile": side["profile"], "_platforms": side["platforms"], "_series": series, "_at": at}
    json.dump(d, open(os.path.join(day_dir, f"{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[autosched] beütemezve: {day_dir}/{name} ({side['profile']}, {', '.join(side['platforms'])}, {at})")


def _safe(fn):
    """Telegram-hívás: átmeneti hálózati hiba ne akassza meg az ütemezést."""
    import time
    for i in range(3):
        try:
            return fn()
        except Exception as e:
            print(f"[autosched] Telegram-hiba ({i + 1}/3): {e}"); time.sleep(15)


def run(vid):
    b = _brief(vid)
    auto = (b or {}).get("auto")
    if not auto:
        print(f"[autosched] {vid}: nincs auto blokk – kihagyva")
        return
    wd = os.path.join(ROOT, "output", vid)
    cfg = load_cfg()
    telegram.use_channel((cfg["series"].get(b["series"]) or {}).get("telegram"))
    title = b.get("brief") or vid
    if auto.get("approve"):
        sp = os.path.join(wd, "status.json")
        st = json.load(open(sp, encoding="utf-8"))
        if st.get("state") == "awaiting_approval":
            st["state"] = "approved"
            st["approved_at"] = str(auto.get("approved_at") or "")
            st["approved_by"] = "Csongor (heti témacsomag, 2026-12-28)"
            json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            print(f"[autosched] {vid}: jóváhagyva, sorrend {st['approved_at']}")
        if telegram.enabled():   # Csongor kérése: minden kész videóról üzenet címmel és tervezett időponttal
            _safe(lambda: telegram.send_text(f"🎬 Kész: {title}\n🗓 Tervezett posztolás: {auto.get('target_date', '?')} 17:30\n✅ Jóváhagyva (heti témacsomag) – a fenti előnézet ez a videó."))
    sc = auto.get("sched")
    if sc:
        script = json.load(open(os.path.join(wd, "script.json"), encoding="utf-8"))
        day = os.path.join(ROOT, "sched", str(sc["date"]))
        base = sc.get("name") or vid
        hu = sc.get("hu")
        if hu:
            _sched_entry(day, f"{base}-hu", os.path.join(wd, f"{vid}.mp4"), script["caption"], script.get("hashtags") or b["script"]["hashtags"],
                         b["script"].get("hook_text"), hu, sc.get("product"), b["series"], sc.get("at", "19:00"))
            tt = os.path.join(wd, f"{vid}-tt.mp4")      # TikTok-kísérlet: a magyar TikTok a rövid vágást kapja
            if os.path.exists(tt) and "tiktok" in hu.get("platforms", []):
                shutil.copy(tt, os.path.join(day, f"{base}-hu-tt.mp4"))
                print(f"[autosched] TikTok-vágás is: {day}/{base}-hu-tt.mp4")
        en = sc.get("en")
        if en and en.get("revoice"):
            rb = dict(en["revoice"], src_id=vid, series=b["series"], no_preview=True)
            rp = os.path.join(ROOT, "briefs/revoice", f"{rb['new_id']}.yaml")
            yaml.safe_dump(rb, open(rp, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
            subprocess.run(["python", "-m", "pipeline.revoice", rp], check=True, cwd=ROOT)
            new = rb["new_id"]
            mp4 = os.path.join(ROOT, "output", new, f"{new}.mp4")
            if os.getenv("GH_TOKEN"):
                subprocess.run(["gh", "release", "upload", "videos", mp4, "--clobber"], check=False)
            _safe(lambda: telegram.send_preview(mp4, new, {"caption": rb["caption"], "hashtags": rb["hashtags"], "title": new}))
            _sched_entry(day, f"{base}-en", mp4, rb["caption"], rb["hashtags"], rb.get("hook_text"), en,
                         sc.get("product"), b["series"], sc.get("at", "19:00"))
        if telegram.enabled():
            sides = [f"{x.upper()}: {sc[x]['profile']} ({', '.join(sc[x]['platforms'])})" for x in ("hu", "en") if sc.get(x)]
            _safe(lambda: telegram.send_text(f"🎬 Kész: {title}\n🗓 Beütemezve: {sc['date']} {sc.get('at', '19:00')}\n" + "\n".join(sides) +
                               "\n(a fenti két előnézet a magyar és az angol változat)"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    run(ap.parse_args().id)
