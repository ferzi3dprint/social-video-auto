"""Stílusteszt: játékfigura-nagyi asztalon, mellette a könyv, meleg bokeh háttér."""
import math
import sys
import bpy
from mathutils import Vector

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import mat, hexc, sphere, box, cyl, empty, build_book  # noqa

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#120C0A"), 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.3

# --- asztal (fa) + háttér bokeh fények
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat("wood", hexc("#5A3A26"), 0.35))
for i in range(14):
    x = -1.6 + (i * 0.73) % 3.2
    z = 0.25 + (i * 0.37) % 1.1
    c = ["#FFB36B", "#FF8A4C", "#FFD9A0"][i % 3]
    sphere(f"bok{i}", (x, 2.6 + (i % 3) * 0.4, z), (0.05, 0.05, 0.05), mat(f"b{i}", hexc(c), emit=25), None, 12)
# polc/fal sejtetése
box("wall", (0, 3.5, 1), (8, 0.1, 3), mat("wall", hexc("#2A1D17"), 0.9), 0)

# --- játékfigura nagyi (kb. 12 cm magas)
skin = mat("skin", hexc("#E8B48E"), 0.55)
hair = mat("hair", hexc("#D8D3CC"), 0.6)
card = mat("card", hexc("#B8524E"), 0.75)
blouse = mat("blouse", hexc("#F3EBDD"), 0.6)
skirt = mat("skirt", hexc("#4A3F5C"), 0.7)
shoe = mat("shoe", hexc("#3B2A22"), 0.4)
black = mat("eye", hexc("#120D0B"), 0.15)
glint = mat("glint", (1, 1, 1), 0.1, emit=4)
glass = mat("gl", hexc("#8A5A34"), 0.3, metal=0.4)
cheek = mat("ck", hexc("#E58C7E"), 0.6)

R = empty("Fig", (0, 0, 0))
R.rotation_euler = (0, 0, math.radians(-18))
s = 0.12  # skála
def S(v): return tuple(x * s for x in v)

for sd in (-1, 1):
    cyl(f"leg{sd}", S((0.11 * sd, 0, 0.22)), 0.055 * s * 1.0, 0.36 * s, skin, parent=R)
    sphere(f"shoe{sd}", S((0.11 * sd, -0.03, 0.04)), S((0.085, 0.12, 0.05)), shoe, R)
cyl("skirt", S((0, 0, 0.47)), 0.23 * s, 0.26 * s, skirt, parent=R)
box("torso", S((0, 0, 0.75)), S((0.5, 0.34, 0.4)), card, 0.06 * s, R)
box("blouse", S((0, -0.172, 0.77)), S((0.1, 0.02, 0.36)), blouse, 0.01 * s, R)
for i, z in enumerate((0.85, 0.75, 0.65)):
    sphere(f"btn{i}", S((0.08, -0.175, z)), S((0.018, 0.01, 0.018)), mat(f"bt{i}", hexc("#E8A33D"), 0.3), R, 12)
for sd in (-1, 1):
    a = empty(f"sh{sd}", S((0.27 * sd, 0, 0.9)), R)
    a.rotation_euler = (0, math.radians(25 * sd), 0) if sd < 0 else (math.radians(-35), math.radians(-60), 0)
    cyl(f"arm{sd}", S((0, 0, -0.14)), 0.06 * s, 0.28 * s, card, parent=a)
    sphere(f"hand{sd}", S((0, 0, -0.31)), S((0.075, 0.075, 0.075)), skin, a, 24)

H = empty("head", S((0, 0, 1.22)), R)
sphere("face", (0, 0, 0), S((0.36, 0.34, 0.36)), skin, H, 48)
sphere("hair", S((0, 0.05, 0.07)), S((0.375, 0.355, 0.34)), hair, H, 48)
sphere("bun", S((0, 0.1, 0.38)), S((0.15, 0.14, 0.13)), hair, H, 32)
for sd in (-1, 1):
    sphere(f"ear{sd}", S((0.355 * sd, 0.02, -0.02)), S((0.05, 0.035, 0.075)), skin, H, 16)
    sphere(f"eye{sd}", S((0.12 * sd, -0.325, 0.02)), S((0.028, 0.015, 0.04)), black, H, 16)
    sphere(f"gl{sd}", S((0.125 * sd, -0.338, 0.04)), S((0.008, 0.004, 0.01)), glint, H, 8)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.085 * s, minor_radius=0.008 * s,
                                     location=S((0.12 * sd, -0.345, 0.02)), rotation=(math.pi / 2, 0, 0))
    g = bpy.context.object; g.data.materials.append(glass); bpy.ops.object.shade_smooth(); g.parent = H
    g.location = S((0.12 * sd, -0.345, 0.02))
    sphere(f"brow{sd}", S((0.12 * sd, -0.315, 0.15)), S((0.05, 0.012, 0.01)), mat(f"br{sd}", hexc("#8E857C"), 0.7), H, 12)
    sphere(f"cheek{sd}", S((0.2 * sd, -0.27, -0.09)), S((0.05, 0.02, 0.03)), cheek, H, 16)
sphere("nose", S((0, -0.355, -0.06)), S((0.04, 0.035, 0.035)), skin, H, 24)
bpy.ops.mesh.primitive_torus_add(major_radius=0.05 * s, minor_radius=0.009 * s, location=S((0, -0.33, -0.15)),
                                 rotation=(math.radians(80), 0, 0))
m = bpy.context.object; m.data.materials.append(mat("mouth", hexc("#7A3A30"), 0.5)); bpy.ops.object.shade_smooth()
m.scale = (1, 1, 0.5); m.parent = H; m.location = S((0, -0.33, -0.15))
H.rotation_euler = (math.radians(4), math.radians(-6), math.radians(8))

# --- könyv (nagyobb, mint a figura fele)
bk = build_book({"accent": "#E8A33D", "wall": "#000000", "wall2": "#000000", "floor": "#000000",
                 "chair": "#000000", "cardigan": "#000000", "blouse": "#000000", "skin": "#000000",
                 "hair": "#000000", "bg": "#000000"})
bk.scale = (0.55, 0.55, 0.55)
bk.location = (0.115, 0.03, 0.088)
bk.rotation_euler = (math.radians(-6), 0, math.radians(-28))

# --- fények
def area(name, loc, target, power, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = power; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area("key", (-0.5, -0.6, 0.55), (0, 0, 0.12), 35, (1, 0.88, 0.75), 0.5)
area("rim", (0.35, 0.45, 0.4), (0, 0, 0.14), 60, (1, 0.55, 0.25), 0.25)
area("rim2", (-0.4, 0.4, 0.3), (0, 0, 0.12), 25, (1, 0.7, 0.45), 0.2)
area("fill", (0.6, -0.5, 0.2), (0, 0, 0.1), 6, (0.7, 0.8, 1), 0.6)

# --- kamera: alacsony, közeli, sekély mélységélesség
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam)
cam.location = (0.05, -0.55, 0.11)
tgt = empty("t", (0.03, 0, 0.11))
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cd.lens = 60; cd.dof.use_dof = True; cd.dof.focus_object = empty("f", (0, -0.03, 0.15)); cd.dof.aperture_fstop = 1.8
sc.camera = cam
sc.render.filepath = "style_figurine.png"
bpy.ops.render.render(write_still=True)
