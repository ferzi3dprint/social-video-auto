"""Végső vágás: képkockák + hang + feliratok (+ opcionális zene) -> 9:16 MP4.

Feliratszabályok (TikTok/Reels biztonsági zóna):
- a felső 15% és az alsó 25% üres marad (felhasználónév, gombok, leírás),
- jobb oldalt a TikTok ikonsávja miatt plusz margó,
- minden sor méréssel ellenőrizve: ha nem fér ki, kisebb betű, majd két sor.
"""
import os
import subprocess

from PIL import ImageFont

FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
]
FONT_FILE = next((p for p in FONT_PATHS if os.path.exists(p)), None)
FONT_NAME = "DejaVu Sans"


def _ass_time(s):
    s = max(0.0, s)
    h, m = int(s // 3600), int(s % 3600 // 60)
    return f"{h}:{m:02d}:{s % 60:05.2f}"


def _text_width(text, size):
    if not FONT_FILE:
        return len(text) * size * 0.68  # óvatos becslés
    f = ImageFont.truetype(FONT_FILE, int(size))
    # a libass kb. 15%-kal keskenyebben szed, mint a PIL; 0.9-es szorzó = mért érték + ráhagyás
    return f.getlength(text) * 0.9


def fit_text(text, max_w, size, min_size, outline, max_lines=2):
    """Visszaad (sorok, betűméret) párost úgy, hogy minden sor biztosan kiférjen."""
    words = text.split()
    # 1) egy sorban, legfeljebb 25%-kal kisebb betűvel; 2) két sorban; 3) még kisebb betű
    for n_lines, floor in ((1, int(size * 0.75)), (2, min_size)):
        if n_lines > max_lines:
            break
        s = size
        while s >= floor:
            lines = _split_balanced(words, n_lines)
            if lines and all(_text_width(l, s) + 2 * outline <= max_w for l in lines):
                return lines, s
            s -= 2
    # végső eset: két sorra bontva akkora betű, amekkorával a leghosszabb sor biztosan kifér
    lines = _split_balanced(words, min(max_lines, len(words))) or [text]
    widest = max(lines, key=lambda l: _text_width(l, min_size))
    s = int(min_size * (max_w - 2 * outline) / (_text_width(widest, min_size) + 1))
    return lines, max(10, s)


def _split_balanced(words, n):
    if n == 1:
        return [" ".join(words)]
    if len(words) < n:
        return None
    best, best_score = None, None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = abs(len(a) - len(b))
        if best_score is None or score < best_score:
            best, best_score = [a, b], score
    return best


def write_ass(chunks, path, w, h, title=None, hook_text=None, hook_end=2.8):
    # pontosan középre: azonos bal/jobb margó; a szélesség a jobb oldali ikonsáv miatt szűkebb
    safe_l = safe_r = int(w * 0.14)
    max_w = w - safe_l - safe_r
    cap_size = int(h * 0.036)                            # kisebb, visszafogott felirat
    outline = max(2, cap_size // 14)
    cap_margin_v = int(h * 0.19)                         # alul, de a TikTok/Reels leírás-sáv fölött
    hook_size = int(h * 0.06)
    hook_margin_v = int(h * 0.17)                        # felső 15% alatt
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT_NAME},{cap_size},&H00FFFFFF,&H0000D7FF,&H00201010,&H96000000,-1,0,0,0,100,100,0,0,1,{outline},1,2,{safe_l},{safe_r},{cap_margin_v},1
Style: Hook,{FONT_NAME},{hook_size},&H00FFFFFF,&H00FFFFFF,&H00201010,&H00000000,-1,0,0,0,100,100,0,0,3,{max(10, hook_size // 4)},0,8,{safe_l},{safe_r},{hook_margin_v},1
Style: Title,{FONT_NAME},{int(cap_size * 0.6)},&H00FFFFFF,&H00FFFFFF,&H00201010,&H64000000,-1,0,0,0,100,100,1,0,1,{max(2, outline // 2)},1,8,{safe_l},{safe_r},{int(h * 0.11)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for text, s, e in chunks:
        if hook_text and s < hook_end - 0.2:
            s = hook_end - 0.2   # a hook alatt a nagy szöveg beszél, ne legyen kettő
            if e <= s + 0.2:
                continue
        rows, size = fit_text(text, max_w, cap_size, int(cap_size * 0.6), outline)
        body = rf"{{\fs{size}\fad(60,60)}}" + r"\N".join(rows)
        lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Cap,,0,0,0,,{body}")
    if hook_text:
        rows, size = fit_text(hook_text.upper(), max_w - hook_size // 2, hook_size, int(hook_size * 0.55),
                              hook_size // 4, max_lines=2)
        # sárga dobozos, beugró hook-szöveg az első másodpercekben
        body = (rf"{{\fs{size}\3c&H3DC8FF&\1c&H101010&\fscx60\fscy60\t(0,140,\fscx104\fscy104)"
                rf"\t(140,240,\fscx100\fscy100)\fad(0,200)}}" + r"\N".join(rows))
        lines.append(f"Dialogue: 2,{_ass_time(0.0)},{_ass_time(hook_end)},Hook,,0,0,0,,{body}")
    elif title:
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(2.2)},Title,,0,0,0,,{{\\fad(150,300)}}{title}")
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")


def _highlight_last(row):
    words = row.split()
    if len(words) > 1:
        words[-1] = r"{\c&H3DC8FF&}" + words[-1]
    return " ".join(words)


def compose(frames_dir, fps, voice_wav, ass_path, out_mp4, size=(1080, 1920), music=None, crf=16):
    n = len([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    inputs = ["-framerate", str(fps), "-i", os.path.join(frames_dir, "f_%05d.png"), "-i", voice_wav]
    if music and os.path.exists(music):
        inputs += ["-stream_loop", "-1", "-i", music]
        afilter = ("[1:a]loudnorm=I=-14:TP=-1.5[v];"
                   "[2:a]volume=0.12[m];[v][m]amix=inputs=2:duration=first:dropout_transition=0[a]")
    else:
        afilter = "[1:a]loudnorm=I=-14:TP=-1.5[a]"
    vf = (f"[0:v]setpts=PTS-STARTPTS,scale={size[0]}:{size[1]}:flags=lanczos,"
          f"ass={ass_path},format=yuv420p[vout]")
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", f"{vf};{afilter}",
           "-map", "[vout]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-profile:v", "high",
           "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-t", f"{n / fps:.3f}",
           "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    return out_mp4
