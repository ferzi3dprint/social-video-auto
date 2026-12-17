/**
 * Weboldal-statisztika végpont (ÖNÁLLÓ Apps Script projekt, nem a rendelésfogadó!).
 * A dashboard (GitHub Actions, pipeline/webstats.py) innen olvassa az oldal eseményeit és rendeléseit.
 * Személyes adat (név, e-mail, telefon, cím, üzenet) NEM megy ki: a fejléc alapján kiszűrjük.
 *
 * + HÍRLEVÉL: havi levél azoknak, akik kérték (50 kérdés: „értesítést kérek”, előrendelés: hírlevél-pipa).
 *   A levél tartalma a repóból jön (hirlevel/nagyimesei/aktualis.json), és csak akkor megy ki, ha abban "kuldheto": true.
 *   Mindenki egyszer kapja meg ugyanazt a levelet (napló: „Hírlevél-napló” fül), leiratkozás a levél alján (fül: „Leiratkozások”).
 *   Beállítás: futtasd egyszer a beallitas() függvényt (napi időzítő 10 órakor), és engedélyezd a levélküldést.
 *
 * Beállítás (egyszer, oldalanként):
 *  1. script.new → illeszd be ezt a fájlt → mentés.
 *  2. Projektbeállítások → Szkripttulajdonságok:
 *       SHEET_ID = a Google Sheet azonosítója (az URL-ben a /d/ és /edit közötti rész)
 *       KEY      = egy hosszú, véletlen jelszó (ugyanez kerül GitHub Secretbe)
 *       TESZT_CIMZETTEK = (nem kötelező) vesszővel elválasztott saját címek, amelyek minden hírlevelet megkapnak
 *  3. Telepítés → Új telepítés → Webalkalmazás; Végrehajtás: Én; Hozzáférés: Bárki → Telepítés, engedélyezés.
 *  4. GitHub Secretek (social-video-auto): <OLDAL>_STATS_URL = a /exec URL, <OLDAL>_STATS_KEY = a KEY.
 */
const EVENTS_SHEET = 'Események';
const ORDERS_SHEET = 'Előrendelések';
const PII = /(gift.?(to|from|msg|address)|engrave|gravír|gravir|címzett|cimzett|e-?mail|név|nev|name|telefon|phone|tel\b|cím|cim|address|irsz|irányító|város|varos|utca|üzenet|uzenet|megjegyz|message|ip\b|user.?agent)/i;
const SAFE_ORDER = /(^id$|azonos|idő|ido|time|^ts$|dátum|datum|session|munkamenet|plan|csomag|cover|borító|borito|ink|tinta|color|szín|szin|^for$|kinek|^when$|mikor|qty|darab|mennyis|utm|forrás|forras|source|^gift$|ajándék$|ajandek$|format|tried|kipróbál|early|news|hírlevél|hirlevel|státusz|statusz|status|ár$|price|összeg|osszeg|kind|típus|tipus)/i;
const MAX_DAYS = 120;

function doGet(e) {
  const p = (e && e.parameter) || {};
  const props = PropertiesService.getScriptProperties();
  if (p.leiratkozas) return leiratkozas_(p.leiratkozas, p.t);
  if (!p.key || p.key !== props.getProperty('KEY')) return out({ error: 'unauthorized' });
  const ss = SpreadsheetApp.openById(props.getProperty('SHEET_ID'));
  const since = Date.now() - MAX_DAYS * 864e5;
  return out({ events: read(ss.getSheetByName(EVENTS_SHEET), since, true), orders: read(ss.getSheetByName(ORDERS_SHEET), since, false),
               generated: new Date().toISOString() });
}

function read(sh, since, isEvents) {
  if (!sh) return { header: [], rows: [] };
  const v = sh.getDataRange().getValues();
  if (v.length < 2) return { header: v[0] || [], rows: [] };
  const head = v[0].map(String), keep = head.map(h => !PII.test(h) && (isEvents || SAFE_ORDER.test(h)));
  const det = isEvents ? head.findIndex(h => /részlet|reszlet/i.test(h)) : -1;
  const rows = [];
  for (let r = 1; r < v.length; r++) {
    const t = v[r][0] instanceof Date ? v[r][0].getTime() : Date.parse(v[r][0]);
    if (t && t < since) continue;
    const row = v[r].map((x, i) => keep[i] ? (x instanceof Date ? x.toISOString() : x) : null);
    if (isEvents && det >= 0) {                     // e-mail címek kiszűrése a részletből (pl. kérdéslista)
      row[det] = String(row[det] || '').replace(/[^\s|]+@[^\s|]+/g, '[email]');
    }
    rows.push(row);
  }
  return { header: head.map((h, i) => keep[i] ? h : null), rows: rows };
}

function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }


/* ======================= HÍRLEVÉL ======================= */
const HIRLEVEL_URL = 'https://raw.githubusercontent.com/ferzi3dprint/social-video-auto/main/hirlevel/nagyimesei/aktualis.json';
const NAPLO = 'Hírlevél-napló', LEIRATKOZOTT = 'Leiratkozások';

function beallitas() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'hirlevelKuldes').forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('hirlevelKuldes').timeBased().everyDays(1).atHour(10).create();
  Logger.log('Kész: a hírlevél naponta 10-kor ellenőrzi, van-e kiküldhető levél.');
}

function lap_(ss, name, head) { let sh = ss.getSheetByName(name); if (!sh) { sh = ss.insertSheet(name); sh.appendRow(head); } return sh; }
function token_(email) {
  const k = PropertiesService.getScriptProperties().getProperty('KEY') || 'x';
  return Utilities.base64EncodeWebSafe(Utilities.computeHmacSha256Signature(email.toLowerCase(), k)).slice(0, 16);
}

function cimzettek_(ss) {
  const set = {}, add = m => { m = String(m || '').trim().toLowerCase(); if (/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(m)) set[m] = 1; };
  const ev = ss.getSheetByName(EVENTS_SHEET);
  if (ev) { const v = ev.getDataRange().getValues(), h = v[0].map(String);
    const ie = h.findIndex(x => /esem/i.test(x)), id = h.findIndex(x => /részlet|reszlet/i.test(x));
    for (let r = 1; r < v.length; r++) if (String(v[r][ie]) === 'kerdeslista' && /ertesites:igen/.test(String(v[r][id]))) add(String(v[r][id]).split('|')[0]); }
  const or = ss.getSheetByName(ORDERS_SHEET);
  if (or) { const v = or.getDataRange().getValues(), h = v[0].map(String);
    const im = h.findIndex(x => /mail/i.test(x)), inw = h.findIndex(x => /news|hírlevél|hirlevel/i.test(x));
    if (im >= 0 && inw >= 0) for (let r = 1; r < v.length; r++) if (/^(true|igen|1|yes)$/i.test(String(v[r][inw]))) add(v[r][im]); }
  String(PropertiesService.getScriptProperties().getProperty('TESZT_CIMZETTEK') || '').split(/[,;\s]+/).forEach(add);  // saját tesztcímek
  const lk = ss.getSheetByName(LEIRATKOZOTT);
  if (lk) lk.getDataRange().getValues().slice(1).forEach(r => delete set[String(r[1]).toLowerCase()]);
  return Object.keys(set);
}

function hirlevelKuldes() {
  const props = PropertiesService.getScriptProperties(), ss = SpreadsheetApp.openById(props.getProperty('SHEET_ID'));
  const lev = JSON.parse(UrlFetchApp.fetch(HIRLEVEL_URL + '?t=' + Date.now(), { muteHttpExceptions: true }).getContentText() || '{}');
  if (!lev.kuldheto || !lev.id || !lev.subject || !lev.html) { Logger.log('Nincs kiküldhető levél.'); return; }
  const naplo = lap_(ss, NAPLO, ['Időpont', 'Levél', 'E-mail']);
  const kapott = {}; naplo.getDataRange().getValues().slice(1).forEach(r => { if (r[1] === lev.id) kapott[String(r[2]).toLowerCase()] = 1; });
  const url = ScriptApp.getService().getUrl();
  let n = 0;
  for (const m of cimzettek_(ss)) {
    if (kapott[m]) continue;
    if (MailApp.getRemainingDailyQuota() < 2) break;          // napi keret: a többiek holnap kapják
    const ki = url + '?leiratkozas=' + encodeURIComponent(m) + '&t=' + token_(m);
    MailApp.sendEmail({ to: m, subject: lev.subject, name: 'Nagyi meséi',
      htmlBody: lev.html + '<hr style="border:0;border-top:1px solid #ddd;margin:24px 0"><p style="font-size:12px;color:#777">Azért kapod ezt a levelet, mert a nagyimesei.netlify.app oldalon értesítést kértél. ' +
        '<a href="' + ki + '">Leiratkozás egy kattintással</a></p>' });
    naplo.appendRow([new Date(), lev.id, m]); n++;
  }
  Logger.log('Kiküldve: ' + n);
}

function leiratkozas_(email, t) {
  email = String(email || '').toLowerCase();
  const ok = email && t === token_(email);
  if (ok) { const ss = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('SHEET_ID'));
    lap_(ss, LEIRATKOZOTT, ['Időpont', 'E-mail']).appendRow([new Date(), email]); }
  return HtmlService.createHtmlOutput('<div style="font:18px system-ui;max-width:520px;margin:60px auto;text-align:center">' +
    (ok ? 'Leiratkoztál, több levelet nem küldünk. Köszönjük, hogy velünk voltál!' : 'A leiratkozó link nem érvényes.') +
    '<p><a href="https://nagyimesei.netlify.app/">Vissza a Nagyi meséi oldalra</a></p></div>');
}
