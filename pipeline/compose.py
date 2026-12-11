"""Végső vágás: képkockák + hang + feliratok (+ opcionális zene) -> 9:16 MP4."""
import os
import subprocess


def _ass_time(s):
    h, m = int(s // 3600), int(s % 3600 // 60)
    return f"{h}:{m:02d}:{s % 60:05.2f}"


def write_ass(chunks, path, w, h, title=None):
    fs = int(h * 0.048)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,{fs},&H00FFFFFF,&H0000D7FF,&H00201010,&H64000000,-1,0,0,0,100,100,0,0,1,{max(3, fs // 9)},2,2,60,60,{int(h * 0.2)},1
Style: Title,DejaVu Sans,{int(fs * 0.7)},&H00FFFFFF,&H00FFFFFF,&H00201010,&H64000000,-1,0,0,0,100,100,1,0,1,{max(2, fs // 12)},1,8,60,60,{int(h * 0.06)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for text, s, e in chunks:
        # kis "pop" animáció minden blokkon, kiemelt utolsó szó
        words = text.upper().split()
        if len(words) > 1:
            words[-1] = r"{\c&H3DC8FF&}" + words[-1]
        body = r"{\fscx80\fscy80\t(0,90,\fscx100\fscy100)}" + " ".join(words)
        lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Cap,,0,0,0,,{body}")
    if title:
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(2.2)},Title,,0,0,0,,{{\\fad(150,300)}}{title}")
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")


def compose(frames_dir, fps, voice_wav, ass_path, out_mp4, size=(1080, 1920), music=None, crf=18):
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
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-profile:v", "high",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{n / fps:.3f}", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    return out_mp4
