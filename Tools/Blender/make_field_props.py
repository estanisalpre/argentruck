"""make_field_props.py
Cultivos pampeanos y alambrado rural para el campo de las regiones (D-050), generados por código.

Cada CULTIVO es un tramo de 4 m de UNA hilera (eje X, centrado en el origen, apoyado en Z = 0):
el juego lo repite a lo largo de cada surco del lote. Medidas aproximadas de un cultivo ya
crecido (fotos de referencia, no de un manual):
  SM_Crop_Maize      maíz: 2,3 m, una planta cada 25 cm; hojas largas y arqueadas, panoja
                     amarilla arriba y un choclo (chala verde con el pelo amarillo) a media altura
  SM_Crop_Sunflower  girasol: 1,8 m, cada 30 cm; tallo grueso, hojas anchas, capítulo marrón
                     con pétalos amarillos
  SM_Crop_Soy        soja: 0,7 m, matas tupidas de hojas chicas de tres folíolos
  SM_Crop_Wheat      trigo: 0,9 m, verde; matas de tallos finos con su espiga (esta malla trae
                     3 hileras: el trigo va a 20 cm; 3 tallos cada 12 cm)
  SM_Crop_Colza      colza: 1,3 m, verde con racimos de flores amarillas
El ALAMBRADO (como la foto del usuario): SM_FencePanel = un paño de 12 m (eje X, de 0 a 12 m)
con el poste de madera en x = 0, 5 varillas y 5 hilos de púa; SM_FencePost = poste suelto
(el último de cada tramo).

Color en los VÉRTICES (un solo material en Unreal, sin texturas). Todo en centímetros.
LIVIANOS (D-060, rendimiento): la mitad de las hojas y hojas de UNA cara (el material de Unreal es
de dos caras, M_Field_Foliage, sin Nanite), y la base de cada planta más oscura (sombra barata).
TARJETAS (D-060): de cada cultivo, además, SM_Crop_<X>_Card = una "foto" de la hilera en un plano
(T_Crop_<X>_Card.png, la saca este mismo script) + dos planitos cruzados: el nivel de detalle de
60 a 150 m (de lejos se ve igual y cuesta casi nada). Unreal la pone como LOD1 de la malla.
Uso: Tools/Scripts/blender.sh Tools/Blender/make_field_props.py [--renders <carpeta>]
Salida: SourceArt/Field/*.fbx y FIELDPROPS en la consola.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "SourceArt", "Field")
STRIP_M = 4.0
DOUBLE_SIDED = False   # hojas de una sola cara (el material de Unreal es de dos caras)
BASE_DARK = 0.55       # color en la base de la planta (x el original); llega a 1 a BASE_DARK_TOP_M de altura
BASE_DARK_TOP_M = 0.8
CARD_PX = 1024         # ancho de la foto de la tarjeta (4 m de hilera)
DARK_BASE_ON = True    # solo cultivos (los alambrados no); lo cambia main()

# Colores (lineales). Ejemplo: hoja de maíz = verde medio; panoja = paja amarilla.
C = {
    "leaf_maize": (0.10, 0.28, 0.05), "stalk": (0.16, 0.32, 0.07), "tassel": (0.62, 0.50, 0.18),
    "husk": (0.30, 0.45, 0.12), "silk": (0.75, 0.58, 0.15),
    "sun_leaf": (0.09, 0.24, 0.04), "sun_disk": (0.10, 0.06, 0.02), "petal": (0.95, 0.62, 0.02),
    "soy": (0.10, 0.30, 0.04), "soy_dark": (0.06, 0.20, 0.03),
    "wheat": (0.20, 0.40, 0.08), "wheat_head": (0.32, 0.46, 0.12),
    "colza": (0.14, 0.32, 0.06), "colza_flower": (0.95, 0.80, 0.02),
    "wood": (0.30, 0.22, 0.14), "wood_dark": (0.20, 0.15, 0.10), "wire": (0.45, 0.45, 0.45),
}


class Builder:
    """Junta geometría en un bmesh con color por vértice. Ejemplo: b.tube((0,0,0), (0,0,1), 0.02, 0.01, 6, "stalk")."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.color.new("Col")

    def face(self, verts, color, both=False):
        """Una cara con su color. both = también la de atrás (hojas finas: se ven de los dos lados
        con un material común, sin "dos caras" en el material)."""
        f = self.bm.faces.new(verts)
        both = both and DOUBLE_SIDED
        # Base más oscura (sombra de la planta sobre sí misma, sin costo en el juego).
        # Ejemplo: una hoja a 20 cm del suelo queda al 66 % de su color; a 80 cm o más, al 100 %.
        zmid = sum(v.co.z for v in verts) / len(verts)
        k = BASE_DARK + (1.0 - BASE_DARK) * min(1.0, max(0.0, zmid / BASE_DARK_TOP_M)) if DARK_BASE_ON else 1.0
        color = tuple(ch * k for ch in color)
        c = (*color, 1.0)
        for loop in f.loops:
            loop[self.col] = c
        if both:
            back = self.bm.faces.new([self.vert(v.co.copy()) for v in reversed(verts)])
            for loop in back.loops:
                loop[self.col] = c
        return f

    def vert(self, p):
        return self.bm.verts.new(p)

    def tube(self, p0, p1, r0, r1, sides, color, cap=True):
        """Cilindro (tallo, poste, hilo) de p0 a p1, radio r0 abajo y r1 arriba."""
        p0, p1 = Vector(p0), Vector(p1)
        axis = (p1 - p0).normalized()
        side = axis.orthogonal().normalized()
        up = axis.cross(side)
        rings = []
        for p, r in ((p0, r0), (p1, r1)):
            ring = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                ring.append(self.vert(p + (side * math.cos(a) + up * math.sin(a)) * r))
            rings.append(ring)
        for k in range(sides):
            k2 = (k + 1) % sides
            self.face([rings[0][k], rings[0][k2], rings[1][k2], rings[1][k]], color)
        if cap and r1 > 0.0005:
            self.face(list(reversed(rings[1])), color)

    def ribbon(self, points, widths, normal_hint, color):
        """Cinta (hoja): una fila de puntos con su ancho; normal_hint = hacia dónde mira la cara."""
        left, right = [], []
        for i, (p, w) in enumerate(zip(points, widths)):
            p = Vector(p)
            d = (Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
            across = d.cross(Vector(normal_hint)).normalized() * (w * 0.5)
            left.append(self.vert(p + across))
            right.append(self.vert(p - across))
        for i in range(len(points) - 1):
            self.face([left[i], right[i], right[i + 1], left[i + 1]], color, both=True)

    def leaf(self, base, yaw, length, width, rise, droop, color, segs=5):
        """Hoja que sale de base hacia yaw, sube (rise) y se dobla hacia abajo (droop)."""
        dx, dy = math.cos(yaw), math.sin(yaw)
        pts, ws = [], []
        for i in range(segs + 1):
            t = i / segs
            pts.append((base[0] + dx * length * t, base[1] + dy * length * t,
                        base[2] + rise * t - droop * t * t))
            ws.append(width * math.sin(math.pi * min(0.98, 0.15 + t * 0.85)))
        self.ribbon(pts, ws, (-dy, dx, 0.0), color)

    def disk(self, center, normal, radius, sides, color):
        center, normal = Vector(center), Vector(normal).normalized()
        side = normal.orthogonal().normalized()
        up = normal.cross(side)
        c = self.vert(center + normal * radius * 0.15)
        ring = [self.vert(center + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * radius)
                for k in range(sides)]
        for k in range(sides):
            self.face([c, ring[k], ring[(k + 1) % sides]], color, both=True)

    def blob(self, center, radius, count, size, colors, rng):
        """Mata de hojitas (soja): triángulos chicos alrededor de un centro, mirando para afuera."""
        for _ in range(count):
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 1))).normalized()
            p = Vector(center) + Vector((d.x * radius, d.y * radius, d.z * radius * 0.8))
            t = d.orthogonal().normalized() * size
            b = d.cross(t).normalized() * size * 0.8
            self.face([self.vert(p - t * 0.5), self.vert(p + t * 0.5), self.vert(p + b + d * size * 0.3)], rng.choice(colors), both=True)

    def to_object(self, name):
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        # Capa de color activa y de render: la que exporta el FBX y muestra el render de control.
        mesh.color_attributes.active_color = mesh.color_attributes["Col"]
        mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def jitter_positions(spacing, rng, rows=(0.0,)):
    """Plantas a lo largo del tramo, cada `spacing` m con un poco de desorden (y faltantes)."""
    out = []
    for row_y in rows:
        n = int(STRIP_M / spacing)
        for i in range(n):
            if rng.random() < 0.04:
                continue   # alguna planta que no nació
            x = -STRIP_M / 2 + (i + 0.5) * spacing + rng.uniform(-0.25, 0.25) * spacing
            out.append((x, row_y + rng.uniform(-0.03, 0.03)))
    return out


def maize(rng):
    b = Builder()
    for x, y in jitter_positions(0.25, rng):
        h = rng.uniform(2.1, 2.5)
        lean = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
        top = (x + lean[0], y + lean[1], h)
        b.tube((x, y, 0), top, 0.014, 0.008, 5, C["stalk"])
        # Hojas: 10, alternadas a los dos lados de la hilera (como crece el maíz), más largas al medio.
        for k in range(0, 10, 2):   # liviano: 5 hojas (antes 10)
            t = (k + 1) / 11.0
            z = h * (0.12 + t * 0.72)
            base = (x + lean[0] * t, y + lean[1] * t, z)
            yaw = (math.pi / 2 if k % 2 else -math.pi / 2) + rng.uniform(-0.6, 0.6)
            length = 0.55 + 0.35 * math.sin(math.pi * t)
            b.leaf(base, yaw, length, 0.075, 0.25, 0.55, C["leaf_maize"])
        # Panoja (flor) arriba: unas ramitas amarillas.
        for k in range(6):
            a = 2 * math.pi * k / 6 + rng.uniform(0, 0.5)
            tip = (top[0] + math.cos(a) * 0.12, top[1] + math.sin(a) * 0.12, top[2] + 0.22)
            b.tube(top, tip, 0.006, 0.002, 3, C["tassel"], cap=False)
        b.tube(top, (top[0], top[1], top[2] + 0.32), 0.006, 0.002, 3, C["tassel"], cap=False)
        # Choclo: chala verde y el pelo amarillo en la punta.
        side = 1 if rng.random() < 0.5 else -1
        e0 = (x + lean[0] * 0.5, y + lean[1] * 0.5, h * 0.48)
        e1 = (e0[0], e0[1] + side * 0.10, e0[2] + 0.22)
        b.tube(e0, e1, 0.03, 0.022, 6, C["husk"])
        b.tube(e1, (e1[0], e1[1] + side * 0.03, e1[2] + 0.06), 0.012, 0.003, 4, C["silk"], cap=False)
    return b


def sunflower(rng):
    b = Builder()
    for x, y in jitter_positions(0.30, rng):
        h = rng.uniform(1.6, 2.0)
        top = Vector((x, y, h))
        b.tube((x, y, 0), top, 0.022, 0.016, 6, C["stalk"])
        for k in range(0, 8, 2):    # liviano: 4 hojas (antes 8)
            t = (k + 1) / 9.0
            yaw = k * 2.4 + rng.uniform(-0.3, 0.3)
            b.leaf((x, y, h * (0.15 + 0.7 * t)), yaw, 0.30 - 0.12 * t, 0.22 - 0.08 * t, 0.06, 0.14, C["sun_leaf"], segs=4)
        # Capítulo: todos miran para el mismo lado (los girasoles maduros miran al este).
        normal = Vector((0.0, 0.85, -0.5)).normalized()
        center = top + Vector((0, 0.06, -0.04))
        r = rng.uniform(0.11, 0.15)
        b.disk(center, normal, r, 10, C["sun_disk"])
        side = normal.orthogonal().normalized()
        up = normal.cross(side)
        for k in range(14):
            a = 2 * math.pi * k / 14
            d = side * math.cos(a) + up * math.sin(a)
            p0 = center + d * r * 0.95 + normal * 0.005
            p1 = center + d * (r + 0.09) + normal * 0.02
            b.ribbon([tuple(p0), tuple((p0 + p1) / 2), tuple(p1)], [0.035, 0.04, 0.01], tuple(normal.cross(d)), C["petal"])
    return b


def soy(rng):
    b = Builder()
    for x, y in jitter_positions(0.20, rng):
        h = rng.uniform(0.55, 0.8)
        b.tube((x, y, 0), (x, y, h * 0.7), 0.006, 0.004, 3, C["soy_dark"], cap=False)
        for k in range(3):
            c = (x + rng.uniform(-0.08, 0.08), y + rng.uniform(-0.12, 0.12), h * (0.45 + 0.22 * k))
            b.blob(c, 0.16, 14, 0.08, [C["soy"], C["soy_dark"], C["soy"]], rng)   # liviano: 14 hojitas (antes 26)
    return b


def wheat(rng):
    b = Builder()
    for x, y in jitter_positions(0.12, rng, rows=(-0.2, 0.0, 0.2)):
        for _ in range(3):
            h = rng.uniform(0.75, 0.95)
            tip = (x + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.06, 0.06), h)
            b.tube((x, y, 0), tip, 0.004, 0.003, 3, C["wheat"], cap=False)
            b.tube(tip, (tip[0] + rng.uniform(-0.02, 0.02), tip[1], tip[2] + 0.09), 0.009, 0.004, 4, C["wheat_head"])
        for k in range(1):          # liviano: 1 hoja por mata (antes 2)
            b.leaf((x, y, 0.15 + 0.15 * k), rng.uniform(0, 2 * math.pi), 0.22, 0.02, 0.10, 0.12, C["wheat"], segs=3)
    return b


def colza(rng):
    b = Builder()
    for x, y in jitter_positions(0.18, rng):
        h = rng.uniform(1.1, 1.45)
        top = (x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05), h)
        b.tube((x, y, 0), top, 0.008, 0.004, 4, C["colza"], cap=False)
        for k in range(2):          # liviano: 2 hojas (antes 4)
            b.leaf((x, y, 0.1 + 0.15 * k), rng.uniform(0, 2 * math.pi), 0.22, 0.09, 0.05, 0.10, C["colza"], segs=3)
        # Racimos de flores amarillas en las ramas de arriba.
        for k in range(4):
            a = rng.uniform(0, 2 * math.pi)
            p = (top[0] + math.cos(a) * 0.10, top[1] + math.sin(a) * 0.10, h - rng.uniform(0.0, 0.25))
            b.tube((top[0], top[1], h - 0.35), p, 0.004, 0.003, 3, C["colza"], cap=False)
            b.blob(p, 0.05, 10, 0.035, [C["colza_flower"]], rng)
    return b


FENCE_SPAN_M = 12.0
WIRE_Z = (0.35, 0.60, 0.85, 1.10, 1.35)   # 5 hilos


def fence_panel(rng):
    """Paño de 12 m: poste en x = 0 (el del próximo paño cierra el otro lado), varillas cada 2 m."""
    b = Builder()
    b.tube((0, 0, -0.3), (0, 0, 1.5), 0.07, 0.065, 8, C["wood"])
    for k in range(1, 6):
        x = k * FENCE_SPAN_M / 6.0
        lean = rng.uniform(-0.015, 0.015)
        b.tube((x, 0, 0.02), (x + lean, 0, 1.42), 0.022, 0.022, 4, C["wood_dark"])
    for z in WIRE_Z:
        sag = 0.03
        pts = [(FENCE_SPAN_M * t, 0.0, z - sag * math.sin(math.pi * t)) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            b.tube(p0, p1, 0.004, 0.004, 3, C["wire"], cap=False)
        # Púas: crucecitas cada 30 cm (se ven de cerca, como en la foto).
        for i in range(int(FENCE_SPAN_M / 0.3)):
            x = (i + 0.5) * 0.3
            zz = z - sag * math.sin(math.pi * x / FENCE_SPAN_M)
            b.tube((x - 0.012, -0.012, zz - 0.008), (x + 0.012, 0.012, zz + 0.008), 0.0025, 0.0025, 3, C["wire"], cap=False)
    return b


def fence_post(rng):
    b = Builder()
    b.tube((0, 0, -0.3), (0, 0, 1.55), 0.08, 0.075, 8, C["wood"])
    return b


PROPS = {"SM_Crop_Maize": maize, "SM_Crop_Sunflower": sunflower, "SM_Crop_Soy": soy, "SM_Crop_Wheat": wheat,
         "SM_Crop_Colza": colza, "SM_FencePanel": fence_panel, "SM_FencePost": fence_post}


def export(obj, path):
    """En centímetros (escala aplicada, unidad 0,01), solo esta malla, con el color de los vértices."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.scale = (100.0, 100.0, 100.0)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                             colors_type="SRGB", bake_anim=False)
    obj.scale = (0.01, 0.01, 0.01)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def make_card(name, obj):
    """Tarjeta de lejos de un cultivo (D-060): saca la "foto" de costado de la hilera (sin fondo:
    PNG con transparencia, colores planos de los vértices) y arma la malla: un plano de 4 m a lo
    largo de la hilera con la foto, y dos planitos cruzados de 60 cm (para que de frente a las
    hileras no desaparezca). Exporta SourceArt/Field/<name>_Card.fbx y T_<name>_Card.png.
    Ejemplo: maíz -> plano de 4 x 2,6 m con 1024 x 666 px."""
    import bmesh
    scene = bpy.context.scene
    zs = [v.co.z for v in obj.data.vertices]
    height = max(zs) + 0.05
    others = [o for o in scene.objects if o != obj]
    for o in others:
        o.hide_render = True
    # Foto: cámara ortogonal mirando la hilera de costado (desde -Y), luz plana, sin fondo.
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "VERTEX"
    scene.display.shading.show_shadows = False
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = CARD_PX
    scene.render.resolution_y = max(64, int(round(CARD_PX * height / STRIP_M)))
    scene.render.resolution_percentage = 100
    cam_data = bpy.data.cameras.new("CardCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = STRIP_M
    cam = bpy.data.objects.new("CardCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -10.0, height / 2)
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = cam
    png = os.path.join(OUT, f"T_{name}_Card.png")
    scene.render.filepath = png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    for o in others:
        o.hide_render = False

    # Malla: plano a lo largo (UV = toda la foto) + dos cruzados en x = -1 y +1 (UV = una franja).
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def quad(corners, uvs):
        f = bm.faces.new([bm.verts.new(c) for c in corners])
        for loop, t in zip(f.loops, uvs):
            loop[uv].uv = t

    h = STRIP_M / 2
    quad([(-h, 0, 0), (h, 0, 0), (h, 0, height), (-h, 0, height)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for x in (-1.0, 1.0):
        u0, u1 = (x - 0.3 + h) / STRIP_M, (x + 0.3 + h) / STRIP_M
        quad([(x, -0.3, 0), (x, 0.3, 0), (x, 0.3, height), (x, -0.3, height)], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
    mesh = bpy.data.meshes.new(f"{name}_Card")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.get("M_Card") or bpy.data.materials.new("M_Card")
    mesh.materials.append(mat)
    card = bpy.data.objects.new(f"{name}_Card", mesh)
    scene.collection.objects.link(card)
    export(card, os.path.join(OUT, f"{name}_Card.fbx"))
    bpy.data.objects.remove(card, do_unlink=True)
    print(f"FIELDPROPS {name}_Card: foto {scene.render.resolution_x} x {scene.render.resolution_y} px, alto {height:.2f} m")


def render(folder, objs):
    """Render de control: todas las mallas en fila, con una persona de 1,75 m (cilindro naranja)."""
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "VERTEX"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 1600, 800
    for i, obj in enumerate(objs):
        obj.location = (0.0, i * 2.5, 0.0) if not obj.name.startswith("SM_Fence") else (-6.0, i * 2.5, 0.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=1.75, location=(3.0, -2.0, 0.875))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.ops.object.camera_add(location=(9.0, -9.0, 4.0))
    cam = bpy.context.active_object
    scene.camera = cam
    target = Vector((0.0, len(objs) * 1.1, 0.8))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(folder, "field_props.png")
    bpy.ops.render.render(write_still=True)
    cam.location = (1.5, -1.6, 1.4)
    cam.rotation_euler = (Vector((0.0, 1.0, 1.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(folder, "field_props_close.png")
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    renders = argv[argv.index("--renders") + 1] if "--renders" in argv else None
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    os.makedirs(OUT, exist_ok=True)
    objs = []
    for name, make in PROPS.items():
        rng = random.Random(name)   # siempre la misma planta
        global DARK_BASE_ON
        DARK_BASE_ON = name.startswith("SM_Crop_")
        obj = make(rng).to_object(name)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        xs = [v.co.x for v in obj.data.vertices]
        zs = [v.co.z for v in obj.data.vertices]
        print(f"FIELDPROPS {name}: {tris} triángulos, largo {max(xs) - min(xs):.2f} m, alto {max(zs):.2f} m")
        export(obj, os.path.join(OUT, name + ".fbx"))
        if name.startswith("SM_Crop_"):
            make_card(name, obj)
        objs.append(obj)
    if renders:
        render(renders, objs)
    print("FIELDPROPS_DONE")


if __name__ == "__main__":
    main()
