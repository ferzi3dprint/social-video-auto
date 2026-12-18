"""Hideg indítás (hook) utólag, újrarenderelés nélkül: a kész videó csúcspontjából egy rövid részt a videó elejére tesz,
nagy POV-felirattal. Használat: python tools/coldopen.py be.mp4 kezdet_s vege_s "POV szöveg" ki.mp4"""
import subprocess
import sys

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def main(src, a, b, text, out):
    a, b = float(a), float(b)
    lines = text.split("|")
    dt = "".join(
        f",drawtext=fontfile={FONT}:text='{esc(ln)}':fontsize=74:fontcolor=black:box=1:boxcolor=0xF5C542:boxborderw=22:"
        f"x=(w-text_w)/2:y=h*0.13+{i}*118" for i, ln in enumerate(lines))
    fc = (f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS{dt}[hv];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[ha];"
          f"[0:v]setpts=PTS-STARTPTS[mv];[0:a]asetpts=PTS-STARTPTS[ma];"
          f"[hv][ha][mv][ma]concat=n=2:v=1:a=1[v][au]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[au]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
