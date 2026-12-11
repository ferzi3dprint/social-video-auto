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
w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#3A2A20"), 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.3

# --- Nagyi sarka: fa asztal, csipketerítő, teáscsésze, sütis tányér, fonal, virág, fotó, ablak
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
wood = mat("wood", hexc("#6B4429"), 0.4)
bpy.context.object.data.materials.append(wood)
cyl("doily", (0.02, 0.02, 0.0015), 0.17, 0.002, mat("lace", hexc("#F4ECDD"), 0.8), verts=24)
for i in range(24):
    a = i / 24 * 2 * math.pi
    sphere(f"lace{i}", (0.02 + 0.17 * math.cos(a), 0.02 + 0.17 * math.sin(a), 0.002), (0.018, 0.018, 0.002),
           mat("lace2", hexc("#F4ECDD"), 0.8) if i == 0 else bpy.data.materials["lace2"], None, 12)
# teáscsésze + csészealj
cup = mat("cup", hexc("#F6F1E7"), 0.25)
rim = mat("cuprim", hexc("#C9A54A"), 0.3, metal=0.8)
cyl("saucer", (-0.13, 0.0, 0.004), 0.055, 0.006, cup, verts=48)
cyl("cup", (-0.13, 0.0, 0.03), 0.032, 0.045, cup, verts=48)
bpy.ops.mesh.primitive_torus_add(major_radius=0.032, minor_radius=0.003, location=(-0.13, 0.0, 0.0525))
bpy.context.object.data.materials.append(rim); bpy.ops.object.shade_smooth()
cyl("tea", (-0.13, 0.0, 0.048), 0.029, 0.004, mat("tea", hexc("#7A3E16"), 0.1), verts=32)
bpy.ops.mesh.primitive_torus_add(major_radius=0.014, minor_radius=0.004, location=(-0.165, 0.0, 0.032), rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(cup); bpy.ops.object.shade_smooth()
# sütis tányér
cyl("plate", (-0.02, 0.2, 0.004), 0.06, 0.006, cup, verts=48)
cookie = mat("cookie", hexc("#C8894A"), 0.7)
for i, (x, y) in enumerate([(-0.035, 0.19), (0.0, 0.21), (-0.02, 0.225)]):
    cyl(f"cookie{i}", (x, y, 0.011 + i * 0.006), 0.022, 0.007, cookie, verts=24)
# fonalgombolyag kötőtűkkel
yarn = mat("yarn", hexc("#C9605A"), 0.9)
sphere("yarn", (-0.17, 0.2, 0.035), (0.035, 0.035, 0.035), yarn, None, 24)
needle = mat("needle", hexc("#D9C28A"), 0.3)
cyl("n1", (-0.17, 0.2, 0.05), 0.0025, 0.13, needle, rot=(0.4, 0.9, 0), verts=8)
cyl("n2", (-0.17, 0.2, 0.05), 0.0025, 0.13, needle, rot=(-0.4, 0.8, 0.3), verts=8)
# váza virággal
cyl("vase", (0.1, 0.33, 0.05), 0.03, 0.1, mat("vase", hexc("#5E8C8A"), 0.3), verts=32)
for i, c in enumerate(["#F2B134", "#E86A5B", "#F4E1D2"]):
    cyl(f"stem{i}", (0.09 + i * 0.012, 0.33, 0.13), 0.002, 0.08, mat(f"st{i}", hexc("#4E7A3A"), 0.6), verts=6)
    sphere(f"fl{i}", (0.09 + i * 0.012 - 0.006 + 0.012 * (i % 2), 0.33, 0.175 + 0.01 * i), (0.022, 0.022, 0.016), mat(f"fl{i}", hexc(c), 0.6), None, 16)
# fotó kerettel
box("photoframe", (-0.08, 0.36, 0.07), (0.1, 0.012, 0.13), mat("pfr", hexc("#8A5A34"), 0.4), 0.003)
box("photo", (-0.08, 0.3535, 0.07), (0.08, 0.002, 0.105), mat("photo", hexc("#B89B7A"), 0.8), 0)
# háttér: fal, ablak függönnyel, meleg lámpák (bokeh)
box("wall", (0, 1.4, 1), (8, 0.1, 3), mat("wall", hexc("#9C7458"), 0.9), 0)
box("win", (-0.45, 1.34, 0.55), (0.55, 0.02, 0.7), mat("winl", hexc("#FFE9C4"), 0.2, emit=1.8), 0)
for sd in (-1, 1):
    box(f"curt{sd}", (-0.45 + 0.33 * sd, 1.3, 0.55), (0.14, 0.03, 0.85), mat(f"cu{sd}", hexc("#B8524E"), 0.9), 0.02)
for i in range(9):
    x = 0.15 + (i * 0.29) % 0.9
    z = 0.2 + (i * 0.37) % 0.8
    sphere(f"bok{i}", (x, 1.25, z), (0.025, 0.025, 0.025), mat(f"b{i}", hexc(["#FFB36B", "#FFD9A0"][i % 2]), emit=10), None, 12)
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
bk.location = (0.115, 0.03, 0.09)
bk.rotation_euler = (math.radians(-6), 0, math.radians(-28))

# --- fények
def area(name, loc, target, power, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = power; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area("key", (-0.5, -0.6, 0.55), (0, 0, 0.12), 14, (1, 0.88, 0.75), 0.5)
area("rim", (0.35, 0.45, 0.4), (0, 0, 0.14), 40, (1, 0.7, 0.45), 0.25)
area("rim2", (-0.4, 0.4, 0.3), (0, 0, 0.12), 25, (1, 0.7, 0.45), 0.2)
area("fill", (0.6, -0.5, 0.2), (0, 0, 0.1), 3, (0.7, 0.8, 1), 0.6)

# --- kamera: alacsony, közeli, sekély mélységélesség
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam)
cam.location = (0.0, -0.5, 0.17)
tgt = empty("t", (0.0, 0.1, 0.09))
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cd.lens = 32; cd.dof.use_dof = True; cd.dof.focus_object = empty("f", (0, -0.03, 0.15)); cd.dof.aperture_fstop = 2.8
sc.camera = cam
sc.render.filepath = "style_nagyi_set.png"
bpy.ops.render.render(write_still=True)
