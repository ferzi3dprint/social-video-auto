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


def _elevenlabs(text, out_wav, voice_id, model, settings=None, _try=0):
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
        json={"text": text, "model_id": model, "output_format": "mp3_44100_192",
              "voice_settings": settings or {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35}},
        timeout=180,
    )
    r.raise_for_status()
    j = r.json()
    audio = base64.b64decode(j.get("audio_base64") or "")
    if len(audio) < 2000 and _try < 3:   # a v3 néha üres hangot ad (rövid, címkés mondat) – újrapróbáljuk
        import time as _t
        _t.sleep(3)
        return _elevenlabs(text, out_wav, voice_id, model, settings, _try + 1)
    mp3 = out_wav.replace(".wav", ".mp3")
    open(mp3, "wb").write(audio)
    _to_wav(mp3, out_wav)
    al = j["alignment"]
    words, cur, start, intag = [], "", None, False
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch == "[":                    # v3 hangulatcímke ([angry], [sighs]…) – nem kerül a feliratba
            intag = True
            continue
        if intag:
            intag = ch != "]"
            continue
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


class VoiceError(RuntimeError):
    """A sorozat profi hangja nem érhető el – nem váltunk gyengébb hangra."""


def synthesize(text, out_wav, cfg, series):
    global LAST_PROVIDER
    vc = cfg["voice"]
    provider = vc["provider"]
    if provider == "elevenlabs" and series.get("voice_id"):
        # profi hang beállítva: nincs csendes visszaváltás, hiba esetén szólunk
        if not os.getenv("ELEVENLABS_API_KEY"):
            raise VoiceError("Hiányzik az ELEVENLABS_API_KEY secret.")
        LAST_PROVIDER = "elevenlabs"
        try:
            words = _elevenlabs(text, out_wav, series["voice_id"], vc["elevenlabs_model"], series.get("voice_settings"))
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            body = e.response.text[:400] if e.response is not None else ""
            if code == 402 or "quota" in body or "credits" in body:
                why = "elfogyott a keret vagy fizetős csomag kell (elevenlabs.io/app/subscription)"
            elif code == 401:
                why = "a kulcs hibás vagy hiányzik a Text to Speech jogosultság (elevenlabs.io/app/settings/api-keys)"
            elif code == 404:
                why = "nem található a hang – a Voice ID rossz, vagy a hang nincs hozzáadva a fiókhoz"
            else:
                why = f"ismeretlen hiba ({code})"
            raise VoiceError(f"ElevenLabs: {why}.")
        except Exception as e:
            raise VoiceError(f"ElevenLabs hiba: {e}")
        return words, _wav_duration(out_wav)
    # nincs profi hang beállítva (pl. teszt-sorozat): ingyenes hang
    LAST_PROVIDER = "piper"
    try:
        words = _piper(text, out_wav, vc["piper_voice"])
    except Exception:
        LAST_PROVIDER = "espeak"
        words = _espeak(text, out_wav)
    return words, _wav_duration(out_wav)
