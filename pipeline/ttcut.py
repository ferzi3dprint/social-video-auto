"""TikTok-kísérlet (Csongor jóváhagyása, 2026-12-31 – a diagnosztika alapján):
külön 15–20 mp-es TikTok-vágás a kész videóból, a többi platform a teljes változatot kapja.

A vágás a beatek idői alapján (plan.json) készül, a beégetett feliratokkal együtt:
  mindig: az 1. beat (a konfliktus/hook – a felirat az első másodpercben ott van) + a terméket mutató beat(ek)
  + az utolsó beat + a kommentre hívó zárókép (CTA); ha marad hely, a csúcspont előtti beatek visszafelé.
Ha a teljes videó már eleve <= max_s, külön vágás nem készül (a Nagyi-formátum már 12–18 mp-es).
Háttérzene: csak ha van jogtiszta fájl az assets/music/tiktok_bed.mp3 helyen (halkan alákeverve); különben zene nélkül.

A kísérlet ablakát a config/settings.yaml publish.tiktok_experiment adja ({start, end, min_s, max_s});
a videó céldátuma (brief auto.target_date vagy auto.sched.date) dönti el, hogy beletartozik-e.
"""
import json
import os
import subprocess

from .main import ROOT


def _dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def in_window(cfg, brief):
    ex = (cfg.get("publish") or {}).get("tiktok_experiment") or {}
    if not ex.get("start") or not brief:
        return False
    auto = brief.get("auto") or {}
    target = str(auto.get("target_date") or (auto.get("sched") or {}).get("date") or "")
    return bool(target) and str(ex["start"]) <= target <= str(ex.get("end", "9999-12-31"))


def pick(beats, base_end, tail_len, min_s=15.0, max_s=20.0):
    """A megtartandó beatek indexei (időrendben)."""
    n = len(beats)
    seg = lambda i: (beats[i]["end"] if i + 1 < n else base_end) - beats[i]["start"]
    keep = {0, n - 1}
    keep |= {i for i, b in enumerate(beats) if b.get("shot") == "product"}
    total = lambda: sum(seg(i) for i in keep) + tail_len
    for i in range(n - 2, 0, -1):            # csúcspont felől visszafelé töltjük fel
        if i in keep:
            continue
        if total() >= min_s:
            break
        if total() + seg(i) <= max_s:
            keep.add(i)
    return sorted(keep), total()


def make_cut(cfg, vid, mp4, plan, out=None):
    ex = (cfg.get("publish") or {}).get("tiktok_experiment") or {}
    min_s, max_s = float(ex.get("min_s", 15)), float(ex.get("max_s", 20))
    full = _dur(mp4)
    if full <= max_s + 0.5:
        print(f"    TikTok-vágás nem kell ({full:.1f} mp <= {max_s:.0f} mp)")
        return None
    beats = plan["beats"]
    base_end = plan["n_frames"] / plan["fps"]
    tail_len = max(0.0, full - base_end)
    idx, est = pick(beats, base_end, tail_len, min_s, max_s)
    segs = [(beats[i]["start"], beats[i]["end"] if i + 1 < len(beats) else base_end) for i in idx]
    if tail_len > 0.3:
        segs.append((base_end, full))
    out = out or mp4[:-4] + "-tt.mp4"
    parts, fc = [], []
    for k, (a, b) in enumerate(segs):
        fc.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{k}];"
                  f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{k}]")
        parts.append(f"[v{k}][a{k}]")
    fc.append("".join(parts) + f"concat=n={len(segs)}:v=1:a=1[v][a0]")
    inputs = ["-i", mp4]
    music = os.path.join(ROOT, "assets/music/tiktok_bed.mp3")
    if os.path.exists(music):
        inputs += ["-stream_loop", "-1", "-i", music]
        fc.append("[1:a]volume=0.10[m];[a0][m]amix=inputs=2:duration=first:dropout_transition=0[a]")
    else:
        fc.append("[a0]anull[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    d = _dur(out)
    info = {"id": vid, "beats": idx, "duration": round(d, 2), "full": round(full, 2), "music": os.path.exists(music)}
    json.dump(info, open(out[:-4] + ".json", "w"), ensure_ascii=False)
    print(f"    TikTok-vágás: {os.path.basename(out)} ({d:.1f} mp, beatek: {idx}, teljes: {full:.1f} mp)")
    return out
