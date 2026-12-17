# Social Video Auto – teljes rendszerleírás (átadó dokumentum)

> **KÖZPONTI ÁLLAPOT:** minden beszélgetés munka előtt olvassa el a privát `ferzi3dprint/crm-inbox` repó `ALLAPOT.md` fájlját
> (összes vállalkozás: hol mi van, mi nyitott, melyik beszélgetés viszi), munka végén frissítse, és írjon egy sort a `NAPLO.md`-be.


Utolsó frissítés: 2026-12-13. Ez a fájl arra való, hogy egy új beszélgetés (vagy bárki) pontosan értse,
hogyan működik az automata videógyártás és -posztolás. Repó: **github.com/ferzi3dprint/social-video-auto** (nyilvános).

---

## 1. Mit csinál a rendszer

Hetente egyszer Csongorral egyeztetünk **14 témát** (napi 2 poszt). A forgatókönyveket Claude írja a chatben
(nincs Claude API – `script.provider: offline`), brief-fájlokként a repóba teszi, és onnan **minden automatikus**:

1. **Gyártás** – Blenderben (pip `bpy`, Cycles CPU) 3D „játékfigura” stílusú, 15–20 mp-es, 1080×1920-as videó,
   ElevenLabs hangokkal (több szereplő, párbeszéd), feliratokkal, hookkal.
2. **Jóváhagyás** – a kész videó a **Social_Video_Bot** Telegram-botra megy ✅ Mehet / ❌ Nem kell gombokkal.
   Mehet után a bot visszaírja, mikor posztolja (pl. „holnap 12:30, 3. a sorban”). Szövegesen is lehet:
   `mind mehet` (minden várakozót jóváhagy), `/ok <id>`, `/no <id>`.
3. **Posztolás** – minden nap **12:30 és 17:30** (Budapest) a jóváhagyási sorrendben a következő videó megy ki
   **Instagram, Facebook, TikTok, YouTube** felületekre az Upload-Poston keresztül, AI-címkével. Utána Telegram: „✅ Kint van”.
4. **Statisztika** – posztolás után frissül a dashboard (https://ferzi3dprint.github.io/social-video-auto/,
   gh-pages ág), délben napi összesítő megy Telegramra.

Csongor feladata: hetente témák egyeztetése + a Mehet gomb. Semmi más.

---

## 2. Előfizetések, fiókok, kulcsok

| Szolgáltatás | Csomag | Mire |
|---|---|---|
| ElevenLabs | Starter | hangok (`eleven_v3` modell, `/with-timestamps`) – kb. napi 3 videóra elég |
| Upload-Post | Basic | posztolás 4 platformra; profilok = alfiókok, profilonként platformonként 1 fiók |
| GitHub | ingyenes (nyilvános repó) | renderelés GitHub Actions gépeken |
| cron-job.org | ingyenes | időzítés (a GitHub saját `schedule` triggere megbízhatatlan, órákat késik vagy el sem indul) |
| Telegram | ingyenes | Social_Video_Bot (jóváhagyás, értesítések) |

**Nincs** videó-előfizetés, **nincs** RunPod (Csongor nem akar költeni, minden GitHubon fut).

**GitHub Secrets** (értékek SOHA nem mennek chatbe/kódba): `ELEVENLABS_API_KEY`, `UPLOAD_POST_API_KEY`,
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, opcionális `DASHBOARD_PASSWORD`. Claude nem tud secretet beállítani,
azt Csongor teszi meg (Settings → Secrets and variables → Actions).

**Upload-Post bekötött fiókok** (profil: `default`): TikTok „Nagyi Meséi”, Instagram „nagyimesei”,
Facebook oldal „Nagyi Meséi HU” (page id 1385958401267025), YouTube „Nagyi Meséi HUN”.

**cron-job.org** (Csongor fiókja, fine-grained GitHub PAT-tal, Actions: Read and write, csak erre a repóra):
- „Timer 5_min” – 5 percenként POST `…/actions/workflows/approve.yml/dispatches`
- „Timer 12:30” és „Timer 17:30” – POST `…/actions/workflows/publish.yml/dispatches`
- Fejlécek: `Authorization: Bearer <PAT>`, `Accept: application/vnd.github+json`, `Content-Type: application/json`; body `{"ref":"main"}`; időzóna Europe/Budapest.
- Fontos: a Telegram gombnyomások rövid idő után elvesznek, ha a bot nem kérdezi le őket → ezért kell az 5 perces lekérdezés.

---

## 3. A heti munkamenet (hogyan dolgozz)

1. Témák egyeztetése Csongorral (14 db). Szempontok: a dashboard számai (mi megy jól), változatosság,
   **a könyvnek minden sztoriban aktív szerepe van**, erős hook az első 3 mp-ben, kommentre hívó zárás.
2. Brief-fájlok írása: `briefs/queue/<sorszám>-<rövid>.yaml` (minta: `briefs/MINTA_brief.yaml`, kész példák: `briefs/done/`).
3. Commit + push a `briefs/queue/` mappába → **automatikusan indul a gyártás** (`daily-video`), egyesével,
   láncolva (egy videó kb. 75 perc). Ha leáll (pl. ElevenLabs keret), 3 óránként újrapróbálja.
4. Jóváhagyás Telegramon → sorba áll → posztolás.

Félretett témák: `briefs/BACKLOG.md` (pl. Kézírás, Unokák versenye, Régi pénz, Bodri visszavág).
Már feldolgozott (régi, kézzel posztolt) témák listája: `config/series/nagyi_mesei.yaml` → `used_topics`.

### Brief felépítése (lényeg)
```yaml
id: nm-h2-01-valami          # egyedi azonosító (fájlnév is ez lesz)
series: nagyi_mesei
brief: Rövid cím
priority: true               # opcionális: jóváhagyáskor a sor elejére kerül
scene:
  props: [pogacsa]           # témához illő kellékek (lásd 5. pont)
  mood: delutan              # reggel | delutan | este | ejjel
  decor: karacsony           # opcionális
  set: kert                  # opcionális: kerti terasz (alkony, kerítés, égősor); alapból szoba/konyhaasztal
  cast: [nagyi, lili]        # szereplők
  book:                      # opcionális: a könyv kinézete
    title: Apa sztorija
    cover: "#1F3A5F"
    motif: "#EFE3C8"
    accent: "#D6A645"
    pattern: geo             # flower (alap, népi virág) | geo (férfiasabb geometria)
script:
  hook_text: RÖVID HOOK          # ≤6 szó, sárga dobozban az első ~3 mp-ben
  beats:                         # 5–8 beat, összesen ~15–20 mp
  - speaker: lili
    say: Kimondott mondat.       # az első beat = kimondott hook (≤8 szó)
    shot: close                  # wide | close | product | low | prop
    action: lean_in              # talk, lean_in, shrug, show_product, wave, laugh, point, point_prop, think, nod
  caption: Poszt szövege (minden platformon ugyanaz).
  hashtags: ['#nagyimeséi', '#nagymama', '#család', '#téma1', '#téma2']
```

### Tartalmi szabályok
- **Pontosan 5 hashtag**, magyar, **ékezetes** (#nagyimeséi #nagymama #család + 2 témához illő).
- Poszt szövege **minden platformon azonos**.
- Felirat alul, kicsi, pontosan középre igazítva, nem lóghat ki; hook felül sárga dobozban.
- Minden videó végén **kommentre hívó kérdés** (pl. „Te mit kérdeznél a nagymamádtól? Írd meg kommentben! 👇”) –
  a poszt szövegébe is. Az 1. héten utólag fűztük hozzá (`cta` workflow, `briefs/cta_h1.yaml`); a jövőben a forgatókönyv része legyen.
- Hangnem: humoros, helyzetkomikum, szerethető család. A videók hasonló stílusúak, de témához illő kellékekkel/hangulattal.
- **NER Hősök** (későbbre): szatíra, **csak kitalált** archetípus-szereplők, valós politikus/közszereplő neve és kitalált idézet nélkül,
  „Szatíra – a szereplők kitaláltak” címkével.

---

## 4. A Nagyi meséi termék (a könyv) – amit a sztoriknak tudniuk kell
Életút-könyv nagyszülőknek, beépített kérdező hangrögzítővel: a könyv kérdez (pl. vasárnap 9-kor jön az első kérdés),
nagyi elmeséli, a család a családi oldalon hallgatja vissza és ott írhat be új kérdéseket. A videókban a könyv
mindig aktív: „mondd el a könyvnek is”, Lili beírja a következő kérdést az oldalon, visszahallgatás, kész kérdések stb.
Lehet más családtagnak is ilyen könyv (pl. sötétkék „Apa sztorija” – nem csak nagyinak lehet adni).

---

## 5. Szereplők, hangok, díszlet

| Szereplő | Leírás | ElevenLabs Voice ID |
|---|---|---|
| nagyi | főszereplő nagymama, kontyos, szemüveges | `fNmw8sukfGuvWVOp33Ge` |
| lili | kislány unoka (~8), sokat kérdez, a családi oldalon ő írja a kérdéseket | `rCmVtv8cYU60uhlsOo1M` |
| papa | nagypapa, kopasz, bajszos | `NOpBlnGInO9m6vDvFkFC` |
| anya | nagyi lánya | `zKHQdbB8oaQ7roNTiDTK` |
| apa | nagyi fia, szakállas | `rlxsbADLInnFyRAXDQLB` |
| bence | Apa kamasz fia (~15), lila ing | `So1xYhVoPuU9ivXmy9r8` |

Beállítás: `config/series/nagyi_mesei.yaml` → `cast`. Figurák kinézete: `pipeline/blender/figurine.py` → `LOOKS`.
**Hang szabály:** ha az ElevenLabs hiba van, NEM vált rosszabb hangra – leáll, Telegramon szól (402 = keret elfogyott, 401 = kulcs/jogosultság, 404 = Voice ID), 3 óránként újrapróbál.

**Kellékek** (`pipeline/blender/props.py`, scene.props): pogacsa, fotoalbum, telefon_csaladi_oldal, telefon_lejatszo,
videohivas, horgasz, szinkron_kabel, csaladfa, kepeslap, altatodal, torta80, kerdeskartyak, mozijegy, bejgli.
**Hangulat:** reggel / delutan / este / ejjel (hold). **Dekor:** karacsony. **Díszlet:** alap konyhaasztal; `set: kert` = esti kerti terasz.
**Kamera:** close (beszélő arca, fókusz követi), product (könyv), prop (kellék), low, wide (9:16-ban a figurák kicsik → ritkán).
**A könyv:** `RealBook` – a fedél kinyílik, kijelző és fénygyűrű világít; zsálya borító népi virágmintával („Nagyi meséi”), paraméterezhető.

---

## 6. Technikai felépítés

### Fő mappák
- `config/settings.yaml` – központi beállítás (dry_run false, require_approval true, 1080×1920@24, cpu_samples 40, slotok 12:30/17:30)
- `config/series/*.yaml` – sorozatonként (nagyi_mesei, ner_hosok, karikatura, termekbemutato): szereplők, hangok, Upload-Post profil, platformok, hashtag-szabályok
- `briefs/queue|done|pending` – témák; `output/<id>/` – állapot (`status.json`), `script.json`, `plan.json`
- `pipeline/` – Python: `main.py` (parancsok), `tts.py`, `telegram.py`, `compose.py` (ffmpeg, ASS feliratok), `timeline.py`, `script_gen.py`,
  `cta.py` (kommentre hívó zárás), `stats.py` + `dashboard.py` + `dashboard_tpl/` (statisztika), `blender/scene.py|figurine.py|props.py|banner.py`
- `docs/STRATEGIA.md` – hook- és tartalomstratégia
- Kész videók: GitHub release **„videos”** assetjei (innen posztol a publish).

### Videó állapotok (`output/<id>/status.json` → state)
`awaiting_approval` → `approved` / `rejected` → `posted` (+ `superseded`, `test`). Sorrend: `approved_at`, majd `order`; `priority: true` → a sor elejére.

### Workflow-k (`.github/workflows/`)
| Workflow | Indítás | Mit csinál |
|---|---|---|
| `daily-video` | push a `briefs/queue/`-ba, kézi, 3 óránként | prepare (hang, terv) → **16 párhuzamos render** (4 gép szabadon marad) → finish (vágás, felirat, Telegram előnézet, release). Láncolja magát, amíg van brief. |
| `approve` | cron-job.org 5 percenként | Telegram gombok/üzenetek feldolgozása, visszaigazolás időponttal; `report` input → sorlista Telegramra |
| `publish` | cron-job.org 12:30, 17:30 | a sor következő videóját posztolja; csak a slot ±25 percében (a késő GitHub-triggerek ellen); `force` input = azonnal. Utána indítja a `stats`-ot. |
| `stats` | publish után | Upload-Post analitika → `stats/`, dashboard (gh-pages), délben Telegram-összesítő |
| `cta` | kézi | kész videó végére kommentre hívó kérdés (utolsó beszélő hangján, sárga doboz) + poszt szövegébe |
| `patch-book` | kézi | csak a könyvet mutató képkockák újrarenderelése (pl. új borító), az eredeti futás képkockáival összefűzve |
| `revoice` | kézi | hangcsere újrarenderelés nélkül |
| `post-extra` | kézi | utólagos posztolás további platformra |
| `voice-test`, `account-check`, `tg-debug` | kézi | hangpróba, Upload-Post fiókok, Telegram diagnosztika |

Kézi indítás: `gh api -X POST repos/ferzi3dprint/social-video-auto/actions/workflows/<fájl>/dispatches -f ref=main [-f 'inputs[x]=y']`.
Posztolást (force) **csak Csongor kifejezett kérésére** szabad kézzel indítani.

### Ismert buktatók
- GitHub `schedule` nem megbízható → cron-job.org.
- Telegram: `getUpdates` `allowed_updates=["message","callback_query"]` kell; a bot nyugtázza a feldolgozott frissítéseket.
- 20 párhuzamos GitHub-gép a limit → render 16 szeleten.
- GitHub ÁSZF: a renderelés „szürke zóna” (nem a szoftverprojekthez kapcsolódó használat) – Csongor tudja, a GitHubon marad.
- EEVEE GPU nélkül nem megy, ezért Cycles CPU + OIDN denoise, AgX.
- A Telegram bot tokenje egyszer chatbe került → javasolt `/revoke` a @BotFather-nél és secret frissítés.

---

## 7. Eddigi eredmények (2026-12-12/13)
- 1. hét: 14 videó legyártva (nm-h1-01…14) + extra „Apa legdurvább bulija” (nm-x-215-apa-buli, Bence + Apa sztorija könyv, kerti díszlet).
- Pogácsás videó: ~2 800 megtekintés <1 nap alatt; 0 komment → ezért jött a kommentre hívó zárás.
- Dashboard: https://ferzi3dprint.github.io/social-video-auto/ (GitHub Pages bekapcsolva kell legyen: Settings → Pages → gh-pages /root).

---

## 8. Tervek / nyitott feladatok
- **Jövő heti 14 téma** a hét közepéig (a sor dec. 19-ig elég); a dashboard számai alapján, karácsonyi ajándék-szál, sorozatérzés, kommentre hívó zárás a forgatókönyvben.
- **Napi poszt marad 2**; később esetleg 3. poszt csak TikTok/YouTube-ra.
- **Több sorozat, külön Upload-Post profilokkal** (profilonként 4 platform; a Basic keretébe belefér) – új sorozatnak saját `config/series/*.yaml`, saját `upload_post_user`. Profil létrehozható API-val (`/api/uploadposts/users`), a fiókokat Csongor köti be.
- **Ferzi 3D** (új, külön projekt – külön Telegram-bot kell): Csongor klónozott hangján beszélő mini-Csongor figura mutatja be a 3D modelljeit
  (a modell szépen renderelve forog/lebeg), vicces szöveggel. **Angol** fő változat (új angol Ferzi 3D fiókok), a meglévő magyar Ferzi oldalra
  ugyanabból a renderből magyar hangsávos változat. Cults3D/MakerWorld feltöltés: nincs használható hivatalos feltöltő API →
  Claude in Chrome-mal Csongor saját böngészőjében, jóváhagyás után (gép bekapcsolva kell). Nyitott kérdések: bot token, Voice ID,
  fotók a figurához, logó/színek, díszlet, fájlformátumok, valódi nyomatfotók (MakerWorld kéri), licenc/ár, humor szintje, gyakoriság.
- **Domainek**: minden oldalnak külön domain (nem aldomain), Netlifyon hostolva; Cloudflare Registrar (at-cost, .com ~10 USD/év). Lista egyeztetendő.
- Egyéb: NER Hősök sorozat, „káromkodós” sorozat (enyhe, pittyegve), háttérzene (`assets/music/<sorozat>.mp3`), a széles csoportkép javítása, saját termékdemó GLB-ből.

---

## 9. Ferzi 3D – Cults3D és MakerWorld modellfeltöltés + bemutatóvideók (TERV, még nincs megépítve)

### A cél
Csongor (Ferzi 3D) saját 3D-nyomtatható modelljeit (STL/3MF) **ne neki kelljen kézzel feltöltenie és kitöltenie**
a Cults3D-re és a MakerWorldre (ezt kifejezetten utálja), és minden modellhez készüljön egy vicces bemutatóvideó is.
Ez **külön projekt**, **külön Telegram-bottal** (nem a Nagyi meséi botja).

### Amit megvizsgáltunk (2026-12-13)
- **MakerWorld (Bambu Lab):** nincs hivatalos API; a feltöltés a weboldalon történik (fájlok + valódi nyomatfotó borítónak,
  név, kategória, licenc, leírás, opcionálisan Bambu Studio 3MF nyomtatási profil). Van nem hivatalos, visszafejtett API
  (Cloudflare-védett) – **nem használjuk**, fióktiltás kockázata miatt.
- **Cults3D:** van GraphQL API, de elsősorban a katalógus megjelenítésére (a 3D-fájlokhoz nem ad hozzáférést); a „Share on Create”
  funkcióhoz a Cults ügyfélszolgálatának kézi jóváhagyása kell. Teljes, fájlokkal együtt automatikus feltöltésre nem alkalmas.
- **Következtetés:** az automatizálás **böngészőn keresztül** megy: Claude a **Claude in Chrome** bővítménnyel Csongor saját
  Chrome-jában (ahol be van jelentkezve mindkét oldalra) tölti ki az űrlapokat és tölti fel a fájlokat – mintha ő kattintgatna.
  Feltétel: a gépe be van kapcsolva, Chrome nyitva, a bővítmény fut. Ütemezhető fix időpontra (pl. heti egyszer, vasárnap este),
  ilyenkor az összegyűlt modellek egyszerre mennek fel. Az első alkalommal együtt kell végigmenni az űrlapokon.

### A tervezett folyamat
1. Csongor elküldi a modellt (STL/3MF/STEP) + pár szóban, mi az (és lehetőleg 1 telefonos fotót a kinyomtatott darabról – a MakerWorld valódi nyomatfotót kér borítónak).
2. Claude elkészíti a csomagot: 4–6 termékkép Blenderben + forgó/lebegő termékvideó, angol (és magyar) cím, leírás, címkék, kategória,
   nyomtatási beállítás-javaslat, licenc/ár-javaslat.
3. A csomag az új Ferzi 3D Telegram-botra megy jóváhagyásra (Mehet / Nem kell).
4. Jóváhagyás után Claude in Chrome-mal feltölti a Cults3D-re és a MakerWorldre, majd visszaküldi a linkeket.
5. Ugyanabból a renderből bemutatóvideó készül, és az Upload-Poston keresztül kimegy a Ferzi 3D social fiókokra.

### A bemutatóvideó koncepciója
- **Mini-Csongor figura** (a Nagyi meséi figura-stílusában), **Csongor saját, ElevenLabs-szal klónozott hangján** beszél,
  vicces, laza szöveggel mutatja be a modellt.
- A **3D modell szépen renderelve** forog és lebeg a jelenetben (nem figura-stílusban, hanem rendes termékrender).
- Díszlet-ötlet: műhelyasztal 3D nyomtatóval a háttérben (egyeztetendő).
- **Nyelv:** angol hang + angol felirat a fő (nemzetközi) változat – a 3D nyomtatás nemzetközi rés, a Cults/MakerWorld közönsége is főleg külföldi.
  Angol hang + magyar felirat keverését elvetettük. Ugyanabból a renderből automatikusan **magyar hangsávos változat** is készül (revoice-szal).
- **Csatornák:** új, külön **angol Ferzi 3D** fiókok (javasolt név pl. ferzi3d) – külön Upload-Post profil; a meglévő **magyar Ferzi oldal**
  (eddig magyar videók) marad magyar és a magyar változatot kapja (külön profil, ha még nincs bekötve). Nyelvkeverés egy fiókon nem jó az algoritmusnak.

### Ami még kell Csongortól (nyitott kérdések, mielőtt építünk)
1. Új Telegram-bot a @BotFather-nél (pl. Ferzi3D_Bot); token a GitHub Secretsbe `FERZI_TELEGRAM_BOT_TOKEN` néven, utána „hello” a botnak (chat ID-hoz).
2. Saját hang klónozása: ElevenLabs Instant Voice Clone (Starterben benne van), 1–3 perc tiszta, laza beszéd → Voice ID.
3. 2–3 fotó magáról (szemből, oldalról) vagy leírás a mini-figurához; Ferzi 3D logó és márkaszínek.
4. Díszlet-elképzelés.
5. Modellfájlok formátuma; render-kinézet (nyomtatott PLA-hatás vagy szép termékfotós).
6. Valódi nyomatfotó modellenként (MakerWorld).
7. Licenc és ár a Cultson (ingyenes/fizetős, modellenként vagy alapszabály).
8. Humor szintje (belefér-e enyhe káromkodás pittyegve).
9. Gyakoriság (hány modell/hét) – ettől függ a render-terhelés és az ElevenLabs keret.
10. Upload-Post: az új angol (és magyar) Ferzi 3D fiókok bekötése (Claude létrehozza a profilt és küldi a bekötő linket).

---

## 10. Weboldalak: mérés és statisztika (MINDEN weboldalra érvényes szabály)

**Szabály:** minden weboldalunk (Nagyi meséi, Ferzi 3D, a később jövők is) ugyanazt a mérést kapja, és az adatai bekerülnek
a vállalkozás dashboardjába. A cél: lássuk, hány látogató jön, honnan, hol esnek ki, és mennyi rendelés lesz – ebből döntjük el, min kell optimalizálni.

**Mérés az oldalon** (a Nagyi meséi `web/nagyimesei/index.html` `track()` függvénye a minta):
`page_view` (hivatkozóval), `source` (UTM), `time_10s/30s/60s/180s` (csak látható lapnál), `scroll_25/50/75/100`,
`section_<id>` (szakasz látszott; hosszú szakasznál `rootMargin: 0px 0px -45% 0px`), `hero_order`, `form_start`, `leave` („mp / max görgetés %”),
plusz oldal-specifikus műveletek (demó, tervező, ajándékdoboz stb.). Az események az oldal Google Sheetjébe mennek (Apps Script, `Események` fül:
Időpont, Munkamenet, Esemény, Részlet, Oldal); a rendelések a saját fülükre, a munkamenet-azonosítóval együtt.

**Bekötés a dashboardba:**
1. Önálló Apps Script: `tools/apps_script/weboldal_statisztika.gs` (szkripttulajdonságok: `SHEET_ID`, `KEY`; webalkalmazás, Végrehajtás: Én, Hozzáférés: Bárki).
   Személyes adatot nem ad ki (név, e-mail, telefon, cím, üzenet, ajándék-címzett kiszűrve; az e-mail címeket a részletből is kitörli).
2. GitHub Secret (Csongor állítja be): `<OLDAL>_STATS_URL`, `<OLDAL>_STATS_KEY`; `web/<oldal>.site.json` → `"stats_env": "<OLDAL>"`; a workflow env-be felvenni.
3. `pipeline/webstats.py` számol: látogatás, visszafordulás, tölcsér (megérkezett → 10 mp+ → görgetett → terméket nézte → ajánlatig → űrlap → rendelés),
   források (UTM / hivatkozó) minőséggel, szakaszok elérése, időtartam, műveletek, napi bontás, javaslatok. Az előnézet (`social-video-auto` az útvonalban) és a localhost ki van szűrve.
4. Az eredmény **csak a titkosított dashboardba** kerül (nyilvános repóba, `stats/latest.json`-ba nem), plusz egy sor a napi Telegram-összesítőbe.

Nagyi meséi: `NAGYIMESEI_STATS_URL` / `NAGYIMESEI_STATS_KEY` (stats.yml). Ferzi 3D: ugyanígy a saját dashboardjába, amikor a webshop élesedik.

### Keresőoptimalizálás (SEO) – MINDEN weboldalra érvényes szabály
Cél: hirdetés nélkül, ingyenes keresési forgalom (Google, Bing és a többi kereső). Minden oldalnál:
- **Technikai alapok:** kulcsszavas `<title>` (≤ 70 karakter) és `description` (≤ 160), `canonical`, `robots: index,follow`, OG-címkék,
  JSON-LD (Organization, WebSite, Product/Offer – előrendelésnél `PreOrder`, FAQPage a GYIK-ből; aloldalakon Article + BreadcrumbList).
  Kitalált vélemény/értékelés (aggregateRating) TILOS. `sitemap.xml` + `robots.txt` (a családi/belső részek tiltva), `logo.png`.
- **Kereshető aloldalak** a valós keresésekre (pl. „ajándék nagymamának”, „kérdések nagyszülőknek”), egyedi, őszinte tartalommal,
  belső linkekkel a főoldalra és egymásra; a főoldal láblécéből is linkelve. Generátor: `tools/seo/<oldal>_oldalak.py` (a tartalmat ott kell szerkeszteni).
- **Mérés az aloldalakon is** (ugyanaz az Apps Script végpont; munkamenet `sessionStorage`-ban, így az aloldal → főoldal út egy látogatás);
  `seo_cta` = aloldalról tovább a termékhez. A dashboard „Melyik oldalra érkeznek?” táblája mutatja, mennyit hoznak a keresők.
- **Bejelentés a keresőknek:** élesítéskor a `pipeline/web.py` automatikusan küldi a sitemap URL-jeit az IndexNow-nak (Bing, Yandex, Seznam, Naver…)
  – kell: `web/<oldal>.site.json` → `indexnow_key` + `web/<oldal>/<kulcs>.txt`. Google: Search Console (Csongor egyszer hitelesít, sitemap beküldve);
  Bing Webmaster Tools a Search Console-ból importálható.
- Az előnézet (GitHub Pages) mindig `noindex` (a `publish_preview` átírja), a canonical az éles címre mutat.
- Domain-csere esetén: Netlify 301-es átirányítás a régi címről, canonical/sitemap/site.json url frissítése, Search Console-ban címváltozás.

### Organikus elérés – teljes csomag (2026-12-14)
- **Heti cikkek:** ütemezett Claude-feladat „Nagyi meséi – heti SEO-cikkek” (kedd 10:13, Budapest): 2 új cikk JSON-ban a `tools/seo/cikkek/`-be,
  generátor futtatása, push → Telegram-előnézet → Csongor élesít. Ünnepi oldalak 6–8 héttel előre (nőnap, húsvét, anyák napja, apák napja, karácsony).
- **Tudástár:** `/tudastar/` minden cikkel; a főoldal lábléce a fő aloldalakra és a tudástárra linkel (a generátor írja).
- **AI-keresők:** `llms.txt` a gyökérben (tények, árak, linkek) – frissítsd, ha az ár/szállítás változik.
- **Megosztás:** előrendelés után „Elküldöm a testvéremnek” (`utm_source=ajanlas&utm_medium=koszono`), a meglévő megosztó gombok `utm_medium=megosztas`.
- **Pinterest:** `pipeline/publish.py` – ha a sorozat yaml-jében van `pinterest_board_id`, a videó Pinterestre is kimegy, a pin a `site_url`-re mutat
  (`utm_source=pinterest`). Feltétel: Pinterest-fiók bekötve az Upload-Post `default` profiljába.
- **Bio-linkek UTM-mel** és **PR-csomag** (célpontok + levélminták): Drive, „Nagyi meséi – PR és hivatkozás-szerzési csomag”.
- Források a dashboardon: Meta-hirdetés, Instagram/TikTok/YouTube/Facebook (bio/oldal), Pinterest, Google-keresés, Bing…, Ajánlás, Sajtó / cikk, Közvetlen.

### Folyamatok (2026-12-14)
- **Hibafigyelés** (`pipeline/health.py`): minden statisztika-futáskor (naponta 2×, posztolás után) ellenőrzi a főoldalt, 3 aloldalt és az előrendelő
  Apps Script végpontot (`?count=1`); hiba esetén 🚨 Telegram-üzenet.
- **Heti összefoglaló**: hétfőn a déli statisztika-futás egy üzenetben küldi a hetet (videók, weboldal 7 nap tölcsérrel, források, legnagyobb kiesés, javaslat).
  A Meta-költés nincs benne (az Adspirer csak a Claude-munkamenetből érhető el).
- **Hírlevél**: a `tools/apps_script/weboldal_statisztika.gs` része (ugyanaz a projekt, mint a statisztika-végpont). Címzettek: 50 kérdés + „értesítést kérek”,
  és az előrendelők hírlevél-pipával; leiratkozók kizárva. Tartalom: `hirlevel/nagyimesei/aktualis.json` (id, subject, html, kuldheto).
  **Csak `"kuldheto": true` esetén megy ki, és ezt Claude csak Csongor jóváhagyása után állítja át.** Napi 10 órás időzítő (`beallitas()`), egy címzett egy levelet egyszer kap.
  Új levél = új `id`. Gyakoriság: havonta 1–2, ünnepek előtt.
- **Karácsonyi utolsó napok**: dec. 18–24. között a lap tetején automatikus „Még nem késő: ma kinyomtathatod” sor.

## 11. Házi CRM (központi rendszer minden vállalkozáshoz)
Webapp: https://ferzi3dprint.github.io/crm/ · forrás: `ferzi3dprint/ferzi3dprint.github.io` repó `crm/` mappa (leírás: `crm/README.md`).
Motor: Google Apps Script + „Házi CRM” Google Sheet Csongor fiókjában. Ez a repó a `pipeline/crm.py`-val küldi a Nagyi meséi napi mutatóit
(secretek: `CRM_URL`, `CRM_KEY`). Új vállalkozás/projekt mindig a CRM-be is kerüljön (Vállalkozások), fontos dátum a Naptárba, teendő a Feladatokba.

**Hogyan kerül be teendő/időpont bármelyik beszélgetésből (MINDEN beszélgetés így csinálja):**
1. **CRM-postaláda (elsődleges):** privát repó `ferzi3dprint/crm-inbox`. Tegyél egy `inbox/<ÉÉÉÉ-HH-NN>-<téma>.json` fájlt (formátum: a repó `README.md`-je),
   pushold a main ágra → a GitHub Action pár percen belül betölti a CRM-be, a @ferencziCrm_bot jelzi. Ha a beszélgetésnek nincs hozzáférése, csatolja a repót (add_repo, push).
2. **Tartalék:** ugyanezt a JSON-t (a `forras` mező nélkül is jó) Csongor beilleszti a CRM-ben: Több → Beállítások → „Csomag betöltése”.
A CRM motorját (script.google.com) a beszélgetések nem érik el, és a KEY-t nem kapják meg – ez szándékos. Ügyfél személyes adata nem mehet a postaládába.
CRM Sheet: „Ferenczi CRM” a Ferzi 3D Google-fiókban; Telegram-bot: @ferencziCrm_bot. Rendszeres naptár: hétfő 19:00 heti áttekintés, 19:30 Nagyi videótémák,
20:15 Ferzi ötletelés; kedd 19:00–20:00 heti SEO (Nagyi, Ferzi, Smart Drobe); havonta 1-jén pénzügyi zárás.
