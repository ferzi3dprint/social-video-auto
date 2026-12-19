"""Blender jelenet-építő és renderelő (bpy modulként fut, GUI nélkül).

Használat:
  python3 pipeline/blender/scene.py --plan work/x/plan.json --out work/x/frames \
      --start 0 --end 359 --engine CYCLES --samples 16 --res 1080x1920

A plan.json-t a pipeline/main.py készíti: fps, képkockaszám, beatek (shot/action),
szájnyitás-görbe, sorozat beállításai. Minden mozgás determinisztikus, így a
képkocka-tartomány több gépre szétosztható (párhuzamos render).
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

# ----------------------------------------------------------------- segédek

def mat(name, color, rough=0.55, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def hexc(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def sphere(name, loc, scale, material, parent=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
        o.location = loc
    return o


def box(name, loc, size, material, bevel=0.02, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 4
        bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
        o.location = loc
    return o


def cyl(name, loc, r, depth, material, rot=(0, 0, 0), parent=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
        o.location = loc
    return o


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t

# ----------------------------------------------------------------- paletták

PALETTES = {
    "warm": dict(wall="#E9C9A6", wall2="#C98F6B", floor="#8A5A3C", chair="#3E7C7B",
                 cardigan="#C76B6B", blouse="#F6EFE6", skin="#F2C3A0", hair="#D9D6D2",
                 accent="#E8A33D", bg="#2B1E18"),
    "bold": dict(wall="#FFD23F", wall2="#EE4266", floor="#3BCEAC", chair="#540D6E",
                 cardigan="#EE4266", blouse="#FFFFFF", skin="#F2C3A0", hair="#E0E0E0",
                 accent="#0EAD69", bg="#1B1B2F"),
    "clean": dict(wall="#EDEDED", wall2="#D6D6D6", floor="#CFCFCF", chair="#999999",
                  cardigan="#888888", blouse="#FFFFFF", skin="#F2C3A0", hair="#DDDDDD",
                  accent="#E8A33D", bg="#101010"),
}

# ----------------------------------------------------------------- karakter

class Grandma:
    def __init__(self, P):
        C = {k: hexc(v) for k, v in P.items()}
        self.C = C
        m_card = mat("cardigan", C["cardigan"], 0.8)
        m_blouse = mat("blouse", C["blouse"], 0.6)
        m_skin = mat("skin", C["skin"], 0.45)
        m_hair = mat("hair", C["hair"], 0.7)
        m_white = mat("eyewhite", (0.95, 0.95, 0.95), 0.25)
        m_pupil = mat("pupil", (0.03, 0.025, 0.02), 0.15)
        m_glass = mat("glasses", hexc("#7A4B2A"), 0.3, metal=0.3)
        m_mouth = mat("mouth", hexc("#5A1A1E"), 0.5)
        m_cheek = mat("cheek", hexc("#EE8F86"), 0.6)
        m_nose = mat("nose", hexc("#EDAD8C"), 0.45)
        m_button = mat("btn", C["accent"], 0.35)
        m_brow = mat("brow", hexc("#9A928A"), 0.7)

        self.root = empty("GrandmaRoot", (0, 0, 0))
        self.torso = empty("Torso", (0, 0, 0.35), self.root)
        sphere("Body", (0, 0, 0.28), (0.44, 0.34, 0.5), m_card, self.torso)
        sphere("Blouse", (0, -0.2, 0.6), (0.16, 0.1, 0.14), m_blouse, self.torso)
        for i, z in enumerate((0.46, 0.3, 0.14)):
            sphere(f"Btn{i}", (0, -0.335, z), (0.025, 0.012, 0.025), m_button, self.torso, 16)

        self.head = empty("Head", (0, -0.02, 0.72), self.torso)
        H = self.head
        sphere("Face", (0, 0, 0.24), (0.29, 0.27, 0.3), m_skin, H)
        sphere("HairCap", (0, 0.06, 0.29), (0.31, 0.29, 0.3), m_hair, H)
        sphere("Bun", (0, 0.13, 0.56), (0.14, 0.13, 0.12), m_hair, H)
        for s in (-1, 1):
            sphere(f"Curl{s}", (0.27 * s, -0.02, 0.24), (0.07, 0.08, 0.09), m_hair, H, 16)
            sphere(f"Ear{s}", (0.29 * s, 0.02, 0.2), (0.04, 0.03, 0.06), m_skin, H, 16)
            sphere(f"Cheek{s}", (0.165 * s, -0.215, 0.13), (0.055, 0.03, 0.04), m_cheek, H, 16)

        self.eyes, self.brows = [], []
        for s in (-1, 1):
            e = empty(f"Eye{s}", (0.1 * s, -0.25, 0.28), H)
            sphere(f"EyeW{s}", (0, 0, 0), (0.055, 0.03, 0.06), m_white, e, 24)
            sphere(f"Pupil{s}", (0, -0.03, -0.005), (0.028, 0.012, 0.032), m_pupil, e, 16)
            self.eyes.append(e)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.08, minor_radius=0.009,
                                             location=(0.1 * s, -0.285, 0.28), rotation=(math.pi / 2, 0, 0))
            g = bpy.context.object
            g.data.materials.append(m_glass)
            bpy.ops.object.shade_smooth()
            g.parent = H
            g.location = (0.1 * s, -0.285, 0.28)
            b = sphere(f"Brow{s}", (0.1 * s, -0.27, 0.4), (0.055, 0.012, 0.011), m_brow, H, 16)
            b.rotation_euler = (0, 0.15 * s, 0)
            self.brows.append(b)
        cyl("Bridge", (0, -0.29, 0.29), 0.007, 0.05, m_glass, (0, math.pi / 2, 0), H, 12)
        sphere("Nose", (0, -0.29, 0.19), (0.05, 0.045, 0.045), m_nose, H, 24)
        self.mouth = sphere("Mouth", (0, -0.255, 0.075), (0.065, 0.02, 0.014), m_mouth, H, 24)

        # karok: a vállból lefelé (-Z) nyúlnak, a váll empty forgat
        self.shoulders = {}
        for side, s in (("L", 1), ("R", -1)):
            sh = empty(f"Shoulder{side}", (0.36 * s, -0.02, 0.52), self.torso)
            cyl(f"Arm{side}", (0, 0, -0.2), 0.075, 0.4, m_card, parent=sh)
            sphere(f"Sleeve{side}", (0, 0, -0.4), (0.08, 0.08, 0.05), m_blouse, sh, 16)
            sphere(f"Hand{side}", (0, 0, -0.47), (0.07, 0.06, 0.075), m_skin, sh, 24)
            self.shoulders[side] = sh

    REST = dict(L=(-0.55, -0.15), R=(-0.55, 0.15))

    def pose(self, action, k, t):
        """Kar-pózok (rot_x, rot_y) akciónként; k = beat-ba lépés simított súlya."""
        L, R = list(self.REST["L"]), list(self.REST["R"])
        lift = 0.0
        brow = 0.0
        lean = 0.0
        if action == "wave":
            L = [lerp(L[0], -0.25, k), lerp(L[1], -2.45 + 0.28 * math.sin(t * 11), k)]
            brow = 0.02 * k
        elif action == "shrug":
            L = [lerp(L[0], -0.9, k), lerp(L[1], -0.75, k)]
            R = [lerp(R[0], -0.9, k), lerp(R[1], 0.75, k)]
            lift = 0.05 * k * (0.6 + 0.4 * math.sin(t * 3))
            brow = 0.03 * k
        elif action == "show_product":
            R = [lerp(R[0], -1.25, k), lerp(R[1], -0.25, k)]
            L = [lerp(L[0], -1.1, k), lerp(L[1], 0.2, k)]
            brow = 0.025 * k
        elif action == "lean_in":
            lean = 0.18 * k
            brow = 0.035 * k
            R = [lerp(R[0], -0.9, k), lerp(R[1], 0.5, k)]
        elif action == "point":
            R = [lerp(R[0], -1.45, k), lerp(R[1], 0.1, k)]
        elif action == "laugh":
            lean = -0.08 * k
            lift = 0.03 * k * abs(math.sin(t * 9))
        else:  # talk: apró beszéd-gesztusok
            R = [R[0] - 0.25 * k * (0.5 + 0.5 * math.sin(t * 2.3)), R[1] + 0.15 * k]
        return L, R, lift, brow, lean

# ----------------------------------------------------------------- termék (Nagyi meséi könyv-doboz)

def build_book(P):
    C = {k: hexc(v) for k, v in P.items()}
    root = empty("BookRoot", (0, 0, 0))
    m_cover = mat("bone", hexc("#EFE6D6"), 0.45)
    m_spine = mat("spine", hexc("#B07A4F"), 0.5)
    m_btn = mat("bigbtn", C["accent"], 0.3)
    m_dot = mat("dots", hexc("#6B5B4E"), 0.6)
    box("Cover", (0, 0, 0), (0.24, 0.06, 0.32), m_cover, 0.012, root)
    cyl("Spine", (-0.108, -0.026, 0), 0.016, 0.31, m_spine, parent=root, verts=16)
    cyl("BigButton", (0.0, -0.032, -0.03), 0.05, 0.02, m_btn, (math.pi / 2, 0, 0), root)
    for i in range(5):
        for j in range(2):
            sphere(f"Spk{i}{j}", (-0.05 + i * 0.025, -0.031, -0.115 - j * 0.022),
                   (0.006, 0.004, 0.006), m_dot, root, 8)
    bpy.ops.object.text_add(location=(0, -0.032, 0.085), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object
    t.data.body = "Nagyi meséi"
    t.data.align_x = "CENTER"
    t.data.size = 0.032
    t.data.extrude = 0.001
    t.data.materials.append(m_spine)
    t.parent = root
    t.location = (0, -0.032, 0.085)
    return root

# ----------------------------------------------------------------- díszlet

def build_set(name, P):
    C = {k: hexc(v) for k, v in P.items()}
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat("floor", C["floor"], 0.6))
    if name == "product_turntable":
        bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 4, 0), rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(mat("sweep", C["wall"], 0.9))
        return
    wall = mat("wall", C["wall"], 0.9)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 1.6, 0), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(wall)
    box("Wainscot", (0, 1.58, 0.45), (20, 0.04, 0.9), mat("wall2", C["wall2"], 0.7), 0)
    box("Rail", (0, 1.55, 0.92), (20, 0.06, 0.05), mat("rail", hexc("#F4E8D8"), 0.5), 0.01)
    if name == "cozy_room":
        # ablak fénnyel
        box("WindowFrame", (-1.35, 1.57, 1.65), (0.95, 0.05, 1.15), mat("frame", hexc("#F4E8D8"), 0.5), 0.02)
        box("WindowGlass", (-1.35, 1.54, 1.65), (0.8, 0.02, 1.0), mat("glass", hexc("#FFF3D6"), 0.2, emit=3.0), 0)
        # képkeretek
        for i, (x, z, w, h, c) in enumerate([(0.9, 1.75, 0.45, 0.55, "#7C9A92"), (1.45, 1.6, 0.3, 0.3, "#D98E73")]):
            box(f"Frame{i}", (x, 1.56, z), (w + 0.06, 0.03, h + 0.06), mat(f"pf{i}", hexc("#6E4A2E"), 0.5), 0.01)
            box(f"Pic{i}", (x, 1.54, z), (w, 0.02, h), mat(f"pic{i}", hexc(c), 0.8), 0)
        # fotel a karakter mögött
        ch = mat("chair", C["chair"], 0.85)
        box("ChairBack", (0, 0.42, 0.95), (1.25, 0.3, 1.15), ch, 0.12)
        box("ChairSeat", (0, -0.05, 0.3), (1.25, 0.9, 0.42), ch, 0.12)
        for s in (-1, 1):
            box(f"ChairArm{s}", (0.6 * s, 0.0, 0.62), (0.24, 0.9, 0.36), ch, 0.1)
        # állólámpa
        lm = mat("lampmetal", hexc("#3A2E28"), 0.4, metal=0.5)
        cyl("LampPole", (1.25, 0.9, 0.8), 0.02, 1.6, lm)
        cyl("LampShade", (1.25, 0.9, 1.65), 0.2, 0.28, mat("shade", hexc("#FFE2B0"), 0.5, emit=2.5))
        # növény
        cyl("Pot", (-1.1, 0.7, 0.2), 0.17, 0.4, mat("pot", hexc("#B5643C"), 0.6))
        leaf = mat("leaf", hexc("#4E8B4A"), 0.6)
        for i, (x, y, z, s) in enumerate([(0, 0, 0.55, 0.2), (0.12, 0.05, 0.72, 0.16), (-0.1, -0.03, 0.75, 0.15), (0.02, 0.0, 0.9, 0.12)]):
            sphere(f"Leaf{i}", (-1.1 + x, 0.7 + y, z), (s, s, s * 1.2), leaf, None, 16)


def build_lights(P):
    C = {k: hexc(v) for k, v in P.items()}
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*C["bg"], 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6

    def area(name, loc, target, power, color, size):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = name
        l.data.energy = power
        l.data.color = color
        l.data.size = size
        d = Vector(target) - Vector(loc)
        l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    area("Key", (-1.6, -2.2, 2.6), (0, 0, 1.0), 420, (1.0, 0.9, 0.78), 1.6)
    area("Fill", (2.0, -1.8, 1.4), (0, 0, 1.0), 140, (0.8, 0.88, 1.0), 2.0)
    area("Rim", (0.8, 1.2, 2.4), (0, 0, 1.1), 260, (1.0, 0.85, 0.7), 1.0)

# ----------------------------------------------------------------- kamera

SHOTS = {
    #          kamera pozíció           cél               lencse
    "wide":    ((0.0, -3.5, 1.15),     (0, 0, 0.98),      38),
    "close":   ((0.12, -2.0, 1.4),     (0, -0.05, 1.32),  55),
    "product": ((0.35, -2.1, 1.15),    (0.1, -0.4, 1.08), 50),
    "low":     ((0.7, -2.6, 0.55),     (0, 0, 1.1),       35),
}


def setup_camera():
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    target = empty("CamTarget", (0, 0, 1))
    c = cam.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = 2.2
    cam_data.sensor_width = 36
    bpy.context.scene.camera = cam
    return cam, target

# ----------------------------------------------------------------- fő

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=-1)
    ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--freestyle", type=int, default=1)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--frames-file", default="")   # csak ezeket a képkockákat rendereli (soronként egy szám)
    ap.add_argument("--list-book", default="")     # nem renderel: kiírja, mely képkockákon látszik a könyv borítója
    a = ap.parse_args(argv)

    plan = json.load(open(a.plan))
    fps, n = plan["fps"], plan["n_frames"]
    end = n - 1 if a.end < 0 else min(a.end, n - 1)
    P = PALETTES.get(plan.get("palette", "warm"), PALETTES["warm"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    W, Hh = map(int, a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = W, Hh
    sc.render.fps = fps
    sc.render.engine = a.engine
    if a.threads:
        sc.render.threads_mode = "FIXED"
        sc.render.threads = a.threads
    if a.engine == "CYCLES":
        sc.cycles.device = "GPU" if os.getenv("USE_GPU") else "CPU"
        sc.cycles.samples = a.samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.cycles.diffuse_bounces = 2
        sc.cycles.glossy_bounces = 1
        sc.cycles.transparent_max_bounces = 2
        sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
        sc.render.use_persistent_data = True
    else:
        sc.eevee.taa_render_samples = a.samples
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    if a.freestyle:
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = max(1.2, W / 540)
        fs = sc.view_layers[0].freestyle_settings
        ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Lines")
        ls.select_by_visibility = True
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("Ink")
        ls.linestyle.color = (0.12, 0.07, 0.05)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.compression = 15

    fig = plan.get("character_set") == "figurine"
    if fig:
        import figurine
        sc.render.use_freestyle = False
        import props
        scfg = plan.get("scene") or {}
        office = scfg.get("set") in ("iroda", "otthon")
        if office:
            spin_from = next((bb["start"] for bb in plan["beats"] if bb["action"] == "show_product"), None)
            rbook = figurine.build_office(scfg, spin_from)
            prop_focus = rbook.root.location + Vector(getattr(rbook, "focus_local", (0, 0, 0.012)))
        else:
            rbook = figurine.build_nagyi_table(scfg.get("book"))
            prop_focus = props.build(scfg.get("props"))
            props.apply_mood(scfg.get("mood"), scfg.get("cloth"), scfg.get("decor"))
        if scfg.get("set") == "kert":
            props.build_garden()
        elif scfg.get("set") == "konyha":
            props.build_kitchen()
        elif scfg.get("set") == "nappali":
            props.build_livingroom()
        open_from = next((bb["start"] for bb in plan["beats"] if bb["action"] == "show_product"), None)
        cam, tgt = setup_camera()
        focus = empty("Focus", (0, 0, 0.13))
        cam.data.dof.focus_object = focus
        cam.data.dof.aperture_fstop = 5.6   # a figura egésze éles, a háttér finoman mosott
        cast = plan.get("cast") or ["nagyi"]
        free = ["right", "left", "back"]
        figs = {}
        for name in cast:
            slot = "nagyi" if name == cast[0] else free.pop(0)
            loc, rot = figurine.SLOTS[slot]
            figs[name] = figurine.Figure(name, loc, rot)
        g = figs.get("nagyi") or next(iter(figs.values()))
        mouths = plan.get("mouths") or {"nagyi": plan["mouth"]}
        multi = len(figs) > 1
        book = None
        shots = dict(figurine.SHOTS)
        pf = tuple(prop_focus)
        shots["prop"] = ((pf[0] + 0.1, pf[1] - 0.27, pf[2] + 0.09), pf, 42, pf)
        if office:   # termék-közeli: a forgó modell kitölti a képet
            so = getattr(rbook, "shot_offset", (0.03, -0.17, 0.1))   # nagyobb termékhez (fenyő) távolabbi kamera
            shots["product"] = ((pf[0] + so[0], pf[1] + so[1], pf[2] + so[2]), pf, 55, pf)
            shots["prop"] = ((pf[0] - 0.02, pf[1] - 0.06, pf[2] + 0.16), pf, 50, pf)
    else:
        build_set(plan.get("set", "cozy_room"), P)
        build_lights(P)
        cam, tgt = setup_camera()
        g = Grandma(P) if plan.get("character", "grandma") == "grandma" else None
        book = build_book(P) if plan.get("series") == "nagyi_mesei" else None
        shots = {k: v + (None,) for k, v in SHOTS.items()}

    beats = plan["beats"]
    mouth = plan["mouth"]

    def beat_at(t):
        for i, b in enumerate(beats):
            if b["start"] <= t < b["end"]:
                return i, b
        return len(beats) - 1, beats[-1]

    os.makedirs(a.out, exist_ok=True)
    only = None
    if a.frames_file:
        only = {int(x) for x in open(a.frames_file).read().split()}
    visible = []
    for f in range(a.start, end + 1):
        if only is not None and f not in only:
            continue
        t = f / fps
        bi, b = beat_at(t)
        local = t - b["start"]
        k = smoothstep(local / 0.35)
        dur = max(0.5, b["end"] - b["start"])
        prog = min(1.0, local / dur)

        # --- kamera: kemény vágás beatenként + lassú ráközelítés
        if fig:
            speaker = b.get("speaker", "nagyi") if b.get("speaker", "nagyi") in figs else next(iter(figs))
            for name, fg in figs.items():
                mc = mouths.get(name)
                mo = mc[min(f, len(mc) - 1)] if mc else 0.0
                if name == speaker:
                    fg.look_turn = 0.0
                    fg.animate(b["action"], k, t, local, mo)
                else:
                    sp = figs[speaker].root.location
                    d = sp - fg.root.location
                    want = math.atan2(d.x, -d.y) - fg.base_rot
                    fg.look_turn = max(-0.8, min(0.8, want)) * 0.8
                    fg.animate("listen", k, t, local, mo)
            ok = 0.0 if open_from is None else min(1.0, max(0.0, (t - open_from - 0.1) / 0.9))
            rbook.animate(ok, t)
            bpy.context.view_layer.update()
            spk = figs[speaker]
            head = spk.head.matrix_world.translation.copy()
            if multi and b["shot"] in ("close", "low"):
                face = Vector((math.sin(spk.base_rot), -math.cos(spk.base_rot), 0))
                side = 0.35 * face.x
                if b["shot"] == "close":
                    cp = tuple(head + Vector((side * 0.3, -0.27, 0.012)))
                    lens = 50
                else:
                    cp = tuple(head + Vector((side * 0.3 + 0.05, -0.24, -0.1)))
                    lens = 30
                ct = tuple(head)
                fp = tuple(head + Vector((0, -0.03, 0)))
            elif multi and b["shot"] == "wide":
                xs = [fg.root.location.x for fg in figs.values()] + [0.17]
                cx = (min(xs) + max(xs)) / 2
                span = max(xs) - min(xs)
                # álló (9:16) képen a vízszintes látószög kicsi: a távolság a csoport szélességéből jön
                d = (span / 2 + (0.13 if office else 0.07)) / math.tan(math.atan(10.125 / 30))
                cp = (cx + 0.01, 0.04 - d, 0.07 + 0.03 * d)
                ct = (cx, 0.04, 0.115)
                lens = 30
                fp = tuple(head + Vector((0, -0.03, 0)))
            else:
                (cp, ct, lens, fp) = shots[b["shot"]]
        else:
            (cp, ct, lens, fp) = shots[b["shot"]]
        push = 0.07 * smoothstep(prog)
        cpos = Vector(cp).lerp(Vector(ct), push)
        if bi == 0 and t < 0.7:
            # nyitó "rush-in": az első képkockától mozog a kamera, gyorsan beesik a beállításba
            e = 1 - (1 - min(1.0, t / 0.7)) ** 3
            far = Vector(ct) + (Vector(cp) - Vector(ct)) * 1.8
            cpos = far.lerp(cpos, e)
        elif local < 0.18:
            # minden vágásnál apró "punch-in"
            cpos = cpos.lerp(Vector(ct), 0.04 * (1 - local / 0.18))
        amp = 0.004 if fig else 0.02
        sway = Vector((amp * math.sin(t * 0.9), 0, amp * 0.6 * math.sin(t * 1.3)))
        cam.location = cpos + sway
        tgt.location = Vector(ct)
        cam.data.lens = lens
        if fig:
            # tűéles fókusz: mindig pontosan arra, akiről a kép szól (arc, vagy termék-shotnál a könyv)
            if b["shot"] == "product":
                focus.location = rbook.root.matrix_world @ Vector(getattr(rbook, "focus_local", (0.004, -0.04, 0.2)))
            elif b["shot"] == "prop" or (multi and b["shot"] in ("close", "low", "wide")):
                focus.location = Vector(fp)
            else:
                focus.location = head + Vector((0, -0.03, 0))

        if g and not fig:
            mo = mouth[min(f, len(mouth) - 1)]
            L, R, lift, brow, lean = g.pose(b["action"], k, t)
            # beat elején kis "pop" (squash & stretch)
            pop = 0.035 * math.sin(math.pi * min(1, local / 0.25)) if local < 0.25 else 0
            breath = 0.012 * math.sin(t * 2.2)
            g.torso.scale = (1 - pop * 0.5, 1, 1 + breath + pop)
            g.torso.location = (0, 0, 0.35 + lift)
            g.torso.rotation_euler = (lean, 0, 0.04 * math.sin(t * 0.7))
            g.head.rotation_euler = (
                -0.05 * mo + 0.035 * math.sin(t * 1.7) - lean * 0.4,
                0.06 * math.sin(t * 0.8) + (0.12 * k if b["action"] == "shrug" else 0),
                0.05 * math.sin(t * 0.6),
            )
            g.mouth.scale = (0.07 - 0.015 * mo, 0.02, 0.007 + 0.05 * mo)
            # pislogás ~3 mp-enként
            ph = (t + 0.4) % 3.1
            blink = 1 - math.sin(math.pi * ph / 0.16) if ph < 0.16 else 1
            for e in g.eyes:
                e.scale = (1, 1, max(0.08, blink))
            for br in g.brows:
                br.location.z = 0.4 + brow + 0.008 * mo
            for side in ("L", "R"):
                rx, ry = (L if side == "L" else R)
                g.shoulders[side].rotation_euler = (rx, ry, 0)
                g.shoulders[side].location.z = 0.52 + lift * 0.5

        if book:
            show = b["action"] == "show_product"
            kk = k if show else 0
            if not show and bi > 0 and beats[bi - 1]["action"] == "show_product":
                kk = 1 - smoothstep(local / 0.35)
            rest = Vector((-0.02, -0.45, 0.68))
            up = Vector((0.22, -0.62, 0.9))
            book.location = rest.lerp(up, kk) + Vector((0, 0, 0.01 * math.sin(t * 2)))
            book.rotation_euler = (lerp(-0.45, 0.05, kk), 0, lerp(0.1, -0.15 + 0.05 * math.sin(t * 1.5), kk))

        bpy.context.view_layer.update()
        sc.frame_set(f)
        if a.list_book:
            from bpy_extras.object_utils import world_to_camera_view
            dg = bpy.context.evaluated_depsgraph_get()
            seen = False
            for o in bpy.data.objects:
                if not o.name.startswith(("bk_coverboard", "bk_body")):
                    continue
                for c in o.bound_box:
                    v = world_to_camera_view(sc, sc.camera, o.matrix_world @ Vector(c))
                    if v.z > 0 and -0.05 <= v.x <= 1.05 and -0.05 <= v.y <= 1.05:
                        seen = True
                        break
                if seen:
                    break
            if seen:
                visible.append(f)
            continue
        sc.render.filepath = os.path.join(a.out, f"f_{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[render] {f}/{end}", flush=True)
    if a.list_book:
        open(a.list_book, "w").write("\n".join(map(str, visible)))
        print(f"[list-book] {len(visible)} képkockán látszik a könyv")


if __name__ == "__main__":
    main()
