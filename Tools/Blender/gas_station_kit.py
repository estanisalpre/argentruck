"""gas_station_kit.py
Herramientas de geometría para armar las estaciones de servicio por código (las usa
make_gas_stations.py; D-056). Todo en METROS: el paso a centímetros se hace recién al exportar.

Idea general:
  - Una Part es UNA malla en construcción (un bmesh) con color por vértice y ranuras de material
    por nombre. Ejemplo: part.box((0, 0, 0), (2, 1, 3), color, "paint") = un bloque de 2 x 1 x 3 m
    apoyado en el suelo, centrado en el origen, con el material de pintura.
  - Los materiales son pocos y genéricos ("paint", "metal", "glass", "emit"): el COLOR va en los
    vértices (igual que los cultivos, D-050), así una sola paleta pinta toda la estación.
  - Las caras se orientan solas: cada función le pasa a face() hacia dónde tiene que mirar (hint)
    y si quedó al revés se da vuelta. Así no hay caras invisibles por normales invertidas.
  - Colliders = cajas convexas (se exportan como UCX_ para Unreal: colisión simple, la que usan el
    camión y el personaje). Sockets = puntos con nombre (se exportan como SOCKET_ para Unreal).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# Material de Unreal/Blender que corresponde a cada clave corta.
# Ejemplo: "emit" = M_GS_Emissive (luces, LED, pantallas: brillan con el color del vértice).
MATERIALS = {
    "paint": "M_GS_Paint",
    "metal": "M_GS_Metal",
    "glass": "M_GS_Glass",
    "emit": "M_GS_Emissive",
    "asphalt": "M_GS_Asphalt",   # piso del playón: textura de asfalto (usa la UV, D-060)
}
UV_TILE_M = 4.0   # la textura de asfalto se repite cada 4 m (UV = posición en planta / 4 m)

UP = Vector((0.0, 0.0, 1.0))


def hex_to_linear(h):
    """'#0047BB' (sRGB, como lo da un programa de diseño) -> color lineal (lo que guarda el vértice)."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def rot2(x, y, yaw):
    """Gira el punto (x, y) un ángulo yaw (radianes) alrededor del origen. Ejemplo: rot2(1, 0, pi/2) = (0, 1)."""
    c, s = math.cos(yaw), math.sin(yaw)
    return (x * c - y * s, x * s + y * c)


# --- Contornos 2D (listas de puntos en sentido antihorario) ----------------------------------------

def rect(w, h, cx=0.0, cy=0.0):
    """Rectángulo de w x h centrado en (cx, cy)."""
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def rounded_rect(w, h, r, segs=6, cx=0.0, cy=0.0):
    """Rectángulo con las 4 esquinas redondeadas (radio r). Ejemplo: la isla de surtidores."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    pts = []
    corners = [(w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)]
    for ccx, ccy, a0 in corners:
        for k in range(segs + 1):
            a = math.radians(a0 + 90.0 * k / segs)
            pts.append((cx + ccx + r * math.cos(a), cy + ccy + r * math.sin(a)))
    return pts


def circle(r, sides=24, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * k / sides), cy + r * math.sin(2 * math.pi * k / sides)) for k in range(sides)]


def superellipse(a, b, n=2.6, sides=64, cx=0.0, cy=0.0):
    """Óvalo "cuadradón" (n = 2 es una elipse; más alto, más cuadrado). Ejemplo: los techos-nube de CPF."""
    pts = []
    for k in range(sides):
        t = 2 * math.pi * k / sides
        c, s = math.cos(t), math.sin(t)
        pts.append((cx + a * math.copysign(abs(c) ** (2 / n), c), cy + b * math.copysign(abs(s) ** (2 / n), s)))
    return pts


def rotate_outline(pts, yaw):
    return [rot2(x, y, yaw) for x, y in pts]


# --- Marcos: un plano en el espacio donde se dibuja en 2D (carteles, logos, letras) ---------------

class Frame:
    """Plano con origen y 3 ejes: right (u), up (v) y normal (w, hacia afuera de la cara).
    Ejemplo: un cartel en la pared que mira a la ruta (-Y) se dibuja en u, v y sobresale en w."""

    def __init__(self, origin, right, up, normal):
        self.o = Vector(origin)
        self.r = Vector(right).normalized()
        self.u = Vector(up).normalized()
        self.n = Vector(normal).normalized()

    def p(self, u, v, w=0.0):
        return self.o + self.r * u + self.u * v + self.n * w

    def offset(self, u=0.0, v=0.0, w=0.0):
        """El mismo plano corrido. Ejemplo: frame.offset(w=0.1) = 10 cm más afuera."""
        return Frame(self.p(u, v, w), self.r, self.u, self.n)


def facing(origin, direction):
    """Plano vertical que mira hacia `direction` (x, y), para leerlo desde ahí: la u va de izquierda a
    derecha para quien lo mira. Ejemplo: facing((0, 5, 3), (0, -1)) = un cartel que se lee desde la ruta."""
    n = Vector((direction[0], direction[1], 0.0)).normalized()
    return Frame(origin, UP.cross(n), UP, n)


def flat(origin, yaw=0.0):
    """Plano acostado en el piso (mira hacia arriba); yaw = hacia dónde corre la u. Ejemplo: letras pintadas."""
    c, s = math.cos(yaw), math.sin(yaw)
    return Frame(origin, (c, s, 0.0), (-s, c, 0.0), UP)


# --- Una malla en construcción -----------------------------------------------------------------------

class Part:
    """Una malla con color por vértice y ranuras de material. Ver el ejemplo al principio del archivo."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.color.new("Col")
        self.uv = self.bm.loops.layers.uv.new("UVMap")   # en planta (x, y) / UV_TILE_M: para el asfalto
        self.materials = []   # nombres de material en el orden de las ranuras

    def mat_index(self, key):
        name = MATERIALS[key]
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def face(self, pts, color, mat="paint", hint=None):
        """Una cara con su color. hint = hacia dónde tiene que mirar (si mira al revés, se da vuelta)."""
        pts = [Vector(p) for p in pts]
        if hint is not None:
            n = Vector((0.0, 0.0, 0.0))
            for i, a in enumerate(pts):   # normal por el método de Newell (sirve para cualquier polígono)
                b = pts[(i + 1) % len(pts)]
                n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            if n.dot(Vector(hint)) < 0:
                pts.reverse()
        try:
            f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        except ValueError:
            return None   # cara degenerada (dos puntos iguales): se saltea
        f.material_index = self.mat_index(mat)
        c = (*color, 1.0)
        for loop in f.loops:
            loop[self.col] = c
            loop[self.uv].uv = (loop.vert.co.x / UV_TILE_M, loop.vert.co.y / UV_TILE_M)
        return f

    # -- Sólidos ------------------------------------------------------------------------------------
    def box(self, c, s, color, mat="paint", yaw=0.0, top=None):
        """Bloque de s = (ancho X, fondo Y, alto Z) con c = (x, y, z de la BASE), girado yaw radianes.
        top = otro color para la cara de arriba. Ejemplo: box((0, 0, 0), (1, 1, 2), gris) = columna."""
        cx, cy, z0 = c
        sx, sy, sz = s
        corners = {}
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    x, y = rot2((i - 0.5) * sx, (j - 0.5) * sy, yaw)
                    corners[(i, j, k)] = Vector((cx + x, cy + y, z0 + k * sz))
        center = Vector((cx, cy, z0 + sz / 2))
        quads = [
            [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
            [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
            [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
        ]
        for q in quads:
            pts = [corners[k] for k in q]
            mid = sum(pts, Vector()) / 4
            col = top if (top is not None and q[0][2] == 1 and q[2][2] == 1) else color
            self.face(pts, col, mat, hint=mid - center)

    def box_between(self, x0, y0, z0, x1, y1, z1, color, mat="paint", top=None):
        """Bloque dado por dos esquinas opuestas. Ejemplo: una pared de x0 a x1."""
        self.box(((x0 + x1) / 2, (y0 + y1) / 2, min(z0, z1)), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), color, mat, top=top)

    def cyl(self, p0, p1, r0, r1, sides, color, mat="paint", caps=True):
        """Cilindro (o cono) de p0 a p1. Ejemplo: cyl((0,0,0), (0,0,6), 0.35, 0.22, 16, gris) = columna afinada."""
        p0, p1 = Vector(p0), Vector(p1)
        axis = (p1 - p0).normalized()
        side = axis.orthogonal().normalized()
        up = axis.cross(side)
        rings = []
        for p, r in ((p0, r0), (p1, r1)):
            rings.append([p + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * r
                          for k in range(sides)])
        for k in range(sides):
            k2 = (k + 1) % sides
            quad = [rings[0][k], rings[0][k2], rings[1][k2], rings[1][k]]
            self.face(quad, color, mat, hint=(rings[0][k] + rings[0][k2]) / 2 - p0)
        if caps:
            if r0 > 1e-4:
                self.face(rings[0], color, mat, hint=-axis)
            if r1 > 1e-4:
                self.face(rings[1], color, mat, hint=axis)

    def slab(self, frame, outline, w0, w1, color, mat="paint", front=None):
        """Contorno 2D (en u, v del marco) extruido de w0 a w1 a lo largo de la normal del marco.
        front = otro color para la cara de adelante (la de w1). Ejemplo: un logo redondo de 2 cm de espesor.
        El contorno tiene que ser convexo (rectángulos, círculos, óvalos)."""
        back = [frame.p(u, v, w0) for u, v in outline]
        fr = [frame.p(u, v, w1) for u, v in outline]
        self.face(back, color, mat, hint=-frame.n)
        self.face(fr, front if front is not None else color, mat, hint=frame.n)
        center = frame.p(sum(u for u, _ in outline) / len(outline), sum(v for _, v in outline) / len(outline), (w0 + w1) / 2)
        n = len(outline)
        for k in range(n):
            q = [back[k], back[(k + 1) % n], fr[(k + 1) % n], fr[k]]
            self.face(q, color, mat, hint=(q[0] + q[1]) / 2 - center)

    def prism(self, outline, z0, z1, color, mat="paint", top=None):
        """Contorno en planta (x, y) levantado de z0 a z1. Ejemplo: la isla con puntas redondeadas."""
        self.slab(flat((0.0, 0.0, 0.0)), outline, z0, z1, color, mat, front=top)

    def band(self, outline, z0, z1, color, mat="paint", grow=0.0):
        """Solo los costados de un prisma (sin tapas), agrandado `grow` hacia afuera.
        Ejemplo: el borde LED azul alrededor de un techo-nube."""
        cx = sum(x for x, _ in outline) / len(outline)
        cy = sum(y for _, y in outline) / len(outline)
        pts = []
        for x, y in outline:
            d = Vector((x - cx, y - cy, 0.0))
            d = d.normalized() * grow if d.length > 1e-6 else d
            pts.append((x + d.x, y + d.y))
        n = len(pts)
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            q = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]
            self.face(q, color, mat, hint=((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0.0))

    def decal(self, outline, z, color, mat="paint", down=False):
        """Polígono plano pintado (líneas del piso, luces del techo). down = mira hacia abajo (techos)."""
        self.face([(x, y, z) for x, y in outline], color, mat, hint=(0, 0, -1) if down else (0, 0, 1))

    def sweep(self, path, profile, color, mat="paint", side=(0.0, 1.0, 0.0), caps=True):
        """Barre un perfil 2D (u a lo largo de `side`, v hacia afuera de la curva) por un camino 3D.
        El camino tiene que estar en un plano perpendicular a `side`. Ejemplo: el techo de Maxion
        (perfil redondeado) siguiendo un camino recto que en las puntas se curva hasta el piso."""
        side = Vector(side).normalized()
        path = [Vector(p) for p in path]
        rings = []
        for i, p in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            n = t.cross(side).normalized()
            rings.append((p, t, [p + side * u + n * v for u, v in profile]))
        m = len(profile)
        for (pa, _, ra), (pb, _, rb) in zip(rings[:-1], rings[1:]):
            for k in range(m):
                q = [ra[k], ra[(k + 1) % m], rb[(k + 1) % m], rb[k]]
                self.face(q, color, mat, hint=(q[0] + q[1]) / 2 - pa)
        if caps:
            self.face(rings[0][2], color, mat, hint=-rings[0][1])
            self.face(rings[-1][2], color, mat, hint=rings[-1][1])

    def text(self, frame, body, height, depth, color, mat="paint", max_width=None, align="CENTER"):
        """Letras en relieve sobre un marco: `height` = alto real de las letras (m), `depth` = cuánto
        sobresalen. Ejemplo: part.text(facing((0, 0, 7), (0, -1)), "CPF", 1.2, 0.08, blanco).
        Usa la fuente que trae Blender (libre); con max_width se achica para que entre."""
        curve = bpy.data.curves.new("tmp_text", "FONT")
        curve.body = body
        curve.align_x = align
        curve.align_y = "CENTER"
        curve.size = 1.0
        curve.extrude = 0.5
        obj = bpy.data.objects.new("tmp_text", curve)
        bpy.context.scene.collection.objects.link(obj)
        deps = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.curves.remove(curve)
        if not mesh.vertices:
            bpy.data.meshes.remove(mesh)
            return
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        span_y = max(ys) - min(ys)
        scale = height / span_y if span_y > 1e-6 else 1.0
        if max_width and (max(xs) - min(xs)) * scale > max_width:
            scale = max_width / (max(xs) - min(xs))
        mid_y = (max(ys) + min(ys)) / 2
        mid_x = (max(xs) + min(xs)) / 2 if align == "CENTER" else 0.0
        for poly in mesh.polygons:
            pts = []
            for vi in poly.vertices:
                co = mesh.vertices[vi].co
                # z de la fuente va de -0,5 a 0,5: se pasa a 0..depth (apoyada sobre el marco).
                pts.append(frame.p((co.x - mid_x) * scale, (co.y - mid_y) * scale, (co.z + 0.5) * depth))
            # La normal original de la fuente, llevada al marco.
            nl = poly.normal
            hint = frame.r * nl.x + frame.u * nl.y + frame.n * nl.z
            self.face(pts, color, mat, hint=hint)
        bpy.data.meshes.remove(mesh)

    def blob(self, center, radius, color, mat="paint", squash=1.0, subdiv=1):
        """Bola de pocas caras (copa de un arbolito, arbusto). squash = achatada (0,7 = más baja)."""
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=radius)
        cx, cy, cz = center
        for f in tmp.faces:
            pts = [(cx + v.co.x, cy + v.co.y, cz + v.co.z * squash) for v in f.verts]
            mid = Vector((sum(p[0] for p in pts), sum(p[1] for p in pts), sum(p[2] for p in pts))) / len(pts)
            self.face(pts, color, mat, hint=mid - Vector(center))
        tmp.free()

    def triangles(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def to_object(self, name, collection):
        """Pasa el bmesh a un objeto de Blender con sus materiales (en metros)."""
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.color_attributes.active_color = mesh.color_attributes["Col"]
        mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index
        for mname in self.materials:
            mesh.materials.append(get_material(mname))
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


# --- Colisiones y sockets ---------------------------------------------------------------------------

class Extras:
    """Colliders (cajas convexas -> UCX_) y sockets (puntos con nombre -> SOCKET_) de una malla."""

    def __init__(self):
        self.colliders = []   # listas de 8 puntos (UCX_ en el FBX)
        self.boxes = []       # las mismas cajas como (centro, medidas, yaw, pitch): van al JSON
        self.sockets = []     # (nombre, (x, y, z), yaw en grados)

    def collide_box(self, c, s, yaw=0.0):
        """Caja de colisión con la misma convención que Part.box (c = base)."""
        cx, cy, z0 = c
        sx, sy, sz = s
        self.boxes.append(((cx, cy, z0 + sz / 2), (sx, sy, sz), math.degrees(yaw), 0.0))
        pts = []
        for i in (-0.5, 0.5):
            for j in (-0.5, 0.5):
                x, y = rot2(i * sx, j * sy, yaw)
                for z in (z0, z0 + sz):
                    pts.append((cx + x, cy + y, z))
        self.colliders.append(pts)

    def collide_between(self, x0, y0, z0, x1, y1, z1):
        self.collide_box(((x0 + x1) / 2, (y0 + y1) / 2, min(z0, z1)), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))

    def collide_segment(self, p0, p1, half_side, half_thick, side=(0.0, 1.0, 0.0)):
        """Caja a lo largo de un tramo p0 -> p1 (para las patas curvas: una caja por tramo)."""
        p0, p1, side = Vector(p0), Vector(p1), Vector(side).normalized()
        d = p1 - p0
        self.boxes.append((tuple((p0 + p1) / 2), (d.length, 2 * half_side, 2 * half_thick),
                           math.degrees(math.atan2(d.y, d.x)), math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))))
        n = (p1 - p0).normalized().cross(side).normalized()
        self.colliders.append([tuple(p + side * a + n * b) for p in (p0, p1)
                               for a in (-half_side, half_side) for b in (-half_thick, half_thick)])

    def socket(self, name, loc, yaw_deg=0.0):
        self.sockets.append((name, tuple(loc), yaw_deg))


def write_mesh_json(path, extras):
    """Colisión (cajas) y sockets de una malla, ya en ejes de Unreal (cm; lo que en Blender está en
    +Y queda en -Y y los giros se invierten). Lo lee setup_gas_stations.py: la importación de FBX de
    Unreal 5.8 (Interchange) no trae confiables los UCX_ ni los SOCKET_.
    Ejemplo: {"boxes": [{"center": [0, -3900, -20], "size": [11000, 7800, 40], "yaw": 0, "pitch": 0}], ...}"""
    import json

    def u(p):
        return [round(p[0] * 100, 2), round(-p[1] * 100, 2), round(p[2] * 100, 2)]

    data = {
        "boxes": [{"center": u(c), "size": [round(v * 100, 2) for v in s], "yaw": round(-yaw, 3), "pitch": round(pitch, 3)}
                  for c, s, yaw, pitch in extras.boxes],
        "sockets": [{"name": n, "location": u(loc), "yaw": round(-yaw, 3)} for n, loc, yaw in extras.sockets],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)


def make_colliders(base_name, extras, collection):
    """Objetos UCX_<malla>_NN (convexos), ocultos en la vista: Unreal los toma como colisión simple."""
    objs = []
    for i, pts in enumerate(extras.colliders):
        bm = bmesh.new()
        verts = [bm.verts.new(p) for p in pts]
        bmesh.ops.convex_hull(bm, input=verts)
        name = f"UCX_{base_name}_{i:02d}"
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.display_type = "WIRE"
        obj.hide_render = True
        collection.objects.link(obj)
        objs.append(obj)
    return objs


def make_sockets(extras, parent, collection):
    """Empties SOCKET_<nombre> hijos de la malla: en Unreal quedan como sockets de la malla
    (el script de Unreal los busca por nombre para poner surtidores, la caja, etc.)."""
    objs = []
    for name, loc, yaw in extras.sockets:
        e = bpy.data.objects.new("SOCKET_" + name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.6
        e.location = loc
        e.rotation_euler = (0.0, 0.0, math.radians(yaw))
        e.parent = parent
        collection.objects.link(e)
        objs.append(e)
    return objs


# --- Materiales (para ver la estación con color en Blender; en Unreal solo importa el nombre) -------

def get_material(name):
    """Material que pinta con el color de los vértices. Ejemplo: M_GS_Glass = vidrio transparente."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True   # en Blender 5 ya viene con nodos (la propiedad quedó vieja)
    except (AttributeError, TypeError):
        pass
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        out = nodes.get("Material Output") or nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    if name == "M_GS_Metal":
        bsdf.inputs["Metallic"].default_value = 0.8
        bsdf.inputs["Roughness"].default_value = 0.35
    elif name == "M_GS_Glass":
        bsdf.inputs["Roughness"].default_value = 0.05
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["Alpha"].default_value = 0.3
        mat.surface_render_method = "BLENDED"
    elif name == "M_GS_Emissive":
        links.new(attr.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 6.0
    return mat


# --- Exportación a Unreal (centímetros) --------------------------------------------------------------

def export_fbx(path, mesh_obj, colliders=(), sockets=()):
    """Exporta una malla con sus UCX_ y SOCKET_ a un FBX en CENTÍMETROS (igual que los cultivos:
    unidad de escena 0,01 y escala aplicada). Trabaja sobre COPIAS (así el .blend queda en metros):
    los originales se renombran un instante para que las copias lleven el nombre exacto.
    Ejemplo: export_fbx(".../SM_GS_CPF_V1.fbx", obj, ucx, sockets)."""
    scene = bpy.context.scene
    old_scale = scene.unit_settings.scale_length
    originals = [mesh_obj, *colliders, *sockets]
    names = [o.name for o in originals]
    temps = []
    to_cm = Matrix.Scale(100.0, 4)
    try:
        for o in originals:
            o.name = o.name + "__orig"
        scene.unit_settings.scale_length = 0.01
        main = None
        for o, name in zip(originals, names):
            if o.type == "MESH":
                data = o.data.copy()
                data.transform(to_cm)
                t = bpy.data.objects.new(name, data)
            else:
                t = bpy.data.objects.new(name, None)
                t.location = o.location * 100.0
                t.rotation_euler = o.rotation_euler
            scene.collection.objects.link(t)
            temps.append(t)
            if o is mesh_obj:
                main = t
        for t, o in zip(temps, originals):
            if o.type != "MESH":
                t.parent = main   # el socket tiene que ser hijo de la malla
        bpy.ops.object.select_all(action="DESELECT")
        for t in temps:
            t.select_set(True)
        bpy.context.view_layer.objects.active = main
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
                                 apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                                 colors_type="SRGB", bake_anim=False,
                                 # Ya en triángulos: Unreal 5.8 (Interchange) triangulaba mal las caras de
                                 # muchos lados (logos redondos y pantallas salían como triángulos rotos).
                                 use_triangles=True)
    finally:
        for t in temps:
            data = t.data
            bpy.data.objects.remove(t, do_unlink=True)
            if data is not None and data.users == 0:
                bpy.data.meshes.remove(data)
        for o, name in zip(originals, names):
            o.name = name
        scene.unit_settings.scale_length = old_scale
