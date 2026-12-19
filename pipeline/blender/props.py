"""Témakellékek és hangulatok a figura-díszlethez.

Minden kellék a KELLÉK-HELYRE kerül (a nagyi bal oldalán, elöl), figura-léptékben.
A brief `scene` része választja ki őket:
  scene: {props: [pogacsa], mood: reggel|delutan|este|ejjel, cloth: "#hex", decor: karacsony}
"""
import math
import os

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

from scene import box, cyl, empty, hexc, mat, sphere

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "..", "assets", "fonts")
TEX = "/tmp/props_tex"
SPOT = Vector((-0.2, -0.07, 0.0))


def _font(size, bold=True):
    return ImageFont.truetype(os.path.join(FONTS, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), size)


def _tex(name, draw_fn, size=(512, 1024), bg=(250, 246, 238)):
    os.makedirs(TEX, exist_ok=True)
    im = Image.new("RGB", size, bg)
    draw_fn(ImageDraw.Draw(im), im)
    p = os.path.join(TEX, name + ".png")
    im.save(p)
    return p


def _img_mat(name, path, emit=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


def _plane(name, size, loc, rot, material, parent):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0), rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0], size[1], 1)
    o.data.materials.append(material)
    o.parent = parent
    o.location = loc
    return o


def _text(body, size, loc, rot, material, parent, extrude=0.0008):
    bpy.ops.object.text_add(location=(0, 0, 0), rotation=rot)
    t = bpy.context.object
    t.data.body = body
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.size = size
    t.data.extrude = extrude
    t.data.materials.append(material)
    t.parent = parent
    t.location = loc
    return t


def _phone(R, screen_path, loc=(0, 0, 0), tilt=70, emit=1.2):
    """Telefon kis tartón, a kijelzőn a megadott kép (álló)."""
    ph = empty("phone", loc, R)
    ph.rotation_euler = (math.radians(tilt - 90), 0, 0)
    box("ph_body", (0, 0, 0.04), (0.042, 0.006, 0.082), mat("ph_case", hexc("#2A2D33"), 0.3), 0.004, ph)
    _plane("ph_screen", (0.037, 0.075), (0, -0.0032, 0.04), (math.pi / 2, 0, 0),
           _img_mat("ph_scr", screen_path, emit=emit), ph)
    box("ph_stand", (0, 0.012, 0.012), (0.03, 0.02, 0.024), mat("ph_stand", hexc("#C9A54A"), 0.4), 0.003, R)
    return ph


# ----------------------------------------------------------------- textúrák (telefon-képernyők, papírok)

def tex_family_site():
    def d(dr, im):
        dr.rectangle([0, 0, 512, 110], fill=(143, 165, 138))
        dr.text((30, 35), "Nagyi meséi – család", font=_font(34), fill=(255, 255, 255))
        y = 150
        items = [("Mama, milyen volt az első munkahelyed?", "Még nincs a könyvön", (232, 163, 61)),
                 ("Hogyan ismerkedtetek meg papával?", "A könyvön", (120, 160, 110)),
                 ("Mi volt a kedvenc játékod?", "Meghallgatható", (90, 130, 170))]
        for q, badge, col in items:
            dr.rounded_rectangle([24, y, 488, y + 200], 22, fill=(255, 255, 255), outline=(220, 210, 195), width=3)
            words, line, lines = q.split(), "", []
            for w in words:
                if len(line + " " + w) > 22:
                    lines.append(line)
                    line = w
                else:
                    line = (line + " " + w).strip()
            lines.append(line)
            for i, l in enumerate(lines):
                dr.text((48, y + 22 + i * 40), l, font=_font(30), fill=(50, 45, 40))
            dr.rounded_rectangle([48, y + 140, 48 + 16 * len(badge) + 30, y + 182], 20, fill=col)
            dr.text((63, y + 146), badge, font=_font(24), fill=(255, 255, 255))
            y += 230
    return _tex("family_site", d)


def tex_player():
    def d(dr, im):
        dr.rectangle([0, 0, 512, 1024], fill=(40, 36, 34))
        dr.text((40, 60), "Nagyi meséi", font=_font(40), fill=(241, 231, 211))
        dr.rounded_rectangle([60, 180, 452, 560], 30, fill=(143, 165, 138))
        dr.ellipse([186, 280, 326, 420], fill=(241, 231, 211))
        dr.polygon([(240, 315), (240, 385), (295, 350)], fill=(143, 165, 138))
        dr.text((40, 620), "Amikor 16 évesen", font=_font(34), fill=(255, 255, 255))
        dr.text((40, 665), "eltévedtem Pesten", font=_font(34), fill=(255, 255, 255))
        dr.rounded_rectangle([40, 760, 472, 772], 6, fill=(90, 85, 80))
        dr.rounded_rectangle([40, 760, 260, 772], 6, fill=(232, 163, 61))
        dr.text((40, 790), "2:14", font=_font(26, False), fill=(200, 190, 180))
        dr.text((410, 790), "4:05", font=_font(26, False), fill=(200, 190, 180))
    return _tex("player", d)


def tex_forehead():
    def d(dr, im):
        dr.rectangle([0, 0, 1024, 768], fill=(60, 70, 80))
        dr.ellipse([150, 330, 870, 1100], fill=(232, 180, 142))
        dr.ellipse([170, 300, 850, 560], fill=(216, 211, 204))
        dr.rounded_rectangle([330, 40, 700, 140], 30, fill=(0, 0, 0))
        dr.text((365, 62), "Hallotok?", font=_font(52), fill=(255, 255, 255))
    return _tex("forehead", d, size=(1024, 768))


def tex_family_tree():
    def d(dr, im):
        dr.line([(512, 700), (512, 420)], fill=(120, 80, 50), width=14)
        for x in (256, 512, 768):
            dr.line([(512, 420), (x, 260)], fill=(120, 80, 50), width=8)
            dr.ellipse([x - 70, 150, x + 70, 270], outline=(90, 140, 80), width=8)
        dr.ellipse([400, 680, 624, 800], outline=(200, 90, 80), width=8)
        dr.text((470, 718), "Lili", font=_font(40), fill=(200, 90, 80))
        for i, x in enumerate((140, 300, 460, 620, 780, 900)):
            dr.text((x, 60), "?", font=_font(70), fill=(60, 60, 140))
        dr.text((60, 870), "Családfa – Lili, 3.b", font=_font(40, False), fill=(60, 60, 140))
    return _tex("family_tree", d, size=(1024, 1000), bg=(252, 250, 244))


def tex_postcard():
    def d(dr, im):
        dr.rectangle([0, 0, 1024, 340], fill=(70, 150, 215))
        dr.rectangle([0, 340, 1024, 700], fill=(30, 110, 180))
        for x in (120, 300, 520, 760):
            dr.rectangle([x, 230, x + 130, 360], fill=(250, 250, 250))
            dr.ellipse([x + 20, 170, x + 110, 260], fill=(40, 90, 190))
        dr.ellipse([830, 40, 960, 170], fill=(255, 220, 90))
        dr.text((40, 560), "Üdvözlet", font=_font(80), fill=(255, 255, 255))
        dr.text((40, 640), "Görögországból!", font=_font(48), fill=(255, 255, 255))
    return _tex("postcard", d, size=(1024, 720))


def tex_cards(i, q):
    def d(dr, im):
        dr.rectangle([0, 0, 512, 120], fill=(143, 165, 138))
        dr.text((30, 36), f"Kérdés #{i}", font=_font(40), fill=(255, 255, 255))
        words, line, y = q.split(), "", 180
        for w in words:
            if len(line + " " + w) > 16:
                dr.text((36, y), line, font=_font(42), fill=(60, 50, 45))
                y += 58
                line = w
            else:
                line = (line + " " + w).strip()
        dr.text((36, y), line, font=_font(42), fill=(60, 50, 45))
    return _tex(f"card{i}", d, size=(512, 720), bg=(250, 244, 232))


def tex_ticket(title, col):
    def d(dr, im):
        dr.rectangle([0, 0, 640, 280], fill=col)
        dr.rectangle([480, 0, 488, 280], fill=(255, 255, 255))
        dr.text((40, 70), title, font=_font(84), fill=(255, 255, 255))
        dr.text((40, 180), "1974", font=_font(48, False), fill=(255, 240, 220))
    return _tex("ticket_" + title, d, size=(640, 280))


def tex_photo(seed):
    def d(dr, im):
        cols = [(196, 160, 120), (170, 140, 110), (210, 180, 140), (160, 130, 100)]
        dr.rectangle([0, 0, 300, 400], fill=cols[seed % 4])
        dr.ellipse([90, 90, 210, 210], fill=(120, 90, 70))
        dr.ellipse([60, 200, 240, 420], fill=(90, 70, 60))
        dr.rectangle([0, 0, 300, 400], outline=(250, 245, 235), width=16)
    return _tex(f"photo{seed}", d, size=(300, 400))


# ----------------------------------------------------------------- kellékek

def p_pogacsa(R):
    plate = mat("pl", hexc("#F6F1E7"), 0.25)
    cyl("pl_plate", (0, 0, 0.004), 0.065, 0.006, plate, parent=R, verts=48)
    gold = mat("pogi", hexc("#D9A441"), 0.55)
    top = mat("pogi_top", hexc("#B9772E"), 0.5)
    pos = [(0, 0), (0.028, 0.012), (-0.026, 0.016), (0.012, -0.027), (-0.016, -0.024), (0.03, -0.018), (-0.033, -0.005)]
    for i, (x, y) in enumerate(pos):
        cyl(f"pogi{i}", (x, y, 0.014), 0.0135, 0.016, gold, parent=R, verts=24)
        sphere(f"pogit{i}", (x, y, 0.022), (0.0128, 0.0128, 0.004), top, R, 16)
    pin = cyl("pin", (0.02, 0.1, 0.012), 0.012, 0.13, mat("pinw", hexc("#C99A63"), 0.5), rot=(0, math.pi / 2, 0.3), parent=R)
    bag = box("flour", (-0.06, 0.09, 0.04), (0.05, 0.035, 0.08), mat("flourb", hexc("#F3EFE6"), 0.8), 0.006, R)
    _text("LISZT", 0.012, (-0.06, 0.071, 0.045), (math.pi / 2, 0, 0), mat("fl_t", hexc("#B8524E"), 0.6), R)
    return Vector((0, 0, 0.02))


def p_photo_album(R):
    cover = mat("alb", hexc("#7A2E3A"), 0.6)
    page = mat("albp", hexc("#F4ECDD"), 0.8)
    for sd in (-1, 1):
        a = empty(f"albhalf{sd}", (0, 0, 0.004), R)
        a.rotation_euler = (0, math.radians(-8 * sd), 0)
        box(f"albc{sd}", (0.048 * sd, 0, 0), (0.094, 0.072, 0.004), cover, 0.002, a)
        box(f"albp{sd}", (0.046 * sd, 0, 0.0028), (0.088, 0.066, 0.002), page, 0.001, a)
        for j, (dx, dy) in enumerate(((-0.02, 0.014), (0.02, -0.014))):
            _plane(f"albph{sd}{j}", (0.032, 0.026), (0.046 * sd + dx, dy, 0.0042), (0, 0, 0.08 * j * sd),
                   _img_mat(f"albph{sd}{j}", tex_photo(j + (sd > 0) * 2)), a)
    return Vector((0, 0, 0.01))


def p_phone_site(R):
    _phone(R, tex_family_site())
    return Vector((0, 0, 0.045))


def p_player(R):
    _phone(R, tex_player())
    hp = mat("hp", hexc("#2F3B52"), 0.4)
    for sd in (-1, 1):
        cyl(f"hp_cup{sd}", (0.05 + 0.025 * sd, -0.02, 0.008), 0.014, 0.012, hp, parent=R, verts=24)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.003, location=(0, 0, 0))
    b = bpy.context.object
    b.data.materials.append(hp)
    b.parent = R
    b.location = (0.05, -0.02, 0.01)
    b.scale = (1, 0.6, 1)
    return Vector((0, 0, 0.045))


def p_tablet_call(R):
    t = empty("tab", (0, 0, 0), R)
    t.rotation_euler = (math.radians(-15), 0, 0)
    box("tab_body", (0, 0, 0.045), (0.12, 0.006, 0.09), mat("tabc", hexc("#2A2D33"), 0.3), 0.005, t)
    _plane("tab_scr", (0.11, 0.08), (0, -0.0032, 0.045), (math.pi / 2, 0, 0), _img_mat("tab_scr", tex_forehead(), 1.2), t)
    return Vector((0, 0, 0.045))


def p_fishing(R):
    fish = mat("fish", hexc("#8FA0A8"), 0.35, metal=0.2)
    belly = mat("fishb", hexc("#E6D8B8"), 0.5)
    f = empty("fish", (0, 0, 0.022), R)
    f.rotation_euler = (0, 0, math.radians(15))
    sphere("fish_body", (0, 0, 0), (0.06, 0.016, 0.025), fish, f, 32)
    sphere("fish_belly", (0, -0.004, -0.008), (0.05, 0.013, 0.014), belly, f, 24)
    bpy.ops.mesh.primitive_cone_add(radius1=0.022, depth=0.03, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
    tail = bpy.context.object
    tail.data.materials.append(fish)
    tail.parent = f
    tail.location = (-0.068, 0, 0)
    tail.scale = (1, 0.3, 1)
    sphere("fish_eye", (0.045, -0.013, 0.007), (0.005, 0.003, 0.005), mat("fe", hexc("#111111"), 0.1), f, 12)
    rod = mat("rod", hexc("#6B4429"), 0.4)
    cyl("rod", (0.03, 0.07, 0.07), 0.0025, 0.2, rod, rot=(0.0, math.radians(55), 0.4), parent=R, verts=8)
    cyl("reel", (-0.04, 0.05, 0.02), 0.01, 0.008, mat("reel", hexc("#C9A54A"), 0.3, metal=0.6), rot=(math.pi / 2, 0, 0), parent=R)
    return Vector((0, 0, 0.025))


def p_sync_cable(R):
    _phone(R, tex_family_site(), loc=(0, 0, 0))
    cable = bpy.data.curves.new("cable", "CURVE")
    cable.dimensions = "3D"
    cable.bevel_depth = 0.0018
    sp = cable.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [(0, -0.01, 0.003), (0.15, -0.09, 0.002), (0.3, 0.0, 0.004)]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new("cable", cable)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat("cablem", hexc("#F2F2F2"), 0.4))
    o.parent = R
    pot = mat("pot", hexc("#B8524E"), 0.35)
    cyl("coffee", (-0.07, 0.07, 0.035), 0.025, 0.07, pot, parent=R, verts=32)
    sphere("coffee_lid", (-0.07, 0.07, 0.072), (0.02, 0.02, 0.008), pot, R, 16)
    return Vector((0.05, 0, 0.03))


def p_family_tree(R):
    _plane("tree_paper", (0.13, 0.127), (0, 0, 0.001), (0, 0, math.radians(8)), _img_mat("tree", tex_family_tree()), R)
    for i, c in enumerate(("#C0392B", "#2E86C1", "#27AE60")):
        cyl(f"crayon{i}", (0.07, -0.03 + i * 0.012, 0.004), 0.0035, 0.06, mat(f"cr{i}", hexc(c), 0.5),
            rot=(0, math.pi / 2, 0.2 * i), parent=R, verts=12)
    return Vector((0, 0, 0.005))


def p_postcard(R):
    _plane("postcard", (0.1, 0.07), (0, 0, 0.0012), (0, 0, math.radians(-10)), _img_mat("pc", tex_postcard()), R)
    sg = mat("sung", hexc("#1C1C1C"), 0.1, metal=0.3)
    for sd in (-1, 1):
        sphere(f"lens{sd}", (0.06 + 0.017 * sd, 0.06, 0.006), (0.015, 0.012, 0.004), sg, R, 16)
    cyl("sg_bridge", (0.06, 0.06, 0.007), 0.0015, 0.012, sg, rot=(0, math.pi / 2, 0), parent=R, verts=8)
    return Vector((0, 0, 0.005))


def p_lullaby(R):
    wood = mat("crw", hexc("#C99A63"), 0.5)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.09, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
    c = bpy.context.object
    c.data.materials.append(wood)
    c.parent = R
    c.location = (0, 0.02, 0.04)
    c.scale = (1, 1, 1)
    sphere("blanket", (0, 0.02, 0.055), (0.045, 0.035, 0.014), mat("blk", hexc("#F2C6CF"), 0.9), R, 24)
    sphere("baby", (0.028, 0.02, 0.066), (0.012, 0.012, 0.012), mat("bb", hexc("#E8B48E"), 0.55), R, 16)
    note = mat("note", hexc("#FFE3B0"), 0.3, emit=3.0)
    for i in range(3):
        _text("♪", 0.03, (-0.02 + i * 0.03, 0.0, 0.11 + 0.025 * (i % 2)), (math.pi / 2, 0, 0.2 * i), note, R)
    return Vector((0, 0.02, 0.06))


def p_cake80(R):
    cake = mat("cake", hexc("#F4E1D2"), 0.6)
    cream = mat("cream", hexc("#FFFFFF"), 0.5)
    cyl("cake1", (0, 0, 0.02), 0.045, 0.04, cake, parent=R, verts=48)
    cyl("cake_top", (0, 0, 0.041), 0.046, 0.004, cream, parent=R, verts=48)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        sphere(f"berry{i}", (0.04 * math.cos(a), 0.04 * math.sin(a), 0.045), (0.005, 0.005, 0.005),
               mat("berry", hexc("#C0392B"), 0.3), R, 10)
    _text("80", 0.03, (0, -0.005, 0.065), (math.pi / 2, 0, 0), mat("c80", hexc("#E8A33D"), 0.3), R, extrude=0.004)
    sphere("flame", (0, -0.005, 0.088), (0.004, 0.004, 0.008), mat("flm", hexc("#FFB347"), 0.2, emit=12), R, 12)
    cols = ["#8C6E54", "#8C6E54", "#3F6E8C", "#9A3B3B"]
    for i, c in enumerate(cols):
        box(f"sw{i}", (-0.09, 0.07, 0.006 + i * 0.011), (0.07, 0.055, 0.01), mat(f"sw{i}", hexc(c), 0.9), 0.003, R)
        bpy.context.object.rotation_euler = (0, 0, math.radians((i * 9) % 20 - 10))
    return Vector((0, 0, 0.05))


def p_question_cards(R):
    qs = ["Mi volt a legnagyobb csínytevésed?", "Hogyan ismerkedtetek meg?", "Mi volt az első munkahelyed?",
          "Milyen volt a gyerekkorod?", "Mire vagy a legbüszkébb?"]
    for i, q in enumerate(qs):
        c = empty(f"card{i}", (0, 0, 0.001 + i * 0.0012), R)
        c.rotation_euler = (0, 0, math.radians(-30 + i * 15))
        _plane(f"cardp{i}", (0.05, 0.07), (0, 0.03, 0), (0, 0, 0), _img_mat(f"card{i}", tex_cards(i + 1, q)), c)
    return Vector((0, 0.03, 0.005))


def p_tickets(R):
    _plane("t_mozi", (0.08, 0.035), (0, 0.0, 0.0012), (0, 0, math.radians(12)),
           _img_mat("tm", tex_ticket("MOZI", (184, 82, 78))), R)
    _plane("t_bucsu", (0.08, 0.035), (0.01, -0.03, 0.0024), (0, 0, math.radians(-8)),
           _img_mat("tb", tex_ticket("BÚCSÚ", (63, 79, 107))), R)
    hm = mat("heart", hexc("#E05B6B"), 0.4)
    for sd in (-1, 1):
        sphere(f"heart{sd}", (0.07 + 0.008 * sd, 0.03, 0.012), (0.011, 0.008, 0.011), hm, R, 16)
    bpy.ops.mesh.primitive_cone_add(radius1=0.016, depth=0.02, location=(0, 0, 0), rotation=(math.pi, 0, 0))
    k = bpy.context.object
    k.data.materials.append(hm)
    k.parent = R
    k.location = (0.07, 0.03, 0.0)
    return Vector((0, 0, 0.005))


def p_bejgli(R):
    plate = mat("pl2", hexc("#F6F1E7"), 0.25)
    cyl("bj_plate", (0, 0, 0.004), 0.07, 0.006, plate, parent=R, verts=48)
    crust = mat("bj_crust", hexc("#B5733A"), 0.45)
    dough = mat("bj_dough", hexc("#F1DDB8"), 0.6)
    for i, (x, col) in enumerate(((-0.03, "#2E2424"), (0.03, "#6B4429"))):   # mákos és diós rúd
        cyl(f"bejgli{i}", (x, 0.02, 0.019), 0.017, 0.07, crust, rot=(math.pi / 2, 0, 0), parent=R, verts=32)
        fill = mat(f"bj_fill{i}", hexc(col), 0.6)
        # a vágott vége a kamera felé: koncentrikus gyűrűk = csiga
        for j, (r, m_) in enumerate(((0.0165, crust), (0.0135, dough), (0.011, fill), (0.0082, dough), (0.0055, fill), (0.003, dough))):
            cyl(f"bjr{i}{j}", (x, -0.016 - 0.0004 * j, 0.019), r, 0.004, m_, rot=(math.pi / 2, 0, 0), parent=R, verts=32)
    return Vector((0, 0, 0.02))


PROPS = {
    "pogacsa": p_pogacsa, "fotoalbum": p_photo_album, "telefon_csaladi_oldal": p_phone_site,
    "telefon_lejatszo": p_player, "videohivas": p_tablet_call, "horgasz": p_fishing,
    "szinkron_kabel": p_sync_cable, "csaladfa": p_family_tree, "kepeslap": p_postcard,
    "altatodal": p_lullaby, "torta80": p_cake80, "kerdeskartyak": p_question_cards,
    "mozijegy": p_tickets, "bejgli": p_bejgli,
}


def build(names):
    """A kellékek a kellék-helyre; visszaadja a fókuszpontot (világ-koordináta)."""
    focus = SPOT + Vector((0, 0, 0.03))
    for i, n in enumerate(names or []):
        fn = PROPS.get(n)
        if not fn:
            print(f"[props] ismeretlen kellék: {n}")
            continue
        R = empty(f"prop_{n}", SPOT + Vector((0.0, 0.09 * i, 0)))
        R.rotation_euler = (0, 0, math.radians(14))
        f = fn(R)
        if i == 0:
            focus = R.location + f
    # a teáscsésze ilyenkor hátrébb kerül, hogy ne takarja a kelléket
    for name in ("saucer", "cup", "tea", "Torus", "Torus.001"):
        o = bpy.data.objects.get(name)
        if o and o.parent is None and names:
            o.location.x += 0.4
            o.location.y += 0.28
    return focus


# ----------------------------------------------------------------- hangulat

MOODS = {
    #           kulcsfény, ablak (szín, erősség), lámpák, háttér
    "reggel":  dict(key=16, key_col=(1.0, 0.95, 0.88), win=("#FFF6E0", 3.0), bok=6, bg="#5A4636", rim_col=(1, 0.9, 0.75)),
    "delutan": dict(key=14, key_col=(1.0, 0.88, 0.75), win=("#FFE9C4", 1.8), bok=10, bg="#3A2A20", rim_col=(1, 0.7, 0.45)),
    "este":    dict(key=9, key_col=(1.0, 0.78, 0.55), win=("#5A6C9A", 0.6), bok=16, bg="#22170F", rim_col=(1, 0.6, 0.35)),
    "ejjel":   dict(key=6, key_col=(0.85, 0.85, 1.0), win=("#8FA8E0", 1.2), bok=8, bg="#10131C", rim_col=(0.7, 0.8, 1.0)),
}


def apply_mood(mood=None, cloth=None, decor=None):
    m = MOODS.get(mood or "delutan", MOODS["delutan"])
    if (k := bpy.data.objects.get("key")):
        k.data.energy = m["key"]
        k.data.color = m["key_col"]
    for n in ("rim", "rim2"):
        if (r := bpy.data.objects.get(n)):
            r.data.color = m["rim_col"]
    if (wl := bpy.data.materials.get("winl")):
        b = wl.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (*hexc(m["win"][0]), 1)
        b.inputs["Base Color"].default_value = (*hexc(m["win"][0]), 1)
        b.inputs["Emission Strength"].default_value = m["win"][1]
    for i in range(9):
        if (bm := bpy.data.materials.get(f"b{i}")):
            bm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = m["bok"]
    w = bpy.context.scene.world
    w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc(m["bg"]), 1)
    if cloth and (lm := bpy.data.materials.get("lace")):
        lm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hexc(cloth), 1)
    if mood == "ejjel":   # hold az ablakban
        sphere("moon", (-0.32, 1.32, 0.75), (0.06, 0.01, 0.06), mat("moon", hexc("#F4F1E0"), 0.3, emit=6), None, 24)
    if decor == "karacsony":
        cols = ["#FF4D4D", "#FFD24D", "#4DFF88", "#4DB8FF"]
        for i in range(26):
            x = -0.9 + i * 0.07
            z = 0.95 - 0.06 * math.sin(math.pi * ((i % 9) / 8))
            sphere(f"xl{i}", (x, 1.33, z), (0.012, 0.012, 0.016), mat(f"xl{i}", hexc(cols[i % 4]), 0.3, emit=14), None, 10)
        tree = mat("xtree", hexc("#2E6B3F"), 0.7)
        for j, (r, z) in enumerate(((0.16, 0.12), (0.12, 0.3), (0.08, 0.45))):
            bpy.ops.mesh.primitive_cone_add(radius1=r, depth=0.22, location=(0.75, 0.9, z))
            bpy.context.object.data.materials.append(tree)
        sphere("xstar", (0.75, 0.9, 0.58), (0.03, 0.03, 0.03), mat("xstar", hexc("#FFD24D"), 0.2, emit=10), None, 12)


# ----------------------------------------------------------------- kerti terasz (esti kerti buli)
def tex_dusk_sky():
    """Alkonyi égbolt: mélykékből narancsba, halvány csillagokkal."""
    w, h = 512, 512
    im = Image.new("RGB", (w, h))
    top, mid, low = (22, 30, 62), (70, 62, 110), (232, 132, 84)
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        a, b, k = (top, mid, t / 0.55) if t < 0.55 else (mid, low, (t - 0.55) / 0.45)
        c = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
        for x in range(w):
            px[x, y] = c
    d = ImageDraw.Draw(im)
    import random
    rnd = random.Random(7)
    for _ in range(60):
        x, y = rnd.randrange(w), rnd.randrange(int(h * 0.45))
        d.ellipse((x, y, x + 1.5, y + 1.5), fill=(240, 236, 220))
    os.makedirs(TEX, exist_ok=True)
    p = os.path.join(TEX, "dusk_sky.png")
    im.save(p)
    return p


def build_garden():
    """A szobát kerti teraszra cseréli: alkonyi ég, fakerítés, bokrok, fák, színes égősor."""
    for o in list(bpy.data.objects):
        if o.name in ("wall", "win", "curt-1", "curt1", "photoframe", "photo") or o.name.startswith("bok"):
            bpy.data.objects.remove(o, do_unlink=True)
    sky = _plane("sky", (9, 4.2), (0, 2.6, 1.6), (math.pi / 2, 0, math.pi), _img_mat("sky", tex_dusk_sky(), emit=1.4), None)
    wood = mat("fence", hexc("#C9A27A"), 0.8)
    for i in range(29):     # léckerítés
        x = -2.1 + i * 0.15
        box(f"pick{i}", (x, 1.15, 0.24), (0.09, 0.025, 0.48), wood, 0.012)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.064, depth=0.06, location=(x, 1.15, 0.51), rotation=(0, 0, math.pi / 4))
        bpy.context.object.data.materials.append(wood)
    for z in (0.12, 0.36):
        box(f"rail{z}", (0, 1.17, z), (4.4, 0.02, 0.05), wood, 0.005)
    greens = [mat(f"bush{i}", hexc(c), 0.85) for i, c in enumerate(["#2F5A34", "#3B6B3A", "#26492C"])]
    import random
    rnd = random.Random(3)
    for i in range(22):     # bokrok a kerítés előtt és mögött
        x = -2.0 + i * 0.19 + rnd.uniform(-0.05, 0.05)
        r = rnd.uniform(0.09, 0.16)
        y = 1.05 if i % 3 else 1.3
        sphere(f"bush{i}", (x, y, r * 0.7), (r, r * 0.8, r * 0.9), greens[i % 3], None, 16)
    trunk = mat("trunk", hexc("#4A3426"), 0.9)
    for i, (x, s) in enumerate(((-1.5, 1.0), (-0.75, 0.8), (0.9, 1.1), (1.6, 0.9))):
        cyl(f"trunk{i}", (x, 1.9, 0.5 * s), 0.04 * s, 1.0 * s, trunk, verts=10)
        sphere(f"crown{i}", (x, 1.9, 1.05 * s), (0.38 * s, 0.3 * s, 0.34 * s), greens[(i + 1) % 3], None, 20)
    # égősor: két oszlop között belógó füzér, váltakozó meleg színek
    pole = mat("pole", hexc("#3E2C20"), 0.7)
    for x in (-1.05, 1.05):
        cyl(f"pole{x}", (x, 0.85, 0.5), 0.012, 1.0, pole, verts=10)
    cols = ["#FFC86B", "#FF8A5B", "#FFE6A8", "#9FD6FF", "#FF7AA8"]
    n = 30
    for i in range(n + 1):
        t = i / n
        x = -1.05 + 2.1 * t
        z = 0.98 - 0.22 * math.sin(math.pi * t)
        if i < n:
            x2 = -1.05 + 2.1 * (i + 1) / n
            z2 = 0.98 - 0.22 * math.sin(math.pi * (i + 1) / n)
            L = math.hypot(x2 - x, z2 - z)
            cyl(f"wire{i}", ((x + x2) / 2, 0.85, (z + z2) / 2), 0.0018, L, pole,
                rot=(0, math.atan2(x2 - x, z2 - z), 0), verts=6)
        if 0 < i < n:
            sphere(f"bulb{i}", (x, 0.85, z - 0.025), (0.014, 0.014, 0.02),
                   mat(f"bulb{i}", hexc(cols[i % len(cols)]), 0.3, emit=5), None, 10)
    # meleg fény az égősorból
    bpy.ops.object.light_add(type="AREA", location=(0, 0.75, 0.9))
    l = bpy.context.object
    l.data.energy, l.data.color, l.data.size = 22, (1, 0.75, 0.5), 1.6
    l.rotation_euler = (math.radians(35), 0, 0)
    w = bpy.context.scene.world
    w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#1A1E33"), 1)


# ----------------------------------------------------------------- új díszletek (2026-12-19): konyha, nappali
def _clear_room():
    for o in list(bpy.data.objects):
        if o.name in ("wall", "win", "curt-1", "curt1", "photoframe", "photo") or o.name.startswith("bok"):
            bpy.data.objects.remove(o, do_unlink=True)


def tex_tiles():
    def draw(d, im):
        w, h = im.size
        n = 8
        for i in range(n):
            for j in range(n * 2):
                c = (238, 240, 236) if (i + j) % 2 else (214, 226, 230)
                d.rectangle([i * w // n + 2, j * h // (2 * n) + 2, (i + 1) * w // n - 2, (j + 1) * h // (2 * n) - 2], fill=c)
    return _tex("tiles", draw, size=(512, 1024), bg=(180, 186, 188))


def build_kitchen():
    """Nagyi konyhája: csempés fal, felső és alsó szekrények, tűzhely lábassal, ablak muskátlival, lógó serpenyők."""
    _clear_room()
    _plane("tilewall", (4.0, 2.0), (0, 1.42, 1.0), (math.pi / 2, 0, math.pi), _img_mat("tilewall", tex_tiles()), None)
    cab = mat("cab", hexc("#E8DCC4"), 0.5)
    knob = mat("knob", hexc("#B08850"), 0.3, metal=0.7)
    top = mat("worktop", hexc("#7A5A3E"), 0.5)
    for i in range(6):                                    # alsó szekrénysor + munkalap
        x = -1.05 + i * 0.42
        box(f"lcab{i}", (x, 1.18, 0.22), (0.4, 0.4, 0.44), cab, 0.01)
        sphere(f"lk{i}", (x + 0.14, 0.975, 0.36), (0.012, 0.012, 0.012), knob, None, 10)
    box("worktop", (0, 1.18, 0.455), (2.6, 0.44, 0.03), top, 0.006)
    for i in range(5):                                    # felső szekrények
        x = -1.0 + i * 0.5
        if abs(x) < 0.3:
            continue
        box(f"ucab{i}", (x, 1.3, 1.05), (0.46, 0.22, 0.42), cab, 0.01)
    box("stove", (0.0, 1.17, 0.47), (0.5, 0.36, 0.012), mat("stove", hexc("#2A2A2C"), 0.3), 0.004)
    pot = mat("pot", hexc("#C4473B"), 0.35)
    cyl("pot", (0.0, 1.15, 0.53), 0.09, 0.11, pot, verts=32)
    cyl("lid", (0.0, 1.15, 0.59), 0.095, 0.012, mat("lid", hexc("#D8D8D8"), 0.25, metal=0.8), verts=32)
    for k in range(3):                                    # gőz
        sphere(f"steam{k}", (0.0 + 0.02 * k, 1.15, 0.66 + 0.06 * k), (0.03, 0.03, 0.03), mat(f"steam{k}", hexc("#FFFFFF"), 0.9), None, 10)
    box("win", (0.0, 1.36, 1.05), (0.5, 0.02, 0.42), mat("winl", hexc("#FFE9C4"), 0.2, emit=1.8), 0)
    for i, c in enumerate(["#D94A4A", "#E87A5A", "#D94A4A"]):   # muskátli az ablakban
        cyl(f"mpot{i}", (-0.15 + i * 0.15, 1.3, 0.86), 0.035, 0.05, mat("mpot", hexc("#B5653A"), 0.7), verts=16)
        sphere(f"mfl{i}", (-0.15 + i * 0.15, 1.3, 0.92), (0.05, 0.04, 0.04), mat(f"mfl{i}", hexc(c), 0.7), None, 14)
    pan = mat("pan", hexc("#3A3A3C"), 0.35, metal=0.6)
    for i, r in enumerate((0.07, 0.09, 0.06)):            # lógó serpenyők
        x = 0.75 + i * 0.2
        cyl(f"pan{i}", (x, 1.36, 0.85 - r), r, 0.012, pan, rot=(math.pi / 2, 0, 0), verts=24)
        cyl(f"panh{i}", (x, 1.36, 0.85 + 0.04), 0.006, 0.1, pan, verts=8)
    for i in range(9):                                    # meleg bokeh-fények (a hangulat-rendszer használja)
        sphere(f"bok{i}", (-0.9 + (i * 0.23) % 1.8, 1.25, 0.6 + (i * 0.31) % 0.6), (0.02, 0.02, 0.02),
               mat(f"b{i}", hexc(["#FFB36B", "#FFD9A0"][i % 2]), emit=8), None, 10)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#3A3026"), 1)


def tex_wallpaper():
    def draw(d, im):
        w, h = im.size
        for y in range(0, h, 64):
            for x in range(0, w, 64):
                ox = 32 if (y // 64) % 2 else 0
                d.ellipse([x + ox + 22, y + 22, x + ox + 42, y + 42], fill=(196, 160, 120))
                d.ellipse([x + ox + 28, y + 28, x + ox + 36, y + 36], fill=(150, 98, 70))
    return _tex("wallpaper", draw, size=(512, 1024), bg=(228, 206, 172))


def build_livingroom():
    """Nappali: tapétás fal, kanapé párnákkal, tévé komódon, állólámpa, könyvespolc, falon családi képek."""
    _clear_room()
    _plane("paper", (4.0, 2.0), (0, 1.42, 1.0), (math.pi / 2, 0, math.pi), _img_mat("paper", tex_wallpaper()), None)
    sofa = mat("sofa", hexc("#5E7F73"), 0.85)
    box("sofab", (-0.55, 1.18, 0.2), (1.0, 0.36, 0.22), sofa, 0.04)
    box("sofaback", (-0.55, 1.32, 0.42), (1.0, 0.1, 0.36), sofa, 0.04)
    for sd in (-1, 1):
        box(f"arm{sd}", (-0.55 + 0.52 * sd, 1.2, 0.34), (0.1, 0.38, 0.22), sofa, 0.04)
    for i, c in enumerate(["#E3B85C", "#C9605A", "#E3B85C"]):
        box(f"pillow{i}", (-0.85 + i * 0.3, 1.24, 0.38), (0.2, 0.08, 0.18), mat(f"pil{i}", hexc(c), 0.9), 0.04)
    wood = mat("dresser", hexc("#7A5236"), 0.5)
    box("dresser", (0.55, 1.22, 0.2), (0.7, 0.3, 0.4), wood, 0.01)
    box("tv", (0.55, 1.26, 0.62), (0.56, 0.04, 0.34), mat("tvb", hexc("#1A1A1C"), 0.3), 0.01)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.55, 1.236, 0.62), rotation=(math.pi / 2, 0, 0))
    sc = bpy.context.object
    sc.scale = (0.52, 0.3, 1)
    sc.data.materials.append(mat("tvscr", hexc("#6C9BD2"), 0.3, emit=0.9))
    lampm = mat("lampp", hexc("#2B2B2D"), 0.4, metal=0.5)
    cyl("flamp", (1.05, 1.15, 0.45), 0.008, 0.9, lampm, verts=10)
    bpy.ops.mesh.primitive_cone_add(radius1=0.12, radius2=0.07, depth=0.16, location=(1.05, 1.15, 0.95))
    bpy.context.object.data.materials.append(mat("shade", hexc("#F4E3C3"), 0.7, emit=1.5))
    for i, (x, z, c) in enumerate([(-0.85, 0.95, "#8FA8B8"), (-0.55, 1.05, "#B89B7A"), (-0.25, 0.92, "#A3B38A")]):
        box(f"pf{i}", (x, 1.36, z), (0.16, 0.012, 0.2), mat("pfr2", hexc("#8A5A34"), 0.4), 0.004)
        box(f"pp{i}", (x, 1.352, z), (0.13, 0.004, 0.16), mat(f"pp{i}", hexc(c), 0.7, emit=0.15), 0)
    box("win", (1.45, 1.36, 0.75), (0.45, 0.02, 0.6), mat("winl", hexc("#FFE9C4"), 0.2, emit=1.8), 0)
    for i in range(9):
        sphere(f"bok{i}", (-0.9 + (i * 0.23) % 1.8, 1.25, 0.55 + (i * 0.31) % 0.6), (0.02, 0.02, 0.02),
               mat(f"b{i}", hexc(["#FFB36B", "#FFD9A0"][i % 2]), emit=8), None, 10)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#33281F"), 1)
