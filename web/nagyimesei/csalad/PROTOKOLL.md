# Nagyi meséi – USB-protokoll (könyv ↔ családi oldal)

A könyv USB-n **soros eszközként (CDC)** jelentkezik be, a családi oldal a böngésző
**Web Serial** felületén beszél vele (Chrome/Edge számítógépen, Chrome Androidon).

- USB VID: `0x2E8A` (Raspberry Pi – az RP2350-Zero alapértéke)
- Sebesség: a CDC-nél mindegy, az oldal 115200-at állít be
- Minden üzenet **egy sor JSON**, `\n`-nel lezárva (UTF-8)
- Minden parancsra **pontosan egy válaszsor** jön: `{"ok":true,...}` vagy `{"ok":false,"err":"..."}`
- Bináris adat **base64**-ben, legfeljebb 3072 bájtos darabokban (≈4 KB szöveg)
- A könyv soronként legfeljebb 8 KB-ot fogadjon

## Tárolás az SD-kártyán

```
/MESEK/<qid>-<n>.wav       a nagyi válaszai – 16 kHz, mono, 16 bit PCM (n = 1, 2, … ha többször válaszol)
                           Írás közben <…>.wav.part; áramszünet után a könyv helyreállítja.
/MESEK/_konyv.json         a könyv állapota (lásd Pendrive mód)
/nm/id.txt                 a könyv sorozatszáma, pl. NM-1A2B3C4D (első indításkor a chip egyedi ID-jából)
/nm/family.txt             a család azonosítója (az első szinkronkor)
/nm/q/<qid>.json           {"id","kind","text","who","order","from","bump"}
/nm/q/<qid>.wav            a kérdés hangja (opcionális): a család felmondta, vagy az oldal AI-hangon
                           felolvastatta – 16 kHz, mono, 16 bit PCM. Ha nincs, a könyv csak kiírja.
/nm/q/<qid>.read           üres jelzőfájl: az üzenetet a könyv már felolvasta
/nm/meta/<fájl>.json       felvételenként: {"file","q","ts","sec","bytes","synced"}
/nm/chime.wav              a Családi hang (opcionális), 16 kHz mono, legfeljebb 5 mp
/nm/settings.json          a családi menü beállításai     /nm/state.json   az ütemezés állapota
```

A felvételek a látható `MESEK` mappában vannak (nem a rejtett `nm`-ben), hogy pendrive-módban
– iPhone Fájlok alkalmazásában is – közvetlenül elérhetők legyenek.

`qid` = a kérdés UUID-ja az adatbázisból (36 karakter).

## Parancsok

### `hello` – ki vagy?
```json
→ {"cmd":"hello"}
← {"ok":true,"id":"NM-1A2B3C4D","fw":"0.6.0","fw_slot":2088960,"free":3712000000,"total":3880000000,"q":4,"r":2,"chime":"9f3a1c2b",
   "settings":{"mode":"Kérdező","freq":"Hetente","day":"Vasárnap","time":"10:00","retry":"3 óra múlva",
               "after":"Mesedoboz lesz","chime":"Harang","volume":"3","rate":"Lassú","maxrec":"5 perc",
               "light":"Be","quiet":"21:00–8:00"}}
```
`settings` = a könyv **családi menüjének** állapota (a felső lap alatt, a forgatógombbal állítható),
pontosan a menüben látható szövegekkel. `chime` = a könyvön lévő Családi hang CRC-32-je (üres, ha nincs). `fw_slot` = a programfrissítéshez használható flash-partíció mérete bájtban (0: a könyvre még nem került fel a partíciós tábla, lásd lent). A beállítás **csak a könyvön** módosítható; a családi oldal
megjeleníti, hogy a távol élő családtagok is lássák.

**Ütemezés a könyvön:** a könyv a menü szerinti gyakorisággal (`freq`, `day`, `time`) tesz fel egy-egy
új kérdést, `order` szerinti sorrendben. A dátumos kérdések (`from`) a saját napjukon
soron kívül kerülnek elő, a rendes ütemezést nem tolják el. A `quiet` időszakban nem jelez.

### `list` – mi van rajtad?
```json
→ {"cmd":"list"}
← {"ok":true,
   "questions":[{"id":"<qid>","kind":"question","audio":412844,"from":0,"answered":true}, ...],
   "recordings":[{"file":"<qid>-1.wav","q":"<qid>","bytes":1923044,"sec":60.1,"ts":1762250000,"synced":false}, ...]}
```
`ts` = a felvétel ideje Unix-másodpercben (az RTC-ből). Üzenetnél (`kind:"message"`) az `answered` azt jelenti,
hogy a könyv már felolvasta. Ha nagyon sok elem van, a könyv
lapozhat: `{"cmd":"list","page":1}` → `"more":true`.

### `q_put` → `q_chunk` × N → `q_commit` – kérdés feltöltése
```json
→ {"cmd":"q_put","id":"<qid>","kind":"question","text":"Hogyan ismerkedtetek meg?","who":"Kati","order":3,"from":1762819200,"audio":412844,"crc":"9f3a1c2b"}
← {"ok":true}
→ {"cmd":"q_chunk","id":"<qid>","seq":0,"data":"UklGRi..."}
← {"ok":true,"seq":0}
   … amíg a teljes hang át nem ment (seq 0,1,2,…; minden darab 3072 bájt, az utolsó kevesebb)
→ {"cmd":"q_commit","id":"<qid>"}
← {"ok":true,"crc":"9f3a1c2b"}
```
- `kind` = `question` (kérdés: a nagyi válaszol rá) vagy `message` (üzenet a nagyinak: csak felolvassa, nincs felvétel,
  felolvasás után a kijelzőn marad 30 mp-ig, aztán „felolvasva”). Ha hiányzik: `question`.
- `audio` = a WAV mérete bájtban, 0 ha nincs felmondott hang (ilyenkor nincs `q_chunk`). Az AI-hang tempóját az oldal a
  könyv `rate` beállításához igazítja (Lassú / Normál); a könyv nem lassít magától.
- `order` = a kérdezés sorrendje (kisebb előbb)
- `from` = Unix-idő (0 = nincs dátum). Ha meg van adva, a könyv a kérdést **pontosan azon a napon**,
  a családi menüben beállított időpontban teszi fel, a sor elé véve – akkor is, ha az nem rendes
  kérdezőnap. Csendes időben megvárja annak végét; ha aznap ki volt kapcsolva, a következő
  bekapcsoláskor azonnal felteszi. A dátum nélküli kérdések a menü szerinti gyakorisággal jönnek.
- `crc` = CRC-32 (IEEE) a teljes WAV-ra, kisbetűs hexában; a könyv `q_commit`-nál ellenőrzi
- A könyv a fájlokat ideiglenes néven írja (`<qid>.tmp`), és csak `q_commit` után nevezi át,
  így megszakadt átvitel nem hagy félkész kérdést
- Ha a kérdés már létezik, felülírja

### `q_del` – kérdés levétele
```json
→ {"cmd":"q_del","id":"<qid>"}
← {"ok":true}
```
A kérdéshez tartozó **felvételeket nem törli** (azok a nagyi hangjai).

### `rec_get` – felvétel letöltése darabokban
```json
→ {"cmd":"rec_get","file":"<qid>-1.wav","off":0,"len":3072}
← {"ok":true,"data":"UklGRi...","eof":false}
```
Az oldal addig kéri `off += len` lépésekkel, amíg `eof` igaz nem lesz.

### `rec_ack` – a felvétel biztonságban van a felhőben
```json
→ {"cmd":"rec_ack","file":"<qid>-1.wav"}
← {"ok":true}
```
A könyv a felvétel metaadataiban (`/nm/meta/<fájl>.json`) „feltöltve” jelet ad neki. Feltöltött felvételt a könyv csak akkor töröl
magától, ha elfogy a hely – a legrégebbi feltöltöttekkel kezdve. Fel nem töltöttet soha.

### `chime_put` → `chime_chunk` × N → `chime_commit` – Családi hang feltöltése
```json
→ {"cmd":"chime_put","audio":96044,"crc":"1b2c3d4e"}
← {"ok":true}
→ {"cmd":"chime_chunk","seq":0,"data":"UklGRi..."}
← {"ok":true,"seq":0}
→ {"cmd":"chime_commit"}
← {"ok":true,"crc":"1b2c3d4e"}
```
A könyv `/nm/chime.wav` néven menti (ideiglenes fájlon át, CRC-ellenőrzéssel). Akkor szól, ha a menüben a
Jelzőhang = Családi hang; ha nincs fájl, a Harang szól helyette.

### `chime_del` – Családi hang törlése
```json
→ {"cmd":"chime_del"}
← {"ok":true}
```

### `time` – óra beállítása (minden szinkronkor)
```json
→ {"cmd":"time","unix":1762250000}
← {"ok":true}
```

### `fw_put` → `fw_chunk` × N → `fw_commit` → `fw_apply` – programfrissítés
```json
→ {"cmd":"fw_put","size":705536,"crc":"b22d4293","version":"0.6.0"}
← {"ok":true}                                            (vagy fw_old / fw_no_slot / full)
→ {"cmd":"fw_chunk","seq":0,"data":"<base64, 3072 bájt>"}
← {"ok":true,"seq":0}
→ {"cmd":"fw_commit"}
← {"ok":true,"crc":"b22d4293","version":"0.6.0"}       (vagy crc / fw_format / fw_not_ours / fw_old / fw_size)
→ {"cmd":"fw_apply"}                                    (5–10 mp; az oldal 90 mp-ig vár)
← {"ok":true,"version":"0.6.0","reboot":true}           (vagy fw_write / fw_verify / fw_none)
```
A fájl a szokásos `nagyi_mesei.uf2` (a családi oldal `firmware/latest.json`-ja mondja meg, melyik a legújabb).
A könyv a `/nm/update.uf2`-be menti, és a `fw_commit`-nál ellenőrzi:
- a CRC-32-t;
- az UF2 blokkjait (RP2350 család, sorszámok, növekvő címek);
- a program saját jelölőjét (`NMFW1:<verzió>`), így csak a Nagyi meséi programja telepíthető;
- hogy a verzió újabb-e a futónál.

A `fw_apply` a **nem futó** flash-partícióba írja a programot, visszaolvassa, aztán újraindul („próbaindítás”).
Az új program csak akkor véglegesíti magát, ha rendben elindult; ha nem (áramszünet, lefagyás), a gyári betöltő
a régi programot indítja. Újraindulás után a soros port újra megjelenik; az oldal magától újracsatlakozik, és a `hello`
`fw` mezőjéből látja, beállt-e az új verzió.

**Pendrive-módban:** a `frissites.uf2` a meghajtó gyökerébe másolva kihúzáskor/kiadáskor ugyanígy települ.

### `q_order` – a kérdés helye a sorrendben (0.8.0)
```json
→ {"cmd":"q_order","id":"gyari-10","order":999000}
← {"ok":true}                (vagy not_found)
```
Csak a sorszám változik, a hang és a szöveg marad. A „sor végére került” számláló nullázódik, mert a család ide tette.
A `list` (és a `_konyv.json`) minden kérdésnél visszaküldi az `order`-t; a családi oldal a sorrend-értéke × 1000-rel veti össze,
és ahol eltér, `q_order`-t küld. Pendrive-módban a csomag fejlécében: `"order":[{"id":"gyari-10","order":999000}]`.

### `family` – a könyv a családhoz kötése (0.9.0)
```json
→ {"cmd":"family","id":"<család azonosítója>"}
← {"ok":true}                (vagy other_family: a könyv egy másik családé – előbb gyári állapot kell)
```
A `hello` válaszában a `family` mező mutatja, melyik családhoz tartozik a könyv (`null`: gyári állapotú, bárki átveheti).

### `factory_reset` – gyári állapot (0.9.0)
```json
→ {"cmd":"factory_reset","id":"NM-1A2B3C4D"}       (az id a könyv azonosítója: véletlen törlés ellen)
← {"ok":true,"q":52}
```
Töröl minden mesét, kérdést, beállítást, a családi jelzőhangot és a család hozzárendelését. Az azonosító és a gyári hangok
(`/nm/gyari`) maradnak, az 52 gyári kérdés visszakerül. A családi oldal csak akkor küldi, ha minden mese már fent van.

## Gyári alapkérdések

Új (vagy formázott) kártyán a könyv magától felírja az 52 gyári kérdést: azonosítójuk `gyari-01` … `gyari-52`,
sorszámuk (`order`) 1001000-től (a családi oldal 1001-es sorrend-értéke × 1000). A `list` ugyanígy mutatja őket, mint a többit (`audio:0`, ha a kártyán nincs mellettük hang).
A családi oldalon ezek a kérdések a `factory_id` mezővel kapcsolódnak a könyvhöz: a könyvre küldött `id` náluk a gyári azonosító,
a saját kérdéseknél a sor azonosítója. Az új saját kérdések alapból a gyáriak elé kerülnek; a család bármelyiket átrendezheti (`q_order`).
Ha a könyvön lévő gyári kérdés változatlan és van hangja, az oldal nem küldi fel újra (csak megjelöli, hogy rajta van).

## A szinkron sorrendje (az oldal ezt csinálja)

1. `hello` → a könyv azonosítása, első alkalommal a családhoz kötése
2. `time` → a könyv órájának beállítása
3. `list` → mi van a könyvön
4. törölt kérdések levétele (`q_del`)
5. új kérdések feltöltése (`q_put` / `q_chunk` / `q_commit`), és ha változott, a Családi hang (`chime_put` … / `chime_del`)
6. új felvételek letöltése (`rec_get`), feltöltése a család tárhelyére, majd `rec_ack`
7. a könyv adatainak frissítése (szabad hely, utolsó szinkron)

## Pendrive mód (iPhone és minden más eszköz)

A könyv USB-n **egyszerre** jelentkezik be soros eszközként (CDC) és **háttértárként (MSC)**,
„NAGYIMESEI” kötetnévvel. iPhone-on a Fájlok alkalmazásban, számítógépen meghajtóként látszik.

**Az SD-kártyát egyszerre csak egy fél használhatja:**
- Amíg a telefon/gép csatlakoztatva tartja a meghajtót, a firmware **nem ír** az SD-re
  (nincs felvétel, a kijelzőn: „Csatlakoztatva – most ne húzd ki”).
- Ha soros `hello` érkezik, a firmware „nincs lemez” állapotot jelez az MSC-n (a gép leválasztja
  a meghajtót), és csak utána szolgálja ki a soros parancsokat.
- Kihúzáskor / kiadáskor a firmware újra csatolja a fájlrendszert, és feldolgozza a beérkezett csomagot.

**Amit a meghajtó mutat:**
```
NAGYIMESEI/
  MESEK/
    _konyv.json            a könyv állapota (a csatlakoztatás pillanatában frissítve)
    <qid>-<n>.wav          a nagyi válaszai (16 kHz, mono, 16 bit)
  kerdesek.nmq             ← ide másolja a család a letöltött csomagot (a gyökérbe)
```
`/nm/` belső mappa – rejtett attribútummal, hogy a Fájlokban ne zavarjon.

**`_konyv.json`** – ugyanaz, mint a `hello` + `list` válasza együtt:
```json
{"id":"NM-1A2B3C4D","fw":"0.4.0","family":"<család uuid vagy null>","free":3712000000,"total":3880000000,"time":1762250000,"chime":"1b2c3d4e","settings":{…},
 "questions":[{"id":"<qid>","kind":"question","audio":412844,"from":0,"answered":true}],
 "recordings":[{"file":"<qid>-1.wav","q":"<qid>","bytes":1923044,"sec":60.1,"ts":1762250000,"synced":false}]}
```

**`kerdesek.nmq`** – egyetlen fájl, formátum `NMQ1`:
```
bájt 0–3   "NMQ1"
bájt 4–7   N = a fejléc hossza (uint32, little-endian)
bájt 8…    N bájt UTF-8 JSON fejléc
utána      a felmondott kérdések WAV-jai egymás után (a fejléc audio_off / audio_len szerint)
```
Fejléc:
```json
{"v":1,"family":"<család uuid>","device":"NM-1A2B3C4D vagy null","time":1762250000,
 "put":[{"id":"<qid>","kind":"question","text":"…","who":"Kati","order":3,"from":0,"audio_off":0,"audio_len":412844,"crc":"9f3a1c2b"}],
 "del":["<qid>", …],
 "ack":["<qid>-1.wav", …],
 "chime":{"off":412844,"len":96044,"crc":"1b2c3d4e"},     ← opcionális: a Családi hang (a WAV-ok után)
 "chime_del":true}                                          ← opcionális: a Családi hang törlése
```
A firmware feldolgozása kihúzás után:
1. `family`: ha a könyvnek még nincs családja (`/nm/family.txt` hiányzik), elmenti; ha más, a
   csomagot **elutasítja** („Ez a csomag egy másik családé”).
2. `device`: ha nem null és nem a könyv saját azonosítója → elutasítja. (Egy családnak több könyve is lehet –
   pl. mama és papa –, ezért az oldal mindig annak a könyvnek a csomagját készíti, amelynek a fájljait utoljára
   beolvasta, és a `device` mezőt kitölti.)
3. `time` → az óra beállítása.
4. `del` → kérdések levétele (a felvételek maradnak).
5. `put` → kérdések mentése; a hang CRC-32-jét ellenőrzi, hibánál az adott kérdést kihagyja.
6. `ack` → a felsorolt felvételek „feltöltve” jelzést kapnak (`/nm/meta/<fájl>.json`, `synced:true`).
6b. `chime` → a Családi hang mentése CRC-ellenőrzéssel; `chime_del` → törlése.
7. A `kerdesek.nmq`-t törli, a `_konyv.json`-t frissíti, és a kijelzőn kiírja: „3 új kérdés érkezett”.

## Hibakódok (`err`)

`bad_json`, `unknown_cmd`, `no_sd`, `full`, `not_found`, `crc`, `seq`, `busy` (épp felvétel megy).
Programfrissítés: `fw_old` (nem újabb), `fw_format` (sérült UF2), `fw_not_ours` (nem a Nagyi meséi programja), `fw_size`,
`fw_no_slot` (nincs partíciós tábla: egyszer gyárilag kell telepíteni), `fw_write`, `fw_verify`, `fw_none`.
Család: `other_family` (a könyv egy másik családé).
