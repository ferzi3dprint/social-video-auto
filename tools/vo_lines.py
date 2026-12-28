"""Narrációs mondatok legenerálása ElevenLabs-szel (briefs/vo/<név>.yaml) – mp3-ak az out/vo/ mappába."""
import base64, os, sys, requests, yaml
b = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
os.makedirs("out/vo", exist_ok=True)
for i, ln in enumerate(b["lines"]):
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{b['voice_id']}",
                      headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
                      json={"text": ln["text"], "model_id": ln.get("model", b["model"]),
                            "output_format": "mp3_44100_192", "voice_settings": b["settings"]}, timeout=180)
    if r.status_code != 200:
        sys.exit(f"ElevenLabs hiba {r.status_code}: {r.text[:300]}")
    open(f"out/vo/{i:02d}.mp3", "wb").write(r.content)
    print("ok", i, ln["text"])
