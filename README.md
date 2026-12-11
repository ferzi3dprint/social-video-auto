# Social Video Auto

Automata 3D animált rövidvideó-gyár: egy rövid **brief** → forgatókönyv → magyar hang →
Blender 3D animáció (karikatúra-karakter, szájmozgás, kameravágások) → feliratozott 9:16 MP4 →
Telegram-előnézet → posztolás Instagramra, Facebookra és TikTokra.

## Hogyan működik

```
briefs/queue/*.yaml ──► script_gen (Claude API) ──► tts (ElevenLabs / Piper)
        │                                                  │
        └──────────────► timeline (beatek, lip-sync, feliratok)
                                   │
                    blender/scene.py (3D render, párhuzamosítható)
                                   │
                    compose (ffmpeg: felirat, hang, zene) ──► Telegram előnézet
                                                                    │ /ok <id>
                                                              publish (Upload-Post)
```

## Napi használat

1. Írj egy briefet a `briefs/queue/` mappába (minta: `briefs/MINTA_brief.yaml`), kb. 5 mondat.
   Elég a `series` és a `brief` mező, a többit a Claude API írja meg.
2. A GitHub Action naponta kétszer (11:30, 18:30) legyártja a soron következőt.
3. Telegramon megkapod a videót → `/ok <id>` posztol, `/no <id>` elvet.
   (`require_approval: false` esetén azonnal posztol.)

## Beállítás (előfizetések után)

GitHub → repo → Settings → Secrets and variables → Actions:

| Secret | Honnan |
|---|---|
| `ANTHROPIC_API_KEY` | console.anthropic.com |
| `ELEVENLABS_API_KEY` | elevenlabs.io → Profile → API keys |
| `UPLOAD_POST_API_KEY` | app.upload-post.com (ott kötöd be az IG/FB/TikTok fiókokat) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | külön, erre a célra létrehozott bot (@BotFather) |
| `RUNPOD_API_KEY`, `RUNPOD_ENDPOINT_ID` | csak `render.backend: runpod` esetén |

Majd a `config/settings.yaml`-ban:
- `dry_run: false`
- `voice.provider: elevenlabs` és a sorozatnál `voice_id`
- `script.provider: anthropic`
- sorozatonként `upload_post_user` (az Upload-Post profil neve)

## Render-módok

- **github** (alapértelmezett a workflow-ban): 10 párhuzamos GitHub-gép, CPU + Cycles.
  Nyilvános repóban ingyenes és korlátlan. Kb. 10–15 perc / videó.
- **runpod**: bérelt GPU (`runpod/` mappa: Dockerfile + handler). Privát repóhoz és a
  termékbemutatókhoz (saját modell) ajánlott. Az első fizetős tesztnél élesítjük.

## Helyi próba

```bash
pip install -r requirements.txt bpy
sudo apt install espeak-ng ffmpeg
python -m pipeline.main make --brief briefs/queue/001_nagyi_demo.yaml --res 540x960
```

## Sorozatok

`config/settings.yaml` → `series`. Most: `nagyi_mesei` (nagymama-karakter, nappali, a
könyv-doboz kézben, mindig 5 hashtag), `karikatura`, `termekbemutato` (saját GLB/STL modell
forgóasztalon – következő lépés).

## Ismert teendők

- Upload-Post AI-címke paraméterneve: a doksi szerint ellenőrizni (`publish.py`).
- RunPod ág: élesítés és időmérés az első GPU-s futásnál.
- Háttérzene: tegyél jogtiszta MP3-at `assets/music/<sorozat>.mp3` néven, automatikusan bekeveri.
