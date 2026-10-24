"""make_acoplado_cerealero.py
El ACOPLADO CEREALERO de 4 ejes y 16 cubiertas (D-068), como los de las fotos del usuario
(Saved/Previews/Vehicles/modelos_a_crear: barandas altas con parantes y lona arriba).

De dónde sale cada parte:
  - CAJA (barandas, parantes, piso, lona con sus elásticos, paragolpes y faros de atrás): el modelo
    que trajo el usuario, SourceArt/Vehicles/Trailers/AcopladoCerealero/Source/carroceria.fbx (una
    caja de camión de 6,1 x 2,1 m). Se la lleva a medida de acoplado: 8,6 m de largo, 2,5 m de ancho
    y barandas el doble de altas (1,15 m), con una lona BAJA encima (hasta 2,90 m).
  - RUEDAS: wheels_trailer.fbx (misma carpeta): la cubierta lisa de ruta "DeliTire" con la llanta de
    10 bulones "disc_old", llevadas a 1,02 x 0,28 m (9.00-20, como el camión 1114). Duales en los 4 ejes.
  - Lo que el modelo no trae se arma acá: chasis, plato giratorio, tren delantero de 2 ejes con lanza,
    tándem de 2 ejes atrás, elásticos, guardabarros, barreros, protecciones laterales y auxilio.

Cómo funciona un acoplado (igual que el de 3 ejes, D-057): la caja se apoya atrás en el tándem y
adelante en el TREN DELANTERO por un PLATO GIRATORIO; la LANZA sale del tren delantero y su OJO va al
perno del camión. Por eso son DOS mallas que comparten el ORIGEN (el piso bajo el centro del plato):
  - SKM_AcopladoCerealero.fbx: caja + tándem. Huesos root, wheel_3l, wheel_3r, wheel_4l, wheel_4r.
  - SKM_AcopladoCerealeroDolly.fbx: tren delantero. Huesos root, wheel_1l, wheel_1r, wheel_2l,
    wheel_2r y drawbar (la lanza: gira en su bisagra).
  - AcopladoCerealero_points.json: medidas y puntos para Unreal (cm, izquierda = -Y): huesos, cajas
    de colisión, luces y DÓNDE VA EL TEXTO (costados y atrás de la lona).

Colores: la caja usa las ranuras M_Body (barandas), M_BodyTrim (parantes y herrajes, un poco más
oscuros) y M_Tarp (lona). En Unreal esas tres se pintan POR ACOPLADO (DT_TrailerPaints), así un mismo
modelo sale en muchas combinaciones de colores.

Ejecutar con: Tools/Scripts/blender.sh Tools/Blender/make_acoplado_cerealero.py [--renders <carpeta>]
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import (box, build_armature, clear_scene, convert_to_centimeters, cylinder,  # noqa: E402
                         export_fbx, join_and_skin, make_materials, parse_args, render_previews, report)
from vehicle_shapes import beam, torus  # noqa: E402

NAME = "AcopladoCerealero"
SOURCE = os.path.join(os.getcwd(), "SourceArt", "Vehicles", "Trailers", NAME, "Source")

# ---------------------------------------------------------------------------------------------
# Medidas (metros; X = adelante, +Y = izquierda, Z = arriba; el plato en x = 0)
# ---------------------------------------------------------------------------------------------
FRONT_X, REAR_X = 0.95, -7.65         # frente y cola de la caja: 8,6 m
HALF_W = 1.25                         # media caja (las barandas): 2,5 m de ancho
CHASSIS_BOTTOM, FLOOR_BOTTOM = 1.02, 1.30
TURNTABLE_Z = 1.18
TIRE_DIAMETER = 1.018                 # 9.00-20, igual que el camión 1114
R = TIRE_DIAMETER / 2
TRACK = 1.80                          # entre los centros de cada par de duales
DUAL_SPACING = 0.34                   # entre las dos cubiertas de un dual (centro a centro)
REAR_AXLES = (-5.25, -6.55)           # tándem de atrás: 1,30 m entre ejes
DOLLY_AXLES = (0.65, -0.65)           # tren delantero: 2 ejes, el plato al medio
HINGE = (1.30, 0.0, 0.66)             # bisagra de la lanza (hueso "drawbar")
EYE = (2.85, 0.0, 0.66)               # ojo de la lanza: va al perno del camión (el del 1114 está a 0,70 m)

# Caja del modelo del usuario, en metros reales (el FBX viene con escala 0,01): largo en +Y (frente)
# de -3,04 a 3,01; barandas de 1,39 a 1,96 m; lona de 1,83 a 2,89 m; ancho de barandas 2,07 m.
SRC_Y0, SRC_Y1 = -3.04, 3.01
SRC_HALF_W = 1.035
SRC_FLOOR_TOP, SRC_WALL_TOP = 1.39, 1.96
WALL_TOP = 2.55                       # barandas nuevas: de 1,39 a 2,55 m (1,16 m de alto)
ABOVE_WALL_SCALE = 0.72               # la lona arriba de las barandas, un poco más baja que la del modelo
WIDTH_SCALE = HALF_W / SRC_HALF_W
# La LONA va aparte (pedido del usuario: más baja, no tan alta): la del modelo (de 1,83 a 2,89 m, casi
# una caja) se aplasta para que el faldón cuelgue 35 cm sobre las barandas y el techo quede a 2,90 m.
SRC_TARP_BOTTOM, SRC_TARP_TOP = 1.83, 2.894
TARP_SKIRT_Z, TARP_TOP_Z = 2.20, 2.90

# Ruedas del modelo del usuario: diámetro 0,87 a 0,896 m, eje en X. Se usa la cubierta LISA de ruta
# ("DeliTire"; las otras dos tienen tacos de todoterreno) con la llanta de 10 bulones ("disc_old", la de
# camión). La cubierta viene muy ancha (0,34 m): se la lleva a 0,28 m y la llanta en la misma proporción.
TIRE_SRC, RIM_SRC = "DeliTire", "disc_old"
TIRE_WIDTH = 0.28
RIM_OUTWARD = 1.0                     # 1 = la cara de la llanta del FBX mira a +X (se gira para que mire afuera)

MATERIALS = {
    # Las tres primeras se pintan en Unreal por acoplado; acá, los colores de la foto de referencia.
    "M_Body": (0.42, 0.03, 0.02, 1.0),         # barandas (rojo de la foto)
    "M_BodyTrim": (0.30, 0.02, 0.015, 1.0),    # parantes y herrajes, más oscuros
    "M_Tarp": (0.02, 0.06, 0.30, 1.0),         # lona azul
    "M_Strap": (0.01, 0.01, 0.01, 1.0),        # elásticos de goma de la lona
    "M_Chassis": (0.02, 0.02, 0.02, 1.0),
    "M_Metal": (0.30, 0.30, 0.31, 1.0),
    "M_Tire": (0.015, 0.015, 0.015, 1.0),
    "M_Rim": (0.75, 0.75, 0.73, 1.0),
    "M_LensRed": (0.60, 0.01, 0.01, 1.0),
    "M_LensAmber": (0.80, 0.35, 0.0, 1.0),
}
# Material del FBX -> el nuestro. Ejemplo: "Lona" -> M_Tarp.
BODY_MATERIALS = {"Carroceria": "M_Body", "BaseCarroceria": "M_BodyTrim", "MetalCinza": "M_BodyTrim",
                  "lambert1": "M_BodyTrim", "PlasticoPreto": "M_Strap", "Lona": "M_Tarp", "Metal": "M_Chassis",
                  "BarraTraseira": "M_Chassis", "Vermelho": "M_LensRed", "Amarelo": "M_LensAmber"}
WHEEL_MATERIALS = {"Tire_mat": "M_Tire", "Rim_mat": "M_Rim", "rim_mat": "M_Rim", "Red_mat": "M_Metal",
                   "stil_mat": "M_Metal", "gold_mat": "M_Metal"}


def sides():
    return (1, -1)


# ---------------------------------------------------------------------------------------------
# Importar piezas de un FBX (todo "aplanado": sin padres ni transformaciones)
# ---------------------------------------------------------------------------------------------
def import_meshes(path, scale=1.0):
    """Importa un FBX y devuelve sus mallas con las transformaciones aplicadas a los vértices (en
    metros si scale lo corrige). Ejemplo: carroceria.fbx viene a 1/100 -> scale=100."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = []
    for o in new:
        if o.type != "MESH":
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        world = Matrix.Scale(scale, 4) @ o.matrix_world
        meshes.append((o, world))
    for o, world in meshes:
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(world)
        if o.data.has_custom_normals:
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return [o for o, _ in meshes]


def remap_materials(obj, table, mats):
    """Cambia los materiales del FBX por los nuestros (los que no están en la tabla quedan en M_Metal)."""
    for slot in obj.material_slots:
        name = slot.material.name.split(".")[0] if slot.material else ""
        slot.material = mats[table.get(name, "M_Metal")]


def finish_imported(obj, name, group):
    """Nombre, sombreado suave por ángulo y todo pegado a un hueso (grupo de vértices)."""
    obj.name = name
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except (AttributeError, RuntimeError):
        bpy.ops.object.shade_smooth()
    obj.select_set(False)
    vg = obj.vertex_groups.new(name=group)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")


# ---------------------------------------------------------------------------------------------
# Caja: el modelo del usuario llevado a medida de acoplado
# ---------------------------------------------------------------------------------------------
def map_height(z):
    """Altura nueva de un punto de la caja del modelo. Ejemplo: el borde de arriba de la baranda
    (1,96 m) pasa a 2,55 m; el piso (1,31 a 1,39 m) y lo de abajo (paragolpes) no cambian."""
    k = (WALL_TOP - SRC_FLOOR_TOP) / (SRC_WALL_TOP - SRC_FLOOR_TOP)
    return np.where(z <= SRC_FLOOR_TOP, z,
                    np.where(z <= SRC_WALL_TOP, SRC_FLOOR_TOP + (z - SRC_FLOOR_TOP) * k,
                             WALL_TOP + (z - SRC_WALL_TOP) * ABOVE_WALL_SCALE))


def build_box_from_model(m):
    """Importa carroceria.fbx y lo estira: el frente del modelo (+Y) pasa a +X (adelante del acoplado).
    Devuelve los datos medidos para Unreal: dónde va el texto y las luces de atrás."""
    parts = import_meshes(os.path.join(SOURCE, "carroceria.fbx"), scale=100.0)
    length_scale = (FRONT_X - REAR_X) / (SRC_Y1 - SRC_Y0)
    for i, o in enumerate(parts):
        remap_materials(o, BODY_MATERIALS, m)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        bx, by, bz = co[:, 0].copy(), co[:, 1].copy(), co[:, 2].copy()
        # Giro de -90° (frente +Y -> +X; un giro, no un espejo: las caras siguen mirando afuera).
        co[:, 0] = REAR_X + (by - SRC_Y0) * length_scale
        co[:, 1] = -bx * WIDTH_SCALE
        is_tarp = all(sl.material and sl.material.name == "M_Tarp" for sl in o.material_slots)
        if is_tarp:
            t = (bz - SRC_TARP_BOTTOM) / (SRC_TARP_TOP - SRC_TARP_BOTTOM)
            co[:, 2] = TARP_SKIRT_Z + t * (TARP_TOP_Z - TARP_SKIRT_Z)
        else:
            co[:, 2] = map_height(bz)
        o.data.vertices.foreach_set("co", co.ravel())
        o.data.update()
        finish_imported(o, f"Box{i:03d}", "root")
    return measure_box(parts)


def verts_with_material(objs, mat_name):
    """Puntos (N x 3) de las caras con ese material. Ejemplo: los de la lona."""
    pts = []
    for o in objs:
        idx = {i for i, s in enumerate(o.material_slots) if s.material and s.material.name == mat_name}
        if not idx:
            continue
        vs = o.data.vertices
        for p in o.data.polygons:
            if p.material_index in idx:
                pts.extend(vs[v].co[:] for v in p.vertices)
    return np.array(pts) if pts else np.zeros((0, 3))


def measure_box(parts):
    """Mide la lona (para el texto) y los faros (para las luces de verdad)."""
    tarp = verts_with_material(parts, "M_Tarp")
    mid = tarp[np.abs(tarp[:, 0] - (FRONT_X + REAR_X) / 2) < 1.5]
    side_y = float(mid[:, 1].max())
    # Faja "derecha" del costado de la lona: donde está a menos de 3 cm de su punto más afuera.
    flat = mid[mid[:, 1] > side_y - 0.03]
    z_lo, z_hi = float(flat[:, 2].min()), float(flat[:, 2].max())
    z_text = (z_lo + z_hi) / 2
    # (la lona tiene pocos puntos en los costados: se mira toda la faja, no solo cerca del medio)
    band = tarp[(tarp[:, 2] >= z_lo - 0.01) & (tarp[:, 2] <= z_hi + 0.01)]
    back_x = float(band[:, 0].min())
    lens = verts_with_material(parts, "M_LensRed")
    print(f"ACOPLADO: lona al costado y = {side_y:.3f} m, faja derecha z {z_lo:.2f}..{z_hi:.2f}; atrás x = {back_x:.3f}")
    print(f"ACOPLADO: faros de atrás x {lens[:, 0].min():.3f}, z {lens[:, 2].min():.2f}..{lens[:, 2].max():.2f}")
    top = max(float(tarp[:, 2].max()), WALL_TOP)
    # Cada faro de atrás del modelo (una pieza por faro): centro y color. Ejemplo: ámbar afuera, 3 rojos.
    lenses = []
    for o in parts:
        names = {s.material.name for s in o.material_slots if s.material}
        color = "amber" if "M_LensAmber" in names else "red" if "M_LensRed" in names else None
        if color:
            pts = np.array([v.co[:] for v in o.data.vertices])
            c = (pts.min(axis=0) + pts.max(axis=0)) / 2
            lenses.append({"color": color, "x": float(pts[:, 0].min()), "y": float(c[1]), "z": float(c[2]),
                           "size": float(max(np.ptp(pts[:, 1]), np.ptp(pts[:, 2])))})
    lenses.sort(key=lambda l: l["y"])
    print("ACOPLADO: faros " + ", ".join(f"{l['color']} y={l['y']:.2f}" for l in lenses))
    return {"lenses": lenses, "side_y": side_y, "text_z": z_text, "text_band": z_hi - z_lo, "back_x": back_x, "top": top,
            "lens_x": float(lens[:, 0].min()), "lens_z": float((lens[:, 2].min() + lens[:, 2].max()) / 2),
            "lens_half_w": float(np.abs(lens[:, 1]).max())}


# ---------------------------------------------------------------------------------------------
# Ruedas del modelo del usuario
# ---------------------------------------------------------------------------------------------
class WheelKit:
    """La cubierta y la llanta elegidas, centradas en el origen, con el eje en Y y a medida.
    Ejemplo: kit.add("wheel_3l", -5.25, 0.90, mats) arma los duales de ese hueso."""

    def __init__(self):
        objs = import_meshes(os.path.join(SOURCE, "wheels_trailer.fbx"))
        by_name = {o.name.split(".")[0]: o for o in objs}
        self.templates = []
        tire_pts = np.array([v.co[:] for v in by_name[TIRE_SRC].data.vertices])
        size = np.ptp(tire_pts, axis=0)                     # (ancho en X, diámetro, diámetro)
        round_scale = TIRE_DIAMETER / max(size[1], size[2])
        width_scale = TIRE_WIDTH / size[0]
        for key in (TIRE_SRC, RIM_SRC):
            o = by_name[key]
            pts = np.array([v.co[:] for v in o.data.vertices])
            center = (pts.min(axis=0) + pts.max(axis=0)) / 2
            # Al origen, a medida (ancho en X aparte del diámetro) y eje X -> Y (giro de 90° en Z).
            fit = Matrix.Diagonal((width_scale, round_scale, round_scale, 1.0))
            o.data.transform(Matrix.Rotation(math.radians(90 * RIM_OUTWARD), 4, "Z") @ fit @ Matrix.Translation(-center))
            self.templates.append(o)
        for o in objs:
            if o not in self.templates:
                bpy.data.objects.remove(o, do_unlink=True)
        width = np.ptp(np.array([v.co[:] for v in self.templates[0].data.vertices])[:, 1])
        print(f"ACOPLADO: cubierta {TIRE_SRC} + llanta {RIM_SRC}: {TIRE_DIAMETER:.3f} m x {width:.3f} m")
        self.width = float(width)

    def add(self, bone, x, y, mats):
        """Duales en (x, y): dos cubiertas separadas DUAL_SPACING, las llantas mirando hacia afuera."""
        side = 1.0 if y > 0 else -1.0
        for i, off in enumerate((-DUAL_SPACING / 2, DUAL_SPACING / 2)):
            for t in self.templates:
                o = bpy.data.objects.new(f"{bone}_{t.name}_{i}", t.data.copy())
                bpy.context.scene.collection.objects.link(o)
                turn = Matrix.Identity(4) if side > 0 else Matrix.Rotation(math.pi, 4, "Z")
                o.data.transform(Matrix.Translation((x, y + off, R)) @ turn)
                remap_materials(o, WHEEL_MATERIALS, mats)
                finish_imported(o, o.name, bone)

    def remove_templates(self):
        for o in self.templates:
            bpy.data.objects.remove(o, do_unlink=True)


# ---------------------------------------------------------------------------------------------
# Caja + tándem
# ---------------------------------------------------------------------------------------------
def build_body(m):
    measured = build_box_from_model(m)
    # Chasis: dos vigas, travesaños y el aro de arriba del plato giratorio.
    for s in sides():
        n = "L" if s > 0 else "R"
        box(f"Beam_{n}", REAR_X + 0.10, FRONT_X - 0.10, s * 0.42, s * 0.55, CHASSIS_BOTTOM, FLOOR_BOTTOM, m["M_Chassis"])
    x = REAR_X + 0.15
    i = 0
    while x < FRONT_X - 0.1:
        box(f"Cross{i}", x - 0.04, x + 0.04, -HALF_W + 0.05, HALF_W - 0.05, FLOOR_BOTTOM - 0.12, FLOOR_BOTTOM, m["M_Chassis"])
        x += 0.60
        i += 1
    cylinder("TurntableUpper", (0.0, 0.0, TURNTABLE_Z + 0.06), 0.66, 0.12, "Z", m["M_Chassis"], verts=40)

    # Tándem: elásticos, colgantes, ejes, guardabarros con barreros.
    a, b = REAR_AXLES
    for s in sides():
        n = "L" if s > 0 else "R"
        box(f"Leaf_{n}", b - 0.55, a + 0.55, s * 0.45, s * 0.56, 0.60, 0.70, m["M_Chassis"])
        for j, hx in enumerate((b - 0.55, (a + b) / 2, a + 0.55)):
            box(f"Hanger_{n}{j}", hx - 0.05, hx + 0.05, s * 0.45, s * 0.56, 0.62, CHASSIS_BOTTOM, m["M_Chassis"])
        y0, y1 = s * 0.55, s * (HALF_W - 0.02)
        box(f"Mudguard_{n}", b - 0.70, a + 0.70, min(y0, y1), max(y0, y1), 1.20, 1.23, m["M_Chassis"])
        box(f"MudFlap_{n}", b - 0.74, b - 0.71, min(y0, y1), max(y0, y1), 0.30, 1.20, m["M_Chassis"])
        # Protección lateral entre el tren delantero y el tándem (dos barras con sus soportes).
        yo, yi = s * (HALF_W - 0.06), s * (HALF_W - 0.12)
        for k, z in enumerate((0.55, 0.85)):
            box(f"SideGuard_{n}{k}", a + 0.75, -1.40, min(yo, yi), max(yo, yi), z - 0.05, z + 0.05, m["M_Metal"])
        for k, gx in enumerate((-1.50, -2.95, a + 0.85)):
            box(f"SideGuardPost_{n}{k}", gx - 0.04, gx + 0.04, min(yo, yi), max(yo, yi), 0.50, CHASSIS_BOTTOM, m["M_Metal"])
    for ax in REAR_AXLES:
        cylinder(f"Axle{ax:.2f}", (ax, 0.0, R), 0.07, 1.60, "Y", m["M_Chassis"], verts=16)

    # Auxilio colgado bajo el piso y cajón de herramientas.
    cylinder("SpareTire", (-2.2, 0.0, 0.84), R, 0.28, "Z", m["M_Tire"], verts=40)
    cylinder("SpareRim", (-2.2, 0.0, 0.84), 0.26, 0.29, "Z", m["M_Rim"], verts=28)
    for y in (-0.3, 0.3):
        box(f"SpareHolder{y}", -2.75, -1.65, y - 0.03, y + 0.03, 0.70, CHASSIS_BOTTOM, m["M_Chassis"])
    box("ToolBox", -4.40, -3.50, 0.62, 1.10, 0.70, CHASSIS_BOTTOM + 0.10, m["M_Metal"], bevel=0.01)
    return measured


# ---------------------------------------------------------------------------------------------
# Tren delantero: dos ejes, aro de abajo del plato, guardabarros y lanza
# ---------------------------------------------------------------------------------------------
def build_dolly(m):
    cylinder("TurntableLower", (0.0, 0.0, TURNTABLE_Z - 0.04), 0.66, 0.08, "Z", m["M_Chassis"], verts=40)
    cylinder("TurntableBalls", (0.0, 0.0, TURNTABLE_Z + 0.005), 0.62, 0.01, "Z", m["M_Metal"], verts=40)
    front, back = DOLLY_AXLES
    for s in sides():
        n = "L" if s > 0 else "R"
        box(f"DollyBeam_{n}", back - 0.40, front + 0.45, s * 0.45, s * 0.55, 0.85, TURNTABLE_Z - 0.08, m["M_Chassis"])
        box(f"DollyLeaf_{n}", back - 0.55, front + 0.55, s * 0.47, s * 0.58, 0.60, 0.70, m["M_Chassis"])
        for j, hx in enumerate((back - 0.55, 0.0, front + 0.55)):
            box(f"DollyHanger_{n}{j}", hx - 0.05, hx + 0.05, s * 0.45, s * 0.56, 0.62, 0.86, m["M_Chassis"])
        y0, y1 = s * 0.55, s * (HALF_W - 0.05)
        box(f"DollyMudguard_{n}", back - 0.62, front + 0.62, min(y0, y1), max(y0, y1), 1.08, 1.11, m["M_Chassis"])
        box(f"DollyMudFlap_{n}", back - 0.67, back - 0.64, min(y0, y1), max(y0, y1), 0.32, 1.08, m["M_Chassis"])
        # Bisagras de la lanza.
        box(f"HingeBracket_{n}", HINGE[0] - 0.06, HINGE[0] + 0.06, s * 0.40, s * 0.56, HINGE[2] - 0.10, 0.90, m["M_Chassis"])
        box(f"HingeArm_{n}", front + 0.40, HINGE[0], s * 0.45, s * 0.55, 0.80, 0.90, m["M_Chassis"])
    for x in (back - 0.30, 0.0, front + 0.30):
        box(f"DollyCross{x:.2f}", x - 0.05, x + 0.05, -0.55, 0.55, 0.85, TURNTABLE_Z - 0.08, m["M_Chassis"])
    for ax in DOLLY_AXLES:
        cylinder(f"DollyAxle{ax:.2f}", (ax, 0.0, R), 0.07, 1.60, "Y", m["M_Chassis"], verts=16)
    # Lanza en "A" (hueso drawbar): dos brazos que se juntan en la punta, una cruceta y el ojo.
    g = "drawbar"
    for s in sides():
        beam(f"DrawbarArm_{'L' if s > 0 else 'R'}", (HINGE[0], s * 0.48, HINGE[2]), (EYE[0] - 0.10, s * 0.05, EYE[2]),
             0.08, 0.10, m["M_Chassis"], g)
    brace_x = (HINGE[0] + EYE[0]) / 2
    brace_y = 0.48 + (0.05 - 0.48) * (brace_x - HINGE[0]) / (EYE[0] - 0.10 - HINGE[0])
    beam("DrawbarBrace", (brace_x, -brace_y, HINGE[2]), (brace_x, brace_y, HINGE[2]), 0.06, 0.08, m["M_Chassis"], g)
    box("DrawbarTip", EYE[0] - 0.14, EYE[0] - 0.04, -0.07, 0.07, EYE[2] - 0.05, EYE[2] + 0.05, m["M_Chassis"], g)
    torus("DrawbarEye", EYE, 0.05, 0.02, "Z", m["M_Metal"], g)
    cylinder("HingePin", (HINGE[0], 0.0, HINGE[2]), 0.03, 1.10, "Y", m["M_Metal"], g, verts=12)


# ---------------------------------------------------------------------------------------------
# Exportación
# ---------------------------------------------------------------------------------------------
def to_unreal(p):
    return [round(p[0] * 100, 1), round(-p[1] * 100, 1), round(p[2] * 100, 1)]


def bounds(mesh):
    xs = [v.co.x for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    return {"length_cm": round((max(xs) - min(xs)) * 100, 1), "height_cm": round((max(zs) - min(zs)) * 100, 1),
            "min_z_cm": round(min(zs) * 100, 1)}


def make_one(name, build, wheels, extra_bones, folder, renders, views, target):
    """Arma, informa y exporta UNA malla esquelética. Devuelve (datos para el JSON, lo que midió build)."""
    clear_scene()
    # Sin restos de la malla anterior: si no, los materiales salen "M_Chassis.001" en la segunda.
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    bpy.context.scene.unit_settings.scale_length = 1.0
    mats = make_materials(MATERIALS)
    measured = build(mats)
    kit = WheelKit()
    for bone, (x, y) in wheels.items():
        kit.add(bone, x, y, mats)
    kit.remove_templates()
    bone_list = [(b, (x, y, R), "root") for b, (x, y) in wheels.items()] + extra_bones
    arm_obj = build_armature(bone_list)
    mesh = join_and_skin(arm_obj, f"SKM_{name}")
    report(mesh, arm_obj)
    info = bounds(mesh)
    info["bones"] = {b.name: to_unreal(b.head_local) for b in arm_obj.data.bones}
    info["triangles"] = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    if renders:
        render_previews(renders, target=target, person_location=(-1.5, HALF_W + 0.7), ground_size=60.0,
                        views={f"{name}_{k}": v for k, v in views.items()})
    convert_to_centimeters(arm_obj, mesh)
    export_fbx(os.path.join(folder, f"SKM_{name}.fbx"), arm_obj, mesh)
    print(f"ACOPLADO: exportado SKM_{name} ({info['length_cm']} x {info['height_cm']} cm, {info['triangles']} triángulos)")
    return info, measured, kit.width


def main():
    renders = parse_args()
    folder = os.path.join(os.getcwd(), "SourceArt", "Vehicles", "Trailers", NAME)
    os.makedirs(folder, exist_ok=True)
    mid = (FRONT_X + REAR_X) / 2
    half = TRACK / 2
    body, box_data, tire_w = make_one(
        NAME, build_body,
        {"wheel_3l": (REAR_AXLES[0], half), "wheel_3r": (REAR_AXLES[0], -half),
         "wheel_4l": (REAR_AXLES[1], half), "wheel_4r": (REAR_AXLES[1], -half)}, [],
        folder, renders, {"01_tres_cuartos": (6.0, 10.0, 5.0), "02_lateral": (mid, 16.0, 2.0),
                          "03_atras": (REAR_X - 9.0, -5.0, 3.0), "04_abajo": (mid, 7.0, 0.4)}, (mid, 0.0, 1.8))
    dolly, _, _ = make_one(
        f"{NAME}Dolly", build_dolly,
        {"wheel_1l": (DOLLY_AXLES[0], half), "wheel_1r": (DOLLY_AXLES[0], -half),
         "wheel_2l": (DOLLY_AXLES[1], half), "wheel_2r": (DOLLY_AXLES[1], -half)}, [("drawbar", HINGE, "root")],
        folder, renders, {"01_tres_cuartos": (5.0, 4.0, 2.5), "02_lateral": (0.8, 6.0, 0.8)}, (0.8, 0.0, 0.7))
    top = box_data["top"]
    points = {
        "_comentario": f"Generado por Tools/Blender/make_acoplado_cerealero.py. cm, ejes de Unreal (izquierda = -Y).",
        "body": body, "dolly": dolly,
        "wheel_radius_cm": round(R * 100, 1), "dual_width_cm": round((DUAL_SPACING + tire_w) * 100, 1),
        "turntable": to_unreal((0.0, 0.0, TURNTABLE_Z)), "drawbar_eye": to_unreal(EYE),
        "body_box": {"center": to_unreal(((REAR_X - 0.06 + FRONT_X) / 2, 0.0, (CHASSIS_BOTTOM + top) / 2)),
                     "size": [round((FRONT_X - REAR_X + 0.06) * 100, 1), round(2 * (box_data["side_y"] + 0.01) * 100, 1),
                              round((top - CHASSIS_BOTTOM) * 100, 1)]},
        "dolly_box": {"center": to_unreal((0.0, 0.0, 0.75)),
                      "size": [round((DOLLY_AXLES[0] - DOLLY_AXLES[1] + 2 * R + 0.10) * 100, 1), 240.0, 80.0]},
        # Faros del modelo (cm, Unreal): las luces de verdad se prenden ahí. Ejemplo: {"color": "amber", "y": -112.0, ...}.
        "rear_lenses": [{"color": l["color"], "x": round(l["x"] * 100 - 0.5, 1), "y": round(-l["y"] * 100, 1),
                         "z": round(l["z"] * 100, 1), "size": round(l["size"] * 100, 1)} for l in box_data["lenses"]],
        "lamps": {"rear_x": round((box_data["lens_x"] - 0.01) * 100, 1), "rear_z": round(box_data["lens_z"] * 100, 1),
                  "rear_half_width": round(box_data["lens_half_w"] * 100, 1),
                  "front_x": round((FRONT_X + 0.03) * 100, 1), "top_z": round((WALL_TOP - 0.05) * 100, 1),
                  "half_width": round(HALF_W * 100, 1), "side_z": 150.0,
                  "side_x": [round(x * 100, 1) for x in (0.6, -1.5, -3.6, -5.8, -7.4)]},
        # Texto del dueño (nombre que pone el jugador): centro de cada cartel, mirando hacia afuera.
        "text": {"left": to_unreal(((FRONT_X + REAR_X) / 2, box_data["side_y"] + 0.012, box_data["text_z"])),
                 "right": to_unreal(((FRONT_X + REAR_X) / 2, -(box_data["side_y"] + 0.012), box_data["text_z"])),
                 "back": to_unreal((box_data["back_x"] - 0.012, 0.0, box_data["text_z"])),
                 "height_cm": round(min(0.40, box_data["text_band"] * 0.6) * 100, 1),
                 "side_max_width_cm": round((FRONT_X - REAR_X - 1.0) * 100, 1),
                 "back_max_width_cm": round((2 * box_data["side_y"] - 0.4) * 100, 1)},
        "paint_slots": {"body": "M_Body", "trim": "M_BodyTrim", "tarp": "M_Tarp"},
    }
    with open(os.path.join(folder, f"{NAME}_points.json"), "w", encoding="utf-8") as fh:
        json.dump(points, fh, ensure_ascii=False, indent=2)
    print("ACOPLADO_CEREALERO_DONE")


if __name__ == "__main__":
    main()
