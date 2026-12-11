"""Stílusteszt: NER Hősök – Kázmér (vállalkozó) és Átlag Józsi egy irodai asztalon, stadion-makettel.
Kitalált típusfigurák. Futtatás: python3 pipeline/blender/style_ner.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import mat, hexc, sphere, box, cyl, empty  # noqa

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
w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#1C2230"), 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.4


def figure(name, pos, rotz, look, s=0.12, kind="suit", pose=0.0):
    """Egyszerű, stilizált játékfigura. look: színek; kind: suit|casual."""
    R = empty(name, pos)
    R.rotation_euler = (0, 0, math.radians(rotz))
    def S(v): return tuple(x * s for x in v)
    skin = mat(name + "skin", hexc(look["skin"]), 0.55)
    hair = mat(name + "hair", hexc(look["hair"]), 0.6)
    top = mat(name + "top", hexc(look.get("suit") or look.get("jacket")), 0.7)
    shirt = mat(name + "shirt", hexc(look["shirt"]), 0.6)
    pants = mat(name + "pants", hexc("#2A2A30" if kind == "suit" else "#4A5568"), 0.7)
    shoe = mat(name + "shoe", hexc("#1E1612" if kind == "suit" else "#6B4A33"), 0.35)
    for sd in (-1, 1):
        cyl(f"{name}leg{sd}", S((0.1 * sd, 0, 0.24)), 0.075 * s, 0.4 * s, pants, parent=R)
        sphere(f"{name}shoe{sd}", S((0.1 * sd, -0.04, 0.04)), S((0.09, 0.14, 0.05)), shoe, R)
    box(name + "torso", S((0, 0, 0.66)), S((0.52, 0.32, 0.5)), top, 0.07 * s, R)
    box(name + "shirt", S((0, -0.162, 0.74)), S((0.14, 0.02, 0.32)), shirt, 0.01 * s, R)
    if kind == "suit":
        tie = mat(name + "tie", hexc(look["tie"]), 0.35, metal=0.3)
        box(name + "tie", S((0, -0.175, 0.72)), S((0.05, 0.015, 0.26)), tie, 0.005 * s, R)
        box(name + "belt", S((0, 0, 0.44)), S((0.53, 0.33, 0.04)), mat(name + "belt", hexc("#3B2A22"), 0.4), 0.01 * s, R)
    for sd in (-1, 1):
        a = empty(f"{name}sh{sd}", S((0.29 * sd, 0, 0.84)), R)
        if sd == 1:
            a.rotation_euler = (math.radians(-pose), math.radians(-25 - pose * 0.5), 0)
        else:
            a.rotation_euler = (0, math.radians(15), 0)
        cyl(f"{name}arm{sd}", S((0, 0, -0.15)), 0.068 * s, 0.3 * s, top, parent=a)
        sphere(f"{name}hand{sd}", S((0, 0, -0.33)), S((0.075, 0.075, 0.075)), skin, a, 24)
    if kind == "suit":  # aranyóra
        sphere(name + "watch", S((0.31, -0.02, 0.53)), S((0.04, 0.04, 0.02)),
               mat(name + "gold", hexc("#D4AF37"), 0.2, metal=1.0), R, 16)
    H = empty(name + "head", S((0, 0, 1.2)), R)
    sphere(name + "face", (0, 0, 0), S((0.36, 0.34, 0.37)), skin, H, 48)
    if kind == "suit":  # hátrazselézett haj
        sphere(name + "hair", S((0, 0.07, 0.12)), S((0.375, 0.34, 0.3)), hair, H, 48)
    else:  # rövid, kopaszodó
        sphere(name + "hair", S((0, 0.12, 0.02)), S((0.37, 0.28, 0.3)), hair, H, 48)
    black = mat(name + "eye", hexc("#120D0B"), 0.15)
    glint = mat(name + "gl", (1, 1, 1), 0.1, emit=4)
    for sd in (-1, 1):
        sphere(f"{name}ear{sd}", S((0.36 * sd, 0.02, -0.02)), S((0.05, 0.035, 0.075)), skin, H, 16)
        sphere(f"{name}eye{sd}", S((0.12 * sd, -0.33, 0.03)), S((0.028, 0.015, 0.04)), black, H, 16)
        sphere(f"{name}glt{sd}", S((0.125 * sd, -0.344, 0.05)), S((0.008, 0.004, 0.01)), glint, H, 8)
        b = sphere(f"{name}brow{sd}", S((0.12 * sd, -0.32, 0.15)), S((0.055, 0.013, 0.012)), hair, H, 12)
        b.rotation_euler = (0, math.radians(-12 * sd if kind == "suit" else 10 * sd), 0)
    sphere(name + "nose", S((0, -0.36, -0.05)), S((0.045, 0.04, 0.04)), skin, H, 24)
    mouth = mat(name + "mouth", hexc("#6A2E26"), 0.5)
    if kind == "suit":  # széles vigyor
        bpy.ops.mesh.primitive_torus_add(major_radius=0.09 * s, minor_radius=0.012 * s,
                                         location=S((0, -0.3, -0.12)), rotation=(math.radians(100), 0, 0))
        m = bpy.context.object; m.data.materials.append(mouth); bpy.ops.object.shade_smooth()
        m.scale = (1, 0.6, 1); m.parent = H; m.location = S((0, -0.3, -0.12))
        # csak az alsó fél látsszon: felső felét elrejti a fej
    else:  # gyanakvó, egyenes száj
        sphere(name + "mouth", S((0, -0.335, -0.15)), S((0.06, 0.012, 0.01)), mouth, H, 16)
    H.rotation_euler = (math.radians(-4), 0, math.radians(6 if kind == "suit" else -10))
    return R


# --- iroda-asztal: sötét fa, stadion-makett, pályázati dosszié-halom, kávésbögre, aranytál
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat("desk", hexc("#3E2A1E"), 0.3))
# stadion-makett
st = mat("stadium", hexc("#E9E6E0"), 0.5)
bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.028, location=(0.2, 0.32, 0.025))
t = bpy.context.object; t.scale = (1.3, 1, 0.9); t.data.materials.append(st); bpy.ops.object.shade_smooth()
cyl("pitch", (0.2, 0.32, 0.01), 0.085, 0.006, mat("grass", hexc("#3F8A4A"), 0.6), verts=48)
bpy.context.object.scale = (1.3, 1, 1)
# dosszié-halom
for i in range(6):
    c = ["#C9A54A", "#E9E6E0", "#B8524E"][i % 3]
    box(f"doc{i}", (-0.27, 0.26, 0.006 + i * 0.012), (0.14, 0.1, 0.011), mat(f"doc{i}", hexc(c), 0.7), 0.002)
    bpy.context.object.rotation_euler = (0, 0, math.radians((i * 7) % 15 - 7))
bpy.ops.object.text_add(location=(-0.27, 0.26, 0.08))
tx = bpy.context.object; tx.data.body = "NYERT"; tx.data.align_x = "CENTER"; tx.data.size = 0.03
tx.data.extrude = 0.002; tx.rotation_euler = (math.radians(70), 0, math.radians(-8))
tx.data.materials.append(mat("stamp", hexc("#C0392B"), 0.4))
# bögre
cyl("mug", (0.05, 0.42, 0.035), 0.03, 0.07, mat("mug", hexc("#F3EBDD"), 0.3), verts=32)
# háttér: reluxás ablak + városi bokeh
box("wall", (0, 1.4, 1), (8, 0.1, 3), mat("wallo", hexc("#2B3243"), 0.9), 0)
for i in range(10):
    box(f"blind{i}", (0.1, 1.33, 0.25 + i * 0.07), (1.1, 0.01, 0.035), mat("blind", hexc("#D9D4CA"), 0.6, emit=0.6), 0)
for i in range(12):
    x = -0.6 + (i * 0.37) % 1.3
    z = 0.15 + (i * 0.29) % 0.9
    sphere(f"city{i}", (x, 1.25, z), (0.02, 0.02, 0.02),
           mat(f"c{i}", hexc(["#FFB36B", "#9EC5FF", "#FFD9A0"][i % 3]), emit=14), None, 12)

figure("Kazmer", (0.05, -0.02, 0.0), -20,
       {"suit": "#2F3B52", "shirt": "#F3EBDD", "tie": "#C9A54A", "skin": "#E8B48E", "hair": "#3B2A22"},
       kind="suit", pose=70)
figure("Jozsi", (-0.12, 0.0, 0.0), 30,
       {"jacket": "#6B7F5A", "shirt": "#D8CBB0", "skin": "#E3AE88", "hair": "#8C7A66"},
       kind="casual", s=0.105)


def area(name, loc, target, power, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = power; l.data.color = color; l.data.size = size
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area("key", (-0.45, -0.6, 0.55), (0, 0, 0.12), 16, (1, 0.9, 0.8), 0.5)
area("rim", (0.4, 0.5, 0.4), (0, 0, 0.14), 45, (0.6, 0.75, 1.0), 0.25)
area("rim2", (-0.4, 0.45, 0.35), (0, 0, 0.12), 25, (1, 0.7, 0.4), 0.2)
area("fill", (0.6, -0.5, 0.2), (0, 0, 0.1), 3, (0.8, 0.85, 1), 0.6)

cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); bpy.context.collection.objects.link(cam)
cam.location = (-0.03, -0.46, 0.12)
tgt = empty("t", (-0.03, 0.05, 0.095))
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cd.lens = 40; cd.dof.use_dof = True; cd.dof.focus_object = empty("f", (-0.03, -0.01, 0.13)); cd.dof.aperture_fstop = 2.8
sc.camera = cam
sc.render.filepath = os.path.abspath("style_ner.png")
bpy.ops.render.render(write_still=True)
