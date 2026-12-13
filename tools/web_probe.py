import json, os, urllib.request
T = os.environ["NETLIFY_TOKEN"].strip()
site, dep = "b670ed08-e17f-45da-afb6-f163d64e674c", "6b1c70460aab104a41e5aca9"
for u in (f"https://api.netlify.com/api/v1/deploys/{dep}/download",
          f"https://api.netlify.com/api/v1/sites/{site}/deploys/{dep}/download",
          f"https://api.netlify.com/api/v1/deploys/{dep}/zip",
          f"https://api.netlify.com/api/v1/deploys/{dep}/files/index.html",
          f"https://api.netlify.com/api/v1/deploys/{dep}"):
    for acc in ("application/zip", "application/vnd.bitballoon.v1.raw", None):
        h = {"Authorization": f"Bearer {T}", "User-Agent": "probe"}
        if acc: h["Accept"] = acc
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60) as r:
                b = r.read(400)
                print(r.status, r.headers.get("content-type"), u.split("/v1/")[1], acc, b[:80])
        except Exception as e:
            print("ERR", str(e)[:40], u.split("/v1/")[1], acc)
