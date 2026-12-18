"""Idővonal: szóidőzítésekből beat-időzítés, szájmozgás-görbe és feliratblokkok."""
import wave

import numpy as np


def beat_times(beats, words, total):
    """Minden beat kezdő/vég ideje a szavak alapján (a beatek 'say' szövege sorrendben adja ki a voiceovert)."""
    out, wi = [], 0
    for i, b in enumerate(beats):
        n = len(b["say"].split())
        seg = words[wi: wi + n] or words[-1:]
        start = 0.0 if i == 0 else seg[0][1] - 0.15
        out.append({**b, "start": max(0.0, start)})
        wi += n
    for i, b in enumerate(out):
        b["end"] = out[i + 1]["start"] if i + 1 < len(out) else total
    return out


def mouth_curve(wav_path, fps, n_frames):
    """Képkockánkénti szájnyitás 0..1, a hang hangerő-burkolójából (gyors, nyelvfüggetlen lip-sync)."""
    with wave.open(wav_path) as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    spf = sr / fps
    vals = []
    for f in range(n_frames):
        seg = a[int(f * spf): int((f + 1) * spf)]
        vals.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
    v = np.array(vals)
    if v.max() > 0:
        v = v / np.percentile(v[v > 0], 95)
    v = np.clip(v, 0, 1)
    v[v < 0.12] = 0
    # simítás, hogy ne remegjen
    v = np.convolve(v, [0.25, 0.5, 0.25], "same")
    return [round(float(x), 3) for x in v]


def caption_chunks(words, max_words=3):
    """Rövid, 2-3 szavas feliratblokkok (TikTok/Reels stílus)."""
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        short_tail = len(w[0].strip(".,!?")) <= 2 and w[0][-1] not in ".,!?"
        if (len(cur) >= max_words and not short_tail) or w[0][-1] in ".,!?" or len(cur) >= max_words + 1:
            chunks.append((" ".join(x[0] for x in cur), cur[0][1], cur[-1][2]))
            cur = []
    if cur:
        chunks.append((" ".join(x[0] for x in cur), cur[0][1], cur[-1][2]))
    # a blokkok érjenek össze, ne villogjon a felirat
    fixed = []
    for i, (t, s, e) in enumerate(chunks):
        e2 = chunks[i + 1][1] if i + 1 < len(chunks) and chunks[i + 1][1] - e < 0.35 else e + 0.15
        fixed.append((t, s, e2))
    return fixed


DISPLAY = {"háromdé": "3D-", "Háromdé": "3D-", "háromdés": "3D-s"}


def display_words(words, extra=None):
    """A hangszövegben kiejtés szerint írt szavak (pl. „háromdé nyomtatón”) a feliratban helyesen jelenjenek meg
    („3D-nyomtatón”). A kötőjelre végződő csere a következő szóval összevonódik."""
    m = dict(DISPLAY, **(extra or {}))
    out, i = [], 0
    while i < len(words):
        w, a, b = words[i]
        core = w.strip(".,!?…")
        if core in m:
            rep = m[core] + w[len(core):] if w.startswith(core) else m[core]
            if rep.endswith("-") and i + 1 < len(words):
                n, _, b2 = words[i + 1]
                out.append((rep + n, a, b2)); i += 2; continue
            out.append((rep, a, b)); i += 1; continue
        out.append((w, a, b)); i += 1
    return out
