/* ════════════════════════════════════════════════════════════════
   Nagyi meséi – családi oldal
   BEÁLLÍTÁS: a Supabase projekt adatai (Project Settings → API).
   Ha üres, az oldal DEMÓ módban fut: minden adat csak ebben a böngészőben marad.
   ════════════════════════════════════════════════════════════════ */
const CONFIG = {
  supabaseUrl: 'https://meobwxhdhszimdmyqlde.supabase.co',
  supabaseKey: 'sb_publishable_cUoKEy_zHPP01V9uLgYPVQ_Q7fko8pI',   // publishable (nyilvános) kulcs – a service_role/secret kulcs SOHA ne kerüljön ide
  maxQuestionSeconds: 60,
  transcribe: false,        // automatikus leirat (OpenAI, 'atiras' Edge Function) – később fizetős funkció; addig a család kézzel írhat szöveget
  compress: true,           // a mesék MP3-ként kerülnek a felhőbe (kb. 8× kisebb); a könyvön az eredeti WAV marad
  mp3kbps: 32,
  aiVoice: true,            // a beírt kérdést AI-hang olvassa fel
  voice: {
    provider: 'piper',      // 'piper' = ingyenes, a böngészőben készül (Piper), eladott könyvekre is mehet · 'server' = ElevenLabs/Azure Edge Functionnel
                            // (ha a szerver nem válaszol, magától a Piper-hang olvas fel). Azure F0 csak saját tesztre; élesben S0 / ElevenLabs Starter kell.
    fn: 'clever-worker',    // a felolvasó Edge Function címe (az URL vége: …/functions/v1/clever-worker)
    piper: 'hu_HU-anna-medium'   // a kiválasztott hang: hu_HU-anna-medium · hu_HU-berta-medium · hu_HU-imre-medium (hangpróba: ?hangproba)
  },
  shareDays: 7              // ennyi napig érvényes egy megosztott mese linkje
};
const DEMO = !(CONFIG.supabaseUrl && CONFIG.supabaseKey);
const AI_VOICE = CONFIG.aiVoice;   // a Piper mindig elérhető (demóban és tartaléknak is)
const PIPER_VOICES = [['hu_HU-anna-medium','Anna (női)'], ['hu_HU-berta-medium','Berta (női)'], ['hu_HU-imre-medium','Imre (férfi)']];
const PIPER_URL = 'https://cdn.jsdelivr.net/npm/@mintplex-labs/piper-tts-web@1.0.4/dist/piper-tts-web.js';
let piperMod = null;
/* free text-to-speech in the browser (Piper, open source): the voice model (~60 MB) is downloaded once and kept by the browser */
/* the Piper library reads the speaking rate (length_scale) from the voice's config file when it loads the voice; we keep a handle on
   that object, so "Felolvasás: Lassú" on the book can slow the reading down (the sound stays natural, only the tempo changes) */
const PIPER_SLOW_SCALE = 1.18; let PIPER_SLOW = true; const PIPER_CFG = [];
{ const parse = JSON.parse; JSON.parse = function(t, r){ const o = parse.call(JSON, t, r);
    if (o && typeof o === 'object' && o.inference && o.espeak && o.audio){ o.inference.__base ??= (o.inference.length_scale || 1); o.inference.length_scale = o.inference.__base * (PIPER_SLOW ? PIPER_SLOW_SCALE : 1); PIPER_CFG.push(o); }
    return o; }; }
function setPiperSpeed(slow){ PIPER_SLOW = !!slow; for (const c of PIPER_CFG) c.inference.length_scale = c.inference.__base * (PIPER_SLOW ? PIPER_SLOW_SCALE : 1); }
let ttsFallbackNoted = false;
async function synth(text, voice, slow = true){
  // a szerveres hang (Azure/ElevenLabs), ha nincs megadva konkrét Piper-hang; hiba esetén tartalék: Piper
  if (CONFIG.voice.provider === 'server' && !voice && !DEMO){
    try{ return await store.tts(text, slow); }
    catch(e){ console.warn('Szerveres felolvasás nem sikerült, Piper-tartalék:', e.message);
      if (!ttsFallbackNoted){ ttsFallbackNoted = true; toast('Az AI-hang most nem érhető el – a tartalék hang olvas fel.'); } }
  }
  setPiperSpeed(slow);
  try{ piperMod ||= await import(PIPER_URL); }catch(e){ throw new Error('A felolvasó nem töltődött be – ellenőrizd az internetet.'); }
  const bar = dlBar();
  try{ return await piperMod.predict({text, voiceId: voice || CONFIG.voice.piper}, p => { if (p && p.total) bar.set(p.loaded/p.total); }); }
  finally { bar.done(); }
}
function dlBar(){
  let el = null;
  return {
    set(f){ if (f >= 1) return; if (!el){ el = document.createElement('div'); el.className = 'dl'; document.body.appendChild(el); }
      el.innerHTML = `<b>A felolvasó hang letöltése</b> (csak az első alkalommal, kb. 60 MB) – ${Math.round(f*100)}%<i style="width:${(f*100).toFixed(0)}%"></i>`; },
    done(){ if (el) el.remove(); }
  };
}
const BANK = window.KERDESBANK || [];
const TOPICS = [...BANK.map(t => t.topic), 'Egyéb'];
const TOPIC_ICON = Object.fromEntries([...BANK.map(t => [t.topic, t.icon]), ['Egyéb', '✳️']]);

/* ───────────── helpers ───────────── */
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const uuid = () => crypto.randomUUID ? crypto.randomUUID() : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => { const r = Math.random()*16|0; return (c==='x'?r:(r&3|8)).toString(16); });
const fmtSec = s => { s = Math.round(s||0); return `${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`; };
const fmtDur = s => { s = Math.round(s||0); const h = Math.floor(s/3600), m = Math.round((s%3600)/60); return h ? `${h} óra ${m} perc` : `${Math.max(1, m)} perc`; };
const fmtDate = d => d ? new Date(d).toLocaleDateString('hu-HU', {year:'numeric', month:'long', day:'numeric'}) : '';
const fmtDay = d => d ? new Date(d).toLocaleDateString('hu-HU', {month:'long', day:'numeric'}) : '';
/* "november 9-én", "november 3-án", "november 1-jén" – the suffix follows the spoken ordinal (elseje, második, harmadik…) */
const dayOn = d => { const x = new Date(d), n = x.getDate(), month = x.toLocaleDateString('hu-HU', {month:'long'});
  const suf = n === 1 ? 'jén' : n === 2 ? 'án' : n % 10 ? ({1:'én',2:'én',3:'án',4:'én',5:'én',6:'án',7:'én',8:'án',9:'én'})[n % 10] : ({10:'én',20:'án',30:'án'})[n];   // 2: második → 2-án, de 12, 22: …kettedike → -én
  return `${month} ${n}-${suf}`; };
const fmtDateTime = d => d ? new Date(d).toLocaleString('hu-HU', {month:'long', day:'numeric', hour:'2-digit', minute:'2-digit'}) : '';
const fmtBytes = b => b >= 1e9 ? (b/1e9).toFixed(1).replace('.',',')+' GB' : b >= 1e6 ? (b/1e6).toFixed(0)+' MB' : Math.max(1,Math.round(b/1e3))+' KB';
const iso = d => new Date(d).toISOString();
function toast(msg, ms=2800){ const t=document.createElement('div'); t.className='toast'; t.textContent=msg; document.body.appendChild(t); setTimeout(()=>t.remove(), ms); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const CRC_T = (() => { const t = new Uint32Array(256); for (let n=0;n<256;n++){ let c=n; for (let k=0;k<8;k++) c = c&1 ? 0xEDB88320^(c>>>1) : c>>>1; t[n]=c>>>0; } return t; })();
function crc32n(u8){ let c = 0xFFFFFFFF; for (let i=0;i<u8.length;i++) c = CRC_T[(c^u8[i])&255]^(c>>>8); return (c^0xFFFFFFFF)>>>0; }
const crc32 = u8 => crc32n(u8).toString(16).padStart(8,'0');
function b64(u8){ let s=''; for (let i=0;i<u8.length;i+=0x8000) s += String.fromCharCode.apply(null, u8.subarray(i,i+0x8000)); return btoa(s); }
function unb64(str){ const s=atob(str); const u=new Uint8Array(s.length); for (let i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
const safeName = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^\w\- ]+/g,'').trim().slice(0,60).replace(/\s+/g,' ') || 'mese';
const norm = s => String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
const platform = () => isIOS() ? 'ios' : /Android/i.test(navigator.userAgent) ? 'android' : 'desktop';
const isIOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
function download(blob, name){ const url = URL.createObjectURL(blob), a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000); }

/* tiny IndexedDB key-value store for audio blobs (demo + simulator) */
function idb(name){
  const open = () => new Promise((res, rej) => { const r = indexedDB.open(name, 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
  const tx = async (mode, fn) => { const db = await open(); return new Promise((res, rej) => { const t = db.transaction('kv', mode); const st = t.objectStore('kv'); const q = fn(st); t.oncomplete = () => res(q && q.result); t.onerror = () => rej(t.error); }); };
  return { get: k => tx('readonly', s => s.get(k)), set: (k, v) => tx('readwrite', s => s.put(v, k)), del: k => tx('readwrite', s => s.delete(k)) };
}

/* minimal ZIP writer (stored, no compression – WAV does not compress anyway), UTF-8 file names */
function makeZip(files){
  const enc = new TextEncoder(), parts = [], central = []; let off = 0;
  const dosTime = d => ((d.getHours()<<11)|(d.getMinutes()<<5)|(d.getSeconds()>>1)) & 0xFFFF;
  const dosDate = d => (((d.getFullYear()-1980)<<9)|((d.getMonth()+1)<<5)|d.getDate()) & 0xFFFF;
  for (const f of files){
    const name = enc.encode(f.name), data = f.data, crc = crc32n(data), d = f.date || new Date();
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0,0x04034b50,true); h.setUint16(4,20,true); h.setUint16(6,0x0800,true); h.setUint16(8,0,true); h.setUint16(10,dosTime(d),true); h.setUint16(12,dosDate(d),true);
    h.setUint32(14,crc,true); h.setUint32(18,data.length,true); h.setUint32(22,data.length,true); h.setUint16(26,name.length,true); h.setUint16(28,0,true);
    parts.push(new Uint8Array(h.buffer), name, data);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0,0x02014b50,true); c.setUint16(4,20,true); c.setUint16(6,20,true); c.setUint16(8,0x0800,true); c.setUint16(10,0,true); c.setUint16(12,dosTime(d),true); c.setUint16(14,dosDate(d),true);
    c.setUint32(16,crc,true); c.setUint32(20,data.length,true); c.setUint32(24,data.length,true); c.setUint16(28,name.length,true); c.setUint32(42,off,true);
    central.push(new Uint8Array(c.buffer), name);
    off += 30 + name.length + data.length;
  }
  const csize = central.reduce((a,x) => a+x.length, 0), e = new DataView(new ArrayBuffer(22));
  e.setUint32(0,0x06054b50,true); e.setUint16(8,files.length,true); e.setUint16(10,files.length,true); e.setUint32(12,csize,true); e.setUint32(16,off,true);
  return new Blob([...parts, ...central, new Uint8Array(e.buffer)], {type:'application/zip'});
}

/* ───────────── audio: record → 16 kHz mono WAV ───────────── */
function encodeWav(f32, rate){
  const buf = new ArrayBuffer(44 + f32.length*2), v = new DataView(buf);
  const w = (o, s) => { for (let i=0;i<s.length;i++) v.setUint8(o+i, s.charCodeAt(i)); };
  w(0,'RIFF'); v.setUint32(4, 36+f32.length*2, true); w(8,'WAVE'); w(12,'fmt '); v.setUint32(16,16,true); v.setUint16(20,1,true); v.setUint16(22,1,true);
  v.setUint32(24,rate,true); v.setUint32(28,rate*2,true); v.setUint16(32,2,true); v.setUint16(34,16,true); w(36,'data'); v.setUint32(40,f32.length*2,true);
  for (let i=0;i<f32.length;i++){ const s=Math.max(-1,Math.min(1,f32[i])); v.setInt16(44+i*2, s<0?s*0x8000:s*0x7FFF, true); }
  return new Blob([buf], {type:'audio/wav'});
}
async function toWav16k(blob){
  const ab = await blob.arrayBuffer();
  const Ctx = window.AudioContext || window.webkitAudioContext; const ctx = new Ctx();
  const src = await new Promise((res, rej) => { const p = ctx.decodeAudioData(ab, res, rej); if (p && p.then) p.then(res, rej); });
  ctx.close && ctx.close();
  const rate = 16000, len = Math.max(1, Math.ceil(src.duration*rate));
  const off = new OfflineAudioContext(1, len, rate); const n = off.createBufferSource(); n.buffer = src; n.connect(off.destination); n.start();
  const out = await off.startRendering(); const d = out.getChannelData(0);
  let peak = 0; for (let i=0;i<d.length;i++) peak = Math.max(peak, Math.abs(d[i]));
  if (peak > 0.01 && peak < 0.7){ const g = 0.89/peak; for (let i=0;i<d.length;i++) d[i]*=g; }
  return { wav: encodeWav(d, rate), seconds: src.duration };
}
function wavSeconds(u8){ try{ const v=new DataView(u8.buffer,u8.byteOffset); return v.getUint32(40,true)/v.getUint32(28,true); }catch(e){ return 0; } }

/* ═══════════════ STORE A: demo (this browser only) ═══════════════ */
function DemoStore(){
  const K = 'nm_family_demo2', blobs = idb('nm_family_demo_audio');
  const blank = () => ({users:[], session:null, families:{}, members:[], invites:[], data:{}, devices:{}});
  let S; try{ S = JSON.parse(localStorage.getItem(K)) || blank(); }catch(e){ S = blank(); }
  const save = () => { try{ localStorage.setItem(K, JSON.stringify(S)); }catch(e){} };
  const hash = async s => b64(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('nm:'+s))));
  const me = () => S.members.find(m => m.user_id === S.session) || null;
  const fid = () => me().family_id;
  const D = () => (S.data[fid()] ||= {questions:[], recordings:[]});
  const view = m => m && ({...m, family:{...S.families[m.family_id]}});
  const needOwner = () => { if (me().role !== 'owner') throw new Error('Ezt csak a család fiókjának tulajdonosa teheti meg.'); };
  return {
    demo:true,
    async current(){ return view(me()); },
    async usernameFree(u){ return !Object.values(S.families).some(f => f.username === u.toLowerCase()); },
    async inviteInfo(code){ const i = S.invites.find(x => x.code === code && !x.used_by && +new Date(x.expires_at) > Date.now()); return i ? S.families[i.family_id].display_name : null; },
    async signUp({username, display_name, name, email, password, invite}){
      email = email.toLowerCase();
      if (S.users.some(x => x.email === email)) throw new Error('Ezzel az e-mail-címmel már van fiók.');
      const u = {id:uuid(), email, pass:await hash(password)};
      if (invite){
        const i = S.invites.find(x => x.code === invite && !x.used_by && +new Date(x.expires_at) > Date.now());
        if (!i) throw new Error('A meghívó érvénytelen vagy lejárt.');
        S.users.push(u); S.members.push({user_id:u.id, family_id:i.family_id, name:name || 'Családtag', email, role:'member', notify:true, created_at:iso(Date.now())});
        i.used_by = u.id; i.used_at = iso(Date.now());
      } else {
        username = username.toLowerCase();
        if (!(await this.usernameFree(username))) throw new Error('Ez a felhasználónév már foglalt.');
        const f = {id:uuid(), username, display_name, created_at:iso(Date.now())};
        S.families[f.id] = f; S.users.push(u); S.members.push({user_id:u.id, family_id:f.id, name:name || 'Én', email, role:'owner', notify:true, created_at:iso(Date.now())});
      }
      S.session = u.id; save(); return {user:view(me()), needsConfirm:false};
    },
    async signIn(login, password){
      login = login.toLowerCase().trim();
      let email = login;
      if (!login.includes('@')){ const f = Object.values(S.families).find(f => f.username === login); const o = f && S.members.find(m => m.family_id === f.id && m.role === 'owner'); email = o ? o.email : ''; }
      const u = S.users.find(x => x.email === email);
      if (!u || u.pass !== await hash(password)) throw new Error('Hibás felhasználónév vagy jelszó.');
      S.session = u.id; save(); return view(me());
    },
    async signOut(){ S.session = null; save(); },
    async resetPassword(){ throw new Error('Demó módban nincs e-mail-küldés.'); },
    async setPassword(pw){ S.users.find(u => u.id === S.session).pass = await hash(pw); save(); },
    onRecovery(){},
    async updateFamily(patch){ needOwner(); Object.assign(S.families[fid()], patch); save(); return {...S.families[fid()]}; },
    async listMembers(){ return S.members.filter(m => m.family_id === fid()).map(m => ({...m})); },
    async updateMe(patch){ Object.assign(me(), patch); save(); },
    async removeMember(uid){ needOwner(); const m = S.members.find(x => x.user_id === uid && x.family_id === fid()); if (!m || m.role === 'owner') return; S.members = S.members.filter(x => x !== m); S.users = S.users.filter(u => u.id !== uid); save(); },
    async createInvite(){ const i = {code:uuid().replace(/-/g,'').slice(0,18), family_id:fid(), created_by:S.session, created_at:iso(Date.now()), expires_at:iso(Date.now()+14*864e5), used_by:null}; S.invites.push(i); save(); return i; },
    async listInvites(){ return S.invites.filter(i => i.family_id === fid() && !i.used_by && +new Date(i.expires_at) > Date.now()); },
    async deleteInvite(code){ S.invites = S.invites.filter(i => i.code !== code); save(); },
    async listQuestions(){ return [...D().questions].sort((a,b) => (a.sort-b.sort) || (a.created_at < b.created_at ? -1 : 1)); },
    async addQuestion(q){ const row = {id:uuid(), family_id:fid(), created_by:S.session, created_at:iso(Date.now()), status:'queued', topic:null, sort:0, show_from:null, audio_path:null, audio_seconds:null, device_id:null, sent_at:null, answered_at:null, books:null, delivered:{}, factory_id:null, book_order:null, ...q}; D().questions.push(row); save(); return row; },
    async addQuestions(list){ const have = new Set(D().questions.map(q => q.factory_id).filter(Boolean)); const out = []; for (const q of list) if (!q.factory_id || !have.has(q.factory_id)) out.push(await this.addQuestion(q)); return out; },
    async updateQuestion(id, patch){ const q = D().questions.find(x => x.id === id); if (!q) return null; Object.assign(q, patch); save(); return q; },
    async deleteQuestion(id){ const d = D(); const q = d.questions.find(x => x.id === id); if (q?.audio_path) await blobs.del(q.audio_path); d.questions = d.questions.filter(x => x.id !== id); d.recordings.forEach(r => { if (r.question_id === id) r.question_id = null; }); save(); },
    async putAudio(path, blob){ await blobs.set(path, blob); },
    async getAudio(path){ const b = await blobs.get(path); if (!b) throw new Error('A hangfájl nem található.'); return b; },
    async removeAudio(paths){ for (const p of paths) await blobs.del(p); },
    async listRecordings(){ return [...D().recordings].sort((a,b) => (b.recorded_at||'') < (a.recorded_at||'') ? -1 : 1); },
    async addRecording(r){ const d = D(); if (d.recordings.some(x => x.device_file === r.device_file && (x.device_id || '') === (r.device_id || ''))) return null; const row = {id:uuid(), family_id:fid(), uploaded_at:iso(Date.now()), favorite:false, transcript:null, ...r}; d.recordings.push(row); save(); return row.id; },
    async updateRecording(id, patch){ const r = D().recordings.find(x => x.id === id); Object.assign(r, patch); save(); return r; },
    async getDevice(id){ const d = S.devices[id]; return d && d.family_id === fid() ? d : null; },
    async bindDevice(row, opt={}){ let d = S.devices[row.id];
      if (d && d.family_id !== fid()){ if (!opt.claimable) throw new Error(bookErr('other_family')); d = null; }   // gyári állapotú könyv: az új család átveszi
      S.devices[row.id] = {...(d||{name:newBookName(), created_at:iso(Date.now())}), ...row, family_id:fid()}; save(); return {...S.devices[row.id], isNew:!d}; },
    async removeDevice(id){ const d = S.devices[id]; if (d && d.family_id === fid()) delete S.devices[id]; save(); },
    async renameDevice(id, name){ S.devices[id].name = name; save(); },
    async listDevices(){ return Object.values(S.devices).filter(d => d.family_id === fid()); },
    async notifyNew(ids){ const n = S.members.filter(m => m.family_id === fid() && m.notify && m.user_id !== S.session).length; return {sent:n, demo:true}; },
    async tts(){ return null; },
    async updateDevice(id, patch){ Object.assign(S.devices[id], patch); save(); },
    async transcribe(id){ await sleep(900); const r = D().recordings.find(x => x.id === id);
      const text = `(Demó átirat) Hát, ha már megkérdezted… „${r.question_text || 'Ez'}” – erről sokat tudnék mesélni. Az élesben futó oldalon itt a nagyi szavai jelennek meg, szóról szóra.`;
      Object.assign(r, {transcript:text, transcript_at:iso(Date.now())}); save(); return text; },
    async shareLink(){ return null; },
    async deleteFamily(){ needOwner(); const f = fid(); const paths = [...D().questions.map(q => q.audio_path), ...D().recordings.map(r => r.path)].filter(Boolean); await this.removeAudio(paths);
      const ids = S.members.filter(m => m.family_id === f).map(m => m.user_id); delete S.families[f]; delete S.data[f];
      S.members = S.members.filter(m => m.family_id !== f); S.users = S.users.filter(u => !ids.includes(u.id)); S.invites = S.invites.filter(i => i.family_id !== f);
      Object.keys(S.devices).forEach(k => { if (S.devices[k].family_id === f) delete S.devices[k]; }); S.session = null; save(); },
    async deleteMe(){ if (me().role === 'owner') throw new Error('A tulajdonos csak a teljes családot törölheti.'); const id = S.session; S.members = S.members.filter(m => m.user_id !== id); S.users = S.users.filter(u => u.id !== id); S.session = null; save(); }
  };
}

/* ═══════════════ STORE B: Supabase ═══════════════ */
function SupaStore(){
  let sb, me = null, recoveryCb = null;
  const ready = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js';
    s.onload = () => { sb = window.supabase.createClient(CONFIG.supabaseUrl, CONFIG.supabaseKey, {auth:{persistSession:true, autoRefreshToken:true}}); sb.auth.onAuthStateChange(ev => { if (ev === 'PASSWORD_RECOVERY' && recoveryCb) recoveryCb(); }); res(); };
    s.onerror = () => rej(new Error('Nem sikerült betölteni a kapcsolódó programot. Ellenőrizd az internetet.')); document.head.appendChild(s);
  });
  const huErr = m => /Invalid login/i.test(m) ? 'Hibás felhasználónév vagy jelszó.' : /Email not confirmed/i.test(m) ? 'Még nem erősítetted meg az e-mail-címed. Nézd meg a postafiókodat.' : /already registered|already been registered/i.test(m) ? 'Ezzel az e-mail-címmel már van fiók.' : /Password should be/i.test(m) ? 'A jelszó legalább 8 karakter legyen.' : /duplicate key.*devices/i.test(m) ? 'Ez a könyv egy másik családhoz tartozik.' : /rate limit/i.test(m) ? 'Túl sok próbálkozás. Várj pár percet.' : /meghívó/i.test(m) ? 'A meghívó érvénytelen vagy lejárt.' : /Database error saving new user/i.test(m) ? 'A regisztráció nem sikerült (lejárt meghívó vagy foglalt felhasználónév).' : m;
  const chk = ({data, error}) => { if (error) throw new Error(huErr(error.message)); return data; };
  const fid = () => me.family_id;
  const fn = async (name, body) => { const {data, error} = await sb.functions.invoke(name, {body}); if (error){ let m = error.message; try{ m = (await error.context.json()).error || m; }catch(e){} throw new Error(m); } if (data && !(data instanceof Blob) && data.error) throw new Error(data.error); return data; };
  return {
    demo:false,
    async current(){ await ready; const {data:{session}} = await sb.auth.getSession(); if (!session) return me = null;
      const {data} = await sb.from('members').select('user_id,family_id,name,email,role,notify,family:families(id,username,display_name)').eq('user_id', session.user.id).maybeSingle();
      return me = data || null; },
    async usernameFree(u){ await ready; return chk(await sb.rpc('username_free', {p_username:u})); },
    async inviteInfo(code){ await ready; return chk(await sb.rpc('invite_info', {p_code:code})); },
    async signUp({username, display_name, name, email, password, invite}){ await ready;
      if (!invite && !(await this.usernameFree(username))) throw new Error('Ez a felhasználónév már foglalt.');
      const data = chk(await sb.auth.signUp({email, password, options:{data: invite ? {invite, name} : {username:username.toLowerCase(), display_name, name}, emailRedirectTo: location.origin+location.pathname}}));
      if (!data.session) return {user:null, needsConfirm:true};
      return {user: await this.current(), needsConfirm:false}; },
    async signIn(login, password){ await ready;
      const {data:email, error} = await sb.rpc('login_check', {p_login:login.trim(), p_password:password});
      if (error) throw new Error(/too_many/.test(error.message) ? 'Túl sok sikertelen próbálkozás. Várj 15 percet, vagy lépj be az e-mail-címeddel.' : huErr(error.message));
      if (!email) throw new Error('Hibás felhasználónév vagy jelszó.');
      chk(await sb.auth.signInWithPassword({email, password})); return await this.current(); },
    async signOut(){ await ready; await sb.auth.signOut(); me = null; },
    async resetPassword(login){ await ready; login = login.trim();
      if (!login.includes('@')) throw new Error('Új jelszót az e-mail-címeddel kérhetsz – írd be azt a felhasználónév helyére.');
      chk(await sb.auth.resetPasswordForEmail(login, {redirectTo: location.origin+location.pathname})); },
    async setPassword(pw){ await ready; chk(await sb.auth.updateUser({password:pw})); },
    onRecovery(cb){ recoveryCb = cb; },
    async updateFamily(patch){ return chk(await sb.from('families').update(patch).eq('id', fid()).select().single()); },
    async listMembers(){ return chk(await sb.from('members').select('*').order('created_at')); },
    async updateMe(patch){ chk(await sb.from('members').update(patch).eq('user_id', me.user_id)); Object.assign(me, patch); },
    async removeMember(uid){ chk(await sb.from('members').delete().eq('user_id', uid)); },
    async createInvite(){ return chk(await sb.from('invites').insert({family_id:fid(), created_by:me.user_id}).select().single()); },
    async listInvites(){ return chk(await sb.from('invites').select('*').is('used_by', null).gt('expires_at', iso(Date.now())).order('created_at')); },
    async deleteInvite(code){ chk(await sb.from('invites').delete().eq('code', code)); },
    async listQuestions(){ return chk(await sb.from('questions').select('*').order('sort').order('created_at')); },
    async addQuestion(q){ return chk(await sb.from('questions').insert({...q, family_id:fid(), created_by:me.user_id}).select().single()); },
    async addQuestions(list){ return chk(await sb.from('questions').upsert(list.map(q => ({...q, family_id:fid(), created_by:me.user_id})), {onConflict:'family_id,factory_id', ignoreDuplicates:true}).select()); },
    async updateQuestion(id, patch){ return chk(await sb.from('questions').update(patch).eq('id', id).select().maybeSingle()); },
    async deleteQuestion(id){ const q = chk(await sb.from('questions').select('audio_path').eq('id', id).maybeSingle()); if (q?.audio_path) await sb.storage.from('csalad').remove([q.audio_path]); chk(await sb.from('questions').delete().eq('id', id)); },
    async putAudio(path, blob){ chk(await sb.storage.from('csalad').upload(path, blob, {contentType:blob.type || 'audio/wav', upsert:true})); },
    async getAudio(path){ return chk(await sb.storage.from('csalad').download(path)); },
    async removeAudio(paths){ for (let i=0;i<paths.length;i+=100) chk(await sb.storage.from('csalad').remove(paths.slice(i,i+100))); },
    async listRecordings(){ return chk(await sb.from('recordings').select('*').order('recorded_at', {ascending:false})); },
    async addRecording(r){ const rows = chk(await sb.from('recordings').upsert({...r, family_id:fid()}, {onConflict:'family_id,device_id,device_file', ignoreDuplicates:true}).select('id')); return rows && rows[0] ? rows[0].id : null; },
    async updateRecording(id, patch){ return chk(await sb.from('recordings').update(patch).eq('id', id).select().single()); },
    async getDevice(id){ return chk(await sb.from('devices').select('*').eq('id', id).maybeSingle()); },
    async bindDevice(row, opt={}){ const ex = await this.getDevice(row.id);
      if (ex) return chk(await sb.from('devices').update(row).eq('id', row.id).select().single());
      const ins = await sb.from('devices').insert({...row, name:newBookName(), family_id:fid()}).select().single();
      if (ins.error && ins.error.code === '23505'){              // a könyv egy másik családnál van nyilvántartva
        if (!opt.claimable) throw new Error(bookErr('other_family'));
        chk(await sb.rpc('claim_device', {p_id:row.id}));        // gyári állapotú könyv: az új család átveszi
        return {...chk(await sb.from('devices').update({...row, name:newBookName()}).eq('id', row.id).select().single()), isNew:true};
      }
      return {...chk(ins), isNew:true}; },
    async removeDevice(id){ chk(await sb.from('questions').update({device_id:null}).eq('device_id', id)); chk(await sb.from('devices').delete().eq('id', id)); },
    async renameDevice(id, name){ chk(await sb.from('devices').update({name}).eq('id', id)); },
    async listDevices(){ return chk(await sb.from('devices').select('*')); },
    async notifyNew(ids){ return await fn('ertesites', {recordings:ids}); },
    async transcribe(id){ return (await fn('atiras', {id})).text; },
    async updateDevice(id, patch){ chk(await sb.from('devices').update(patch).eq('id', id)); },
    async tts(text, slow){ const b = await fn(CONFIG.voice.fn || 'felolvasas', {text, slow}); if (!(b instanceof Blob)) throw new Error('A felolvasás nem sikerült.'); return b; },
    async shareLink(path){ const d = chk(await sb.storage.from('csalad').createSignedUrl(path, CONFIG.shareDays*86400)); return d.signedUrl; },
    async deleteFamily(){ const qs = await this.listQuestions(), rs = await this.listRecordings();
      await this.removeAudio([...qs.map(q => q.audio_path), ...rs.map(r => r.path)].filter(Boolean));
      chk(await sb.rpc('delete_family')); await sb.auth.signOut(); me = null; },
    async deleteMe(){ chk(await sb.rpc('delete_me')); await sb.auth.signOut(); me = null; }
  };
}

const store = DEMO ? DemoStore() : SupaStore();
let SIM = null, SIM_SLOT = 1; window.sim = () => SIM ||= new SimLink(SIM_SLOT);
const famPath = (...p) => [A.fam.family_id, ...p].join('/');
/* ── several books in one family (mama, papa) ──
   q.books     = the books the question is for (empty = every book of the family)
   q.delivered = {bookId: time} – where it is already on the book
   q.status stays the family-level summary: queued = still has to go onto at least one book */
const multi = () => A.devices.length > 1;
const devName = id => (A.devices.find(d => d.id === id) || {}).name || 'Könyv';
const newBookName = () => { const n = (A.devices || []).length; return n ? `${n+1}. könyv` : 'Nagyi könyve'; };
const dlv = q => q.delivered || {};
/* ── factory questions (gyari.js = nagyi-firmware/gyari/gyari-kerdesek.json): the same 52 are on every new book (ids gyari-01 …).
   On the book a question is known by its "book id": the factory id for these, the row id for the family's own questions. */
const GY = window.GYARI || [], GY_BY = Object.fromEntries(GY.map(g => [g.id, g]));
const bid = q => q.factory_id || q.id;
const byBid = id => A.questions.find(q => bid(q) === id);
const isPristine = q => { const g = q && q.factory_id && GY_BY[q.factory_id]; return !!g && (q.kind || 'question') === 'question' && q.text === g.text && !q.asked_by && q.audio_kind !== 'own' && !q.show_from; };
/* the factory list in the ideas bank: the rewritten (gender-neutral) factory questions stand for their original bank wording */
const GY_ALIAS = {'Hogyan ismerkedtetek meg a nagypapával?':'gyari-06', 'Mi tetszett meg benne először?':'gyari-14',
  'Mi a te legjobb receptjeid? Mondd el lépésről lépésre az egyiket!':'gyari-16', 'Milyen volt, amikor először lettél nagymama?':'gyari-48'};
const factoryFor = text => GY.find(g => norm(g.text) === norm(text)) || GY_BY[GY_ALIAS[text]] || null;
const bankItems = topic => { const t = BANK.find(x => x.topic === topic) || BANK[0]; if (!t) return [];
  const inBank = new Set(t.q.map(x => (factoryFor(x) || {}).id).filter(Boolean));
  return [...t.q, ...GY.filter(g => g.topic === t.topic && !inBank.has(g.id)).map(g => g.text)]; };   // factory questions that have no bank wording
/* untouched factory questions (a restored one gets the family's name as asker, so it is the family's own pick again) */
const isHome = q => isPristine(q);
/* ── the book's order: q.sort is the single source (may be fractional); on the book: order = sort × 1000.
   A newly added question goes to the top of the queue; any question can be moved (↑ ↓ „Legyen a következő”). */
const ordOf = q => Math.round((q.sort || 0) * 1000);
const bySort = (a, b) => (a.sort || 0) - (b.sort || 0) || String(a.created_at || '').localeCompare(String(b.created_at || ''));
const upcoming = () => A.questions.filter(q => isActive(q) && q.status !== 'answered' && !isTomb(q)).sort(bySort);   // still to be asked, in the book's order
const orderDirty = q => isActive(q) && Object.keys(dlv(q)).length && q.book_order != null && q.book_order !== ordOf(q);
const isTomb = q => !!q.factory_id && q.status === 'removed' && !Object.keys(dlv(q)).length;   // deleted factory question: kept, so it never comes back
const isMsg = q => (q && q.kind) === 'message';
const isAi = k => k === 'ai' || k === 'ai_slow';
/* the reading tempo is a setting of the book (menu: Felolvasás); the AI voice is made to match the book it goes onto */
const slowFor = B => { const d = A.devices.find(x => x.id === B) || A.devices[0]; return !(d && d.settings && d.settings.rate === 'Normál'); };
const targetsOf = q => (q.books && q.books.length) ? q.books.filter(id => A.devices.some(d => d.id === id)) : A.devices.map(d => d.id);
const isActive = q => q.status !== 'draft' && q.status !== 'removed';
const needsPut = (q, B) => isActive(q) && q.status !== 'answered' && targetsOf(q).includes(B) && !dlv(q)[B];   // a megválaszolt soha nem megy vissza
const needsDel = (q, B) => !!dlv(q)[B] && (q.status === 'removed' || (q.status !== 'draft' && !targetsOf(q).includes(B)));
const recsOn = (q, B) => A.recordings.filter(r => r.question_id === q.id && (!B || (r.device_id || '') === B || !r.device_id));
function statusOf(q){
  if (!isActive(q)) return q.status;
  const T = targetsOf(q);
  // megválaszolt marad akkor is, ha már nincs a könyvön (különben a szinkron újra feltenné) – több könyvnél: ha minden célkönyvről jött rá mese
  if (!isMsg(q)){ const rb = new Set(A.recordings.filter(r => r.question_id === q.id).map(r => r.device_id || ''));
    if (rb.size && (!T.length || rb.has('') || T.every(B => rb.has(B)))) return 'answered'; }
  else if (q.answered_at) return 'answered';                          // message: "answered" = the book read it out
  if (!T.length || T.some(B => !dlv(q)[B])) return 'queued';
  return 'on_device';
}
/* keeps the summary status in step with the books; removed questions that are on no book any more are deleted */
async function syncStatuses(){
  let changed = false;
  for (const q of A.questions){
    if (q.status === 'removed' && !Object.keys(dlv(q)).length){ if (q.factory_id) continue; await store.deleteQuestion(q.id); changed = true; continue; }
    const st = statusOf(q); if (st !== q.status){ const patch = {status:st}; if (st === 'answered' && !q.answered_at) patch.answered_at = new Date().toISOString(); await store.updateQuestion(q.id, patch); changed = true; }
  }
  if (changed) await refresh();
}
async function setDelivered(q, B, on){
  const m = {...dlv(q)}; if (on) m[B] = new Date().toISOString(); else delete m[B];
  q.delivered = m; await store.updateQuestion(q.id, on ? {delivered:m, sent_at:m[B]} : {delivered:m});
}

/* the book reports messages it has read out as "answered" */
async function markReadMessages(list){
  for (const bq of list || []){ const q = byBid(bq.id); if (q && isMsg(q) && bq.answered && !q.answered_at) await store.updateQuestion(q.id, {answered_at:new Date().toISOString()}); }
}

/* ═══════════════ THE BOOK over USB (Web Serial) + simulator ═══════════════ */
class SerialLink {
  static supported(){ return 'serial' in navigator; }
  async open(port){
    this.port = port || await navigator.serial.requestPort({filters:[{usbVendorId:0x2E8A}]});
    await this.port.open({baudRate:115200, bufferSize:65536});
    this.enc = new TextEncoder(); this.writer = this.port.writable.getWriter();
    this.reader = this.port.readable.pipeThrough(new TextDecoderStream()).getReader(); this.buf = '';
    this.port.addEventListener?.('disconnect', () => this.onLost && this.onLost());
  }
  /* after a firmware update the book restarts: the permitted port comes back without asking again */
  static async reopen(){
    for (const p of await navigator.serial.getPorts()){
      const i = p.getInfo ? p.getInfo() : {}; if (i.usbVendorId && i.usbVendorId !== 0x2E8A) continue;
      const l = new SerialLink(); try{ await l.open(p); const h = await l.cmd({cmd:'hello'}, 3000); return {link:l, hello:h}; }catch(e){ try{ await l.close(); }catch(_){} }
    }
    return null;
  }
  async line(timeout=8000){
    const t0 = Date.now();
    while (true){
      const i = this.buf.indexOf('\n'); if (i >= 0){ const l = this.buf.slice(0,i).trim(); this.buf = this.buf.slice(i+1); if (l.startsWith('{')) return l; continue; }
      if (Date.now()-t0 > timeout) throw new Error('A könyv nem válaszol. Húzd ki és dugd vissza a kábelt.');
      this.pend ||= this.reader.read();                       // keep ONE pending read, so nothing is lost on a timeout
      const r = await Promise.race([this.pend, sleep(500).then(() => ({tick:true}))]);
      if (r.tick) continue; this.pend = null;
      if (r.done) throw new Error('Megszakadt a kapcsolat a könyvvel.'); this.buf += r.value;
    }
  }
  async cmd(o, timeout){ await this.writer.write(this.enc.encode(JSON.stringify(o)+'\n')); const r = JSON.parse(await this.line(timeout)); if (!r.ok) throw new Error(bookErr(r.err)); return r; }
  async close(){ try{ await this.reader.cancel(); }catch(e){} try{ this.reader.releaseLock(); this.writer.releaseLock(); await this.port.close(); }catch(e){} }
}
const bookErr = e => ({no_sd:'A könyvben nincs vagy hibás az SD-kártya.', full:'Megtelt a könyv tárhelye.', crc:'Átviteli hiba (ellenőrzőösszeg). Próbáld újra.', busy:'A könyv épp felvételt készít. Várj, amíg a nagyi befejezi.', not_found:'A fájl nem található a könyvön.', seq:'Átviteli hiba (sorrend). Próbáld újra.',
  fw_old:'A könyvön már ez vagy újabb program van.', fw_format:'A frissítőfájl sérült. Töltsd újra az oldalt, és próbáld újra.', fw_not_ours:'Ez nem a Nagyi meséi programja.',
  fw_no_slot:'Ehhez a könyvhöz egyszer a gyári (BOOT gombos) telepítés kell, utána már innen frissíthető.', fw_size:'A program túl nagy ehhez a könyvhöz.',
  fw_write:'A program írása nem sikerült. A régi program fut tovább.', fw_verify:'Az ellenőrzés hibát talált. A régi program fut tovább.', fw_none:'Nincs telepítésre váró frissítés a könyvön.',
  other_family:'Ez a könyv egy másik családhoz tartozik. Ha megkaptátok, előbb állítsátok gyári állapotba (a könyv menüjében: Gyári állapot).'}[e] || 'A könyv hibát jelzett: '+e);

const SIM_FW = '0.5.0';
/* A simulated book speaking the same protocol (PROTOKOLL.md) – for trying the site without hardware */
class SimLink {
  constructor(slot = 1){ const k = 'nm_sim_book' + (slot > 1 ? slot : ''); this.files = idb(k); this.K = k; }
  st(){ try{ return JSON.parse(localStorage.getItem(this.K)) || null; }catch(e){ return null; } }
  save(s){ localStorage.setItem(this.K, JSON.stringify(s)); }
  async open(){ this.ensure(); await sleep(350); }
  ensure(){ let s = this.st(); if (!s){ const hex = [...crypto.getRandomValues(new Uint8Array(4))].map(b => b.toString(16).padStart(2,'0')).join('').toUpperCase(); s = {id:'NM-'+hex, q:Object.fromEntries((window.GYARI || []).map(g => [g.id, {id:g.id, kind:'question', text:g.text, who:'', order:g.order * 1000, from:0, audio:0}])), r:{}, total:3880000000}; this.save(s); }
    if (!s.settings){ s.settings = {mode:'Kérdező', freq:'Hetente', day:'Vasárnap', time:'10:00', retry:'3 óra múlva', after:'Mesedoboz lesz', chime:'Harang', volume:'3', rate:'Lassú', maxrec:'5 perc', light:'Be', quiet:'21:00–8:00'}; this.save(s); }
    return s; }
  manifest(s){ return {id:s.id, fw:s.fw || SIM_FW, family:s.family || null, chime:s.chime || '', free:s.total-this.used(s), total:s.total, time:Math.floor(Date.now()/1000), settings:s.settings,
      questions:Object.values(s.q).map(q => ({id:q.id, kind:q.kind || 'question', audio:q.audio, from:q.from || 0, order:q.order, answered:q.kind === 'message' ? !!q.read : Object.values(s.r).some(r => r.q === q.id)})),
      recordings:Object.values(s.r).map(r => ({file:r.file, q:r.q, bytes:r.bytes, sec:r.sec, ts:r.ts, synced:!!r.synced}))}; }
  async driveFiles(){
    const s = this.ensure(), out = [new File([JSON.stringify(this.manifest(s), null, 1)], '_konyv.json', {type:'application/json'})];
    for (const r of Object.values(s.r)){ const u8 = await this.files.get('r/'+r.file); if (u8) out.push(new File([u8], r.file, {type:'audio/wav'})); }
    return out;
  }
  async importBundle(u8){
    if (String.fromCharCode(...u8.subarray(0,4)) !== 'NMQ1') throw new Error('Ez nem kérdéscsomag.');
    const hl = new DataView(u8.buffer, u8.byteOffset).getUint32(4, true), h = JSON.parse(new TextDecoder().decode(u8.subarray(8, 8+hl))), data = u8.subarray(8+hl);
    const s = this.ensure();
    if (s.family && s.family !== h.family) throw new Error('A csomag egy másik családé – a könyv nem olvasta be.');
    if (h.device && h.device !== s.id) throw new Error('A csomag egy másik könyvhöz készült.');
    s.family = h.family;
    for (const id of h.del){ delete s.q[id]; await this.files.del('q/'+id); }
    for (const q of h.put){ const a = data.subarray(q.audio_off, q.audio_off+q.audio_len); if (q.audio_len){ if (crc32(a) !== q.crc) throw new Error(bookErr('crc')); await this.files.set('q/'+q.id, new Uint8Array(a)); } s.q[q.id] = {id:q.id, kind:q.kind || 'question', text:q.text, who:q.who, order:q.order, from:q.from || 0, audio:q.audio_len}; }
    for (const o of h.order || []) if (s.q[o.id]) s.q[o.id].order = o.order;
    for (const f of h.ack) if (s.r[f]) s.r[f].synced = true;
    if (h.chime){ const a = data.subarray(h.chime.off, h.chime.off + h.chime.len); if (crc32(a) !== h.chime.crc) throw new Error(bookErr('crc')); await this.files.set('chime', new Uint8Array(a)); s.chime = h.chime.crc; }
    else if (h.chime_del){ await this.files.del('chime'); s.chime = ''; }
    this.save(s); return {put:h.put.length, del:h.del.length};
  }
  async close(){}
  used(s){ return Object.values(s.q).reduce((a,q) => a+q.audio, 0) + Object.values(s.r).reduce((a,r) => a+r.bytes, 0) + 120e6; }
  async cmd(o){
    await sleep(o.cmd === 'q_chunk' || o.cmd === 'rec_get' ? 4 : 60);
    const s = this.ensure(); const ok = x => ({ok:true, ...x});
    switch (o.cmd){
      case 'hello': return ok({family:s.family || null, fw_slot:2088960, id:s.id, fw:s.fw || SIM_FW, free:s.total-this.used(s), total:s.total, q:Object.keys(s.q).length, r:Object.keys(s.r).length, chime:s.chime || '', settings:s.settings});
      case 'time': return ok();
      case 'list': { const m = this.manifest(s); return ok({questions:m.questions, recordings:m.recordings}); }
      case 'q_put': this.pending = {meta:{id:o.id, kind:o.kind || 'question', text:o.text, who:o.who, order:o.order, from:o.from || 0, audio:o.audio}, crc:o.crc, parts:[]}; return ok();
      case 'q_chunk': if (!this.pending || this.pending.meta.id !== o.id || o.seq !== this.pending.parts.length) throw new Error(bookErr('seq')); this.pending.parts.push(unb64(o.data)); return ok({seq:o.seq});
      case 'q_commit': { const p = this.pending; if (!p) throw new Error(bookErr('seq')); const all = new Uint8Array(p.parts.reduce((a,x) => a+x.length, 0)); let off=0; for (const x of p.parts){ all.set(x, off); off += x.length; }
        if (p.meta.audio){ if (crc32(all) !== p.crc) throw new Error(bookErr('crc')); await this.files.set('q/'+p.meta.id, all); }
        s.q[p.meta.id] = p.meta; this.save(s); this.pending = null; return ok({crc:p.crc}); }
      case 'family': if (s.family && s.family !== o.id) throw new Error(bookErr('other_family')); s.family = o.id; this.save(s); return ok();
      case 'factory_reset': { if (o.id !== s.id) throw new Error(bookErr('bad_json')); for (const k of Object.keys(s.q)) await this.files.del('q/'+k); for (const k of Object.keys(s.r)) await this.files.del('r/'+k); await this.files.del('chime');
        const fresh = {id:s.id, total:s.total, fw:s.fw, q:Object.fromEntries((window.GYARI || []).map(g => [g.id, {id:g.id, kind:'question', text:g.text, who:'', order:g.order * 1000, from:0, audio:0}])), r:{}};
        localStorage.removeItem(this.K); this.save(fresh); this.ensure(); return ok({q:Object.keys(fresh.q).length}); }
      case 'q_order': if (!s.q[o.id]) throw new Error(bookErr('not_found')); s.q[o.id].order = o.order; this.save(s); return ok();
      case 'q_del': delete s.q[o.id]; await this.files.del('q/'+o.id); this.save(s); return ok();
      case 'rec_get': { const u8 = await this.files.get('r/'+o.file); if (!u8) throw new Error(bookErr('not_found')); const part = u8.subarray(o.off, o.off+o.len); return ok({data:b64(part), eof:o.off+o.len >= u8.length}); }
      case 'rec_ack': if (s.r[o.file]) s.r[o.file].synced = true; this.save(s); return ok();
      case 'chime_put': this.cpend = {size:o.audio, crc:o.crc, parts:[]}; return ok();
      case 'chime_chunk': if (!this.cpend || o.seq !== this.cpend.parts.length) throw new Error(bookErr('seq')); this.cpend.parts.push(unb64(o.data)); return ok({seq:o.seq});
      case 'chime_commit': { const c = this.cpend; if (!c) throw new Error(bookErr('seq')); const all = new Uint8Array(c.parts.reduce((a,x) => a+x.length, 0)); let off=0; for (const x of c.parts){ all.set(x, off); off += x.length; }
        if (crc32(all) !== c.crc) throw new Error(bookErr('crc')); await this.files.set('chime', all); s.chime = c.crc; this.save(s); this.cpend = null; return ok({crc:c.crc}); }
      case 'chime_del': await this.files.del('chime'); s.chime = ''; this.save(s); return ok();
      case 'fw_put': if (cmpVer(o.version || '0', s.fw || SIM_FW) <= 0) throw new Error(bookErr('fw_old')); this.fpend = {size:o.size, crc:o.crc, version:o.version, parts:[]}; return ok();
      case 'fw_chunk': if (!this.fpend || o.seq !== this.fpend.parts.length) throw new Error(bookErr('seq')); this.fpend.parts.push(unb64(o.data)); return ok({seq:o.seq});
      case 'fw_commit': { const f = this.fpend; if (!f) throw new Error(bookErr('seq')); const all = new Uint8Array(f.parts.reduce((a,x) => a+x.length, 0)); let off=0; for (const x of f.parts){ all.set(x, off); off += x.length; }
        if (crc32(all) !== f.crc) throw new Error(bookErr('crc')); this.fready = f.version; this.fpend = null; return ok({crc:f.crc, version:f.version}); }
      case 'fw_apply': if (!this.fready) throw new Error(bookErr('fw_none')); await sleep(1500); s.fw = this.fready; this.fready = null; this.save(s); return ok({version:s.fw, reboot:true});
      default: throw new Error(bookErr('unknown_cmd'));
    }
  }
  /* simulator only: grandma answers the next question that is already "visible" on the book */
  async simulateAnswer(){
    const s = this.ensure(), now = Date.now()/1000;
    const open = Object.values(s.q).filter(q => (q.from || 0) <= now).sort((a,b) => a.order-b.order).filter(q => q.kind === 'message' ? !q.read : !Object.values(s.r).some(r => r.q === q.id));
    const q = open[0] || Object.values(s.q).filter(q => (q.from || 0) <= now && q.kind !== 'message')[0]; if (!q) return null;
    if (q.kind === 'message'){ q.read = true; this.save(s); return q; }   // üzenet: a nagyi meghallgatja, felvétel nincs
    const n = Object.values(s.r).filter(r => r.q === q.id).length + 1;
    const rate = 16000, sec = 6 + Math.random()*6, f = new Float32Array(Math.floor(rate*sec));
    for (let i=0;i<f.length;i++){ const t=i/rate; const syl = Math.max(0, Math.sin(t*Math.PI*3.1)) * Math.max(0, Math.sin(t*Math.PI*0.45+0.3)); const f0 = 190 + 25*Math.sin(t*2.3) + 12*Math.sin(t*7.1);
      f[i] = 0.32*syl*(Math.sin(2*Math.PI*f0*t) + 0.45*Math.sin(4*Math.PI*f0*t) + 0.2*Math.sin(6*Math.PI*f0*t)) * Math.min(1, t*4, (sec-t)*4); }
    const wav = new Uint8Array(await encodeWav(f, rate).arrayBuffer()); const file = `${q.id}-${n}.wav`;
    await this.files.set('r/'+file, wav); s.r[file] = {file, q:q.id, bytes:wav.length, sec, ts:Math.floor(now), synced:false}; this.save(s); return q;
  }
  async reset(){ const s = this.st(); if (s){ for (const k of Object.keys(s.q)) await this.files.del('q/'+k); for (const k of Object.keys(s.r)) await this.files.del('r/'+k); } localStorage.removeItem(this.K); }
}

/* ═══════════════ APP STATE ═══════════════ */
const A = { fam:null, tab:'kerdesek', questions:[], recordings:[], devices:[], members:[], invites:[], book:null, bookInfo:null, plan:null, sim:false, syncing:false, log:[],
  authTab:'login', invite:null, inviteFamily:null, recovery:false, editing:null, bankOpen:false, bankTopic:TOPICS[0],
  draft:{text:'', who:'', topic:'', from:'', audio:null, seconds:0}, mView:localStorage.getItem('nm_mview') || 'tema', mSearch:'', openTx:{} };
const STATUS = {draft:'Piszkozat', queued:'Feltöltésre vár', on_device:'A könyvön', answered:'Megválaszolva', removed:'Levételre vár'};
const isOwner = () => A.fam && A.fam.role === 'owner';

async function refresh(){
  [A.questions, A.recordings, A.devices, A.members] = await Promise.all([store.listQuestions(), store.listRecordings(), store.listDevices(), store.listMembers()]);
  const me = A.members.find(m => m.user_id === A.fam.user_id); if (me) Object.assign(A.fam, {name:me.name, notify:me.notify, role:me.role});
  if (!A.draft.who) A.draft.who = A.fam.name || '';
  if (GY.length && !A.seeding && !A.questions.some(q => q.factory_id)){   // a new family starts with the factory list (the same one a new book has)
    A.seeding = true;
    try{ await store.addQuestions(GY.map(g => ({kind:'question', text:g.text, topic:g.topic, factory_id:g.id, status:'queued', sort:g.order}))); A.questions = await store.listQuestions(); }
    catch(e){ console.warn('A gyári kérdések felvétele nem sikerült:', e.message); }
    A.seeding = false;
  }
  // the question being edited was deleted (or removed): leave edit mode so the composer and the ideas button come back
  if (A.editing && !A.questions.some(q => q.id === A.editing.id && q.status !== 'removed')) resetDraft();
  badges();
}
function badges(){
  const pend = A.questions.filter(q => (q.status === 'queued' && !isHome(q)) || (q.status === 'removed' && !isTomb(q)) || orderDirty(q)).length;
  const seen = +(localStorage.getItem('nm_seen_'+(A.fam?.user_id||'')) || 0); const newRec = A.recordings.filter(r => +new Date(r.uploaded_at) > seen).length;
  $('#bQ').textContent = pend; $('#bQ').classList.toggle('hide', !pend);
  $('#bM').textContent = newRec; $('#bM').classList.toggle('hide', !newRec || A.tab === 'mesek');
}
/* a story opened from a QR code in the memoir: show it in Mesék and start playing (needs a login first) */
async function openStory(){
  const id = A.openStory; if (!id || !A.fam) return;
  A.openStory = null; history.replaceState(null, '', location.pathname);
  const r = A.recordings.find(x => x.id === id); if (!r) return toast('Ez a mese nem található ebben a családban.', 5000);
  A.mView = 'ido'; A.mSearch = ''; await setTab('mesek');
  const el = document.querySelector(`[data-rid="${id}"]`); if (el){ el.scrollIntoView({block:'center'}); el.classList.add('hl'); }
  try{ await PL.play([r], 0); }catch(e){ toast('Koppints a ▶ Meghallgatom gombra a lejátszáshoz.'); }
}
/* from a question: open Mesék with the whole list, scroll to that question's stories and highlight them */
async function showStoriesOf(qid){
  A.mSearch = '';
  const recs = A.recordings.filter(r => r.question_id === qid);
  if (A.mView === 'kedvenc' && !recs.some(r => r.favorite)) A.mView = 'ido';
  await setTab('mesek');
  const els = recs.map(r => document.querySelector(`[data-rid="${r.id}"]`)).filter(Boolean);
  if (!els.length) return;
  document.querySelectorAll('.q.story.hl').forEach(x => x.classList.remove('hl'));
  els.forEach(x => x.classList.add('hl')); els[0].scrollIntoView({behavior:'smooth', block:'center'});
  setTimeout(() => els.forEach(x => x.classList.remove('hl')), 4000);
}
async function setTab(t){
  A.tab = t; document.querySelectorAll('nav.tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === t));
  if (t === 'mesek' && A.fam) localStorage.setItem('nm_seen_'+A.fam.user_id, Date.now());
  if (t === 'csalad'){ try{ A.invites = await store.listInvites(); }catch(e){ A.invites = []; } }
  render(); window.scrollTo(0,0);
  if (t === 'konyv' && A.book && !A.syncing) makePlan().then(render).catch(e => toast(e.message));
}

/* ═══════════════ VIEWS ═══════════════ */
const ICON = {
  book:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M8 4v16"/><circle cx="14.5" cy="14" r="1.6" fill="currentColor"/></svg>',
  play:'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13l11-6.5z"/></svg>',
  pause:'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg>',
  next:'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M6 5.5v13l9-6.5zM16 5h2.5v14H16z"/></svg>',
  close:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  heart:'<svg viewBox="0 0 24 24"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>',
  mic:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
  bubble:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>'
};

/* section header: a tinted band on top of a card that says what the card is for, and what you can do in it */
const SEC_KIND = {write:'Itt írhatsz', set:'Itt állíthatod', sync:'Átvitel a könyvre', view:'Csak megnézhető', save:'Letöltés', danger:'Végleges', try:'Kipróbálás'};
const SEC_IC = {
  chip:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2.5V6M15 2.5V6M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5"/></svg>',
  pen:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/></svg>',
  list:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/></svg>',
  sync:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12a8 8 0 0 1 14-5.3L20 9"/><path d="M20 4v5h-5"/><path d="M20 12a8 8 0 0 1-14 5.3L4 15"/><path d="M4 20v-5h5"/></svg>',
  usb:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="2.5" width="10" height="7" rx="1.5"/><path d="M9 9.5V16a3 3 0 0 0 6 0V9.5M12 19v2.5"/></svg>',
  gear:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
  people:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3.2"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><circle cx="17" cy="9.5" r="2.4"/><path d="M15.5 14.2A4.5 4.5 0 0 1 21 18.5"/></svg>',
  mail:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6.5 8.5-6.5"/></svg>',
  user:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="8" r="3.6"/><path d="M5 20a7 7 0 0 1 14 0"/></svg>',
  down:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>',
  warn:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17h.01"/></svg>',
  play:'<svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13l11-6.5z"/></svg>',
  home:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11l8-6 8 6v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z"/></svg>'
};
function secH(kind, icon, title, sub, extra){
  return `<div class="sec-h k-${kind}"><span class="sec-ic">${SEC_IC[icon] || ICON[icon] || icon}</span><div class="sec-t"><span class="sec-k">${SEC_KIND[kind]}</span><h2>${title}</h2>${sub ? `<p>${sub}</p>` : ''}${extra ? `<div class="sec-a">${extra}</div>` : ''}</div></div>`;
}
function viewVoiceTest(){
  return `<h1>Hangpróba</h1><p class="lead">Hallgasd meg az ingyenes felolvasó hangokat, és válaszd ki, melyik szóljon a könyvekben. A kiválasztott hang nevét az <code>app.js</code> elején a <code>voice.piper</code> sorba írd.</p>
    <div class="card"><label class="f">Szöveg<textarea id="vtText">Kati kérdezi: Hogyan ismerkedtetek meg a nagypapával?</textarea></label>
    <div class="row">${PIPER_VOICES.map(([id, n]) => `<button class="btn ghost small" data-vt="${id}">▶ ${n}</button>`).join('')}${CONFIG.voice.provider === 'server' && !DEMO ? `<button class="btn ghost small" data-vt="server">▶ Szerveres hang (Azure)</button>` : ''}</div>
    <div id="vtOut" class="small muted" style="margin-top:12px">Az első lejátszás előtt a hang letöltődik (kb. 60 MB), utána azonnal szól.</div></div>`;
}
/* ?gyarihang – for manufacturing: the voices of the factory questions, once, for every card (gyari-sd.zip → unzip to the card's root).
   Without these the book shows the factory questions as text until the first sync adds the AI voice. */
function viewFactoryVoices(){
  const st = A.gyst || {};
  return `<h1>Gyári hangok</h1><p class="lead">A ${GY.length} gyári alapkérdés felolvasott hangja a könyvek kártyájára. Egyszer kell elkészíteni (kb. ${Math.ceil(GY.length*2/60)} perc), utána minden kártyára ugyanaz a csomag megy.</p>
    <div class="card"><ol class="steps"><li>Válaszd ki a tempót (a könyv menüjében a <b>Felolvasás</b> alapértéke: <b>Lassú</b>), és nyomd meg a gombot.</li><li>A letöltött <b>gyari-sd.zip</b> tartalmát (az <b>nm</b> mappát) másold a frissen formázott kártya gyökerébe.</li><li>A könyv az első induláskor felírja mellé a kérdéseket, és már az első naptól felolvassa őket.</li></ol>
    <div class="row" style="margin-top:12px"><label class="chipbtn ${st.slow === false ? '' : 'on'}"><input type="radio" name="gyTempo" value="slow" ${st.slow === false ? '' : 'checked'} hidden>Lassú</label><label class="chipbtn ${st.slow === false ? 'on' : ''}"><input type="radio" name="gyTempo" value="norm" ${st.slow === false ? 'checked' : ''} hidden>Normál</label></div>
    <div class="row" style="margin-top:10px">${gyServerOK() ? `<label class="chipbtn ${st.srv === false ? '' : 'on'}"><input type="radio" name="gyEng" value="server" ${st.srv === false ? '' : 'checked'} hidden>Azure-hang (jobb)</label>` : ''}<label class="chipbtn ${gyServerOK() && st.srv !== false ? '' : 'on'}"><input type="radio" name="gyEng" value="piper" ${gyServerOK() && st.srv !== false ? '' : 'checked'} hidden>Piper „${esc((PIPER_VOICES.find(v => v[0] === CONFIG.voice.piper) || ['', 'Anna'])[1])}”</label></div>
    <p class="small muted" style="margin:10px 0 0">${gyServerOK() ? 'Az Azure-hang ugyanaz, amivel az oldal a család kérdéseit felolvassa – így a gyári és a saját kérdések egyformán szólnak. Ingyenes (F0) csomaggal csak saját tesztre; eladott könyvekhez a fizetős S0-val készítsd újra.' : 'Az Azure-hanghoz előbb lépj be a családi oldalra (ugyanebben a böngészőben), aztán nyisd meg újra a ?gyarihang címet.'}</p>
    <button class="btn block" id="gyMake" style="margin-top:12px" ${st.busy ? 'disabled' : ''}>${st.busy ? '<span class="spin"></span> Készül…' : `Hangfájlok elkészítése (${GY.length})`}</button>
    <div class="bar ${st.busy ? '' : 'hide'}" style="margin-top:12px"><i id="gyBar" style="width:${st.pct || 0}%"></i></div>
    <div class="small muted" id="gyMsg" style="margin-top:10px">${esc(st.msg || ((gyServerOK() && st.srv !== false) ? 'Belépve vagy: a hangok az Azure-ral készülnek, kb. 1–2 perc.' : 'Az első hang előtt a felolvasó letöltődik (kb. 60 MB).'))}</div></div>`;
}
async function makeFactoryVoices(){
  const slow = ($('input[name=gyTempo]:checked') || {}).value !== 'norm';
  const srv = gyServerOK() && ($('input[name=gyEng]:checked') || {}).value !== 'piper';
  A.gyst = {busy:true, slow, srv, pct:0, msg: srv ? 'Az Azure-hang készül…' : 'Felolvasó betöltése…'}; render();
  const files = [], set = (pct, msg) => { A.gyst.pct = pct; A.gyst.msg = msg; const b = $('#gyBar'), m = $('#gyMsg'); if (b) b.style.width = pct+'%'; if (m) m.textContent = msg; };
  try{
    for (let i = 0; i < GY.length; i++){
      const g = GY[i]; set(Math.round(i/GY.length*100), `${i+1}/${GY.length}: ${g.text}`);
      // Azure: egységes, jobb minőség – ha hiba van, megáll (nem keverünk két hangot egy csomagban)
      const src = srv ? await store.tts(g.text, slow).catch(e => { throw new Error(`Az Azure-hang nem érhető el (${e.message}). Lépj be a családi oldalra, vagy válaszd a Piper hangot.`); })
                      : await synth(g.text, CONFIG.voice.piper, slow);
      const {wav} = await toWav16k(src);
      files.push({name:`nm/gyari/${g.id}.wav`, data:new Uint8Array(await wav.arrayBuffer())});
    }
    files.push({name:'OLVASSEL.txt', data:new TextEncoder().encode(`Nagyi meséi – gyári hangok (${srv ? 'Azure ' + 'Noémi' : 'Piper'} hang, ${slow ? 'lassú' : 'normál'} tempó, ${new Date().toLocaleDateString('hu-HU')})\r\n\r\nAz nm mappát másold a frissen (FAT32) formázott kártya gyökerébe.\r\nA könyv az első induláskor felírja mellé a ${GY.length} gyári kérdést (gyari-01 … gyari-${String(GY.length).padStart(2,'0')}), és ezeket a hangokat olvassa fel.\r\nAz nm/gyari mappa védett: a könyv gyári állapotba állításakor sem törlődik.\r\n`)});
    const blob = makeZip(files), a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'gyari-sd.zip'; a.click();
    A.gyst = {slow, srv, pct:100, msg:`Kész: gyari-sd.zip (${fmtBytes(blob.size)}). Ezt másold minden új kártyára.`};
  }catch(e){ A.gyst = {slow, srv, msg:'Hiba: '+e.message}; }
  render();
}
const gyServerOK = () => CONFIG.voice.provider === 'server' && !DEMO && !!A.fam;
function render(){
  const v = $('#view'); const logged = !!A.fam && !A.recovery;
  $('#tabs').classList.toggle('hide', !logged); $('#logoutBtn').classList.toggle('hide', !logged);
  $('#famName').textContent = logged ? A.fam.family.display_name : '';
  document.body.classList.toggle('logged', logged);
  if (A.recovery){ v.innerHTML = viewRecovery(); return; }
  if (A.voiceTest){ v.innerHTML = viewVoiceTest(); return; }
  if (A.factoryVoices){ v.innerHTML = viewFactoryVoices(); return; }
  if (!logged){ v.innerHTML = viewAuth(); return; }
  badges();
  v.innerHTML = A.tab === 'kerdesek' ? viewQuestions() : A.tab === 'mesek' ? viewStories() : A.tab === 'konyv' ? viewBook() : viewFamily();
  if (A.tab === 'konyv') pdPrepare();
  PL.mark();
}

/* ── auth ── */
function viewAuth(){
  if (A.invite){
    return `<h1>Meghívást kaptál</h1>
    <p class="lead">${A.inviteFamily ? `Csatlakozol: <b>${esc(A.inviteFamily)}</b>. Saját belépést kapsz, így látszik majd, mely kérdéseket te írtad.` : 'Ez a meghívó érvénytelen vagy lejárt. Kérj újat attól, aki küldte.'}</p>
    ${A.inviteFamily ? `<div class="card"><div id="authMsg"></div><form id="regForm" autocomplete="on">
      <label class="f">A neved <small>így látják a többiek, és ez kerül a kérdéseid mellé („Kati kérdezi”)</small><input type="text" name="name" required maxlength="40" autocomplete="given-name" placeholder="pl. Kati"></label>
      <label class="f">E-mail-cím <small>ezzel fogsz belépni</small><input type="email" name="email" required autocomplete="email"></label>
      <label class="f">Jelszó <small>legalább 8 karakter</small><input type="password" name="password" required minlength="8" autocomplete="new-password"></label>
      ${consentBox()}
      <button class="btn block" type="submit">Csatlakozom</button></form></div>` : ''}
    <p class="small muted" style="text-align:center"><a href="#" id="dropInvite">Inkább belépek vagy saját családot hozok létre</a></p>`;
  }
  const reg = A.authTab === 'reg';
  return `<h1>${reg ? 'Családi fiók létrehozása' : 'Belépés a családi oldalra'}</h1>
  <p class="lead">${reg ? 'A fiókot egy családtag hozza létre. Utána meghívhatja a többieket, vagy megoszthatja velük a közös családi belépést.' : 'Itt írjátok a kérdéseket a nagyinak, és itt hallgatjátok meg a meséit.'}</p>
  <div class="card">
    <div class="tabs-auth"><button data-auth="login" class="${reg?'':'on'}">Belépés</button><button data-auth="reg" class="${reg?'on':''}">Regisztráció</button></div>
    <div id="authMsg"></div>
    ${reg ? `<form id="regForm" autocomplete="on">
      <label class="f">Családi felhasználónév <small>kisbetű, szám, pont, kötőjel; 3–30 karakter – ezzel a közös belépéssel is be lehet lépni</small><input type="text" name="username" required minlength="3" maxlength="30" pattern="[a-zA-Z0-9._\\-]{3,30}" autocomplete="username" autocapitalize="none" placeholder="pl. kovacs-csalad"></label>
      <label class="f">A család neve <small>ez látszik az oldalon</small><input type="text" name="display_name" required maxlength="60" placeholder="pl. A Kovács család"></label>
      <label class="f">A te neved <small>a kérdéseid mellett ez jelenik meg</small><input type="text" name="name" required maxlength="40" autocomplete="given-name" placeholder="pl. Anna"></label>
      <label class="f">E-mail-cím <small>ide küldjük a megerősítést és az elfelejtett jelszót</small><input type="email" name="email" required autocomplete="email"></label>
      <label class="f">Jelszó <small>legalább 8 karakter</small><input type="password" name="password" required minlength="8" autocomplete="new-password"></label>
      ${consentBox()}
      <button class="btn block" type="submit">Fiók létrehozása</button></form>`
    : `<form id="loginForm" autocomplete="on">
      <label class="f">E-mail vagy családi felhasználónév<input type="text" name="login" required autocomplete="username" autocapitalize="none"></label>
      <label class="f">Jelszó<input type="password" name="password" required autocomplete="current-password"></label>
      <button class="btn block" type="submit">Belépés</button>
      <p class="small" style="text-align:center;margin:14px 0 0"><a href="#" id="forgot">Elfelejtettem a jelszót</a></p></form>`}
  </div>`;
}
const consentBox = () => `<label class="f small" style="font-weight:400;display:flex;gap:10px;align-items:flex-start"><input type="checkbox" name="consent" required style="margin-top:5px"> <span>Elfogadom, hogy a kérdéseinket és a nagyi felvételeit a Nagyi meséi a családunk számára tárolja. A felvételekhez a nagyi beleegyezését kérjük. Bármikor kérhetjük az adatok törlését.</span></label>`;
function viewRecovery(){
  return `<h1>Új jelszó megadása</h1><div class="card"><div id="authMsg"></div><form id="pwForm"><label class="f">Új jelszó <small>legalább 8 karakter</small><input type="password" name="password" required minlength="8" autocomplete="new-password"></label><button class="btn block">Mentés</button></form></div>`;
}

/* ── questions ── */
function qItem(q, opts={}){
  const recs = A.recordings.filter(r => r.question_id === q.id).length;
  const acts = [];
  if (opts.order){ acts.push(`<button class="btn ghost small icon" data-move="-1" data-id="${q.id}" aria-label="Előrébb" ${opts.first?'disabled':''}>↑</button><button class="btn ghost small icon" data-move="1" data-id="${q.id}" aria-label="Hátrébb" ${opts.last?'disabled':''}>↓</button>${opts.first ? '' : `<button class="btn ghost small" data-next="${q.id}">Legyen a következő</button>`}`); }
  if (q.audio_path) acts.push(`<button class="btn ghost small" data-play-q="${q.id}">▶ ${isAi(q.audio_kind) ? 'Így hangzik' : isMsg(q) ? 'Felmondott üzenet' : 'Felmondott kérdés'}</button>`);
  if (q.status === 'draft') acts.push(`<button class="btn small" data-act="queue" data-id="${q.id}">Mehet a könyvre</button>`);
  if (q.status === 'queued' && !isHome(q)) acts.push(`<button class="btn ghost small" data-act="hold" data-id="${q.id}">Még várjon</button>`);
  if (['draft','queued','on_device'].includes(q.status)) acts.push(`<button class="btn ghost small" data-act="edit" data-id="${q.id}">Szerkesztés</button>`);
  const onSome = Object.keys(dlv(q)).length > 0;
  if (!onSome && (q.status === 'draft' || q.status === 'queued')) acts.push(`<button class="btn ghost small" data-act="del" data-id="${q.id}">Törlés</button>`);
  if (onSome && q.status !== 'removed') acts.push(`<button class="btn ghost small" data-act="remove" data-id="${q.id}">Levétel a ${multi() ? 'könyvekről' : 'könyvről'}</button>`);
  if (q.status === 'removed') acts.push(`<button class="btn ghost small" data-act="undo" data-id="${q.id}">Mégis maradjon</button>`);
  if (recs) acts.push(`<button class="btn small" data-goto="mesek" data-qid="${q.id}">Meghallgatom (${recs})</button>`);
  const from = q.show_from && +new Date(q.show_from) > Date.now() ? `<span>📅 ${dayOn(q.show_from)} kérdezi a könyv</span>` : '';
  const est = opts.est ? `<span class="est">🗓 várhatóan ${['vas.','hétf.','kedd','szer.','csüt.','pént.','szomb.'][opts.est.getDay()]}, ${opts.est.toLocaleDateString('hu-HU', {month:'short', day:'numeric'})}</span>` : '';
  const dirty = orderDirty(q) ? '<span>↕ az új helye a következő szinkronkor kerül a könyvre</span>' : '';
  return `<div class="q"><div class="head"><div class="txt">${esc(q.text)}</div>${isHome(q) && q.status === 'queued' ? '<span class="chip on_device">Alapkérdés</span>' : `<span class="chip ${q.status}">${isMsg(q) && q.status === 'answered' ? 'Felolvasva' : STATUS[q.status]}</span>`}</div>
    <div class="meta">${q.topic ? `<span>${TOPIC_ICON[q.topic]||''} ${esc(q.topic)}</span>` : ''}${isMsg(q) ? `<span>💌 ${q.asked_by ? esc(q.asked_by)+' üzenete' : 'Üzenet a nagyinak'}</span>` : q.asked_by ? `<span>${esc(q.asked_by)} kérdezi</span>` : ''}${q.audio_path ? (isAi(q.audio_kind) ? '<span>🔊 AI-hangon olvassa fel</span>' : `<span>🎙 saját hangon (${fmtSec(q.audio_seconds)})</span>`) : `<span>${AI_VOICE ? '🔊 a felolvasás hamarosan elkészül' : DEMO ? '🔊 élesben AI-hang olvassa fel' : 'a könyv kiírja a kijelzőre'}</span>`}${from}${est}${dirty}${q.status === 'answered' && q.answered_at ? `<span>${isMsg(q) ? 'felolvasva' : 'válasz'}: ${fmtDate(q.answered_at)}</span>` : ''}</div>
    ${multi() && q.status !== 'draft' ? `<div class="books">${targetsOf(q).map(B => { const st = q.status === 'removed' ? (dlv(q)[B] ? 'levételre vár' : 'levéve') : !dlv(q)[B] ? 'feltöltésre vár' : recsOn(q, B).some(r => r.device_id === B) ? 'válaszolt ✓' : 'a könyvön'; return `<span class="bk ${dlv(q)[B] ? 'on' : ''}">📖 ${esc(devName(B))}: ${st}</span>`; }).join('')}${Object.keys(dlv(q)).filter(B => !targetsOf(q).includes(B)).map(B => `<span class="bk">📖 ${esc(devName(B))}: levételre vár</span>`).join('')}</div>` : ''}
    <div class="acts">${acts.join('')}</div><div class="player"></div></div>`;
}
function composer(){
  const d = A.draft, e = A.editing, msg = d.kind === 'message';
  const title = e ? (msg ? 'Üzenet szerkesztése' : 'Kérdés szerkesztése') : (msg ? 'Új üzenet a nagyinak' : 'Új kérdés a nagyinak');
  const sub = e ? 'A módosítás a következő szinkronkor kerül a könyvre.' : msg ? 'A könyv felolvassa, válaszolni nem kell rá. Pl. születésnapra, névnapra, ünnepre.' : 'Írd be vagy mondd fel a kérdést, aztán „Mehet a könyvre”.';
  return `<div class="card sec s-write" id="composer">${secH('write', 'pen', title, sub, e || msg ? '' : `<button class="btn ghost small sec-x" id="bankToggle">💡 ${A.bankOpen ? 'Ötletek bezárása' : 'Ötletek'}</button>`)}
    <div class="kindsel" role="radiogroup" aria-label="Mit küldesz?"><button type="button" role="radio" aria-checked="${!msg}" class="${msg ? '' : 'on'}" data-kind="question"><b>Kérdés</b><span>a nagyi válaszol rá</span></button><button type="button" role="radio" aria-checked="${msg}" class="${msg ? 'on' : ''}" data-kind="message"><b>Üzenet a nagyinak</b><span>csak felolvassa</span></button></div>
    ${A.bankOpen && !e && !msg ? bankPanel() : ''}
    <label class="f">${msg ? 'Az üzenet <small>ahogy személyesen mondanád</small>' : 'A kérdés <small>röviden, ahogy élőben kérdeznéd</small>'}<textarea id="qText" maxlength="300" placeholder="${msg ? 'pl. Boldog születésnapot, mama! Vasárnap megyünk, hozzuk a tortát.' : 'pl. Mi volt a kedvenc játékod, amikor kicsi voltál?'}">${esc(d.text)}</textarea></label>
    <div class="grid2">
      <label class="f">${msg ? 'Kitől? <small>a könyv kiírja: „Kati üzenete”</small>' : 'Ki kérdezi? <small>a könyv kiírja</small>'}<input type="text" id="qWho" maxlength="40" value="${esc(d.who)}" placeholder="pl. Kati"></label>
      ${msg ? '' : `<label class="f">Téma <small>a mesék ez alapján rendeződnek</small><select id="qTopic"><option value="">– válassz –</option>${TOPICS.map(t => `<option ${d.topic === t ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`}
    </div>
    ${multi() ? `<label class="f">Kinek szól? <small>melyik könyv kérdezze meg</small><select id="qBooks"><option value="">Mindegyik könyvnek (${A.devices.map(x => esc(x.name)).join(', ')})</option>${A.devices.map(x => `<option value="${esc(x.id)}" ${d.books === x.id ? 'selected' : ''}>Csak: ${esc(x.name)}</option>`).join('')}</select></label>` : ''}
    <div class="recbox" id="recbox">${recUI()}</div>
    <details class="more" ${d.from ? 'open' : ''}><summary>${msg ? 'Adott napon olvassa fel? (pl. születésnap)' : 'Adott napon kérdezze? (pl. születésnap)'}</summary>
      <label class="f" style="margin-top:10px">Ezen a napon <small>Üresen hagyva a könyv a saját ritmusa szerint (pl. hetente), sorban kérdez. Dátummal a könyv pontosan azon a napon, a szokásos időpontjában teszi fel – a sor elé véve. A kérdésnek addig fel kell kerülnie a könyvre (szinkron).</small><input type="date" id="qFrom" value="${esc(d.from)}" min="${new Date().toISOString().slice(0,10)}"></label></details>
    <div class="row" style="margin-top:14px"><button class="btn" id="saveQ">${e ? 'Mentés' : 'Mehet a könyvre'}</button>${e ? '<button class="btn ghost" id="cancelEdit">Mégse</button>' : '<button class="btn ghost" id="saveDraft">Mentés piszkozatként</button>'}</div>
    ${e && e.status !== 'draft' && e.status !== 'queued' ? '<p class="small muted" style="margin:10px 0 0">A módosított kérdés a következő szinkronkor felülírja a könyvön lévőt.</p>' : ''}
  </div>`;
}
function bankPanel(){
  const t = BANK.find(x => x.topic === A.bankTopic) || BANK[0]; if (!t) return '';
  const have = new Set(A.questions.filter(q => !isTomb(q)).map(q => norm(q.text)));
  const items = bankItems(t.topic);
  const state = q => { const g = factoryFor(q), row = g && A.questions.find(x => x.factory_id === g.id);
    if (row && !isTomb(row)) return 'alapkérdés'; return have.has(norm(q)) ? 'felvéve' : ''; };
  return `<div class="bank"><div class="chips">${BANK.map(x => `<button class="chipbtn ${x.topic === t.topic ? 'on' : ''}" data-bank-topic="${esc(x.topic)}">${x.icon} ${esc(x.topic)}</button>`).join('')}</div>
    <ul class="banklist">${items.map((q, i) => { const used = state(q); return `<li class="${used ? 'used' : ''}"><span>${esc(q)}</span>${used ? `<em>✓ ${used}</em>` : `<button class="btn small" data-bank-add="${i}">+ Felveszem</button><button class="btn ghost small" data-bank-edit="${i}" aria-label="Átírom">✎</button>`}</li>`; }).join('')}</ul>
    <p class="small muted" style="margin:8px 0 0">A „Felveszem” rögtön a feltöltendők közé teszi; a ✎-vel előbb átírhatod a saját szavaidra. A „✓ alapkérdés” már rajta van a könyvön a gyári kérdések között.</p></div>`;
}
function recUI(){
  const d = A.draft;
  if (REC.active) return `<div class="row"><span class="dot"></span><b>Felvétel…</b><span class="t" id="recT">0:00</span><span class="muted small">/ ${fmtSec(CONFIG.maxQuestionSeconds)}</span></div><button class="btn rec" id="recStop">■ Leállítás</button>`;
  if (d.audio) return `<div class="small"><b>Felmondott kérdés</b> · ${fmtSec(d.seconds)} – a könyv ezt játssza le a nagyinak.</div><audio controls src="${d.audioUrl}"></audio><div class="row"><button class="btn ghost small" id="recStart">Újra felmondom</button><button class="btn ghost small" id="recDel">Hang törlése</button></div>`;
  return `<div class="row" style="justify-content:space-between"><div class="small" style="flex:1;min-width:200px"><b>Felmondod a saját hangodon?</b><br><span class="muted">Nem kötelező. Ha felmondod, a nagyi a te hangodon hallja a kérdést${AI_VOICE || DEMO ? ', különben egy barátságos AI-hang olvassa fel' : ''}.</span></div><button class="btn rec small" id="recStart">● Felmondom</button></div>`;
}
/* when the book will probably ask (from the book's settings: frequency, day, time) – a guide, the answers and reminders can shift it */
function estimateDates(U){
  const d = A.devices[0], st = (d && d.settings) || {freq:'Hetente', day:'Vasárnap', time:'10:00', mode:'Kérdező'}, m = new Map();
  if (st.mode === 'Mesedoboz') return m;
  const DAYS = ['Vasárnap','Hétfő','Kedd','Szerda','Csütörtök','Péntek','Szombat'], [hh, mm] = String(st.time || '10:00').split(':').map(Number);
  const step = st.freq === 'Naponta' ? 1 : st.freq === 'Kéthetente' ? 14 : 7, wd = DAYS.indexOf(st.day), now = new Date();
  const c = new Date(now); c.setHours(hh || 10, mm || 0, 0, 0);
  if (step === 1){ if (c <= now) c.setDate(c.getDate() + 1); } else while (c.getDay() !== (wd < 0 ? 0 : wd) || c <= now) c.setDate(c.getDate() + 1);
  for (const q of U){ if (m.size >= 8) break; if (q.show_from && +new Date(q.show_from) > Date.now()) continue; m.set(q.id, new Date(c)); c.setDate(c.getDate() + step); }
  return m;
}
function viewQuestions(){
  const all = s => A.questions.filter(q => q.status === s && !isTomb(q));
  const U = upcoming(), onBookQ = q => Object.keys(dlv(q)).length > 0 || (isHome(q) && !A.devices.length);
  const waiting = U.filter(q => !onBookQ(q) && !isHome(q));
  const pend = waiting.length + all('removed').length + U.filter(orderDirty).length;
  const est = estimateDates(U), show = A.showAllQ ? U : U.slice(0, 8);
  const grp = (list, title, cls) => list.length ? `<section class="qgroup ${cls || ''}"><div class="group">${title} <span>${list.length}</span></div>${list.map(q => qItem(q, {})).join('')}</section>` : '';
  const next = U.length ? `<section class="qgroup g-next"><div class="group">Így kérdez a könyv – ebben a sorrendben <span>${U.length}</span></div>
      <p class="small muted" style="margin:0 4px 12px">Fentről lefelé haladva kérdez${A.devices.length ? ' (a könyv beállításai szerint' + (A.devices[0].settings ? ': ' + esc(String(A.devices[0].settings.freq || '').toLowerCase()) + ', ' + esc(String(A.devices[0].settings.day || '').toLowerCase()) + ' ' + esc(A.devices[0].settings.time || '') : '') + ')' : ''}. Az újonnan hozzáadott vagy felmondott kérdés mindig az első helyre kerül, a többi eggyel lejjebb csúszik. A ↑ ↓ gombokkal és a „Legyen a következő”-vel bármelyiket – a gyári alapkérdéseket is – áthelyezheted; az új sorrend a következő szinkronkor kerül a könyvre. A dátumok tájékoztató jellegűek: ha a nagyi kihagy egy kérdést, az a sor végére kerül.</p>
      ${show.map((q, i) => qItem(q, {order:true, first:i === 0, last:i === U.length - 1, est:est.get(q.id)})).join('')}
      ${U.length > 8 ? `<button class="btn ghost small" id="qShowAll" style="margin:2px 0 12px">${A.showAllQ ? 'Csak az első 8' : `Mind a ${U.length} mutatása`}</button>` : ''}</section>` : '';
  return `<h1>Kérdések</h1><p class="lead">Írjátok meg, mire kíváncsiak vagytok. A könyv egyenként felolvassa őket a nagyinak.</p>
    <div class="sum"><div><b>${U.filter(onBookQ).length}</b><span>a könyvön, válaszra vár</span></div><div><b>${waiting.length}</b><span>feltöltésre vár</span></div><div><b>${all('answered').length}</b><span>megválaszolva</span></div></div>
    ${pend ? `<div class="banner"><p><b>${pend} változás</b> vár a könyvre. Csatlakoztasd a könyvet, és szinkronizálj.</p><button class="btn small" data-goto="konyv">A könyv</button></div>` : ''}
    ${composer()}
    ${A.questions.length ? `<div class="part-h"><h2>Kérdéseitek</h2><p>Itt látod, mi van a könyvön és milyen sorrendben kérdez, mi vár feltöltésre, és mire válaszolt a nagyi.</p></div>` + next + grp(all('removed'),'Levételre vár', 'g-removed') + grp(all('answered'),'Megválaszolva', 'g-done') + grp(all('draft'),'Piszkozatok – még nem mennek a könyvre', 'g-draft')
        + `<div class="card" style="margin-top:18px"><b>Újrakezdés az alapkérdésekkel</b><p class="small muted" style="margin:6px 0 10px">Minden saját és módosított kérdés törlődik (a megválaszoltak és a mesék megmaradnak), az ${GY.length} gyári alapkérdés pedig visszakerül eredeti szövegével és sorrendjével. A könyvre a következő szinkronkor kerül át.</p><button class="btn ghost small danger-btn" id="qFactoryReset">Visszaállítás az alapkérdésekre</button></div>`
      : `<div class="empty">${ICON.bubble}<p>Még nincs kérdés. Írjátok meg az elsőt, vagy válasszatok a <b>💡 Kérdésötletek</b> közül!</p></div>`}`;
}

/* ── stories ── */
const VIEWS_ALL = [['tema','Témák'], ['konyv','Könyvenként'], ['kerdes','Kérdések'], ['ki','Ki kérdezte'], ['kedvenc','Kedvencek'], ['ido','Időrend']];
function storyGroups(){
  const q = norm(A.mSearch); let list = A.recordings;
  if (q) list = list.filter(r => norm(r.question_text).includes(q) || norm(r.transcript).includes(q) || norm(r.asked_by).includes(q));
  const group = (keyFn, order) => { const m = new Map(); for (const r of list){ const k = keyFn(r); if (!m.has(k)) m.set(k, []); m.get(k).push(r); } let g = [...m.entries()]; if (order) g.sort(order); return g; };
  const byTime = (a,b) => (a.recorded_at||'') < (b.recorded_at||'') ? -1 : 1;
  switch (A.mView){
    case 'tema': return group(r => r.topic || 'Egyéb', (a,b) => TOPICS.indexOf(a[0]) - TOPICS.indexOf(b[0])).map(([k,v]) => ({title:`${TOPIC_ICON[k]||''} ${k}`, items:v.sort(byTime)}));
    case 'kerdes': return group(r => r.question_text || 'Mese', (a,b) => byTime(a[1][0], b[1][0])).map(([k,v]) => ({title:k, items:v.sort(byTime), q:true}));
    case 'konyv': return group(r => r.device_id || '', (a,b) => devName(a[0]).localeCompare(devName(b[0]), 'hu')).map(([k,v]) => ({title:`📖 ${devName(k)}`, items:v.sort(byTime)}));
    case 'ki': return group(r => r.asked_by || 'Ismeretlen', (a,b) => a[0].localeCompare(b[0], 'hu')).map(([k,v]) => ({title:`${k} kérdései`, items:v.sort(byTime)}));
    case 'kedvenc': { const f = list.filter(r => r.favorite); return f.length ? [{title:'❤️ Kedvencek', items:f.sort(byTime)}] : []; }
    default: return group(r => (r.recorded_at||'').slice(0,7), (a,b) => a[0] < b[0] ? 1 : -1).map(([k,v]) => ({title: k ? new Date(k+'-01').toLocaleDateString('hu-HU', {year:'numeric', month:'long'}) : 'Ismeretlen dátum', items:v.sort((a,b) => -byTime(a,b))}));
  }
}
function storyCard(r, inQuestion){
  const tx = A.openTx[r.id];
  return `<div class="q story" data-rid="${r.id}">
    <div class="head">${inQuestion ? `<div class="txt small-title">${fmtDate(r.recorded_at)}</div>` : `<div class="txt">${esc(r.question_text || 'Mese')}</div>`}<button class="fav ${r.favorite ? 'on' : ''}" data-fav="${r.id}" aria-label="Kedvenc">${ICON.heart}</button></div>
    <div class="meta">${inQuestion ? '' : `<span>${fmtDate(r.recorded_at)}</span>`}<span>${fmtSec(r.seconds)}</span>${r.asked_by && A.mView !== 'ki' ? `<span>${esc(r.asked_by)} kérdezte</span>` : ''}${r.topic && A.mView !== 'tema' ? `<span>${TOPIC_ICON[r.topic]||''} ${esc(r.topic)}</span>` : ''}${r.transcript ? '<span>📝 van szöveg</span>' : ''}${multi() && A.mView !== 'konyv' && r.device_id ? `<span>📖 ${esc(devName(r.device_id))}</span>` : ''}</div>
    <div class="acts"><button class="btn small play-btn" data-play-r="${r.id}">▶ Meghallgatom</button><button class="btn ghost small" data-tx="${r.id}">${r.transcript ? (tx ? 'Szöveg elrejtése' : 'Szöveg') : (CONFIG.transcribe ? 'Szöveg készítése' : (tx === 'edit' ? 'Szöveg írása…' : 'Szöveg írása'))}</button><button class="btn ghost small" data-share-r="${r.id}">Megosztás</button><button class="btn ghost small" data-dl-r="${r.id}">Letöltés</button></div>
    ${tx === 'edit' || (tx && r.transcript) ? `<div class="tx">${tx === 'edit' ? `<textarea id="txEdit-${r.id}" placeholder="Írd le, amit a nagyi mesélt – a saját szavaival, ahogy a felvételen hallod. Ez kerül az emlékkönyvbe.">${esc(r.transcript || '')}</textarea><div class="row" style="margin-top:8px"><button class="btn small" data-tx-save="${r.id}">Mentés</button><button class="btn ghost small" data-tx-cancel="${r.id}">Mégse</button></div>` : `<p>${esc(r.transcript).replace(/\n/g,'<br>')}</p><button class="btn ghost small" data-tx-edit="${r.id}">Javítás</button>`}</div>` : ''}
  </div>`;
}
function viewStories(){
  if (!A.recordings.length) return `<h1>Mesék</h1><p class="lead">Itt lesznek a nagyi válaszai.</p><div class="empty">${ICON.mic}<p>Még nincs mese. Amikor a nagyi válaszol egy kérdésre, a következő szinkronkor ide kerül a felvétel.</p></div>`;
  const total = A.recordings.reduce((a,r) => a + (r.seconds||0), 0), topics = new Set(A.recordings.map(r => r.topic || 'Egyéb')).size;
  const groups = storyGroups();
  return `<h1>Mesék</h1><p class="lead">${A.recordings.length} mese · ${fmtDur(total)} · ${topics} témában</p>
    <div class="toolbar"><input type="search" id="mSearch" placeholder="Keresés a kérdésekben és a szövegekben…" value="${esc(A.mSearch)}">
      <div class="chips">${VIEWS_ALL.filter(([k]) => k !== 'konyv' || multi()).map(([k,l]) => `<button class="chipbtn ${A.mView === k ? 'on' : ''}" data-mview="${k}">${l}</button>`).join('')}</div>
      <div class="row"><button class="btn ghost small" id="zipAll">⬇ Összes letöltése</button><button class="btn ghost small" id="memoir">📖 Emlékkönyv</button></div></div>
    ${groups.length ? groups.map((g, gi) => `<section class="sgroup"><div class="ghead"><div><h2>${esc(g.title)}</h2><span class="small muted">${g.items.length} mese · ${fmtDur(g.items.reduce((a,r) => a+(r.seconds||0),0))}</span></div>${g.items.length > 1 ? `<button class="btn ghost small" data-play-group="${gi}">▶ Mind</button>` : ''}</div>
      ${g.items.map(r => storyCard(r, g.q)).join('')}</section>`).join('')
      : `<div class="empty"><p>${A.mView === 'kedvenc' && !A.mSearch ? 'Még nincs kedvenc. A ♥ jellel jelölhetsz meg egy mesét.' : 'Nincs találat.'}</p></div>`}`;
}

/* ── book ── */
const spaceText = (free, total) => { const h = free/32000/3600; return `${fmtBytes(free)} szabad a ${fmtBytes(total)}-ból – kb. ${h >= 10 ? Math.floor(h) : h.toFixed(1).replace('.',',')} óra felvétel fér még rá`; };
function viewBook(){
  const sup = SerialLink.supported(), iOS = isIOS(), dev = A.book ? (A.devices.find(d => d.id === A.bookInfo.id) || A.devices[0]) : A.devices[0];
  let html = `<h1>A könyv</h1><p class="lead">A kérdések ${sup ? 'USB-kábelen' : 'a könyv „pendrive” módjával'} kerülnek fel a könyvre, és a nagyi meséi ugyanígy jönnek le róla.</p>`;
  if (A.book){
    const i = A.bookInfo, used = i.total - i.free, p = A.plan;
    html += `<div class="card sec s-view">${secH('view', 'book', 'A csatlakoztatott könyv', 'Azonosító, szoftver és szabad hely.')}<div class="dev"><div class="ic">${ICON.book}</div><div style="flex:1;min-width:0"><b>${esc(dev?.name || 'Nagyi könyve')}</b>${A.sim ? ' <span class="chip draft">szimulált</span>' : ''}<div class="small muted">${esc(i.id)} · szoftver ${esc(i.fw)}</div>
      <div class="bar"><i style="width:${Math.min(100, used/i.total*100).toFixed(1)}%"></i></div><div class="small muted">${spaceText(i.free, i.total)}</div></div></div></div>
    <div class="card sec s-sync">${secH('sync', 'sync', 'Szinkronizálás', 'Az új kérdések felkerülnek, a nagyi meséi lejönnek.')}
      ${p ? `<ul class="plan">
        <li><b>${p.put.length}</b> kérdés felkerül a könyvre</li>
        <li><b>${p.del.length}</b> kérdés lekerül a könyvről</li>
        <li><b>${p.pull.length}</b> új mese jön le a könyvről</li>${p.order.length ? `<li><b>${p.order.length}</b> kérdés helye változik a sorrendben</li>` : ''}
        <li><b>${p.onBook}</b> kérdés van most a könyvön</li>${p.chime ? `<li><b>1</b> családi jelzőhang ${p.chime === 'del' ? 'lekerül' : 'felkerül'}</li>` : ''}</ul>` : '<p class="muted">Kérdések összevetése…</p>'}
      <button class="btn block" id="syncBtn" ${A.syncing || !p ? 'disabled' : ''}>${A.syncing ? '<span class="spin"></span> Szinkronizálás…' : (p && (p.put.length+p.del.length+p.pull.length+p.order.length+(p.chime ? 1 : 0)) ? 'Szinkronizálás' : 'Minden naprakész – ellenőrzés újra')}</button>
      <div class="bar ${A.syncing ? '' : 'hide'}" style="margin-top:12px"><i id="syncBar" style="width:0%"></i></div>
      <div class="log" id="syncLog">${A.log.map(l => `<div>${esc(l)}</div>`).join('')}</div>
      <p class="small muted" style="margin:12px 0 0">Szinkron közben ne húzd ki a kábelt. A mesék csak akkor kapnak a könyvön „feltöltve” jelet, ha már biztonságban vannak a család tárhelyén.</p>
      <button class="btn ghost small" id="disconnect" style="margin-top:12px" ${A.syncing?'disabled':''}>Kapcsolat bontása</button></div>`;
    if (A.sim) html += `<div class="card sec s-try">${secH('try', 'play', 'Szimuláció')}<p class="small muted">Valódi könyv nélkül így próbálhatod ki, mi történik, amikor a nagyi válaszol egy kérdésre.</p><div class="row"><button class="btn ghost small" id="simAnswer">A nagyi válaszol egy kérdésre</button><button class="btn ghost small" id="simReset">Szimulált könyv ürítése</button></div></div>`;
    return html + fwCard() + bookSettings(dev) + otherBooks(dev);
  }
  html += A.devices.length ? A.devices.map(d => bookCard(d)).join('')
    : `<div class="card sec s-view">${secH('view', 'book', 'A könyvetek')}<div class="dev"><div class="ic">${ICON.book}</div><div style="flex:1;min-width:0"><b>Még nincs könyv párosítva</b><div class="small muted">Az első csatlakoztatáskor a könyv automatikusan a családotokhoz kerül. Ha több könyvetek van (pl. mamának és papának), mindegyik ugyanígy csatlakozik.</div></div></div></div>`;
  if (sup){
    html += `<div class="card sec s-sync">${secH('sync', 'usb', 'Csatlakoztatás kábellel', 'A legegyszerűbb: egy gombnyomás, és minden átmegy.')}<ol class="steps"><li>Húzd ki a könyv töltőjét, és ugyanabba az aljzatba dugd az USB-kábelt, a másik végét ebbe a ${/Android/i.test(navigator.userAgent) ? 'telefonba' : 'számítógépbe'}. Szinkron közben a ${/Android/i.test(navigator.userAgent) ? 'telefon' : 'gép'} táplálja a könyvet.</li><li>Nyomd meg a gombot, és a felugró ablakban válaszd a „Nagyi meséi” eszközt.</li><li>Az oldal megmutatja, mi kerül fel és mi jön le – utána egy gombnyomás a szinkron.</li></ol>
      <button class="btn block" id="connect" style="margin-top:14px">Könyv csatlakoztatása</button></div>`;
    html += pendriveCard();
  } else {
    html += pendriveCard();
    if (!iOS) html += `<p class="small muted">Kábeles, egygombos szinkronhoz nyisd meg az oldalt <b>Chrome</b> vagy <b>Edge</b> böngészőben számítógépen, vagy <b>Chrome</b>-mal Android telefonon.</p>`;
  }
  if (DEMO || new URLSearchParams(location.search).has('sim'))
    html += `<div class="card sec s-try">${secH('try', 'play', 'Nincs még könyved? Próbáld ki szimulálva')}<p class="small muted">A szimulált könyv ugyanúgy működik, csak a böngészőben. Két könyvet is kipróbálhatsz (pl. mama és papa): válts a másikra, és csatlakoztasd azt is.</p>
      <div class="row" style="margin-bottom:10px">${[1,2].map(n => `<button class="chipbtn ${SIM_SLOT === n ? 'on' : ''}" data-sim-slot="${n}">${n}. szimulált könyv</button>`).join('')}</div>
      <div class="row">${sup ? '<button class="btn ghost small" id="connectSim">Kábeles szinkron</button>' : ''}<button class="btn ghost small" id="simDrive">Pendrive: a könyv fájljainak kiválasztása</button><button class="btn ghost small" id="simCopy">Pendrive: csomag bemásolása</button><button class="btn ghost small" id="simAnswer">A nagyi válaszol egy kérdésre</button></div></div>`;
  return html;
}
function bookCard(d, connected){
  const st = d.settings;
  return `<div class="card sec s-set ${connected ? 'conn' : ''}">${secH('set', 'gear', esc(d.name), 'A könyv neve itt állítható. A működését a könyv családi menüjében lehet beállítani.')}<div class="dev"><div class="ic">${ICON.book}</div><div style="flex:1;min-width:0"><b>${esc(d.name)}</b>${connected ? ' <span class="chip on_device">csatlakoztatva</span>' : ''}
      <div class="small muted">${esc(d.id)} · utolsó szinkron: ${d.last_sync ? fmtDateTime(d.last_sync) : 'még nem volt'}${d.fw ? ' · szoftver '+esc(d.fw) : ''}</div>
      ${d.total_bytes ? `<div class="bar"><i style="width:${Math.min(100, (d.total_bytes-d.free_bytes)/d.total_bytes*100).toFixed(1)}%"></i></div><div class="small muted">${spaceText(d.free_bytes, d.total_bytes)} <span>(az utolsó szinkronkor)</span></div>` : ''}</div></div>
    <label class="f" style="margin:14px 0 0">A könyv neve <small>${multi() ? 'így látszik a kérdéseknél és a meséknél, pl. Mama, Papa' : 'pl. Mama könyve'}</small><div class="row" style="flex-wrap:nowrap"><input type="text" id="devName-${esc(d.id)}" maxlength="40" value="${esc(d.name)}"><button class="btn ghost small" data-dev-name="${esc(d.id)}">Mentés</button></div></label>
    <div class="subsec"><div class="sub-h"><b>A könyv beállításai</b><span class="sec-k k-view">Csak megnézhető</span></div>${settingsList(st)}</div>
    ${chimeBox(d)}
    <div class="subsec handover"><div class="sub-h"><b>A könyv átadása</b><span class="sec-k k-danger">Végleges</span></div>
      <p class="small muted" style="margin:6px 0 10px">Ha a könyvet másnak adjátok tovább: a könyv gyári állapotba kerül (minden mese, kérdés és beállítás törlődik róla, a 52 gyári kérdés visszakerül), és lekerül a családotokról. A mesék itt, a családi oldalon megmaradnak.</p>
      ${connected ? `<button class="btn ghost small danger-btn" data-handover="${esc(d.id)}">Gyári állapot és átadás</button>`
        : `<button class="btn ghost small danger-btn" data-devremove="${esc(d.id)}">Eltávolítás a családból</button><p class="small muted" style="margin:8px 0 0">A könyvön lévő adatok törléséhez csatlakoztasd a könyvet, vagy a könyv menüjében válaszd a <b>Gyári állapot</b> pontot.</p>`}</div>
  </div>`;
}
/* handing the book over: only when every story is safe on the family site */
async function handover(B){
  if (!A.book || A.bookInfo.id !== B) return toast('Előbb csatlakoztasd a könyvet.');
  await makePlan();
  if (A.plan.pull.length) return toast(`${A.plan.pull.length} mese még csak a könyvön van. Előbb szinkronizálj, hogy biztonságban legyenek, utána add át a könyvet.`, 6000);
  if (!confirm(`Gyári állapotba állítod a(z) „${devName(B)}” könyvet, és leveszed a családotokról?\n\nA könyvről minden mese, kérdés és beállítás törlődik. A mesék a családi oldalon megmaradnak.`)) return;
  try{
    const r = await A.book.cmd({cmd:'factory_reset', id:B}, 60000);
    await store.removeDevice(B);
    try{ await A.book.close(); }catch(e){}
    A.book = null; A.plan = null; await refresh(); render();
    toast(`Kész: a könyv gyári állapotban van (${r.q || 52} gyári kérdéssel), és lekerült a családotokról. Most már átadható.`, 7000);
  }catch(e){ toast(e.message, 6000); }
}
/* family chime: instead of the bell, a family member's voice says "Mama, új kérdés vár!" (book menu: Jelzőhang → Családi hang) */
function chimeBox(d){
  const id = esc(d.id), rec = CH.active && CH.dev === d.id, onBook = d.chime_crc && d.chime_sent === d.chime_crc;
  return `<div class="subsec chime"><div class="sub-h"><b>Családi jelzőhang</b><span class="sec-k k-edit">Itt állíthatod</span></div>
    <p class="small muted" style="margin:6px 0 10px">Csengő helyett egy családtag hangja szólhat, amikor új kérdés vár, pl. <i>„Mama, új kérdés vár!”</i> Legfeljebb ${CH_MAX} másodperc. Akkor szól, ha a könyv menüjében a <b>Jelzőhang</b> beállítás <b>Családi hang</b>.</p>
    ${rec ? `<div class="row"><span class="dot"></span><b>Felvétel…</b><span class="t" id="chT">0:00</span><span class="muted small">/ 0:0${CH_MAX}</span><button class="btn rec small" data-ch-stop="${id}">■ Kész</button></div>`
      : d.chime_path ? `<div class="row"><button class="btn ghost small" data-ch-play="${id}">▶ Meghallgatom (${fmtSec(d.chime_seconds)})</button><button class="btn ghost small" data-ch-rec="${id}">Újra felveszem</button><button class="btn ghost small" data-ch-del="${id}">Törlés</button></div>
        <p class="small ${onBook ? '' : 'muted'}" style="margin:8px 0 0">${onBook ? '✓ A könyvön van.' : 'A következő szinkronkor felkerül a könyvre.'}</p>`
      : `<button class="btn rec small" data-ch-rec="${id}">● Felveszem</button>${d.chime_sent ? '<p class="small muted" style="margin:8px 0 0">A következő szinkronkor lekerül a könyvről, és újra a csengő szól.</p>' : ''}`}</div>`;
}
const CH_MAX = 5, CH = {active:false};
async function chStart(dev){
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return toast('Ez a böngésző nem tud hangot felvenni.');
  if (REC.active || CH.active) return;
  try{
    const stream = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true, noiseSuppression:true, autoGainControl:true}});
    const mr = new MediaRecorder(stream), chunks = []; mr.ondataavailable = e => e.data.size && chunks.push(e.data);
    mr.onstop = async () => { stream.getTracks().forEach(t => t.stop()); clearInterval(CH.timer); CH.active = false;
      try{ const {wav, seconds} = await toWav16k(new Blob(chunks, {type:mr.mimeType})); if (seconds < 0.6) throw new Error('short');
        const path = famPath('hang', dev+'.wav'), crc = crc32(new Uint8Array(await wav.arrayBuffer()));
        await store.putAudio(path, wav); await store.updateDevice(dev, {chime_path:path, chime_seconds:seconds, chime_crc:crc});
        await refresh(); toast('Elmentve. A következő szinkronkor felkerül a könyvre.'); }
      catch(e){ toast(e.message === 'short' ? 'Túl rövid lett a felvétel.' : 'Nem sikerült menteni: '+e.message); }
      render(); };
    Object.assign(CH, {active:true, dev, mr, t0:Date.now()}); mr.start(250); render();
    CH.timer = setInterval(() => { const sec = (Date.now()-CH.t0)/1000, el = $('#chT'); if (el) el.textContent = fmtSec(sec); if (sec >= CH_MAX && mr.state !== 'inactive') mr.stop(); }, 200);
  }catch(e){ toast(e.name === 'NotAllowedError' ? 'A mikrofon használatát engedélyezni kell a böngészőben.' : 'Nem érhető el mikrofon.'); }
}
async function chDelete(dev){
  const d = A.devices.find(x => x.id === dev); if (!d || !d.chime_path) return;
  if (!confirm('Törlöd a családi jelzőhangot? Utána újra a csengő szól.')) return;
  try{ await store.removeAudio([d.chime_path]); }catch(e){}
  await store.updateDevice(dev, {chime_path:null, chime_seconds:null, chime_crc:null}); await refresh(); render();
}
async function chPlay(dev){ const d = A.devices.find(x => x.id === dev); if (!d || !d.chime_path) return; try{ const a = new Audio(URL.createObjectURL(await store.getAudio(d.chime_path))); await a.play(); }catch(e){ toast(e.message); } }
function otherBooks(dev){ return A.devices.filter(d => d.id !== (dev && dev.id)).map(d => bookCard(d)).join(''); }
const SET_LABELS = [['mode','Mód'], ['freq','Gyakoriság'], ['day','Nap'], ['time','Időpont'], ['retry','Ha nem válaszol'], ['after','Ha elfogy a kérdés'], ['chime','Jelzőhang'], ['volume','Hangerő'], ['rate','Felolvasás'], ['maxrec','Leghosszabb felvétel'], ['light','Fényjelzés'], ['quiet','Csendes idő']];
function bookSettings(dev){ return dev ? bookCard(dev, true) : ''; }
function settingsList(st){
  return `<div style="margin-top:10px">
    ${st ? `<dl class="kv">${SET_LABELS.filter(([k]) => st[k] != null && !(k === 'day' && st.freq === 'Naponta')).map(([k,l]) => `<dt>${l}</dt><dd>${esc(st[k])}</dd>`).join('')}</dl>
      <p class="small muted" style="margin:10px 0 0">Az utolsó szinkronkori állapot. Módosítani a könyv <b>családi menüjében</b> lehet: hajtsd fel a felső lapot, és nyomd meg alatta a forgatógombot. A nagyi ezt a menüt nem látja.</p>`
    : `<p class="small muted" style="margin:0">A gyakoriságot (naponta / hetente / kéthetente), az időpontot, a jelzőhangot és a hangerőt a könyv <b>családi menüjében</b> állítjátok: a felső lap alatt, a forgatógombbal. Az első szinkron után itt is látni fogod őket.</p>`}
  </div>`;
}
/* ── family ── */
function viewFamily(){
  const f = A.fam.family, owner = isOwner();
  const inviteUrl = c => `${location.origin}${location.pathname}?meghivo=${c}`;
  return `<h1>Család</h1><p class="lead">Itt hívhatjátok meg a családtagokat, és itt állíthatod a saját értesítéseidet.</p>
    <div class="card sec s-set">${secH('set', 'home', esc(f.display_name), 'A család neve és a közös belépés.')}
      ${owner ? `<label class="f">A család neve<div class="row" style="flex-wrap:nowrap"><input type="text" id="famDisplay" maxlength="60" value="${esc(f.display_name)}"><button class="btn ghost small" id="famDisplaySave">Mentés</button></div></label>` : ''}
      <p class="small muted" style="margin:0">Közös családi belépés: <b>${esc(f.username)}</b> (a fiók tulajdonosának jelszavával). Biztonságosabb, ha mindenki saját meghívót kap.</p></div>
    <div class="card sec s-view">${secH('view', 'people', `Családtagok (${A.members.length})`, 'Akik belépnek az oldalra, és írhatnak kérdést.')}
      <ul class="members">${A.members.map(m => `<li><div><b>${esc(m.name)}</b>${m.user_id === A.fam.user_id ? ' <span class="chip draft">te</span>' : ''}${m.role === 'owner' ? ' <span class="chip on_device">tulajdonos</span>' : ''}<div class="small muted">${esc(m.email)}${m.notify ? ' · kap értesítést' : ''}</div></div>${owner && m.role !== 'owner' ? `<button class="btn ghost small" data-rm-member="${m.user_id}">Eltávolítás</button>` : ''}</li>`).join('')}</ul>
    </div>
    <div class="card sec s-write">${secH('write', 'mail', 'Családtag meghívása', 'Saját belépést kap, így látszik, ki melyik kérdést írta.')}
      <p class="small muted" style="margin-top:0">Küldd el a linket annak, akit meghívsz. 14 napig érvényes, és egyszer használható.</p>
      <button class="btn small" id="newInvite">+ Új meghívó link</button>
      ${A.invites.length ? `<ul class="invites">${A.invites.map(i => `<li><code>${esc(inviteUrl(i.code))}</code><div class="row"><button class="btn small" data-share-inv="${i.code}">Küldés</button><button class="btn ghost small" data-copy-inv="${i.code}">Másolás</button><button class="btn ghost small" data-del-inv="${i.code}">Visszavonás</button><span class="small muted">lejár: ${fmtDay(i.expires_at)}</span></div></li>`).join('')}</ul>` : ''}
    </div>
    <div class="card sec s-set">${secH('set', 'user', 'Saját beállítások', 'Csak rád vonatkoznak: neved, értesítés, jelszó.')}
      <label class="f">A neved <small>a kérdéseid mellett ez jelenik meg</small><div class="row" style="flex-wrap:nowrap"><input type="text" id="myName" maxlength="40" value="${esc(A.fam.name)}"><button class="btn ghost small" id="myNameSave">Mentés</button></div></label>
      <label class="switch"><input type="checkbox" id="myNotify" ${A.fam.notify ? 'checked' : ''}><span><b>E-mail, ha új mese érkezik</b><br><span class="small muted">Amikor valaki szinkronizál, és új mese jön le a könyvről.</span></span></label>
      <form id="pwChange" style="margin-top:14px"><label class="f">Új jelszó <small>legalább 8 karakter</small><div class="row" style="flex-wrap:nowrap"><input type="password" name="password" minlength="8" required autocomplete="new-password"><button class="btn ghost small">Csere</button></div></label></form>
    </div>
    <div class="card sec s-save">${secH('save', 'down', 'Mentés és emlékkönyv')}<p class="small muted" style="margin-top:0">Az összes mese egy fájlban, témánként mappákba rendezve – jó biztonsági mentésnek is. Az emlékkönyv nyomtatható (vagy PDF-be menthető) összefoglaló a kérdésekről és a leírt mesékről.</p>
      <div class="row"><button class="btn ghost small" id="zipAll" ${A.recordings.length ? '' : 'disabled'}>⬇ Összes mese letöltése</button>${memoirButtons()}</div></div>
    <div class="card sec s-danger">${secH('danger', 'warn', 'Fiók törlése')}
      ${owner ? `<p class="small muted" style="margin-top:0">A teljes család törlése: minden kérdés, mese, hangfájl és családtag-fiók végleg megszűnik. Előtte érdemes letölteni a meséket.</p><button class="btn ghost small danger-btn" id="delFamily">A család és minden adat törlése</button>`
      : `<p class="small muted" style="margin-top:0">A saját fiókod törlése. A család kérdései és meséi megmaradnak a többieknek.</p><button class="btn ghost small danger-btn" id="delMe">Kilépek a családból, törlöm a fiókom</button>`}
    </div>`;
}

/* ═══════════════ RECORDER ═══════════════ */
const REC = { active:false };
async function recStart(){
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return toast('Ez a böngésző nem tud hangot felvenni.');
  try{
    const stream = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true, noiseSuppression:true, autoGainControl:true}});
    const mr = new MediaRecorder(stream); const chunks = []; mr.ondataavailable = e => e.data.size && chunks.push(e.data);
    mr.onstop = async () => { stream.getTracks().forEach(t => t.stop()); clearInterval(REC.timer); REC.active = false;
      try{ const {wav, seconds} = await toWav16k(new Blob(chunks, {type:mr.mimeType})); if (seconds < 0.6) throw new Error('short');
        if (A.draft.audioUrl) URL.revokeObjectURL(A.draft.audioUrl); Object.assign(A.draft, {audio:wav, seconds, audioUrl:URL.createObjectURL(wav), audioChanged:true}); }
      catch(e){ toast(e.message === 'short' ? 'Túl rövid lett a felvétel.' : 'Nem sikerült feldolgozni a felvételt.'); }
      updRec(); };
    REC.mr = mr; REC.t0 = Date.now(); REC.active = true; mr.start(250); updRec();
    REC.timer = setInterval(() => { const s = (Date.now()-REC.t0)/1000; const t = $('#recT'); if (t) t.textContent = fmtSec(s); if (s >= CONFIG.maxQuestionSeconds) recStop(); }, 250);
  }catch(e){ toast(e.name === 'NotAllowedError' ? 'A mikrofon használatát engedélyezni kell a böngészőben.' : 'Nem érhető el mikrofon.'); }
}
function recStop(){ if (REC.mr && REC.mr.state !== 'inactive') REC.mr.stop(); }
function updRec(){ const b = $('#recbox'); if (b) b.innerHTML = recUI(); }
function resetDraft(){ if (A.draft.audioUrl) URL.revokeObjectURL(A.draft.audioUrl); A.draft = {kind:'question', text:'', who:A.draft.who || A.fam?.name || '', topic:'', from:'', audio:null, seconds:0}; A.editing = null; }
/* a new question of the family (typed, recorded or picked from the bank): always FIRST in the queue,
   the others slide down by one (Csongor, 2026-12-26). Dated questions keep their own day. */
function nextSort(){
  const U = upcoming();
  if (!U.length) return 1;
  return Math.floor(Math.min(...U.map(q => q.sort || 0))) - 1;
}
const fromIso = v => v ? new Date(v+'T08:00:00').toISOString() : null;

/* typed question → friendly AI voice, stored like a recorded one (16 kHz WAV), so the book can read it aloud */
async function makeAiVoice(q, slow){
  if (!AI_VOICE) return false;
  if (slow === undefined) slow = slowFor(targetsOf(q)[0]);
  try{
    const lead = isMsg(q) ? (q.asked_by ? q.asked_by+' üzeni: ' : 'Üzenet a családtól: ') : (q.asked_by ? q.asked_by+' kérdezi: ' : '');   // „Kati kérdezi: …”
    const blob = await synth(lead + q.text, undefined, slow); if (!blob) return false;
    const {wav, seconds} = await toWav16k(blob), path = famPath('kerdesek', q.id+'.wav');
    await store.putAudio(path, wav); await store.updateQuestion(q.id, {audio_path:path, audio_seconds:seconds, audio_kind:slow ? 'ai_slow' : 'ai'});
    return true;
  }catch(e){ toast('Az AI-hang most nem készült el: '+e.message+' A könyv kiírja a kérdést, és a következő szinkronkor újra megpróbálom.', 6000); return false; }
}
async function ensureVoices(list, B){
  if (!AI_VOICE) return;
  const slow = slowFor(B);
  for (const q of list) if (!q.audio_path || (isAi(q.audio_kind) && (q.audio_kind === 'ai_slow') !== slow)) await makeAiVoice(q, slow);   // a tempó a könyvhöz igazodik
}
async function saveQuestion(status){
  const text = $('#qText').value.trim(), who = $('#qWho').value.trim(), topic = ($('#qTopic') && $('#qTopic').value) || null, from = $('#qFrom') ? $('#qFrom').value : '';
  const books = $('#qBooks') && $('#qBooks').value ? [$('#qBooks').value] : null;
  if (!text){ toast(A.draft.kind === 'message' ? 'Írd be az üzenetet.' : 'Írd be a kérdést.'); $('#qText').focus(); return; }
  if (REC.active) return toast('Előbb állítsd le a felvételt.');
  A.draft.who = who;
  const btns = document.querySelectorAll('#composer .btn'); btns.forEach(b => b.disabled = true);
  try{
    const e = A.editing;
    if (e){
      const patch = {kind:A.draft.kind || 'question', text, asked_by:who || null, topic:A.draft.kind === 'message' ? null : topic, show_from:fromIso(from)};
      if ($('#qBooks')) patch.books = books;
      let needAi = false;
      if (A.draft.audioChanged){ if (A.draft.audio){ const path = famPath('kerdesek', e.id+'.wav'); await store.putAudio(path, A.draft.audio); Object.assign(patch, {audio_path:path, audio_seconds:A.draft.seconds, audio_kind:'own'}); } else { Object.assign(patch, {audio_path:null, audio_seconds:null, audio_kind:null}); needAi = true; } }
      else if (e.audio_kind !== 'own' && (A.draft.kind !== (e.kind || 'question') || text !== e.text || (who || null) !== (e.asked_by || null) || !e.audio_path)) needAi = true;          // AI voice follows the edited text
      // the edited question goes onto its books again (q_put overwrites); books it is no longer for keep their mark, so it is taken off them
      const newT = targetsOf({...e, ...patch}), contentChanged = patch.kind !== (e.kind || 'question') || text !== e.text || (who || null) !== (e.asked_by || null) || fromIso(from) !== e.show_from || A.draft.audioChanged || needAi;
      const keep = Object.fromEntries(Object.entries(dlv(e)).filter(([B]) => !newT.includes(B) || !contentChanged));
      patch.delivered = keep;
      if (e.status === 'on_device' || e.status === 'answered' || e.status === 'queued') patch.status = 'queued';
      const row = await store.updateQuestion(e.id, patch);
      if (needAi && AI_VOICE){ toast('Felolvasás készül…'); await makeAiVoice({...e, ...patch, ...(row || {})}); }
      toast(patch.kind === 'message' ? 'Üzenet frissítve.' : 'Kérdés frissítve.');
    } else {
      const kind = A.draft.kind || 'question';
      const row = await store.addQuestion({kind, text, asked_by:who || null, topic:kind === 'message' ? null : topic, status, sort:nextSort(), show_from:fromIso(from), books});
      if (A.draft.audio){ const path = famPath('kerdesek', row.id+'.wav'); await store.putAudio(path, A.draft.audio); await store.updateQuestion(row.id, {audio_path:path, audio_seconds:A.draft.seconds, audio_kind:'own'}); }
      else if (AI_VOICE){ toast('Felolvasás készül…'); await makeAiVoice(row); }
      toast(status === 'draft' ? 'Piszkozat elmentve.' : (kind === 'message' ? 'Üzenet elmentve.' : 'Kérdés elmentve.') + ' A következő szinkronkor felkerül a könyvre.');
    }
    resetDraft(); await refresh(); await syncStatuses(); render();
  }catch(err){ toast(err.message); btns.forEach(b => b.disabled = false); }
}

/* ═══════════════ PLAYER (one audio element, playlist) ═══════════════ */
const PL = {
  el:null, list:[], i:0, urls:{},
  async url(r){ if (!this.urls[r.id]) this.urls[r.id] = URL.createObjectURL(await store.getAudio(r.path)); return this.urls[r.id]; },
  async play(list, i=0){ this.list = list; this.i = i; await this.load(); },
  async load(){
    const r = this.list[this.i]; if (!r) return this.close();
    const bar = $('#player'); bar.classList.remove('hide'); document.body.classList.add('playing');
    $('#plTitle').textContent = r.question_text || 'Mese'; $('#plSub').textContent = `${fmtDate(r.recorded_at)}${this.list.length > 1 ? ` · ${this.i+1}/${this.list.length}` : ''}`;
    $('#plNext').classList.toggle('hide', this.i >= this.list.length-1);
    try{ this.el.src = await this.url(r); await this.el.play(); }catch(e){ if (e.name !== 'AbortError') toast(e.message || 'Nem sikerült lejátszani.'); }
    this.mark();
  },
  next(){ if (this.i < this.list.length-1){ this.i++; this.load(); } else this.mark(); },
  toggle(){ if (this.el.paused) this.el.play(); else this.el.pause(); },
  close(){ this.el.pause(); this.list = []; $('#player').classList.add('hide'); document.body.classList.remove('playing'); this.mark(); },
  mark(){ const cur = this.list[this.i]; document.querySelectorAll('.story').forEach(c => c.classList.toggle('now', !!cur && c.dataset.rid === cur.id));
    const b = $('#plPlay'); if (b) b.innerHTML = this.el && !this.el.paused ? ICON.pause : ICON.play; }
};

/* ═══════════════ SYNC: cable ═══════════════ */
function log(msg){ A.log.push(msg); const l = $('#syncLog'); if (l){ l.insertAdjacentHTML('beforeend', `<div>${esc(msg)}</div>`); l.scrollTop = 1e9; } }
function bar(p){ const b = $('#syncBar'); if (b) b.style.width = (p*100).toFixed(0)+'%'; }

/* stories are compressed before they go to the cloud: 16 kHz mono WAV → MP3 (about 8× smaller, plays everywhere).
   The encoder (lamejs, LGPL) runs in a worker so the page stays responsive; the book keeps the original WAV. */
const LAME_URL = 'https://cdn.jsdelivr.net/npm/lamejs@1.2.1/lame.min.js';
let mp3Worker = null, mp3Seq = 0; const mp3Wait = {};
function toMp3(wavBlob){
  if (!mp3Worker){
    const src = `importScripts(${JSON.stringify(LAME_URL)});
      onmessage = e => { const {id, buf, kbps} = e.data;
        try{ const v = new DataView(buf); let o = 12, rate = 16000, ch = 1, bits = 16, data = null;
          while (o + 8 <= v.byteLength){ const tag = String.fromCharCode(v.getUint8(o),v.getUint8(o+1),v.getUint8(o+2),v.getUint8(o+3)), len = v.getUint32(o+4, true);
            if (tag === 'fmt '){ ch = v.getUint16(o+10, true); rate = v.getUint32(o+12, true); bits = v.getUint16(o+22, true); }
            if (tag === 'data'){ data = [o+8, Math.min(len, v.byteLength-o-8)]; break; }
            o += 8 + len + (len & 1); }
          if (!data || bits !== 16) throw new Error('nem 16 bites WAV');
          const n = Math.floor(data[1] / 2 / ch), pcm = new Int16Array(n);
          for (let i=0;i<n;i++){ let s = 0; for (let c=0;c<ch;c++) s += v.getInt16(data[0] + (i*ch+c)*2, true); pcm[i] = s / ch; }
          const enc = new lamejs.Mp3Encoder(1, rate, kbps), out = [];
          for (let i=0;i<n;i+=1152){ const b = enc.encodeBuffer(pcm.subarray(i, i+1152)); if (b.length) out.push(new Uint8Array(b)); }
          const end = enc.flush(); if (end.length) out.push(new Uint8Array(end));
          postMessage({id, parts:out}); }
        catch(err){ postMessage({id, err:err.message}); } };`;
    mp3Worker = new Worker(URL.createObjectURL(new Blob([src], {type:'text/javascript'})));
    mp3Worker.onmessage = e => { const w = mp3Wait[e.data.id]; delete mp3Wait[e.data.id]; if (w) e.data.err ? w.rej(new Error(e.data.err)) : w.res(new Blob(e.data.parts, {type:'audio/mpeg'})); };
    mp3Worker.onerror = e => { e.preventDefault(); for (const k of Object.keys(mp3Wait)){ mp3Wait[k].rej(new Error('A tömörítő nem töltődött be.')); delete mp3Wait[k]; } mp3Worker = null; };
  }
  return wavBlob.arrayBuffer().then(buf => new Promise((res, rej) => { const id = ++mp3Seq; mp3Wait[id] = {res, rej}; mp3Worker.postMessage({id, buf, kbps:CONFIG.mp3kbps || 32}, [buf]); }));
}
const extOf = p => (/\.mp3$/i.test(p || '') ? 'mp3' : 'wav');
async function saveRecording(r, blob, deviceId){
  const q = byBid(r.q), when = new Date((r.ts || Date.now()/1000)*1000).toISOString();
  const seconds = r.sec || wavSeconds(new Uint8Array(await blob.slice(0,44).arrayBuffer()));
  const sub = A.devices.length > 1 || (deviceId && A.recordings.some(x => x.device_file === r.file && x.device_id !== deviceId)) ? deviceId + '-' : '';   // same file name on two books
  let up = blob, path = famPath('mesek', sub + r.file);
  if (CONFIG.compress){ try{ up = await toMp3(blob); path = famPath('mesek', sub + r.file.replace(/\.wav$/i, '') + '.mp3'); }catch(e){ console.warn('Tömörítés nem sikerült, WAV-ként megy fel:', e.message); up = blob; } }
  await store.putAudio(path, up);
  const id = await store.addRecording({question_id:q ? q.id : null, question_text:q ? q.text : null, topic:q ? q.topic : null, asked_by:q ? q.asked_by : null, device_file:r.file, device_id:deviceId || '', path,
    seconds, bytes:up.size, recorded_at:when});
  if (q && !q.answered_at) await store.updateQuestion(q.id, {answered_at:when});
  return {q, id};
}
async function notifyFamily(ids){
  ids = ids.filter(Boolean); if (!ids.length) return;
  try{ const r = await store.notifyNew(ids); if (r && r.sent) toast(`${r.demo ? '(Demó) ' : ''}Értesítés ment ${r.sent} családtagnak az új mesékről.`); }
  catch(e){ console.warn('Értesítés nem ment ki:', e.message); }
}
/* ── program update (docs: firmware/FIRMWARE.md „Programfrissítés”) ──
   firmware/latest.json: {version, file, size, crc, date, notes[]}; the .uf2 is checked by the book again (CRC, family, own marker, version) */
const cmpVer = (a, b) => { const x = String(a).split('.').map(n => parseInt(n) || 0), y = String(b).split('.').map(n => parseInt(n) || 0); for (let i=0;i<3;i++){ if ((x[i]||0) !== (y[i]||0)) return (x[i]||0) < (y[i]||0) ? -1 : 1; } return 0; };
const FW = {latest:null, loaded:false, st:null};
async function fwLoad(){
  if (FW.loaded) return FW.latest; FW.loaded = true;
  try{ const r = await fetch('firmware/latest.json', {cache:'no-cache'}); if (r.ok) FW.latest = await r.json(); }catch(e){}
  return FW.latest;
}
const fwNewer = fw => !!(FW.latest && fw && cmpVer(FW.latest.version, String(fw).replace(/-.*$/, '')) > 0);
function fwCard(){
  const L = FW.latest, i = A.bookInfo; if (!L || !i) return '';
  const cur = String(i.fw || ''), newer = fwNewer(cur), st = FW.st, busy = st && st.busy;
  const noSlot = !A.sim && i.fw_slot === 0;
  let body;
  if (st && st.done) body = `<p class="ok-line">✓ Kész! A könyvön most a <b>${esc(st.done)}</b> program fut.</p>`;
  else if (newer && noSlot) body = `<p class="small muted">Új program érhető el (${esc(L.version)}), de ehhez a könyvhöz egyszer a gyári telepítés kell (BOOT gomb + a <b>pt.uf2</b> és a <b>nagyi_mesei.uf2</b> fájl). Utána már innen, egy gombnyomással frissíthető.</p>`;
  else if (newer) body = `
      ${L.notes && L.notes.length ? `<ul class="fwnotes">${L.notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul>` : ''}
      <button class="btn block" id="fwBtn" ${busy || A.syncing ? 'disabled' : ''}>${busy ? '<span class="spin"></span> Frissítés…' : `Frissítés telepítése (${esc(L.version)})`}</button>
      <div class="bar ${busy ? '' : 'hide'}" style="margin-top:12px"><i id="fwBar" style="width:${busy ? st.pct : 0}%"></i></div>
      <p class="small muted" id="fwMsg" style="margin:10px 0 0">${busy ? esc(st.msg) : 'Kb. egy perc. Közben ne húzd ki a kábelt. Ha bármi közbejön, a könyv a régi programmal indul újra, a mesék és a kérdések megmaradnak.'}</p>`;
  else body = `<p class="small muted" style="margin:0">✓ A könyvön a legújabb program fut.</p>`;
  if (st && st.err) body += `<p class="small" style="color:var(--red);margin:10px 0 0">${esc(st.err)}</p>`;
  return `<div class="card sec s-set">${secH('set', 'chip', 'A könyv programja', `A könyvön: ${esc(cur)} · legújabb: ${esc(L.version)}${L.date ? ' ('+esc(fmtDate(L.date))+')' : ''}`)}${body}</div>`;
}
function fwSet(pct, msg){ FW.st = {...FW.st, busy:true, pct, msg}; const b = $('#fwBar'), m = $('#fwMsg'); if (b) b.style.width = pct+'%'; if (m) m.textContent = msg; }
async function fwUpdate(){
  const L = FW.latest, b = A.book; if (!L || !b || A.syncing) return;
  if (!confirm(`Frissíted a könyv programját (${A.bookInfo.fw} → ${L.version})?\n\nKb. egy perc. Közben ne húzd ki a kábelt, és ne csukd be a könyvet.`)) return;
  A.syncing = true; FW.st = {busy:true, pct:0, msg:'Letöltés…'}; render();
  const B = A.bookInfo.id;
  try{
    const u8 = new Uint8Array(await (await fetch('firmware/'+L.file, {cache:'no-cache'})).arrayBuffer());
    if (u8.length !== L.size || crc32(u8) !== L.crc) throw new Error('A letöltött frissítés sérült. Töltsd újra az oldalt, és próbáld újra.');
    await b.cmd({cmd:'fw_put', size:u8.length, crc:L.crc, version:L.version});
    const N = Math.ceil(u8.length/3072);
    for (let k=0;k<N;k++){ await b.cmd({cmd:'fw_chunk', seq:k, data:b64(u8.subarray(k*3072, (k+1)*3072))}); if (k % 4 === 0) fwSet(Math.round(k/N*75), `Átvitel a könyvre… ${Math.round(k/N*100)}%`); }
    fwSet(78, 'A könyv ellenőrzi a programot…'); await b.cmd({cmd:'fw_commit'}, 30000);
    fwSet(82, 'A könyv beírja az új programot… (a kijelzőn is látszik)');
    b.onLost = null;                                   // the restart is expected
    await b.cmd({cmd:'fw_apply'}, 90000);
    fwSet(92, 'A könyv újraindul…');
    try{ await b.close(); }catch(e){} A.book = null; A.plan = null;
    let back = null;
    if (A.sim){ await sleep(1200); const l = window.sim(); await l.open(); back = {link:l, hello:await l.cmd({cmd:'hello'})}; }
    else for (let t0 = Date.now(); !back && Date.now() - t0 < 45000; ){ await sleep(2500); back = await SerialLink.reopen(); }
    if (!back){ FW.st = {err:'A könyv újraindult. Nyomd meg a „Könyv csatlakoztatása” gombot, és nézd meg, melyik program fut rajta.'}; return; }
    const {link, hello} = back;
    A.book = link; A.bookInfo = hello; link.onLost = () => { A.book = null; A.plan = null; toast('A könyv lecsatlakozott.'); render(); };
    await store.bindDevice({id:hello.id, fw:hello.fw, free_bytes:hello.free, total_bytes:hello.total, settings:hello.settings || null});
    await link.cmd({cmd:'time', unix:Math.floor(Date.now()/1000)});
    if (cmpVer(hello.fw, L.version) >= 0) FW.st = {done:hello.fw};
    else FW.st = {err:`A könyv a korábbi programmal (${hello.fw}) indult újra, a frissítés nem állt be. A mesék és a kérdések megvannak. Próbáld újra, és ha megint így lesz, írj nekünk.`};
    await refresh(); await makePlan();
  }catch(e){ FW.st = {err:e.message}; }
  finally{ A.syncing = false; render(); }
}

async function connect(sim){
  A.log = []; const link = sim ? window.sim() : new SerialLink();
  try{
    await link.open();
    const hello = await link.cmd({cmd:'hello'});
    if (hello.family && hello.family !== A.fam.family_id) throw new Error(bookErr('other_family'));
    const dev = await store.bindDevice({id:hello.id, fw:hello.fw, free_bytes:hello.free, total_bytes:hello.total, settings:hello.settings || null}, {claimable:!hello.family});
    try{ await link.cmd({cmd:'family', id:A.fam.family_id}); }catch(e){ if (/másik családhoz/.test(e.message)) throw e; }   // régebbi könyvprogram: nincs ilyen parancs
    await link.cmd({cmd:'time', unix:Math.floor(Date.now()/1000)});
    if (dev && dev.isNew && A.devices.length) toast('Új könyv csatlakozott! Adj neki nevet lent (pl. Papa), hogy a kérdéseknél és a meséknél meg tudjátok különböztetni.', 7000);
    A.book = link; A.sim = sim; A.bookInfo = hello; link.onLost = () => { A.book = null; A.plan = null; toast('A könyv lecsatlakozott.'); render(); };
    FW.st = null; await fwLoad();
    await refresh(); await syncStatuses(); await makePlan(); render();
  }catch(e){ try{ await link.close(); }catch(_){} if (e.name === 'NotFoundError') return; toast(e.message, 4500); }
}
/* the factory questions already on a new book are not uploaded again: they count as delivered (if the family has not changed them).
   A book without the voice yet (card prepared without the gyari-sd files) gets it from the sync, with the AI voice. */
async function adoptFactory(bookQs, B){
  let changed = false;
  for (const bq of bookQs || []){
    const g = GY_BY[bq.id]; if (!g) continue;
    let q = A.questions.find(x => x.factory_id === bq.id);
    if (!q){ q = await store.addQuestion({kind:'question', text:g.text, topic:g.topic, factory_id:g.id, status:'queued', sort:g.order}); A.questions.push(q); changed = true; }
    if (!isActive(q) || q.status === 'answered' || dlv(q)[B] || !targetsOf(q).includes(B) || !isPristine(q)) continue;
    if (!bq.audio && AI_VOICE) continue;
    await setDelivered(q, B, true); if (bq.order !== undefined) await store.updateQuestion(q.id, {book_order:bq.order}); changed = true;
  }
  if (changed){ await refresh(); await syncStatuses(); }
}
/* questions on the book whose place in the order the family changed (the book reports its orders: firmware 0.8.0 or newer) */
function orderDiffs(bookQs, B){
  const out = [];
  for (const bq of bookQs || []){
    if (bq.order === undefined || bq.answered) continue;
    const q = byBid(bq.id); if (!q || !isActive(q) || !dlv(q)[B] || needsPut(q, B)) continue;
    if (bq.order !== ordOf(q)) out.push({id:bq.id, order:ordOf(q)});
  }
  return out;
}
async function makePlan(){
  const list = await A.book.cmd({cmd:'list'}), B = A.bookInfo.id;
  await markReadMessages(list.questions);
  await adoptFactory(list.questions, B);
  const onBook = new Set(list.questions.map(q => q.id)), known = new Set(A.questions.filter(isActive).map(bid));
  const haveRec = new Set(A.recordings.map(r => (r.device_id || '') + '|' + r.device_file));
  A.plan = {
    book: B,
    put: A.questions.filter(q => needsPut(q, B)),
    del: [...new Set([...A.questions.filter(q => needsDel(q, B) && onBook.has(bid(q))).map(bid), ...list.questions.filter(q => !known.has(q.id)).map(q => q.id),
          ...list.questions.filter(bq => { const q = byBid(bq.id); return q && q.status === 'answered' && !bq.answered; }).map(bq => bq.id)])],   // már megválaszolt (pl. gyári visszaállítás után újra felkerült)
    drop: A.questions.filter(q => needsDel(q, B) && !onBook.has(bid(q))),
    lost: A.questions.filter(q => isActive(q) && dlv(q)[B] && !onBook.has(bid(q))),
    pull: list.recordings.filter(r => !r.synced || !(haveRec.has(B + '|' + r.file) || haveRec.has('|' + r.file))),
    chime: (() => { const d = A.devices.find(x => x.id === B), have = A.bookInfo.chime || ''; return d && d.chime_crc ? (d.chime_crc !== have ? 'put' : null) : (have ? 'del' : null); })(),
    order: orderDiffs(list.questions, B),
    orderSupported: list.questions.some(q => q.order !== undefined),
    onBook: list.questions.length
  };
}
async function runSync(){
  const b = A.book; A.syncing = true; A.log = []; render();
  const newIds = [];
  try{
    const B = A.plan.book;
    if (A.plan.lost.length){ for (const q of A.plan.lost) await setDelivered(q, B, false); await refresh(); await makePlan(); }
    const p = A.plan, steps = p.del.length + p.put.length + p.pull.length + (p.chime ? 1 : 0) + (p.order.length ? 1 : 0) + 1; let done = 0; const step = () => bar(++done/steps);
    for (const id of p.del){ await b.cmd({cmd:'q_del', id}); const q = byBid(id); if (q){ await setDelivered(q, B, false); log('Lekerült: '+q.text); } else log('Egy ismeretlen kérdés lekerült a könyvről.'); step(); }
    for (const q of p.drop) await setDelivered(q, B, false);
    await ensureVoices(p.put, B); if (AI_VOICE){ await refresh(); p.put = A.questions.filter(q => p.put.some(x => x.id === q.id)); }
    for (const q of p.put){
      let u8 = new Uint8Array(0);
      if (q.audio_path) u8 = new Uint8Array(await (await store.getAudio(q.audio_path)).arrayBuffer());
      const from = q.show_from;
      await b.cmd({cmd:'q_put', id:bid(q), kind:q.kind || 'question', text:q.text, who:q.asked_by || '', order:ordOf(q), from:from ? Math.floor(+new Date(from)/1000) : 0, audio:u8.length, crc:u8.length ? crc32(u8) : ''});
      for (let off=0, seq=0; off < u8.length; off += 3072, seq++) await b.cmd({cmd:'q_chunk', id:bid(q), seq, data:b64(u8.subarray(off, off+3072))});
      await b.cmd({cmd:'q_commit', id:bid(q)}, 20000);
      await setDelivered(q, B, true); await store.updateQuestion(q.id, {book_order:ordOf(q)});
      log('Felkerült: '+q.text+(from && +new Date(from) > Date.now() ? ` (${dayOn(from)} kérdezi)` : '')); step();
    }
    if (p.order.length){
      for (const o of p.order){ await b.cmd({cmd:'q_order', id:o.id, order:o.order}); const q = byBid(o.id); if (q) await store.updateQuestion(q.id, {book_order:o.order}); }
      log(`Sorrend frissítve (${p.order.length} kérdés).`); step();
    }
    if (p.chime === 'put'){
      const d = A.devices.find(x => x.id === B), u8 = new Uint8Array(await (await store.getAudio(d.chime_path)).arrayBuffer()), crc = crc32(u8);
      await b.cmd({cmd:'chime_put', audio:u8.length, crc});
      for (let off=0, seq=0; off < u8.length; off += 3072, seq++) await b.cmd({cmd:'chime_chunk', seq, data:b64(u8.subarray(off, off+3072))});
      await b.cmd({cmd:'chime_commit'}, 20000); await store.updateDevice(B, {chime_sent:crc});
      log('A családi jelzőhang felkerült.'); step();
    } else if (p.chime === 'del'){ await b.cmd({cmd:'chime_del'}); await store.updateDevice(B, {chime_sent:null}); log('A családi jelzőhang lekerült, újra a csengő szól.'); step(); }
    for (const r of p.pull){
      const parts = []; let off = 0, eof = false;
      while (!eof){ const res = await b.cmd({cmd:'rec_get', file:r.file, off, len:3072}); const u = unb64(res.data); parts.push(u); off += u.length; eof = res.eof || !u.length; if (r.bytes) bar((done + off/r.bytes)/steps); }
      const {q, id} = await saveRecording(r, new Blob(parts, {type:'audio/wav'}), B); newIds.push(id);
      await b.cmd({cmd:'rec_ack', file:r.file});
      log('Új mese: '+(q ? q.text : r.file)); step();
    }
    const hello = await b.cmd({cmd:'hello'}); A.bookInfo = hello;
    await store.bindDevice({id:hello.id, fw:hello.fw, free_bytes:hello.free, total_bytes:hello.total, settings:hello.settings || null, last_sync:new Date().toISOString()}); step();
    log(p.put.length + p.del.length + p.pull.length + p.order.length + (p.chime ? 1 : 0) ? 'Kész! Minden naprakész.' : 'Nem volt teendő – minden naprakész.');
    if (p.pull.length) toast(`${p.pull.length} új mese érkezett!`);
  }catch(e){ log('Hiba: '+e.message); toast(e.message, 5000); }
  A.syncing = false; await refresh(); try{ await syncStatuses(); await makePlan(); }catch(e){} render();
  notifyFamily(newIds);
}

/* ═══════════════ SYNC: pendrive (iPhone – Files app) ═══════════════ */
const lastMfKey = () => 'nm_manifest_'+A.fam.family_id;
function lastManifest(){ try{ return JSON.parse(localStorage.getItem(lastMfKey())); }catch(e){ return null; } }
async function pdImport(fileList){
  const files = [...fileList]; const mf = files.find(f => /\.json$/i.test(f.name));
  if (!mf) throw new Error('Jelöld ki a _konyv.json fájlt is – ott van a MESEK mappában a mesék mellett.');
  let m; try{ m = JSON.parse(await mf.text()); }catch(e){ throw new Error('A _konyv.json nem olvasható. Húzd ki és dugd vissza a könyvet, majd próbáld újra.'); }
  if (!m.id || !Array.isArray(m.questions) || !Array.isArray(m.recordings)) throw new Error('Ez nem a könyv állapotfájlja.');
  if (m.family && m.family !== A.fam.family_id) throw new Error(bookErr('other_family'));
  const dev = await store.bindDevice({id:m.id, fw:m.fw, free_bytes:m.free, total_bytes:m.total, settings:m.settings || null}, {claimable:!m.family});
  if (dev && dev.isNew && A.devices.length) toast('Új könyv! Adj neki nevet lent (pl. Papa).', 6000);
  await refresh();
  await markReadMessages(m.questions);
  await adoptFactory(m.questions, m.id);
  const onBook = new Set(m.questions.map(q => q.id)), B = m.id;
  for (const q of A.questions) if (dlv(q)[B] && !onBook.has(bid(q))) await setDelivered(q, B, false);
  await refresh();
  const have = new Set(A.recordings.map(r => (r.device_id || '') + '|' + r.device_file)); let added = 0, missing = 0; const ids = [];
  for (const r of m.recordings){
    if (have.has(B + '|' + r.file) || have.has('|' + r.file)) continue;
    const f = files.find(x => x.name === r.file); if (!f){ missing++; continue; }
    pdMsg('ok', `Feltöltés: ${added+1}. mese…`); ids.push((await saveRecording(r, f, B)).id); added++;
  }
  await store.bindDevice({id:m.id, fw:m.fw, free_bytes:m.free, total_bytes:m.total, last_sync:new Date().toISOString()});
  try{ localStorage.setItem(lastMfKey(), JSON.stringify({id:m.id, questions:m.questions.map(q => ({id:q.id, order:q.order, answered:q.answered})), chime:m.chime || '', at:Date.now()})); }catch(e){}
  { const d = A.devices.find(x => x.id === B); if (d && (d.chime_sent || '') !== (m.chime || '')) await store.updateDevice(B, {chime_sent:m.chime || null}); }
  await refresh(); await syncStatuses(); notifyFamily(ids);
  return {added, missing, onBook:m.questions.length, book:B};
}
async function pdBuild(){
  const m = lastManifest(), B = pdBook(); if (!B) return null;
  if (AI_VOICE){ const want = A.questions.filter(q => needsPut(q, B)); if (want.length){ await ensureVoices(want, B); await refresh(); } }
  const known = new Set(A.questions.filter(isActive).map(bid));
  const put = A.questions.filter(q => needsPut(q, B));
  const removed = A.questions.filter(q => needsDel(q, B));
  const del = [...new Set([...removed.map(bid), ...(m && m.id === B ? m.questions.filter(q => !known.has(q.id)).map(q => q.id) : [])])];
  const order = m && m.id === B ? orderDiffs(m.questions, B) : [];
  const items = [], parts = []; let off = 0;
  for (const q of put){
    let u8 = new Uint8Array(0); if (q.audio_path) u8 = new Uint8Array(await (await store.getAudio(q.audio_path)).arrayBuffer());
    const from = q.show_from;
    items.push({id:bid(q), kind:q.kind || 'question', text:q.text, who:q.asked_by || '', order:ordOf(q), from:from ? Math.floor(+new Date(from)/1000) : 0, audio_off:off, audio_len:u8.length, crc:u8.length ? crc32(u8) : ''});
    parts.push(u8); off += u8.length;
  }
  const head = {v:1, family:A.fam.family_id, device:B, time:Math.floor(Date.now()/1000), put:items, del, order, ack:A.recordings.filter(r => !r.device_id || r.device_id === B).map(r => r.device_file)};
  const dev = A.devices.find(x => x.id === B);
  if (dev && dev.chime_path){ const u8 = new Uint8Array(await (await store.getAudio(dev.chime_path)).arrayBuffer()); head.chime = {off, len:u8.length, crc:crc32(u8)}; parts.push(u8); off += u8.length; }
  else if (m && m.id === B && m.chime) head.chime_del = true;
  const hj = new TextEncoder().encode(JSON.stringify(head)), pre = new Uint8Array(8);
  pre.set([78,77,81,49]); new DataView(pre.buffer).setUint32(4, hj.length, true);
  return {file:new File([pre, hj, ...parts], 'kerdesek.nmq', {type:'application/octet-stream'}), put, removed, del, order, book:B};
}
/* which book the package is for: the one whose files were read last (step 1), or the only book of the family */
const pdBook = () => { const m = lastManifest(); if (m && A.devices.some(d => d.id === m.id)) return m.id; return A.devices.length === 1 ? A.devices[0].id : null; };
const pdCounts = () => { const B = pdBook(), m = lastManifest(); return B ? {put:A.questions.filter(q => needsPut(q, B)).length, rem:A.questions.filter(q => needsDel(q, B)).length + (m && m.id === B ? orderDiffs(m.questions, B).length : 0), B} : {put:0, rem:0, B:null}; };
const pdSig = () => { const B = pdBook(); if (!B) return '#'; return A.questions.filter(q => needsPut(q, B) || needsDel(q, B) || dlv(q)[B]).map(q => q.id+q.status+q.text+(q.audio_path||'')+(q.show_from||'')+'@'+ordOf(q)).join('|') + '#' + B + ((lastManifest()||{}).at||'') + ((A.devices.find(x => x.id === B) || {}).chime_crc || ''); };
/* Safari only opens the share sheet straight from a tap, so the package is prepared in advance */
function pdPrepare(){
  const sig = pdSig(); if (sig.startsWith('#')){ A.pd = null; return; }
  if (A.pd && A.pd.sig === sig) return;
  A.pd = {sig, ready:null};
  pdBuild().then(r => { if (r && A.pd && A.pd.sig === sig){ A.pd.ready = r; const b = $('#pdBundle'); if (b) b.disabled = false; } }).catch(e => pdMsg('err', esc(e.message)));
}
async function pdDeliver(){
  const r = A.pd && A.pd.ready; if (!r) return null;
  const pf = platform(); let how = 'download';
  try{
    if (pf === 'ios' && navigator.canShare && navigator.canShare({files:[r.file]})){
      // some browsers refuse to share this file type ("Permission denied"): fall back to a plain download
      try{ await navigator.share({files:[r.file], title:'Nagyi meséi – kérdéscsomag'}); how = 'share'; }
      catch(e){ if (e.name === 'AbortError') throw e; download(r.file, 'kerdesek.nmq'); }
    }
    else if (pf === 'desktop' && window.showSaveFilePicker){
      const h = await window.showSaveFilePicker({suggestedName:'kerdesek.nmq', types:[{description:'Nagyi meséi kérdéscsomag', accept:{'application/octet-stream':['.nmq']}}]});
      const w = await h.createWritable(); await w.write(r.file); await w.close(); how = 'saved';
    }
    else download(r.file, 'kerdesek.nmq');
  }catch(e){ if (e.name === 'AbortError') return null; download(r.file, 'kerdesek.nmq'); how = 'download'; }
  for (const q of r.put) await setDelivered(q, r.book, true);
  for (const q of r.removed) await setDelivered(q, r.book, false);
  A.lastBundle = r.file; A.pd = null; await refresh(); await syncStatuses();
  return {put:r.put.length, del:r.del.length, how};
}
function pdMsg(kind, msg){ const m = $('#pdMsg'); if (m) m.innerHTML = `<div class="${kind}" style="margin:14px 0 0">${msg}</div>`; }
const pdResult = r => `Kész! ${r.added ? `<b>${r.added} új mese</b> feltöltve.` : 'Nem volt új mese.'} A könyvön most ${r.onBook} kérdés van.${r.missing ? ` <br>${r.missing} mesét nem találtam a kijelölt fájlok között – jelöld ki a MESEK mappában az összeset.` : ''}`;
function pendriveCard(){
  const {put, rem, B} = pdCounts();
  const pf = platform();
  const T = {
    ios: { h:'Szinkron iPhone-ról (pendrive mód)',
      intro:'Húzd ki a könyv töltőjét, és ugyanabba az aljzatba dugd a telefon kábelét: ilyenkor a telefon táplálja a könyvet. USB-C-s iPhone-on (15-ös vagy újabb) a könyv a <b>Fájlok</b> között jelenik meg <b>NAGYIMESEI</b> néven, mint egy pendrive. Régebbi, Lightning-csatlakozós iPhone-hoz <b>tápos</b> „Lightning–USB 3 kamera-adapter” kell, és bele kell dugni a töltőt is, mert a telefon egymagában nem bírja el a könyvet.',
      s1:'Dugd be a könyvet, és koppints a gombra. A megnyíló ablakban: <b>Tallózás</b> → <b>NAGYIMESEI</b> → <b>MESEK</b> mappa → <b>Kijelölés</b> → <b>Összes</b> → <b>Megnyitás</b>.',
      s2:'Koppints a gombra, és a megjelenő menüben: <b>Mentés a Fájlokba</b> → <b>NAGYIMESEI</b> → <b>Mentés</b>.',
      s3:'Húzd ki a kábelt, és dugd vissza a töltőt. A könyv beolvassa a csomagot, és a kijelzőn megmutatja, hány új kérdés érkezett.' },
    android: { h:'Pendrive mód (Android)',
      intro:'Ha a kábeles szinkron nem megy, a könyv pendrive-ként is használható: a töltő helyére USB-C kábellel a telefonba dugva a telefon <b>NAGYIMESEI</b> néven USB-meghajtóként látja (ha értesítés jön, válaszd a <b>Fájlátvitel</b> lehetőséget).',
      s1:'Koppints a gombra. A megnyíló ablakban: ☰ menü → <b>NAGYIMESEI</b> → <b>MESEK</b> mappa → tartsd az ujjad az első fájlon → ⋮ → <b>Az összes kijelölése</b> → <b>Kiválasztás</b>.',
      s2:'Koppints a gombra: a csomag (<b>kerdesek.nmq</b>) letöltődik. Utána a <b>Fájlok</b> alkalmazásban: <b>Letöltések</b> → tartsd az ujjad a fájlon → <b>Áthelyezés</b> → <b>NAGYIMESEI</b>.',
      s3:'Húzd ki a kábelt, és dugd vissza a töltőt. A könyv beolvassa a csomagot, és a kijelzőn megmutatja, hány új kérdés érkezett.' },
    desktop: { h:'Pendrive mód (számítógép)',
      intro:'Ha a kábeles szinkron nem megy (vagy nem Chrome/Edge böngészőt használsz), a könyv pendrive-ként is használható: a töltő helyére a gépbe dugva a gép <b>NAGYIMESEI</b> nevű meghajtóként látja (Windowson a Fájlkezelőben, Macen a Finderben).',
      s1:'Kattints a gombra. A megnyíló ablakban nyisd meg a <b>NAGYIMESEI</b> meghajtón a <b>MESEK</b> mappát, jelöld ki az összes fájlt (<b>Ctrl+A</b>, Macen <b>⌘+A</b>), majd <b>Megnyitás</b>.',
      s2: window.showSaveFilePicker
        ? 'Kattints a gombra, a mentés ablakban válaszd a <b>NAGYIMESEI</b> meghajtót (a gyökerét, ne a MESEK mappát), majd <b>Mentés</b>.'
        : 'Kattints a gombra: a csomag (<b>kerdesek.nmq</b>) letöltődik. Húzd át a Letöltések mappából a <b>NAGYIMESEI</b> meghajtóra.',
      s3:'Add ki a meghajtót (Windows: tálca → <b>Hardver biztonságos eltávolítása</b>, Mac: ⏏), aztán húzd ki a kábelt, és dugd vissza a töltőt. A könyv beolvassa a csomagot, és a kijelzőn megmutatja, hány új kérdés érkezett.' }
  }[pf];
  return `<div class="card sec s-sync">${secH('sync', 'usb', T.h, 'Ha a kábeles szinkron nem megy, vagy iPhone-od van.')}
    <p class="small muted" style="margin-top:0">${T.intro}</p>
    <ol class="steps">
      <li><div><b>Mesék feltöltése.</b> ${T.s1}
        <div style="margin-top:10px"><label class="btn small" for="pdFiles">Mesék feltöltése a könyvről</label><input type="file" id="pdFiles" multiple accept=".wav,.json,audio/wav,audio/x-wav,application/json" style="position:absolute;opacity:0;width:1px;height:1px"></div></div></li>
      <li><div><b>Kérdések a könyvre.</b> ${T.s2}
        <div style="margin-top:10px"><button class="btn small" id="pdBundle" ${put + rem && A.pd && A.pd.ready ? '' : 'disabled'}>${!B ? 'Előbb az 1. lépés' : put + rem ? `Kérdések mentése ${multi() ? '„'+esc(devName(B))+'” könyvre' : 'a könyvre'} (${put ? put+' új' : ''}${put && rem ? ', ' : ''}${rem ? rem+' levétel' : ''})` : 'Nincs új kérdés a könyvre'}</button></div></div></li>
      <li><div><b>Kész.</b> ${T.s3}</div></li>
    </ol>
    ${fwPendrive()}
    <p class="small muted" style="margin:12px 0 0">Mindig a mesék feltöltésével kezdd: így az oldal tudja, pontosan mi van most a könyvön${multi() ? ', és azt is, melyik könyv van bedugva' : ''}.${multi() && B ? ` Most a(z) <b>${esc(devName(B))}</b> könyvhöz készül a csomag.` : ''}</p>
    <div id="pdMsg"></div></div>`;
}

/* program update without Web Serial (iPhone, Safari, Firefox): frissites.uf2 to the root of the book's drive */
function fwPendrive(){
  if (!FW.loaded){ fwLoad().then(() => FW.latest && render()); return ''; }
  const L = FW.latest, old = L && A.devices.filter(d => fwNewer(d.fw));
  if (!old || !old.length) return '';
  return `<div class="subsec"><div class="sub-h"><b>Programfrissítés (${esc(L.version)})</b><span class="sec-k k-edit">Ajánlott</span></div>
    <p class="small muted" style="margin:6px 0 10px">${old.map(d => esc(d.name)+': '+esc(d.fw)).join(', ')} → ${esc(L.version)}. Töltsd le a fájlt, és másold a <b>NAGYIMESEI</b> meghajtó <b>gyökerébe</b> (ne a MESEK mappába), pontosan <b>frissites.uf2</b> néven. Kihúzáskor (vagy a meghajtó kiadásakor) a könyv ellenőrzi és telepíti; a kijelzőn látszik, közben ne húzd ki a tápot.</p>
    <a class="btn ghost small" href="firmware/${esc(L.file)}" download="frissites.uf2">frissites.uf2 letöltése</a></div>`;
}

/* ═══════════════ EXTRAS: zip, share, memoir ═══════════════ */
async function zipAll(btn){
  const list = [...A.recordings].sort((a,b) => (a.recorded_at||'') < (b.recorded_at||'') ? -1 : 1); if (!list.length) return;
  const orig = btn.textContent; btn.disabled = true; const files = [], used = new Set();
  try{
    for (let i=0;i<list.length;i++){
      const r = list[i]; btn.textContent = `Összegyűjtés… ${i+1}/${list.length}`;
      const data = new Uint8Array(await (await store.getAudio(r.path)).arrayBuffer());
      let name = `${safeName(r.topic || 'Egyeb')}/${(r.recorded_at||'').slice(0,10)} - ${safeName(r.question_text || 'Mese')}`; let n = name, k = 2; while (used.has(n)) n = `${name} (${k++})`; used.add(n);
      files.push({name:n+'.'+extOf(r.path), data, date:new Date(r.recorded_at || Date.now())});
      if (r.transcript) files.push({name:n+'.txt', data:new TextEncoder().encode(`${r.question_text || ''}\n${fmtDate(r.recorded_at)}${r.asked_by ? ' · '+r.asked_by+' kérdezte' : ''}\n\n${r.transcript}\n`)});
    }
    const idx = list.map(r => `${(r.recorded_at||'').slice(0,10)}  [${r.topic || 'Egyéb'}]  ${r.question_text || 'Mese'}  (${fmtSec(r.seconds)})${r.asked_by ? ' – '+r.asked_by+' kérdezte' : ''}`).join('\n');
    files.unshift({name:'Tartalom.txt', data:new TextEncoder().encode(`${A.fam.family.display_name} – Nagyi meséi\n${list.length} mese, ${fmtDur(list.reduce((a,r)=>a+(r.seconds||0),0))}\nMentve: ${fmtDate(Date.now())}\n\n${idx}\n`)});
    download(makeZip(files), `Nagyi mesei - ${safeName(A.fam.family.display_name)} - ${new Date().toISOString().slice(0,10)}.zip`);
  }catch(e){ toast(e.message); }
  btn.textContent = orig; btn.disabled = false;
}
async function shareStory(r){
  const url = await store.shareLink(r.path);
  if (!url) return toast('Demó módban a megosztás nem működik – élesben itt egy 7 napig érvényes linket kapsz, amit fiók nélkül is meg lehet hallgatni.', 6000);
  const data = {u:url, q:r.question_text || 'Mese', f:A.fam.family.display_name, d:r.recorded_at, s:r.seconds};
  const link = new URL('mese.html', location.href).href + '#' + encodeURIComponent(JSON.stringify(data));
  const text = `${A.fam.family.display_name}: „${data.q}” – a nagyi meséje (a link ${CONFIG.shareDays} napig él)`;
  if (navigator.share){ try{ await navigator.share({title:'Nagyi meséi', text, url:link}); return; }catch(e){ if (e.name === 'AbortError') return; } }
  try{ await navigator.clipboard.writeText(link); toast('A link a vágólapra került – illeszd be üzenetbe vagy e-mailbe.'); }catch(e){ prompt('Másold ki a linket:', link); }
}
function memoirButtons(){
  const dis = A.recordings.length ? '' : 'disabled';
  if (!multi()) return `<button class="btn ghost small" id="memoir" ${dis}>📖 Emlékkönyv</button>`;
  return A.devices.filter(d => A.recordings.some(r => r.device_id === d.id)).map(d => `<button class="btn ghost small" data-memoir="${esc(d.id)}">📖 Emlékkönyv – ${esc(d.name)}</button>`).join('') + `<button class="btn ghost small" id="memoir" ${dis}>📖 Közös emlékkönyv</button>`;
}
/* memoir: the same page design as the printed book on the main site – paper, sprig, running head, drop cap, QR, folio */
const QR_URL = 'https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.js';
function loadScript(src){ return new Promise((res, rej) => { if (document.querySelector(`script[src="${src}"]`)) return res(); const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = () => rej(new Error('load')); document.head.appendChild(s); }); }
function qrSvg(text){
  if (!window.qrcode) return '';
  const q = qrcode(0, 'M'); q.addData(text); q.make(); const n = q.getModuleCount(); let d = '';
  for (let y=0; y<n; y++) for (let x=0; x<n; x++) if (q.isDark(y, x)) d += `M${x} ${y}h1v1h-1z`;
  return `<svg viewBox="-2 -2 ${n+4} ${n+4}" class="qrc" aria-hidden="true"><rect x="-2" y="-2" width="${n+4}" height="${n+4}" fill="#fff"/><path fill="#2b2a25" d="${d}"/></svg>`;
}
const SPRIG = (() => { const P = t => { const u = 1-t; return [u*u*u*196+3*u*u*t*150+3*u*t*t*96+t*t*t*40, u*u*u*6+3*u*u*t*40+3*u*t*t*70+t*t*t*150]; };
  const cols = ['#8fa38a','#a9b9a3','#c9b79a','#7c9178','#b8c6b0']; let leaves = '';
  for (let i=0;i<11;i++){ const t = .06+i*.085, [x,y] = P(t), [x2,y2] = P(Math.min(1,t+.01)), ang = Math.atan2(y2-y,x2-x)*180/Math.PI, side = i%2 ? 1 : -1, len = 17-i*.6;
    leaves += `<ellipse cx="${(x+side*9).toFixed(1)}" cy="${(y-side*4).toFixed(1)}" rx="${len.toFixed(1)}" ry="${(len*.42).toFixed(1)}" transform="rotate(${(ang+side*38).toFixed(1)} ${(x+side*9).toFixed(1)} ${(y-side*4).toFixed(1)})" fill="${cols[i%cols.length]}"/>`; }
  return `<svg class="sprig" viewBox="0 0 200 170" aria-hidden="true"><path d="M196 6C150 40 96 70 40 150" fill="none" stroke="#9aa892" stroke-width="1.6" stroke-linecap="round"/>${leaves}</svg>`; })();
const ORN = '<div class="orn" aria-hidden="true"><svg viewBox="0 0 24 12"><ellipse cx="12" cy="6" rx="6" ry="2.6" transform="rotate(-20 12 6)" fill="currentColor"/></svg></div>';
async function memoir(bookId){
  const w = window.open('', '_blank'); if (!w) return toast('A böngésző letiltotta az új ablakot. Engedélyezd a felugró ablakokat.');
  w.document.write('<p style="font:16px sans-serif;padding:40px;color:#6b7466">Az emlékkönyv készül…</p>');
  try{ await loadScript(QR_URL); }catch(e){}            // without the QR library the pages simply have no code
  const list = A.recordings.filter(r => !bookId || r.device_id === bookId).sort((a,b) => (a.recorded_at||'') < (b.recorded_at||'') ? -1 : 1);
  const byTopic = [...TOPICS, 'Egyéb'].map(t => [t, list.filter(r => (TOPICS.includes(r.topic) ? r.topic : 'Egyéb') === t)]).filter(([,v]) => v.length);
  const first = list[0]?.recorded_at, last = list[list.length-1]?.recorded_at, fam = bookId ? `${devName(bookId)} meséi` : A.fam.family.display_name;
  const base = location.origin + location.pathname;
  // folios: cover 1, contents 2, then each chapter = one opener page + one page per story
  let folio = 3; const toc = [];
  const pages = byTopic.map(([t, v], ci) => {
    const open = folio++; toc.push({t, n:v.length, p:open, ci});
    let html = `<section class="pg chap" data-ch="${ci}">${SPRIG}<div class="rh"><span>Nagyi meséi</span><span class="rh-fam">${esc(fam)}</span></div>
      <div class="chap-in"><span class="who">${ci+1}. fejezet</span><h2>${esc(t)}</h2>${ORN}<span class="who">${v.length} mese</span></div><em class="pno">${open}</em></section>`;
    html += v.map(r => { const p = folio++;
      return `<article class="pg">${SPRIG}<div class="rh"><span>Nagyi meséi</span><span>${esc(t)}</span></div>
        <span class="who">${r.asked_by ? esc(r.asked_by)+' kérdezte' : 'A könyv kérdése'}${multi() && !bookId && r.device_id ? ' · '+esc(devName(r.device_id))+' mesélte' : ''} · ${fmtDate(r.recorded_at)}</span>
        <h4>${esc(r.question_text || 'Mese')}</h4>
        ${r.transcript
          ? r.transcript.trim().split(/\n\s*\n|\n/).filter(Boolean).map((para, i) => `<p${i ? ' class="cont"' : ''}>${esc(para)}</p>`).join('') + ORN +
            `<div class="foot">${qrSvg(base+'?mese='+r.id)}<span>Olvasd be, és hallgasd meg a nagyi hangján. <small>${fmtSec(r.seconds)}</small></span><em class="pno">${p}</em></div>`
          : `${ORN}<div class="listen">${qrSvg(base+'?mese='+r.id)}<p>Ezt a mesét a nagyi hangján őrizzük.<br>Olvasd be a kódot a telefonoddal, és hallgasd meg.</p><small>${fmtSec(r.seconds)}</small></div><div class="foot"><em class="pno">${p}</em></div>`}</article>`; }).join('');
    return html;
  }).join('');
  w.document.open();
  w.document.write(`<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(fam)} – Nagyi meséi</title>
  <link href="${location.origin}/fonts/fonts.css" rel="stylesheet">
  <style>
  *{box-sizing:border-box}
  html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body{margin:0;background:#e9e4d8;color:#2b2a25;font-family:"Literata",Georgia,serif}
  .bar{position:sticky;top:0;z-index:5;background:#fffdf8;border-bottom:1px solid #e2ddd0;padding:10px 16px;font:400 14px "Albert Sans",Arial,sans-serif;display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap;color:#6b7466}
  .bar button{font:600 14px "Albert Sans",Arial,sans-serif;background:#3d5a46;color:#fff;border:0;border-radius:99px;padding:9px 18px;cursor:pointer}
  .book{display:grid;justify-content:center;gap:28px;padding:32px 16px 60px}
  /* one page = A5 */
  .pg{position:relative;overflow:hidden;width:148mm;min-height:210mm;max-width:100%;
    background:#f8f3e8 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .45 0 0 0 0 .38 0 0 0 0 .25 0 0 0 .08 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
    border-radius:2px 6px 6px 2px;box-shadow:inset 22px 0 24px -20px rgba(70,52,25,.4),0 30px 60px -30px rgba(0,0,0,.35),0 1px 3px rgba(0,0,0,.14);
    padding:16mm 15mm 12mm 19mm;display:flex;flex-direction:column;gap:3.4mm;-webkit-box-decoration-break:clone;box-decoration-break:clone}
  .pg>*{position:relative}
  .sprig{position:absolute;right:-8mm;top:-5mm;width:48%;max-width:70mm;opacity:.6;pointer-events:none}
  .rh{display:flex;gap:16px;font:600 7.5pt/1 "Albert Sans",Arial,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#a0927a;padding-bottom:3mm;border-bottom:1px solid rgba(160,146,122,.3);margin-bottom:2mm;width:max-content;max-width:70%;white-space:nowrap}
  .who{font:italic 400 10pt/1.35 "Literata",Georgia,serif;color:#7d725f}
  h4{font:600 15pt/1.28 "Literata",Georgia,serif;letter-spacing:-.005em;margin:0 0 1mm;color:#2b2a25;max-width:88%;text-wrap:balance}
  p{font:400 11pt/1.62 "Literata",Georgia,serif;color:#3a372f;margin:0;text-align:justify;hyphens:auto;orphans:3;widows:3}
  .pg > p:not(.cont):not(.miss)::first-letter{float:left;font:600 2.9em/.82 "Literata",Georgia,serif;color:#6f8a6a;margin:.08em .1em 0 0}
  p.cont{text-indent:1.4em}
  .listen{margin:auto 0;display:grid;justify-items:center;gap:4mm;text-align:center}
  .listen .qrc{width:40mm;height:40mm}
  .listen p{font:italic 400 11pt/1.55 "Literata",Georgia,serif;color:#7d725f;text-align:center}
  .listen small{font:400 8.5pt "Albert Sans",Arial,sans-serif;color:#a0927a;letter-spacing:.06em}
  .orn{display:flex;align-items:center;gap:10px;color:#b9ad95;margin:2mm 0}
  .orn::before,.orn::after{content:"";flex:1;height:1px;background:currentColor;opacity:.6}
  .orn svg{width:22px;height:11px;color:#9fb299}
  .foot{display:flex;align-items:flex-end;gap:4mm;margin-top:auto;padding-top:3mm}
  .qrc{width:20mm;height:20mm;flex:none;border-radius:2px;box-shadow:0 0 0 1px rgba(0,0,0,.06)}
  .foot span{font:400 8.5pt/1.4 "Albert Sans",Arial,sans-serif;color:#7d725f;flex:1}
  .foot small{display:block;color:#a0927a}
  .pno{font:italic 400 10pt/1 "Literata",Georgia,serif;color:#9a8c74;margin-left:auto}
  .chap .pno,.toc .pno{position:absolute;right:15mm;bottom:12mm}
  /* cover */
  .cover{justify-content:center;text-align:center;align-items:center;gap:5mm}
  .cover .sprig{width:70%;max-width:100mm;right:-6mm;top:-4mm;opacity:.75}
  .cover .kick{font:600 8pt "Albert Sans",Arial,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#a0927a}
  .cover h1{font:600 30pt/1.12 "Literata",Georgia,serif;margin:0;letter-spacing:-.01em;text-wrap:balance}
  .cover .sub{font:italic 400 13pt/1.4 "Literata",Georgia,serif;color:#5d5648;max-width:85%}
  [contenteditable]{outline:none;border-radius:4px;transition:box-shadow .2s;min-width:2em}
  [contenteditable]:hover,[contenteditable]:focus{box-shadow:0 0 0 1px #c9b79a,0 0 0 5px rgba(201,183,154,.18)}
  .cover .sub:empty::before{content:"+ alcím (pl. Ferenczi Ilona élete, 1948–)";color:#b9ad95}
  .cover .orn{width:60%}
  .cover .meta{font:italic 400 11pt/1.6 "Literata",Georgia,serif;color:#7d725f}
  /* contents */
  .toc h2,.chap h2{font:600 22pt/1.15 "Literata",Georgia,serif;margin:2mm 0 4mm;letter-spacing:-.01em}
  .toc ol{list-style:none;margin:0;padding:0;display:grid;gap:3.2mm}
  .toc li{display:flex;align-items:baseline;gap:2mm;font:400 12pt/1.4 "Literata",Georgia,serif}
  .toc li i{flex:1;border-bottom:1px dotted #b9ad95;transform:translateY(-3px)}
  .toc li small{font:italic 400 9.5pt "Literata",serif;color:#9a8c74}
  /* chapter opener */
  .chap-in{margin:auto 0;text-align:center;display:grid;gap:3mm;justify-items:center}
  .chap-in .orn{width:50%}
  @media (max-width:640px){ .pg{width:100%;min-height:auto;aspect-ratio:auto;padding:22px 18px 18px 26px} .chap,.cover,.toc{min-height:130vw} }
  @page{size:148mm 210mm;margin:0}
  @media print{
    [contenteditable]{box-shadow:none!important}.cover .sub:empty{display:none}
    html,body{background:#f8f3e8}.pg{background-image:none!important}.bar{display:none}.orn{break-after:avoid}.foot{break-inside:avoid}.book{display:block;padding:0}
    .pg{width:148mm;min-height:210mm;max-width:none;border-radius:0;box-shadow:inset 22px 0 24px -20px rgba(70,52,25,.25);break-after:page;page-break-after:always}
    .pg:last-child{break-after:auto;page-break-after:auto}
  }
  </style></head><body>
  <div class="bar"><span><b>A címlap szövegére kattintva átírhatod a címet.</b> Nyomtatásnál válaszd a „Mentés PDF-ként” lehetőséget, és kapcsold be a „Háttérgrafika” opciót.</span><button onclick="print()">Nyomtatás / PDF</button></div>
  <main class="book">
    <section class="pg cover">${SPRIG}<span class="kick" contenteditable="true" spellcheck="false" data-k="kick">Nagyi meséi</span><h1 contenteditable="true" spellcheck="false" data-k="title">${esc(fam)}</h1><span class="sub" contenteditable="true" spellcheck="false" data-k="sub"></span>${ORN}
      <span class="meta">${list.length} mese · ${fmtDur(list.reduce((a,r)=>a+(r.seconds||0),0))}<br>${fmtDate(first)}${last && fmtDate(last) !== fmtDate(first) ? ' – '+fmtDate(last) : ''}</span></section>
    <section class="pg toc">${SPRIG}<div class="rh"><span>Nagyi meséi</span><span class="rh-fam">${esc(fam)}</span></div><h2>Tartalom</h2>
      <ol>${toc.map(c => `<li data-ch="${c.ci}">${esc(c.t)} <small>(${c.n})</small><i></i><span>${c.p}</span></li>`).join('')}</ol><em class="pno">2</em></section>
    ${pages}
  </main></body></html>`);
  w.document.close();
  /* a long story runs over several printed pages: renumber the pages and the contents from the real layout */
  const d = w.document, folios = () => {
    const mm = d.createElement('div'); mm.style.height = '210mm'; d.body.appendChild(mm); const H = mm.offsetHeight; mm.remove();
    let n = 1; const at = {};
    d.querySelectorAll('.pg').forEach(pg => { if (pg.dataset.ch) at[pg.dataset.ch] = n; n += Math.max(1, Math.ceil(pg.offsetHeight / H - 0.02)); const e = pg.querySelector('.pno'); if (e) e.textContent = n - 1; });
    d.querySelectorAll('.toc li[data-ch]').forEach(li => { li.querySelector('span').textContent = at[li.dataset.ch]; });
  };
  if (w.innerWidth > 640){ (d.fonts ? d.fonts.ready : Promise.resolve()).then(folios); w.addEventListener('beforeprint', folios); }
  const KEY = 'nm_memoir_'+A.fam.family_id+(bookId ? '_'+bookId : ''); let saved = {}; try{ saved = JSON.parse(localStorage.getItem(KEY)) || {}; }catch(e){}
  const heads = () => { const t = (d.querySelector('[data-k=title]').textContent || '').trim() || fam; d.querySelectorAll('.rh-fam').forEach(x => x.textContent = t); };
  d.querySelectorAll('[contenteditable]').forEach(el => {
    if (saved[el.dataset.k] != null) el.textContent = saved[el.dataset.k];
    el.addEventListener('keydown', e => { if (e.key === 'Enter'){ e.preventDefault(); el.blur(); } });
    el.addEventListener('input', () => { saved[el.dataset.k] = el.textContent.trim(); try{ localStorage.setItem(KEY, JSON.stringify(saved)); }catch(e){} heads(); d.title = (saved.title || fam) + ' – Nagyi meséi'; });
  });
  heads();
}

/* ═══════════════ EVENTS ═══════════════ */
/* a család kérdéslistája vissza a gyári alapra: saját/módosított kérdések ki, a gyáriak eredeti szöveggel és sorrendben vissza.
   A megválaszolt kérdések és a mesék megmaradnak. A könyvre a következő szinkron viszi át (törlés, újrafeltöltés, sorrend). */
async function resetToFactory(){
  if (!confirm(`Visszaállítod a kérdéseket az ${GY.length} gyári alapkérdésre?\n\nMinden saját és módosított kérdés törlődik (a megválaszoltak és a mesék megmaradnak). A könyvre a következő szinkronkor kerül át.`)) return;
  let del = 0, fix = 0;
  for (const q of [...A.questions]){
    if (q.status === 'answered') continue;
    if (!q.factory_id){
      if (Object.keys(dlv(q)).length) await store.updateQuestion(q.id, {status:'removed'}); else await store.deleteQuestion(q.id);
      del++; continue;
    }
    const g = GY_BY[q.factory_id]; if (!g) continue;
    const was = isPristine(q);
    const patch = {kind:'question', text:g.text, topic:g.topic, asked_by:null, show_from:null, sort:g.order, status:'queued'};
    if (q.audio_kind === 'own' || (q.audio_path && !was)) Object.assign(patch, {audio_path:null, audio_seconds:null, audio_kind:null});
    if (!was && Object.keys(dlv(q)).length) patch.delivered = {};          // a könyvön a módosított változat van: a gyárit újra fel kell tenni
    if (!was || q.status !== 'queued' || q.sort !== g.order){ await store.updateQuestion(q.id, patch); fix++; }
  }
  const have = new Set(A.questions.map(q => q.factory_id).filter(Boolean));
  const miss = GY.filter(g => !have.has(g.id));
  if (miss.length) await store.addQuestions(miss.map(g => ({kind:'question', text:g.text, topic:g.topic, factory_id:g.id, status:'queued', sort:g.order})));
  await refresh(); await syncStatuses(); render();
  toast(`Kész: ${del} saját kérdés törölve, ${fix + miss.length} alapkérdés visszaállítva. Szinkronizálj, hogy a könyvre is átkerüljön.`, 7000);
}
async function act(fn){ try{ await fn(); }catch(err){ toast(err.message, 4500); } }
document.addEventListener('click', async e => {
  const t = e.target.closest('button,a'); if (!t) return;
  if (t.dataset.tab) return setTab(t.dataset.tab);
  if (t.id === 'gyMake') return makeFactoryVoices();
  if (t.dataset.vt){ const out = $('#vtOut'), txt = $('#vtText').value.trim(); if (!txt) return; t.disabled = true; out.textContent = 'Felolvasás készül…';
    try{ const t0 = Date.now(), wav = t.dataset.vt === 'server' ? await store.tts(txt, true) : await synth(txt, t.dataset.vt); out.textContent = `Kész (${((Date.now()-t0)/1000).toFixed(1)} mp).`; const a = new Audio(URL.createObjectURL(wav)); a.play(); }
    catch(err){ out.textContent = err.message; } t.disabled = false; return; }
  if (t.dataset.goto){ e.preventDefault(); if (t.dataset.qid) return showStoriesOf(t.dataset.qid); return setTab(t.dataset.goto); }
  if (t.dataset.auth){ A.authTab = t.dataset.auth; return render(); }
  if (t.id === 'dropInvite'){ e.preventDefault(); A.invite = null; history.replaceState(null, '', location.pathname); return render(); }
  if (t.id === 'forgot'){ e.preventDefault(); const login = $('#loginForm [name=login]').value.trim();
    if (!login) return showMsg('err', 'Írd be az e-mail-címed vagy a családi felhasználónevet, aztán kattints újra.');
    try{ await store.resetPassword(login); showMsg('ok', 'Ha van ilyen fiók, elküldtük a jelszó-visszaállító levelet.'); }catch(err){ showMsg('err', err.message); } return; }
  if (t.id === 'logoutBtn'){ if (A.book) await A.book.close(); A.book = null; PL.close(); await store.signOut(); A.fam = null; A.authTab = 'login'; A.tab = 'kerdesek'; A.devices = []; resetDraft(); setTab('kerdesek'); return; }
  /* composer + bank */
  if (t.id === 'recStart') return recStart();
  if (t.id === 'recStop') return recStop();
  if (t.id === 'recDel'){ if (A.draft.audioUrl) URL.revokeObjectURL(A.draft.audioUrl); Object.assign(A.draft, {audio:null, seconds:0, audioUrl:null, audioChanged:true}); return updRec(); }
  if (t.id === 'saveQ') return saveQuestion('queued');
  if (t.id === 'saveDraft') return saveQuestion('draft');
  if (t.id === 'cancelEdit'){ resetDraft(); return render(); }
  if (t.dataset.chRec) return chStart(t.dataset.chRec);
  if (t.dataset.chStop){ if (CH.mr && CH.mr.state !== 'inactive') CH.mr.stop(); return; }
  if (t.dataset.chDel) return chDelete(t.dataset.chDel);
  if (t.dataset.chPlay) return chPlay(t.dataset.chPlay);
  if (t.id === 'bankToggle'){ A.bankOpen = !A.bankOpen; return render(); }
  if (t.dataset.kind && t.closest('#composer')){   // kérdés / üzenet váltás: a beírt szöveg megmarad
    const qt = $('#qText'), qw = $('#qWho'), qp = $('#qTopic'), qf = $('#qFrom');
    Object.assign(A.draft, {kind:t.dataset.kind, text:qt ? qt.value : A.draft.text, who:qw ? qw.value : A.draft.who, topic:qp ? qp.value : A.draft.topic, from:qf ? qf.value : A.draft.from});
    if (A.draft.kind === 'message') A.bankOpen = false;
    return render();
  }
  if (t.dataset.bankTopic){ A.bankTopic = t.dataset.bankTopic; return render(); }
  if (t.dataset.bankAdd){ const text = bankItems(A.bankTopic)[+t.dataset.bankAdd];
    return act(async () => {
      const g = factoryFor(text), tomb = g && A.questions.find(q => q.factory_id === g.id && isTomb(q));
      let row;
      if (tomb){   // a deleted factory question comes back as itself (same id on the book), now as the family's own pick: asked soon
        row = await store.updateQuestion(tomb.id, {status:'queued', text, topic:A.bankTopic, asked_by:A.draft.who || A.fam.name || null, sort:nextSort(), audio_path:null, audio_seconds:null, audio_kind:null});
        row = {...tomb, ...(row || {}), status:'queued', text, sort:row?.sort ?? nextSort()};
      } else row = await store.addQuestion({text, topic:A.bankTopic, asked_by:A.draft.who || A.fam.name || null, status:'queued', sort:nextSort()});
      await refresh(); render(); toast((tomb ? 'Visszakerült' : 'Felvéve') + ': a következő szinkronkor felkerül a könyvre.');
      if (AI_VOICE){ await makeAiVoice(A.questions.find(q => q.id === row.id) || row); await refresh(); render(); } }); }
  if (t.dataset.bankEdit){ A.draft.text = bankItems(A.bankTopic)[+t.dataset.bankEdit]; A.draft.topic = A.bankTopic; A.bankOpen = false; render(); const ta = $('#qText'); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); return; }
  if (t.dataset.move){ return act(async () => {
      const U = upcoming(), i = U.findIndex(q => q.id === t.dataset.id), j = i + (+t.dataset.move); if (i < 0 || j < 0 || j >= U.length) return;
      const a = U[i], b = U[j], sa = (b.sort || 0) === (a.sort || 0) ? (b.sort || 0) + (j < i ? -0.5 : 0.5) : (b.sort || 0), sb = a.sort || 0;
      await store.updateQuestion(a.id, {sort:sa}); if (sb !== (b.sort || 0)) await store.updateQuestion(b.id, {sort:sb});
      await refresh(); render(); }); }
  if (t.dataset.next){ return act(async () => {
      const U = upcoming(); if (!U.length || U[0].id === t.dataset.next) return;
      await store.updateQuestion(t.dataset.next, {sort:(U[0].sort || 0) - 1}); await refresh(); render(); toast('A könyv ezt kérdezi legközelebb (a szinkron után).'); }); }
  if (t.id === 'qShowAll'){ A.showAllQ = !A.showAllQ; return render(); }
  if (t.id === 'qFactoryReset') return act(resetToFactory);
  if (t.dataset.playQ){ const q = A.questions.find(x => x.id === t.dataset.playQ); const box = t.closest('.q').querySelector('.player'); box.innerHTML = '<p class="small muted">Betöltés…</p>';
    try{ box.innerHTML = `<audio controls autoplay src="${URL.createObjectURL(await store.getAudio(q.audio_path))}" style="margin-top:10px"></audio>`; }catch(err){ box.innerHTML = `<p class="err">${esc(err.message)}</p>`; } return; }
  if (t.dataset.act){
    const q = A.questions.find(x => x.id === t.dataset.id); if (!q) return;
    return act(async () => {
      if (t.dataset.act === 'queue') await store.updateQuestion(q.id, {status:'queued', sort:nextSort()});
      if (t.dataset.act === 'hold') await store.updateQuestion(q.id, {status:'draft'});
      if (t.dataset.act === 'del'){ if (!confirm(q.factory_id ? 'Biztosan törlöd ezt az alapkérdést? Ha már a könyvön van, a következő szinkronkor lekerül róla.' : 'Biztosan törlöd ezt a kérdést?')) return;
        if (q.factory_id) await store.updateQuestion(q.id, {status:'removed'}); else await store.deleteQuestion(q.id); }
      if (t.dataset.act === 'remove'){ if (!confirm(multi() ? 'A kérdés minden könyvről lekerül, amikor legközelebb szinkronizáltok vele. A nagyszülők eddigi válaszai megmaradnak. Mehet?' : 'A kérdés a következő szinkronkor lekerül a könyvről. A nagyi eddigi válaszai megmaradnak. Mehet?')) return; await store.updateQuestion(q.id, {status:'removed'}); }
      if (t.dataset.act === 'undo'){ q.status = 'queued'; await store.updateQuestion(q.id, {status:statusOf(q)}); }
      if (t.dataset.act === 'edit'){
        resetDraft(); A.editing = q; Object.assign(A.draft, {kind:q.kind || 'question', text:q.text, who:q.asked_by || '', topic:q.topic || '', from:q.show_from ? q.show_from.slice(0,10) : '', books:(q.books && q.books[0]) || ''});
        if (q.audio_path && !isAi(q.audio_kind)){ try{ const bl = await store.getAudio(q.audio_path); Object.assign(A.draft, {audio:bl, seconds:q.audio_seconds, audioUrl:URL.createObjectURL(bl)}); }catch(err){} }
        render(); $('#composer').scrollIntoView({behavior:'smooth', block:'start'}); return;
      }
      await refresh(); await syncStatuses(); render();
    });
  }
  /* stories */
  if (t.dataset.mview){ A.mView = t.dataset.mview; try{ localStorage.setItem('nm_mview', A.mView); }catch(_){} return render(); }
  if (t.dataset.playR){ const r = A.recordings.find(x => x.id === t.dataset.playR); if (PL.list.length === 1 && PL.list[0].id === r.id) return PL.toggle(); return PL.play([r], 0); }
  if (t.dataset.playGroup){ return PL.play(storyGroups()[+t.dataset.playGroup].items, 0); }
  if (t.id === 'plPlay') return PL.toggle();
  if (t.id === 'plNext') return PL.next();
  if (t.id === 'plClose') return PL.close();
  if (t.dataset.fav){ const r = A.recordings.find(x => x.id === t.dataset.fav), v = !r.favorite; return act(async () => { await store.updateRecording(r.id, {favorite:v}); r.favorite = v; render(); }); }
  if (t.dataset.dlR){ const r = A.recordings.find(x => x.id === t.dataset.dlR); t.disabled = true; await act(async () => download(await store.getAudio(r.path), `${(r.recorded_at||'').slice(0,10)} - ${safeName(r.question_text || 'Nagyi meséje')}.${extOf(r.path)}`)); t.disabled = false; return; }
  if (t.dataset.shareR){ const r = A.recordings.find(x => x.id === t.dataset.shareR); return act(() => shareStory(r)); }
  if (t.dataset.tx){ const r = A.recordings.find(x => x.id === t.dataset.tx);
    if (r.transcript){ A.openTx[r.id] = A.openTx[r.id] ? false : 'show'; return render(); }
    if (!CONFIG.transcribe){ A.openTx[r.id] = A.openTx[r.id] === 'edit' ? false : 'edit'; render(); const ta = $('#txEdit-'+r.id); if (ta) ta.focus(); return; }
    t.disabled = true; t.innerHTML = '<span class="spin dark"></span> Átírás…';
    return act(async () => { try{ r.transcript = await store.transcribe(r.id); A.openTx[r.id] = 'show'; } finally { render(); } }); }
  if (t.dataset.txCancel){ const r = A.recordings.find(x => x.id === t.dataset.txCancel); A.openTx[r.id] = r.transcript ? 'show' : false; return render(); }
  if (t.dataset.txEdit){ A.openTx[t.dataset.txEdit] = 'edit'; return render(); }
  if (t.dataset.txSave){ const id = t.dataset.txSave, v = $('#txEdit-'+id).value.trim(); return act(async () => { await store.updateRecording(id, {transcript:v || null}); A.recordings.find(r => r.id === id).transcript = v || null; A.openTx[id] = 'show'; render(); toast('Szöveg elmentve.'); }); }
  if (t.id === 'zipAll') return zipAll(t);
  if (t.id === 'memoir') return memoir();
  if (t.dataset.memoir) return memoir(t.dataset.memoir);
  /* book */
  if (t.id === 'connect') return connect(false);
  if (t.id === 'fwBtn') return fwUpdate();
  if (t.dataset.handover) return handover(t.dataset.handover);
  if (t.dataset.devremove){ const B = t.dataset.devremove; if (!confirm(`Leveszed a(z) „${devName(B)}” könyvet a családotokról? A mesék itt megmaradnak. A könyvön lévő adatokat a könyv menüjében (Gyári állapot) törölheted.`)) return;
    return act(async () => { await store.removeDevice(B); await refresh(); render(); toast('A könyv lekerült a családotokról.'); }); }
  if (t.id === 'connectSim') return connect(true);
  if (t.id === 'syncBtn'){ try{ await makePlan(); }catch(err){ return toast(err.message); }
    const p = A.plan; if (p.put.length + p.del.length + p.pull.length + p.lost.length + p.drop.length) return runSync();
    render(); return toast('Minden naprakész.'); }
  if (t.id === 'disconnect'){ await A.book.close(); A.book = null; A.plan = null; return render(); }
  if (t.id === 'simAnswer'){ const q = await window.sim().simulateAnswer(); if (!q) return toast('Előbb kerüljön kérdés a könyvre (szinkron vagy csomag).'); toast(q.kind === 'message' ? 'A nagyi meghallgatta az üzenetet: „'+q.text.slice(0,40)+'…”. A következő szinkronkor itt is „Felolvasva” lesz.' : 'A nagyi válaszolt: „'+q.text.slice(0,40)+'…” – a felvétel most a könyvön van. A Szinkronizálás gombbal kerül fel a Mesék közé.', 6000); if (A.book) await makePlan(); return render(); }
  if (t.id === 'simReset'){ if (!confirm('Kiürítem a szimulált könyvet?')) return; await window.sim().reset(); if (A.book) await A.book.close(); A.book = null; A.plan = null; return render(); }
  if (t.id === 'pdBundle'){
    try{ const r = await pdDeliver(); if (!r) return; render();
      const what = `a(z) ${r.put} új kérdést${r.del ? ' és a(z) '+r.del+' levételt' : ''}`;
      pdMsg('ok', r.how === 'download'
        ? `Letöltve: <b>kerdesek.nmq</b>. ${platform() === 'android' ? 'A <b>Fájlok</b> alkalmazásban: <b>Letöltések</b> → tartsd az ujjad a fájlon → <b>Áthelyezés</b> → <b>NAGYIMESEI</b>.' : 'Húzd át a Letöltések mappából a <b>NAGYIMESEI</b> meghajtóra.'} Utána ${platform() === 'desktop' ? 'add ki a meghajtót, és ' : ''}húzd ki a kábelt: a könyv beolvassa ${what}.`
        : `Kész! Ha a <b>NAGYIMESEI</b> meghajtóra mentetted, ${platform() === 'desktop' ? 'add ki a meghajtót, és ' : ''}húzd ki a kábelt: a könyv beolvassa ${what}.`); }
    catch(err){ pdMsg('err', esc(err.message)); }
    return; }
  if (t.id === 'simDrive'){ try{ const r = await pdImport(await window.sim().driveFiles()); render(); pdMsg('ok', pdResult(r)); }catch(err){ pdMsg('err', esc(err.message)); } return; }
  if (t.id === 'simCopy'){ if (!A.lastBundle) return toast('Előbb mentsd el a kérdéscsomagot (2. lépés).'); try{ const r = await window.sim().importBundle(new Uint8Array(await A.lastBundle.arrayBuffer())); A.lastBundle = null; toast(`A szimulált könyv beolvasta: ${r.put} új kérdés, ${r.del} levétel.`); }catch(err){ toast(err.message); } return; }
  if (t.dataset.devName){ const id = t.dataset.devName, v = document.getElementById('devName-'+id).value.trim(); if (!v) return; return act(async () => { await store.renameDevice(id, v); await refresh(); render(); toast('Elmentve.'); }); }
  if (t.dataset.simSlot){ const n = +t.dataset.simSlot; if (n === SIM_SLOT) return; if (A.book && A.sim){ await A.book.close(); A.book = null; A.plan = null; } SIM_SLOT = n; SIM = null; A.pd = null; return render(); }
  /* family */
  if (t.id === 'famDisplaySave'){ const v = $('#famDisplay').value.trim(); if (!v) return; return act(async () => { A.fam.family = {...A.fam.family, ...(await store.updateFamily({display_name:v}))}; render(); toast('Elmentve.'); }); }
  if (t.id === 'myNameSave'){ const v = $('#myName').value.trim(); if (!v) return; return act(async () => { await store.updateMe({name:v}); A.fam.name = v; await refresh(); render(); toast('Elmentve.'); }); }
  if (t.id === 'newInvite'){ return act(async () => { await store.createInvite(); A.invites = await store.listInvites(); render(); }); }
  if (t.dataset.copyInv){ const link = `${location.origin}${location.pathname}?meghivo=${t.dataset.copyInv}`; try{ await navigator.clipboard.writeText(link); toast('Link kimásolva.'); }catch(err){ prompt('Másold ki a linket:', link); } return; }
  if (t.dataset.shareInv){ const link = `${location.origin}${location.pathname}?meghivo=${t.dataset.shareInv}`, text = `Csatlakozz a „${A.fam.family.display_name}” családi oldalához a Nagyi meséiben: itt írjuk a kérdéseket a nagyinak, és itt hallgatjuk a meséit.`;
    if (navigator.share){ try{ await navigator.share({title:'Meghívó – Nagyi meséi', text, url:link}); }catch(err){} } else { try{ await navigator.clipboard.writeText(text+'\n'+link); toast('A meghívó szövege és linkje a vágólapra került.'); }catch(err){ prompt('Másold ki a linket:', link); } } return; }
  if (t.dataset.delInv){ return act(async () => { await store.deleteInvite(t.dataset.delInv); A.invites = await store.listInvites(); render(); }); }
  if (t.dataset.rmMember){ const m = A.members.find(x => x.user_id === t.dataset.rmMember); if (!confirm(`Eltávolítod ${m.name} hozzáférését a családi oldalhoz?`)) return; return act(async () => { await store.removeMember(m.user_id); await refresh(); render(); }); }
  if (t.id === 'delFamily'){ const v = prompt(`Ez VÉGLEG töröl minden kérdést, mesét és családtag-fiókot. Ha biztos vagy benne, írd be a családi felhasználónevet: ${A.fam.family.username}`);
    if (v === null) return; if (v.trim().toLowerCase() !== A.fam.family.username) return toast('Nem egyezik – nem töröltem semmit.');
    return act(async () => { PL.close(); await store.deleteFamily(); A.fam = null; A.authTab = 'login'; setTab('kerdesek'); toast('A család és minden adata törölve.', 4000); }); }
  if (t.id === 'delMe'){ if (!confirm('Végleg törlöd a fiókodat? A család kérdései és meséi megmaradnak a többieknek.')) return;
    return act(async () => { PL.close(); await store.deleteMe(); A.fam = null; A.authTab = 'login'; setTab('kerdesek'); toast('A fiókod törölve.'); }); }
});
document.addEventListener('change', async e => {
  if (e.target.name === 'gyEng'){ A.gyst = {...(A.gyst || {}), srv:e.target.value !== 'piper'}; return render(); }
  if (e.target.name === 'gyTempo'){ A.gyst = {...(A.gyst || {}), slow:e.target.value !== 'norm'}; return render(); }
  if (e.target.id === 'pdFiles' && e.target.files.length){ pdMsg('ok', 'Beolvasás…'); try{ const r = await pdImport(e.target.files); render(); pdMsg('ok', pdResult(r)); }catch(err){ pdMsg('err', esc(err.message)); } e.target.value = ''; return; }
  if (e.target.id === 'myNotify') return act(async () => { await store.updateMe({notify:e.target.checked}); A.fam.notify = e.target.checked; await refresh(); render(); });
  if (e.target.id === 'qTopic') A.draft.topic = e.target.value;
  if (e.target.id === 'qFrom') A.draft.from = e.target.value;
});
function showMsg(kind, msg){ const m = $('#authMsg'); if (m) m.innerHTML = `<div class="${kind}">${esc(msg)}</div>`; }
document.addEventListener('submit', async e => {
  e.preventDefault(); const f = e.target, d = Object.fromEntries(new FormData(f)), btn = f.querySelector('button'); btn.disabled = true;
  try{
    if (f.id === 'loginForm'){ A.fam = await store.signIn(d.login, d.password); if (!A.fam) throw new Error('Ehhez a fiókhoz most nem tartozik család. Lehet, hogy eltávolítottak – kérj új meghívót.'); await refresh(); await setTab('kerdesek'); openStory(); }
    if (f.id === 'regForm'){
      let r;
      if (A.invite) r = await store.signUp({invite:A.invite, name:d.name.trim(), email:d.email.trim(), password:d.password});
      else { const u = d.username.trim().toLowerCase(); if (!/^[a-z0-9._-]{3,30}$/.test(u)) throw new Error('A felhasználónév csak kisbetűt, számot, pontot és kötőjelet tartalmazhat (3–30 karakter).');
        r = await store.signUp({username:u, display_name:d.display_name.trim(), name:d.name.trim(), email:d.email.trim(), password:d.password}); }
      A.invite = null; history.replaceState(null, '', location.pathname);
      if (r.needsConfirm){ A.authTab = 'login'; render(); showMsg('ok', 'Elküldtük a megerősítő levelet. Kattints a benne lévő linkre, utána be tudsz lépni.'); return; }
      A.fam = r.user; await refresh(); setTab('kerdesek'); toast('Üdv a családi oldalon!');
    }
    if (f.id === 'pwForm'){ await store.setPassword(d.password); A.recovery = false; A.fam = await store.current(); await refresh(); render(); toast('Új jelszó elmentve.'); }
    if (f.id === 'pwChange'){ await store.setPassword(d.password); f.reset(); toast('Jelszó megváltoztatva.'); }
  }catch(err){ if (f.id === 'pwChange') toast(err.message); else showMsg('err', err.message); }
  btn.disabled = false;
});
document.addEventListener('input', e => {
  if (e.target.id === 'qText') A.draft.text = e.target.value;
  if (e.target.id === 'qWho') A.draft.who = e.target.value;
  if (e.target.id === 'mSearch'){ A.mSearch = e.target.value; clearTimeout(A._st); A._st = setTimeout(() => { const pos = e.target.selectionStart; render(); const s = $('#mSearch'); if (s){ s.focus(); s.setSelectionRange(pos, pos); } }, 250); }
});
window.addEventListener('beforeunload', e => { if (A.syncing || REC.active){ e.preventDefault(); e.returnValue = ''; } });

/* ═══════════════ START ═══════════════ */
(async () => {
  PL.el = $('#plAudio'); PL.el.addEventListener('ended', () => PL.next()); PL.el.addEventListener('play', () => PL.mark()); PL.el.addEventListener('pause', () => PL.mark());
  if (DEMO){ const b = $('#demoBar'); b.classList.remove('hide'); b.textContent = 'Demó mód: a fiókok, kérdések és mesék csak ebben a böngészőben tárolódnak.'; }
  store.onRecovery(() => { A.recovery = true; render(); });
  A.voiceTest = new URLSearchParams(location.search).has('hangproba');
  A.factoryVoices = new URLSearchParams(location.search).has('gyarihang');
  A.openStory = new URLSearchParams(location.search).get('mese');
  const inv = new URLSearchParams(location.search).get('meghivo');
  try{
    A.fam = await store.current();
    if (inv && !A.fam){ A.invite = inv; A.inviteFamily = await store.inviteInfo(inv); }
    else if (inv && A.fam){ history.replaceState(null, '', location.pathname); toast('Már be vagy lépve egy családba. A meghívó használatához előbb lépj ki.', 5000); }
    if (A.fam) await refresh();
  }catch(e){ toast(e.message, 5000); }
  render(); openStory();
})();
