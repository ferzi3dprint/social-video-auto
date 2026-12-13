"""Az élő Netlify-oldal fájljainak letöltése a repóba (web/<site>/). Egyszeri átköltöztetéshez."""
import json, os, sys, urllib.parse, urllib.request
from pathlib import Path

T = os.environ["NETLIFY_TOKEN"].strip()
site = sys.argv[1]
out = Path(sys.argv[2])
H = {"Authorization": f"Bearer {T}", "User-Agent": "nagyi-web-pull"}

def get(url, accept=None):
    h = dict(H)
    if accept: h["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as r:
        return r.read()

sites = json.loads(get("https://api.netlify.com/api/v1/sites?per_page=100"))
s = next(x for x in sites if x["name"] == site)
print("site_id:", s["id"])
files = json.loads(get(f"https://api.netlify.com/api/v1/sites/{s['id']}/files"))
print("fájlok:", len(files))
import hashlib
bad = 0
for f in files:
    p = f["path"]
    # a fájl tartalma az adott telepítés állandó címéről (ugyanaz, ami élesben fut)
    data = None
    for url, acc in ((f"https://{f['deploy_id']}--{site}.netlify.app{urllib.parse.quote(p)}", None),
                     (f"https://api.netlify.com/api/v1/deploys/{f['deploy_id']}/files/{urllib.parse.quote(p.lstrip('/'))}", "application/vnd.bitballoon.v1.raw")):
        try:
            data = get(url, acc)
            if hashlib.sha1(data).hexdigest() == f["sha"]:
                break
        except Exception as e:
            print("   ", p, "nem érhető el itt:", str(e)[:60])
    if data is None:
        bad += 1
        continue
    if hashlib.sha1(data).hexdigest() != f["sha"]:
        bad += 1
        print("  !! SHA eltérés:", p)
    dst = out / p.lstrip("/")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    print(" ", p, len(data))
print("SHA-eltérés:", bad)
(out.parent / f"{site}.site.json").write_text(json.dumps({"name": site, "site_id": s["id"], "url": s.get("ssl_url")}, indent=1) + "\n")
