/**
 * Weboldal-statisztika végpont (ÖNÁLLÓ Apps Script projekt, nem a rendelésfogadó!).
 * A dashboard (GitHub Actions, pipeline/webstats.py) innen olvassa az oldal eseményeit és rendeléseit.
 * Személyes adat (név, e-mail, telefon, cím, üzenet) NEM megy ki: a fejléc alapján kiszűrjük.
 *
 * Beállítás (egyszer, oldalanként):
 *  1. script.new → illeszd be ezt a fájlt → mentés.
 *  2. Projektbeállítások → Szkripttulajdonságok:
 *       SHEET_ID = a Google Sheet azonosítója (az URL-ben a /d/ és /edit közötti rész)
 *       KEY      = egy hosszú, véletlen jelszó (ugyanez kerül GitHub Secretbe)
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
