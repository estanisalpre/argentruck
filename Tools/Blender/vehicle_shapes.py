"""vehicle_shapes.py
Formas para vehículos más detallados que las mulas (D-057): trompas y guardabarros redondeados,
paneles de cabina en ángulo, barras entre dos puntos, rejillas, tapizados a cuadros. Complementa a
mule_common.py (que tiene cajas, cilindros, ruedas, esqueleto y exportación) con la MISMA
convención: metros, X adelante, +Y izquierda, Z arriba; cada pieza pegada 100 % a un hueso.

Ejemplo:
    loft("Hood", [section(x, ...) for x in xs], mats["M_Body"], "root", smooth=True)
arma la trompa del 1114 uniendo cortes transversales (como las cuadernas de un barco).
No se ejecuta sola: la usan make_truck_1114.py y make_acoplado.py.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from mule_common import finish_part


def _object_from_bmesh(bm, name):
    """bmesh -> objeto en la escena, con las normales hacia afuera (y sin puntos repetidos:
    los cortes con esquinas sin redondear repiten puntos)."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def loft(name, sections, mat, group="root", smooth=False, caps=True, bevel=0.0):
    """Une cortes transversales (cada uno, una lista cerrada de puntos 3D con la MISMA cantidad)
    en una pieza cerrada. Ejemplo: la trompa = 12 cortes redondeados a lo largo de X."""
    bm = bmesh.new()
    rings = [[bm.verts.new(Vector(p)) for p in sec] for sec in sections]
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    if caps:
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
    return finish_part(_object_from_bmesh(bm, name), name, mat, group, bevel=bevel, smooth=smooth)


def rounded_section(x, y_half, z0, z1, r_top, r_bottom=0.0, segs=6, y_center=0.0):
    """Corte transversal (en el plano YZ, a la altura x): rectángulo con las esquinas de ARRIBA
    redondeadas (r_top) y opcionalmente las de abajo (r_bottom). Todos los cortes tienen la misma
    cantidad de puntos (4 x (segs + 1)), así se pueden unir con loft().
    Ejemplo: rounded_section(3.0, 0.62, 1.0, 1.8, 0.2) = la trompa a 3 m del centro del camión."""
    r_top = max(0.0, min(r_top, y_half - 1e-3, (z1 - z0) / 2))
    r_bottom = max(0.0, min(r_bottom, y_half - 1e-3, (z1 - z0) / 2))
    corners = [(-(y_half - r_top), z1 - r_top, r_top, 90.0),       # arriba, lado -Y
               (-(y_half - r_bottom), z0 + r_bottom, r_bottom, 180.0),  # abajo, lado -Y
               ((y_half - r_bottom), z0 + r_bottom, r_bottom, 270.0),   # abajo, lado +Y
               ((y_half - r_top), z1 - r_top, r_top, 0.0)]              # arriba, lado +Y
    pts = []
    for cy, cz, r, a0 in corners:
        for k in range(segs + 1):
            a = math.radians(a0 + 90.0 * k / segs)
            pts.append((x, y_center + cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def section_from_profile(x, profile, y_center=0.0):
    """Corte a partir de un perfil 2D [(y, z), ...] ya armado."""
    return [(x, y_center + y, z) for y, z in profile]


def prism_xz(name, pts_xz, y0, y1, mat, group="root", smooth=False, bevel=0.0):
    """Polígono CONVEXO en el plano XZ (vista de costado) extruido de y0 a y1. Ejemplo: una
    puerta cuyo borde de abajo sigue al guardabarros, o un vidrio lateral con el parante inclinado."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for k in range(n):
        bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    return finish_part(_object_from_bmesh(bm, name), name, mat, group, bevel=bevel, smooth=smooth)


def prism_xy(name, pts_xy, z0, z1, mat, group="root", bevel=0.0):
    """Polígono CONVEXO en planta (XY) levantado de z0 a z1. Ejemplo: la lanza triangular."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts_xy]
    b = [bm.verts.new((x, y, z1)) for x, y in pts_xy]
    n = len(pts_xy)
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for k in range(n):
        bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    return finish_part(_object_from_bmesh(bm, name), name, mat, group, bevel=bevel)


def quad_slab(name, corners, thickness, mat, group="root"):
    """Placa plana de 4 esquinas (en cualquier ángulo) con espesor. Ejemplo: el parabrisas
    inclinado: corners = abajo-izq, abajo-der, arriba-der, arriba-izq."""
    c = [Vector(p) for p in corners]
    normal = (c[1] - c[0]).cross(c[3] - c[0]).normalized() * (thickness / 2)
    bm = bmesh.new()
    a = [bm.verts.new(p - normal) for p in c]
    b = [bm.verts.new(p + normal) for p in c]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for k in range(4):
        bm.faces.new([a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]])
    return finish_part(_object_from_bmesh(bm, name), name, mat, group)


def beam(name, p0, p1, width, height, mat, group="root", up=(0.0, 0.0, 1.0)):
    """Barra de sección rectangular de p0 a p1. Ejemplo: un parante del parabrisas, un brazo de
    la lanza. `up` = hacia dónde mira el alto de la sección."""
    p0, p1 = Vector(p0), Vector(p1)
    axis = (p1 - p0).normalized()
    side = axis.cross(Vector(up))
    if side.length < 1e-6:
        side = axis.orthogonal()
    side = side.normalized() * (width / 2)
    upv = side.cross(axis).normalized() * (height / 2)
    bm = bmesh.new()
    ring0 = [bm.verts.new(p0 + s * side + u * upv) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ring1 = [bm.verts.new(p1 + s * side + u * upv) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(ring0)
    bm.faces.new(list(reversed(ring1)))
    for k in range(4):
        bm.faces.new([ring0[k], ring0[(k + 1) % 4], ring1[(k + 1) % 4], ring1[k]])
    return finish_part(_object_from_bmesh(bm, name), name, mat, group)


def torus(name, center, major, minor, axis, mat, group="root", segs=32):
    """Aro (anillo) con eje "X", "Y" o "Z". Ejemplo: el aro cromado de un faro redondo (eje X)."""
    rotation = {"X": (0.0, math.pi / 2, 0.0), "Y": (math.pi / 2, 0.0, 0.0), "Z": (0.0, 0.0, 0.0)}[axis]
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=segs,
                                     minor_segments=10, location=center, rotation=rotation)
    return finish_part(bpy.context.active_object, name, mat, group, smooth=True)


def patterned_panel(name, x0, x1, y0, y1, z0, z1, mats, group, cells=(10, 8), seed=1, face="top"):
    """Panel de tapizado "a cuadritos" de varios colores (como la tela de los asientos de la foto):
    una caja cuya cara visible está dividida en celdas con materiales sorteados.
    face = "top" (almohadón) o "front" (respaldo, mira a +X). mats = lista de materiales."""
    rng = random.Random(seed)
    bm = bmesh.new()
    nu, nv = cells
    # Caja base (5 caras lisas con el primer material) + la cara visible dividida en celdas.
    def v(x, y, z):
        return bm.verts.new((x, y, z))
    box = {(i, j, k): v((x0, x1)[i], (y0, y1)[j], (z0, z1)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    faces = {
        "bottom": [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], "top": [(0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1)],
        "back": [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)], "front": [(1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)],
        "left": [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)], "right": [(0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)],
    }
    for fname, idx in faces.items():
        if fname != face:
            bm.faces.new([box[i] for i in idx]).material_index = 0
    for a in range(nu):
        for b in range(nv):
            if face == "top":
                xa, xb = x0 + (x1 - x0) * a / nu, x0 + (x1 - x0) * (a + 1) / nu
                ya, yb = y0 + (y1 - y0) * b / nv, y0 + (y1 - y0) * (b + 1) / nv
                quad = [v(xa, ya, z1 + 0.001), v(xa, yb, z1 + 0.001), v(xb, yb, z1 + 0.001), v(xb, ya, z1 + 0.001)]
            else:
                ya, yb = y0 + (y1 - y0) * a / nu, y0 + (y1 - y0) * (a + 1) / nu
                za, zb = z0 + (z1 - z0) * b / nv, z0 + (z1 - z0) * (b + 1) / nv
                quad = [v(x1 + 0.001, ya, za), v(x1 + 0.001, ya, zb), v(x1 + 0.001, yb, zb), v(x1 + 0.001, yb, za)]
            f = bm.faces.new(quad)
            f.material_index = rng.randrange(len(mats))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    vg = obj.vertex_groups.new(name=group)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    return obj
