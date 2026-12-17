
/* ================== BEÁLLÍTÁSOK – ezt kell kitölteni az élő oldalhoz ================== */
const CONFIG = {
  endpoint: "https://script.google.com/macros/s/AKfycbz4KWCmDgSl6PI_pA8rPyW1mioql5d7gDfR7lWbX8K0aG_vpPNYnY9lbsQI7aAXQtU/exec",                       // a Google Apps Script webalkalmazás URL-je (…/exec)
  // a vállalkozás adatai a jogi/adatok.js fájlból jönnek (egy helyen kell kitölteni)
  operator: (window.CEG||{}).nev || "[Adatkezelő neve]",
  operatorAddress: (window.CEG||{}).szekhely || "[Cím]",
  operatorEmail: (window.CEG||{}).email || "[kapcsolat@pelda.hu]",
  heroAudio: "",                      // valódi hangminta (mp3), pl. "minta-mese.mp3" – üresen a lejátszó nem jelenik meg
  heroAudioTitle: "Hallgasd meg Mária nagyit",
  heroAudioSub: "81 éves, a szüreti bálról mesél · 0:28",
  album: [                            // oldalra lapozható látványterv-album: kép (album/név-1080.webp + -640.webp), felirat, alt szöveg
    {img:"album/01-zsalya", cap:"Zsályazöld", alt:"A Nagyi meséi csukva, zsályazöld borítóval a konyhaasztalon"},
    {img:"album/02-zsalya-nyitva", cap:"Kinyitva: fotó, kijelző, nagy gomb", alt:"A Nagyi meséi kinyitva: a borító belsején családi fotó, a lapon kijelző és nagy gomb"},
    {img:"album/03-zsalya-nyitva-2", cap:"Kinyitva, más szögből", alt:"A kinyitott könyv oldalról, világító gombbal"},
    {img:"album/04-terrakotta", cap:"Terrakotta, népi virág", alt:"Terrakotta borító népi virág mintával, Anya meséi felirattal"},
    {img:"album/05-ejkek-geometria", cap:"Éjkék, geometria", alt:"Éjkék borító mustárszínű geometrikus mintával, Papa meséi felirattal"},
    {img:"album/06-ejkek-nyitva", cap:"Éjkék, kinyitva", alt:"Éjkék könyv kinyitva, a borító belsején apa és fia fotójával"},
    {img:"album/07-grafit-hegyek", cap:"Grafit, hegyek", alt:"Grafit borító hegyek mintával, Apa meséi felirattal"},
  ],
  productImageCaption: "A végleges doboz 3D-nyomtatott, kézzel befejezett darab.",
  reviews: [],                        // CSAK valódi vélemények: [{text:"…", name:"Kati", place:"Győr"}]
  questionAudio: {},                  // előre generált kérdéshangok: {"Kérdés szövege": "hang/q1.mp3"}
  giftCampaign: true,                 // karácsonyi ajándékkártya-kampány sáv a hős szakaszban
  giftDelivery: "2027 tavaszán, anyák napja előtt",
  earliestDate: "2027-05-03",          // egyedi alkalomnál ennél korábbi nap nem választható (anyák napja után)
  latestDate: "2028-12-31",
  giftPrint: {on:false, price:"1 990 Ft", note:"3–5 munkanapon belül",   // laminált kártya díszdobozban, előre fizetős. Most KI: csak a nyomtatható PDF él. Bekapcsolás: on:true + payLink
    prepay: "deposit",       // "deposit" = kártya + visszajáró előleg (ajánlott), "full" = doboz + kártya, "card" = csak a kártya
    deposit: "10 000 Ft",    // dobozonkénti előleg: a vételárba beszámít, lemondáskor visszajár
    payLink: "",             // Stripe Payment Link a normál árhoz, pl. "https://buy.stripe.com/..."
    payLinkEarly: ""},       // Stripe Payment Link a korai árhoz (ha üres, a payLink-et használja)
  depositLink: "",                    // opcionális fizetési link a foglalóhoz (pl. Stripe vagy Barion fizetési link)
  depositText: "Foglaló fizetése",
  metaPixelId: "1761072002286453",                    // Facebook/Instagram hirdetésméréshez; csak elfogadott süti után töltődik be
  price: "56 125 Ft",                // alapár: a 20%-os ajándékdoboz-kedvezménnyel pontosan 44 900 Ft
  earlyBird: {on:false, price:"44 990 Ft", limit:100},   // korai ár az első N előrendelőnek; on:false kikapcsolja
  giftBox: {on:true, percent:20, until:"2026-12-24T23:59:59"},  // ajándékdoboz-felugró: az előrendelő résznél vagy távozáskor (gyors visszagörgetés / egér ki) ugrik fel; a felső sávból bármikor kinyitható, mindig ugyanaz a kedvezmény (az előrendelés árára); on:false kikapcsolja
  reserve: {on:false,price:"34 990 Ft", limit:50, payDays:7, launch:"2027 májusa", delay:20000},   // 30%-os foglalás vállalással: felugró ablak, e-mail-megerősítés; limit = dobozok száma
  counterMin: 20,                     // az előrendelés-számláló csak ennyi előrendelés felett jelenik meg (az endpointból olvassa)
  operatorTax: /^\[/.test((window.CEG||{}).adoszam||'') ? "" : ((window.CEG||{}).adoszam||""),
  operatorReg: /^\[/.test((window.CEG||{}).nyilvantartasiSzam||'') ? "" : ((window.CEG||{}).nyilvantartasiSzam||"")
};
/* ===================================================================================== */

document.getElementById('privacy').innerHTML =
  'Az előrendelés adatait csak az előrendelés kezeléséhez és az indulásról szóló értesítéshez használjuk, harmadik félnek nem adjuk el. Hirdetési süti csak a hozzájárulásoddal töltődik be. Részletek: <a href="jogi/adatvedelem.html">Adatkezelési tájékoztató</a> · <a href="jogi/aszf.html">ÁSZF</a> · <a href="jogi/impresszum.html">Impresszum</a>';

/* ---------- analytics ---------- */
const SESSION = (()=>{ const r=Math.random().toString(36).slice(2,10); try{ let x=sessionStorage.getItem('nm_sid'); if(!x){ x=r; sessionStorage.setItem('nm_sid',x); } return x; }catch(e){ return r; } })();
const sentOnce = new Set();
/* ajándékdoboz-kedvezmény: megnyitás után ebben a böngészőben megmarad, az előrendelés árára vonatkozik */
window.nmGift=(()=>{ const G=CONFIG.giftBox||{}, pct=Number(G.percent)||0;
  const claimed=()=>{ if(!G.on||!pct) return false; try{ return localStorage.getItem('nm_gift')===String(pct); }catch(e){ return !!window._nmGiftMem; } };
  const apply=t=>{ const n=Number(String(t).replace(/[^0-9]/g,''))||0, v=Math.round(n*(100-pct)/100/10)*10; return String(v).replace(/\B(?=(\d{3})+(?!\d))/g,' ')+' Ft'; };
  const claim=()=>{ window._nmGiftMem=true; try{ localStorage.setItem('nm_gift',String(pct)); }catch(e){} };
  return {percent:pct, claimed, apply, claim}; })();
function send(payload){
  if(!CONFIG.endpoint) return Promise.resolve(false);
  return fetch(CONFIG.endpoint,{method:'POST',mode:'no-cors',keepalive:true,headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(payload)})
    .then(()=>true).catch(()=>false);
}
function track(event, detail='', once=true){
  if(once){ if(sentOnce.has(event)) return; sentOnce.add(event); }
  send({kind:'event',session:SESSION,event,detail,ts:new Date().toISOString(),page:location.pathname});
}
track('page_view', document.referrer||'');
/* részletes mérés: görgetés, idő, melyik részig jut el, űrlap megkezdése (egy látogatás alatt mindegyik egyszer) */
document.addEventListener('DOMContentLoaded',()=>{
  const marks=[25,50,75,100]; let maxp=0;
  const onScroll=()=>{ const h=document.documentElement.scrollHeight-innerHeight; if(h<=0) return; const p=Math.round(scrollY/h*100);
    if(p>maxp){ maxp=p; marks.forEach(m=>{ if(p>=m) track('scroll_'+m); }); } };
  addEventListener('scroll',onScroll,{passive:true});
  let vis=0; const tmarks=[10,30,60,180]; setInterval(()=>{ if(document.visibilityState!=='visible') return; vis++; if(tmarks.includes(vis)) track('time_'+vis+'s'); },1000);
  if('IntersectionObserver' in window){ const io=new IntersectionObserver(es=>es.forEach(e=>{ if(e.isIntersecting){ track('section_'+e.target.id); io.unobserve(e.target); } }),{rootMargin:'0px 0px -45% 0px'});
    ['demo','mesedoboz','tervezd','ajandek','videok','igykeszul','rolunk','velemenyek','elorendeles','kerdeslista','gyik'].forEach(id=>{ const el=document.getElementById(id); if(el) io.observe(el); }); }
  const of=document.getElementById('orderForm'); if(of) of.addEventListener('focusin',()=>track('form_start'),{once:true});
  const ho=document.getElementById('heroOrder'); if(ho) ho.addEventListener('click',()=>track('hero_order'));
  addEventListener('pagehide',()=>track('leave', Math.round(performance.now()/1000)+'s / '+maxp+'%'),{once:true});
});
document.addEventListener('DOMContentLoaded',()=>{ const f=document.getElementById('kmForm'); if(!f) return;
  f.addEventListener('submit',e=>{ e.preventDefault(); const em=document.getElementById('kmEmail').value.trim(), er=document.getElementById('kmErr');
    if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)){ er.textContent='Kérjük, adj meg egy érvényes e-mail-címet.'; return; } er.textContent='';
    const news=document.getElementById('kmNews').checked;
    send({kind:'event',session:SESSION,event:'kerdeslista',detail:em+(news?' | ertesites:igen':' | ertesites:nem'),ts:new Date().toISOString(),page:location.pathname});
    try{ window.fbq && fbq('track','CompleteRegistration',{content_name:'kerdeslista'}); }catch(err){}
    document.getElementById('kerdeslista').classList.add('done'); });
  const dl=document.getElementById('kmDl'); if(dl) dl.addEventListener('click',()=>track('kerdeslista_pdf')); });

/* ---------- elements ---------- */
const $=id=>document.getElementById(id);
const stage=$('stage'), lcd=$('lcd'), lcdText=$('lcdText'), ring=$('ring'), dot=$('dot'), flap=$('flap'), knob=$('knob');
const statusEl=$('status');

/* ---------- data ---------- */
const DEFAULT_FILE = `# Nagyi meséi – kérdések. Soronként egy kérdés.
# [Név] a sor elején: ki kérdez. [Üzenet]: csak felolvassa.
Milyen volt a házatok, amikor kislány voltál?
[Kati] Mi volt a kedvenc játékod, amikor kicsi voltál?
Hogyan ismerkedtél meg a nagypapával?
[Bence] Milyen volt az első munkahelyed?
[Üzenet] Köszönjük, hogy mesélsz nekünk, mama!
Melyik ételt főzted a legszívesebben ünnepekkor?
Mi volt életed legszebb utazása?
[Lili] Milyen zenére táncoltatok fiatalon?
Kitől tanultál főzni?
[Bence] Mi volt a legnagyobb csínytevésed?
Milyen volt egy átlagos vasárnap gyerekkorodban?
Mit tanácsolnál az unokáidnak a szerelemről?`;
const SAMPLES = {
  "Milyen volt a házatok, amikor kislány voltál?":"Egy kis vályogház volt a falu szélén, nagy diófával az udvaron. Nyáron alatta ebédeltünk, és édesapám mindig ott olvasta az újságot.",
  "Mi volt a kedvenc játékod, amikor kicsi voltál?":"Volt egy rongybabám, Zsófinak hívtam. Édesanyám varrta egy régi kötényből, és mindenhova magammal vittem.",
  "Hogyan ismerkedtél meg a nagypapával?":"Egy szüreti bálon. Kétszer is rálépett a lábamra tánc közben, aztán hazakísért, és másnap virággal jött.",
  "Milyen volt az első munkahelyed?":"Tizenhat évesen a varrodába kerültem. Hajnalban keltünk, de olyan jó társaság volt, hogy szívesen jártam be.",
  "Melyik ételt főzted a legszívesebben ünnepekkor?":"A töltött káposztát. Már két nappal előtte nekiálltam, mert úgy az igazi, ha párszor felmelegítik.",
  "Mi volt életed legszebb utazása?":"Amikor először láttam a Balatont. Nagypapával mentünk vonattal, és egész nap csak néztük a vizet.",
  "Milyen zenére táncoltatok fiatalon?":"A Kovács Kati-dalokra, de a legjobban a csárdást szerettük a bálokban. Nagypapa nem tudott táncolni, mégis mindig felkért.",
  "Kitől tanultál főzni?":"Az anyósomtól. Eleinte nagyon szigorú volt velem, de a rétestésztát tőle tanultam meg úgy nyújtani, hogy át lehessen látni rajta.",
  "Mi volt a legnagyobb csínytevésed?":"Egyszer a bátyámmal elcsentük a szomszéd cseresznyéjét, és a fa tetején kaptak rajta. Egy hétig mi gyomláltuk a kertjét.",
  "Milyen volt egy átlagos vasárnap gyerekkorodban?":"Reggel templom, utána húsleves és rántott hús. Délután az egész család kiült az udvarra, a felnőttek beszélgettek, mi fogócskáztunk.",
  "Mit tanácsolnál az unokáidnak a szerelemről?":"Hogy ne a szép szavakat figyeljék, hanem azt, hogy ki marad mellettük, amikor nehéz. Nagypapa ilyen volt."
};
/* the demo starts with three stories already answered, so the family view and the book are not empty */
const SEED=[['','Milyen volt a házatok, amikor kislány voltál?',21,48],['','Hogyan ismerkedtél meg a nagypapával?',14,62],['Bence','Milyen volt az első munkahelyed?',7,55]];
function parseFile(txt){
  return txt.split(/\r?\n/).map(l=>l.trim()).filter(l=>l && !l.startsWith('#')).map(l=>{
    const m=l.match(/^\[([^\]]{1,30})\]\s*(.*)$/);
    if(m){ const tag=m[1].trim(); if(/^üzenet$/i.test(tag)) return {type:'msg',who:'',text:m[2]};
      return {type:'q',who:tag,text:m[2]}; }
    return {type:'q',who:'',text:l};
  }).filter(q=>q.text);
}

const MENU=[
 {key:'recs',label:'Felvételek'},
 {key:'mode',label:'Mód',opts:['Kérdező','Mesedoboz']},
 {key:'after',label:'Ha elfogy a kérdés',opts:['Várjon újakra','Mesedoboz lesz']},
 {key:'freq',label:'Gyakoriság',opts:['Naponta','Hetente','Kéthetente']},
 {key:'day',label:'Nap',opts:['Hétfő','Kedd','Szerda','Csütörtök','Péntek','Szombat','Vasárnap']},
 {key:'time',label:'Időpont',opts:Array.from({length:23},(_,i)=>{const m=8*60+i*30;return String(Math.floor(m/60)).padStart(2,'0')+':'+(m%60?'30':'00')})},
 {key:'retry',label:'Ha nem válaszol',opts:['Nem szól újra','1 óra múlva','3 óra múlva','Másnap']},
 {key:'chime',label:'Jelzőhang',opts:['Harang','Zenedoboz','Madárcsicsergés','Kati hangja']},
 {key:'volume',label:'Hangerő',opts:['1','2','3','4','5']},
 {key:'rate',label:'Felolvasás',opts:['Lassú','Normál']},
 {key:'maxrec',label:'Leghosszabb felvétel',opts:['3 perc','5 perc','10 perc','Korlátlan']},
 {key:'light',label:'Fényjelzés',opts:['Be','Ki']},
 {key:'quiet',label:'Csendes idő',opts:['21:00–8:00','Ki']},
 {key:'exit',label:'Kilépés'}
];
const DEFAULT_SETTINGS={mode:0,after:1,freq:1,day:6,time:4,retry:2,chime:0,volume:3,rate:0,maxrec:1,light:0,quiet:0};
const optVal=k=>MENU.find(m=>m.key===k).opts[S.settings[k]];

let S;
function freshState(){
  const questions=parseFile(DEFAULT_FILE), now=new Date(), done=new Set(), recordings=[];
  for(const [who,text,ago,dur] of SEED){ const q=questions.find(x=>x.text===text)||{type:'q',who,text}; done.add(q.type+'|'+q.text);
    recordings.push({q,dur,date:new Date(now-ago*864e5),url:null,simulated:true}); }
  return {lid:false,phase:'waiting',questions,done,skip:new Set(),recordings,
    settings:{...DEFAULT_SETTINGS},menu:{open:false,idx:0,edit:false,view:null,r:0},sim:now,flap:false,current:null,busy:false,
    story:{idx:0,pos:0,playing:false,token:0}};
}
S=freshState();

/* ---------- time helpers ---------- */
const DAYS=['vasárnap','hétfő','kedd','szerda','csütörtök','péntek','szombat'];
function dayPart(h){return h<5?'éjjel':h<9?'reggel':h<12?'délelőtt':h<14?'délben':h<18?'délután':h<22?'este':'éjjel'}
function clockText(d){
  const month=d.toLocaleDateString('hu-HU',{month:'long'});
  const day=DAYS[d.getDay()]; return {big:`${day[0].toUpperCase()+day.slice(1)} ${dayPart(d.getHours())}`, small:`${d.getFullYear()}. ${month} ${d.getDate()}. · ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`};
}
function nextDue(from){
  const [hh,mm]=optVal('time').split(':').map(Number);
  const d=new Date(from); d.setSeconds(0,0); d.setHours(hh,mm);
  const f=S.settings.freq;
  if(f===0){ if(d<=from) d.setDate(d.getDate()+1); return d; }
  const target=(S.settings.day+1)%7; // menu 0=Hétfő -> JS 1
  while(d.getDay()!==target || d<=from) d.setDate(d.getDate()+1);
  if(f===2) d.setDate(d.getDate()+7);
  return d;
}
function pendingQuestion(){
  const open=S.questions.filter(q=>!S.done.has(q.type+'|'+q.text)); if(!open.length) return null;
  const fresh=open.filter(q=>!S.skip.has(q.type+'|'+q.text)); if(!fresh.length){ S.skip.clear(); return open[0]; } return fresh[0]; }
/* story mode: chosen in the menu, or automatically once the questions run out (if set so) */
const storyActive=()=>S.recordings.length>0 && (S.settings.mode===1 || (S.settings.after===1 && !pendingQuestion()));

/* ---------- audio ---------- */
let AC=null;
function ac(){ if(!AC){ try{AC=new (window.AudioContext||window.webkitAudioContext)();}catch(e){} } if(AC&&AC.state==='suspended') AC.resume(); return AC; }
const vol=()=>[0.12,0.25,0.45,0.7,1][S.settings.volume];
function tone(freq,start,dur,type='sine',gain=0.3){
  const a=ac(); if(!a) return; const o=a.createOscillator(), g=a.createGain();
  o.type=type; o.frequency.value=freq; const t=a.currentTime+start;
  g.gain.setValueAtTime(0.0001,t); g.gain.exponentialRampToValueAtTime(gain*vol(),t+0.02); g.gain.exponentialRampToValueAtTime(0.0001,t+dur);
  o.connect(g).connect(a.destination); o.start(t); o.stop(t+dur+0.05);
}
function chime(which=S.settings.chime){
  if(which===0){ [[659,0],[784,.0],[1319,0]].forEach(([f])=>tone(f,0,2.6,'sine',.18)); tone(988,.55,2.4,'sine',.16); tone(1976,.55,1.2,'sine',.05); }
  else if(which===1){ [784,988,1175,1568,1175,988].forEach((f,i)=>tone(f,i*.22,1.1,'triangle',.16)); }
  else if(which===2){ const a=ac(); if(!a) return;
    [0,.35,.55,1.1].forEach(s=>{ const o=a.createOscillator(),g=a.createGain(),t=a.currentTime+s; o.type='sine';
      o.frequency.setValueAtTime(2600,t); o.frequency.exponentialRampToValueAtTime(4200,t+.08); o.frequency.exponentialRampToValueAtTime(2900,t+.16);
      g.gain.setValueAtTime(.0001,t); g.gain.exponentialRampToValueAtTime(.12*vol(),t+.02); g.gain.exponentialRampToValueAtTime(.0001,t+.18);
      o.connect(g).connect(a.destination); o.start(t); o.stop(t+.2); }); }
  else { speak('Mama, új kérdés vár!'); }
}
const tick=()=>tone(1800,0,.04,'square',.04);

let huVoice=null;
function pickVoice(){ try{
  const v=speechSynthesis.getVoices().filter(x=>/^hu/i.test(x.lang));
  const score=x=>(/natural|neural|online/i.test(x.name)?4:0)+(/premium|enhanced|prémium|bővített/i.test(x.name)?3:0)+(/no[ée]mi|mariska/i.test(x.name)?1:0)+(x.localService?0:1);
  huVoice=v.sort((a,b)=>score(b)-score(a))[0]||null; }catch(e){} }
if('speechSynthesis' in window){ pickVoice(); speechSynthesis.onvoiceschanged=pickVoice; }
function speak(text){
  const file=CONFIG.questionAudio && CONFIG.questionAudio[text.replace(/^.+? kérdezi: /,'')];
  if(file) return new Promise(res=>{ const a=new Audio(file); a.volume=Math.min(1,vol()+.1); a.onended=res; a.onerror=res; a.play().catch(res); });
  return new Promise(res=>{
    const fallback=()=>setTimeout(res,Math.min(9000,1200+text.length*55));
    if(!('speechSynthesis' in window) || !huVoice){ fallback(); return; }
    try{
      speechSynthesis.cancel();
      const u=new SpeechSynthesisUtterance(text); u.voice=huVoice; u.lang=huVoice.lang;
      u.rate=S.settings.rate===0?0.82:1; u.volume=Math.min(1,vol()+0.1);
      let done=false; const fin=()=>{ if(!done){done=true;res();} };
      u.onend=fin; u.onerror=fin; setTimeout(fin,20000);
      speechSynthesis.speak(u);
    }catch(e){ fallback(); }
  });
}

/* ---------- leaves on the screen ---------- */
const cv=$('leaves'), cx=cv.getContext('2d');
const SEASONS={ // month -> palette
  spring:['#f2b8c6','#e897ad','#bcd8a8','#a3c98c'], summer:['#8fbf7a','#6fa864','#a8cf8c','#c2dca0'],
  autumn:['#e3a35a','#cf7b45','#d9b45f','#b8643a','#9fb57b'], winter:['#b9cdd6','#d6e2e6','#9fb8a8','#c9d8cf']};
function season(d){const m=d.getMonth(); return m<2||m===11?'winter':m<5?'spring':m<8?'summer':'autumn'}
let leafState=[], raf=null;
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
function leafShape(x,y,s,rot,col){
  cx.save(); cx.translate(x,y); cx.rotate(rot); cx.fillStyle=col;
  cx.beginPath(); cx.moveTo(0,-s); cx.bezierCurveTo(s*.75,-s*.55,s*.62,s*.55,0,s); cx.bezierCurveTo(-s*.62,s*.55,-s*.75,-s*.55,0,-s); cx.fill();
  cx.strokeStyle='rgba(255,255,255,.55)'; cx.lineWidth=Math.max(1,s*.06); cx.beginPath(); cx.moveTo(0,-s*.85); cx.lineTo(0,s*.9); cx.stroke();
  cx.restore();
}
function seedLeaves(){
  const r=cv.getBoundingClientRect(); const dpr=Math.min(2,devicePixelRatio||1);
  cv.width=Math.max(10,r.width*dpr); cv.height=Math.max(10,r.height*dpr); cx.setTransform(dpr,0,0,dpr,0,0);
  const W=r.width,H=r.height, pal=SEASONS[season(S.sim)]; let seed=7; const rnd=()=>{seed=(seed*9301+49297)%233280;return seed/233280};
  const fixed=[];
  [[0,0],[W,0],[0,H],[W,H]].forEach(([ox,oy],ci)=>{ for(let i=0;i<7;i++){ const a=rnd()*Math.PI/2, d=rnd()*Math.min(W,H)*.3;
      fixed.push({x:Math.abs(ox-Math.cos(a)*d),y:Math.abs(oy-Math.sin(a)*d),s:H*(.05+rnd()*.06),rot:rnd()*6.28,col:pal[Math.floor(rnd()*pal.length)]}); }});
  leafState={W,H,fixed,fall:[0,1].map(i=>({x:W*(.25+i*.5),y:-H*.2*i,s:H*.05,rot:0,v:.12+i*.05,col:pal[i%pal.length]}))};
}
function drawLeaves(){
  const {W,H,fixed,fall}=leafState; if(!W) return; cx.clearRect(0,0,W,H);
  cx.globalAlpha=.42; fixed.forEach(l=>leafShape(l.x,l.y,l.s,l.rot,l.col));
  cx.globalAlpha=.3; fall.forEach(l=>{ leafShape(l.x+Math.sin(l.y/22)*10,l.y,l.s,l.rot,l.col);
    if(!reduced){ l.y+=l.v; l.rot+=.004; if(l.y>H+20){l.y=-20;} } });
  cx.globalAlpha=1;
  // keep the middle calm for text
  const g=cx.createRadialGradient(W/2,H/2,Math.min(W,H)*.15,W/2,H/2,Math.max(W,H)*.6); g.addColorStop(0,'rgba(251,249,243,.92)'); g.addColorStop(1,'rgba(251,249,243,0)');
  cx.fillStyle=g; cx.fillRect(0,0,W,H);
}
function loop(){ drawLeaves(); raf=S.lid&&!reduced?requestAnimationFrame(loop):null; }
function startLeaves(){ seedLeaves(); if(raf) cancelAnimationFrame(raf); loop(); }
new ResizeObserver(()=>{ if(S.lid) seedLeaves(), drawLeaves(); }).observe(cv);

/* ---------- screen rendering ---------- */
function esc(s){return s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
let recTimer=null, recStart=0;
function render(){
  stage.classList.toggle('open',S.lid);
  lcd.classList.toggle('on',S.lid);
  $('toggleLid').textContent=S.lid?'Becsukom a könyvet':'Kinyitom a könyvet';
  flap.classList.toggle('up',S.flap);
  $('flapBtn').textContent=S.flap?'Lecsukom a családi fedlapot':'Felnyitom a családi fedlapot';
  $('stageTip').textContent=S.lid?'':'Kattints a könyvre a kinyitáshoz.';
  const q=pendingQuestion();
  const lightOn=S.settings.light===0;
  dot.classList.toggle('on',lightOn && !S.lid && S.phase==='waiting' && !!q && !storyActive());
  ring.className='ring '+({waiting:'idle',ready:'idle',reading:'read',recording:'rec',saved:'ok'}[S.phase]||'')+(lightOn||S.phase==='recording'?'':' ');
  if(!lightOn && (S.phase==='waiting'||S.phase==='ready')) ring.className='ring';
  if(!S.lid) return;
  let h='';
  if(S.menu.open && S.menu.view==='recs'){
    const items=[...S.recordings.map((r,i)=>({t:r.q.text,i})),{t:'‹ Vissza a menübe',i:-1}], n=items.length, win=4, start=Math.max(0,Math.min(S.menu.r-1,n-win));
    h=`<span class="lcd-small">Felvételek · ${S.recordings.length} mese</span><div class="menu-list">`;
    for(let k=start;k<Math.min(n,start+win);k++){ const it=items[k], sel=k===S.menu.r, pl=it.i>=0&&S.story.playing&&S.story.idx===it.i;
      h+=`<div class="menu-row ${sel?'sel':''}"><span>${it.i>=0?(it.i+1)+'. ':''}${esc(it.t.length>34?it.t.slice(0,33)+'…':it.t)}</span><span>${pl?'♪':''}</span></div>`; }
    h+=`</div><span class="lcd-hint">Forgasd a választáshoz · Nyomd meg a lejátszáshoz vagy megállításhoz</span>`;
  } else if(S.menu.open){
    const n=MENU.length, win=5, start=Math.max(0,Math.min(S.menu.idx-2,n-win));
    h='<span class="lcd-small">Beállítások · csak a családnak</span><div class="menu-list">';
    for(let i=start;i<start+win;i++){ const m=MENU[i]; const sel=i===S.menu.idx;
      const val=m.opts?m.opts[S.settings[m.key]]:m.key==='recs'?S.recordings.length+' db ›':''; const ed=sel&&S.menu.edit;
      h+=`<div class="menu-row ${sel?'sel':''} ${ed?'edit':''}"><span>${esc(m.label)}</span><span>${ed?'‹ '+esc(val)+' ›':esc(val)}</span></div>`; }
    h+=`</div><span class="lcd-hint">${S.menu.edit?'Forgasd az érték módosításához · Nyomd meg, ha kész':'Forgasd a lépéshez · Nyomd meg a kiválasztáshoz'}</span>`;
  } else if(storyActive() && (S.phase==='idle'||S.phase==='waiting'||S.phase==='story')){
    const r=S.recordings[S.story.idx%S.recordings.length], n=S.recordings.length;
    h=S.story.playing
      ?`<span class="lcd-small">Mesedoboz · ${S.story.idx+1}/${n} · most szól</span><span class="lcd-big">${esc(r.q.text)}</span><span class="lcd-hint">Megállításhoz nyomd meg a gombot.</span>`
      :`<span class="lcd-small">Mesedoboz · ${S.story.idx+1}/${n}</span><span class="lcd-big">${esc(r.q.text)}</span><span class="lcd-hint">${S.story.pos>0?'Nyomd meg a gombot, és onnan folytatom, ahol abbahagytuk.':'Nyomd meg a gombot, és elmesélem.'}</span>`;
  } else if(S.phase==='waiting' && q){
    h=`<span class="lcd-small">${q.type==='msg'?'Üzenet a családtól':q.who?esc(q.who)+' kérdezi':'Új kérdés'}</span><span class="lcd-big">${esc(q.text)}</span><span class="lcd-hint">Nyomd meg a gombot, és felolvasom.</span>`;
  } else if(S.phase==='reading' && S.current){
    h=`<span class="lcd-small">Felolvasom…</span><span class="lcd-big">${esc(S.current.text)}</span>`;
  } else if(S.phase==='ready' && S.current){
    h=`<span class="lcd-small">${S.current.who?esc(S.current.who)+' kérdezi':'A kérdés'}</span><span class="lcd-big">${esc(S.current.text)}</span><span class="lcd-hint">Nyomd meg a gombot, és mesélj. Ha befejezted, nyomd meg újra.</span>`;
  } else if(S.phase==='recording'){
    h=`<div class="lcd-rec"><i></i><span id="recTime">0:00</span></div><span class="lcd-big" style="font-size:3.6cqw">${esc(S.current?.text||'')}</span><div class="meter" id="meter">${'<b></b>'.repeat(14)}</div><span class="lcd-hint">Mesélj nyugodtan. Ha befejezted, nyomd meg a gombot.</span>`;
  } else if(S.phase==='saved'){
    h=`<span class="lcd-small">Elmentve</span><span class="lcd-big">Köszönjük, hogy meséltél! ♥</span>`;
  } else {
    const c=clockText(S.sim); const nd=nextDue(S.sim);
    const story=false;
    h=`<span class="lcd-big" style="font-size:5.4cqw">${c.big}</span><span class="lcd-small">${c.small}</span>
      <span class="lcd-hint">${q?`Következő kérdés: ${DAYS[nd.getDay()]} ${String(nd.getHours()).padStart(2,'0')}:${String(nd.getMinutes()).padStart(2,'0')}`:'Minden kérdésre válaszoltál! A család hamarosan újakat küld.'}${story?'<br>Nyomd meg a gombot, és meghallgathatod a meséket.':''}</span>`;
  }
  lcdText.innerHTML=h;
}
function setStatus(t){ statusEl.textContent=t; }

/* ---------- lid & flap ---------- */
function setLid(open){
  if(S.lid===open) return; S.lid=open; ac();
  if(!open){ if(S.story.playing) pauseStory(); S.menu.open=false; S.flap=false; if(S.phase==='ready'||S.phase==='reading'){ S.phase='waiting'; S.current=null; try{speechSynthesis.cancel()}catch(e){} }
    if(S.phase==='recording') stopRecording(); }
  render();
  if(open){ track('lid_open'); setTimeout(()=>{ startLeaves(); if(storyActive()) setStatus(S.story.pos>0?'Mesedoboz: a gombbal onnan folytatja, ahol a becsukáskor abbahagyta.':'Mesedoboz: a nagy gombbal sorban visszajátssza a meséket.'); else if(S.phase==='waiting'&&pendingQuestion()) { chime(); setStatus('A kérdés várja a nagymamát. Nyomd meg a nagy zöld gombot.'); } else setStatus('Nincs új kérdés. Próbáld ki az „Ugrás a következő kérdésre” gombot.'); }, 650); }
  else setStatus(S.phase==='waiting'&&pendingQuestion()?'Csukott állapotban a sarokban lévő fény jelzi, hogy kérdés vár.':'');
}
$('cover').addEventListener('click',()=>setLid(true));
$('toggleLid').addEventListener('click',()=>setLid(!S.lid));
function toggleFlap(){ if(!S.lid){ setStatus('Előbb nyisd ki a könyvet.'); return; } S.flap=!S.flap; render();
  setStatus(S.flap?'Alatta a családi gomb. Nyomd meg a menühöz, a nyilakkal forgathatod.':''); if(S.flap) track('flap_open'); }
flap.addEventListener('click',toggleFlap); $('flapBtn').addEventListener('click',toggleFlap);

/* ---------- big button ---------- */
async function bigPress(){
  if(!S.lid || S.busy) return; ac();
  const b=$('bigbtn'); b.classList.add('press'); setTimeout(()=>b.classList.remove('press'),140);
  if(S.menu.open){ setStatus('Amíg a családi menü nyitva van, a nagy gomb pihen.'); return; }
  if(storyActive() && (S.phase==='idle'||S.phase==='waiting'||S.phase==='story')){ if(S.story.playing) pauseStory(); else playStory(); return; }
  const q=pendingQuestion();
  if(S.phase==='waiting' && q){
    S.current=q; S.phase='reading'; render(); setStatus(huVoice?'Felolvasás…':'Felolvasás… (ebben a böngészőben nincs magyar hang, ezért csak kiírja)');
    S.busy=true; await speak((q.who?q.who+' kérdezi: ':'')+q.text); S.busy=false;
    if(S.phase!=='reading') return;
    track('question_read');
    if(q.type==='msg'){ S.done.add(q.type+'|'+q.text); S.phase='saved'; render(); setTimeout(toIdle,2200); return; }
    S.phase='ready'; render(); setStatus('Most a nagymama mesél: nyomd meg újra a gombot a felvételhez.'); return;
  }
  if(S.phase==='ready'){ startRecording(); return; }
  if(S.phase==='recording'){ stopRecording(); return; }
  if(S.phase==='idle') setStatus(pendingQuestion()?'Most nincs kérdés. Ugorj a következő kérdés idejére.':'Minden kérdés megválaszolva. A család feltölthet újakat a „Kérdések” fülön.');
}
$('bigbtn').addEventListener('click',bigPress);
function toIdle(){ if(S.phase==='saved'){ S.phase='idle'; S.current=null; render(); } }

/* ---------- recording (real mic where allowed, otherwise simulated) ---------- */
let media=null, chunks=[], stream=null, analyser=null, meterRaf=null, simulated=false;
async function startRecording(){
  S.phase='recording'; recStart=Date.now(); render(); chunks=[]; simulated=false;
  try{
    stream=await navigator.mediaDevices.getUserMedia({audio:true});
    media=new MediaRecorder(stream); media.ondataavailable=e=>{ if(e.data.size) chunks.push(e.data); };
    media.start(); const a=ac(); if(a){ const src=a.createMediaStreamSource(stream); analyser=a.createAnalyser(); analyser.fftSize=256; src.connect(analyser); }
    setStatus('Felvétel a mikrofonodról. Mesélj valamit, aztán nyomd meg újra a gombot.');
  }catch(e){
    simulated=true; media=null; stream=null; analyser=null;
    setStatus('Itt nem érhető el a mikrofon, ezért a felvételt szimuláljuk. Nyomd meg újra a gombot, ha „befejezted”.');
  }
  track('recording_start');
  const maxSec=[180,300,600,Infinity][S.settings.maxrec];
  clearInterval(recTimer); recTimer=setInterval(()=>{ const s=Math.floor((Date.now()-recStart)/1000);
    const el=$('recTime'); if(el) el.textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0'); if(s>=maxSec) stopRecording(); },250);
  const buf=new Uint8Array(128);
  const tickMeter=()=>{ const bars=document.querySelectorAll('#meter b'); let lvl;
    if(analyser){ analyser.getByteTimeDomainData(buf); let m=0; for(const v of buf) m=Math.max(m,Math.abs(v-128)); lvl=Math.min(1,m/50); } else lvl=.25+Math.random()*.55;
    bars.forEach(b=>b.style.height=(15+Math.random()*85*lvl)+'%'); if(S.phase==='recording') meterRaf=setTimeout(tickMeter,110); };
  tickMeter();
}
function stopRecording(){
  if(S.phase!=='recording') return; clearInterval(recTimer); clearTimeout(meterRaf);
  const q=S.current, dur=Math.max(1,Math.round((Date.now()-recStart)/1000));
  const rec={q, dur, date:new Date(S.sim), url:null, simulated};
  const finish=()=>{ S.recordings.push(rec); S.done.add(q.type+'|'+q.text); renderFamily(); };
  if(media && media.state!=='inactive'){ media.onstop=()=>{ const blob=new Blob(chunks,{type:media.mimeType||'audio/webm'}); rec.url=URL.createObjectURL(blob); stream?.getTracks().forEach(t=>t.stop()); finish(); }; media.stop(); }
  else finish();
  S.phase='saved'; render(); tone(880,0,.25,'sine',.12); tone(1318,.12,.4,'sine',.12);
  track('recording_done', simulated?'simulated':'mic', false);
  setStatus('Elmentve a doboz kártyájára. A „Mit lát a család?” gombbal visszahallgathatod, és megnézheted a könyvoldalt.');
  setTimeout(toIdle,2400);
}

/* ---------- playback / story mode ---------- */
let player=null;
async function playRec(rec){
  try{speechSynthesis.cancel()}catch(e){} if(player){player.pause();player=null;}
  if(rec.url){ player=new Audio(rec.url); player.volume=Math.min(1,vol()+.1); await player.play().catch(()=>{}); }
  else { const t=SAMPLES[rec.q.text]||'Ez egy szimulált felvétel helye. Az élő oldalon itt a saját hangod szól.'; await speak(t); }
}
/* story mode: one press plays the next story (question, then grandma's answer); a press pauses;
   closing the lid pauses and remembers the spot; the next press continues a few seconds before it */
function pauseStory(){
  if(!S.story.playing) return; S.story.token++; S.story.playing=false;
  if(player){ S.story.pos=Math.max(.01,player.currentTime-3); player.pause(); } else { S.story.pos=.01; }
  try{speechSynthesis.cancel()}catch(e){} S.phase='idle'; render(); setStatus('Megállítva. A gomb megnyomására onnan folytatja.'); }
async function playStory(){
  const n=S.recordings.length; if(!n) return; S.story.idx%=n;
  const rec=S.recordings[S.story.idx], tok=++S.story.token; S.story.playing=true; S.phase='story'; S.current=rec.q; render(); track('story_play');
  setStatus(`${S.story.idx+1}. mese szól. Megállításhoz nyomd meg a gombot, vagy csukd be a könyvet.`);
  try{speechSynthesis.cancel()}catch(e){} if(player){player.pause();player=null;}
  if(!S.story.pos){ await speak((rec.q.who?rec.q.who+' kérdezte: ':'')+rec.q.text); if(tok!==S.story.token) return; }
  if(rec.url){ player=new Audio(rec.url); player.volume=Math.min(1,vol()+.1); if(S.story.pos>.5) player.currentTime=S.story.pos;
    await player.play().catch(()=>{}); await new Promise(r=>{ player.onended=r; player.onpause=r; }); }
  else await speak(SAMPLES[rec.q.text]||'Itt szól a nagyi felvett meséje.');
  if(tok!==S.story.token) return;
  S.story.playing=false; S.story.pos=0; S.story.idx=(S.story.idx+1)%n; S.phase='idle'; S.current=null; render();
  setStatus(`Vége. Következő: ${S.recordings[S.story.idx].q.text}`);
}
function playFromMenu(i){
  if(S.story.playing && S.story.idx===i){ pauseStory(); render(); return; }
  if(S.story.playing) pauseStory(); S.story.idx=i; S.story.pos=0; playStory().then(()=>render()); }

/* ---------- time skip ---------- */
$('skipTime').addEventListener('click',()=>{
  ac(); if(S.phase==='recording') stopRecording();
  const cur=pendingQuestion(); if(cur && (S.phase==='waiting'||S.phase==='ready'||S.phase==='reading')){ S.skip.add(cur.type+'|'+cur.text); try{speechSynthesis.cancel()}catch(e){} }
  S.sim=nextDue(S.sim); seedLeaves(); drawLeaves();
  if(storyActive()){ S.phase='idle'; S.current=null; setStatus('Mesedoboz módban a doboz nem kérdez, hanem a gombra mesél.'); track('time_skip'); render(); return; }
  if(pendingQuestion()){ S.phase='waiting'; S.current=null; if(!S.menu.open) chime();
    setStatus(S.lid?'Megjött az új kérdés. Nyomd meg a nagy gombot.':'Megjött az új kérdés: a borító sarkában világít a fény.'); }
  else { S.phase='idle'; setStatus('Minden kérdésre megvan a válasz. Írj újat a „Kérdések” fülön, és küldd el a dobozra.'); }
  track('time_skip'); render();
});
$('reset').addEventListener('click',()=>{ try{speechSynthesis.cancel()}catch(e){} if(S.phase==='recording') stopRecording();
  if(player){player.pause();player=null;} S=freshState(); resetDraft(); renderFamily(); render(); setStatus('Újrakezdve.'); });

/* ---------- family knob ---------- */
let holdT=null, holdStartT=0, held=false, angle=0;
/* one press opens the family menu; inside the menu a press selects */
function knobDown(e){ if(e) e.preventDefault(); if(!S.lid||!S.flap) return; ac(); }
function knobUp(){ if(!S.lid||!S.flap) return;
  if(S.menu.open) knobPress(); else openMenu(); }
knob.addEventListener('pointerdown',knobDown);
knob.addEventListener('pointerup',knobUp);
knob.addEventListener('pointerleave',()=>{ clearInterval(holdT); $('knobHold').style.setProperty('--p',0); });
knob.addEventListener('keydown',e=>{ if((e.key==='Enter'||e.key===' ')&&!e.repeat){knobDown(e);} if(e.key==='ArrowRight'||e.key==='ArrowDown'){e.preventDefault();rotate(1);} if(e.key==='ArrowLeft'||e.key==='ArrowUp'){e.preventDefault();rotate(-1);} });
knob.addEventListener('keyup',e=>{ if(e.key==='Enter'||e.key===' ') knobUp(); });
knob.addEventListener('wheel',e=>{ if(!S.flap) return; e.preventDefault(); rotate(e.deltaY>0?1:-1); },{passive:false});
$('knobLeft').addEventListener('click',()=>rotate(-1));
$('knobRight').addEventListener('click',()=>rotate(1));
let menuTimeout=null;
function bumpMenuTimeout(){ clearTimeout(menuTimeout); menuTimeout=setTimeout(()=>{ if(S.menu.open){ S.menu.open=false; S.menu.edit=false; render(); setStatus('A menü egy perc tétlenség után magától bezárult.'); } },60000); }
function openMenu(){ S.menu={open:true,idx:0,edit:false,view:null,r:0}; tick(); render(); bumpMenuTimeout(); track('menu_open');
  setStatus('Családi menü: forgasd a nyilakkal (vagy görgővel), kattints a gomb közepére a kiválasztáshoz.'); }
function rotate(dir){
  if(!S.lid||!S.flap) return; angle+=dir*24; knob.style.transform=`rotate(${angle}deg)`; tick();
  if(!S.menu.open){ setStatus('A forgatás csak a menüben működik. Nyomd meg egyszer a gombot.'); return; }
  bumpMenuTimeout();
  if(S.menu.view==='recs'){ const n=S.recordings.length+1; S.menu.r=(S.menu.r+dir+n)%n; render(); return; }
  const m=MENU[S.menu.idx];
  if(S.menu.edit){ const n=m.opts.length; S.settings[m.key]=(S.settings[m.key]+dir+n)%n;
    if(m.key==='chime') chime(); if(m.key==='volume') tone(660,0,.25,'sine',.25); }
  else S.menu.idx=(S.menu.idx+dir+MENU.length)%MENU.length;
  render();
}
function knobPress(){
  tick(); bumpMenuTimeout();
  if(S.menu.view==='recs'){ if(S.menu.r>=S.recordings.length){ S.menu.view=null; render(); return; } playFromMenu(S.menu.r); render(); return; }
  const m=MENU[S.menu.idx];
  if(m.key==='recs'){ S.menu.view='recs'; S.menu.r=0; render(); setStatus('A felvett mesék listája. Forgasd a választáshoz, nyomd meg a lejátszáshoz.'); track('menu_recs'); return; }
  if(m.key==='exit'){ S.menu.open=false; S.menu.edit=false; S.phase=storyActive()?'idle':(pendingQuestion()?'waiting':'idle'); render(); setStatus('Beállítások mentve. A nagymama csak a nagy gombot használja.'); return; }
  S.menu.edit=!S.menu.edit; if(S.menu.edit && m.key==='chime') chime();
  if(!S.menu.edit) track('setting_changed', m.key, false);
  render();
}

/* ---------- family panel ---------- */
document.querySelectorAll('.tab').forEach(t=>t.addEventListener('click',()=>{
  document.querySelectorAll('.tab').forEach(x=>x.setAttribute('aria-selected',x===t));
  document.querySelectorAll('.tabpane').forEach(p=>p.hidden=p.dataset.pane!==t.dataset.tab);
  track('tab_'+t.dataset.tab);
}));
/* ---------- family question editor: a web page, not a text file; the txt is generated when copying ---------- */
const IDEAS=['Mire költötted az első fizetésedet?','Milyen zenére táncoltatok fiatalon?','Milyen volt az esküvőtök napja?','Mi volt a legnagyobb csínytevésed?','Kitől tanultál főzni?','Milyen volt egy átlagos vasárnap gyerekkorodban?','Mi az, amire a legbüszkébb vagy az életedben?','Milyen volt a te nagymamád?','Hogyan ünnepeltétek régen a karácsonyt?','Mit tanácsolnál az unokáidnak a szerelemről?'];
let D=[], ideaAt=0;
const qkey=q=>q.type+'|'+q.text, quid=()=>Math.random().toString(36).slice(2,9);
function resetDraft(){ D=parseFile(DEFAULT_FILE).map(q=>({...q,id:quid()})); $('syncMsg').textContent=''; $('devsheet').hidden=true; renderQ(); }
function toTxt(){ return '# Nagyi meséi – a családi oldal generálta\n'+D.map(q=>q.type==='msg'?`[Üzenet] ${q.text}`:(q.who?`[${q.who}] ${q.text}`:q.text)).join('\n'); }
function renderQ(){
  const onDev=new Set(S.questions.map(qkey));
  $('qlist').innerHTML=D.map((q,i)=>{
    const st=S.done.has(qkey(q))?['done','Megválaszolva']:onDev.has(qkey(q))?['on','A dobozon']:['new','Új, küldésre vár'];
    const who=q.type==='msg'?'Üzenet a nagyinak':(q.who?esc(q.who)+' kérdezi':'A doboz kérdése');
    const av=q.type==='msg'?'':(q.who?esc(q.who.trim()[0].toUpperCase()):'');
    return `<li class="qi ${st[0]}${q.type==='msg'?' msg':''}" data-id="${q.id}"><span class="av${av?'':' doc'}">${av}</span>
      <div class="qt"><span class="qw">${who}</span><p>${esc(q.text)}</p><span class="badge">${st[1]}</span></div>
      <div class="qa"><button type="button" data-a="up" aria-label="Feljebb"${i?'':' disabled'}>↑</button><button type="button" data-a="down" aria-label="Lejjebb"${i<D.length-1?'':' disabled'}>↓</button><button type="button" data-a="del" aria-label="Törlés">×</button></div></li>`; }).join('');
  const nNew=D.filter(q=>!onDev.has(qkey(q))).length, gone=S.questions.filter(q=>!D.some(d=>qkey(d)===qkey(q))).length, moved=!gone&&!nNew&&D.map(qkey).join()!==S.questions.map(qkey).join();
  const nDone=D.filter(q=>S.done.has(qkey(q))).length;
  $('qSummary').textContent=`${D.filter(q=>q.type==='q').length} kérdés, ${nDone} megválaszolva`+(nNew||gone||moved?' · a változások küldésre várnak':' · minden a dobozon');
  $('sync').disabled=!(nNew||gone||moved);
  const ideas=[]; for(let k=0;k<IDEAS.length&&ideas.length<3;k++){ const t=IDEAS[(ideaAt+k)%IDEAS.length]; if(!D.some(d=>d.text===t)) ideas.push(t); }
  $('ideas').innerHTML=ideas.length?'<span class="small">Ötletek:</span>'+ideas.map(t=>`<button type="button" class="idea">${esc(t)}</button>`).join(''):'';
}
$('qlist').addEventListener('click',e=>{ const b=e.target.closest('button[data-a]'); if(!b) return; const id=b.closest('.qi').dataset.id, i=D.findIndex(q=>q.id===id);
  if(b.dataset.a==='del') D.splice(i,1);
  if(b.dataset.a==='up'&&i>0) [D[i-1],D[i]]=[D[i],D[i-1]];
  if(b.dataset.a==='down'&&i<D.length-1) [D[i+1],D[i]]=[D[i],D[i+1]];
  renderQ(); });
$('ideas').addEventListener('click',e=>{ const b=e.target.closest('.idea'); if(!b) return; $('qtext').value=b.textContent; ideaAt++; $('qtext').focus(); });
document.querySelectorAll('input[name="qtype"]').forEach(r=>r.addEventListener('change',()=>{ const msg=r.value==='msg'&&r.checked;
  if(!r.checked) return; $('qwho').hidden=msg; $('qtext').placeholder=msg?'Üzenet, amit a doboz felolvas, pl. Boldog születésnapot, mama!':'Írd be a kérdést…'; }));
$('qadd').addEventListener('submit',e=>{ e.preventDefault(); const text=$('qtext').value.trim(); if(!text){ $('qtext').focus(); return; }
  const type=document.querySelector('input[name="qtype"]:checked').value;
  D.push({type,who:type==='q'?$('qwho').value.trim().slice(0,30):'',text:text.slice(0,200),id:quid()});
  $('qtext').value=''; renderQ(); track('q_add',type); });
$('sync').addEventListener('click',()=>{ $('devsheet').hidden=false; $('devbar').hidden=true; $('devstep').textContent=''; $('devGo').disabled=false; $('devsheet').scrollIntoView({block:'nearest',behavior:'smooth'}); });
$('devCancel').addEventListener('click',()=>{ $('devsheet').hidden=true; });
$('devGo').addEventListener('click',()=>{
  const onDev=new Set(S.questions.map(qkey)), nNew=D.filter(q=>!onDev.has(qkey(q))).length;
  const steps=['Kérdéssor összeállítása',`Felolvasó hangok elkészítése (${nNew} új)`,'Másolás a dobozra','A nagyi haladásának megjegyzése'];
  $('devGo').disabled=true; $('devbar').hidden=false; let k=0;
  const tick=()=>{ $('devbar').style.setProperty('--p',((k+1)/steps.length*100)+'%'); $('devstep').textContent=steps[k];
    if(++k<steps.length){ setTimeout(tick,650); return; }
    setTimeout(()=>{
      const list=parseFile(toTxt()); S.questions=list; const left=list.filter(q=>!S.done.has(qkey(q))).length;
      $('devsheet').hidden=true;
      $('syncMsg').textContent=`Kész: a teljes kérdéssor a dobozon van (${nNew} új). A megválaszoltakat nem kérdezi újra, ${left} kérdés vár még a nagyira.`;
      if(S.phase==='idle' && left) setStatus('A kérdések a dobozon vannak. A következő a beállított időpontban jön, vagy ugorj oda a gombbal.');
      track('sync',String(nNew),false); render(); renderQ(); },650); };
  tick(); });
resetDraft();
function renderFamily(){
  if(typeof renderQ==='function') renderQ();
  $('recCount').textContent=S.recordings.length?`(${S.recordings.length})`:'';
  const list=$('recList');
  if(!S.recordings.length){ list.innerHTML='<div class="empty">Még nincs felvétel. Nyisd ki a könyvet, nyomd meg a nagy gombot, és válaszolj egy kérdésre.</div>'; }
  else list.innerHTML=S.recordings.map((r,i)=>`<div class="rec"><button class="play" data-i="${i}" aria-label="Lejátszás">▶</button><div><strong>${esc(r.q.text)}</strong><span>${r.q.who?esc(r.q.who)+' kérdése · ':''}${r.dur} mp · ${r.date.toLocaleDateString('hu-HU',{month:'long',day:'numeric'})}${r.simulated?' · szimulált, mintaválasszal':''}</span></div></div>`).join('');
  list.querySelectorAll('.play').forEach(b=>b.addEventListener('click',()=>{ ac(); playRec(S.recordings[+b.dataset.i]); track('playback'); }));
  $('micNote').textContent=S.recordings.some(r=>r.simulated)?'Ebben a nézetben nincs mikrofon-hozzáférés, ezért a felvételek helyén egy mintaválasz szól.':'';
  const bp=$('bookPrev');
  bp.innerHTML=S.recordings.length?'<div class="flip"><div class="flip-stage" tabindex="0" aria-label="A könyv oldalai, lapozz a nyilakkal">'+S.recordings.map((r,i)=>`<article class="page bpage leaf" style="z-index:${S.recordings.length-i}">${bookPage({who:r.q.who,q:r.q.text,
    text:r.url?'Itt jelenik meg a felvétel szövege. A valódi rendszer automatikusan leírja, a család pedig átnézi és szerkeszti.':(SAMPLES[r.q.text]||'Itt jelenik meg a mese leírt szövege.'),
    date:r.date.toLocaleDateString('hu-HU',{month:'long',day:'numeric'}),folio:12+i*2})}</article>`).join('')
      +'</div><div class="flip-nav"><button type="button" class="flip-btn" data-d="-1" aria-label="Előző oldal">‹</button><span class="flip-count"></span><button type="button" class="flip-btn" data-d="1" aria-label="Következő oldal">›</button></div></div>'
    :'<div class="empty">A könyv oldalai a felvételekből készülnek. Válaszolj egy kérdésre, és itt megjelenik.</div>';
  if(S.recordings.length) setupFlip(bp);
}
/* the book preview turns like real pages: buttons, swipe or arrow keys */
let bookAt=0;
function setupFlip(root){
  const leaves=[...root.querySelectorAll('.leaf')], n=leaves.length, stage=root.querySelector('.flip-stage');
  bookAt=Math.min(bookAt,n-1);
  const show=()=>{ leaves.forEach((l,k)=>l.classList.toggle('turned',k<bookAt)); root.querySelector('.flip-count').textContent=`${bookAt+1} / ${n}`;
    root.querySelector('[data-d="-1"]').disabled=bookAt===0; root.querySelector('[data-d="1"]').disabled=bookAt===n-1; };
  const go=d=>{ const t=Math.max(0,Math.min(n-1,bookAt+d)); if(t===bookAt) return; bookAt=t; show(); track('book_flip'); };
  root.querySelectorAll('.flip-btn').forEach(b=>b.addEventListener('click',()=>go(+b.dataset.d)));
  stage.addEventListener('keydown',e=>{ if(e.key==='ArrowRight'){e.preventDefault();go(1);} if(e.key==='ArrowLeft'){e.preventDefault();go(-1);} });
  let x0=null; stage.addEventListener('pointerdown',e=>{ x0=e.clientX; });
  stage.addEventListener('pointerup',e=>{ if(x0===null) return; const dx=e.clientX-x0; x0=null; if(Math.abs(dx)>40) go(dx<0?1:-1); else if(e.target.closest('.leaf')) go(1); });
  show();
}
/* ---------- a page of the printed book: paper, botanical sprig, running head, drop cap, QR, folio ---------- */
function bpRand(str){ let h=2166136261; for(const ch of str){ h^=ch.charCodeAt(0); h=Math.imul(h,16777619); } return ()=>{ h^=h<<13; h^=h>>>17; h^=h<<5; return ((h>>>0)%10000)/10000; }; }
function bpQR(seed){ const N=21, r=bpRand(seed), on=[];
  const finder=(x,y)=>{ for(let i=0;i<7;i++)for(let j=0;j<7;j++){ const edge=i===0||i===6||j===0||j===6, core=i>=2&&i<=4&&j>=2&&j<=4; if(edge||core) on.push([x+i,y+j]); } };
  finder(0,0); finder(14,0); finder(0,14);
  const res=(x,y)=>(x<8&&y<8)||(x>12&&y<8)||(x<8&&y>12);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){ if(res(x,y)) continue; if(y===6||x===6){ if((x+y)%2===0) on.push([x,y]); continue; } if(r()<.47) on.push([x,y]); }
  return `<svg viewBox="-1 -1 23 23" class="qrc" aria-hidden="true"><rect x="-1" y="-1" width="23" height="23" fill="#fff"/><path fill="#2b2a25" d="${on.map(([x,y])=>`M${x} ${y}h1v1h-1z`).join('')}"/></svg>`; }
const BP_SPRIG=(()=>{ const P=t=>{ const u=1-t; return [u*u*u*196+3*u*u*t*150+3*u*t*t*96+t*t*t*40, u*u*u*6+3*u*u*t*40+3*u*t*t*70+t*t*t*150]; };
  const cols=['#8fa38a','#a9b9a3','#c9b79a','#7c9178','#b8c6b0']; let leaves='';
  for(let i=0;i<11;i++){ const t=.06+i*.085, [x,y]=P(t), [x2,y2]=P(Math.min(1,t+.01)), ang=Math.atan2(y2-y,x2-x)*180/Math.PI, side=i%2?1:-1, len=17-i*.6;
    leaves+=`<ellipse cx="${(x+side*9).toFixed(1)}" cy="${(y-side*4).toFixed(1)}" rx="${len.toFixed(1)}" ry="${(len*.42).toFixed(1)}" transform="rotate(${(ang+side*38).toFixed(1)} ${(x+side*9).toFixed(1)} ${(y-side*4).toFixed(1)})" fill="${cols[i%cols.length]}"/>`; }
  return `<svg class="sprig" viewBox="0 0 200 170" aria-hidden="true"><path d="M196 6C150 40 96 70 40 150" fill="none" stroke="#9aa892" stroke-width="1.6" stroke-linecap="round"/>${leaves}</svg>`; })();
function bpChapter(q){ q=q.toLowerCase();
  if(/játék|kislány|kicsi|gyerek|iskol|házatok/.test(q)) return 'Gyerekkor';
  if(/nagypap|megismer|esküv|szerel|udvar/.test(q)) return 'Szerelem';
  if(/munk|fizet|varrod/.test(q)) return 'Munka';
  if(/ünnep|karácsony|főz|étel|recept/.test(q)) return 'Ünnepek';
  return 'Emlékek'; }
function bookPage({who,q,text,date,folio}){
  return `${BP_SPRIG}<div class="rh"><span>Nagyi meséi</span><span>${esc(bpChapter(q))}</span></div>
    <span class="who">${who?esc(who)+' kérdezte':'A doboz kérdése'}${date?' · '+esc(date):''}</span>
    <h4>${esc(q)}</h4><p>${esc(text)}</p>
    <div class="orn" aria-hidden="true"><svg viewBox="0 0 24 12"><ellipse cx="12" cy="6" rx="6" ry="2.6" transform="rotate(-20 12 6)" fill="currentColor"/></svg></div>
    <div class="foot">${bpQR(q)}<span>Olvasd be, és hallgasd meg a nagyi hangján.</span><em class="pno">${folio}</em></div>`; }

/* the three pages fanned out in the book section use the same page design */
document.querySelectorAll('#fan .fpage').forEach((pg,i)=>{ const who=(pg.querySelector('.who')||{}).textContent||'';
  pg.classList.add('bpage');
  pg.innerHTML=bookPage({who:/kérdezte/.test(who)?who.replace(' kérdezte',''):'',q:pg.querySelector('h4').textContent,text:pg.querySelector('p').textContent,
    date:['január 11.','március 1.','január 18.'][i]||'',folio:[9,27,14][i]||i+1}); });
renderFamily(); render();

/* ---------- pre-order ---------- */
$('orderForm').addEventListener('submit',async e=>{
  e.preventDefault(); const f=e.target, err=$('formErr'); err.textContent='';
  const fd=new FormData(f); const name=(fd.get('name')||'').trim(), email=(fd.get('email')||'').trim();
  if(!name){ err.textContent='Add meg a neved.'; $('f-name').focus(); return; }
  if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)){ err.textContent='Ellenőrizd az e-mail-címet, pl. nev@pelda.hu.'; $('f-email').focus(); return; }
  if(!$('f-consent').checked){ err.textContent='Az előrendeléshez fogadd el az adatkezelést.'; return; }
  if(fd.get('website')) return; // bot
  const gift=$('f-gift').checked, giftTo=(fd.get('giftTo')||'').trim();
  if(gift && !giftTo){ err.textContent='Írd be, kinek szól az ajándékkártya.'; $('f-gto').focus(); return; }
  { const w=$('f-when').value, d=$('f-wdate').value, needs=/^Születésnap/.test(w), shown=!$('wdateField').hidden;
    if(shown && needs && !d){ err.textContent='Válaszd ki a naptárban, melyik napra kéred.'; $('f-wdate').focus(); return; }
    if(shown && d && (d<CONFIG.earliestDate || d>CONFIG.latestDate)){ err.textContent='Ezt a napot még nem tudjuk vállalni. A legkorábbi: '+window.huDate(CONFIG.earliestDate)+'.'; $('f-wdate').focus(); return; } }
  if(gift && fd.get('giftFormat')!=='PDF' && (!(fd.get('giftCity')||'').trim()||!(fd.get('giftStreet')||'').trim())){ err.textContent='Add meg a postacímet a laminált kártyához.'; $('f-gzip').focus(); return; }
  const payload={kind:'preorder',session:SESSION,ts:new Date().toISOString(),name,email,earlyBird:(CONFIG.earlyBird&&CONFIG.earlyBird.on)?'igen':'nem',
    plan:fd.get('plan'),cover:fd.get('cover'),ink:fd.get('ink'),bookInterest:fd.get('bookInterest')?'igen':'nem',color:fd.get('color'),for:fd.get('for'),when:fd.get('when'),qty:fd.get('qty'),
    engrave:(fd.get('engrave')||'').trim(),message:(fd.get('message')||'').trim(),news:!!fd.get('news'),
    triedDemo:[...sentOnce].filter(x=>/lid_open|recording_start|menu_open|sync/.test(x)).join(','),
    gift, giftTo, giftFrom:(fd.get('giftFrom')||'').trim(), giftMsg:(fd.get('giftMsg')||'').trim(), utm:UTM,
    whenDate:$('wdateField').hidden?'':(fd.get('whenDate')||''),
    giftFormat:gift?(fd.get('giftFormat')||'PDF'):'', giftAddress:gift&&fd.get('giftFormat')!=='PDF'?[(fd.get('giftCity')||'').trim(),(fd.get('giftStreet')||'').trim()].filter(Boolean).join(', '):'',
    giftDesign:gift?(()=>{const d=window.giftCardData();return d.art+', '+d.color;})():''};
  payload.ref='NM-'+Date.now().toString(36).toUpperCase()+'-'+SESSION.slice(0,4).toUpperCase();
  { const base=(CONFIG.earlyBird&&CONFIG.earlyBird.on)?CONFIG.earlyBird.price:CONFIG.price, g=window.nmGift&&window.nmGift.claimed();
    payload.discount=g?window.nmGift.percent+'% ajándékkedvezmény':''; payload.unitPrice=(g?window.nmGift.apply(base):base).replace(/ /g,' '); }
  const prepay=gift&&payload.giftFormat!=='PDF'; const pinfo=prepay?window.giftPayInfo():null;
  payload.payment=prepay?((pinfo.mode==='deposit'?'kártya + előleg':pinfo.mode==='card'?'kártya':'teljes összeg')+', fizetésre vár: '+window.ftStr(pinfo.total).replace(/\u00a0/g,' ')):'nem kell most';
  const btn=$('submitBtn'); btn.disabled=true; btn.textContent='Küldés…';
  /* the card PDF rides along with the order, so the confirmation e-mail can carry it */
  window._nmPdf=null;
  if(gift && CONFIG.endpoint){ try{ const blob=await window.giftCardPdf(window.giftCardData()); window._nmPdf=blob;
      payload.pdf=await new Promise((res,rej)=>{ const r=new FileReader(); r.onload=()=>res(String(r.result).split(',')[1]); r.onerror=rej; r.readAsDataURL(blob); }); }catch(e){} }
  const ok=await send(payload);
  const live=!!CONFIG.endpoint;
  if(live && !ok){ btn.disabled=false; btn.textContent='Előrendelem, fizetés nélkül'; err.textContent='Nem sikerült elküldeni. Ellenőrizd az internetkapcsolatot, és próbáld újra.'; return; }
  pixel('track','Lead',{content_name:payload.plan,content_category:gift?'ajandekkartya':'elorendeles'});
  let cardHtml='';
  let cardData=null;
  if(gift){ cardData=window.giftCardData(); const cv=document.createElement('canvas'); await window.drawGiftCard(cv,cardData);
    const url=cv.toDataURL('image/jpeg',.9), lam=payload.giftFormat!=='PDF';
    cardHtml=`<img class="cardprev" src="${url}" alt="Ajándékkártya ${esc(giftTo)} részére">
      <div class="acts"><button type="button" class="btn btn-primary btn-sm" id="gcPdf">Kártya letöltése PDF-ben</button>
      ${CONFIG.depositLink?`<a class="btn btn-sm" style="border-color:var(--line)" href="${esc(CONFIG.depositLink)}" target="_blank" rel="noopener">${esc(CONFIG.depositText)}</a>`:''}</div>
      <p class="note" id="gcPdfMsg">${lam?`A laminált kártyát díszdobozban postázzuk ide: ${esc(payload.giftAddress)} (${esc((CONFIG.giftPrint||{}).note||'')}). A PDF-et addig is kinyomtathatod.`:'Kétoldalas, A6-os (képeslap méretű) PDF. Nyomtasd ki vastagabb papírra, vagy küldd el üzenetben.'}</p>`; track('gift_card');
  }
  let payHtml='', payUrl='';
  if(prepay){ if(pinfo.link){ const u=new URL(pinfo.link); u.searchParams.set('prefilled_email',email); u.searchParams.set('client_reference_id',payload.ref); payUrl=u.toString();
      try{ localStorage.setItem('nm_ref',payload.ref); }catch(e){}
      payHtml=`<div class="giftopt" style="margin:6px 0"><b>Még egy lépés: a fizetés</b><span class="small">${pinfo.mode==='deposit'?'Most a kártya díját és egy visszajáró előleget fizeted, a maradékot a szállítás előtt kérjük.':pinfo.mode==='card'?'Most csak a kártya díját fizeted.':'A laminált ajándékkártyás rendelés előre fizetős.'} Fizetendő: <b>${esc(window.ftStr(pinfo.total))}</b>${pinfo.mode!=='card'&&pinfo.qty>1?` (a Stripe oldalán ${pinfo.mode==='full'?'a doboz':'az előleg'} mennyiségét állítsd ${pinfo.qty} db-ra)`:''}. Rendelésazonosító: ${esc(payload.ref)}</span>
        <a class="btn btn-primary paybtn" href="${esc(payUrl)}" target="_blank" rel="noopener" id="payBtn">Fizetés a Stripe-on →</a></div>`; }
    else payHtml=`<div class="giftopt" style="margin:6px 0"><b>Fizetés</b><span class="small">A díszdobozos kártyánál most ${esc(window.ftStr(pinfo.total))} fizetendő. A fizetési linket 24 órán belül elküldjük a ${esc(email)} címre. Rendelésazonosító: ${esc(payload.ref)}</span></div>`; }
  $('orderBox').innerHTML=`<div class="thanks" role="status"><h3>Köszönjük, ${esc(name.split(' ').slice(-1)[0]||name)}!</h3>
    <p>Az előrendelésedet rögzítettük: ${esc(payload.qty)} db · ${esc(payload.plan)} · ${esc(payload.color)}.</p>
    ${payHtml}${cardHtml}
    <p class="note">${prepay||(CONFIG.depositLink&&gift)?'':'Fizetni most nem kell. '}A ${esc(email)} címre írunk, amikor elindul a gyártás. A doboz ${esc(CONFIG.giftDelivery)} érkezik.</p>
    ${live?'':'<p class="note"><b>Bemutató mód:</b> ez az előnézet nem küld adatot. Az élő oldalon ez a sor a Google Táblázatba kerül.</p>'}</div>`;
  const payBtn=document.getElementById('payBtn'); if(payBtn) payBtn.addEventListener('click',()=>track('pay_click',payload.ref,false));
  { const ob=$('orderBox'), y=ob.getBoundingClientRect().top+window.scrollY-90; window.scrollTo({top:Math.max(0,y),behavior:'instant'}); }
  { const first=esc(name.split(' ').slice(-1)[0]||name), dlg=document.createElement('dialog'); dlg.className='okmodal'; dlg.setAttribute('aria-labelledby','okT');
    dlg.innerHTML=`<div class="in"><span class="tick"><svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span>
      <h3 id="okT">Sikeres előrendelés!</h3>
      <p>Köszönjük, ${first}! ${live?`Visszaigazolást küldtünk a ${esc(email)} címre, és ugyanide írunk, amikor elindul a gyártás.`:`A ${esc(email)} címre írunk, amikor elindul a gyártás.`} Most fizetni nem kell.</p>
      ${gift?`<p>Az ajándékkártyád elkészült: letöltheted PDF-ben, és kinyomtathatod.${live&&payload.pdf?' A visszaigazoló levélhez is csatoltuk.':''}</p>`:''}
      <p class="share-ask"><b>Adjátok össze a testvéreiddel?</b> Küldd el nekik egy koppintással, ők is előrendelhetik vagy beszállhatnak.</p>
      <div class="acts">${gift?'<button type="button" class="btn btn-primary btn-sm" data-ok="pdf">Kártya letöltése PDF-ben</button>':''}<button type="button" class="btn btn-sm btn-line" data-ok="share">Elküldöm a testvéremnek</button><button type="button" class="btn btn-sm ${gift?'btn-line':'btn-primary'}" data-ok="close">Rendben</button></div><p class="small" data-share-msg></p></div>`;
    document.body.appendChild(dlg);
    dlg.addEventListener('click',async e=>{ const k=e.target.closest('[data-ok]')?.dataset.ok; if(e.target===dlg||k==='close'){ dlg.close(); } else if(k==='pdf'){ document.getElementById('gcPdf')?.click(); dlg.close(); }
      else if(k==='share'){ track('share','koszono',false); const u=location.origin+location.pathname+'?utm_source=ajanlas&utm_medium=koszono', w={'Nagymamának':'nagyinak','Nagypapának':'papának','Édesanyámnak':'anyának','Édesapámnak':'apának'}[payload.for]||'', t='Előrendeltem ezt ajándékba'+(w?' '+w:'')+': egy könyv, ami hetente kérdez, és megőrzi a meséit a hangjával együtt. Nézd meg, beszállsz? ';
        if(navigator.share){ try{ await navigator.share({title:'Nagyi meséi',text:t,url:u}); return; }catch(x){ if(x&&x.name==='AbortError') return; } }
        try{ await navigator.clipboard.writeText(t+u); dlg.querySelector('[data-share-msg]').textContent='A link és az üzenet a vágólapon van, beillesztheted Messengerbe vagy WhatsAppba.'; }catch(x){ dlg.querySelector('[data-share-msg]').textContent=u; } } });
    dlg.addEventListener('close',()=>{ dlg.remove(); document.getElementById('gcPdf')?.focus({preventScroll:true}); });
    try{ dlg.showModal(); }catch(e){ dlg.setAttribute('open',''); } }
  if(payUrl && window.top===window && !(window.claude&&window.claude.use)) setTimeout(()=>{ location.href=payUrl; },1800);
  const pb=document.getElementById('gcPdf');
  if(pb) pb.addEventListener('click',async()=>{ pb.disabled=true; const t=pb.textContent; pb.textContent='PDF készül…';
    try{ const blob=window._nmPdf||await window.giftCardPdf(cardData); await window.saveGiftBlob(blob,'nagyi-mesei-ajandekkartya.pdf'); track('gift_pdf'); }
    catch(e){ document.getElementById('gcPdfMsg').textContent='A PDF most nem készült el. Ellenőrizd az internetkapcsolatot, és próbáld újra.'; }
    pb.disabled=false; pb.textContent=t; });
});

/* ---------- custom occasion date ---------- */
(()=>{ const $=id=>document.getElementById(id), sel=$('f-when'), fld=$('wdateField'), inp=$('f-wdate'); if(!sel||!inp) return;
  const M=['január','február','március','április','május','június','július','augusztus','szeptember','október','november','december'];
  window.huDate=iso=>{ const [y,m,d]=String(iso).split('-').map(Number); return `${y}. ${M[m-1]} ${d}.`; };
  inp.min=CONFIG.earliestDate; inp.max=CONFIG.latestDate;
  $('wdateHint').textContent=`A naptárban ${window.huDate(CONFIG.earliestDate)} és a későbbi napok választhatók: anyák napja előtt készülnek el az első dobozok, utána tudjuk biztosan vállalni a kért napot.`;
  function upd(){ const v=sel.value, custom=/^Születésnap|^Csak úgy/.test(v); fld.hidden=!custom;
    $('wdateOpt').textContent=/^Csak úgy/.test(v)?'(nem kötelező)':'';
    if(custom && !inp.value) inp.value=''; }
  sel.addEventListener('change',()=>{ upd(); if(!fld.hidden){ track('when_custom',sel.value,false); } });
  const pick=()=>{ $('wdatePick').textContent=inp.value?'Kiválasztva: '+window.huDate(inp.value):''; };
  inp.addEventListener('change',()=>{ if(inp.value && inp.value<CONFIG.earliestDate) inp.value=CONFIG.earliestDate; if(inp.value && inp.value>CONFIG.latestDate) inp.value=CONFIG.latestDate; pick(); });
  inp.addEventListener('input',pick);
  upd();
})();

/* ---------- scroll cue ---------- */
(()=>{ const cue=document.getElementById('scrollCue'); if(!cue) return; let done=false, t=null;
  const place=()=>{ const c=document.querySelector('.consent'); cue.style.bottom=c?`calc(${Math.round(c.getBoundingClientRect().height)+34}px + env(safe-area-inset-bottom,0px))`:''; };
  const hide=()=>{ if(done) return; done=true; cue.classList.remove('show'); clearTimeout(t); setTimeout(()=>cue.remove(),1000); };
  t=setTimeout(()=>{ if(!done && window.scrollY<40){ place(); cue.classList.add('show'); } },1400);
  addEventListener('scroll',()=>{ if(window.scrollY>40) hide(); },{passive:true});
  new MutationObserver(place).observe(document.body,{childList:true});
  cue.addEventListener('click',()=>{ const h=document.querySelector('.hero2'); window.scrollBy({top:Math.round(innerHeight*.6),behavior:'smooth'}); hide(); });
})();

/* ---------- return from Stripe ---------- */
(()=>{ let q; try{ q=new URLSearchParams(location.search); }catch(e){ return; } if(!q.has('fizetve')) return;
  let ref=''; try{ ref=localStorage.getItem('nm_ref')||''; }catch(e){}
  try{ send({kind:'event',session:SESSION,event:'stripe_paid',detail:(ref+' '+(q.get('fizetve')||'')).trim().slice(0,200),page:location.pathname}); }catch(e){}
  const b=document.createElement('div'); b.className='paid-banner'; b.setAttribute('role','status');
  b.innerHTML='Köszönjük, a fizetés sikerült! A laminált ajándékkártyát hamarosan postázzuk, a visszaigazolást e-mailben is megkapod.<button type="button">Bezárás</button>';
  b.querySelector('button').onclick=()=>b.remove(); document.body.appendChild(b);
  try{ history.replaceState(null,'',location.pathname+location.hash); }catch(e){}
})();

/* ---------- premium additions ---------- */
(()=>{
  const $=id=>document.getElementById(id);
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

  /* hero voice sample: only shown when a real recording is configured */
  if(CONFIG.heroAudio){
    const cap=document.querySelector('.cap[data-cap="0"]');
    const b=document.createElement('button'); b.className='listen'; b.type='button';
    b.innerHTML=`<span class="pl"><svg viewBox="0 0 14 14" fill="currentColor"><path d="M3 1.5v11l9-5.5z"/></svg></span><span class="meta"><b>${esc(CONFIG.heroAudioTitle||'Hallgasd meg')}</b><span>${esc(CONFIG.heroAudioSub||'')}</span></span><span class="wave">${'<i></i>'.repeat(16)}</span>`;
    cap.insertBefore(b, cap.querySelector('p.sub').nextSibling);
    const audio=new Audio(CONFIG.heroAudio); audio.preload='none'; let raf=null;
    const bars=[...b.querySelectorAll('.wave i')];
    const pause='<svg viewBox="0 0 14 14" fill="currentColor"><path d="M3 1.5h3v11H3zM8 1.5h3v11H8z"/></svg>', play=b.querySelector('.pl').innerHTML;
    const anim=()=>{ bars.forEach(x=>x.style.height=(20+Math.random()*80)+'%'); raf=setTimeout(anim,120); };
    const stop=()=>{ b.classList.remove('playing'); b.querySelector('.pl').innerHTML=play; clearTimeout(raf); bars.forEach(x=>x.style.height='30%'); };
    b.addEventListener('click',()=>{ if(audio.paused){ audio.play().then(()=>{ b.classList.add('playing'); b.querySelector('.pl').innerHTML=pause; anim(); track('hero_audio'); }).catch(()=>{}); } else { audio.pause(); stop(); } });
    audio.addEventListener('ended',stop); audio.addEventListener('pause',stop);
  }

  /* real product photo section, when configured */
  const album=[].concat(CONFIG.album||[]).filter(x=>x&&x.img);
  if(album.length){
    const sec=document.createElement('section'); sec.className='photo-sec';
    sec.innerHTML=`<div class="wrap"><figure class="rv album" aria-roledescription="képnézegető" aria-label="Látványtervek">
      <div class="al-track" tabindex="0">${album.map((x,i)=>`<div class="al-slide" role="group" aria-label="${i+1} / ${album.length}: ${esc(x.cap||'')}"><div class="pic"><img ${i===0?'fetchpriority="high"':'loading="lazy"'} decoding="async" src="${esc(x.img)}-1080.webp" srcset="${esc(x.img)}-640.webp 640w, ${esc(x.img)}-1080.webp 1080w" sizes="(max-width:700px) 86vw, 50vw" width="1080" height="1080" alt="${esc(x.alt||x.cap||'A Nagyi meséi doboz')}" loading="${i<2?'eager':'lazy'}" decoding="async"><span class="tag">Látványterv</span></div>${x.cap?`<span class="al-cap">${esc(x.cap)}</span>`:''}</div>`).join('')}</div>
      <div class="al-bar">${CONFIG.productImageCaption?`<figcaption>${esc(CONFIG.productImageCaption)}</figcaption>`:'<span></span>'}
        <div class="al-nav"><span class="al-count" aria-live="polite"></span><button type="button" class="al-btn" data-d="-1" aria-label="Előző kép"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg></button><button type="button" class="al-btn" data-d="1" aria-label="Következő kép"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg></button></div></div>
    </figure></div>`;
    $('demo').before(sec);
    const tr=sec.querySelector('.al-track'), slides=[...tr.children], cnt=sec.querySelector('.al-count'), btns=sec.querySelectorAll('.al-btn');
    const step=()=>slides.length>1?slides[1].offsetLeft-slides[0].offsetLeft:tr.clientWidth;
    const perView=()=>Math.max(1,Math.round(tr.clientWidth/step()));
    const update=()=>{ const i=Math.round(tr.scrollLeft/step()), pv=perView(), last=Math.min(slides.length,i+pv);
      cnt.textContent=pv>1?`${i+1}–${last} / ${slides.length}`:`${i+1} / ${slides.length}`;
      btns[0].disabled=tr.scrollLeft<4; btns[1].disabled=tr.scrollLeft+tr.clientWidth>=tr.scrollWidth-4; };
    let seen=false;
    btns.forEach(bt=>bt.addEventListener('click',()=>{ tr.scrollBy({left:+bt.dataset.d*step(),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}); if(!seen){ seen=true; track('album_browse'); } }));
    tr.addEventListener('keydown',e=>{ if(e.key==='ArrowRight'||e.key==='ArrowLeft'){ e.preventDefault(); btns[e.key==='ArrowRight'?1:0].click(); } });
    let raf; tr.addEventListener('scroll',()=>{ cancelAnimationFrame(raf); raf=requestAnimationFrame(update); },{passive:true});
    addEventListener('resize',update); update();
  }

  /* reviews: only real ones from CONFIG */
  if(Array.isArray(CONFIG.reviews) && CONFIG.reviews.length){
    $('velemenyek').hidden=false;
    $('reviews').innerHTML=CONFIG.reviews.map(r=>`<figure><blockquote>„${esc(r.text)}”</blockquote><figcaption>${esc(r.name)}${r.place?' · '+esc(r.place):''}</figcaption></figure>`).join('');
  }

  /* family view toggle */
  const grid=document.querySelector('.demo-grid'), fb=$('familyBtn');
  const setFam=open=>{ grid.classList.toggle('collapsed',!open); fb.textContent=open?'Családi nézet bezárása':'Mit lát a család?'; if(open) track('family_open'); };
  fb.addEventListener('click',()=>setFam(grid.classList.contains('collapsed')));
  window.openFamily=()=>setFam(true);

  /* configurator */
  const COLORS={'Zsályazöld':['#93a88e','#7c9178'],'Terrakotta':['#c27a58','#a5603f'],'Éjkék':['#3f4f6b','#2e3a50'],'Grafit':['#6b6f72','#54585b']};
  /* cover motifs: two-colour relief (motif colour on the cover colour); the cover colour also cuts details into the motif */
  const COVER_ART=(()=>{
    const f=n=>n.toFixed(1);
    // wreath: two arcs of leaves around the brand mark, berries between
    const leafD='M0 -9C5.2 -5 5.2 4 0 9C-5.2 4 -5.2 -5 0 -9Z';
    let wr=''; const cx=80, cy=96, rx=50, ry=62;
    for(const side of [-1,1]){ for(let k=0;k<11;k++){ const t=(-62+k*15.5)*Math.PI/180, x=cx+side*rx*Math.cos(t), y=cy+ry*Math.sin(t);
        const ang=Math.atan2(ry*Math.cos(t), -side*rx*Math.sin(t))*180/Math.PI+ (k%2?28:-28)*side, s=1.05-k*.025;
        wr+=`<g transform="translate(${f(x)} ${f(y)}) rotate(${f(ang+90)}) scale(${f(s*1.6)})"><path d="${leafD}"/><path class="cutl" d="M0 -6.5V6.5"/></g>`;
        if(k%3===1) wr+=`<circle cx="${f(cx+side*(rx-9)*Math.cos(t+.12))}" cy="${f(cy+(ry-9)*Math.sin(t+.12))}" r="2.6"/>`; } }
    for(let k=0;k<6;k++) wr+=`<ellipse cx="80" cy="${f(96-8)}" rx="4.2" ry="7.6" transform="rotate(${k*60} 80 96)"/>`;
    wr+='<circle class="cut" cx="80" cy="96" r="4.2"/><circle cx="80" cy="96" r="2.2"/>';
    wr+='<path d="M80 162l-3.5 6h7z"/>';
    // songbird on a twig
    let sw='<path class="line" d="M22 136C58 126 100 128 142 118"/>'+
      '<path d="M50 106C50 85 67 73 86 75C96 62 113 62 119 73C113 73 109 77 109 83C117 98 109 118 88 122C73 124 58 118 50 106Z"/>'+
      '<path d="M52 104L28 91L38 108L26 119L56 113Z"/><path d="M119 72L130 75L119 79Z"/>'+
      '<path class="cutl" d="M64 96C74 89 89 91 98 102"/><path class="cutl" d="M68 105C78 100 89 102 96 109"/><circle class="cut" cx="109" cy="74" r="2.3"/>'+
      '<path class="line" style="stroke-width:2" d="M84 121L82 130M95 119L95 128"/>';
    const leafB='M0 -9C5.2 -5 5.2 4 0 9C-5.2 4 -5.2 -5 0 -9Z';
    for(const [x,y,r] of [[34,126,-70],[46,138,-120],[124,116,-60],[136,128,-110]]) sw+=`<g transform="translate(${x} ${y}) rotate(${r}) scale(1.3)"><path d="${leafB}"/><path class="cutl" d="M0 -6.5V6.5"/></g>`;
    sw+='<circle cx="62" cy="142" r="2.6"/><circle cx="68" cy="146" r="2.2"/><circle cx="58" cy="40" r="2.2"/><circle cx="70" cy="30" r="1.6"/><circle cx="46" cy="34" r="1.6"/>';
    // folk flower: tulip, rosette and bud with cut veins, dots above
    let fk='<path d="M80 86C59 80 51 59 55 36C63 46 71 52 80 61C89 52 97 46 105 36C109 59 101 80 80 86Z"/>'+
      '<path class="cuts" d="M80 66C73 54 73 40 80 27C87 40 87 54 80 66Z"/><path d="M80 62C74 52 74 41 80 30C86 41 86 52 80 62Z"/><circle class="cut" cx="80" cy="76" r="3.2"/>'+
      '<path class="line" d="M80 86C80 112 78 146 80 190"/>'+
      '<path d="M79 156C59 152 45 137 41 116C60 118 74 133 79 156Z"/><path class="cutl" d="M77 153C65 145 53 132 46 120"/>'+
      '<path d="M81 140C101 136 115 121 119 100C100 102 86 117 81 140Z"/><path class="cutl" d="M83 137C95 129 107 116 114 104"/>'+
      '<path class="line" d="M79 124C66 115 56 102 48 88"/><path class="line" d="M81 110C94 102 103 90 110 76"/>';
    for(let k=0;k<8;k++) fk+=`<ellipse cx="46" cy="${f(80-9)}" rx="3.6" ry="7.5" transform="rotate(${k*45} 46 80)"/>`;
    fk+='<circle class="cut" cx="46" cy="80" r="4"/><circle cx="46" cy="80" r="2"/>';
    fk+='<path d="M112 52C121 60 121 71 112 78C103 71 103 60 112 52Z"/><path class="cutl" d="M112 58V74"/>';
    fk+='<circle cx="64" cy="20" r="2.6"/><circle cx="80" cy="12" r="2.6"/><circle cx="96" cy="20" r="2.6"/><circle cx="30" cy="66" r="2"/><circle cx="128" cy="46" r="2"/>';
    // geometric: art-deco diamond frame, neutral for anyone
    const dia=(cx,cy,h)=>`M${cx} ${cy-h}L${cx+h} ${cy}L${cx} ${cy+h}L${cx-h} ${cy}Z`;
    let ge=`<path fill-rule="evenodd" d="${dia(80,96,54)}${dia(80,96,45)}"/>`+
      `<path d="${dia(80,96,32)}"/><path class="cutl" style="stroke-width:1.6" d="M80 70V122M54 96H106"/><path class="cut" d="${dia(80,96,8)}"/>`;
    for(const [x,y] of [[80,32],[144,96],[80,160],[16,96]]) ge+=`<path d="${dia(x,y,4.5)}"/>`;
    for(const [x,y] of [[80,32],[80,160]]) ge+=`<path class="line" style="stroke-width:1.6" d="M${x} ${y<96?y-14:y+8}V${y<96?y-8:y+14}"/>`;
    ge+=`<path class="line" style="stroke-width:1.6" d="M53 69L45 61M107 69L115 61M53 123L45 131M107 123L115 131"/>`;
    // mountains: two peaks with cut snow caps, sun, pines, ground line
    let mo='<circle cx="118" cy="56" r="11"/><path class="line" style="stroke-width:1.6" d="M118 36V40M98 56H102M134 56H138M104 42L107 45M132 42L129 45"/>'+
      '<path d="M16 150L58 80L76 108L98 70L144 150Z"/>'+
      '<path class="cut" d="M49 95L58 80L67 95L62 91L58 98L54 91Z"/><path class="cut" d="M88 87L98 70L108 87L102 83L98 90L94 83Z"/>'+
      '<path class="cutl" style="stroke-width:1.6" d="M58 100L50 132M98 92L88 140M120 112L128 138"/>'+
      '<g style="stroke:var(--c);stroke-width:2;stroke-linejoin:round"><path d="M30 136L41 154H19Z"/><path d="M30 126L39 142H21Z"/><path d="M132 138L142 156H122Z"/><path d="M132 130L140 144H124Z"/></g>'+
      '<path class="line" style="stroke-width:2" d="M10 158H150"/><path class="line" style="stroke-width:1.6" d="M40 168H120M60 176H100"/>';
    const wrap=b=>`<svg viewBox="0 0 160 210" aria-hidden="true">${b}</svg>`;
    return {'Koszorú':wrap(wr),'Madárka':wrap(sw),'Népi virág':wrap(fk),'Geometria':wrap(ge),'Hegyek':wrap(mo)};
  })();
  window.NM_ART=COVER_ART;
  const INKS={'Krém':'#f1e7d3','Mustár':'#d6a645','Tónusos':''};
  const book=$('cfgBook'), nameEl=$('cfgName'), txt=$('cfgText');
  document.querySelectorAll('#cfgArts .art').forEach(l=>{ l.querySelector('.art-prev').innerHTML=COVER_ART[l.querySelector('input').value]; });
  function paint(){
    const col=document.querySelector('input[name="cfgcolor"]:checked').value;
    const art=document.querySelector('input[name="cfgart"]:checked').value;
    if(book.dataset.art!==art){ const el=$('cfgArt'); el.innerHTML=COVER_ART[art]; if(book.dataset.art){ [...el.querySelector('svg').children].forEach((c,i)=>{ const w=document.createElementNS('http://www.w3.org/2000/svg','g'); c.replaceWith(w); w.appendChild(c); w.style.setProperty('--d',i); }); el.classList.remove('grow'); void el.offsetWidth; el.classList.add('grow'); } }
    if(book.dataset.col && book.dataset.col!==col){ book.classList.remove('turn'); void book.offsetWidth; book.classList.add('turn'); }
    book.dataset.col=col; book.dataset.art=art;
    const ink=document.querySelector('input[name="cfgink"]:checked').value; book.dataset.ink=ink; book.style.setProperty('--ink',INKS[ink]||'');
    const nm=txt.value.trim();
    $('h-color').value=col; $('h-cover').value=art; $('h-ink').value=ink; $('h-engrave').value=nm;
    $('mbName').textContent=nm||'Nagyi meséi'; $('mbText').textContent=`${col} · ${art}, ${ink==='Tónusos'?'tónusos':ink.toLowerCase()} minta`;
    const mb=$('mbPrev'); mb.style.setProperty('--c',COLORS[col][0]); mb.style.setProperty('--cd',COLORS[col][1]); mb.style.setProperty('--ink',INKS[ink]||COLORS[col][1]);
    mb.querySelector('.mb-art').innerHTML=COVER_ART[art];
    document.dispatchEvent(new CustomEvent('nm:design'));
    book.style.setProperty('--c',COLORS[col][0]); book.style.setProperty('--cd',COLORS[col][1]);
    nameEl.textContent=txt.value.trim()||'Nagyi meséi';
  }
  document.querySelectorAll('input[name="cfgcolor"]').forEach(r=>r.addEventListener('change',()=>{paint();track('cfg_color',r.value,false);}));
  txt.addEventListener('input',paint);
  /* who-is-it-for presets: each shows its own cover and loads it into the designer */
  document.querySelectorAll('#presets .preset').forEach(btn=>{ const d=btn.dataset, pv=btn.querySelector('.pv');
    pv.style.setProperty('--c',COLORS[d.col][0]); pv.style.setProperty('--cd',COLORS[d.col][1]); pv.style.setProperty('--ink',INKS[d.ink]||COLORS[d.col][1]);
    if(d.img){ pv.classList.add('pv-img'); pv.innerHTML=`<img src="${d.img}" alt="${d.txt} – ${d.col.toLowerCase()} borító, ${d.art.toLowerCase()} mintával (látványterv)" loading="lazy" width="800" height="1000">`; }
    else pv.innerHTML=`<span class="pv-art">${COVER_ART[d.art]}</span><span class="pv-name">${d.txt}</span>`;
    btn.addEventListener('click',()=>{
      for(const [n,v] of [['cfgcolor',d.col],['cfgart',d.art],['cfgink',d.ink]]){ const r=document.querySelector(`input[name="${n}"][value="${v}"]`); if(r) r.checked=true; }
      txt.value=d.txt; paint(); track('preset',d.txt,false);
      document.querySelectorAll('#presets .preset').forEach(x=>x.classList.toggle('on',x===btn));
      book.scrollIntoView({behavior:'smooth',block:'center'}); }); });
  document.querySelectorAll('input[name="cfgart"]').forEach(r=>r.addEventListener('change',()=>{ paint(); track('cfg_art',r.value,false);
    const o=document.querySelector(`#orderForm input[name="cover"][value="${r.value}"]`); if(o) o.checked=true; }));
  document.querySelectorAll('input[name="cfgink"]').forEach(r=>r.addEventListener('change',()=>{ paint(); track('cfg_ink',r.value,false);
    const o=document.querySelector(`#orderForm input[name="ink"][value="${r.value}"]`); if(o) o.checked=true; }));
  document.querySelectorAll('#orderForm input[name="ink"]').forEach(r=>r.addEventListener('change',()=>{
    const c=document.querySelector(`input[name="cfgink"][value="${r.value}"]`); if(c){ c.checked=true; paint(); } }));
  document.querySelectorAll('#orderForm input[name="cover"]').forEach(r=>r.addEventListener('change',()=>{
    const c=document.querySelector(`input[name="cfgart"][value="${r.value}"]`); if(c){ c.checked=true; paint(); } }));
  $('cfgGo').addEventListener('click',()=>{
    const col=document.querySelector('input[name="cfgcolor"]:checked').value;
    const r=document.querySelector(`#orderForm input[name="color"][value="${col}"]`); if(r) r.checked=true;
    const p=document.querySelector('input[name="plan"][value="Nagyi meséi doboz"]'); if(p) p.checked=true;
    const eng=$('f-name2'); if(eng) eng.value=txt.value.trim();
    track('cfg_go'); $('elorendeles').scrollIntoView({behavior:'smooth'});
    setTimeout(()=>$('f-name')?.focus({preventScroll:true}),900);
  });
  // keep the form and the preview in step
  document.querySelectorAll('#orderForm input[name="color"]').forEach(r=>r.addEventListener('change',()=>{
    const c=document.querySelector(`input[name="cfgcolor"][value="${r.value}"]`); if(c){ c.checked=true; paint(); } }));
  $('f-name2')?.addEventListener('input',e=>{ txt.value=e.target.value.slice(0,26); paint(); });
  paint();
})();

/* ---------- Christmas gift card + campaign tracking ---------- */
(()=>{
  const $=id=>document.getElementById(id);
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  document.querySelectorAll('[data-gift-when]').forEach(el=>el.textContent=CONFIG.giftDelivery);

  /* campaign chip in the hero, links straight into the gift option */
  if(CONFIG.giftCampaign){
    const cap=document.querySelector('.cap[data-cap="0"]');
    const a=document.createElement('a'); a.className='season'; a.href='#giftOpt';
    const xmas=new Date()<new Date(new Date().getFullYear(),11,25);   // seasonal wording until Christmas, general afterwards
    a.innerHTML=xmas?`<i></i>Karácsonyra ajándékkártya a fa alá, a doboz ${esc(CONFIG.giftDelivery)} érkezik`:`<i></i>Ajándékkártyával már most átadhatod, a doboz ${esc(CONFIG.giftDelivery)} érkezik`;
    cap.insertBefore(a,cap.firstChild);
  }
  document.querySelectorAll('.season, [data-gift-cta]').forEach(a=>a.addEventListener('click',()=>{ setGift(true); track('gift_cta'); }));

  /* the gift card: editor, live preview, PDF */
  const COLORS={'Zsályazöld':['#93a88e','#7c9178'],'Terrakotta':['#c27a58','#a5603f'],'Éjkék':['#3f4f6b','#2e3a50'],'Grafit':['#6b6f72','#54585b']};
  const INK={'Krém':'#f1e7d3','Mustár':'#d6a645'};
  const MSGS=['Ez a könyv kérdezni fog. Mi pedig minden válaszodra kíváncsiak vagyunk.',
    'A te történeteidből nőttünk fel. Most szeretnénk mindet megőrizni.',
    'Mesélj nekünk, ahogy régen. Ez a könyv minden szavadat megőrzi.',
    'Boldog ünnepeket! Idén a te történeteid lesznek a legszebb ajándék.'];
  const W=1748,H=1240;
  function leaf(ctx,x,y,s,r,c){ ctx.save(); ctx.translate(x,y); ctx.rotate(r); ctx.fillStyle=c; ctx.beginPath(); ctx.moveTo(0,-s);
    ctx.bezierCurveTo(s*.75,-s*.55,s*.62,s*.55,0,s); ctx.bezierCurveTo(-s*.62,s*.55,-s*.75,-s*.55,0,-s); ctx.fill(); ctx.restore(); }
  function sprig(c,x,y,len,ang,col){ c.save(); c.translate(x,y); c.rotate(ang); c.strokeStyle=col; c.lineWidth=4; c.lineCap='round';
    c.beginPath(); c.moveTo(0,0); c.quadraticCurveTo(len*.5,-len*.08,len,0); c.stroke();
    for(let i=1;i<7;i++){ const t=i/7, px=len*t, py=-len*.08*4*t*(1-t); leaf(c,px,py-22,20-i,-.5,col); leaf(c,px+8,py+22,19-i,.5+Math.PI,col); }
    leaf(c,len+18,0,18,Math.PI/2,col); c.restore(); }
  function wrap(ctx,text,x,y,maxW,lh,maxLines=4){ const words=String(text).split(/\s+/).filter(Boolean); let line='', n=0;
    for(const w of words){ const t=line?line+' '+w:w; if(ctx.measureText(t).width>maxW && line){ ctx.fillText(line,x,y); y+=lh; line=w; if(++n>=maxLines-1) break; } else line=t; }
    if(line){ ctx.fillText(line,x,y); y+=lh; } return y; }
  function artSvg(art,ink,bg){
    const raw=(window.NM_ART&&window.NM_ART[art])||''; if(!raw) return null;
    const css=`path,circle,ellipse{fill:${ink}}.cut{fill:${bg}}.cutl{fill:none;stroke:${bg};stroke-width:1.2;stroke-linecap:round}.cuts{fill:none;stroke:${bg};stroke-width:2.4}.line{fill:none;stroke:${ink};stroke-width:2.6;stroke-linecap:round}`;
    return raw.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" width="640" height="840" ').replace('aria-hidden="true">',`aria-hidden="true"><style>${css}</style>`).replace(/var\(--c\)/g,bg);
  }
  const imgCache={};
  function loadArt(art,ink,bg){ const key=art+ink+bg; if(imgCache[key]) return imgCache[key];
    const svg=artSvg(art,ink,bg); if(!svg) return Promise.resolve(null);
    return imgCache[key]=new Promise(res=>{ const im=new Image(); im.onload=()=>res(im); im.onerror=()=>res(null); im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg); }); }
  const SERIF='Literata, Georgia, "Times New Roman", serif', SANS='"Albert Sans", Arial, sans-serif';
  async function fontsReady(){ try{ await Promise.all(['italic 400 100px Literata','400 50px Literata','500 30px "Albert Sans"','600 30px "Albert Sans"'].map(f=>document.fonts.load(f))); }catch(e){} }
  function mark(c,x,y,s,body,spine){ c.save(); c.translate(x,y); c.scale(s,s);
    c.fillStyle=body; c.fill(new Path2D('M7 1h20a6 6 0 0 1 6 6v18a6 6 0 0 1-6 6H13.5L6 36.5V31A6 6 0 0 1 1 25V7a6 6 0 0 1 6-6z'));
    c.fillStyle=spine; c.fillRect(6.2,1,2.4,30); c.fillStyle='#f6cf7a'; c.beginPath(); c.arc(26,24,3.1,0,Math.PI*2); c.fill(); c.restore(); }
  async function drawCard(cv,d){
    cv.width=W; cv.height=H; const c=cv.getContext('2d');
    const [col,colD]=COLORS[d.color]||COLORS['Zsályazöld']; const ink=INK[d.ink]||colD;
    // paper
    c.fillStyle='#fbf8f1'; c.fillRect(0,0,W,H);
    let seed=7; const rnd=()=>{seed=(seed*9301+49297)%233280;return seed/233280};
    c.globalAlpha=.035; for(let i=0;i<2600;i++){ c.fillStyle=i%2?'#6b5a3a':'#ffffff'; c.fillRect(rnd()*W,rnd()*H,2,2); } c.globalAlpha=1;
    // left panel = the ordered book cover
    const PW=640; c.fillStyle=col; c.fillRect(0,0,PW,H);
    c.fillStyle=colD; c.fillRect(0,0,34,H); c.fillStyle='rgba(0,0,0,.08)'; c.fillRect(34,0,6,H);
    const im=await loadArt(d.art,ink,col);
    if(im) c.drawImage(im,(PW+34)/2-210,170,420,551);
    c.fillStyle=ink; c.textAlign='center'; c.font=`500 54px ${SANS}`;
    const title=(d.engrave||'Nagyi meséi').slice(0,22);
    let ts=54; while(c.measureText(title).width>PW-140 && ts>30){ ts-=2; c.font=`500 ${ts}px ${SANS}`; }
    c.fillText(title,(PW+34)/2,880);
    c.fillStyle='#fff6dd'; c.shadowColor='#ffe2a1'; c.shadowBlur=34; c.beginPath(); c.arc(PW-90,H-96,15,0,Math.PI*2); c.fill(); c.shadowBlur=0;
    c.textAlign='left';
    // decorative sprigs on the paper
    sprig(c,W-60,70,300,Math.PI*0.82,'rgba(147,168,142,.55)');
    // inner frame
    c.strokeStyle='rgba(61,90,70,.22)'; c.lineWidth=3; c.strokeRect(PW+46,46,W-PW-92,H-92);
    // text
    const X=PW+130, MW=W-X-170;
    c.fillStyle='#8a7d6b'; c.font=`600 30px ${SANS}`; if('letterSpacing' in c) c.letterSpacing='6px'; c.fillText('AJÁNDÉKKÁRTYA',X,230); if('letterSpacing' in c) c.letterSpacing='0px';
    c.fillStyle='#1f2a22'; let fs=112; c.font=`italic 400 ${fs}px ${SERIF}`;
    const to=(d.to?d.to.replace(/,\s*$/,'')+',':'Neked szól,');
    while(c.measureText(to).width>MW && fs>64){ fs-=4; c.font=`italic 400 ${fs}px ${SERIF}`; }
    let y=wrap(c,to,X,370,MW,fs*1.08,2);
    c.fillStyle='#3d3a33';
    const lay=(fs)=>{ c.font=`400 ${fs}px ${SERIF}`; const out=[];
      for(const para of String(d.msg||'').split(/\n/)){ const words=para.split(/\s+/).filter(Boolean); let line='';
        if(!words.length){ out.push(''); continue; }
        for(const w of words){ const t=line?line+' '+w:w; if(c.measureText(t).width>MW && line){ out.push(line); line=w; } else line=t; }
        out.push(line); }
      while(out.length && out[out.length-1]==='') out.pop(); return out; };
    const avail=(d.from?H-300:H-250)-(y+40);
    let mfs=50, lines=lay(mfs); while(mfs>32 && lines.length*mfs*1.42>avail){ mfs-=2; lines=lay(mfs); }
    const mlh=mfs*1.42, maxL=Math.max(1,Math.floor(avail/mlh)); y+=40;
    lines.slice(0,maxL).forEach(l=>{ c.fillText(l,X,y); y+=mlh; });
    if(d.from){ c.fillStyle='#1f2a22'; c.font=`italic 400 56px ${SERIF}`; c.fillText('– '+d.from,X,Math.min(y+70,H-280)); }
    c.fillStyle='rgba(61,90,70,.18)'; c.fillRect(X,H-232,MW,2);
    mark(c,X,H-200,2.2,'#3d5a46','#2c4334');
    c.fillStyle='#1f2a22'; c.font=`500 34px ${SANS}`; c.fillText('Nagyi meséi',X+100,H-160);
    c.fillStyle='#6d6759'; c.font=`400 25px ${SANS}`; wrap(c,`Egy könyv, ami kérdez. A doboz ${CONFIG.giftDelivery} érkezik.`,X+100,H-124,MW-100,32,3);
    return cv;
  }
  async function drawBack(cv,d){
    cv.width=W; cv.height=H; const c=cv.getContext('2d');
    const [col,colD]=COLORS[d.color]||COLORS['Zsályazöld']; const ink=INK[d.ink]||'#f1e7d3';
    c.fillStyle=col; c.fillRect(0,0,W,H);
    c.globalAlpha=.18; { const im=await loadArt(d.art,ink,col); if(im){ const tw=230, th=tw*210/160, cols=4, rows=3, sx=W/cols, sy=H/rows;
      for(let r=0;r<rows;r++) for(let k=0;k<cols;k++) if(!(r===1&&(k===1||k===2))) c.drawImage(im,sx*(k+.5)-tw/2,sy*(r+.5)-th/2,tw,th); } } c.globalAlpha=1;
    c.fillStyle=col; c.globalAlpha=.82; c.beginPath(); c.roundRect(W/2-520,H/2-300,1040,600,40); c.fill(); c.globalAlpha=1;
    mark(c,W/2-54,H/2-250,3,'#fbf8f1',colD);
    c.textAlign='center'; c.fillStyle='#fbf8f1'; c.font=`500 76px ${SANS}`; c.fillText('Nagyi meséi',W/2,H/2+30);
    c.font=`italic 400 50px ${SERIF}`; c.fillText('Egy könyv, ami kérdez.',W/2,H/2+110);
    c.font=`400 32px ${SANS}`; c.globalAlpha=.85; c.fillText('Kérdez, meghallgat, és megőrzi a történeteket, a hangjával együtt.',W/2,H/2+200); c.globalAlpha=1; c.textAlign='left';
    return cv;
  }
  let jsPdfP=null;
  function loadJsPDF(){ if(window.jspdf) return Promise.resolve(window.jspdf); if(jsPdfP) return jsPdfP;
    return jsPdfP=new Promise((res,rej)=>{ const s=document.createElement('script'); s.src='https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js';
      s.onload=()=>res(window.jspdf); s.onerror=()=>{jsPdfP=null;rej(new Error('jspdf'));}; document.head.appendChild(s); }); }
  async function cardPdf(d){
    await fontsReady(); const {jsPDF}=await loadJsPDF();
    const doc=new jsPDF({orientation:'landscape',unit:'mm',format:[148,105]});
    const a=await drawCard(document.createElement('canvas'),d); doc.addImage(a.toDataURL('image/jpeg',.88),'JPEG',0,0,148,105);
    doc.addPage([148,105],'landscape');
    const b=await drawBack(document.createElement('canvas'),d); doc.addImage(b.toDataURL('image/jpeg',.88),'JPEG',0,0,148,105);
    doc.setProperties({title:'Nagyi meséi – ajándékkártya',author:'Nagyi meséi'});
    return doc.output('blob');
  }
  async function saveBlob(blob,name){
    if(window.claude && window.claude.use){ try{ const dl=await window.claude.use('downloads'); if(dl){ await dl.save({filename:name,data:blob}); return; } }catch(e){ if(e&&e.code==='declined') return; } }
    const u=URL.createObjectURL(blob), a=document.createElement('a'); a.href=u; a.download=name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(u),4000);
  }
  window.drawGiftCard=drawCard; window.drawGiftBack=drawBack; window.giftCardPdf=cardPdf; window.saveGiftBlob=saveBlob;

  /* editor wiring */
  const prev=$('giftCanvas'); const val=id=>($(id)?.value||'').trim();
  const boxVal=n=>document.querySelector(`#orderForm input[name="${n}"]`)?.value||'';
  let touchedArt=false, touchedCol=false;
  const arts=$('gcArts'), cols=$('gcCols');
  ['Koszorú','Madárka','Népi virág','Geometria','Hegyek'].forEach((a,i)=>{ arts.insertAdjacentHTML('beforeend',`<label><input type="radio" name="gcArt" value="${a}"${i?'':' checked'}><span>${a}</span></label>`); });
  Object.entries(COLORS).forEach(([n,[c1]],i)=>{ cols.insertAdjacentHTML('beforeend',`<label title="${n}"><input type="radio" name="gcCol" value="${n}" aria-label="${n}"${i?'':' checked'}><span style="--sw:${c1}"></span></label>`); });
  $('gcMsgs').innerHTML=MSGS.map(m=>`<button type="button">${esc(m)}</button>`).join('');
  $('gcMsgs').addEventListener('click',e=>{ const b=e.target.closest('button'); if(!b) return; $('f-gmsg').value=b.textContent; cnt(); repaint(); $('f-gmsg').focus(); });
  const pick=(n,v)=>{ const r=document.querySelector(`input[name="${n}"][value="${v}"]`); if(r) r.checked=true; };
  function syncFromBox(){ if(!touchedArt && boxVal('cover')) pick('gcArt',boxVal('cover')); if(!touchedCol && boxVal('color')) pick('gcCol',boxVal('color')); }
  arts.addEventListener('change',()=>{ touchedArt=true; repaint(); track('gift_art',document.querySelector('input[name="gcArt"]:checked').value,false); });
  cols.addEventListener('change',()=>{ touchedCol=true; repaint(); });
  const cardData=()=>({to:val('f-gto'),msg:val('f-gmsg'),from:val('f-gfrom'),
    art:document.querySelector('input[name="gcArt"]:checked')?.value||'Koszorú',color:document.querySelector('input[name="gcCol"]:checked')?.value||'Zsályazöld',
    ink:boxVal('ink')||'Krém',engrave:boxVal('engrave')});
  window.giftCardData=cardData;
  let pending=false;
  function repaint(){ if(pending) return; pending=true; requestAnimationFrame(async()=>{ pending=false; await fontsReady(); drawCard(prev,cardData()); }); }
  // format + address
  const P=CONFIG.giftPrint||{};
  document.querySelectorAll('[data-gift-print-price]').forEach(el=>el.textContent='+'+(P.price||'1 990 Ft').replace(/ /g,'\u00a0'));
  document.querySelectorAll('[data-gift-print-note]').forEach(el=>el.textContent=P.note||'3–5 munkanapon belül');
  if(P.on===false){ const r=document.querySelector('input[name="giftFormat"][value^="Laminált"]'); r?.closest('label')?.remove();
    const pdf=document.querySelector('input[name="giftFormat"][value="PDF"]'); if(pdf) pdf.checked=true;
    const fmt=document.querySelector('.gc-fmt'); if(fmt){ fmt.hidden=true; const h=fmt.previousElementSibling; if(h&&h.classList.contains('gc-sub')) h.hidden=true; }
    const ad=$('gcAddr'); if(ad) ad.hidden=true;
    document.querySelectorAll('[data-gift-print-pay]').forEach(el=>el.remove()); }
  const ftNum=x=>parseInt(String(x||'').replace(/\D/g,''),10)||0, ftStr=n=>String(n).replace(/\B(?=(\d{3})+(?!\d))/g,'\u00a0')+'\u00a0Ft';
  function payInfo(){ const early=!!(CONFIG.earlyBird&&CONFIG.earlyBird.on), bp=early?CONFIG.earlyBird.price:CONFIG.price, box=ftNum(window.nmGift&&window.nmGift.claimed()?window.nmGift.apply(bp):bp),card=ftNum(P.price||'1 990');
    const qty=parseInt($('f-qty')?.value||'1',10)||1, mode=['full','card','deposit'].includes(P.prepay)?P.prepay:'deposit', full=mode==='full', dep=ftNum(P.deposit||'10 000');
    const link=(early&&P.payLinkEarly)||P.payLink||'';
    const total=full?qty*box+card:mode==='deposit'?qty*dep+card:card;
    return {total, full, mode, qty, box, card, dep, rest:full?0:qty*box-(mode==='deposit'?qty*dep:0), link}; }
  window.giftPayInfo=payInfo; window.ftStr=ftStr;
  if(P.on!==false){ const m=payInfo().mode; document.querySelectorAll('[data-gift-print-pay]').forEach(el=>el.textContent=m==='full'?'Előre fizetős.':m==='card'?'Most csak a kártyát fizeted.':'Most csak a kártyát és egy visszajáró előleget fizeted.'); }
  function lamOn(){ return document.querySelector('input[name="giftFormat"]:checked')?.value!=='PDF' && $('f-gift').checked; }
  function payNote(){ const i=payInfo(), btn=$('submitBtn');
    const stripe='A rendelés után a Stripe biztonságos oldalán fizetsz bankkártyával, Apple Payjel vagy Google Payjel.';
    $('gcPay').innerHTML=i.mode==='full'?`Most fizetendő: <b>${ftStr(i.total)}</b> (${i.qty>1?i.qty+' × ':''}${ftStr(i.box)} a doboz + ${ftStr(i.card)} a kártya). ${stripe}`
      :i.mode==='deposit'?`Most fizetendő: <b>${ftStr(i.total)}</b> (${ftStr(i.card)} a kártya + ${i.qty>1?i.qty+' × ':''}${ftStr(i.dep)} előleg). Az előleg a vételárba beszámít, és teljes egészében visszajár, ha lemondod a rendelést. A maradék ${ftStr(i.rest)} a szállítás előtt esedékes. ${stripe}`
      :`Most fizetendő: <b>${ftStr(i.total)}</b>, a kártya díja. A doboz árát a szállítás előtt kérjük. ${stripe}`;
    if(btn && !btn.disabled) btn.textContent=lamOn()?'Előrendelés és fizetés':'Előrendelem, fizetés nélkül';
    const as=document.querySelector('.assure li'); if(as) as.textContent=lamOn()?'Biztonságos fizetés a Stripe-on':'Most nem kell fizetni'; }
  window.giftPayNote=payNote;
  document.querySelectorAll('input[name="giftFormat"]').forEach(r=>r.addEventListener('change',()=>{ const lam=document.querySelector('input[name="giftFormat"]:checked').value!=='PDF';
    $('gcAddr').hidden=!lam; payNote(); if(lam) track('gift_print'); }));
  $('f-qty')?.addEventListener('change',payNote);
  function setGift(on){ const cb=$('f-gift'); if(!cb) return; cb.checked=on; $('giftFields').hidden=!on;
    if(on){ if(new Date()<new Date(new Date().getFullYear(),11,25)) $('f-when').value='Karácsonyra (ajándékkártyával)'; syncFromBox(); repaint(); } }
  window.setGift=setGift;
  $('f-gift').addEventListener('change',e=>{ setGift(e.target.checked); payNote(); if(e.target.checked) track('gift_on'); });
  const cnt=()=>{ const t=$('f-gmsg'); $('gcCount').textContent=t.value.length+' / '+t.maxLength; };
  ['f-gto','f-gmsg','f-gfrom'].forEach(id=>$(id).addEventListener('input',repaint)); $('f-gmsg').addEventListener('input',cnt); cnt();
  document.addEventListener('nm:design',()=>{ if($('f-gift').checked){ syncFromBox(); repaint(); } });
  document.fonts?.ready.then(()=>{ if($('f-gift').checked) repaint(); });
})();

/* ---------- ad campaign: source tracking + optional Meta pixel with consent ---------- */
const UTM=(()=>{ let u={}; try{ const q=new URLSearchParams(location.search);
    ['utm_source','utm_medium','utm_campaign','utm_content'].forEach(k=>{ if(q.get(k)) u[k]=q.get(k).slice(0,60); });
    if(q.get('fbclid')) u.fbclid='1';
    if(Object.keys(u).length) sessionStorage.setItem('nm_utm',JSON.stringify(u)); else u=JSON.parse(sessionStorage.getItem('nm_utm')||'{}'); }catch(e){}
  return Object.entries(u).map(([k,v])=>k.replace('utm_','')+'='+v).join('&'); })();
if(UTM) track('source',UTM);
function pixel(...a){ try{ window.fbq && window.fbq(...a); }catch(e){} }
(()=>{
  if(!CONFIG.metaPixelId) return;
  const load=()=>{ !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};
    if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}
    (window,document,'script','https://connect.facebook.net/en_US/fbevents.js'); fbq('init',CONFIG.metaPixelId); fbq('track','PageView'); };
  let choice=null; try{ choice=localStorage.getItem('nm_consent'); }catch(e){}
  if(choice==='yes'){ load(); return; } if(choice==='no') return;
  const box=document.createElement('div'); box.className='consent'; box.setAttribute('role','dialog'); box.setAttribute('aria-label','Sütik');
  box.innerHTML='<p>Sütit használnánk a hirdetéseink méréséhez (Facebook, Instagram). Enélkül is minden működik.</p><div><button class="btn btn-primary btn-sm" data-c="yes">Elfogadom</button><button class="btn btn-sm" style="border-color:var(--line)" data-c="no">Nem kérem</button></div>';
  document.body.appendChild(box);
  box.addEventListener('click',e=>{ const c=e.target.dataset?.c; if(!c) return; try{ localStorage.setItem('nm_consent',c); }catch(err){} box.remove(); if(c==='yes') load(); });
})();

/* ---------- scroll-driven story ---------- */
(()=>{
  document.documentElement.classList.add('js');
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
  const seg=(p,a,b)=>clamp((p-a)/(b-a));
  const ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;   // easeInOutCubic: soft start and landing
  const $=id=>document.getElementById(id);
  const hero=document.querySelector('.hero2'), year=$('ev'), strip=$('track'), fan=$('fan');
  const caps=[...document.querySelectorAll('.cap')];
  const build=$('build'), L={back:$('bBack'),pages:$('bPages'),spine:$('bSpine'),screen:$('bScreen'),btn:$('bBtn'),lid:$('bLid')};
  const prog=$('progress'), weekno=$('weekno'), bar=document.querySelector('.topbar');
  /* pinned sections hug their content: the pin is only as tall as what it shows, sits centred while pinned,
     and the section ends right under it, so no empty band appears when the pin lets go */
  const PINS=[[hero,1.6]]; let pinW=0, pinH=0;
  function fitPins(force){
    if(RM) return;
    if(!force && innerWidth===pinW) return;            // ignore phone toolbar show/hide, it only changes the height
    pinW=innerWidth; pinH=innerHeight; const barH=(bar&&bar.offsetHeight)||60;
    PINS.forEach(([el,len])=>{ const pin=el.querySelector('.pin'); pin.style.height='auto';
      const h=pin.offsetHeight; pin.style.top=Math.max(barH+8,(pinH-h)/2)+'px'; el.style.height=Math.round(h+pinH*len)+'px'; });
  }
  const pinP=el=>{ const r=el.getBoundingClientRect(), pin=el.querySelector('.pin'), t=parseFloat(pin.style.top)||0, span=r.height-pin.offsetHeight;
    return span>0?clamp((t-r.top)/span):0; };
  const viewP=el=>{ const r=el.getBoundingClientRect(); return clamp((innerHeight-r.top)/(innerHeight+r.height)); };
  let lastCap=-1;

  function heroFrame(p){
    const a=.6+.4*ease(seg(p,0,.12)), b=ease(seg(p,.08,.34)), c=ease(seg(p,.3,.52)), d=ease(seg(p,.46,.64)),
          lidIn=seg(p,.55,.62), e=ease(seg(p,.6,.86)), f=ease(seg(p,.84,.97));
    build.style.setProperty('--t', ease(p).toFixed(4));
    L.back.style.cssText=`opacity:${a};transform:translateZ(${(1-a)*-120}px) translateY(${(1-a)*40}px)`;
    L.spine.style.opacity=a;
    L.pages.style.cssText=`opacity:${b};transform:translateZ(${8+(1-b)*200}px) translateY(${(1-b)*-28}%)`;
    L.screen.style.cssText=`opacity:${c};transform:translateZ(${14+(1-c)*120}px) scale(${.82+c*.18})`;
    L.btn.style.cssText=`opacity:${d};transform:translateZ(${16+(1-d)*110}px) scale(${.7+d*.3})`;
    L.lid.style.cssText=`opacity:${lidIn};transform:translateZ(${20+e*4}px) rotateY(${-82+e*82}deg)`;
    build.style.setProperty('--ttl', f.toFixed(4));
    const ci=p<.24?0:p<.5?1:p<.76?2:3;
    if(ci!==lastCap){ lastCap=ci; caps.forEach((c,i)=>c.classList.toggle('off',i!==ci)); }
  }
  /* vertical timeline: the line fills as you read, the card at reading height lights up */
  let lastMon='';
  function yearFrame(p){
    strip.style.setProperty('--yp',p.toFixed(4));
    const mid=innerHeight*.52; let act=null, best=1e9;
    for(const c of strip.children){ const r=c.getBoundingClientRect(), d=Math.abs(r.top+r.height/2-mid); if(r.top<innerHeight*.8 && d<best){ best=d; act=c; } }
    for(const c of strip.children){ const r=c.getBoundingClientRect(); c.classList.toggle('on',c===act); c.classList.toggle('seen',c!==act && r.top<mid); }
    const mon=act?(act.querySelector('.wk').firstChild.nodeValue.split(' ')[0]||'').toLowerCase():'január';
    if(mon!==lastMon){ lastMon=mon; weekno.classList.add('swap'); setTimeout(()=>{ weekno.firstChild.nodeValue=mon; weekno.classList.remove('swap'); },180); }
  }
  function fanFrame(p){
    const t=ease(seg(p,.12,.62));
    fan.querySelectorAll('.fpage').forEach(pg=>{ const k=+pg.dataset.f;
      const narrow=innerWidth<700, sx=narrow?12:34, rot=narrow?5:10, sy=narrow?Math.abs(k)*t*6:0;
      pg.style.transform=`translate3d(${k*t*sx}%,${(1-t)*24+sy}px,0) rotate(${k*t*rot}deg)`; });
  }

  /* inertial smoothing: every value glides toward its scroll target */
  const cur={h:0,y:0,f:0,g:0}, K=.075;
  let running=false;
  function targets(){ const d=document.documentElement; return {h:pinP(hero),y:(()=>{ const r=strip.getBoundingClientRect(); return clamp((innerHeight*.52-r.top)/r.height); })(),f:viewP(fan),g:clamp(scrollY/(d.scrollHeight-innerHeight))}; }
  function step(){
    const t=targets(); let moving=false;
    for(const k in cur){ const diff=t[k]-cur[k]; if(Math.abs(diff)>.0004){ cur[k]+=diff*K; moving=true; } else cur[k]=t[k]; }
    heroFrame(cur.h); yearFrame(cur.y); fanFrame(cur.f); prog.style.transform=`scaleX(${cur.g})`;
    bar.classList.toggle('solid',scrollY>40);
    if(moving) requestAnimationFrame(step); else running=false;
  }
  function kick(){ if(!running){ running=true; requestAnimationFrame(step); } }
  if(RM){
    heroFrame(1); caps.forEach((c,i)=>c.classList.toggle('off',i!==0)); fanFrame(1); strip.style.setProperty('--yp',1);
    addEventListener('scroll',()=>{ const d=document.documentElement; prog.style.transform=`scaleX(${clamp(scrollY/(d.scrollHeight-innerHeight))})`; bar.classList.toggle('solid',scrollY>40); },{passive:true});
  } else {
    fitPins(true); Object.assign(cur,targets()); heroFrame(cur.h); yearFrame(cur.y); fanFrame(cur.f);
    addEventListener('scroll',kick,{passive:true}); addEventListener('resize',()=>{ fitPins(false); kick(); });
    document.fonts&&document.fonts.ready.then(()=>{ fitPins(true); kick(); });
  }

  /* reveal blocks that start below the first screen */
  const rv=[...document.querySelectorAll('.rv')].filter(el=>el.getBoundingClientRect().top>innerHeight);
  if('IntersectionObserver' in window && !RM){
    rv.forEach(el=>el.classList.add('pre'));
    const io=new IntersectionObserver(es=>es.forEach(en=>{ if(en.isIntersecting){ en.target.classList.remove('pre'); io.unobserve(en.target);} }),{rootMargin:'0px 0px 12% 0px'});
    rv.forEach(el=>io.observe(el));
  }
  document.querySelectorAll('a[href="#demo"]').forEach(a=>a.addEventListener('click',()=>track('cta_try')));
  /* a színváltós előnézeti képek előtöltése, amikor a böngésző ráér, hogy kattintásra azonnal megjelenjenek */
  (window.requestIdleCallback||(f=>setTimeout(f,1500)))(()=>document.querySelectorAll('.preset[data-img]').forEach(b=>{ const im=new Image(); im.decoding='async'; im.src=b.dataset.img; }));
})();
/* ===== extra motion: heading masks, hero leaves, designer flourish ===== */
(()=>{
  const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
  /* split section headings into words that rise out of a mask */
  document.querySelectorAll('.rv h2, .rv.intro h2').forEach(h=>{ if(h.dataset.split||h.children.length) return; h.dataset.split=1;
    const words=h.textContent.trim().split(/\s+/); h.setAttribute('aria-label',h.textContent.trim());
    h.innerHTML=words.map((w,i)=>`<span class="ww" aria-hidden="true"><span style="--i:${i}">${w.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}</span></span>`).join(' '); });
  /* timeline: each question's words and a little live waveform */
  document.querySelectorAll('.ytl-list .qcard').forEach(c=>{ const p=c.querySelector('p'); let i=0;
    p.innerHTML=p.textContent.trim().split(/\s+/).map(w=>`<span class="w" style="--i:${i++}">${w.replace(/[&<>]/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[ch]))}</span>`).join(' ');
    const wk=c.querySelector('.wk'); const vo=document.createElement('span'); vo.className='vo'; vo.setAttribute('aria-hidden','true');
    vo.innerHTML=Array.from({length:7},(_,k)=>`<i style="--k:${k}"></i>`).join(''); wk.appendChild(vo); });
  /* hero: a few leaves drifting slowly behind the assembling book */
  const pin=document.querySelector('.hero2 .pin');
  if(pin && !RM){
    const cv=document.createElement('canvas'); cv.className='hero-leaves'; cv.setAttribute('aria-hidden','true'); pin.prepend(cv);
    const cx=cv.getContext('2d'); let W=0,H=0,dpr=1, leaves=[], on=false, raf=0, t0=performance.now();
    const pal=['rgba(147,168,142,','rgba(201,183,154,','rgba(124,145,120,','rgba(216,195,168,'];
    const seed=()=>{ leaves=Array.from({length:Math.round(Math.min(16,W/80))},()=>({x:Math.random()*W,y:Math.random()*H,s:8+Math.random()*16,r:Math.random()*6.28,
      vy:.12+Math.random()*.3,vr:(Math.random()-.5)*.006,ph:Math.random()*6.28,c:pal[Math.floor(Math.random()*pal.length)],a:.16+Math.random()*.22})); };
    const size=()=>{ dpr=Math.min(2,devicePixelRatio||1); W=cv.clientWidth; H=cv.clientHeight; cv.width=W*dpr; cv.height=H*dpr; cx.setTransform(dpr,0,0,dpr,0,0); seed(); };
    const leaf=(l,time)=>{ const sway=Math.sin(time/1400+l.ph)*18; cx.save(); cx.translate(l.x+sway,l.y); cx.rotate(l.r+Math.sin(time/1700+l.ph)*.4);
      cx.fillStyle=l.c+l.a+')'; cx.beginPath(); cx.moveTo(0,-l.s); cx.bezierCurveTo(l.s*.75,-l.s*.55,l.s*.62,l.s*.55,0,l.s); cx.bezierCurveTo(-l.s*.62,l.s*.55,-l.s*.75,-l.s*.55,0,-l.s); cx.fill(); cx.restore(); };
    const frame=time=>{ cx.clearRect(0,0,W,H); for(const l of leaves){ l.y+=l.vy; l.r+=l.vr; if(l.y>H+30){ l.y=-30; l.x=Math.random()*W; } leaf(l,time); } if(on) raf=requestAnimationFrame(frame); };
    size(); new ResizeObserver(size).observe(cv);
    new IntersectionObserver(es=>{ on=es[0].isIntersecting; cancelAnimationFrame(raf); if(on) raf=requestAnimationFrame(frame); }).observe(document.querySelector('.hero2'));
  }
})();

/* ===== conversion: early price, live count, sharing, sticky bar, imprint ===== */
(()=>{
  const $=id=>document.getElementById(id), num=t=>Number(String(t).replace(/[^0-9]/g,''))||0, ft=n=>n.toLocaleString('hu-HU').replace(/\u00a0|,/g,' ')+' Ft';
  const eb=CONFIG.earlyBird&&CONFIG.earlyBird.on, price=eb?CONFIG.earlyBird.price:CONFIG.price;
  let lastCount=null;
  const paintPrices=count=>{ lastCount=count;
    const left=eb&&count!=null?Math.max(0,CONFIG.earlyBird.limit-count):null, ebLive=eb&&(left==null||left>0), base=ebLive?CONFIG.earlyBird.price:CONFIG.price;
    const gd=window.nmGift&&window.nmGift.claimed(), p=gd?window.nmGift.apply(base):base;
    $('planPrice').innerHTML=gd?`<s>${base}</s>${p}<em>${window.nmGift.percent}% ajándékkedvezménnyel${ebLive?' (korai ár)':''}</em>`
      :ebLive?`<s>${CONFIG.price}</s>${p}<em>az első ${CONFIG.earlyBird.limit} előrendelőnek</em>`:CONFIG.price;
    $('cfgPrice').textContent=`${p} · fizetni most nem kell`; $('stickyPrice').textContent=`${p} · fizetni most nem kell`;
    $('shareSplit').textContent=`Három testvér között fejenként kb. ${ft(Math.round(num(p)/3/100)*100)}.`;
    const box=$('ebird'); const showCount=count!=null&&count>=CONFIG.counterMin;
    if(ebLive||showCount){ box.hidden=false;
      box.innerHTML=(showCount?`<span>Már <b>${count}</b> család előrendelte.</span>`:'')+(ebLive?`<span><b>Korai ár: ${CONFIG.earlyBird.price}</b> ${CONFIG.price} helyett az első ${CONFIG.earlyBird.limit} előrendelőnek${left!=null&&showCount?`, még ${left} hely`:''}.</span>`:'')
        +(ebLive&&left!=null&&showCount?`<span class="bar"><i style="width:${Math.min(100,count/CONFIG.earlyBird.limit*100)}%"></i></span>`:''); }
    else box.hidden=true;
  };
  paintPrices(null); window.nmRepaint=()=>paintPrices(lastCount);
  if(CONFIG.endpoint){ fetch(CONFIG.endpoint+'?count=1').then(r=>r.json()).then(d=>{ if(typeof d.count==='number') paintPrices(d.count); }).catch(()=>{}); }

  /* share with siblings */
  const shareUrl=location.origin+location.pathname+'?utm_source=ajanlas&utm_medium=megosztas', shareText=()=>`Nézd, ezt adhatnánk közösen anyának vagy a nagyinak: egy könyv, ami hetente kérdez, és megőrzi a meséit a hangjával együtt. ${$('shareSplit').textContent} `;
  $('shareWa').href='https://wa.me/?text='+encodeURIComponent(shareText()+shareUrl);
  $('shareWa').addEventListener('click',()=>{ $('shareWa').href='https://wa.me/?text='+encodeURIComponent(shareText()+shareUrl); track('share','whatsapp',false); });
  $('shareBtn').addEventListener('click',async()=>{ track('share','native',false);
    if(navigator.share){ try{ await navigator.share({title:'Nagyi meséi',text:shareText(),url:shareUrl}); return; }catch(e){ if(e&&e.name==='AbortError') return; } }
    $('shareCopy').click(); });
  $('shareCopy').addEventListener('click',async()=>{ track('share','copy',false);
    try{ await navigator.clipboard.writeText(shareText()+shareUrl); $('shareMsg').textContent='A link és egy rövid üzenet a vágólapon van, beillesztheted bárhova.'; }
    catch(e){ $('shareMsg').textContent='Másold ki ezt a címet: '+shareUrl; } });

  /* sticky bar on phones: after the opening, hidden at the order form */
  const bar=$('stickyCta'), hero=document.querySelector('.hero2'), order=$('elorendeles'); let pastHero=false, atOrder=false;
  const upd=()=>bar.classList.toggle('show',pastHero&&!atOrder);
  new IntersectionObserver(es=>{ pastHero=!es[0].isIntersecting; upd(); }).observe(hero);
  new IntersectionObserver(es=>{ atOrder=es[0].isIntersecting; upd(); },{rootMargin:'0px 0px -30% 0px'}).observe(order);
  bar.querySelector('a').addEventListener('click',()=>track('sticky_cta'));
  new MutationObserver(()=>document.body.classList.toggle('has-consent',!!document.querySelector('.consent'))).observe(document.body,{childList:true});
  document.body.classList.toggle('has-consent',!!document.querySelector('.consent'));

  /* imprint */
  $('impresszum').textContent=['Impresszum: '+CONFIG.operator, CONFIG.operatorAddress, CONFIG.operatorTax?'Adószám: '+CONFIG.operatorTax:'', CONFIG.operatorReg?'Nyilvántartási szám: '+CONFIG.operatorReg:'', 'Kapcsolat: '+CONFIG.operatorEmail].filter(Boolean).join(' · ');
})();

/* ---------- videók: csak láthatóan, némítva játszanak ---------- */
(function(){
  const boxes=[...document.querySelectorAll('.vbox')]; if(!boxes.length) return;
  const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const load=v=>{ if(!v.src&&v.dataset.src){ v.src=v.dataset.src; } };
  const play=b=>{ const v=b.querySelector('video'); load(v); const p=v.play(); if(p&&p.catch) p.catch(()=>{}); b.classList.add('on'); };
  const stop=b=>{ const v=b.querySelector('video'); v.pause(); b.classList.remove('on'); };
  const manual=new WeakSet();
  boxes.forEach(b=>{
    const v=b.querySelector('video');
    const toggle=()=>{ manual.add(b); if(v.paused){ boxes.forEach(o=>{ if(o!==b && o.classList.contains('on') && manual.has(o)) stop(o); }); play(b); if(typeof track==='function') track('video_'+(v.dataset.src||'').replace(/^video\/|\.mp4$/g,'')); } else stop(b); };
    b.addEventListener('click',e=>{ if(e.target.closest('.vsnd')) return; toggle(); });
    b.addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); toggle(); } });
    const snd=b.querySelector('.vsnd');
    if(snd){ const upd=()=>{ snd.setAttribute('aria-pressed',String(!v.muted)); snd.setAttribute('aria-label',v.muted?'Hang bekapcsolása':'Hang kikapcsolása'); snd.querySelector('.x').style.display=v.muted?'':'none'; snd.querySelector('.w').setAttribute('opacity',v.muted?'.35':'1'); };
      snd.addEventListener('click',e=>{ e.stopPropagation(); v.muted=!v.muted; if(!v.muted){ v.currentTime=0; play(b); } upd(); }); snd.addEventListener('sync',upd); upd(); }
  });
  if(reduce||!('IntersectionObserver' in window)) return;
  const io=new IntersectionObserver(es=>es.forEach(en=>{ const b=en.target; if(en.isIntersecting&&en.intersectionRatio>=.6){ if(!b.classList.contains('on')) play(b); } else if(b.classList.contains('on')){ stop(b); b.querySelector('video').muted=true; const s=b.querySelector('.vsnd'); if(s) s.dispatchEvent(new Event('sync')); } }),{threshold:[0,.6]});
  boxes.forEach(b=>io.observe(b));
})();

/* ---------- karácsonyi visszaszámlálás az ajándékkártya-sávban ---------- */
(function(){ const el=document.getElementById('xmasCount'); if(!el||!CONFIG.giftCampaign) return;
  const now=new Date(), xmas=new Date(now.getFullYear(),11,24), d=Math.ceil((xmas-now)/864e5);
  if(d<1||d>50) return;
  el.textContent = d===1 ? 'Holnap szenteste: a kártya azonnal letölthető, ma este is kinyomtathatod.' : `Még ${d} nap karácsonyig. A kártya azonnal letölthető.`;
  el.hidden=false; })();
