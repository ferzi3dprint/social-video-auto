"""Csak hangcsere: a meglévő videó képkockái maradnak, új szöveg + új hang + új felirat készül.

Az új beat-hangokat a régi beatek időablakába illeszti (ha hosszabb, gyorsítja – max. 1,45× –, ha rövidebb,
csenddel tölti ki), így a vágás és a kameraállások a helyükön maradnak.
Futtatás (GitHub Actions, revoice.yml): python -m pipeline.revoice briefs/revoice/<fájl>.yaml
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np
import yaml

from . import compose, telegram, timeline, tts
from .main import ROOT, load_cfg as load_config

SR = 48000


def _read(path):
    tmp = path + ".48k.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-ar", str(SR), "-ac", "1", tmp], check=True)
    with wave.open(tmp) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)


def _write(path, arr):
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(arr, -32768, 32767).astype(np.int16).tobytes())


def _tempo(src, dst, f):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter:a", f"atempo={f:.4f}", "-ar", str(SR), "-ac", "1", dst], check=True)


def main(brief_path):
    cfg = load_config()
    rb = yaml.safe_load(open(brief_path, encoding="utf-8"))
    src, new = rb["src_id"], rb["new_id"]
    series = cfg["series"][rb["series"]]
    sd = os.path.join(ROOT, "output", src)
    plan = json.load(open(f"{sd}/plan.json", encoding="utf-8"))
    fps, n = plan["fps"], plan["n_frames"]
    total = n / fps
    old = plan["beats"]
    assert len(old) == len(rb["beats"]), "a beatek száma egyezzen a régivel"
    wd = os.path.join(ROOT, "output", new); os.makedirs(wd, exist_ok=True)
    mix = np.zeros(int(total * SR) + SR, np.float32)
    words = []
    cast = series.get("cast", {})
    for i, (ob, nb) in enumerate(zip(old, rb["beats"])):
        start = ob["start"]
        end = old[i + 1]["start"] - 0.1 if i + 1 < len(old) else total - 0.3
        win = max(0.4, end - start)
        p = f"{wd}/beat_{i:02d}.wav"
        vid_ = (cast.get(nb["speaker"]) or {}).get("voice_id") or series["voice_id"]
        wds, _ = tts.synthesize(nb["say"], p, cfg, dict(series, voice_id=vid_))
        a = _read(p)
        idx = np.where(np.abs(a) > 600)[0]
        s0, s1 = (max(0, idx[0] - int(0.03 * SR)), idx[-1] + 1) if len(idx) else (0, len(a))
        a = a[s0:s1]; off = s0 / SR
        dur = len(a) / SR
        f = 1.0
        if dur > win:
            f = min(1.45, dur / win)
            _write(p + ".cut.wav", a); _tempo(p + ".cut.wav", p + ".fast.wav", f)
            a = _read(p + ".fast.wav")
        a = a[: int(win * SR)]
        st = int(start * SR)
        mix[st:st + len(a)] += a
        words += [(x, start + (ws - off) / f, start + (we - off) / f) for x, ws, we in wds if (ws - off) / f < win]
        print(f"beat {i}: {dur:.2f}s → ablak {win:.2f}s (×{f:.2f})")
    _write(f"{wd}/voice.wav", mix[: int(total * SR)])
    w, h = cfg["video"]["width"], cfg["video"]["height"]
    chunks = timeline.caption_chunks(words)
    compose.write_ass(chunks, f"{wd}/captions.ass", w, h, title=plan["title"],
                      hook_text=plan.get("hook_text"), hook_end=min(3.0, old[0]["end"] + 0.6))
    music = os.path.join(ROOT, "assets/music", f"{plan['series']}.mp3")
    mp4 = compose.compose(f"{sd}/frames", fps, f"{wd}/voice.wav", f"{wd}/captions.ass", f"{wd}/{new}.mp4", size=(w, h), music=music)
    script = {"caption": rb["caption"], "hashtags": rb["hashtags"], "beats": rb["beats"], "title": plan["title"]}
    json.dump(script, open(f"{wd}/script.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump({"id": new, "series": rb["series"], "file": f"{new}.mp4", "state": "preview"}, open(f"{wd}/status.json", "w"), indent=2)
    if telegram.enabled():
        telegram.send_preview(mp4, new, script)
    print(mp4)


if __name__ == "__main__":
    main(sys.argv[1])
