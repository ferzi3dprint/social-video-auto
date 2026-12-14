"""Weboldal-kezelés: előnézet a GitHub Pages-en → Telegram Mehet → élesítés a Netlifyra (kész fájlok, build nélkül).

Forrás:      web/<site>/            (pl. web/nagyimesei/)
Előnézet:    https://ferzi3dprint.github.io/social-video-auto/web/<site>/   (noindex)
Állapot:     web/<site>.state.json  {"pending": ver, "live": ver}
Netlify:     web/<site>.site.json   {"site_id": ...}   + NETLIFY_AUTO_TOKEN secret

Parancsok:   python -m pipeline.web preview <site>
             python -m pipeline.web deploy <site> <ver>      (kézi élesítés)
"""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
REPO = os.getenv("GITHUB_REPOSITORY", "ferzi3dprint/social-video-auto")
NETLIFY = "https://api.netlify.com/api/v1"
SKIP = {".DS_Store"}


def files(site):
    d = WEB / site
    return sorted(p for p in d.rglob("*") if p.is_file() and p.name not in SKIP)


def version(site):
    h = hashlib.sha1()
    for p in files(site):
        h.update(str(p.relative_to(WEB / site)).encode())
        h.update(hashlib.sha1(p.read_bytes()).digest())
    return h.hexdigest()[:8]


def _state(site):
    p = WEB / f"{site}.state.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _save_state(site, st):
    (WEB / f"{site}.state.json").write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n")


def preview_url(site):
    owner, name = REPO.split("/")
    return f"https://{owner}.github.io/{name}/web/{site}/"


def _tg(text, buttons=None):
    tok, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (tok and chat):
        print("[web] Telegram nincs beállítva:", text)
        return
    body = {"chat_id": chat, "text": text, "disable_web_page_preview": True}
    if buttons:
        body["reply_markup"] = {"inline_keyboard": buttons}
    requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json=body, timeout=60).raise_for_status()


# ---------- előnézet ----------

def _git(args, cwd, token):
    auth = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    r = subprocess.run(["git", "-c", f"http.extraheader=AUTHORIZATION: basic {auth}", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).replace(token, "***")[:400])
    return r


def publish_preview(site):
    """A web/<site> másolata a gh-pages ág web/<site>/ mappájába (a többi tartalom, pl. a dashboard, marad)."""
    token = os.environ.get("GH_TOKEN") or os.environ["GITHUB_TOKEN"]
    work = Path(tempfile.mkdtemp(prefix="pages_"))
    _git(["clone", "-q", "--depth", "1", "-b", "gh-pages", f"https://github.com/{REPO}.git", "."], work, token)
    dst = work / "web" / site
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(WEB / site, dst)
    for p in dst.rglob("*.html"):  # az előnézet ne kerüljön be a keresőkbe
        t = p.read_text(encoding="utf-8", errors="ignore")
        if 'name="robots"' in t:   # az éles oldal index,follow-ját az előnézetben noindexre cseréljük
            t = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, nofollow">', t, flags=re.I)
        else:
            t = re.sub(r"(<head[^>]*>)", r'\1<meta name="robots" content="noindex, nofollow">', t, count=1, flags=re.I)
        p.write_text(t, encoding="utf-8")
    _git(["add", "-A"], work, token)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=work).returncode == 0:
        print("[web] előnézet változatlan")
        return
    _git(["-c", "user.name=web-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-q", "-m", f"Előnézet: {site}"], work, token)
    for i in range(3):
        try:
            _git(["push", "-q", "origin", "HEAD:gh-pages"], work, token)
            return
        except RuntimeError:
            _git(["pull", "-q", "--rebase", "origin", "gh-pages"], work, token)
    raise RuntimeError("gh-pages push sikertelen")


def preview(site):
    ver = version(site)
    st = _state(site)
    publish_preview(site)
    if st.get("live") == ver:
        print("[web] ez a verzió már él, nincs mit jóváhagyni:", ver)
        return
    st.update(pending=ver, previewed_at=time.strftime("%Y-%m-%d %H:%M"))
    _save_state(site, st)
    url = preview_url(site)
    _tg(f"🌐 Weboldal-módosítás: {site}\nElőnézet: {url}\n(verzió {ver}; az előnézet frissülése 1–2 perc)\n\n"
        f"Ha jó, nyomd meg a 🌐 Élesítés gombot, és felmegy a Netlifyra.",
        [[{"text": "👀 Előnézet", "url": url}],
         [{"text": "🌐 Élesítés", "callback_data": f"web:ok:{site}:{ver}"},
          {"text": "❌ Nem kell", "callback_data": f"web:no:{site}:{ver}"}]])
    print("[web] előnézet kész:", url, ver)


# ---------- élesítés ----------

def deploy(site, ver):
    cur = version(site)
    if ver != cur:
        _tg(f"⚠️ {site}: a jóváhagyott verzió ({ver}) már nem a legfrissebb ({cur}) – nem élesítem. A legújabb előnézetet hagyd jóvá.")
        return False
    meta = json.loads((WEB / f"{site}.site.json").read_text())
    tok = os.environ["NETLIFY_AUTO_TOKEN"].strip()
    H = {"Authorization": f"Bearer {tok}"}
    live = requests.get(f"{NETLIFY}/sites/{meta['site_id']}", headers=H, timeout=60).json()
    funcs = ((live.get("published_deploy") or {}).get("available_functions") or [])
    if funcs:  # a ZIP-es feltöltés elvinné a függvényeket – ilyenkor inkább megállunk
        _tg(f"⚠️ {site}: az élő oldalnak Netlify-függvényei vannak ({len(funcs)} db), ezeket a ZIP-feltöltés törölné. Nem élesítettem.")
        return False
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files(site):
            z.write(p, str(p.relative_to(WEB / site)))
    r = requests.post(f"{NETLIFY}/sites/{meta['site_id']}/deploys", headers={**H, "Content-Type": "application/zip"},
                      data=buf.getvalue(), timeout=600)
    r.raise_for_status()
    dep = r.json()
    for _ in range(60):
        state = requests.get(f"{NETLIFY}/deploys/{dep['id']}", headers=H, timeout=60).json().get("state")
        if state in ("ready", "error"):
            break
        time.sleep(5)
    if state != "ready":
        _tg(f"⛔️ {site}: a Netlify-telepítés nem sikerült (állapot: {state}).")
        return False
    st = _state(site)
    st.update(live=ver, pending=None, deployed_at=time.strftime("%Y-%m-%d %H:%M"))
    _save_state(site, st)
    n = indexnow(site, meta)
    _tg(f"✅ {site} élesítve: {live.get('ssl_url') or live.get('url')}\n(verzió {ver})" + (f"\n🔎 {n} oldal beküldve a keresőknek (IndexNow)" if n else ""))
    print("[web] élesítve", site, ver)
    return True


def indexnow(site, meta):
    """Élesítés után szól a keresőknek (Bing, Yandex, Seznam, Naver… – IndexNow), hogy friss tartalom van.
    Kell hozzá: web/<site>.site.json → "indexnow_key", és web/<site>/<kulcs>.txt (a kulcs maga). A Google a sitemap.xml-ből és a Search Console-ból dolgozik."""
    key, url = meta.get("indexnow_key"), (meta.get("url") or "").rstrip("/")
    sm = WEB / site / "sitemap.xml"
    if not key or not url or not sm.exists() or not (WEB / site / f"{key}.txt").exists():
        return 0
    import re as _re
    urls = _re.findall(r"<loc>([^<]+)</loc>", sm.read_text(encoding="utf-8"))
    host = url.split("//", 1)[-1]
    try:
        r = requests.post("https://api.indexnow.org/indexnow", json={"host": host, "key": key, "keyLocation": f"{url}/{key}.txt",
                                                                     "urlList": urls[:10000]}, timeout=60)
        print("[web] IndexNow:", r.status_code, len(urls))
        return len(urls) if r.status_code in (200, 202) else 0
    except Exception as e:
        print("[web] IndexNow hiba:", e)
        return 0


def handle(decisions):
    """Telegram-döntések: ['web:ok:<site>:<ver>', 'web:no:<site>:<ver>']"""
    for d in decisions:
        _, act, site, ver = (d.split(":") + ["", "", "", ""])[:4]
        if not (site and ver and (WEB / site).is_dir()):
            continue
        st = _state(site)
        if st.get("pending") != ver:
            print("[web] régi vagy már feldolgozott döntés:", d)
            continue
        if act == "ok":
            try:
                deploy(site, ver)
            except Exception as e:
                _tg(f"⛔️ {site}: élesítési hiba: {str(e)[:300]}")
        elif act == "no":
            st.update(pending=None)
            _save_state(site, st)
            _tg(f"🗑 {site}: a módosítás nem megy élesbe (verzió {ver}).")


if __name__ == "__main__":
    cmd, site = sys.argv[1], sys.argv[2]
    if cmd == "preview":
        preview(site)
    elif cmd == "deploy":
        deploy(site, sys.argv[3])
