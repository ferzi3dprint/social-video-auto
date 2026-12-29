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

def build_nagyi_table(book_cfg=None):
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

    book = RealBook(**(book_cfg or {}))
    book.root.scale = (0.55, 0.55, 0.55)
    book.root.location = (0.17, 0.03, 0.0)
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

    def __init__(self, title="Nagyi meséi", cover="#8FA58A", motif="#F1E7D3", accent="#D6A645", pattern="flower"):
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
        if pattern == "geo":      # férfiasabb, geometrikus embléma: hatszög, rombusz, chevronok, vonalak
            cz = H * 0.32             # a gomb fölé, hogy a kitöltött hatszög elfedje a gomb domborulatát
            y0 = -T / 2 - 0.0042
            fill = cyl("bk_hexfill", (cx, -T / 2 - 0.0022, cz), 0.047, 0.0032, m_cover, (math.pi / 2, 0, 0), Hn, 6)
            fill.rotation_euler = (math.pi / 2, 0, 0)
            for poly in fill.data.polygons:   # lapos árnyalás, különben kupolának látszik
                poly.use_smooth = False
            R6, th = 0.05, 0.004
            for i in range(6):
                a0, a1 = i / 6 * 2 * math.pi + math.pi / 6, (i + 1) / 6 * 2 * math.pi + math.pi / 6
                x0, z0 = cx + R6 * math.cos(a0), cz + R6 * math.sin(a0)
                x1, z1 = cx + R6 * math.cos(a1), cz + R6 * math.sin(a1)
                seg = box(f"bk_hex{i}", ((x0 + x1) / 2, y0, (z0 + z1) / 2), (math.hypot(x1 - x0, z1 - z0) + th, 0.0016, th),
                          m_motif, 0.0006, Hn)
                seg.rotation_euler = (0, -math.atan2(z1 - z0, x1 - x0), 0)
            dm = box("bk_diamond", (cx, y0, cz), (0.034, 0.0018, 0.034), m_acc, 0.001, Hn)
            dm.rotation_euler = (0, math.pi / 4, 0)
            box("bk_diamond_in", (cx, y0 - 0.0008, cz), (0.014, 0.0018, 0.014), m_cover, 0.0005, Hn).rotation_euler = (0, math.pi / 4, 0)
            for k in range(3):    # felfelé mutató chevronok a hatszög fölött
                zc = cz + 0.064 + k * 0.013
                for sd in (-1, 1):
                    c = box(f"bk_chev{k}{sd}", (cx + sd * 0.013, y0, zc), (0.03, 0.0016, 0.004), m_motif, 0.0005, Hn)
                    c.rotation_euler = (0, -sd * math.radians(28), 0)
            for zz in (H * 0.71, H * 0.1):   # vékony arany vonalak
                box(f"bk_line{int(zz * 1000)}", (cx, y0, zz), (W * 0.62, 0.0014, 0.0028), m_acc, 0.0004, Hn)
        else:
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

LOOKS = {
    "nagyi": dict(skin="#E8B48E", hair="#D8D3CC", hair_style="bun", top="#B8524E", shirt="#F3EBDD",
                  bottom="skirt", bottom_col="#4A3F5C", glasses=True, buttons=True, scale=1.0),
    "papa":  dict(skin="#E3AE88", hair="#CFCAC4", hair_style="bald", top="#5A6B4A", shirt="#F3EBDD",
                  bottom="pants", bottom_col="#4A4A52", glasses=True, mustache=True, scale=1.06),
    "lili":  dict(skin="#F0C29E", hair="#6B4226", hair_style="pigtails", top="#F2B134", shirt="#FFFFFF",
                  bottom="skirt", bottom_col="#F2B134", scale=0.74, head=1.1),
    "anya":  dict(skin="#EDB792", hair="#5A3A26", hair_style="bob", top="#4E8B7A", shirt="#F3EBDD",
                  bottom="pants", bottom_col="#3F4F6B", scale=1.0),
    "apa":   dict(skin="#E3AE88", hair="#3B2A22", hair_style="short", top="#3F6E8C", shirt="#F3EBDD",
                  bottom="pants", bottom_col="#4A4A52", beard=True, scale=1.05),
    # mini-Csongor (Ferzi 3D bemutató): felnyírt oldal, felfelé fésült barna haj, vékony bajusz,
    # krémszínű, bundagalléros dzseki, rozsdabarna pulóver, sötét nadrág
    "csongor": dict(skin="#E9B793", hair="#5B3A24", hair_style="quiff", top="#141416", shirt="#141416", brow=1.5,
                    bottom="pants", bottom_col="#2E3138", thin_mustache=True, tee=True, logo="FERZI 3D",
                    scale=1.04, head=1.06),
    # mini-Csongor a Nagyi meséi videókban (az alkotó): ugyanaz a figura, de márkajelzés nélküli, zsályazöld pólóban
    "alkoto": dict(skin="#E9B793", hair="#5B3A24", hair_style="quiff", top="#6F8F7A", shirt="#6F8F7A", brow=1.5,
                   bottom="pants", bottom_col="#2E3138", thin_mustache=True, tee=True, scale=1.04, head=1.06),
    # a főnök: kopaszodó, ősz oldalt, szemüveg, bajusz, sötét öltöny, piros nyakkendő (a mellkas-csík)
    "fonok": dict(skin="#E6AC86", hair="#BDB6AE", hair_style="bald", top="#3A3F4A", shirt="#B8323A",
                  bottom="pants", bottom_col="#2C3038", glasses=True, mustache=True, scale=1.1),
    "bence": dict(skin="#EDB792", hair="#4A3020", hair_style="short", top="#7A4FB5", shirt="#F3EBDD",
                  bottom="pants", bottom_col="#2F4A6B", scale=0.9, head=1.05),
}


class Figure:
    """Stilizált játékfigura a LOOKS alapján (nagyi, papa, lili, anya, apa)."""

    def __init__(self, name="nagyi", loc=(-0.05, 0, 0), rot_deg=-18, look=None):
        L = dict(LOOKS.get(name, LOOKS["nagyi"]), **(look or {}))
        s = S_FIG * L.get("scale", 1.0)
        hs = L.get("head", 1.0)
        S = lambda v: _S(v, s)
        n = name
        skin = mat(n + "skin", hexc(L["skin"]), 0.55)
        hair = mat(n + "hair", hexc(L["hair"]), 0.6)
        top = mat(n + "top", hexc(L["top"]), 0.75)
        shirt = mat(n + "shirt", hexc(L["shirt"]), 0.6)
        bottom = mat(n + "bottom", hexc(L["bottom_col"]), 0.7)
        shoe = mat(n + "shoe", hexc("#3B2A22"), 0.4)
        black = mat(n + "eye", hexc("#120D0B"), 0.15)
        glint = mat(n + "glint", (1, 1, 1), 0.1, emit=4)
        cheek = mat(n + "ck", hexc("#E58C7E"), 0.6)
        self.root = empty(n + "Root", loc)
        self.root.rotation_euler = (0, 0, math.radians(rot_deg))
        self.base_rot = math.radians(rot_deg)
        R = self.root
        if L["bottom"] == "skirt":
            for sd in (-1, 1):
                cyl(f"{n}leg{sd}", S((0.11 * sd, 0, 0.22)), 0.055 * s, 0.36 * s, skin, parent=R)
            cyl(n + "skirt", S((0, 0, 0.47)), 0.23 * s, 0.26 * s, bottom, parent=R)
        else:
            for sd in (-1, 1):
                cyl(f"{n}leg{sd}", S((0.11 * sd, 0, 0.3)), 0.085 * s, 0.52 * s, bottom, parent=R)
        for sd in (-1, 1):
            sphere(f"{n}shoe{sd}", S((0.11 * sd, -0.03, 0.04)), S((0.085, 0.12, 0.05)), shoe, R)
        self.torso = empty(n + "Torso", S((0, 0, 0.6)), R)
        T = self.torso
        box(n + "torso", S((0, 0, 0.15)), S((0.5, 0.34, 0.4)), top, 0.06 * s, T)
        if L.get("tee"):         # póló: nincs gombsor/csík, a mellkason logó
            pass
        elif L.get("zip"):       # nyitott dzseki: a pulóver csak a nyaknál látszik
            box(n + "shirt", S((0, -0.172, 0.3)), S((0.2, 0.02, 0.12)), shirt, 0.02 * s, T)
        else:
            box(n + "shirt", S((0, -0.172, 0.17)), S((0.1, 0.02, 0.36)), shirt, 0.01 * s, T)
        if L.get("buttons"):
            for i, z in enumerate((0.25, 0.15, 0.05)):
                sphere(f"{n}btn{i}", S((0.08, -0.175, z)), S((0.018, 0.01, 0.018)), mat(f"{n}bt{i}", hexc("#E8A33D"), 0.3), T, 12)
        if L.get("collar"):      # bundagallér a dzseki nyakánál
            fur = mat(n + "fur", hexc(L["collar"]), 1.0)
            for i in range(14):
                a_ = math.pi * (0.1 + 0.8 * i / 13)
                sphere(f"{n}fur{i}", S((0.21 * math.cos(a_) * -1, -0.03 - 0.14 * math.sin(a_), 0.37)), S((0.085, 0.075, 0.065)), fur, T, 12)
            for sd in (-1, 1):
                sphere(f"{n}lap{sd}", S((0.1 * sd, -0.16, 0.3)), S((0.09, 0.03, 0.08)), fur, T, 16)
        if L.get("logo"):
            bpy.ops.object.text_add(location=(0, 0, 0))
            tx = bpy.context.object; tx.data.body = L["logo"]; tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"
            tx.data.size = 0.042 * s; tx.data.extrude = 0.003 * s
            try:
                tx.data.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
            except Exception:
                pass
            tx.data.materials.append(mat(n + "logo", hexc("#F2F2EE"), 0.5))
            tx.parent = T; tx.location = S((-0.075, -0.172, 0.3)); tx.rotation_euler = (math.pi / 2, 0, 0)   # bal mellkas, kis logó (a felirat ne takarja)
        if L.get("zip"):
            box(n + "zip", S((0.055, -0.173, 0.12)), S((0.012, 0.01, 0.32)), mat(n + "zipm", hexc("#B9B2A6"), 0.3, metal=0.6), 0.002 * s, T)
        self.shoulders = {}
        for side, sd in (("L", -1), ("R", 1)):
            a_ = empty(f"{n}sh{side}", S((0.27 * sd, 0, 0.3)), T)
            if L.get("tee"):     # rövid ujj + csupasz kar
                cyl(f"{n}slv{side}", S((0, 0, -0.06)), 0.068 * s, 0.13 * s, top, parent=a_)
                cyl(f"{n}arm{side}", S((0, 0, -0.18)), 0.052 * s, 0.22 * s, skin, parent=a_)
            else:
                cyl(f"{n}arm{side}", S((0, 0, -0.14)), 0.06 * s, 0.28 * s, top, parent=a_)
            sphere(f"{n}hand{side}", S((0, 0, -0.31)), S((0.075, 0.075, 0.075)), skin, a_, 24)
            self.shoulders[side] = a_
        self.head = empty(n + "Head", S((0, 0, 0.62 + 0.36 * (hs - 1))), T)
        H = self.head
        S2 = lambda v: _S(v, s * hs)
        sphere(n + "face", (0, 0, 0), S2((0.36, 0.34, 0.36)), skin, H, 48)
        st = L["hair_style"]
        if st == "bun":
            sphere(n + "hairc", S2((0, 0.05, 0.07)), S2((0.375, 0.355, 0.34)), hair, H, 48)
            sphere(n + "bun", S2((0, 0.1, 0.38)), S2((0.15, 0.14, 0.13)), hair, H, 32)
        elif st == "bald":      # kopasz búb, oldalt és hátul ősz haj
            sphere(n + "hairb", S2((0, 0.12, -0.02)), S2((0.37, 0.27, 0.27)), hair, H, 48)
        elif st == "pigtails":
            sphere(n + "hairc", S2((0, 0.05, 0.08)), S2((0.375, 0.355, 0.33)), hair, H, 48)
            for sd in (-1, 1):
                sphere(f"{n}tail{sd}", S2((0.4 * sd, 0.06, 0.02)), S2((0.1, 0.1, 0.16)), hair, H, 24)
                sphere(f"{n}bow{sd}", S2((0.33 * sd, 0.04, 0.13)), S2((0.06, 0.03, 0.05)), mat(n + "bowm", hexc("#E05B6B"), 0.4), H, 12)
        elif st == "bob":
            sphere(n + "hairc", S2((0, 0.06, 0.04)), S2((0.39, 0.37, 0.37)), hair, H, 48)
            box(n + "fringe", S2((0, -0.27, 0.2)), S2((0.5, 0.12, 0.12)), hair, 0.05 * s, H)
        elif st == "quiff":      # felnyírt oldal + dús, felfelé fésült tető
            sphere(n + "hairs", S2((0, 0.06, 0.07)), S2((0.364, 0.345, 0.3)), mat(n + "fade", hexc(L.get("fade", "#8C6B55")), 0.85), H, 48)
            sphere(n + "hairt", S2((0, 0.0, 0.29)), S2((0.28, 0.3, 0.17)), hair, H, 40)
            q = sphere(n + "quiff", S2((0, -0.16, 0.37)), S2((0.25, 0.15, 0.15)), hair, H, 32)
            q.rotation_euler = (math.radians(-20), 0, 0)
        else:                    # rövid férfihaj
            sphere(n + "hairc", S2((0, 0.06, 0.11)), S2((0.375, 0.35, 0.3)), hair, H, 48)
        self.eyes, self.brows = [], []
        for sd in (-1, 1):
            sphere(f"{n}ear{sd}", S2((0.355 * sd, 0.02, -0.02)), S2((0.05, 0.035, 0.075)), skin, H, 16)
            e = empty(f"{n}eyeE{sd}", S2((0.12 * sd, -0.325, 0.02)), H)
            sphere(f"{n}eye{sd}", (0, 0, 0), S2((0.028, 0.015, 0.04)), black, e, 16)
            sphere(f"{n}glt{sd}", S2((0.005, -0.013, 0.02)), S2((0.008, 0.004, 0.01)), glint, e, 8)
            self.eyes.append(e)
            if L.get("glasses"):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.085 * s * hs, minor_radius=0.008 * s * hs,
                                                 location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
                g = bpy.context.object
                g.data.materials.append(mat(n + "gl", hexc("#8A5A34"), 0.3, metal=0.4))
                bpy.ops.object.shade_smooth()
                g.parent = H
                g.location = S2((0.12 * sd, -0.345, 0.02))
            bw = L.get("brow", 1.0)
            b = sphere(f"{n}brow{sd}", S2((0.12 * sd, -0.315, 0.15)), S2((0.05 * bw, 0.012, 0.01 * bw)),
                       mat(f"{n}br{sd}", hexc(L["hair"]) if st != "bald" else hexc("#9A928A"), 0.7), H, 12)
            self.brows.append(b)
            sphere(f"{n}cheek{sd}", S2((0.2 * sd, -0.27, -0.09)), S2((0.05, 0.02, 0.03)), cheek, H, 16)
        sphere(n + "nose", S2((0, -0.355, -0.06)), S2((0.04, 0.035, 0.035)), skin, H, 24)
        if L.get("mustache"):
            sphere(n + "must", S2((0, -0.345, -0.11)), S2((0.1, 0.03, 0.028)), hair, H, 24)
        if L.get("thin_mustache"):
            sphere(n + "must", S2((0, -0.35, -0.105)), S2((0.085, 0.016, 0.014)), hair, H, 24)
        if L.get("beard"):
            sphere(n + "beard", S2((0, -0.2, -0.2)), S2((0.3, 0.2, 0.18)), mat(n + "bd", hexc(L["hair"]), 0.8), H, 32)
        self.mouth = sphere(n + "mouth", S2((0, -0.325, -0.155)), S2((0.06, 0.02, 0.01)),
                            mat(n + "mouthm", hexc("#6A2E26"), 0.5), H, 24)
        self.s = s * hs
        self.body_s = s
        self.look_turn = 0.0   # a többiek felé fordulás (rad), a jelenet állítja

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
        elif action == "point_prop":   # a bal oldali kellékre mutat és odanéz
            L = [lerp(L[0], -1.15, k), lerp(L[1], 0.75, k)]
            turn = math.radians(-28) * k
            brow = 0.03
        elif action == "think":        # kéz az állánál, fej félrebillen
            L = [lerp(L[0], -1.9, k), lerp(L[1], -0.35, k)]
            lean = 0.05 * k
            brow = 0.04 * k
        elif action == "nod":
            lean = 0.06 * k * math.sin(t * 7)
            R = [R[0] - 0.2 * k, R[1]]
        elif action == "lean_in":
            lean = 0.15 * k
            brow = 0.035
        elif action == "laugh":
            lean = -0.08 * k
            lift = 0.01 * k * abs(math.sin(t * 9))
        elif action == "listen":       # hallgat: apró bólogatás, nem gesztikulál
            lean = 0.02 * math.sin(t * 1.3)
        else:  # talk
            R = [R[0] - 0.35 * k * (0.5 + 0.5 * math.sin(t * 2.3)), R[1] - 0.25 * k]
        pop = 0.03 * math.sin(math.pi * min(1, local / 0.25)) if local < 0.25 else 0
        self.torso.scale = (1 - pop * 0.5, 1, 1 + 0.012 * math.sin(t * 2.2) + pop)
        self.torso.rotation_euler = (lean, 0, 0.04 * math.sin(t * 0.7))
        self.torso.location.z = 0.6 * self.body_s + lift * self.body_s * 5
        self.head.rotation_euler = (-0.05 * mo + 0.035 * math.sin(t * 1.7) - lean * 0.4,
                                    0.06 * math.sin(t * 0.8), turn + self.look_turn + 0.05 * math.sin(t * 0.6))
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
    "product": ((0.15, -0.4, 0.14),   (0.15, 0.0, 0.09),   40, (0.14, -0.03, 0.1)),
    "low":     ((0.07, -0.34, 0.035), (-0.05, 0.0, 0.13),  28, (-0.05, -0.02, 0.13)),
}


def FigGrandma():
    return Figure("nagyi")


class DockProduct:
    """Swing Dock: asztal alá szerelt, kiforduló tálca (iPhone + AirPods, MagSafe). A tálca a csap körül 90°-ot fordul
    az asztal elé. Hálók mm-ben: asztallap alja z=0, asztal eleje y=0 (+y az asztal belseje), a tálca a saját csapjánál."""

    def __init__(self, folder, front, width=0.10, spin_from=None):
        import json as _j
        import os
        fr = _j.load(open(os.path.join(folder, "frame.json")))
        P = fr["P"]
        self.root = empty("product", front)
        self.spin_from = spin_from
        k = width / 232.0
        self.k = k
        cols = {"mount": ("#141416", 0.5), "tray": ("#141416", 0.45), "phone": ("#C7772F", 0.3), "pods": ("#EDEDEA", 0.3)}
        self.pivot = empty("dock_pivot", (0, 0, 0))
        self.pivot.parent = self.root
        self.pivot.location = (P[0] * k, P[1] * k, 0.0)
        for name in ("mount", "tray", "phone", "pods"):
            bpy.ops.object.select_all(action="DESELECT")
            bpy.ops.wm.obj_import(filepath=os.path.join(folder, name + ".obj"), forward_axis="Y", up_axis="Z")
            o = bpy.context.selected_objects[0]
            c, r = cols[name]
            o.data.materials.clear(); o.data.materials.append(mat("dock_" + name, hexc(c), r))
            try:
                bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
            except Exception:
                bpy.ops.object.shade_flat()
            o.scale = (k, k, k)
            if name == "mount":
                o.parent = self.root
                o.location = (0.0, 0.0, 0.0)
            else:
                o.parent = self.pivot
                o.location = (0.0, 0.0, 0.0)
        # nyitott tálca közepe (a termék-közeli fókusza); kamera elölről, felülről, hogy a zsebekbe lássunk
        self.focus_local = ((P[0] + 55) * k, (P[1] - 95) * k, -20 * k)
        self.shot_offset = (0.09, -0.26, 0.18)   # a teljes kinyílt tálca beférjen

    def angle(self, t):
        if self.spin_from is None:
            return 0.0
        u = min(1.0, max(0.0, (t - self.spin_from - 0.4) / 1.0))   # 1 mp alatt fordul ki
        return 90.0 * smoothstep(u)

    def animate(self, ok, t):
        self.pivot.rotation_euler.z = math.radians(-self.angle(t))


class ToolboxProduct:
    """Moduláris szerszámosláda kocsis tornya (2 oszlop: 250 + 150 + fedél). A bal fedél felnyílik, a felső dobozból
    kiemelkedik a tűs tábla a 10-es villáskulccsal a saját körvonalában. Hálók mm-ben, z fel, a kocsi közepe az origó."""
    COLS = {"box": ("#131416", 0.5), "box2": ("#2B2D31", 0.48), "lid": ("#0A0A0B", 0.5), "orange": ("#E8642A", 0.38),
            "steel": ("#B8B8B4", 0.32), "wood": ("#9A6A3E", 0.6), "rubber": ("#050505", 0.7), "paper": ("#EDEDE8", 0.6),
            "ink": ("#050505", 0.6)}

    def __init__(self, folder, loc, height=0.11, spin_from=None):
        import os
        self.root = empty("product", loc)
        self.spin_from = spin_from
        k = height / 570.0
        self.k = k
        self.turn = empty("tbx_turn", (0, 0, 0)); self.turn.parent = self.root
        for f in sorted(x for x in os.listdir(folder) if x.endswith(".obj")):
            bpy.ops.object.select_all(action="DESELECT")
            bpy.ops.wm.obj_import(filepath=os.path.join(folder, f), forward_axis="Y", up_axis="Z")
            o = bpy.context.selected_objects[0]
            key = f[:-4]
            ck = "lid" if key.startswith("lid") else key
            c, r = self.COLS.get(ck, ("#777777", 0.5))
            o.data.materials.clear(); o.data.materials.append(mat("tbx_" + ck, hexc(c), r, metal=0.6 if ck == "steel" else 0.0))
            bpy.ops.object.shade_flat()
            o.scale = (k, k, k)
            if key == "lid0":     # a bal fedél a hátsó éle körül nyílik
                self.hinge = empty("tbx_hinge", (-196 * k, 196 * k, 570 * k)); self.hinge.parent = self.turn
                o.parent = self.hinge; o.location = (196 * k, -196 * k, -570 * k)
            else:
                o.parent = self.turn; o.location = (0, 0, 0)
        # tűs tábla + 10-es villáskulcs (a bal oszlop felső dobozában), felemelkedik a nyitás után
        self.lift = empty("tbx_lift", (-196 * k, 0, 520 * k)); self.lift.parent = self.turn
        board = box("tbx_board", (0, 0, 0), (360 * k, 300 * k, 6 * k), mat("tbx_board", hexc("#4A4D55"), 0.5), 0.0005)
        board.parent = self.lift; board.location = (0, 0, 0)
        steel = mat("tbx_wrench", hexc("#E6E8EA"), 0.18, emit=0.25, metal=0.7)
        orange = mat("tbx_pin", hexc("#E8642A"), 0.38)
        L = 250.0
        h = box("tbx_wr_h", (0, 0, 0), (L * k, 22 * k, 8 * k), steel, 0.0003); h.parent = self.lift; h.location = (0, 0, 10 * k)
        for sx in (-1, 1):
            j = cyl(f"tbx_wr_j{sx}", (0, 0, 0), 22 * k, 8 * k, steel, verts=24); j.parent = self.lift; j.location = (sx * L / 2 * k, 0, 10 * k)
            g = box(f"tbx_wr_g{sx}", (0, 0, 0), (24 * k, 12 * k, 10 * k), mat("tbx_gap", hexc("#2B2D31"), 0.5), 0); g.parent = self.lift
            g.location = (sx * (L / 2 + 12) * k, 0, 12 * k)
        import math as _m
        pts = [(x, s * 32) for x in range(-130, 131, 26) for s in (-1, 1)] + [(s * 165, y) for s in (-1, 1) for y in (-24, 0, 24)]
        for i, (x, y) in enumerate(pts):
            pn = cyl(f"tbx_pin{i}", (0, 0, 0), 3.5 * k, 26 * k, orange, verts=10); pn.parent = self.lift; pn.location = (x * k, y * k, 15 * k)
        self.focus_local = (0.0, 0.0, 330 * k)
        self.shot_offset = (0.05, -0.36, 0.10)
        self.lift.scale = (1, 1, 1)

    def phase(self, t):
        if self.spin_from is None:
            return 0.0
        return min(1.0, max(0.0, (t - self.spin_from) / 1.4))

    def animate(self, ok, t):
        u = self.phase(t)
        a = smoothstep(min(1.0, u / 0.5))                 # 0–0,7 mp: fedél nyílik
        self.hinge.rotation_euler.x = math.radians(-105 * a)
        b = smoothstep(max(0.0, (u - 0.4) / 0.6))          # utána a tűs tábla a kulccsal kiemelkedik
        self.lift.location.z = (520 + 190 * b) * self.k
        self.lift.rotation_euler.x = math.radians(55 * b)  # a kamera felé billen, hogy látsszon a körvonal
        self.turn.rotation_euler.z = math.radians(-18 + 10 * math.sin(t * 0.6))


def _build_home(scfg, spin_from):
    """Otthoni dolgozósarok: íróasztal (alatta a Swing Dock), kábeldzsungel, monitor, lámpa, polc, ablak."""
    import os
    import random
    oak = mat("desk", hexc("#9A6A3E"), 0.55)
    box("desktop", (0.14, 0.03, 0.069), (0.3, 0.17, 0.01), oak, 0.002)
    leg = mat("dleg", hexc("#2B2D31"), 0.35, metal=0.6)
    for x in (0.0, 0.28):
        for y in (-0.045, 0.105):
            box(f"dleg{x}{y}", (x, y, 0.032), (0.008, 0.008, 0.064), leg, 0.001)
    box("monstand", (0.17, 0.09, 0.0755), (0.03, 0.02, 0.003), leg, 0.001)
    box("monneck", (0.17, 0.095, 0.092), (0.006, 0.004, 0.03), leg, 0.001)
    box("monitor", (0.17, 0.092, 0.13), (0.13, 0.006, 0.075), mat("monb", hexc("#1C1D20"), 0.4), 0.002)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.17, 0.0885, 0.13), rotation=(math.pi / 2, 0, 0))
    scr = bpy.context.object
    scr.scale = (0.122, 0.067, 1)
    scr.data.materials.append(mat("monscr", hexc("#3F6FC9"), 0.3, emit=0.8))
    box("kbd", (0.16, 0.01, 0.0755), (0.09, 0.03, 0.003), mat("kbd", hexc("#E8E8E4"), 0.5), 0.001)
    cab = mat("cable", hexc("#121214"), 0.5)
    rnd = random.Random(7)
    for i in range(7):   # kábeldzsungel az asztalon (a poén)
        pts = [(0.03 + rnd.random() * 0.22, -0.045 + rnd.random() * 0.12, 0.0752) for _ in range(5)]
        cu = bpy.data.curves.new(f"cab{i}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.0012
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for bp, pt in zip(sp.bezier_points, pts):
            bp.co = pt
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        ob = bpy.data.objects.new(f"cab{i}", cu)
        ob.data.materials.append(cab)
        bpy.context.collection.objects.link(ob)
    cyl("mug0", (0.05, 0.07, 0.083), 0.009, 0.019, mat("mug0", hexc("#C8442F"), 0.35), verts=24)
    cyl("lampb", (0.255, 0.08, 0.076), 0.014, 0.003, leg, verts=24)
    cyl("lampa", (0.255, 0.08, 0.1), 0.0015, 0.05, leg, verts=12)
    sphere("lamph", (0.245, 0.07, 0.127), (0.016, 0.016, 0.012), mat("lamph", hexc("#E0B040"), 0.4), None, 16)
    box("shelf", (-0.12, 0.56, 0.3), (0.3, 0.05, 0.008), oak, 0.002)
    for i, c in enumerate(["#3E6B8A", "#B0503A", "#D9B44A", "#4E7A4A", "#7A4E8A"]):
        box(f"bk{i}", (-0.24 + i * 0.022, 0.56, 0.33), (0.016, 0.04, 0.05 + 0.01 * (i % 2)), mat(f"bk{i}", hexc(c), 0.6), 0.001)
    box("pic", (0.18, 0.566, 0.33), (0.16, 0.01, 0.11), mat("picf", hexc("#2B2D31"), 0.4), 0.002)
    box("picin", (0.18, 0.56, 0.33), (0.14, 0.005, 0.09), mat("picin", hexc("#5E8FB0"), 0.5, emit=0.2), 0)
    box("win", (0.62, 0.56, 0.35), (0.3, 0.02, 0.4), mat("winl", hexc("#FFE9C8"), 0.2, emit=1.6), 0)
    cyl("opot", (-0.32, 0.4, 0.05), 0.05, 0.1, mat("opot", hexc("#F2F0EA"), 0.5), verts=32)
    for i, (x, y, z, r) in enumerate([(0, 0, 0.14, 0.06), (0.04, 0.02, 0.19, 0.045), (-0.03, -0.01, 0.2, 0.04)]):
        sphere(f"oleaf{i}", (-0.32 + x, 0.4 + y, z), (r, r, r * 1.3), mat("oleaf", hexc("#3E7A46"), 0.6), None, 16)

    def area(name, loc, target, power, color, size):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = name
        l.data.energy, l.data.color, l.data.size = power, color, size
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    area("key", (-0.4, -0.6, 0.6), (0.05, 0, 0.12), 16, (1, 0.93, 0.85), 0.5)
    area("rim", (0.45, 0.45, 0.4), (0.1, 0, 0.14), 26, (1, 0.9, 0.8), 0.25)
    area("rim2", (-0.4, 0.4, 0.3), (0, 0, 0.12), 16, (0.85, 0.9, 1), 0.2)
    area("fill", (0.6, -0.5, 0.2), (0.1, 0, 0.1), 4, (1, 0.95, 0.9), 0.6)
    area("prodkey", (0.14, -0.2, 0.2), (0.14, -0.1, 0.06), 4, (1, 1, 1), 0.15)
    area("under", (0.14, -0.25, 0.01), (0.14, -0.08, 0.06), 3, (1, 0.97, 0.92), 0.2)
    pname = (scfg or {}).get("product", "swingdock")
    folder = os.path.join(ASSETS, "products", pname)
    if pname == "swingdock":
        prod = DockProduct(folder, (0.09, 0.03 - 0.085, 0.064), width=(scfg or {}).get("product_width", 0.10), spin_from=spin_from)
    elif os.path.exists(os.path.join(folder, "lid0.obj")):   # moduláris szerszámosláda az íróasztalon (makett-méret)
        prod = ToolboxProduct(folder, (0.075, -0.015, 0.0742), height=(scfg or {}).get("product_height", 0.10), spin_from=spin_from)
    elif os.path.exists(os.path.join(folder, "tray1.obj")):   # a fenyő az íróasztalon
        prod = TreeProduct(folder, (0.065, -0.02, 0.0742), height=(scfg or {}).get("product_height", 0.11), spin_from=spin_from)
    else:                                                                          # pl. fidget az íróasztalon
        prod = Product(folder, (0.065, -0.02, 0.0742), size=0.07, spin_from=spin_from)
    prod.slides = None
    return prod


# szereplőhelyek az asztalon: (hely, elforgatás fokban – a középső nagyi felé fordulnak)
SLOTS = {"nagyi": ((-0.05, 0.0, 0.0), -18), "right": ((0.33, -0.07, 0.0), -38),
         "left": ((-0.25, 0.13, 0.0), 30), "back": ((0.2, 0.2, 0.0), -10)}


# ----------------------------------------------------------------- díszlet: iroda (Ferzi bemutató)

SLIDES = [
    ("Q3 SZINERGIA-STRATÉGIA 2.0", ["• Proaktív paradigmaváltás", "• Szinergiák szinergiája", "• Még több meeting a meetingekről"], "bars", "dia 3 / 87"),
    ("GONDOLKODJUNK A DOBOZON KÍVÜL", ["• …de a dobozon belül maradva", "• Minden e-mailre: „Reply All”", "• Péntek 16:55 – rövid egyeztetés"], "pie", "dia 14 / 87"),
    ("✨ ANIMÁLT ÁTMENET ✨", ["• Most jön a csillogós rész", "• Hangeffekt: whoosh", "• Még 46 dia ugyanilyen"], "arrow", "dia 41 / 87"),
    ("KÉRDÉSEK?", ["• Ha nincs, jövő héten folytatjuk", "• 8:00-kor. Hétfőn.", "• Kötelező."], "bars", "dia 87 / 87"),
]


XMAS_SLIDES = [
    ("🎄 KARÁCSONYIG: 6 NAP", ["• Megvett ajándék: 0 db", "• Pánikszint: 87%", "• Terv: majd holnap"], "bars", "dia 1 / 24"),
    ("FUTÁRSZOLGÁLAT – STÁTUSZ", ["• Szállítás: január 8.", "• Csomagpont: TELE", "• Ügyfélszolgálat: zene szól"], "pie", "dia 6 / 24"),
    ("AJÁNDÉKLISTA", ["☐ Anyós", "☐ Főnök (Secret Santa)", "☐ Mindenki más"], "arrow", "dia 12 / 24"),
    ("MEGOLDÁS: 3D-NYOMTATÁS", ["• Ma este nyomtatod", "• Holnap becsomagolod", "• Mindenki boldog"], "bars", "dia 24 / 24"),
]


def _slide_png(path, k=0, slides=None):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1280, 720
    slides = slides or SLIDES
    title, lines, chart, foot = slides[k % len(slides)]
    im = Image.new("RGB", (W, H), (245, 247, 250)); d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
    d.rectangle((0, 0, W, 110), fill=[(32, 70, 150), (150, 40, 60), (110, 50, 170), (30, 120, 90)][k % 4])
    d.text((40, 28), title, font=f(52), fill="white")
    for i, ln in enumerate(lines):
        d.text((40, 150 + i * 65), ln, font=f(38), fill=(40, 40, 50))
    cols = [(232, 92, 60), (60, 140, 220), (250, 190, 40), (90, 180, 90), (170, 90, 200)]
    if chart == "bars":
        for i, h in enumerate((120, 180, 90, 260, 140)):
            x = 760 + i * 95
            d.rectangle((x, 620 - h, x + 60, 620), fill=cols[i])
    elif chart == "pie":
        a = 0
        for i, v in enumerate((40, 25, 20, 15)):
            d.pieslice((860, 360, 1140, 640), a, a + v * 3.6, fill=cols[i]); a += v * 3.6
    else:
        d.polygon([(760, 560), (1080, 560), (1080, 500), (1200, 600), (1080, 700), (1080, 640), (760, 640)], fill=cols[2])
    d.text((40, 640), foot, font=f(30), fill=(120, 120, 130))
    im.save(path)


class Product:
    """A valódi Ferzi-modell (látvány-háló) az asztalon; a nap forog, a bolygók keringenek és forognak."""
    focus_local = (0.0, 0.0, 0.01)

    def __init__(self, folder, loc, size=0.06, spin_from=None):
        import os
        self.root = empty("product", loc)
        self.spin_from = spin_from
        cols = {"ring": (hexc("#1A1B1E"), 0.5), "sun": (hexc("#E9E7E1"), 0.4), "planet": (hexc("#E8642A"), 0.38)}
        self.parts = {}
        files = sorted(f for f in os.listdir(folder) if f.endswith(".obj"))
        objs = []
        for f in files:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.ops.wm.obj_import(filepath=os.path.join(folder, f), forward_axis="Y", up_axis="Z")
            o = bpy.context.selected_objects[0]
            kind = "ring" if "ring" in f else "sun" if "sun" in f else "planet"
            c, r = cols[kind]
            o.data.materials.clear(); o.data.materials.append(mat("prod_" + kind, c, r))
            bpy.ops.object.shade_smooth()
            objs.append((kind, o))
        # mm → jelenet: a gyűrű átmérője = size
        import mathutils
        ring = next(o for k, o in objs if k == "ring")
        span = max(ring.dimensions.x, ring.dimensions.y) or 55.0
        k = size / span
        cen = sum((o.matrix_world @ mathutils.Vector(o.location) for _, o in objs), mathutils.Vector()) / len(objs) * 0
        rc = ring.matrix_world.translation
        for kind, o in objs:
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
            o.select_set(False)
        rcen = [o for kk, o in objs if kk == "sun"][0].location.copy()
        for kind, o in objs:
            p = (o.location - rcen) * k
            o.location = (p.x, p.y, p.z)
            o.scale = (k, k, k)
            o.parent = self.root
        self.objs = objs
        self.home = {o.name: o.location.copy() for _, o in objs}

    def animate(self, ok, t):
        sl = getattr(self, "slides", None)
        if sl:
            sl[0].image = sl[1][int(t // 4.5) % len(sl[1])]
        w = 0.6 + 5.0 * (0 if self.spin_from is None else smoothstep(min(1.0, max(0.0, (t - self.spin_from) / 0.6))))
        a = w * t
        wc = a * 11 / 40                       # bolygótartó (álló gyűrű): Zs/(Zs+Zr)
        wp = wc * (1 - 29 / 9)                  # bolygók saját forgása
        for kind, o in self.objs:
            if kind == "sun":
                o.rotation_euler.z = a
            elif kind == "planet":
                h = self.home[o.name]
                c, s_ = math.cos(wc), math.sin(wc)
                o.location = (h.x * c - h.y * s_, h.x * s_ + h.y * c, h.z)
                o.rotation_euler.z = wp


class TreeProduct:
    """Fogaskerekes forgó fenyő-rendező: a csillag (tengely) negyed fordulatot tesz, a tálcák a hátsó csap körül
    felváltva balra/jobbra nyílnak (áttételek: 13/57 belső, 14/30 külső, 16/60 belső, 22/22 külső)."""
    focus_local = (0.0, 0.0, 0.05)
    P = (0.0, 27.5)                                   # csap helye (mm, a tengelyhez képest)
    RATIO = {1: -13 / 57, 2: 14 / 30, 3: -16 / 60, 4: 22 / 22}   # tálca-fordulat / csillag-fordulat (CCW+)
    COLS = {"tray": ("#0A3D18", 0.42, 0.0), "gear": ("#D49A2A", 0.3, 0.7), "shaft": ("#D49A2A", 0.3, 0.7),
            "star": ("#F2B520", 0.25, 0.8), "base": ("#4A2A16", 0.55, 0.0)}

    def __init__(self, folder, loc, height=0.11, spin_from=None):
        import os
        self.root = empty("product", loc)
        self.spin_from = spin_from
        k = height / 197.0                              # mm → jelenet (a fa teljes magassága = height)
        self.k = k
        self.focus_local = (0.0, 0.0, height * 0.5)
        self.shot_offset = (0.06, -0.34, 0.07)          # a teljes fa (csillaggal) beférjen a termék-közelibe
        self.pivots, self.spin = {}, []
        mats = {}
        for f in sorted(x for x in os.listdir(folder) if x.endswith(".obj")):
            name = f[:-4]
            bpy.ops.object.select_all(action="DESELECT")
            bpy.ops.wm.obj_import(filepath=os.path.join(folder, f), forward_axis="Y", up_axis="Z")
            o = bpy.context.selected_objects[0]
            kind = ("gear" if "gear" in name else "tray" if name.startswith("tray") else "star" if name.startswith("star")
                    else "shaft" if name == "shaft" else "base")
            if kind not in mats:
                c, r, mt = self.COLS[kind]
                mats[kind] = mat("tree_" + kind, hexc(c), r, metal=mt) if mt else mat("tree_" + kind, hexc(c), r)
            o.data.materials.clear(); o.data.materials.append(mats[kind])
            try:
                bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
            except Exception:
                bpy.ops.object.shade_flat()
            o.scale = (k, k, k)
            if name.startswith("tray"):                 # tálca + saját kereke: forgáspont a csapnál
                i = int(name[-1])
                if i not in self.pivots:
                    self.pivots[i] = empty(f"tree_pivot{i}", (self.P[0] * k, self.P[1] * k, 0.0))
                    self.pivots[i].parent = self.root
                    self.pivots[i].location = (self.P[0] * k, self.P[1] * k, 0.0)
                o.parent = self.pivots[i]
                o.location = (-self.P[0] * k, -self.P[1] * k, 0.0)
            else:
                o.parent = self.root
                o.location = (0.0, 0.0, 0.0)
                if kind in ("gear", "shaft", "star"):
                    self.spin.append(o)
        self.root.rotation_euler.z = math.radians(-25)    # kicsit ferdén, hogy a nyílás iránya látszódjon

    def knob(self, t):
        if self.spin_from is None:
            return 0.0
        u = (t - self.spin_from - 0.3) / 1.4             # 1,4 mp alatt nyílik ki
        return 90.0 * smoothstep(min(1.0, max(0.0, u)))

    def animate(self, ok, t):
        sl = getattr(self, "slides", None)
        if sl:
            sl[0].image = sl[1][int(t // 4.5) % len(sl[1])]
        a = self.knob(t)
        for o in self.spin:
            o.rotation_euler.z = math.radians(-a)
        for i, pv in self.pivots.items():
            pv.rotation_euler.z = math.radians(a * self.RATIO[i])


def build_office(scfg=None, spin_from=None):
    import os
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    home = (scfg or {}).get("set") == "otthon"
    w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#2A2F38"), 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.3
    # padló (szőnyegpadló) és hátfal
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat("carpet", hexc("#8A6A4C" if home else "#5C6470"), 0.8 if home else 0.95))
    box("wall", (0, 0.62, 1), (8, 0.1, 3), mat("owall", hexc("#D9CDBA" if home else "#C9CED6"), 0.9), 0)
    if home:
        return _build_home(scfg, spin_from)
    # vetítővászon a diával
    pngs = []
    sls = XMAS_SLIDES if (scfg or {}).get("slides") == "xmas" else SLIDES
    for k in range(len(sls)):
        pngs.append(f"/tmp/ferzi_slide_{k}.png"); _slide_png(pngs[-1], k, sls)
    png = pngs[0]
    box("screenframe", (0.12, 0.565, 0.3), (0.5, 0.01, 0.3), mat("sfr", hexc("#2B2E34"), 0.4), 0.004)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.12, 0.558, 0.3), rotation=(math.pi / 2, 0, 0))
    sl = bpy.context.object; sl.scale = (0.48, 0.27, 1); sl.data.materials.append(_img_mat("slide", png, emit=0.9))
    # tárgyalóasztal (magas asztal a figurák között)
    wood = mat("otable", hexc("#E9E4DA"), 0.45)
    box("tabletop", (0.14, 0.03, 0.068), (0.26, 0.16, 0.008), wood, 0.004)
    leg = mat("oleg", hexc("#3A3D44"), 0.3, metal=0.6)
    cyl("tleg", (0.14, 0.03, 0.034), 0.006, 0.064, leg, verts=16)
    cyl("tfoot", (0.14, 0.03, 0.002), 0.035, 0.004, leg, verts=24)
    # laptop + bögrék
    box("lapbase", (0.21, 0.06, 0.074), (0.06, 0.04, 0.003), mat("lap", hexc("#8E939B"), 0.3, metal=0.5), 0.001)
    box("lapscr", (0.21, 0.081, 0.093), (0.06, 0.003, 0.038), mat("lapscr", hexc("#4E7FD6"), 0.3, emit=0.6), 0.001)
    for i, (x, y, c) in enumerate([(0.05, 0.08, "#F2F0EA"), (0.26, -0.01, "#C8442F")]):
        cyl(f"mug{i}", (x, y, 0.082), 0.009, 0.019, mat(f"mug{i}", hexc(c), 0.35), verts=24)
    # növény, óra, ablakfény
    cyl("opot", (-0.32, 0.4, 0.05), 0.05, 0.1, mat("opot", hexc("#F2F0EA"), 0.5), verts=32)
    for i, (x, y, z, r) in enumerate([(0, 0, 0.14, 0.06), (0.04, 0.02, 0.19, 0.045), (-0.03, -0.01, 0.2, 0.04)]):
        sphere(f"oleaf{i}", (-0.32 + x, 0.4 + y, z), (r, r, r * 1.3), mat("oleaf", hexc("#3E7A46"), 0.6), None, 16)
    cyl("clock", (-0.18, 0.566, 0.42), 0.04, 0.006, mat("clock", hexc("#F5F5F2"), 0.4), rot=(math.pi / 2, 0, 0), verts=32)
    box("hand1", (-0.18, 0.561, 0.43), (0.003, 0.002, 0.025), mat("hand", hexc("#1C1C1E"), 0.3), 0)
    box("win", (0.62, 0.56, 0.35), (0.3, 0.02, 0.4), mat("winl", hexc("#DDEBFF"), 0.2, emit=1.6), 0)

    def area(name, loc, target, power, color, size):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = name
        l.data.energy, l.data.color, l.data.size = power, color, size
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    area("key", (-0.4, -0.6, 0.6), (0.05, 0, 0.12), 16, (1, 0.95, 0.9), 0.5)
    area("rim", (0.45, 0.45, 0.4), (0.1, 0, 0.14), 30, (0.8, 0.88, 1), 0.25)
    area("rim2", (-0.4, 0.4, 0.3), (0, 0, 0.12), 18, (0.85, 0.9, 1), 0.2)
    area("fill", (0.6, -0.5, 0.2), (0.1, 0, 0.1), 4, (1, 0.95, 0.9), 0.6)
    area("prodkey", (0.12, -0.12, 0.25), (0.12, -0.01, 0.075), 3, (1, 1, 1), 0.12)
    folder = os.path.join(ASSETS, "products", (scfg or {}).get("product", "fidget"))
    if os.path.exists(os.path.join(folder, "tray1.obj")):   # fogaskerekes fenyő-rendező
        prod = TreeProduct(folder, (0.12, -0.005, 0.0725), height=(scfg or {}).get("product_height", 0.11), spin_from=spin_from)
    else:
        prod = Product(folder, (0.12, -0.005, 0.0725), size=0.07, spin_from=spin_from)
    # a vetítőn váltakozó diák (kb. 4,5 mp-enként) – legyen mozgás a háttérben is
    node = next((nd for nd in sl.data.materials[0].node_tree.nodes if nd.type == "TEX_IMAGE"), None)
    prod.slides = (node, [bpy.data.images.load(p_) for p_ in pngs]) if node else None
    return prod
