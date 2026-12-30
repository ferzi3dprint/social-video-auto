"""Kommentre hívó zárás egy kész videó végére, újrarenderelés nélkül.

A videó utolsó képkockája kitart (lassú ráközelítés, enyhe sötétítés), a szereplő kimondja a kérdést,
középen sárga dobozban a kérdés, alatta „Írd meg kommentben!”. A poszt szövegének végére is bekerül a kérdés.

    python -m pipeline.cta briefs/cta_h1.yaml
"""
import json
import os
import subprocess
import sys

import yaml

from . import compose, telegram, tts
from .main import ROOT, load_cfg, workdir

FPS = 24
LEAD, AFTER = 0.1, 0.7   # csend a mondat előtt / után (s) – rövid zárás: a hosszú, álló vég rontja a végignézési arányt


def _dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True, check=True).stdout)


def _ass(path, text, dur, w=1080, h=1920, link=None, label="Írd meg kommentben!"):
    max_w = w - 2 * int(w * 0.12)
    size = int(h * 0.058)
    rows, size = compose.fit_text(text.upper(), max_w - size // 2, size, int(size * 0.55), size // 4, max_lines=2)
    sub = int(h * 0.03)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Q,{compose.FONT_NAME},{size},&H00101010,&H00101010,&H003DC8FF,&H00000000,-1,0,0,0,100,100,0,0,3,{max(10, size // 4)},0,5,{int(w * 0.12)},{int(w * 0.12)},0,1
Style: S,{compose.FONT_NAME},{sub},&H00FFFFFF,&H00FFFFFF,&H00201010,&H96000000,-1,0,0,0,100,100,0,0,1,{max(2, sub // 12)},1,8,{int(w * 0.12)},{int(w * 0.12)},{int(h * 0.285)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    t = compose._ass_time
    q = (rf"{{\pos({w // 2},{int(h * 0.215)})\fscx60\fscy60\t(0,160,\fscx104\fscy104)\t(160,260,\fscx100\fscy100)}}"
         + r"\N".join(rows))
    lines = [f"Dialogue: 2,{t(0.05)},{t(dur)},Q,,0,0,0,,{q}",
             f"Dialogue: 1,{t(0.45)},{t(dur)},S,,0,0,0,,{{\\fad(200,0)}}{label}"]
    if link:
        lines.append(f"Dialogue: 1,{t(0.9)},{t(dur)},S,,0,0,0,,{{\\fad(250,0)\\pos({w // 2},{int(h * 0.335)})\\fs{int(sub * 0.82)}}}{link}")
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")


def add_cta(cfg, vid, item, src=None, dst=None, voice_wav=None):
    wd = workdir(vid)
    st_path = os.path.join(wd, "status.json")
    st = json.load(open(st_path, encoding="utf-8"))
    src = src or os.path.join(wd, st.get("file", f"{vid}.mp4"))
    if not os.path.exists(src):
        subprocess.run(["gh", "release", "download", "videos", "-p", os.path.basename(src), "-D", wd, "--clobber"], check=True)
    series = cfg["series"][st["series"]]
    # 1) hang
    raw = os.path.join(wd, "cta_raw.wav")
    if voice_wav:
        raw = voice_wav
    else:
        # a záró képen az utolsó beszélő látszik, ezért ő teszi fel a kérdést (hang és arc egyezzen)
        script0 = json.load(open(os.path.join(wd, "script.json"), encoding="utf-8")) if os.path.exists(os.path.join(wd, "script.json")) else {}
        last_spk = ((script0.get("beats") or [{}])[-1]).get("speaker") or item.get("speaker", "nagyi")
        voice_id = ((series.get("cast") or {}).get(last_spk) or {}).get("voice_id") or series.get("voice_id")
        tts.synthesize(item["say"], raw, cfg, dict(series, voice_id=voice_id))
    tempo = float(series.get("voice_tempo", 1.0))
    clean = os.path.join(wd, "cta_voice.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-60dB,areverse,afade=t=in:d=0.01,"
                    + (f"atempo={tempo}," if abs(tempo - 1) > 0.01 else "") + f"adelay={int(LEAD * 1000)}:all=1,apad=pad_dur={AFTER},aresample=48000,aformat=channel_layouts=stereo",
                    clean], check=True)
    tail = max(2.0, _dur(clean))
    # 2) utolsó képkocka -> lassú ráközelítés + sötétítés + szöveg
    last = os.path.join(wd, "cta_last.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.1", "-i", src, "-frames:v", "1", "-update", "1", last], check=True)
    ass = os.path.join(wd, "cta.ass")
    _ass(ass, item["screen"], tail, link=series.get("cta_link_screen"), label=item.get("label", "Írd meg kommentben!"))
    n = int(round(tail * FPS))
    tail_mp4 = os.path.join(wd, "cta_tail.mp4")
    vf = (f"scale=2160:3840:flags=lanczos,zoompan=z='1+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={n}:s=1080x1920:fps={FPS},eq=brightness=-0.10:saturation=0.9,ass={ass},format=yuv420p")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", last, "-i", clean, "-filter_complex",
                    f"[0:v]{vf}[v];[1:a]loudnorm=I=-14:TP=-1.5,aresample=48000[a]", "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{n / FPS:.3f}", tail_mp4], check=True)
    # 3) összefűzés (az eredeti kép bitre ugyanaz marad, csak a hang lesz egységes formátumú)
    out = dst or os.path.join(wd, "cta_out.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", tail_mp4, "-filter_complex",
                    "[0:v]fps=24,format=yuv420p,setsar=1[v0];[1:v]setsar=1[v1];"
                    "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
                    "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    if dst:
        return out
    os.replace(out, src)
    subprocess.run(["gh", "release", "upload", "videos", src, "--clobber"], check=True)
    # 4) poszt szövege
    sp = os.path.join(wd, "script.json")
    script = json.load(open(sp, encoding="utf-8"))
    if item.get("caption") and item["caption"] not in script["caption"]:
        script["caption"] = script["caption"].rstrip() + "\n\n" + item["caption"]
    json.dump(script, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    st["cta"] = True
    json.dump(st, open(st_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{vid}: zárás hozzáadva ({tail:.1f} s)")
    return src


def main():
    cfg = load_cfg()
    items = yaml.safe_load(open(os.path.join(ROOT, sys.argv[1]), encoding="utf-8"))
    only = sys.argv[2:]  # opcionális: csak ezek az azonosítók
    if "ferzi" in os.path.basename(sys.argv[1]):   # Ferzi-zárás: a minta a Ferzi Telegramra menjen, ne a Nagyira
        telegram.use_channel("ferzi")
    done = []
    for vid, item in items.items():
        if only and vid not in only:
            continue
        sp = os.path.join(workdir(vid), "status.json")
        if not os.path.exists(sp):
            continue
        st = json.load(open(sp, encoding="utf-8"))
        if st.get("cta") or st.get("state") not in ("approved", "awaiting_approval", "preview"):
            print(f"{vid}: kihagyva ({st.get('state')}, cta={st.get('cta')})")
            continue
        add_cta(cfg, vid, item)
        done.append(vid)
        if len(done) == 1 and telegram.enabled():   # minta az elsőről
            try:
                import requests
                vp = os.path.join(workdir(vid), st.get("file", f"{vid}.mp4"))
                with open(vp, "rb") as fh:
                    requests.post(telegram._api("sendVideo"), data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "supports_streaming": "true",
                                  "caption": f"🎬 Minta a kommentre hívó zárással: {vid}", **telegram._dims(vp)}, files={"video": fh}, timeout=300)
            except Exception as e:
                print("minta küldése sikertelen:", e)
    if telegram.enabled() and done:
        telegram.send_text(f"💬 Kommentre hívó zárás hozzáadva {len(done)} videóhoz (a poszt szövegébe is bekerült a kérdés).")


if __name__ == "__main__":
    main()
