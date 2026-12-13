"""Statisztika-dashboard: egy HTML + (jelszóval titkosított) adatfájl a repó gh-pages ágára.
Ugyanaz a megoldás, mint a piaci és a Tippmix dashboardnál: AES-256-GCM, PBKDF2-SHA256, a böngésző Web Cryptóval fejt vissza.
Jelszó: DASHBOARD_PASSWORD secret (ha nincs megadva, nyílt oldal)."""
import base64
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, "dashboard_tpl", "index.html")
KDF = os.path.join(ROOT, "stats", "dashboard_kdf.json")
ITER = 600000


def _salt():
    if os.path.exists(KDF):
        d = json.load(open(KDF))
        if d.get("iterations") == ITER:
            return base64.b64decode(d["salt"])
    s = os.urandom(16)
    os.makedirs(os.path.dirname(KDF), exist_ok=True)
    json.dump({"salt": base64.b64encode(s).decode(), "iterations": ITER}, open(KDF, "w"))
    return s


def encrypt(obj, pw):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    salt = _salt()
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "iterations": ITER, "salt": b(salt), "iv": b(iv), "ct": b(ct)}


def build(data, out, pw=None):
    os.makedirs(out, exist_ok=True)
    html = open(TEMPLATE, encoding="utf-8").read()
    if pw:
        json.dump(encrypt(data, pw), open(os.path.join(out, "data.enc.json"), "w"))
    else:
        html = html.replace("/*PLAIN_DATA*/", "window.PLAIN_DATA = " + json.dumps(data, ensure_ascii=False) + ";")
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(html)
    open(os.path.join(out, ".nojekyll"), "w").close()
    return out


def build_and_publish(data, cfg):
    repo = os.getenv("GITHUB_REPOSITORY", "ferzi3dprint/social-video-auto")
    owner, name = repo.split("/")
    url = f"https://{owner}.github.io/{name}/"
    pw = os.getenv("DASHBOARD_PASSWORD")
    out = build(data, tempfile.mkdtemp(prefix="dash_"), pw)
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token or os.getenv("DRY_RUN") == "1":
        print("[dashboard] helyi build:", out)
        return url
    auth = base64.b64encode(f"x-access-token:{token}".encode()).decode()

    def git(*a):
        r = subprocess.run(["git", "-c", f"http.extraheader=AUTHORIZATION: basic {auth}", *a], cwd=out, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError((r.stderr or r.stdout).replace(token, "***")[:300])
    # a gh-pages ág web/ mappáját (weboldal-előnézetek, pipeline/web.py) megtartjuk
    try:
        keep = tempfile.mkdtemp(prefix="keep_")
        subprocess.run(["git", "-c", f"http.extraheader=AUTHORIZATION: basic {auth}", "clone", "-q", "--depth", "1", "-b", "gh-pages",
                        f"https://github.com/{repo}.git", keep], capture_output=True, text=True, timeout=300)
        if os.path.isdir(os.path.join(keep, "web")):
            import shutil
            shutil.copytree(os.path.join(keep, "web"), os.path.join(out, "web"), dirs_exist_ok=True)
    except Exception as e:
        print("[dashboard] web/ megtartása nem sikerült:", e)
    try:
        git("init", "-q", "-b", "gh-pages")
        git("add", "-A")
        git("-c", "user.name=dashboard-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-q", "-m", "Dashboard frissítés")
        git("push", "-q", "--force", f"https://github.com/{repo}.git", "HEAD:gh-pages")
        print("[dashboard] közzétéve:", url, "(jelszóval)" if pw else "(jelszó nélkül)")
    except Exception as e:
        print("[dashboard] közzététel sikertelen:", e)
    return url
