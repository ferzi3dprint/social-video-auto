"""Az élő Netlify-oldal eredeti fájljainak letöltése (a telepítés ZIP-je) a repóba: web/<site>/"""
import io, json, os, sys, urllib.request, zipfile, shutil
from pathlib import Path

T = os.environ["NETLIFY_TOKEN"].strip()
site, out = sys.argv[1], Path(sys.argv[2])
H = {"Authorization": f"Bearer {T}", "User-Agent": "nagyi-web-pull"}

def get(url, auth=True):
    with urllib.request.urlopen(urllib.request.Request(url, headers=H if auth else {"User-Agent": "x"}), timeout=300) as r:
        return r.read()

s = next(x for x in json.loads(get("https://api.netlify.com/api/v1/sites?per_page=100")) if x["name"] == site)
dep = s["published_deploy"]["id"]
print("site_id:", s["id"], "deploy:", dep)
url = json.loads(get(f"https://api.netlify.com/api/v1/deploys/{dep}/download"))["url"]
z = zipfile.ZipFile(io.BytesIO(get(url, auth=False)))
names = z.namelist()
print("zip fájlok:", len(names))
# ha minden egy közös mappában van, azt levesszük
prefix = os.path.commonprefix(names) if len(names) > 1 else ""
prefix = prefix[: prefix.rfind("/") + 1] if "/" in prefix else ""
if out.exists():
    shutil.rmtree(out)
for n in names:
    if n.endswith("/"):
        continue
    dst = out / n[len(prefix):]
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(z.read(n))
print("kibontva:", sum(1 for _ in out.rglob("*") if _.is_file()), "fájl, előtag:", repr(prefix))
(out.parent / f"{site}.site.json").write_text(json.dumps({"name": site, "site_id": s["id"], "url": s.get("ssl_url"), "deploy": dep}, indent=1) + "\n")
