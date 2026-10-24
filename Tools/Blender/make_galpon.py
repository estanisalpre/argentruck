"""make_galpon.py
La SEDE donde arranca el jugador (D-070): un GALPÓN de chapa con techo curvo como los de las fotos del usuario
(Saved/Previews/screenshots/galpon_argentino*.png) y lo que hay alrededor para que se vea abandonado.

Salida en SourceArt/Places/Galpon/ (mallas fijas, FBX en cm; cada una con su .mesh.json de colisión):
  SM_Galpon              el galpón: chapa acanalada en paredes y techo curvo (24 m de luz x 30 m de largo, alero a
                         5,5 m, cumbrera a 9 m), frente LARGO abierto 22 m (entran 3 camiones con acoplado de culata),
                         cabriadas de reticulado en arco, columnas, correas, piso de hormigón y la oficina roja tipo
                         contenedor (puerta y ventana), como la foto de adentro.
  SM_WreckTruck          el camión 1114 del juego DESTROZADO: sin dos ruedas (apoyado de costado), sin vidrios, con
                         la chapa abollada; materiales oxidados.
  SM_AcopladoAbandoned   el acoplado cerealero sin ruedas, sin tren delantero ni lona (va sobre tambores).
  SM_Barrel              tambor de 200 L (0,585 m x 0,88 m) con sus aros.
  SM_TireOld             cubierta suelta (la lisa del acoplado, 1,02 m), para tirar por el playón.
UV: en el galpón, 1 = 1 m y la "u" va a lo ancho de las ondas de la chapa (el material dibuja las ondas con eso).

Ejes: X a lo largo del galpón, el frente ABIERTO mira a -Y de Blender (en Unreal, +Y: la chapa al revés); Z arriba;
origen en el piso, en el centro. Medidas a ojo de las fotos, para 3 camiones con acoplado (~19 m cada uno).

Ejecutar con: Tools/Scripts/blender.sh Tools/Blender/make_galpon.py [--renders <carpeta>]
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import parse_args  # noqa: E402

ROOT = os.getcwd()
OUT = os.path.join(ROOT, "SourceArt", "Places", "Galpon")

# --- Medidas del galpón (metros) ---
SPAN = 24.0                 # luz del arco (de la pared de adelante a la de atrás)
LENGTH = 30.0               # largo
EAVE = 5.5                  # alto de las paredes (arranque del arco)
RISE = 3.5                  # flecha del arco -> cumbrera a 9 m
OPENING = 22.0              # frente abierto (centrado)
OVERHANG = 0.30             # el techo sale un poco afuera
BAYS = 5                    # cabriadas cada 6 m
RC = (SPAN ** 2 / 4 + RISE ** 2) / (2 * RISE)        # radio del arco
ZC = EAVE + RISE - RC                                # centro del arco (bajo tierra)

MATERIALS = {   # (color de vista, nombre de ranura = material de Unreal)
    "M_GalponSheet": (0.62, 0.64, 0.66, 1.0), "M_GalponSteel": (0.20, 0.20, 0.21, 1.0),
    "M_GalponConcrete": (0.45, 0.44, 0.42, 1.0), "M_OfficeRed": (0.30, 0.04, 0.035, 1.0),
    "M_OfficeWhite": (0.80, 0.80, 0.78, 1.0), "M_GalponGlass": (0.03, 0.04, 0.05, 1.0),
    "M_WreckPaint": (0.35, 0.18, 0.10, 1.0), "M_WreckBox": (0.45, 0.38, 0.25, 1.0), "M_WreckMetal": (0.22, 0.12, 0.07, 1.0),
    "M_WreckInterior": (0.10, 0.09, 0.08, 1.0), "M_TireOld": (0.02, 0.02, 0.02, 1.0), "M_Barrel": (0.10, 0.20, 0.40, 1.0),
}


# ---------------------------------------------------------------------------------------------------------------------
# Herramientas
# ---------------------------------------------------------------------------------------------------------------------
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)


def mats():
    out = {}
    for name, c in MATERIALS.items():
        m = bpy.data.materials.new(name)
        m.diffuse_color = c
        m.use_nodes = True
        next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = c
        out[name] = m
    return out


class Builder:
    """Junta caras en un solo bmesh, cada una con su material y UV. Ejemplo: b.quad(p0, p1, p2, p3, "M_GalponSheet", uvs)."""

    def __init__(self, m):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.names = list(m)
        self.m = m

    def face(self, pts, mat, uvs=None):
        verts = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(verts)
        f.material_index = self.names.index(mat)
        if uvs is None:   # proyección por defecto: la cara más grande de la caja, en metros
            n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
            ax = max(range(3), key=lambda i: abs(n[i]))
            keep = [i for i in range(3) if i != ax]
            uvs = [(p[keep[0]], p[keep[1]]) for p in pts]
        for loop, uv in zip(f.loops, uvs):
            loop[self.uv].uv = uv
        return f

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.face([c[i] for i in idx], mat)

    def beam(self, a, b, w, h, mat, up=(0, 0, 1)):
        """Viga de sección w x h de a hasta b."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        side = d.cross(Vector(up))
        if side.length < 1e-4:
            side = d.cross(Vector((0, 1, 0)))
        side.normalize()
        upv = side.cross(d).normalized()
        sw, uh = side * (w / 2), upv * (h / 2)
        ring = lambda p: [p - sw - uh, p + sw - uh, p + sw + uh, p - sw + uh]  # noqa: E731
        ra, rb = ring(a), ring(b)
        for i in range(4):
            j = (i + 1) % 4
            self.face([ra[i], ra[j], rb[j], rb[i]], mat)
        self.face(list(reversed(ra)), mat)
        self.face(rb, mat)

    def sheet(self, rows, mat, uvs):
        """Superficie de chapa de una grilla de puntos (filas x columnas), de UNA cara: el material de la chapa es de
        dos caras en Unreal (se ve de afuera y de adentro). uvs: misma grilla con (u, v) en metros."""
        n, k = len(rows), len(rows[0])
        for i in range(n - 1):
            for j in range(k - 1):
                p = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
                t = [uvs[i][j], uvs[i][j + 1], uvs[i + 1][j + 1], uvs[i + 1][j]]
                self.face(p, mat, t)

    def to_object(self, name):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.0005)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for n in self.names:
            me.materials.append(self.m[n])
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def arch_z(y):
    """Alto del techo en y (de -SPAN/2 a SPAN/2). Ejemplo: arch_z(0) = 9,0 m; arch_z(12) = 5,5 m."""
    return ZC + math.sqrt(max(0.0, RC ** 2 - y ** 2))


def box_json(x0, x1, y0, y1, z0, z1):
    """Caja de colisión en cm y ejes de Unreal (y invertida)."""
    return {"center": [round((x0 + x1) * 50, 1), round(-(y0 + y1) * 50, 1), round((z0 + z1) * 50, 1)],
            "size": [round(abs(x1 - x0) * 100, 1), round(abs(y1 - y0) * 100, 1), round(abs(z1 - z0) * 100, 1)],
            "yaw": 0.0, "pitch": 0.0}


# ---------------------------------------------------------------------------------------------------------------------
# Galpón
# ---------------------------------------------------------------------------------------------------------------------
def build_galpon(m):
    b = Builder(m)
    hl, hs = LENGTH / 2, SPAN / 2
    # Techo curvo: grilla a lo largo (x) y por el arco; u = x (las ondas corren por el arco), v = largo del arco.
    t0 = math.asin((hs + OVERHANG) / RC)
    xs = np.linspace(-hl - OVERHANG, hl + OVERHANG, 32)
    ts = np.linspace(-t0, t0, 48)
    rows = [[(x, RC * math.sin(t), ZC + RC * math.cos(t)) for x in xs] for t in ts]
    uvs = [[(x, RC * t) for x in xs] for t in ts]
    b.sheet(rows, "M_GalponSheet", uvs)
    # Paredes largas (ondas verticales: u = x, v = z). Atrás entera; adelante, a los costados de la abertura.
    def long_wall(y, x0, x1):
        xx = np.linspace(x0, x1, max(2, int(abs(x1 - x0)) + 1))
        zz = np.linspace(0.0, EAVE, 6)
        b.sheet([[(x, y, z) for x in xx] for z in zz], "M_GalponSheet", [[(x, z) for x in xx] for z in zz])
    long_wall(hs, -hl, hl)
    long_wall(-hs, -hl, -OPENING / 2)
    long_wall(-hs, OPENING / 2, hl)
    # Cabeceras con el arco arriba (u = y).
    for x in (-hl, hl):
        ys = np.linspace(-hs, hs, 49)
        rows = [[(x, y, z * arch_z(y)) for y in ys] for z in np.linspace(0, 1, 8)]
        b.sheet(rows, "M_GalponSheet", [[(p[1], p[2]) for p in r] for r in rows])
    # Viga sobre la abertura y columnas.
    b.box(-OPENING / 2 - 0.2, OPENING / 2 + 0.2, -hs + 0.05, -hs + 0.35, EAVE - 0.6, EAVE, "M_GalponSteel")
    frames = np.linspace(-hl, hl, BAYS + 1)
    # Columnas: atrás en cada cabriada; adelante solo en las esquinas y a los lados de la abertura (adentro, nada que
    # moleste a los camiones).
    for x in list(frames) + [-OPENING / 2, OPENING / 2]:
        for y in (-hs + 0.2, hs - 0.2):
            if y < 0 and abs(x) < OPENING / 2 - 0.01:
                continue
            b.box(x - 0.12, x + 0.12, y - 0.10, y + 0.10, 0.0, EAVE, "M_GalponSteel")
    # Cabriadas de reticulado en arco: cordón de arriba bajo la chapa, el de abajo 0,7 m más adentro, diagonales.
    ta = math.asin((hs - 0.2) / RC)
    for x in frames:
        n = 28
        tt = np.linspace(-ta, ta, n + 1)
        top = [Vector((x, (RC - 0.12) * math.sin(t), ZC + (RC - 0.12) * math.cos(t))) for t in tt]
        bot = []
        for t in tt:
            depth = 0.7 * min(1.0, (ta - abs(t)) / (ta * 0.12))    # se juntan en los apoyos
            bot.append(Vector((x, (RC - 0.12 - depth) * math.sin(t), ZC + (RC - 0.12 - depth) * math.cos(t))))
        for i in range(n):
            b.beam(top[i], top[i + 1], 0.08, 0.08, "M_GalponSteel")
            b.beam(bot[i], bot[i + 1], 0.08, 0.08, "M_GalponSteel")
            b.beam(top[i] if i % 2 == 0 else bot[i], bot[i + 1] if i % 2 == 0 else top[i + 1], 0.04, 0.04, "M_GalponSteel")
        # Tensor de abajo en las cabriadas del medio, como en la foto.
    # Correas a lo largo bajo la chapa y largueros en las paredes.
    for t in np.linspace(-ta, ta, 13):
        y, z = (RC - 0.06) * math.sin(t), ZC + (RC - 0.06) * math.cos(t)
        b.beam((-hl, y, z), (hl, y, z), 0.06, 0.10, "M_GalponSteel", up=(0, -math.sin(t), math.cos(t)))
    for z in (1.6, 3.2, 4.8):
        b.beam((-hl, hs - 0.06, z), (hl, hs - 0.06, z), 0.05, 0.10, "M_GalponSteel")
        for x0, x1 in ((-hl, -OPENING / 2), (OPENING / 2, hl)):
            b.beam((x0, -hs + 0.06, z), (x1, -hs + 0.06, z), 0.05, 0.10, "M_GalponSteel")
    # Lámparas colgadas (campanas) en las cabriadas del medio.
    for x in frames[1:-1]:
        for y in (-5.0, 5.0):
            z = arch_z(y) - 1.4
            b.beam((x, y, z + 0.6), (x, y, z + 0.1), 0.02, 0.02, "M_GalponSteel")
            b.box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, z - 0.12, z + 0.1, "M_GalponSteel")
    # Piso de hormigón (apenas sobre el piso del mapa) y rampa en la abertura.
    b.box(-hl, hl, -hs, hs, -0.10, 0.02, "M_GalponConcrete")
    # Oficina roja tipo contenedor, atrás a la izquierda (vista desde la abertura), con puerta y ventana al frente.
    ox0, ox1, oy0, oy1, oh = -hl + 0.5, -hl + 6.5, hs - 3.8, hs - 0.5, 3.0
    b.box(ox0, ox1, oy0, oy1, 0.02, oh, "M_OfficeRed")
    b.box(ox0 - 0.05, ox1 + 0.05, oy0 - 0.05, oy1 + 0.05, oh, oh + 0.12, "M_OfficeRed")          # techo con borde
    fy = oy0 - 0.02                                                                                # cara de adelante
    b.box(ox0 + 4.6, ox0 + 5.5, fy - 0.02, fy, 0.02, 2.1, "M_OfficeWhite")                         # puerta
    b.box(ox0 + 1.0, ox0 + 2.4, fy - 0.03, fy, 1.0, 2.1, "M_OfficeWhite")                          # marco de la ventana
    b.box(ox0 + 1.08, ox0 + 2.32, fy - 0.035, fy - 0.03, 1.08, 2.02, "M_GalponGlass")              # vidrio
    obj = b.to_object("SM_Galpon")
    # Colisión: paredes (dejando la abertura), oficina y columnas de la abertura. El techo y el piso no chocan.
    boxes = [box_json(-hl, hl, hs - 0.25, hs + 0.05, 0, EAVE),
             box_json(-hl, -OPENING / 2, -hs - 0.05, -hs + 0.25, 0, EAVE), box_json(OPENING / 2, hl, -hs - 0.05, -hs + 0.25, 0, EAVE),
             box_json(-hl - 0.05, -hl + 0.25, -hs, hs, 0, EAVE + RISE * 0.6), box_json(hl - 0.25, hl + 0.05, -hs, hs, 0, EAVE + RISE * 0.6),
             box_json(ox0, ox1, oy0 - 0.05, oy1, 0, oh + 0.12)]
    for x in frames[1:-1]:
        boxes.append(box_json(x - 0.12, x + 0.12, hs - 0.30, hs - 0.10, 0, EAVE))
    return obj, boxes


# ---------------------------------------------------------------------------------------------------------------------
# Piezas sueltas
# ---------------------------------------------------------------------------------------------------------------------
def build_barrel(m):
    """Tambor de 200 L: cilindro con dos aros y tapas."""
    b = Builder(m)
    r, h, seg = 0.2925, 0.88, 28
    def ring(z, rr):
        return [(rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
    profile = [(0.0, r - 0.01), (0.015, r), (0.29, r), (0.30, r + 0.012), (0.315, r), (0.565, r), (0.58, r + 0.012),
               (0.595, r), (h - 0.015, r), (h, r - 0.01)]
    rings = [ring(z, rr) for z, rr in profile]
    for i in range(len(rings) - 1):
        for j in range(seg):
            k = (j + 1) % seg
            p = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
            b.face(p, "M_Barrel", [(j / seg * 1.84, profile[i][0]), ((j + 1) / seg * 1.84, profile[i][0]),
                                    ((j + 1) / seg * 1.84, profile[i + 1][0]), (j / seg * 1.84, profile[i + 1][0])])
    b.face(list(reversed(rings[0])), "M_Barrel")
    b.face(rings[-1], "M_Barrel")
    obj = b.to_object("SM_Barrel")
    return obj, [box_json(-r, r, -r, r, 0, h)]


def import_fbx_meshes(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        world = o.matrix_world.copy()
        o.modifiers.clear()
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(world)
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def delete_faces(obj, keep):
    """Borra las caras para las que keep(cara, grupos de sus vértices, material) es False."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    deform = bm.verts.layers.deform.active
    names = {g.index: g.name for g in obj.vertex_groups}
    gone = []
    for f in bm.faces:
        groups = set()
        if deform:
            for v in f.verts:
                groups |= {names[i] for i, w in v[deform].items() if w > 0.5}
        mat = obj.material_slots[f.material_index].material.name if obj.material_slots else ""
        if not keep(f, groups, mat):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


def remap(obj, table, m, default):
    for slot in obj.material_slots:
        name = slot.material.name.split(".")[0] if slot.material else ""
        slot.material = m[table.get(name, default)]


def build_wreck_truck(m):
    """El 1114 del juego, destrozado: sin las dos ruedas del lado derecho, sin vidrios, abollado y oxidado; apoyado
    caído sobre ese lado."""
    obj = import_fbx_meshes(os.path.join(ROOT, "SourceArt", "Vehicles", "Trucks", "T1114", "SKM_Truck1114.fbx"))[0]
    delete_faces(obj, lambda f, g, mat: not ({"wheel_fr", "wheel_rr"} & g) and mat != "M_Glass")
    remap(obj, {"M_Body": "M_WreckPaint", "M_Panel": "M_WreckPaint", "M_Bumper": "M_WreckMetal", "M_Chrome": "M_WreckMetal",
                "M_Chassis": "M_WreckMetal", "M_Rim": "M_WreckMetal", "M_Tire": "M_TireOld", "M_BoxDark": "M_WreckBox",
                "M_BoxCream": "M_WreckBox", "M_BoxFrame": "M_WreckMetal", "M_Light": "M_WreckMetal",
                "M_LightAmber": "M_WreckMetal", "M_EmblemBlue": "M_WreckMetal"}, m, "M_WreckInterior")
    # Abolladuras: la chapa de arriba se hunde un poco al azar (siempre la misma: semilla fija).
    rng = random.Random(1114)
    dents = [(Vector((rng.uniform(-2.5, 3.5), rng.uniform(-1.2, 1.2), rng.uniform(1.2, 2.9))), rng.uniform(0.3, 0.7)) for _ in range(9)]
    for v in obj.data.vertices:
        for c, rad in dents:
            d = (v.co - c).length
            if d < rad:
                v.co.z -= 0.12 * (1 - d / rad) ** 2
    obj.vertex_groups.clear()
    # Caído hacia la derecha (Blender -Y) donde no tiene ruedas, y apoyado en el piso.
    obj.data.transform(Matrix.Rotation(math.radians(-7.0), 4, "X"))
    zmin = min(v.co.z for v in obj.data.vertices)
    obj.data.transform(Matrix.Translation((0, 0, -zmin - 0.02)))
    obj.name = obj.data.name = "SM_WreckTruck"
    pts = [v.co for v in obj.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return obj, [box_json(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])]


def build_acoplado_abandoned(m):
    """El acoplado cerealero sin ruedas ni lona; la caja queda para ir sobre tambores (chasis a 1,02 m)."""
    obj = import_fbx_meshes(os.path.join(ROOT, "SourceArt", "Vehicles", "Trailers", "AcopladoCerealero", "SKM_AcopladoCerealero.fbx"))[0]
    delete_faces(obj, lambda f, g, mat: not any(n.startswith("wheel_") for n in g) and mat not in ("M_Tarp", "M_Strap"))
    remap(obj, {"M_Body": "M_WreckPaint", "M_BodyTrim": "M_WreckPaint", "M_Tire": "M_TireOld"}, m, "M_WreckMetal")
    obj.vertex_groups.clear()
    obj.name = obj.data.name = "SM_AcopladoAbandoned"
    pts = [v.co for v in obj.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return obj, [box_json(lo[0], hi[0], lo[1], hi[1], 1.0, hi[2])]


def build_tire(m):
    """La cubierta lisa del acoplado (DeliTire de wheels_trailer.fbx) suelta, de pie, sin llanta."""
    objs = import_fbx_meshes(os.path.join(ROOT, "SourceArt", "Vehicles", "Trailers", "AcopladoCerealero", "Source", "wheels_trailer.fbx"))
    tire = next(o for o in objs if o.name.startswith("DeliTire"))
    for o in objs:
        if o is not tire:
            bpy.data.objects.remove(o, do_unlink=True)
    pts = np.array([v.co[:] for v in tire.data.vertices])
    c = (pts.min(0) + pts.max(0)) / 2
    size = np.ptp(pts, 0)
    s_round, s_w = 1.018 / max(size[1], size[2]), 0.28 / size[0]
    # Eje en X (como viene), de pie, apoyada en el piso.
    tire.data.transform(Matrix.Translation((0, 0, 0.509)) @ Matrix.Diagonal((s_w, s_round, s_round, 1.0)) @ Matrix.Translation(-Vector(c)))
    remap(tire, {}, m, "M_TireOld")
    tire.name = tire.data.name = "SM_TireOld"
    return tire, [box_json(-0.14, 0.14, -0.509, 0.509, 0, 1.018)]


# ---------------------------------------------------------------------------------------------------------------------
# Exportar y fotos
# ---------------------------------------------------------------------------------------------------------------------
def export(obj, boxes):
    scene = bpy.context.scene
    obj.data.transform(Matrix.Scale(100.0, 4))
    old = scene.unit_settings.scale_length
    try:
        scene.unit_settings.scale_length = 0.01
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj.name + ".fbx"), use_selection=True, object_types={"MESH"},
                                 apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", bake_anim=False, use_triangles=True)
    finally:
        scene.unit_settings.scale_length = old
        obj.data.transform(Matrix.Scale(0.01, 4))
    with open(os.path.join(OUT, obj.name + ".mesh.json"), "w", encoding="utf-8") as fh:
        json.dump({"boxes": boxes, "sockets": []}, fh, indent=1)
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"GALPON: {obj.name}: {tris} triángulos, {len(boxes)} cajas de colisión")


def render_scene(folder, objs):
    """Fotos de control con todo junto: galpón, camión destrozado, acoplado sobre tambores y cubiertas."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 1400, 800
    g = bpy.data.materials.new("Ground")
    g.diffuse_color = (0.42, 0.36, 0.25, 1.0)
    bpy.ops.mesh.primitive_plane_add(size=90, location=(0, -10, -0.01))
    bpy.context.active_object.data.materials.append(g)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 24
    for name, (pos, target) in {"afuera": ((22, -40, 9), (0, -6, 3)), "adentro": ((0, -16, 2.2), (0, 8, 4.5)),
                                "atras_costado": ((-30, 22, 7), (0, 0, 3))}.items():
        cam.location = pos
        cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(folder, f"Galpon_{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    renders = parse_args()
    os.makedirs(OUT, exist_ok=True)
    built = {}
    for build in (build_galpon, build_barrel, build_wreck_truck, build_acoplado_abandoned, build_tire):
        clear()
        m = mats()
        obj, boxes = build(m)
        export(obj, boxes)
        built[obj.name] = obj.name
    if renders:
        # Escena de control: se vuelven a armar y se acomodan como en Unreal (ver setup_galpon.py).
        clear()
        m = mats()
        gal, _ = build_galpon(m)
        wreck, _ = build_wreck_truck(m)
        wreck.location = (-24, -26, 0)
        wreck.rotation_euler = (0, 0, math.radians(35))
        acop, _ = build_acoplado_abandoned(m)
        acop.location = (22, -24, -0.14)
        acop.rotation_euler = (0, 0, math.radians(-80))
        # Cubiertas apiladas (acostadas) a los costados de la entrada, como en Unreal: el frente abierto está en
        # y = -SPAN/2 y la abertura va de -OPENING/2 a OPENING/2.
        rng = random.Random(7)
        for sx, sy, count in ((-OPENING / 2 - 1.5, -SPAN / 2 - 0.9, 5), (-OPENING / 2 - 2.6, -SPAN / 2 - 0.9, 4),
                              (-OPENING / 2 - 2.05, -SPAN / 2 - 1.95, 3), (OPENING / 2 + 1.5, -SPAN / 2 - 0.9, 5),
                              (OPENING / 2 + 2.6, -SPAN / 2 - 0.9, 3), (OPENING / 2 + 2.05, -SPAN / 2 - 1.95, 4)):
            for k in range(count):
                t, _ = build_tire(m)
                yaw = rng.uniform(0, 2 * math.pi)
                t.rotation_euler = (0, math.pi / 2, yaw)          # acostada: el eje para arriba
                off = Matrix.Rotation(yaw, 3, "Z") @ Vector((0.509, 0, 0))   # del origen (piso de la malla) al centro
                t.location = Vector((sx, sy, 0.16 + 0.28 * k)) - off
        render_scene(renders, [gal, wreck, acop])
    print("GALPON_DONE")


if __name__ == "__main__":
    main()
