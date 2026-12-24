"""Nagyi meséi – kereshető aloldalak, sitemap.xml és robots.txt generálása.
Futtatás:  python tools/seo/nagyimesei_oldalak.py   →  web/nagyimesei/<slug>/index.html, sitemap.xml, robots.txt
Új oldal: vegyél fel egy elemet a PAGES listába. A tartalom kézzel írt, ezért a módosítást itt végezd, ne a kész HTML-ben."""
import datetime as dt
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = os.path.join(ROOT, "web", "nagyimesei")
BASE = "https://nagyimesei.netlify.app"
TODAY = dt.date.today().isoformat()
# a mérés végpontja: a főoldal szkriptje 2026-12-17 óta külön fájlban van (js/oldal.js)
ENDPOINT = next(m.group(1) for f in ("index.html", os.path.join("js", "oldal.js"))
                if os.path.exists(os.path.join(SITE, f))
                for m in [re.search(r'endpoint:\s*"([^"]+)"', open(os.path.join(SITE, f), encoding="utf-8").read())] if m)
PRICE = "56 125 Ft"
E = html.escape


def gyari(n=50):
    s = open(os.path.join(SITE, "csalad", "gyari.js"), encoding="utf-8").read()
    data = json.loads(s[s.index("["): s.rindex("]") + 1])
    return sorted(data, key=lambda q: q["order"])[:n]


def fig(img, alt, cap=None):
    return (f'<figure class="pic"><img src="../album/{img}-1080.webp" srcset="../album/{img}-640.webp 640w, ../album/{img}-1080.webp 1080w" '
            f'sizes="(max-width:760px) 92vw, 720px" width="1080" height="1080" loading="lazy" decoding="async" alt="{E(alt)}">'
            f'<span class="tag">Látványterv</span>{f"<figcaption>{E(cap)}</figcaption>" if cap else ""}</figure>')


CTA = (f'<aside class="cta-box"><h2>Nagyi meséi: a könyv, ami kérdez</h2>'
       f'<p>Hetente feltesz egy kérdést, egy nagy gombbal válaszolni lehet, és a válasz az ő hangján marad meg. Internet és okostelefon nélkül.</p>'
       f'<p class="price"><b>{PRICE}</b> · az előrendelés ingyenes, most nem kell fizetni · szállítás 2027 tavaszán</p>'
       f'<p><a class="btn" data-cta href="../?utm_source=seo&utm_medium=aloldal#elorendeles">Megnézem és előrendelem</a> '
       f'<a class="btn ghost" data-cta href="../kerdesek-nagyszuloknek/">50 kérdés nagyszülőknek</a></p></aside>')

PAGES = [
 {"slug": "ajandek-nagymamanak", "short": "Ajándék nagymamának", "title": "Ajándék nagymamának, ami nem kerül a fiókba | Nagyi meséi",
  "desc": "Személyes ajándék nagymamának: egy könyv formájú doboz, ami hetente kérdez, és megőrzi a meséit az ő hangján. Karácsonyra nyomtatható ajándékkártyával.",
  "h1": "Ajándék nagymamának, ami nem kerül a fiókba",
  "lead": "A legtöbb nagymama azt mondja, neki nem kell semmi. Amire mégis vágyik: hogy figyeljenek rá, és hogy a története ne vesszen el.",
  "body": [
   ("Miért nehéz ajándékot venni nagymamának?", "Van már bögréje, sála és fényképkerete. A csoki két nap alatt elfogy, a virág egy hét alatt elhervad. Ami igazán örömet okoz neki, az a figyelem: amikor valaki kíváncsi arra, milyen volt fiatalon, hogyan ismerte meg a nagypapát, vagy mitől volt olyan finom a vasárnapi húsleves."),
   ("Egy ajándék, ami kérdez", "A Nagyi meséi egy könyv formájú doboz. Hetente feltesz egy kérdést, felolvassa és nagy betűkkel ki is írja. Nagymama megnyomja a nagy gombot, és elmeséli. A válasz az ő hangján marad meg a dobozon, a család pedig később meghallgathatja, leírhatja, és ha szeretné, egy év múlva nyomtatott könyvet készíttethet belőle."),
   ("Nagymamának nem kell hozzá okostelefon", "Nincs jelszó, nincs alkalmazás, nincs frissítés. A doboz konnektorról működik, internet nélkül. A kérdéseket a család írja egy közös weboldalon, és amikor meglátogatjátok, egy USB-C-kábellel átkerülnek a dobozra, a mesék pedig hozzátok."),
   ("Ha karácsonyra szánod", "A doboz 2027 tavaszán érkezik. Az előrendelés ingyenes, és mellé egy nyomtatható ajándékkártyát tervezhetsz a nagymama nevével és a ti üzenetetekkel. Ezt teheted a fa alá, a dobozt pedig az elsők között kapjátok meg."),
  ], "img": ("01-zsalya", "A Nagyi meséi könyv zsályazöld borítóval a konyhaasztalon", "Zsályazöld borító")},
 {"slug": "ajandek-nagypapanak", "short": "Ajándék nagypapának", "title": "Ajándék nagypapának: a történetei az ő hangján | Nagyi meséi",
  "desc": "Ajándék nagypapának, aki mindent elmesél, csak senki nem jegyzi le. Kérdező doboz, ami megőrzi a meséit a hangjával, internet nélkül.",
  "h1": "Ajándék nagypapának: a történetei az ő hangján",
  "lead": "Nagypapa a katonaságról, az első autójáról és a régi műhelyről mesél. Ezek a történetek egyszer csak elfogynak, ha senki nem rögzíti őket.",
  "body": [
   ("Amit a nagypapák szívesen elmesélnek", "Hol dolgozott először, hogyan építette a házat, milyen volt a falu, amikor még gyerek volt. Ezek a mesék a családi asztalnál elhangzanak, aztán elszállnak. A Nagyi meséi abban segít, hogy megmaradjanak."),
   ("Hogyan működik?", "A könyv formájú doboz hetente feltesz egy kérdést. Nagypapa megnyomja a nagy gombot, és elmondja a választ. A felvétel a dobozon marad, a család pedig a következő látogatáskor átveszi. A fedélre bármilyen név kerülhet, például „Papa meséi”."),
   ("Nem kell hozzá technikai tudás", "Nincs benne internet, nem kell beállítani, nem kell jelszó. Egy gomb van rajta, a kérdést felolvassa és nagy betűkkel ki is írja."),
   ("Előrendelés", "A doboz 2027 tavaszán érkezik. Most ingyenesen előrendelheted, és karácsonyra nyomtatható ajándékkártyát adhatsz át helyette."),
  ], "img": ("05-ejkek-geometria", "Éjkék borító mustárszínű geometrikus mintával, Papa meséi felirattal", "Éjkék borító, Papa meséi felirattal")},
 {"slug": "emlekkonyv-nagyszuloknek", "short": "Emlékkönyv nagyszülőknek", "title": "Emlékkönyv nagyszülőknek, amit ők maguk mondanak el | Nagyi meséi",
  "desc": "Hangos emlékkönyv nagyszülőknek: a kérdező doboz összegyűjti a meséiket, a család leírja és fotókat tesz mellé, a végén nyomtatott könyv is készülhet.",
  "h1": "Emlékkönyv nagyszülőknek, amit ők maguk mondanak el",
  "lead": "Egy kitöltős emlékkönyv sokszor félig üresen marad, mert leírni nehéz. Elmesélni sokkal könnyebb.",
  "body": [
   ("Miért nem marad üres?", "A kitöltős könyveknél a nagyszülőnek kell írnia, és ez fárasztó, főleg, ha a keze vagy a szeme már nem a régi. A Nagyi meséi kérdez, a nagyszülő pedig beszél. Hetente egy kérdés, egy év alatt több mint ötven történet gyűlik össze."),
   ("Hangból könyv", "A felvételeket automatikusan leírjuk, a család átnézi és kijavítja, fotókat tesz mellé. Ebből egy nyomtatott könyv készíthető, amikor szeretnétek, akár évek múlva is. A hangfelvételek közben megmaradnak, így a könyv mellett a hangja is a családé marad."),
   ("Mit kérdez?", "Gyerekkorról, iskoláról, szerelemről, munkáról, ünnepekről és receptekről. Az alapkérdések mellé a család bármikor írhat sajátot is. Ötven gyári kérdést itt meg is nézhetsz: <a href=\"../kerdesek-nagyszuloknek/\">50 kérdés nagyszülőknek</a>."),
  ], "img": ("02-zsalya-nyitva", "A Nagyi meséi kinyitva: a borító belsején családi fotó, a lapon kijelző és nagy gomb", "Kinyitva: fotó, kijelző, nagy gomb")},
 {"slug": "karacsonyi-ajandek-szuloknek", "short": "Karácsonyi ajándék szülőknek", "title": "Karácsonyi ajándék szülőknek: anyának és apának | Nagyi meséi",
  "desc": "Karácsonyi ajándék anyának vagy apának, ami évek múlva is érték: kérdező doboz, ami megőrzi a történeteiket. Ingyenes előrendelés, nyomtatható ajándékkártya.",
  "h1": "Karácsonyi ajándék szülőknek: anyának és apának",
  "lead": "A szüleinkről is kevesebbet tudunk, mint gondolnánk. Hogyan ismerkedtek meg? Mi volt az első munkájuk? Mire büszkék igazán?",
  "body": [
   ("Nem csak nagyszülőknek", "A Nagyi meséi ugyanúgy működik anyának vagy apának. A fedélre „Anya meséi” vagy „Apa meséi” kerülhet, a kérdéseket pedig ti válogatjátok. Így az unokák is megismerhetik a szüleitek történeteit, az ő hangjukon."),
   ("Mit kap, aki kibontja?", "Karácsonyra egy nyomtatható ajándékkártyát, amit az oldalon tervezhetsz meg, a nevével és a ti üzenetetekkel. A doboz 2027 tavaszán érkezik, előrendelési sorrendben."),
   ("Mennyibe kerül?", f"A doboz ára {PRICE}. Az előrendelés ingyenes, és nem kötelez vásárlásra: amikor elindul a gyártás, értesítünk, és akkor döntesz."),
  ], "img": ("04-terrakotta", "Terrakotta borító népi virág mintával, Anya meséi felirattal", "Terrakotta borító, Anya meséi felirattal")},
 {"slug": "nagyszulok-tortenetei-megorzese", "short": "A nagyszülők történeteinek megőrzése", "title": "Hogyan őrizzük meg a nagyszülők történeteit és hangját? | Nagyi meséi",
  "desc": "Gyakorlati útmutató: hogyan gyűjtsük össze a nagyszülők történeteit, milyen kérdésekkel kezdjünk, és hogyan őrizzük meg a hangjukat a családnak.",
  "h1": "Hogyan őrizzük meg a nagyszülők történeteit és hangját?",
  "lead": "Sokan akkor kezdenek el gondolkodni rajta, amikor már késő. Pedig néhány kérdés és egy kis rendszeresség elég hozzá.",
  "body": [
   ("1. Kezdjétek egyszerű kérdésekkel", "Ne az életútjával kezdjétek, hanem egy konkrét emlékkel: mi volt a kedvenc játéka, milyen volt a karácsony gyerekkorában, ki tanította főzni. A konkrét kérdésekre könnyebb válaszolni, és egy történet hozza a következőt."),
   ("2. Legyen rendszeres, de ne kötelesség", "Heti egy kérdés bőven elég. Ha minden vasárnap ugyanakkor jön egy kérdés, beépül a hétbe, és nem érzi vizsgáztatásnak."),
   ("3. A hangot is őrizzétek meg, ne csak a szöveget", "A leírt történet érték, de a hang, a nevetés és a tájszólás pótolhatatlan. A telefonos hangfelvétel is jó kezdet, csak könnyen elvész a sok fájl között, és a nagyszülőnek nehéz egyedül elindítania."),
   ("4. Gyűjtsétek egy helyre", "Legyen egy hely, ahová minden mese bekerül, és ahol a család minden tagja hozzáfér. Írjátok mellé a dátumot és, ha van, egy fotót."),
   ("Ha egyszerűbben szeretnéd", "Erre készült a Nagyi meséi: egy könyv formájú doboz, ami hetente magától kérdez, egy gombbal rögzíti a választ, és internet nélkül működik. A család egy közös weboldalon írja a kérdéseket és hallgatja vissza a meséket."),
  ], "img": ("03-zsalya-nyitva-2", "A kinyitott Nagyi meséi könyv oldalról, világító gombbal", "Egy gomb: megnyomja, és mesél")},
]


CIKKEK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cikkek")


def load_articles():
    """tools/seo/cikkek/*.json – a heti cikkek (slug, title, desc, h1, lead, body: [[cím, szöveg]], img: [kép, alt, felirat])."""
    out = []
    for f in sorted(os.listdir(CIKKEK)) if os.path.isdir(CIKKEK) else []:
        if f.endswith(".json"):
            a = json.load(open(os.path.join(CIKKEK, f), encoding="utf-8"))
            if a.get("img"):
                a["img"] = tuple(a["img"])
            out.append(a)
    return out


def tudastar(items):
    lis = "".join(f'<li><a href="../{q["slug"]}/"><b>{E(q["h1"])}</b></a><br><span class="muted">{E(q["desc"])}</span></li>' for q in items)
    p = {"slug": "tudastar", "title": "Tudástár: ajándékötletek nagyszülőknek és szülőknek | Nagyi meséi",
         "desc": "Ajándékötletek nagymamának, nagypapának és szülőknek, kérdések nagyszülőknek és tanácsok a családi történetek megőrzéséhez.",
         "h1": "Tudástár", "lead": "Ajándékötletek, kérdések és tanácsok ahhoz, hogy a nagyszülők és a szülők történetei megmaradjanak."}
    return p, page(p, f'<ul class="list">{lis}<li><a href="../kerdesek-nagyszuloknek/"><b>50 kérdés nagyszülőknek</b></a></li></ul>')


def faq_from_index():
    s = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    sec = s[s.index('<section id="gyik">'): s.index("</section>", s.index('<section id="gyik">'))]
    out = []
    for q, a in re.findall(r"<summary>(.*?)</summary><p>(.*?)</p>", sec, re.S):
        clean = lambda x: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x)).strip()
        out.append((html.unescape(clean(q)), html.unescape(clean(a))))
    return out


TRACK = """<script>(()=>{const EP=%s;let S;try{S=sessionStorage.getItem('nm_sid');if(!S){S=Math.random().toString(36).slice(2,10);sessionStorage.setItem('nm_sid',S);}}catch(e){S=Math.random().toString(36).slice(2,10);}
const sent=new Set(),send=(event,detail='')=>{if(sent.has(event))return;sent.add(event);try{fetch(EP,{method:'POST',mode:'no-cors',keepalive:true,headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify({kind:'event',session:S,event,detail:String(detail).slice(0,300),ts:new Date().toISOString(),page:location.pathname})}).catch(()=>{});}catch(e){}};
send('page_view',document.referrer||'');const q=new URLSearchParams(location.search);if(q.get('utm_source')||q.get('fbclid'))send('source',['source','medium','campaign'].map(k=>k+'='+(q.get('utm_'+k)||(k==='source'&&q.get('fbclid')?'meta':''))).join('&'));
let mx=0;addEventListener('scroll',()=>{const h=document.documentElement.scrollHeight-innerHeight;if(h<=0)return;const p=Math.round(scrollY/h*100);if(p>mx){mx=p;[25,50,75,100].forEach(m=>{if(p>=m)send('scroll_'+m);});}},{passive:true});
let v=0;setInterval(()=>{if(document.visibilityState!=='visible')return;v++;if([10,30,60,180].includes(v))send('time_'+v+'s');},1000);
document.querySelectorAll('[data-cta]').forEach(a=>a.addEventListener('click',()=>send('seo_cta',location.pathname+' > '+a.getAttribute('href'))));
addEventListener('pagehide',()=>send('leave',Math.round(performance.now()/1000)+'s / '+mx+'%%'),{once:true});})();</script>"""


def page(p, extra_html="", extra_ld=None):
    url = f"{BASE}/{p['slug']}/"
    body = "".join(f"<h2>{E(h)}</h2><p>{t}</p>" if "<a " in t else f"<h2>{E(h)}</h2><p>{E(t)}</p>" for h, t in p.get("body", []))
    if p.get("img"):
        body = body.replace("</p>", "</p>" + fig(*p["img"]), 1)
    others = "".join(f'<li><a href="../{q["slug"]}/">{E(q["h1"])}</a></li>' for q in PAGES if q["slug"] not in (p["slug"], "tudastar"))
    others += '<li><a href="../kerdesek-nagyszuloknek/">50 kérdés nagyszülőknek</a></li>' if p["slug"] != "kerdesek-nagyszuloknek" else ""
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Nagyi meséi", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": p["h1"], "item": url}]},
        {"@context": "https://schema.org", "@type": "Article", "headline": p["h1"], "description": p["desc"], "inLanguage": "hu",
         "mainEntityOfPage": url, "dateModified": TODAY, "author": {"@type": "Organization", "name": "Nagyi meséi", "url": BASE + "/"},
         "publisher": {"@type": "Organization", "name": "Nagyi meséi", "logo": {"@type": "ImageObject", "url": BASE + "/logo.png"}},
         "image": BASE + "/og.jpg"}]
    if extra_ld:
        ld.append(extra_ld)
    return f"""<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(p['title'])}</title>
<meta name="description" content="{E(p['desc'])}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="article"><meta property="og:locale" content="hu_HU"><meta property="og:site_name" content="Nagyi meséi">
<meta property="og:title" content="{E(p['h1'])}"><meta property="og:description" content="{E(p['desc'])}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}/og.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="../logo.png"><link rel="apple-touch-icon" href="../logo.png">
<link rel="preload" href="../fonts/albert-sans-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../fonts/fonts.css">
<link rel="stylesheet" href="../oldal.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body>
<header class="top"><a class="logo" href="../"><img src="../logo.png" width="28" height="28" alt=""> Nagyi meséi</a><a class="btn sm" data-cta href="../?utm_source=seo&utm_medium=aloldal#elorendeles">Előrendelés</a></header>
<main class="wrap">
<nav class="crumbs"><a href="../">Nagyi meséi</a> › <span>{E(p['h1'])}</span></nav>
<h1>{E(p['h1'])}</h1>
<p class="lead">{E(p['lead'])}</p>
{body}
{extra_html}
{CTA}
<section class="more"><h2>Ezek is érdekelhetnek</h2><ul>{others}<li><a href="../tudastar/">Tudástár: minden cikk</a></li></ul></section>
</main>
<footer class="foot"><a href="../">Nagyi meséi – a könyv, ami kérdez</a> · <a href="../jogi/impresszum.html">Impresszum</a> · <a href="../jogi/adatvedelem.html">Adatvédelem</a></footer>
{TRACK % json.dumps(ENDPOINT)}
</body></html>
"""


def questions_page():
    qs = gyari(50)
    by = {}
    for q in qs:
        by.setdefault(q["topic"], []).append(q["text"])
    lst = "".join(f"<h3>{E(t)}</h3><ol>" + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ol>" for t, xs in by.items())
    extra = (f'<p class="dl"><a class="btn ghost" data-cta href="../50-kerdes-nagyinak.pdf">Letöltöm nyomtatható PDF-ben</a></p>' + lst)
    p = {"slug": "kerdesek-nagyszuloknek", "title": "50 kérdés nagyszülőknek: mit kérdezz nagyitól és papától? | Nagyi meséi",
         "desc": "50 kérdés nagymamának és nagypapának gyerekkorról, szerelemről, munkáról és ünnepekről. Ingyenesen olvasható és nyomtatható PDF-ben is letölthető.",
         "h1": "50 kérdés nagyszülőknek",
         "lead": "Ötven kérdés, amivel könnyű elkezdeni a beszélgetést nagyival vagy papával. Témák szerint csoportosítva, nyomtatható változatban is.",
         "body": [("Hogyan használd?", "Ne kérdezd végig egyszerre. Válassz egyet, és hagyd, hogy a válasz elvigyen egy másik történethez. Heti egy kérdés is sok emléket hoz elő egy év alatt. Ha valami különösen szép, vedd fel hangban is.")]}
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "50 kérdés nagyszülőknek", "numberOfItems": len(qs),
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": q["text"]} for i, q in enumerate(qs)]}
    return p, page(p, extra, ld)


CSS = """:root{--bg:#f4f6f1;--surface:#fff;--ink:#1d2721;--muted:#59675e;--line:#d9dfd5;--accent:#466650;--soft:#dfe9de}
@media (prefers-color-scheme:dark){:root{--bg:#121815;--surface:#1a221d;--ink:#e7ece5;--muted:#a2b0a6;--line:#2d3830;--accent:#9cc4a4;--soft:#24342a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:400 18px/1.65 "Albert Sans",system-ui,sans-serif}
a{color:var(--accent)}.wrap{max-width:760px;margin:0 auto;padding:8px 20px 40px}
.top{display:flex;align-items:center;justify-content:space-between;max-width:1100px;margin:0 auto;padding:14px 20px}
.logo{display:flex;align-items:center;gap:10px;font-weight:600;color:var(--ink);text-decoration:none}.logo img{border-radius:6px}
.crumbs{font-size:14px;color:var(--muted);margin:6px 0 14px}.crumbs a{color:var(--muted)}
h1{font:300 clamp(2rem,5vw,3.1rem)/1.1 "Albert Sans",sans-serif;letter-spacing:-.03em;margin:.2em 0 .4em}
h2{font:500 1.35rem/1.3 "Albert Sans",sans-serif;margin:1.8em 0 .4em}h3{font:600 1.05rem/1.3 "Albert Sans",sans-serif;margin:1.4em 0 .3em;color:var(--accent)}
.lead{font:400 1.2rem/1.55 Literata,Georgia,serif;color:var(--muted)}
.pic{position:relative;margin:22px 0;border-radius:16px;overflow:hidden;background:var(--soft)}.pic img{display:block;width:100%;height:auto}
.pic .tag{position:absolute;right:12px;bottom:12px;background:rgba(40,36,30,.7);color:#f5f1e8;font-size:13px;padding:4px 10px;border-radius:99px}
.pic figcaption{font-size:14px;color:var(--muted);padding:8px 12px;background:var(--surface)}
ol{padding-left:1.4em}li{margin:.25em 0}
.btn{display:inline-block;background:var(--ink);color:var(--bg);text-decoration:none;padding:12px 20px;border-radius:99px;font-weight:500;margin:4px 6px 4px 0}
.btn.ghost{background:transparent;color:var(--ink);border:1px solid var(--line)}.btn.sm{padding:8px 16px;font-size:15px}
.cta-box{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:22px;margin:36px 0}.cta-box h2{margin-top:0}
.cta-box .price{color:var(--muted)}.cta-box .price b{color:var(--ink)}
.more ul{padding-left:1.2em}.list{list-style:none;padding:0}.list li{padding:12px 0;border-bottom:1px solid var(--line)}.muted{color:var(--muted);font-size:15px}.foot{text-align:center;font-size:14px;color:var(--muted);padding:30px 20px 50px}.foot a{color:var(--muted)}
"""


def main():
    PAGES.extend(a for a in load_articles() if a["slug"] not in {q["slug"] for q in PAGES})
    open(os.path.join(SITE, "oldal.css"), "w", encoding="utf-8").write(CSS)
    urls = [(BASE + "/", "1.0", "weekly")]
    for p in PAGES:
        os.makedirs(os.path.join(SITE, p["slug"]), exist_ok=True)
        open(os.path.join(SITE, p["slug"], "index.html"), "w", encoding="utf-8").write(page(p))
        urls.append((f"{BASE}/{p['slug']}/", "0.8", "monthly"))
    p, h = questions_page()
    os.makedirs(os.path.join(SITE, p["slug"]), exist_ok=True)
    open(os.path.join(SITE, p["slug"], "index.html"), "w", encoding="utf-8").write(h)
    urls.insert(1, (f"{BASE}/{p['slug']}/", "0.9", "monthly"))
    tp, th = tudastar(PAGES)
    os.makedirs(os.path.join(SITE, "tudastar"), exist_ok=True)
    open(os.path.join(SITE, "tudastar", "index.html"), "w", encoding="utf-8").write(th)
    urls.insert(2, (f"{BASE}/tudastar/", "0.7", "weekly"))
    # a főoldal láblécének linklistája mindig a tudástárra és a fő aloldalakra mutat
    ip = os.path.join(SITE, "index.html"); ih = open(ip, encoding="utf-8").read()
    nav = ('<nav class="small seo-links" aria-label="Hasznos oldalak">' + " · ".join(
        f'<a href="{q["slug"]}/">{E(q.get("short") or q["h1"])}</a>' for q in PAGES[:5]) +
        ' · <a href="kerdesek-nagyszuloknek/">50 kérdés nagyszülőknek</a> · <a href="tudastar/">Tudástár</a></nav>')
    ih = re.sub(r'<nav class="small seo-links"[^>]*>.*?</nav>', nav, ih, count=1, flags=re.S)
    open(ip, "w", encoding="utf-8").write(ih)
    urls += [(f"{BASE}/jogi/{x}", "0.2", "yearly") for x in ("impresszum.html", "aszf.html", "adatvedelem.html")]
    imgs = {f"{BASE}/{q['slug']}/": q["img"] for q in PAGES if q.get("img")}
    imgs[BASE + "/"] = ("01-zsalya", "A Nagyi meséi könyv zsályazöld borítóval", "")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for u, pr, c in urls:
        im = imgs.get(u)
        img = (f"<image:image><image:loc>{BASE}/album/{im[0]}-1080.webp</image:loc></image:image>") if im else ""
        sm.append(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod><changefreq>{c}</changefreq><priority>{pr}</priority>{img}</url>")
    sm.append("</urlset>")
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
    open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(
        "User-agent: *\nAllow: /\nDisallow: /csalad/\nDisallow: /hirdetes/\n\nSitemap: " + BASE + "/sitemap.xml\n")
    json.dump(faq_from_index(), open("/tmp/faq.json", "w"), ensure_ascii=False)
    print("kész:", len(urls), "URL a sitemapben")


if __name__ == "__main__":
    main()
