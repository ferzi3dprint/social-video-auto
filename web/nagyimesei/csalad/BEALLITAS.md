# Családi oldal – beállítás

Beállítás nélkül az oldal **demó módban** fut: minden csak abban a böngészőben van, ahol kipróbálod,
és a „Szimulált könyv” helyettesíti a valódit. Élesben három dolog kell. Az 1–3. lépés nélkülözhetetlen,
a 4–5. az e-mail-értesítéshez és a szöveges átíráshoz kell.

## 1. Supabase-projekt (kb. 10 perc)
1. https://supabase.com → **New project**
   - Name: `nagyi-mesei` · Region: **Central EU (Frankfurt)** · Database password: generáltasd, mentsd el
2. **SQL Editor** → **New query** → másold be a `supabase.sql` teljes tartalmát → **Run**.
3. **Authentication → URL Configuration**: Site URL és Redirect URL = a családi oldal címe,
   pl. `https://nagyimesei.netlify.app/csalad/`
4. **Authentication → Emails → Templates**: írd magyarra a megerősítő és a jelszó-visszaállító levelet.
5. **Project Settings → API**: másold ki a **Project URL**-t és az **anon public** kulcsot.

### Frissítés meglévő adatbázison
Ha az adatbázis egy korábbi változattal készült, az **SQL Editorban** futtasd le a `supabase-frissites-3.sql`-t
(új lekérdezés → beillesztés → Run). A meglévő kérdések és mesék megmaradnak. Ez hozza:
- **több könyv egy családban** (pl. mama és papa),
- **biztonságos belépés** a családi felhasználónévvel (a tulajdonos e-mail-címe csak helyes jelszóval derül ki,
  és 15 percenként legfeljebb 8 hibás próbálkozás lehet),
- **MP3-as mesék** a tárhelyen.

## 2. Az oldal bekötése
Az `app.js` legelején:
```js
const CONFIG = {
  supabaseUrl: 'https://xxxxxxxx.supabase.co',
  supabaseKey: 'eyJhbGciOi...',   // anon public kulcs – nyilvános lehet, a jogosultságokat az adatbázis védi
  ...
```
A **service_role** kulcsot soha ne írd az oldalba!

## 3. Feltöltés a Netlifyra
A `csalad` mappa (`index.html`, `app.js`, `kerdesbank.js`, `mese.html`) a weboldal mappájába kerül,
így az oldal a `…/csalad/` címen érhető el. A `nagyimesei-oldal.zip` már így tartalmazza.

## 4. E-mail-értesítés új meséről (opcionális)
A levelet a meglévő Google Apps Script küldi a nagyimeseihu@gmail.com-ról.
1. **Apps Script**: cseréld a kódot a frissített `apps-script.gs`-re. Projektbeállítások (fogaskerék) →
   **Script properties** → `NOTIFY_SECRET` = egy hosszú véletlen szöveg (pl. jelszógenerátorból).
   Telepítés → Telepítések kezelése → szerkesztés → **Új verzió** (az URL marad).
2. **Supabase → Edge Functions → Create function** → név: `ertesites` → a kód:
   `supabase/functions/ertesites/index.ts` tartalma → **Deploy**.
3. **Edge Functions → Secrets**:
   - `APPS_SCRIPT_URL` = az Apps Script /exec címe
   - `NOTIFY_SECRET` = ugyanaz, mint az 1. pontban
   - `SITE_URL` = a családi oldal címe
A Gmail napi kb. 100 levelet enged – a prototípushoz bőven elég.

## 5. Szöveges átírás (később fizetős funkció)
Alapból **ki van kapcsolva** (`transcribe: false` az `app.js` elején): a család a mesénél a „Szöveg írása”
gombbal maga írhatja le a mese szövegét, és ez kerül az emlékkönyvbe. Az automatikus átíráshoz:
1. https://platform.openai.com → API keys → új kulcs; tölts fel pár dollár egyenleget.
2. **Edge Functions → Create function** → név: `atiras` → kód: `supabase/functions/atiras/index.ts` → **Deploy**.
3. **Secrets**: `OPENAI_API_KEY` = a kulcs.
Költség: kb. 0,006 USD percenként, vagyis egy 5 perces mese átírása kb. 11 Ft.
4. Az `app.js` elején: `transcribe: true`. Ekkor a mesénél a „Szöveg készítése” gomb kéri az átírást; utána szabadon javítható.

## 6. AI-felolvasás a beírt kérdésekhez
Ha valaki nem mondja fel a kérdést a saját hangján, az oldal mentéskor elkészíti a felolvasást
(„Kati kérdezi: …”), és ez kerül a könyvre. A hangot te választod ki, minden család ezt hallja.

**Alapból: Piper – ingyenes, beállítás nélkül működik**
- Nyílt forráskódú felolvasó, a hang **a böngészőben** készül: nincs fiók, kulcs, szerver vagy havidíj.
  Üzleti célra is használható (a program MIT-, Anna hangjának adatai CC0-licencesek).
- Három magyar hang: **Anna**, **Berta** (női) és **Imre** (férfi).
- **Hangpróba:** nyisd meg a telefonodon: `…/csalad/?hangproba` – itt bármilyen szöveggel meghallgathatod
  mindhármat. A kiválasztottat az `app.js` elején írd be: `piper: 'hu_HU-anna-medium'` (vagy `berta`, `imre`).
  Ha Berta vagy Imre hangját választod, élesítés előtt nézd meg a hang licencét a Piper oldalán.
- Az első felolvasáskor a hangmodell egyszer letöltődik (kb. 60 MB, Wi-Fin érdemes), utána a böngésző tárolja.

**Később, ha még természetesebb hang kell (fizetős):** ElevenLabs vagy Microsoft Azure
- Az `app.js`-ben `provider: 'server'`, és a Supabase-ben a `felolvasas` Edge Function a titkokkal:
  - ElevenLabs: `TTS_PROVIDER` = `elevenlabs`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` (Voice Library → ⋯ → Copy voice ID).
  - Azure: `TTS_PROVIDER` = `azure`, `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`, `AZURE_VOICE` (pl. `hu-HU-NoemiNeural`).
    Az Azure **ingyenes (F0) szintjének hangja üzleti célra nem használható**, csak a fizetős (S0); az kb. 15 USD
    egymillió karakterenként, vagyis egy kérdés felolvasása kb. 0,3 Ft.

## Tudnivalók
- **Böngészők:** kérdést írni és mesét hallgatni bármin lehet. Kábeles szinkron: Chrome/Edge
  számítógépen, Chrome Androidon. iPhone-on a pendrive mód működik (USB-C-s iPhone 15+, vagy adapter).
- **Családtagok:** a fiókot létrehozó a **tulajdonos**. Ő hívhat meg másokat (14 napig érvényes,
  egyszer használható link), ő távolíthat el tagot, és ő törölheti a teljes családot. A közös
  családi felhasználónévvel a tulajdonos jelszavával lehet belépni.
- **Tárhely:** a mesék feltöltéskor **MP3-ba tömörítődnek** (32 kbit/s, kb. 0,24 MB percenként – a WAV nyolcada;
  `compress` és `mp3kbps` az `app.js` elején). Így az ingyenes csomag 1 GB-ja kb. 70 óra felvételre elég.
  A könyvön az eredeti WAV marad. A tömörítő (lamejs) LGPL-licencű, a böngésző külön tölti be.
  Éles indulásnál a Pro csomag (havi 25 USD, 100 GB) kell, mert az ingyenes projekt egy hét tétlenség után szünetel.
- **Több könyv:** minden könyv az első csatlakoztatáskor magától a családhoz kerül; a könyv fülön nevet adhattok
  neki (pl. Mama, Papa). Kérdésírásnál megadható, kinek szól (mindegyik könyvnek vagy csak egynek); a meséknél
  látszik, melyik könyvről jöttek, és könyvenként külön emlékkönyv is készíthető.
- **Megosztás:** a megosztott mese linkje 7 napig él (`CONFIG.shareDays`), fiók nélkül meghallgatható.
- **Törlés:** a „Család törlése” a hangfájlokat, a kérdéseket, a meséket és minden családtag fiókját
  végleg törli. Ez az adatvédelmi „elfeledtetés” kérésének teljesítése is.
- **Elfelejtett jelszó:** csak az e-mail-címmel kérhető (a felhasználónévvel nem), hogy a cím ne derülhessen ki.

## A novemberi frissítések egyben

Ha a 4. és az 5. frissítést együtt csinálod: Supabase → SQL Editor → New query → a `supabase-frissites-4-5.sql`
teljes tartalma → **Run**. Ez a lent leírt két SQL-lépést egyszerre elvégzi; utána töltsd fel az oldalt.

## Frissítés 2026. november – üzenet, családi jelzőhang, felolvasási tempó

1. **Adatbázis:** Supabase → SQL Editor → New query → a `supabase-frissites-4.sql` tartalma → **Run**.
   Ez új mezőket ad hozzá (a kérdés típusa, a családi jelzőhang adatai), a meglévő adatokhoz nem nyúl.
2. **Felolvasó függvény** (csak ha ElevenLabs/Azure hangot használtok, a böngészős Piper-hanghoz nem kell):
   `supabase functions deploy felolvasas`. Mostantól a könyv „Felolvasás: Lassú / Normál” beállítása szerint
   készíti a hangot.
3. Az oldal fájljait (`csalad/app.js`, `csalad/index.html`) töltsd fel a Netlify-ra, a zip többi részével együtt.

## Frissítés 2026. november – programfrissítés, gyári alapkérdések, sorrend, átadás

1. **Adatbázis:** Supabase → SQL Editor → New query → a `supabase-frissites-5.sql` tartalma → **Run**.
   Új mezőket ad a kérdésekhez (`factory_id`, `book_order`), a sorrendet tört számra állítja, és létrehozza a
   `claim_device` függvényt (egy gyári állapotú könyvet így vehet át egy másik család). A meglévő adatokhoz nem nyúl.
2. Töltsd fel az oldalt a zip teljes tartalmával. Új fájlok: `csalad/gyari.js` (a gyári kérdések),
   `csalad/firmware/` (a könyv legújabb programja és a `latest.json`).
3. **Gyári kérdések:** új család az 52 alapkérdéssel indul. Ugyanezek vannak minden új könyvön.
   A meglévő családok a következő belépéskor kapják meg őket. A lista forrása:
   `nagyi-firmware/gyari/gyari-kerdesek.json`. Átírás után: `python3 tools/gyari.py <csalad mappa>`, majd
   új program fordítása és kiadása. Az azonosítók (gyari-01 …) ne változzanak.
4. **Gyári hangok a kártyákra:** nyisd meg az oldalt `?gyarihang` végződéssel (pl. `…/csalad/?gyarihang`).
   Elkészíti mind az 52 kérdés felolvasását, és letölti a `gyari-sd.zip`-et. Ennek az `nm` mappáját másold
   minden új (FAT32-re formázott) kártya gyökerébe (a hangok az `nm/gyari` védett mappába kerülnek). E nélkül a könyv az első szinkronig csak kiírja a gyári
   kérdéseket, nem olvassa fel.
   Ha be vagy lépve, és a `felolvasas` függvény Azure-ral működik, választhatod az **Azure-hangot** (ugyanaz, mint a család
   kérdéseié). Ingyenes F0-val csak saját tesztre; eladott könyvekhez a fizetős S0-val készítsd újra a csomagot.
