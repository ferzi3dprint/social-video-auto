"""Játékfigura-stílus: matt, puha figurák asztali díszletben, sekély mélységélességgel.

A scene.py használja, ha a sorozat character_set értéke "figurine".
Méretarány: a figurák kb. 20 cm magasak (s = 0.12 egység / figuramodul).
"""
import math

import bpy
from mathutils import Vector

from scene import box, cyl, empty, hexc, mat, sphere, smoothstep, lerp

S_FIG = 0.12


def _S(v, s=S_FIG):
    return tuple(x * s for x in v)


# ----------------------------------------------------------------- díszlet: nagyi asztala

def build_nagyi_table():
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#3A2A20"), 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.3

    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat("wood", hexc("#6B4429"), 0.4))
    lace = mat("lace", hexc("#F4ECDD"), 0.8)
    cyl("doily", (0.02, 0.02, 0.0015), 0.17, 0.002, lace, verts=48)
    for i in range(24):
        a = i / 24 * 2 * math.pi
        sphere(f"lace{i}", (0.02 + 0.17 * math.cos(a), 0.02 + 0.17 * math.sin(a), 0.002),
               (0.018, 0.018, 0.002), lace, None, 12)
    cup = mat("cup", hexc("#F6F1E7"), 0.25)
    rim = mat("cuprim", hexc("#C9A54A"), 0.3, metal=0.8)
    cyl("saucer", (-0.13, 0.0, 0.004), 0.055, 0.006, cup, verts=48)
    cyl("cup", (-0.13, 0.0, 0.03), 0.032, 0.045, cup, verts=48)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.032, minor_radius=0.003, location=(-0.13, 0.0, 0.0525))
    bpy.context.object.data.materials.append(rim)
    bpy.ops.object.shade_smooth()
    cyl("tea", (-0.13, 0.0, 0.048), 0.029, 0.004, mat("tea", hexc("#7A3E16"), 0.1), verts=32)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.014, minor_radius=0.004, location=(-0.165, 0.0, 0.032),
                                     rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(cup)
    bpy.ops.object.shade_smooth()
    cyl("plate", (-0.02, 0.2, 0.004), 0.06, 0.006, cup, verts=48)
    cookie = mat("cookie", hexc("#C8894A"), 0.7)
    for i, (x, y) in enumerate([(-0.035, 0.19), (0.0, 0.21), (-0.02, 0.225)]):
        cyl(f"cookie{i}", (x, y, 0.011 + i * 0.006), 0.022, 0.007, cookie, verts=24)
    yarn = mat("yarn", hexc("#C9605A"), 0.9)
    sphere("yarn", (-0.17, 0.2, 0.035), (0.035, 0.035, 0.035), yarn, None, 24)
    needle = mat("needle", hexc("#D9C28A"), 0.3)
    cyl("n1", (-0.17, 0.2, 0.05), 0.0025, 0.13, needle, rot=(0.4, 0.9, 0), verts=8)
    cyl("n2", (-0.17, 0.2, 0.05), 0.0025, 0.13, needle, rot=(-0.4, 0.8, 0.3), verts=8)
    cyl("vase", (0.1, 0.33, 0.05), 0.03, 0.1, mat("vase", hexc("#5E8C8A"), 0.3), verts=32)
    for i, c in enumerate(["#F2B134", "#E86A5B", "#F4E1D2"]):
        cyl(f"stem{i}", (0.09 + i * 0.012, 0.33, 0.13), 0.002, 0.08, mat(f"st{i}", hexc("#4E7A3A"), 0.6), verts=6)
        sphere(f"fl{i}", (0.084 + i * 0.012 + 0.012 * (i % 2), 0.33, 0.175 + 0.01 * i), (0.022, 0.022, 0.016),
               mat(f"fl{i}", hexc(c), 0.6), None, 16)
    box("photoframe", (-0.08, 0.36, 0.07), (0.1, 0.012, 0.13), mat("pfr", hexc("#8A5A34"), 0.4), 0.003)
    box("photo", (-0.08, 0.3535, 0.07), (0.08, 0.002, 0.105), mat("photo", hexc("#B89B7A"), 0.8), 0)
    box("wall", (0, 1.4, 1), (8, 0.1, 3), mat("wall", hexc("#9C7458"), 0.9), 0)
    box("win", (-0.45, 1.34, 0.55), (0.55, 0.02, 0.7), mat("winl", hexc("#FFE9C4"), 0.2, emit=1.8), 0)
    for sd in (-1, 1):
        box(f"curt{sd}", (-0.45 + 0.33 * sd, 1.3, 0.55), (0.14, 0.03, 0.85), mat(f"cu{sd}", hexc("#B8524E"), 0.9), 0.02)
    for i in range(9):
        x = 0.15 + (i * 0.29) % 0.9
        z = 0.2 + (i * 0.37) % 0.8
        sphere(f"bok{i}", (x, 1.25, z), (0.025, 0.025, 0.025),
               mat(f"b{i}", hexc(["#FFB36B", "#FFD9A0"][i % 2]), emit=10), None, 12)

    def area(name, loc, target, power, color, size):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = name
        l.data.energy, l.data.color, l.data.size = power, color, size
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    area("key", (-0.5, -0.6, 0.55), (0, 0, 0.12), 14, (1, 0.88, 0.75), 0.5)
    area("rim", (0.35, 0.45, 0.4), (0, 0, 0.14), 40, (1, 0.7, 0.45), 0.25)
    area("rim2", (-0.4, 0.4, 0.3), (0, 0, 0.12), 25, (1, 0.7, 0.45), 0.2)
    area("fill", (0.6, -0.5, 0.2), (0, 0, 0.1), 3, (0.7, 0.8, 1), 0.6)

    book = RealBook()
    book.root.scale = (0.55, 0.55, 0.55)
    book.root.location = (0.12, 0.03, 0.0)
    book.root.rotation_euler = (0, 0, math.radians(-14))
    return book


# ----------------------------------------------------------------- a valódi Nagyi meséi könyv, figura-stílusban
ASSETS = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "assets")


def _img_mat(name, path, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    if emit:
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


class RealBook:
    """Álló könyv: zsálya borító népi virágmintával és belenyomott címmel; kinyitva bal oldalt csontszínű lap
    fotóablakkal, jobb oldalt krém panel kijelzővel, nagy kerek gombbal és világító fénygyűrűvel."""
    W, D, H, T = 0.22, 0.06, 0.30, 0.01   # szélesség, mélység, magasság, fedélvastagság

    def __init__(self, title="Nagyi meséi", cover="#8FA58A", motif="#F1E7D3", accent="#D6A645"):
        W, D, H, T = self.W, self.D, self.H, self.T
        m_cover = mat("bk_cover", hexc(cover), 0.8)
        m_motif = mat("bk_motif", hexc(motif), 0.75)
        m_bone = mat("bk_bone", hexc("#EFE6D6"), 0.7)
        m_cream = mat("bk_cream", hexc("#F1E7D3"), 0.7)
        m_screen = mat("bk_screen", hexc("#15181C"), 0.15)
        m_btn = mat("bk_btn", hexc(cover), 0.45)
        self.m_ring = mat("bk_ring", hexc("#FFE3B0"), 0.3, emit=0.0)
        self.m_text = mat("bk_scrtext", hexc("#F1E7D3"), 0.4, emit=0.0)
        self.root = empty("RealBook", (0, 0, 0))
        R = self.root
        # könyvtest (hátlap + lapél), előlapja a krém panel
        box("bk_body", (0, 0.0, H / 2), (W, D, H), m_cover, 0.008, R)
        box("bk_pages", (0.004, -D / 2 + 0.002, H / 2), (W - 0.018, 0.006, H - 0.02), m_cream, 0.003, R)
        # kijelző (felső rész) – szöveg bekapcsoláskor világít
        box("bk_screen", (0.004, -D / 2 - 0.0015, H * 0.7), (0.14, 0.004, 0.085), m_screen, 0.004, R)
        bpy.ops.object.text_add(location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        tx = bpy.context.object
        tx.data.body = title
        tx.data.align_x = "CENTER"
        tx.data.align_y = "CENTER"
        tx.data.size = 0.022
        tx.data.materials.append(self.m_text)
        tx.parent = R
        tx.location = (0.004, -D / 2 - 0.0042, H * 0.7)
        # nagy kerek gomb + fénygyűrű (alsó rész)
        cyl("bk_button", (0.004, -D / 2 - 0.006, H * 0.32), 0.042, 0.012, m_btn, (math.pi / 2, 0, 0), R, 48)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.0045, location=(0, 0, 0),
                                         rotation=(math.pi / 2, 0, 0))
        rg = bpy.context.object
        rg.data.materials.append(self.m_ring)
        bpy.ops.object.shade_smooth()
        rg.parent = R
        rg.location = (0.004, -D / 2 - 0.003, H * 0.32)
        # fedél: zsanér a bal élen, a fedél +X felé nyúlik
        self.hinge = empty("bk_hinge", (-W / 2, -D / 2 - T / 2 - 0.001, 0), R)
        Hn = self.hinge
        box("bk_coverboard", (W / 2, 0, H / 2), (W, T, H + 0.004), m_cover, 0.004, Hn)
        # belső oldal: csontszín + fotóablak (10×15 arány)
        box("bk_inner", (W / 2, T / 2 + 0.0008, H / 2), (W - 0.016, 0.0016, H - 0.016), m_bone, 0.002, Hn)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0), rotation=(math.pi / 2, 0, math.pi))
        ph = bpy.context.object
        ph.name = "bk_photo"
        ph.scale = (0.1, 0.15, 1)
        ph.data.materials.append(_img_mat("bk_photo", __import__("os").path.join(ASSETS, "book_photo.png")))
        ph.parent = Hn
        ph.location = (W / 2, T / 2 + 0.0019, H * 0.55)   # fotóablak, 10×15 arányban
        # külső oldal: belenyomott cím + népi virágminta
        bpy.ops.object.text_add(location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        ct = bpy.context.object
        ct.data.body = title
        ct.data.align_x = "CENTER"
        ct.data.size = 0.026
        ct.data.extrude = 0.0008
        ct.data.materials.append(m_motif)
        ct.parent = Hn
        ct.location = (W / 2, -T / 2 - 0.0006, H * 0.8)
        m_acc = mat("bk_acc", hexc(accent), 0.6)
        cx, cz = W / 2, H * 0.45
        for i in range(8):        # virág szirmai
            a = i / 8 * 2 * math.pi
            p = sphere(f"bk_petal{i}", (cx + 0.028 * math.cos(a), -T / 2 - 0.0008, cz + 0.028 * math.sin(a)),
                       (0.012, 0.0015, 0.02), m_motif, Hn, 16)
            p.rotation_euler = (0, -a + math.pi / 2, 0)
        sphere("bk_center", (cx, -T / 2 - 0.001, cz), (0.012, 0.002, 0.012), m_acc, Hn, 16)
        for sd in (-1, 1):        # levelek
            lf = sphere(f"bk_leaf{sd}", (cx + 0.05 * sd, -T / 2 - 0.0008, cz - 0.045), (0.018, 0.0015, 0.008), m_acc, Hn, 12)
            lf.rotation_euler = (0, 0.6 * sd, 0)
        for i in range(10):       # pöttyös keret
            sphere(f"bk_dot{i}", (0.03 + i * 0.0178, -T / 2 - 0.0008, H * 0.2), (0.003, 0.001, 0.003), m_motif, Hn, 8)

    def animate(self, open_k, t):
        """open_k: 0 = csukva, 1 = nyitva. Nyitáskor bekapcsol a kijelző és felizzik a gyűrű."""
        e = open_k * open_k * (3 - 2 * open_k)
        self.hinge.rotation_euler = (0, 0, math.radians(-118) * e)
        on = max(0.0, (open_k - 0.6) / 0.4)
        self.m_ring.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = \
            on * (6 + 2.5 * math.sin(t * 4))
        self.m_text.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = on * 3


# ----------------------------------------------------------------- figura: nagyi

class FigGrandma:
    def __init__(self, s=S_FIG):
        S = lambda v: _S(v, s)
        skin = mat("fskin", hexc("#E8B48E"), 0.55)
        hair = mat("fhair", hexc("#D8D3CC"), 0.6)
        card = mat("fcard", hexc("#B8524E"), 0.75)
        blouse = mat("fblouse", hexc("#F3EBDD"), 0.6)
        skirt = mat("fskirt", hexc("#4A3F5C"), 0.7)
        shoe = mat("fshoe", hexc("#3B2A22"), 0.4)
        black = mat("feye", hexc("#120D0B"), 0.15)
        glint = mat("fglint", (1, 1, 1), 0.1, emit=4)
        glass = mat("fgl", hexc("#8A5A34"), 0.3, metal=0.4)
        cheek = mat("fck", hexc("#E58C7E"), 0.6)
        self.root = empty("FigRoot", (-0.05, 0, 0))
        self.root.rotation_euler = (0, 0, math.radians(-18))
        R = self.root
        for sd in (-1, 1):
            cyl(f"fleg{sd}", S((0.11 * sd, 0, 0.22)), 0.055 * s, 0.36 * s, skin, parent=R)
            sphere(f"fshoe{sd}", S((0.11 * sd, -0.03, 0.04)), S((0.085, 0.12, 0.05)), shoe, R)
        cyl("fskirt", S((0, 0, 0.47)), 0.23 * s, 0.26 * s, skirt, parent=R)
        self.torso = empty("FTorso", S((0, 0, 0.6)), R)
        T = self.torso
        box("ftorso", S((0, 0, 0.15)), S((0.5, 0.34, 0.4)), card, 0.06 * s, T)
        box("fblouse", S((0, -0.172, 0.17)), S((0.1, 0.02, 0.36)), blouse, 0.01 * s, T)
        for i, z in enumerate((0.25, 0.15, 0.05)):
            sphere(f"fbtn{i}", S((0.08, -0.175, z)), S((0.018, 0.01, 0.018)), mat(f"fbt{i}", hexc("#E8A33D"), 0.3), T, 12)
        self.shoulders = {}
        for side, sd in (("L", -1), ("R", 1)):
            a = empty(f"fsh{side}", S((0.27 * sd, 0, 0.3)), T)
            cyl(f"farm{side}", S((0, 0, -0.14)), 0.06 * s, 0.28 * s, card, parent=a)
            sphere(f"fhand{side}", S((0, 0, -0.31)), S((0.075, 0.075, 0.075)), skin, a, 24)
            self.shoulders[side] = a
        self.head = empty("FHead", S((0, 0, 0.62)), T)
        H = self.head
        sphere("fface", (0, 0, 0), S((0.36, 0.34, 0.36)), skin, H, 48)
        sphere("fhairc", S((0, 0.05, 0.07)), S((0.375, 0.355, 0.34)), hair, H, 48)
        sphere("fbun", S((0, 0.1, 0.38)), S((0.15, 0.14, 0.13)), hair, H, 32)
        self.eyes, self.brows = [], []
        for sd in (-1, 1):
            sphere(f"fear{sd}", S((0.355 * sd, 0.02, -0.02)), S((0.05, 0.035, 0.075)), skin, H, 16)
            e = empty(f"feyeE{sd}", S((0.12 * sd, -0.325, 0.02)), H)
            sphere(f"feye{sd}", (0, 0, 0), S((0.028, 0.015, 0.04)), black, e, 16)
            sphere(f"fglt{sd}", S((0.005, -0.013, 0.02)), S((0.008, 0.004, 0.01)), glint, e, 8)
            self.eyes.append(e)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.085 * s, minor_radius=0.008 * s,
                                             location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
            g = bpy.context.object
            g.data.materials.append(glass)
            bpy.ops.object.shade_smooth()
            g.parent = H
            g.location = S((0.12 * sd, -0.345, 0.02))
            b = sphere(f"fbrow{sd}", S((0.12 * sd, -0.315, 0.15)), S((0.05, 0.012, 0.01)),
                       mat(f"fbr{sd}", hexc("#8E857C"), 0.7), H, 12)
            self.brows.append(b)
            sphere(f"fcheek{sd}", S((0.2 * sd, -0.27, -0.09)), S((0.05, 0.02, 0.03)), cheek, H, 16)
        sphere("fnose", S((0, -0.355, -0.06)), S((0.04, 0.035, 0.035)), skin, H, 24)
        self.mouth = sphere("fmouth", S((0, -0.325, -0.155)), S((0.06, 0.02, 0.01)),
                            mat("fmouthm", hexc("#6A2E26"), 0.5), H, 24)
        self.s = s

    def animate(self, action, k, t, local, mo):
        s = self.s
        L, R = [0.0, math.radians(18)], [0.0, math.radians(-18)]   # karok lógnak
        lift, brow, lean, turn = 0.0, 0.0, 0.0, 0.0
        if action == "wave":
            R = [lerp(R[0], -0.2, k), lerp(R[1], -2.5 + 0.3 * math.sin(t * 11), k)]
            brow = 0.02
        elif action == "shrug":
            L = [lerp(L[0], -0.5, k), lerp(L[1], 0.9, k)]
            R = [lerp(R[0], -0.5, k), lerp(R[1], -0.9, k)]
            lift = 0.02 * k
            brow = 0.03
        elif action in ("show_product", "point"):
            R = [lerp(R[0], -1.2, k), lerp(R[1], -0.9, k)]
            turn = math.radians(25) * k
            brow = 0.02
        elif action == "lean_in":
            lean = 0.15 * k
            brow = 0.035
        elif action == "laugh":
            lean = -0.08 * k
            lift = 0.01 * k * abs(math.sin(t * 9))
        else:  # talk
            R = [R[0] - 0.35 * k * (0.5 + 0.5 * math.sin(t * 2.3)), R[1] - 0.25 * k]
        pop = 0.03 * math.sin(math.pi * min(1, local / 0.25)) if local < 0.25 else 0
        self.torso.scale = (1 - pop * 0.5, 1, 1 + 0.012 * math.sin(t * 2.2) + pop)
        self.torso.rotation_euler = (lean, 0, 0.04 * math.sin(t * 0.7))
        self.torso.location.z = 0.6 * s + lift * s * 5
        self.head.rotation_euler = (-0.05 * mo + 0.035 * math.sin(t * 1.7) - lean * 0.4,
                                    0.06 * math.sin(t * 0.8), turn + 0.05 * math.sin(t * 0.6))
        self.mouth.scale = (s * (0.06 - 0.012 * mo), s * 0.02, s * (0.01 + 0.055 * mo))
        ph = (t + 0.4) % 3.1
        blink = 1 - math.sin(math.pi * ph / 0.16) if ph < 0.16 else 1
        for e in self.eyes:
            e.scale = (1, 1, max(0.1, blink))
        for b in self.brows:
            b.location.z = s * (0.15 + brow * 1.5 + 0.01 * mo)
        self.shoulders["L"].rotation_euler = (L[0], L[1], 0)
        self.shoulders["R"].rotation_euler = (R[0], R[1], 0)


# kamera-beállítások figura-léptékben: (kamera, cél, lencse, fókusz)
SHOTS = {
    "wide":    ((0.02, -0.5, 0.17),   (0.03, 0.1, 0.09),   32, (0.0, -0.02, 0.13)),
    "close":   ((-0.065, -0.3, 0.165), (-0.075, 0.0, 0.148), 50, (-0.065, -0.03, 0.155)),
    "product": ((0.1, -0.4, 0.14),    (0.1, 0.0, 0.09),    40, (0.09, -0.03, 0.1)),
    "low":     ((0.07, -0.34, 0.035), (-0.05, 0.0, 0.13),  28, (-0.05, -0.02, 0.13)),
}
