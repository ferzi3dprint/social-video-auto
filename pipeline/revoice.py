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
    telegram.use_channel(series.get("telegram"))
    sd = os.path.join(ROOT, "output", src)
    plan = json.load(open(f"{sd}/plan.json", encoding="utf-8"))
    fps, n = plan["fps"], plan["n_frames"]
    old = plan["beats"]
    assert len(old) == len(rb["beats"]), "a beatek száma egyezzen a régivel"
    wd = os.path.join(ROOT, "output", new); os.makedirs(wd, exist_ok=True)
    words, segs = [], []
    old_voice = _read(f"{sd}/voice.wav") if any(b.get("keep") for b in rb["beats"]) else None
    cast = series.get("cast", {})
    nf = len([f for f in os.listdir(f"{sd}/frames") if f.endswith(".png")])
    t = 0.0
    for i, (ob, nb) in enumerate(zip(old, rb["beats"])):
        src_i = nb.get("frames_from", i)        # ha a régi beat képkockái nem készültek el, másik beat képeit használjuk
        o0 = old[src_i]["start"] if src_i else 0.0
        o1 = old[src_i + 1]["start"] if src_i + 1 < len(old) else nf / fps
        o1 = min(o1, nf / fps)                   # csak a ténylegesen renderelt képkockák
        o0 = min(o0, o1 - 1 / fps)
        if nb.get("keep"):                       # az eredeti hang marad (csak a többi mondat cserélődik)
            a = old_voice[int(o0 * SR):int(o1 * SR)]
            wds = [(x, ws - o0, we - o0) for x, ws, we in plan.get("words", []) if o0 <= ws < o1]
            off, dur, lead, tail = 0.0, len(a) / SR, 0.0, 0.0
            seg = o1 - o0
        elif nb.get("audio"):                    # jóváhagyott korábbi hangfelvétel (pl. a kiválasztott „B” kiejtés)
            src_wav = os.path.join(ROOT, nb["audio"])
            a = _read(src_wav)
            wds = tts._estimate_timings(nb["text"], src_wav)
            idx = np.where(np.abs(a) > 600)[0]
            s0, s1 = (max(0, idx[0] - int(0.03 * SR)), idx[-1] + 1) if len(idx) else (0, len(a))
            a = a[s0:s1]; off = s0 / SR
            dur, lead, tail = len(a) / SR, 0.0, 0.12
            seg = lead + dur + tail
        else:
            p = f"{wd}/beat_{i:02d}.wav"
            vid_ = (cast.get(nb["speaker"]) or {}).get("voice_id") or series["voice_id"]
            ser_ = dict(series, voice_id=vid_)
            if nb.get("voice_settings"):
                ser_["voice_settings"] = nb["voice_settings"]
            cfg_ = cfg
            if nb.get("model"):                  # mondatonként más modell (pl. eleven_multilingual_v2 a tisztább magyar kiejtésért)
                cfg_ = dict(cfg, voice=dict(cfg["voice"], elevenlabs_model=nb["model"]))
            wds, _ = tts.synthesize(nb["say"], p, cfg_, ser_)
            tempo = float(rb.get("voice_tempo", series.get("voice_tempo", 1.0)))
            if abs(tempo - 1.0) > 0.01:          # a sorozat pörgős tempója (hangmagasság-változás nélkül)
                _tempo(p, p.replace(".wav", "_t.wav"), tempo); os.replace(p.replace(".wav", "_t.wav"), p)
                wds = [(x, ws / tempo, we / tempo) for x, ws, we in wds]
            a = _read(p)
            idx = np.where(np.abs(a) > 600)[0]
            s0, s1 = (max(0, idx[0] - int(0.03 * SR)), idx[-1] + 1) if len(idx) else (0, len(a))
            a = a[s0:s1]; off = s0 / SR
            dur = len(a) / SR
            lead = (ob["start"] - o0) if i == 0 else 0.0      # az első beat előtti csend marad
            tail = 0.7 if i + 1 == len(old) else 0.12
            seg = lead + dur + tail              # a beat hossza a hanghoz igazodik; a kép nyúlik vagy rövidül                 # ha hosszabb a hang, a képet nyújtjuk (nem gyorsítjuk a hangot)
        segs.append((o0, o1, t, seg, a, t + lead))
        words += [(x, t + lead + ws - off, t + lead + we - off) for x, ws, we in wds]
        print(f"beat {i}: hang {dur:.2f}s, régi kép {o1 - o0:.2f}s → új {seg:.2f}s")
        t += seg
    total = t
    mix = np.zeros(int(total * SR) + SR, np.float32)
    fdir = f"{wd}/frames"; os.makedirs(fdir, exist_ok=True)
    k = 0
    for o0, o1, t0, seg, a, at in segs:
        st = int(at * SR); mix[st:st + len(a)] += a
        f0, f1 = int(round(o0 * fps)), max(int(round(o0 * fps)) + 1, int(round(o1 * fps)))
        nn = int(round((t0 + seg) * fps)) - int(round(t0 * fps))
        for j in range(nn):
            src_f = min(nf - 1, f0 + int(j * (f1 - f0) / nn))
            os.symlink(os.path.abspath(f"{sd}/frames/f_{src_f:05d}.png"), f"{fdir}/f_{k:05d}.png"); k += 1
    _write(f"{wd}/voice.wav", mix[: int(total * SR)])
    w, h = cfg["video"]["width"], cfg["video"]["height"]
    chunks = timeline.caption_chunks(timeline.display_words(words))
    compose.write_ass(chunks, f"{wd}/captions.ass", w, h, title=plan["title"],
                      hook_text=rb.get("hook_text", plan.get("hook_text")), hook_end=min(3.0, old[0]["end"] + 0.6))
    music = os.path.join(ROOT, "assets/music", f"{plan['series']}.mp3")
    mp4 = compose.compose(fdir, fps, f"{wd}/voice.wav", f"{wd}/captions.ass", f"{wd}/{new}.mp4", size=(w, h), music=music)
    script = {"caption": rb["caption"], "hashtags": rb["hashtags"], "beats": rb["beats"], "title": plan["title"]}
    json.dump(script, open(f"{wd}/script.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump({"id": new, "series": rb["series"], "file": f"{new}.mp4", "state": "preview"}, open(f"{wd}/status.json", "w"), indent=2)
    if rb.get("cta"):                            # kommentre hívó zárás (pl. trágár kérdés) – ugyanúgy, mint a főgyártásban
        from . import cta
        tmp = cta.add_cta(cfg, new, rb["cta"], src=mp4, dst=f"{wd}/cta_out.mp4")
        os.replace(tmp, mp4)
        print("kommentre hívó zárás hozzáadva")
    if telegram.enabled() and not rb.get("no_preview"):
        telegram.send_preview(mp4, new, script)
        if rb.get("preview_note"):
            telegram.send_text(str(rb["preview_note"]))
    print(mp4)


if __name__ == "__main__":
    main(sys.argv[1])
