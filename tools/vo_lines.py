"""Narrációs mondatok ElevenLabs-szel (briefs/vo/<név>.yaml) – mp3-ak az out/vo/<változat>/ mappába.
A brief "variants" listájában több modell/beállítás is kipróbálható egyszerre (kiejtés-összehasonlításhoz)."""
import os, sys, requests, yaml
b = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
variants = b.get("variants") or [{"name": "main", "model": b["model"], "settings": b["settings"]}]
for v in variants:
    d = f"out/vo/{v['name']}"; os.makedirs(d, exist_ok=True)
    lines = b["lines"][: v.get("only", len(b["lines"]))]
    for i, ln in enumerate(lines):
        body = {"text": ln["text"], "model_id": v["model"], "output_format": "mp3_44100_192",
                "voice_settings": v["settings"]}
        if v.get("language_code"):
            body["language_code"] = v["language_code"]
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{b['voice_id']}",
                          headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, json=body, timeout=180)
        if r.status_code != 200:
            print(f"HIBA {v['name']} {r.status_code}: {r.text[:300]}"); break
        open(f"{d}/{i:02d}.mp3", "wb").write(r.content)
        print("ok", v["name"], i)
