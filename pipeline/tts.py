"""Hanggenerálás. Kimenet: WAV fájl + szóidőzítések [(szó, start_s, end_s), ...].

elevenlabs: profi hang, karakterszintű időzítéssel (ELEVENLABS_API_KEY)
piper:      ingyenes, jó minőségű offline hang (a modellt a GitHub runner tölti le)
espeak:     robotos, csak teszthez
"""
import base64
import os
import subprocess
import wave

import numpy as np
import requests

LAST_PROVIDER = ""


def _wav_duration(path):
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def _to_wav(src, dst, rate=48000):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", str(rate), "-ac", "1", dst], check=True)


def _estimate_timings(text, wav_path):
    """Becsült szóidőzítés: a beszédes szakaszokra arányosan osztja a szavakat a hosszuk szerint."""
    with wave.open(wav_path) as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    hop = int(sr * 0.01)
    env = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, "same"))[::hop]
    voiced = np.where(env > env.max() * 0.04)[0]
    t0, t1 = (voiced[0] * 0.01, voiced[-1] * 0.01) if len(voiced) else (0, len(a) / sr)
    words = text.split()
    weights = np.array([len(w) + 2 + (6 if w[-1] in ".,!?" else 0) for w in words], dtype=float)
    edges = t0 + np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * (t1 - t0)
    return [(w, float(edges[i]), float(edges[i + 1])) for i, w in enumerate(words)]


def _elevenlabs(text, out_wav, voice_id, model):
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
        json={"text": text, "model_id": model, "output_format": "mp3_44100_192",
              "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35}},
        timeout=180,
    )
    r.raise_for_status()
    j = r.json()
    mp3 = out_wav.replace(".wav", ".mp3")
    open(mp3, "wb").write(base64.b64decode(j["audio_base64"]))
    _to_wav(mp3, out_wav)
    al = j["alignment"]
    words, cur, start = [], "", None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                words.append((cur, start, last))
            cur, start = "", None
        else:
            if start is None:
                start = s
            cur, last = cur + ch, e
    if cur:
        words.append((cur, start, last))
    return words


def _piper(text, out_wav, voice):
    raw = out_wav.replace(".wav", "_raw.wav")
    subprocess.run(["piper", "--model", f"voices/{voice}.onnx", "--output_file", raw,
                    "--length_scale", "0.95"], input=text.encode(), check=True)
    _to_wav(raw, out_wav)
    return _estimate_timings(text, out_wav)


def _espeak(text, out_wav):
    raw = out_wav.replace(".wav", "_raw.wav")
    subprocess.run(["espeak-ng", "-v", "hu+f3", "-s", "158", "-p", "45", "-w", raw, text], check=True)
    _to_wav(raw, out_wav)
    return _estimate_timings(text, out_wav)


def synthesize(text, out_wav, cfg, series):
    vc = cfg["voice"]
    provider = vc["provider"]
    # ElevenLabs akkor megy, ha van kulcs és hang-ID; a próbaüzem csak a posztolást tiltja, a hangot nem
    if provider == "elevenlabs" and not (os.getenv("ELEVENLABS_API_KEY") and series.get("voice_id")):
        provider = vc.get("fallback", "espeak")
    global LAST_PROVIDER
    LAST_PROVIDER = provider
    try:
        if provider == "elevenlabs":
            words = _elevenlabs(text, out_wav, series["voice_id"], vc["elevenlabs_model"])
        elif provider == "piper":
            words = _piper(text, out_wav, vc["piper_voice"])
        else:
            words = _espeak(text, out_wav)
    except Exception as e:  # ha a fő szolgáltatás hibázik, ne álljon le a napi poszt
        print(f"[tts] {provider} hiba: {e} -> fallback")
        fb = vc.get("fallback", "espeak")
        LAST_PROVIDER = f"{fb} (az {provider} hibázott: {str(e)[:120]})"
        try:
            words = _piper(text, out_wav, vc["piper_voice"]) if fb == "piper" and provider != "piper" else _espeak(text, out_wav)
        except Exception:
            words = _espeak(text, out_wav)
    return words, _wav_duration(out_wav)
