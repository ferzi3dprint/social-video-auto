"""YouTube-csatornaborító (2560×1440): figura-nagyi integet a kinyitott, világító könyv mellett.
A YouTube minden eszközön csak a középső 1546×423-as sávot mutatja biztosan, ezért a lényeg oda kerül.
Használat: python3 pipeline/blender/banner.py <kimenet.png> <szélesség> <magasság> <minták>
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figurine  # noqa: E402
from scene import empty  # noqa: E402

out, W, H, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

book = figurine.build_nagyi_table()
g = figurine.FigGrandma()
# borító-elrendezés: könyv balra (a fedél kifelé nyílik), nagyi középen-balra, jobbra marad hely a szövegnek
g.root.location = (0.06, 0.0, 0.0)
g.root.rotation_euler = (0, 0, math.radians(-8))
book.root.location = (-0.17, 0.1, 0.0)
book.root.rotation_euler = (0, 0, math.radians(10))
# teáscsésze a nagyi jobb oldalára, hogy ne takarja a könyvet
for name in ("saucer", "cup", "tea", "Torus", "Torus.001"):
    o = bpy.data.objects.get(name)
    if o and o.parent is None:
        o.location.x += 0.62
        o.location.y += 0.02
g.animate("wave", 1.0, 0.35, 1.0, 0.35)   # integet, kicsit nyitott szájjal mosolyog
book.animate(1.0, 0.4)                     # kinyitva, kijelző be, fénygyűrű világít
bpy.context.view_layer.update()

cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
bpy.context.collection.objects.link(cam)
cam.location = (0.06, -0.92, 0.15)
tgt = empty("t", (0.06, 0.05, 0.105))
c = cam.constraints.new("TRACK_TO")
c.target = tgt
c.track_axis = "TRACK_NEGATIVE_Z"
c.up_axis = "UP_Y"
cd.lens = 33
cd.dof.use_dof = True
cd.dof.focus_object = empty("f", (-0.02, 0.0, 0.12))
cd.dof.aperture_fstop = 5.6
sc.camera = cam
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
