import sys, math, os
sys.path.insert(0, "/home/claude/social-video-auto/pipeline/blender")
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
from scene import hexc
import figurine as F
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = int(os.environ.get("SAMPLES", "48")); sc.cycles.use_denoising = True
sc.render.resolution_x = 1080; sc.render.resolution_y = 1350
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.02, 0.05, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.4
fig = F.Figure("csongor", loc=(0, 0, 0), rot_deg=float(os.environ.get("ROT", "-12")))
def area(loc, en, size, col):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.size = size; l.data.energy = en; l.data.color = col
    l.rotation_euler = (Vector((0, 0, 0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area((0.25, -0.45, 0.4), 14, 0.35, (1, 0.97, 0.92))
area((-0.35, -0.2, 0.25), 5, 0.3, (0.85, 0.9, 1))
area((0.0, 0.35, 0.3), 9, 0.25, (0.6, 0.75, 1))
bpy.ops.object.camera_add(location=(0.05, -0.62, 0.17)); c = bpy.context.object
c.rotation_euler = (Vector((0, 0, 0.115)) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = 70
sc.camera = c
sc.render.filepath = sys.argv[-1]
bpy.ops.render.render(write_still=True)
