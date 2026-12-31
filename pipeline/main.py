"""Social Video Auto – vezérlő.

Parancsok:
  python -m pipeline.main make [--brief FILE] [--res 1080x1920] [--workers 2]
      Következő brief a sorból -> forgatókönyv -> hang -> 3D render -> vágás -> előnézet/posztolás
  python -m pipeline.main prepare --brief FILE        (osztott renderhez: csak terv + hang)
  python -m pipeline.main render --id ID --start A --end B
  python -m pipeline.main finish --id ID              (vágás + előnézet/posztolás)
  python -m pipeline.main approve                     (Telegram /ok döntések -> posztolás)
"""
import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import time

import yaml

from . import compose, publish, script_gen, telegram, timeline, tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAD = 0.25    # csend a hang előtt (s)
TAIL = 0.7    # utolsó kép kitartása (s)


def load_cfg():
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config/settings.yaml"), encoding="utf-8"))
    cfg["series"] = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "config/series/*.yaml"))):
        ser = yaml.safe_load(open(f, encoding="utf-8"))
        cfg["series"][ser["id"]] = ser
    if os.getenv("DRY_RUN"):
        cfg["dry_run"] = os.getenv("DRY_RUN") == "1"
    return cfg


def next_brief():
    q = sorted(glob.glob(os.path.join(ROOT, "briefs/queue/*.yaml")))
    if not q:
        print("Nincs brief a sorban – nincs mit gyártani.")
        sys.exit(0)
    return q[0]


def workdir(vid):
    d = os.path.join(ROOT, "output", vid)
    os.makedirs(d, exist_ok=True)
    return d


def _frames(total, series, cfg, fps):
    """Képkockák száma. A beszédet SOHA nem vágjuk félbe: ha a hang hosszabb a célnál, figyelmeztetünk, de a teljes hang kimegy."""
    cap = series.get("max_seconds", cfg["video"]["max_seconds"]) + 1
    if total > cap:
        print(f"[figyelem] a hang {total:.1f} s, a cél max. {cap - 1} s – a teljes hangot megtartjuk (nincs félbevágott mondat)")
    return math.ceil(total * fps)


def prepare(brief_path, cfg):
    brief = yaml.safe_load(open(brief_path, encoding="utf-8"))
    series = dict(cfg["series"][brief["series"]])
    telegram.use_channel(series.get("telegram"))
    if brief.get("voice_id"):          # briefenként felülírható hang (pl. hangok összehasonlítása)
        series["voice_id"] = brief["voice_id"]
    vid = brief["id"]
    wd = workdir(vid)
    print(f"[1/5] Forgatókönyv: {vid}")
    script = script_gen.generate(brief, series, cfg)
    json.dump(script, open(f"{wd}/script.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("[2/5] Hang")
    fps = cfg["video"]["fps"]
    lead = series.get("lead", "nagyi")
    multi = any(bt.get("speaker") and bt["speaker"] != lead for bt in script["beats"])
    try:
        if multi:
            voice, words, beats, mouths, total = dialogue_audio(script, series, cfg, wd, fps, gap=float(series.get("beat_gap", 0.22)))
        else:
            raw = f"{wd}/voice_raw.wav"
            words, dur = tts.synthesize(script["voiceover"], raw, cfg, series)
    except tts.VoiceError as e:
        msg = (f"⛔️ A gyártás megállt ({vid}): {e}\n\nHa elfogyott az ElevenLabs-keret, töltsd fel. "
               "Utána a rendszer 3 órán belül magától folytatja (vagy szólj, és azonnal indítom).")
        print(msg)
        if telegram.enabled():
            telegram.send_text(msg)
        sys.exit(1)
    if not multi:
        voice = f"{wd}/voice.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                        f"adelay={int(PAD * 1000)}:all=1,apad=pad_dur={TAIL}", voice], check=True)
        words = [(w, s + PAD, e + PAD) for w, s, e in words]
        total = dur + PAD + TAIL
    n = _frames(total, series, cfg, fps)
    if not multi:
        beats = timeline.beat_times(script["beats"], words, n / fps)
        mouths = {lead: timeline.mouth_curve(voice, fps, n)}
    cast = list(dict.fromkeys([lead] + [bt.get("speaker", lead) for bt in script["beats"]]
                              + list((brief.get("scene") or {}).get("cast", []))))

    plan = {
        "id": vid, "series": brief["series"], "fps": fps, "n_frames": n,
        "palette": series.get("palette", "warm"), "set": series.get("set", "cozy_room"),
        "character": series.get("character", "grandma"),
        "character_set": series.get("character_set", "toon"),
        "beats": beats,
        "mouth": mouths.get(lead, [0.0] * n),
        "mouths": mouths,
        "cast": cast,
        "words": words,
        "title": series["title"],
        "hook_text": script.get("hook_text", ""),
        "scene": brief.get("scene") or {},
    }
    json.dump(plan, open(f"{wd}/plan.json", "w", encoding="utf-8"), ensure_ascii=False)
    shutil.copy(brief_path, f"{wd}/brief.yaml")
    return vid, plan


def dialogue_audio(script, series, cfg, wd, fps, gap=0.22):
    """Párbeszéd: beatenként a beszélő saját hangja; összefűzve, szereplőnkénti szájmozgással."""
    import wave
    import numpy as np
    cast = series.get("cast", {})
    sr = 48000
    tracks, segs, words, t = [], [], [], PAD
    for i, bt in enumerate(script["beats"]):
        who = bt.get("speaker", "nagyi")
        vid_ = (cast.get(who) or {}).get("voice_id")
        if not vid_:
            raise tts.VoiceError(f"Nincs hang beállítva ehhez a szereplőhöz: {who}")
        w_path = f"{wd}/beat_{i:02d}.wav"
        wds, _ = tts.synthesize(bt["say"], w_path, cfg, dict(series, voice_id=vid_))
        tempo = float(series.get("voice_tempo", 1.0))
        if abs(tempo - 1.0) > 0.01:   # pörgősebb tempó hangmagasság-változás nélkül
            fast = w_path.replace(".wav", "_fast.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", w_path, "-af", f"atempo={tempo}",
                            "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", fast], check=True)
            os.replace(fast, w_path)
            wds = [(x, ws / tempo, we / tempo) for x, ws, we in wds]
        with wave.open(w_path) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        env = np.abs(a) > 600
        idx = np.where(env)[0]
        s0, s1 = (idx[0], idx[-1] + 1) if len(idx) else (0, len(a))
        s0 = max(0, s0 - int(0.03 * sr))
        s1 = min(len(a), s1 + int(0.18 * sr))   # a halk szóvégek (pl. „-ra?”) ne vágódjanak le
        a = a[s0:s1].copy()
        fo = min(len(a), int(0.04 * sr))
        if fo:
            a[-fo:] *= np.linspace(1, 0, fo)
        off = s0 / sr
        words += [(x, ws - off + t, we - off + t) for x, ws, we in wds]
        segs.append((who, t, t + len(a) / sr))
        tracks.append((who, int(t * sr), a))
        t += len(a) / sr + gap
    total = t - gap + TAIL
    n_samp = int(total * sr) + 1
    mix = np.zeros(n_samp, np.float32)
    per = {}
    for who, st, a in tracks:
        mix[st:st + len(a)] += a
        per.setdefault(who, np.zeros(n_samp, np.float32))[st:st + len(a)] += a
    voice = f"{wd}/voice.wav"
    def _write(path, arr):
        with wave.open(path, "w") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(np.clip(arr, -32768, 32767).astype(np.int16).tobytes())
    _write(voice, mix)
    n = _frames(total, series, cfg, fps)
    mouths = {}
    for who, arr in per.items():
        pth = f"{wd}/mouth_{who}.wav"
        _write(pth, arr)
        mouths[who] = timeline.mouth_curve(pth, fps, n)
    beats = []
    for i, (bt, (who, s, e)) in enumerate(zip(script["beats"], segs)):
        beats.append({**bt, "speaker": who, "start": 0.0 if i == 0 else s - 0.12})
    for i, bt in enumerate(beats):
        bt["end"] = beats[i + 1]["start"] if i + 1 < len(beats) else n / fps
    return voice, words, beats, mouths, total


def render(vid, cfg, start=0, end=-1, res=None, workers=1):
    wd = workdir(vid)
    plan = json.load(open(f"{wd}/plan.json"))
    rc = cfg["render"]
    gpu = rc["backend"] == "runpod" or os.getenv("USE_GPU")
    engine = rc["engine_gpu"] if gpu else rc["engine_cpu"]
    samples = rc["gpu_samples"] if gpu else rc["cpu_samples"]
    res = res or f"{cfg['video']['width']}x{cfg['video']['height']}"
    end = plan["n_frames"] - 1 if end < 0 else end
    print(f"[3/5] Render {start}-{end} ({engine}, {samples} minta, {res}, {workers} szál)")
    scene = os.path.join(ROOT, "pipeline/blender/scene.py")
    chunks = [(start + i * (end - start + 1) // workers, start + (i + 1) * (end - start + 1) // workers - 1)
              for i in range(workers)]
    procs = []
    for a, b in chunks:
        env = dict(os.environ, OMP_NUM_THREADS="1") if workers > 1 else os.environ
        args = [sys.executable, scene, "--plan", f"{wd}/plan.json", "--out", f"{wd}/frames",
                "--start", str(a), "--end", str(b), "--engine", engine,
                "--samples", str(samples), "--res", res]
        if workers > 1:
            args += ["--threads", "1"]
        procs.append(subprocess.Popen(args, env=env, stdout=open(f"{wd}/render_{a}.log", "w"),
                                      stderr=subprocess.STDOUT))
    t0 = time.time()
    for p in procs:
        if p.wait() != 0:
            for lg in sorted(glob.glob(f"{wd}/render_*.log")):   # a Blender-hiba a futás naplójába is kerüljön
                print(f"--- {lg} (vége) ---\n" + "".join(open(lg, errors="replace").readlines()[-40:]))
            raise RuntimeError(f"Render hiba, lásd {wd}/render_*.log")
    print(f"    kész {time.time() - t0:.0f} s alatt")


def _probe_dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True, check=True).stdout)


def _check_complete(vid, wd, plan, mp4):
    """ALAPSZABÁLY (Csongor): videó csak teljesen, félbevágás nélkül mehet ki.
    A kész videónak tartalmaznia kell minden képkockát és a teljes beszédet (az utolsó szó vége + ráhagyás)."""
    frames = len(glob.glob(f"{wd}/frames/*.png")) or len(glob.glob(f"{wd}/frames/*.jpg"))
    need = plan["n_frames"]
    last_word = max((float(x[2]) for x in plan.get("words", [])), default=0.0)
    vdur = _probe_dur(mp4)
    errs = []
    if frames and frames < need:
        errs.append(f"hiányzó képkockák: {frames}/{need}")
    if last_word and vdur < last_word + 0.15:
        errs.append(f"a videó {vdur:.1f} s, de az utolsó szó {last_word:.1f} s-nál ér véget")
    if errs:
        msg = f"⛔️ {vid}: a videó nem teljes ({'; '.join(errs)}) – nem küldöm ki előnézetre, újra kell gyártani."
        print(msg)
        if telegram.enabled():
            telegram.send_text(msg)
        raise RuntimeError(msg)
    print(f"    teljességi ellenőrzés rendben: {vdur:.1f} s, utolsó szó vége {last_word:.1f} s, {frames or '?'}/{need} kocka")


def finish(vid, cfg):
    wd = workdir(vid)
    plan = json.load(open(f"{wd}/plan.json"))
    script = json.load(open(f"{wd}/script.json", encoding="utf-8"))
    series = cfg["series"][plan["series"]]
    telegram.use_channel(series.get("telegram"))
    print("[4/5] Vágás + feliratok")
    w, h = cfg["video"]["width"], cfg["video"]["height"]
    chunks = timeline.caption_chunks(timeline.display_words([tuple(x) for x in plan["words"]]))
    compose.write_ass(chunks, f"{wd}/captions.ass", w, h, title=plan["title"],
                      hook_text=plan.get("hook_text"), hook_end=min(3.0, plan["beats"][0]["end"] + 0.6))
    music = os.path.join(ROOT, "assets/music", f"{plan['series']}.mp3")
    mp4 = compose.compose(f"{wd}/frames", plan["fps"], f"{wd}/voice.wav", f"{wd}/captions.ass",
                          f"{wd}/{vid}.mp4", size=(w, h), music=music)
    print(f"    {mp4}")
    _check_complete(vid, wd, plan, mp4)

    print("[5/5] Előnézet")
    brief_file = next((q for q in sorted(glob.glob(os.path.join(ROOT, "briefs/queue/*.yaml")))
                       if yaml.safe_load(open(q, encoding="utf-8")).get("id") == vid), None)
    status = {"id": vid, "series": plan["series"], "order": os.path.basename(brief_file or vid),
              "file": f"{vid}.mp4", "state": "awaiting_approval"}
    if brief_file and yaml.safe_load(open(brief_file, encoding="utf-8")).get("priority"):
        status["priority"] = True
    if not cfg.get("require_approval"):
        status["state"] = "approved"
    ser_cfg = cfg["series"].get(plan["series"], {})
    if ser_cfg.get("preview_only"):     # próbavideó: csak előnézet, soha nem kerül posztolási sorba
        status["state"] = "preview"
    _bf = yaml.safe_load(open(brief_file, encoding="utf-8")) if brief_file else {}
    if (_bf or {}).get("preview_only"):  # briefenként: csak előnézet (pl. a modell még nincs feltöltve), nem posztolható
        status["state"] = "preview"
    json.dump(status, open(f"{wd}/status.json", "w"), ensure_ascii=False, indent=2, default=str)
    # kommentre hívó zárás: ha a videó szerepel valamelyik briefs/cta_*.yaml-ban, a jóváhagyás előtt hozzáfűzzük
    items = [((yaml.safe_load(open(cf, encoding="utf-8")) or {}).get(vid), os.path.basename(cf))
             for cf in sorted(glob.glob(os.path.join(ROOT, "briefs/cta_*.yaml")))]
    items = [x for x in items if x[0]]
    if ser_cfg.get("no_cta"):
        items = [None]
    if not items:
        # ALAPSZABÁLY: minden videó kommentre hívó zárással megy ki. Ha nincs külön megírva,
        # a poszt szövegének kérdéséből készül (az utolsó „?”-re végződő mondat).
        import re
        qs = re.findall(r"([^.!?\n]*\?)", script.get("caption", ""))
        q = (qs[-1].strip() if qs else "Nálatok ki mesélne erről? ")
        q = re.sub(r"[^\w\s?,.!'’„”-]", "", q).strip()
        items = [({"say": q, "screen": q if len(q) <= 40 else q[:38].rsplit(" ", 1)[0] + "?", "caption": ""}, "poszt kérdéséből")]
    for item, cf in ([] if ser_cfg.get("no_cta") else items[:1]):
        try:
            from . import cta
            tmp = cta.add_cta(cfg, vid, item, src=mp4, dst=f"{wd}/cta_out.mp4")
            os.replace(tmp, mp4)
            status["cta"] = True
            if item.get("caption") and item["caption"] not in script["caption"]:
                script["caption"] = script["caption"].rstrip() + "\n\n" + item["caption"]
                json.dump(script, open(f"{wd}/script.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            print(f"    kommentre hívó zárás hozzáadva ({cf})")
        except Exception as e:
            print(f"    ⚠️ CTA-zárás kimaradt: {e}")
        break
    # TikTok-kísérlet (2027-01-01 – 01-14): külön 15–20 mp-es TikTok-vágás (pipeline/ttcut.py)
    tt = None
    try:
        from . import ttcut
        if ttcut.in_window(cfg, _bf):
            tt = ttcut.make_cut(cfg, vid, mp4, plan)
            if tt:
                status["tt_file"] = os.path.basename(tt)
    except Exception as e:
        print(f"    ⚠️ TikTok-vágás kimaradt: {e}")
    if telegram.enabled():
        for _try in range(3):        # átmeneti hálózati hiba (connection reset) ne állítsa le a gyártást
            try:
                telegram.send_preview(mp4, vid, script); break
            except Exception as e:
                print(f"    ⚠️ Telegram-előnézet hiba ({_try + 1}/3): {e}"); time.sleep(20)
        if tt:
            try:
                telegram.send_preview(tt, vid + "-tt", dict(script, caption="✂️ TikTok-vágás (kísérlet): " + script.get("caption", "")))
            except Exception as e:
                print(f"    ⚠️ Telegram TikTok-előnézet hiba: {e}")
        if (_bf or {}).get("preview_note"):
            try:
                telegram.send_text(str(_bf["preview_note"]))
            except Exception as e:
                print(f"    ⚠️ Telegram-megjegyzés hiba: {e}")
    json.dump(status, open(f"{wd}/status.json", "w"), ensure_ascii=False, indent=2, default=str)
    if brief_file:
        shutil.move(brief_file, os.path.join(ROOT, "briefs/done", os.path.basename(brief_file)))
    return status


def _statuses():
    out = []
    for p in glob.glob(os.path.join(ROOT, "output/*/status.json")):
        st = json.load(open(p, encoding="utf-8"))
        st["_path"] = p
        out.append(st)
    return sorted(out, key=lambda s: s.get("order", s["id"]))


def _save(st):
    p = st.pop("_path")
    json.dump(st, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)


HU_DAYS = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
HU_MONTHS = ["jan.", "febr.", "márc.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec."]


def _now_bp():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Europe/Budapest"))


def next_slots(cfg, n):
    """A következő n posztolási időpont (budapesti idő)."""
    from datetime import timedelta
    now = _now_bp()
    slots = [tuple(map(int, x.split(":"))) for x in cfg["schedule"]["slots"]]
    out, day = [], now.replace(second=0, microsecond=0)
    while len(out) < n:
        for h, m in slots:
            t = day.replace(hour=h, minute=m)
            if t > now + timedelta(minutes=2):
                out.append(t)
        day = (day + timedelta(days=1)).replace(hour=0, minute=0)
    return out[:n]


def fmt_slot(t):
    today = _now_bp().date()
    rel = {0: "ma", 1: "holnap"}.get((t.date() - today).days)
    if rel:
        return f"{rel} ({HU_MONTHS[t.month - 1]} {t.day}., {HU_DAYS[t.weekday()]}) {t:%H:%M}"
    return f"{HU_DAYS[t.weekday()]} ({HU_MONTHS[t.month - 1]} {t.day}.) {t:%H:%M}"


def _approved_queue():
    """Jóváhagyott, még ki nem tett videók a jóváhagyás sorrendjében."""
    q = [x for x in _statuses() if x["state"] == "approved"]
    return sorted(q, key=lambda x: (x.get("approved_at", ""), x.get("order", "")))


def approve(cfg):
    """Telegram /ok és /no döntések -> approved / rejected (a posztolás a publish-next dolga)."""
    dec = telegram.decisions()
    web_dec = dec.pop("_web", [])
    if web_dec:  # weboldal-élesítések (előnézet → 🌐 Élesítés gomb)
        try:
            from . import web
            web.handle(web_dec)
        except Exception as e:
            print("[web] hiba:", e)
    for st in _statuses():
        if st["state"] == "awaiting_approval" and (st["id"] in dec or "*" in dec):
            st["state"] = "approved" if dec.get(st["id"], dec.get("*")) == "ok" else "rejected"
            print(f"{st['id']}: {st['state']}")
            if telegram.enabled() and st["state"] == "rejected":
                telegram.send_text(f"🗑 {st['id']} kimarad, nem kerül ki.")
            if st["state"] == "approved":
                # elsőbbségi videó a sor elejére kerül (a következő időpontban megy ki)
                st["approved_at"] = "0000-00-00 00:00" if st.get("priority") else time.strftime("%Y-%m-%d %H:%M")
            _save(st)
            st["_path"] = None
            if st["state"] == "approved" and telegram.enabled():
                queue = _approved_queue()
                pos = next((i for i, x in enumerate(queue) if x["id"] == st["id"]), len(queue) - 1)
                when = next_slots(cfg, pos + 1)[pos]
                ser = cfg["series"][st["series"]]
                plats = ", ".join(p.capitalize() if p != "tiktok" else "TikTok" for p in (ser.get("platforms") or cfg["publish"]["platforms"]))
                telegram.send_text(f"👍 Sorba állítva: {st['id']}\n🗓 Posztolás: {fmt_slot(when)}\n📲 {plats}\n"
                                   f"({pos + 1}. a sorban)")
            continue
    # egyszeri kivétel: adott napig a jóváhagyott videó azonnal kimegy, nem várja a 12:30 / 17:30-at
    until = str(cfg["publish"].get("immediate_until", ""))
    if until and time.strftime("%Y-%m-%d") <= until and any(s["state"] == "approved" for s in _statuses()):
        publish_next(cfg)


def _near_slot(cfg, tol_min=25):
    """Igaz, ha most (budapesti idő) valamelyik posztolási időpont ±tol_min percén belül vagyunk."""
    now = _now_bp()
    for x in cfg["schedule"]["slots"]:
        h, m = map(int, x.split(":"))
        if abs((now.hour * 60 + now.minute) - (h * 60 + m)) <= tol_min:
            return True
    return False


def _due_slot(cfg, before_min=25, after_min=240):
    """Esedékes-e most posztolás: van-e mai időpont, amelynek ablakában (−25 perc … +4 óra) vagyunk,
    és az ablak kezdete óta még nem ment ki videó. Így a késő/korán induló időzítő sem ejt ki posztot."""
    from datetime import datetime, timedelta, timezone
    now = _now_bp()
    last = max((x.get("posted_at", "") for x in _statuses() if x["state"].startswith("posted")), default="")
    try:
        last_dt = datetime.strptime(last, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) if last else None
    except ValueError:
        last_dt = None
    for x in cfg["schedule"]["slots"]:
        h, m = map(int, x.split(":"))
        slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
        start, end = slot - timedelta(minutes=before_min), slot + timedelta(minutes=after_min)
        if start <= now <= end and (last_dt is None or last_dt < start):
            return True
    return False


def queue_report(cfg):
    """Telegramra küldi a posztolási sort időpontokkal."""
    q = _approved_queue()
    slots = next_slots(cfg, len(q)) if q else []
    lines = [f"{i + 1}. {fmt_slot(t)} – {x['id']}" for i, (x, t) in enumerate(zip(q, slots))]
    msg = "🗓 Posztolási sor:\n" + ("\n".join(lines) if lines else "üres")
    print(msg)
    if telegram.enabled():
        telegram.send_text(msg)


def publish_next(cfg, force=False):
    """A soron következő jóváhagyott videót posztolja (a 'videos' release-ből tölti le)."""
    # a GitHub időzítője órákat késhet: időponton kívül csak kifejezett kérésre posztol
    if not force and cfg["publish"].get("paused"):
        print("A Nagyi-posztolás szünetel (settings.publish.paused) – az új videók jóváhagyására vár.")
        return
    if not force and not _due_slot(cfg):
        print(f"Most nincs esedékes posztolási időpont ({_now_bp():%H:%M}), kihagyom.")
        return
    # dupla posztolás ellen: ha az elmúlt 45 percben már ment ki videó, most nem posztol
    from datetime import datetime
    last = max((x.get("posted_at", "") for x in _statuses() if x["state"].startswith("posted")), default="")
    if last:
        try:
            if (datetime.utcnow() - datetime.strptime(last, "%Y-%m-%d %H:%M")).total_seconds() < 45 * 60:
                print(f"Az utolsó poszt {last} UTC volt, most kihagyom (dupla indítás).")
                return
        except ValueError:
            pass
    ready = _approved_queue()
    # Csongor (2026-12-20): a félretett (held) régi videókból hetente 1 bekerül – a legrégebbi, ha 7 napja nem ment ki held-videó
    every = int(cfg["publish"].get("held_every_days", 0) or 0)
    if every:
        held = sorted([x for x in _statuses() if x["state"] == "held"], key=lambda x: (x.get("approved_at") or x.get("created_at") or "", x["id"]))
        last_held = max((x.get("posted_at", "") for x in _statuses() if x.get("was_held") and x["state"].startswith("posted")), default="")
        try:
            due = not last_held or (datetime.utcnow() - datetime.strptime(last_held, "%Y-%m-%d %H:%M")).days >= every
        except ValueError:
            due = True
        if held and due and datetime.utcnow().weekday() == 5:      # szombaton (a legerősebb nap)
            h = held[0]
            h["was_held"] = True
            ready = [h] + ready
            print(f"Heti félretett videó: {h['id']}")
    if not ready:
        print("Nincs jóváhagyott, még ki nem tett videó.")
        if telegram.enabled():
            telegram.send_text("⚠️ Most posztolás lett volna, de nincs jóváhagyott videó a sorban. (/ok <id>)")
        return
    st = ready[0]
    wd = os.path.dirname(st["_path"])
    mp4 = os.path.join(wd, st.get("file", f"{st['id']}.mp4"))
    if not os.path.exists(mp4):
        subprocess.run(["gh", "release", "download", "videos", "-p", os.path.basename(mp4), "-D", wd, "--clobber"],
                       check=True)
    script = json.load(open(os.path.join(wd, "script.json"), encoding="utf-8"))
    script.setdefault("id", st["id"])          # az első komment UTM-kampánya a videó azonosítója
    tt = None
    if st.get("tt_file"):                      # TikTok-kísérlet: külön TikTok-vágás
        tt = os.path.join(wd, st["tt_file"])
        if not os.path.exists(tt):
            subprocess.run(["gh", "release", "download", "videos", "-p", st["tt_file"], "-D", wd, "--clobber"], check=False)
    st["result"] = publish.post_split(mp4, script, cfg["series"][st["series"]], cfg, tt)
    st["state"] = "posted" if not cfg.get("dry_run") else "posted_dry_run"
    st["posted_at"] = time.strftime("%Y-%m-%d %H:%M")
    print(f"{st['id']}: {st['state']}")
    if telegram.enabled():
        telegram.send_text(f"✅ Kint van: {st['id']}" + (" (próbaüzem, valójában nem posztolt)" if cfg.get("dry_run") else ""))
    _save(st)


def voice_test(cfg, series_id, text):
    """Hangpróba: a sorozat hangján felolvassa a szöveget, és elküldi Telegramra."""
    series = cfg["series"][series_id]
    os.makedirs(os.path.join(ROOT, "output"), exist_ok=True)
    out = os.path.join(ROOT, "output", "hangproba.wav")
    try:
        words, dur = tts.synthesize(text, out, cfg, series)
    except tts.VoiceError as e:
        telegram.send_text(f"⛔️ Hangpróba sikertelen: {e}")
        raise
    mp3 = out.replace(".wav", ".mp3")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out, "-b:a", "192k", mp3], check=True)
    used = "ElevenLabs" if os.path.exists(out.replace(".wav", ".mp3")) and tts.LAST_PROVIDER == "elevenlabs" else tts.LAST_PROVIDER
    print(f"hangpróba: {used}, {dur:.1f} s")
    telegram.send_audio(mp3, f"🎙 Hangpróba – {series['title']} ({used})")


def revoice(cfg, vid, voice_id):
    """Gyors hangcsere: a kész videó képe marad, csak a hang lesz új (újrarenderelés nélkül).
    Az új beszédet az eredeti beszéd időtartamára igazítja, így a felirat és a szájmozgás nagyjából stimmel."""
    wd = workdir(vid)
    src = os.path.join(wd, f"{vid}.mp4")
    if not os.path.exists(src):
        subprocess.run(["gh", "release", "download", "videos", "-p", f"{vid}.mp4", "-D", wd, "--clobber"], check=True)
    script = json.load(open(os.path.join(wd, "script.json"), encoding="utf-8"))
    st0 = json.load(open(os.path.join(wd, "status.json"), encoding="utf-8"))
    series = dict(cfg["series"][st0["series"]], voice_id=voice_id)
    # az eredeti beszéd eleje és vége (csendérzékeléssel)
    det = subprocess.run(["ffmpeg", "-i", src, "-af", "silencedetect=n=-38dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    import re
    dur = float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", det).group(3)) + \
        60 * float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", det).group(2))
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", det)]
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", det)]
    s0 = ends[0] if ends and (not starts or starts[0] < 0.05) else PAD
    s1 = starts[-1] if starts and starts[-1] > s0 + 1 else dur - TAIL
    new_raw = os.path.join(wd, "revoice_raw.wav")
    tts.synthesize(script["voiceover"], new_raw, cfg, series)
    trimmed = os.path.join(wd, "revoice_trim.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", new_raw, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse", trimmed], check=True)
    l2 = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", trimmed],
                              capture_output=True, text=True).stdout)
    tempo = max(0.8, min(1.25, l2 / max(0.5, s1 - s0)))
    new_id = f"{vid}-{voice_id[:5].lower()}"
    nwd = workdir(new_id)
    out = os.path.join(nwd, f"{new_id}.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", trimmed, "-filter_complex",
                    f"[1:a]atempo={tempo:.4f},adelay={int(s0 * 1000)}:all=1,apad,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{dur:.3f}", "-movflags", "+faststart", out], check=True)
    print(f"hangcsere kész: {new_id} (tempó {tempo:.2f}, beszéd {s0:.2f}-{s1:.2f} s)")
    json.dump(script, open(os.path.join(nwd, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    st = {"id": new_id, "series": st0["series"], "order": st0.get("order", vid) + "-b",
          "file": f"{new_id}.mp4", "state": "awaiting_approval", "voice_id": voice_id}
    json.dump(st, open(os.path.join(nwd, "status.json"), "w"), ensure_ascii=False, indent=2)
    subprocess.run(["gh", "release", "upload", "videos", out, "--clobber"], check=True)
    if telegram.enabled():
        telegram.send_preview(out, new_id, script)


def post_extra(cfg, vid, platforms):
    """Egy már kint lévő videó utólagos kitétele további platformokra (pl. YouTube)."""
    wd = workdir(vid)
    st = json.load(open(os.path.join(wd, "status.json"), encoding="utf-8"))
    mp4 = os.path.join(wd, st.get("file", f"{vid}.mp4"))
    if not os.path.exists(mp4):
        subprocess.run(["gh", "release", "download", "videos", "-p", os.path.basename(mp4), "-D", wd, "--clobber"], check=True)
    script = json.load(open(os.path.join(wd, "script.json"), encoding="utf-8"))
    series = dict(cfg["series"][st["series"]], platforms=platforms)
    res = publish.post_video(mp4, script, series, cfg)
    print(res)
    st.setdefault("extra_posts", []).append({"platforms": platforms, "result": res})
    json.dump(st, open(os.path.join(wd, "status.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
    if telegram.enabled():
        telegram.send_text(f"✅ {vid} kitéve ide is: {', '.join(platforms)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["make", "prepare", "render", "finish", "approve", "publish-next", "voice-test", "revoice", "post-extra", "queue"])
    ap.add_argument("--brief")
    ap.add_argument("--id")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=-1)
    ap.add_argument("--res")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--series", default="nagyi_mesei")
    ap.add_argument("--voice")
    ap.add_argument("--platforms", default="youtube")
    ap.add_argument("--text", default="Hát honnan tudnám, én sosem mértem! Egy kis liszt, amennyit felvesz.")
    a = ap.parse_args()
    cfg = load_cfg()
    if a.cmd == "make":
        vid, _ = prepare(a.brief or next_brief(), cfg)
        render(vid, cfg, res=a.res, workers=a.workers)
        finish(vid, cfg)
    elif a.cmd == "prepare":
        vid, plan = prepare(a.brief or next_brief(), cfg)
        # GitHub matrixhoz: kiírja az azonosítót és a képkockaszámot
        out = os.getenv("GITHUB_OUTPUT")
        if out:
            open(out, "a").write(f"id={vid}\nframes={plan['n_frames']}\n")
        print(vid, plan["n_frames"])
    elif a.cmd == "render":
        render(a.id, cfg, a.start, a.end, a.res, a.workers)
    elif a.cmd == "finish":
        finish(a.id, cfg)
    elif a.cmd == "approve":
        approve(cfg)
    elif a.cmd == "queue":
        queue_report(cfg)
    elif a.cmd == "publish-next":
        publish_next(cfg, force=os.environ.get("FORCE_POST") == "true")
    elif a.cmd == "post-extra":
        post_extra(cfg, a.id, a.platforms.split(","))
    elif a.cmd == "revoice":
        revoice(cfg, a.id, a.voice)
    elif a.cmd == "voice-test":
        voice_test(cfg, a.series, a.text)


if __name__ == "__main__":
    main()
