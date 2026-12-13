# Weboldalak (web/)

- `web/nagyimesei/` – a nagyimesei.netlify.app eredeti fájljai (a `web-pull` workflow töltötte le a Netlifyról).
- Módosítás → push a `web/<oldal>/` mappába → `web-preview`: előnézet **https://ferzi3dprint.github.io/social-video-auto/web/<oldal>/** (noindex) → Nagyi bot: 🌐 Élesítés / ❌ Nem kell.
- A gombot az `approve` kör dolgozza fel (`pipeline/web.py`), ZIP-feltöltés a Netlifyra (`NETLIFY_AUTO_TOKEN`), build nélkül.
- Állapot: `web/<oldal>.state.json` (`pending` = jóváhagyásra vár, `live` = élő verzió). A dashboard-publikálás a gh-pages `web/` mappáját megtartja.
- Ha az élő oldalnak Netlify-függvényei lennének, az élesítés megáll (a ZIP-feltöltés törölné őket).
