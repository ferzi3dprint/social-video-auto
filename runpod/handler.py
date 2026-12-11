"""RunPod Serverless handler: megkapja a plan.json-t, GPU-n lerendereli a képkockákat,
és egy zip-et ad vissza base64-ben (rövid videóknál ez belefér; nagyobbnál S3/R2 feltöltés).

Hívás a pipeline-ból: render.backend = "runpod" esetén (lásd README – ez a rész az első
fizetős teszt során lesz élesítve és mérve).
"""
import base64
import io
import json
import os
import subprocess
import tempfile
import zipfile

import runpod


def handler(job):
    inp = job["input"]
    with tempfile.TemporaryDirectory() as td:
        plan_path = os.path.join(td, "plan.json")
        json.dump(inp["plan"], open(plan_path, "w"))
        out = os.path.join(td, "frames")
        subprocess.run(["python3", "pipeline/blender/scene.py", "--plan", plan_path, "--out", out,
                        "--start", str(inp.get("start", 0)), "--end", str(inp.get("end", -1)),
                        "--engine", inp.get("engine", "CYCLES"), "--samples", str(inp.get("samples", 64)),
                        "--res", inp.get("res", "1080x1920")], check=True)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            for f in sorted(os.listdir(out)):
                z.write(os.path.join(out, f), f)
        return {"frames_zip_b64": base64.b64encode(buf.getvalue()).decode()}


runpod.serverless.start({"handler": handler})
