"""make_acoplado.py
El ACOPLADO de 3 ejes (D-057), como el de la foto del usuario: caja metálica celeste de chapa con
nervaduras, lona azul atada arriba, un eje adelante con plato giratorio y LANZA, y un tándem atrás.
Sirve para cualquier camión con perno de enganche (por ahora, el 1114).

Cómo funciona uno de verdad (y cómo se arma acá):
  - La CAJA se apoya atrás en el tándem (2 ejes) y adelante en el TREN DELANTERO a través de un
    PLATO GIRATORIO (aro de bolas): el tren delantero gira en planta debajo de la caja.
  - La LANZA (barra en forma de A) sale del tren delantero, se articula arriba/abajo en una bisagra
    y termina en un OJO que se engancha en el perno del camión. Al doblar, el camión tira de la
    lanza hacia el costado, el tren delantero gira con ella y la caja lo sigue.
Por eso son DOS mallas (dos cuerpos de física unidos por el plato, ver ATrailerDolly):
  - SourceArt/Vehicles/Trailers/Acoplado/SKM_Acoplado.fbx: caja + tándem. Huesos root, wheel_2l,
    wheel_2r, wheel_3l, wheel_3r.
  - SourceArt/Vehicles/Trailers/Acoplado/SKM_AcopladoDolly.fbx: tren delantero. Huesos root,
    wheel_1l, wheel_1r y drawbar (la lanza: gira en su bisagra).
  - Acoplado_points.json: medidas y puntos para Unreal (cm, izquierda = -Y).
Las dos comparten el ORIGEN: el piso justo debajo del centro del plato (así, "derecho" es tener
las dos en el mismo lugar).

Medidas típicas de un acoplado cerealero de 3 ejes argentino (no de un fabricante): caja de 8,6 m
x 2,5 m, piso a 1,40 m, paredes hasta 2,85 m y lona hasta ~3,1 m; tándem con 1,35 m entre ejes;
lanza de ~1,5 m desde la bisagra; ojo a 0,66 m del piso (el perno del 1114 está a 0,70 m).
Cubiertas 9.00-20 con duales en los 3 ejes (como en la foto).

Ejecutar con: Tools/Scripts/blender.sh Tools/Blender/make_acoplado.py [--renders <carpeta>]
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import (box, build_armature, clear_scene, convert_to_centimeters, cylinder,  # noqa: E402
                         export_fbx, join_and_skin, make_materials, parse_args, render_previews, report, wheel)
from vehicle_shapes import beam, loft, torus  # noqa: E402

# ---------------------------------------------------------------------------------------------
# Medidas (metros)
# ---------------------------------------------------------------------------------------------
FRONT_X, REAR_X = 0.95, -7.65         # frente y cola de la caja (el plato queda en x = 0)
HALF_W = 1.25
CHASSIS_BOTTOM, FLOOR_BOTTOM, FLOOR_TOP = 1.02, 1.30, 1.40
WALL_TOP = 2.85
TARP_PEAK = 3.12
TURNTABLE_Z = 1.18                    # entre el aro de abajo (tren delantero) y el de arriba (caja)
TANDEM_X = (-5.20, -6.55)
TIRE_DIAMETER = 1.018                 # 9.00-20, igual que el camión
R = TIRE_DIAMETER / 2
TIRE_WIDTH = 0.26
RIM_RADIUS = 0.28
TRACK = 1.80
DUAL_SPACING = 0.30
HINGE = (0.77, 0.0, 0.66)             # bisagra de la lanza (hueso "drawbar")
EYE = (2.30, 0.0, 0.66)               # ojo de la lanza: va al perno del camión

MATERIALS = {
    "M_Body": (0.045, 0.376, 0.716, 1.0),      # celeste
    "M_BodyRib": (0.03, 0.29, 0.58, 1.0),      # nervaduras, un poco más oscuras
    "M_Tarp": (0.017, 0.08, 0.35, 1.0),        # lona azul
    "M_Rope": (0.55, 0.50, 0.38, 1.0),
    "M_Chassis": (0.02, 0.02, 0.02, 1.0),
    "M_Tire": (0.015, 0.015, 0.015, 1.0),
    "M_Rim": (0.75, 0.75, 0.73, 1.0),          # llantas claras (foto)
    "M_Metal": (0.30, 0.30, 0.31, 1.0),
}


def sides():
    return (1, -1)


# ---------------------------------------------------------------------------------------------
# Caja + tándem
# ---------------------------------------------------------------------------------------------
def build_body(m):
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
    box("Floor", REAR_X, FRONT_X, -HALF_W, HALF_W, FLOOR_BOTTOM, FLOOR_TOP, m["M_Chassis"])

    # Paredes de chapa celeste con nervaduras verticales, parantes y barandas.
    posts = [REAR_X, -5.50, -3.35, -1.20, FRONT_X]
    for s in sides():
        n = "L" if s > 0 else "R"
        y0, y1 = s * (HALF_W - 0.03), s * HALF_W
        box(f"Wall_{n}", REAR_X, FRONT_X, min(y0, y1), max(y0, y1), FLOOR_TOP, WALL_TOP, m["M_Body"])
        x = REAR_X + 0.15
        k = 0
        while x < FRONT_X - 0.1:
            if all(abs(x - p) > 0.12 for p in posts):
                box(f"Rib_{n}{k}", x - 0.025, x + 0.025, min(y1, s * (HALF_W + 0.025)), max(y1, s * (HALF_W + 0.025)),
                    FLOOR_TOP + 0.10, WALL_TOP - 0.10, m["M_BodyRib"])
            x += 0.30
            k += 1
        for j, px in enumerate(posts):
            box(f"Post_{n}{j}", px - 0.05, px + 0.05, min(y1, s * (HALF_W + 0.04)), max(y1, s * (HALF_W + 0.04)),
                FLOOR_BOTTOM, WALL_TOP + 0.03, m["M_BodyRib"])
        for name, za, zb in (("Low", FLOOR_BOTTOM - 0.02, FLOOR_TOP + 0.08), ("Top", WALL_TOP - 0.08, WALL_TOP + 0.03)):
            box(f"Rail{name}_{n}", REAR_X, FRONT_X, min(y1, s * (HALF_W + 0.035)), max(y1, s * (HALF_W + 0.035)), za, zb,
                m["M_BodyRib"])
    # Frente y puertas de atrás (con las barras de cierre verticales).
    for name, xa, xb in (("Front", FRONT_X - 0.03, FRONT_X), ("Back", REAR_X, REAR_X + 0.03)):
        box(f"{name}Wall", xa, xb, -HALF_W, HALF_W, FLOOR_TOP, WALL_TOP, m["M_Body"])
        out = xb + 0.025 if name == "Front" else xa - 0.025
        lo, hi = min(out, xb if name == "Front" else xa), max(out, xb if name == "Front" else xa)
        y = -HALF_W + 0.20
        while y < HALF_W - 0.15:
            box(f"{name}Rib{y:.2f}", lo, hi, y - 0.025, y + 0.025, FLOOR_TOP + 0.10, WALL_TOP - 0.10, m["M_BodyRib"])
            y += 0.30
        box(f"{name}TopRail", lo, hi, -HALF_W - 0.03, HALF_W + 0.03, WALL_TOP - 0.08, WALL_TOP + 0.03, m["M_BodyRib"])
    for y in (-0.85, -0.30, 0.30, 0.85):
        cylinder(f"DoorBar{y:.2f}", (REAR_X - 0.06, y, (FLOOR_TOP + WALL_TOP) / 2), 0.02, WALL_TOP - FLOOR_TOP - 0.10, "Z",
                 m["M_Metal"], verts=10)
    box("DoorSeam", REAR_X - 0.035, REAR_X, -0.01, 0.01, FLOOR_TOP, WALL_TOP, m["M_Chassis"])

    # Lona azul: un arco suave sobre la caja, con faldones y sogas cada 55 cm.
    def tarp_section(x, grow=0.0):
        pts = []
        for k in range(17):
            t = k / 16.0
            y = (HALF_W + 0.03 + grow) * (1 - 2 * t)
            z = WALL_TOP + 0.02 + grow + (TARP_PEAK - WALL_TOP) * math.cos(math.pi * (0.5 - t)) ** 0.7
            pts.append((x, y, z))
        pts.append((x, -(HALF_W + 0.03 + grow), WALL_TOP - 0.02))
        pts.append((x, HALF_W + 0.03 + grow, WALL_TOP - 0.02))
        return pts

    loft("Tarp", [tarp_section(x) for x in (REAR_X - 0.02, REAR_X + 0.10, FRONT_X - 0.10, FRONT_X + 0.02)], m["M_Tarp"], smooth=True)
    for s in sides():
        n = "L" if s > 0 else "R"
        box(f"TarpSkirt_{n}", REAR_X, FRONT_X, min(s * (HALF_W + 0.04), s * (HALF_W + 0.055)),
            max(s * (HALF_W + 0.04), s * (HALF_W + 0.055)), WALL_TOP - 0.22, WALL_TOP + 0.03, m["M_Tarp"])
    x = REAR_X + 0.30
    i = 0
    while x < FRONT_X - 0.2:
        loft(f"Rope{i}", [tarp_section(x - 0.012, 0.012), tarp_section(x + 0.012, 0.012)], m["M_Rope"])
        x += 0.55
        i += 1

    # Tándem: elásticos, ejes, guardabarros con barreros.
    for s in sides():
        n = "L" if s > 0 else "R"
        box(f"Leaf_{n}", TANDEM_X[1] - 0.55, TANDEM_X[0] + 0.55, s * 0.45, s * 0.56, 0.60, 0.70, m["M_Chassis"])
        for j, hx in enumerate((TANDEM_X[1] - 0.55, (TANDEM_X[0] + TANDEM_X[1]) / 2, TANDEM_X[0] + 0.55)):
            box(f"Hanger_{n}{j}", hx - 0.05, hx + 0.05, s * 0.45, s * 0.56, 0.62, CHASSIS_BOTTOM, m["M_Chassis"])
        y0, y1 = s * 0.55, s * (HALF_W - 0.02)
        box(f"Mudguard_{n}", TANDEM_X[1] - 0.70, TANDEM_X[0] + 0.70, min(y0, y1), max(y0, y1), 1.20, 1.23, m["M_Chassis"])
        box(f"MudFlap_{n}", TANDEM_X[1] - 0.74, TANDEM_X[1] - 0.71, min(y0, y1), max(y0, y1), 0.30, 1.20, m["M_Chassis"])
    for ax in TANDEM_X:
        cylinder(f"Axle{ax:.2f}", (ax, 0.0, R), 0.07, 1.60, "Y", m["M_Chassis"], verts=16)

    # Cola: barra de luces y paragolpes; rueda de auxilio colgada bajo el piso; cajón de herramientas.
    box("RearLightBar", REAR_X - 0.06, REAR_X, -1.15, 1.15, 0.80, 0.95, m["M_Chassis"])
    box("RearBumper", REAR_X - 0.10, REAR_X - 0.02, -1.10, 1.10, 0.48, 0.62, m["M_Chassis"])
    for s in sides():
        box(f"BumperArm_{'L' if s > 0 else 'R'}", REAR_X - 0.06, REAR_X + 0.10, s * 0.50, s * 0.58, 0.48, CHASSIS_BOTTOM,
            m["M_Chassis"])
    cylinder("SpareTire", (-2.6, 0.0, 0.84), R, TIRE_WIDTH, "Z", m["M_Tire"], verts=40)
    cylinder("SpareRim", (-2.6, 0.0, 0.84), RIM_RADIUS, TIRE_WIDTH + 0.01, "Z", m["M_Rim"], verts=28)
    for y in (-0.3, 0.3):
        box(f"SpareHolder{y}", -3.15, -2.05, y - 0.03, y + 0.03, 0.70, CHASSIS_BOTTOM, m["M_Chassis"])
    box("ToolBox", -2.0, -1.1, 0.70, 1.15, 0.78, CHASSIS_BOTTOM + 0.10, m["M_Metal"], bevel=0.01)


# ---------------------------------------------------------------------------------------------
# Tren delantero: eje, aro de abajo del plato, guardabarros y lanza
# ---------------------------------------------------------------------------------------------
def build_dolly(m):
    cylinder("TurntableLower", (0.0, 0.0, TURNTABLE_Z - 0.04), 0.66, 0.08, "Z", m["M_Chassis"], verts=40)
    cylinder("TurntableBalls", (0.0, 0.0, TURNTABLE_Z + 0.005), 0.62, 0.01, "Z", m["M_Metal"], verts=40)
    for s in sides():
        n = "L" if s > 0 else "R"
        box(f"DollyBeam_{n}", -0.75, 0.75, s * 0.45, s * 0.55, 0.85, TURNTABLE_Z - 0.08, m["M_Chassis"])
        box(f"DollyLeaf_{n}", -0.55, 0.55, s * 0.47, s * 0.58, 0.60, 0.70, m["M_Chassis"])
        y0, y1 = s * 0.55, s * (HALF_W - 0.05)
        box(f"DollyMudguard_{n}", -0.65, 0.65, min(y0, y1), max(y0, y1), 1.08, 1.11, m["M_Chassis"])
        box(f"DollyMudFlap_{n}", -0.70, -0.67, min(y0, y1), max(y0, y1), 0.32, 1.08, m["M_Chassis"])
        # Bisagras de la lanza.
        box(f"HingeBracket_{n}", HINGE[0] - 0.06, HINGE[0] + 0.06, s * 0.40, s * 0.56, HINGE[2] - 0.10, 0.90, m["M_Chassis"])
    for x in (-0.70, 0.0, 0.70):
        box(f"DollyCross{x}", x - 0.05, x + 0.05, -0.55, 0.55, 0.85, TURNTABLE_Z - 0.08, m["M_Chassis"])
    cylinder("DollyAxle", (0.0, 0.0, R), 0.07, 1.60, "Y", m["M_Chassis"], verts=16)
    # Lanza en "A" (hueso drawbar): dos brazos que se juntan en la punta, una cruceta y el ojo.
    g = "drawbar"
    for s in sides():
        beam(f"DrawbarArm_{'L' if s > 0 else 'R'}", (HINGE[0], s * 0.48, HINGE[2]), (EYE[0] - 0.10, s * 0.05, EYE[2]),
             0.08, 0.10, m["M_Chassis"], g)
    beam("DrawbarBrace", (1.35, -0.33, HINGE[2]), (1.35, 0.33, HINGE[2]), 0.06, 0.08, m["M_Chassis"], g)
    box("DrawbarTip", EYE[0] - 0.14, EYE[0] - 0.04, -0.07, 0.07, EYE[2] - 0.05, EYE[2] + 0.05, m["M_Chassis"], g)
    torus("DrawbarEye", EYE, 0.05, 0.02, "Z", m["M_Metal"], g)
    cylinder("HingePin", (HINGE[0], 0.0, HINGE[2]), 0.03, 1.10, "Y", m["M_Metal"], g, verts=12)


def to_unreal(p):
    return [round(p[0] * 100, 1), round(-p[1] * 100, 1), round(p[2] * 100, 1)]


def bounds(mesh):
    xs = [v.co.x for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    return {"length_cm": round((max(xs) - min(xs)) * 100, 1), "height_cm": round((max(zs) - min(zs)) * 100, 1),
            "min_z_cm": round(min(zs) * 100, 1)}


def make_one(name, build, bones, folder, renders, views, target):
    """Arma, informa y exporta UNA malla esquelética. Devuelve sus datos para el JSON."""
    clear_scene()
    bpy.context.scene.unit_settings.scale_length = 1.0
    mats = make_materials(MATERIALS)
    build(mats)
    for bone, (x, y) in bones["wheels"].items():
        wheel(bone, x, y, R, TIRE_WIDTH, RIM_RADIUS, mats, dual=True, dual_spacing=DUAL_SPACING)
    bone_list = [(b, (x, y, R), "root") for b, (x, y) in bones["wheels"].items()] + bones.get("extra", [])
    arm_obj = build_armature(bone_list)
    mesh = join_and_skin(arm_obj, f"SKM_{name}")
    report(mesh, arm_obj)
    info = bounds(mesh)
    info["bones"] = {b.name: to_unreal(b.head_local) for b in arm_obj.data.bones}
    if renders:
        render_previews(renders, target=target, person_location=(-1.5, HALF_W + 0.7), ground_size=60.0,
                        views={f"{name}_{k}": v for k, v in views.items()})
    convert_to_centimeters(arm_obj, mesh)
    export_fbx(os.path.join(folder, f"SKM_{name}.fbx"), arm_obj, mesh)
    print(f"ACOPLADO: exportado SKM_{name} ({info['length_cm']} x {info['height_cm']} cm)")
    return info


def main():
    renders = parse_args()
    folder = os.path.join(os.getcwd(), "SourceArt", "Vehicles", "Trailers", "Acoplado")
    os.makedirs(folder, exist_ok=True)
    mid = (FRONT_X + REAR_X) / 2
    body = make_one("Acoplado", build_body,
                    {"wheels": {"wheel_2l": (TANDEM_X[0], TRACK / 2), "wheel_2r": (TANDEM_X[0], -TRACK / 2),
                                "wheel_3l": (TANDEM_X[1], TRACK / 2), "wheel_3r": (TANDEM_X[1], -TRACK / 2)}},
                    folder, renders, {"01_tres_cuartos": (6.0, 10.0, 5.0), "02_lateral": (mid, 16.0, 2.0),
                                      "03_atras": (REAR_X - 9.0, -5.0, 3.0)}, (mid, 0.0, 1.8))
    dolly = make_one("AcopladoDolly", build_dolly,
                     {"wheels": {"wheel_1l": (0.0, TRACK / 2), "wheel_1r": (0.0, -TRACK / 2)},
                      "extra": [("drawbar", HINGE, "root")]},
                     folder, renders, {"01_tres_cuartos": (5.0, 4.0, 2.5)}, (0.8, 0.0, 0.7))
    points = {
        "_comentario": "Generado por Tools/Blender/make_acoplado.py. cm, ejes de Unreal (izquierda = -Y).",
        "body": body, "dolly": dolly,
        "wheel_radius_cm": round(R * 100, 1), "dual_width_cm": round((DUAL_SPACING + TIRE_WIDTH) * 100, 1),
        "turntable": to_unreal((0.0, 0.0, TURNTABLE_Z)), "drawbar_eye": to_unreal(EYE),
        "body_box": {"center": to_unreal(((REAR_X - 0.06 + FRONT_X) / 2, 0.0, (CHASSIS_BOTTOM + TARP_PEAK) / 2)),
                     "size": [round((FRONT_X - REAR_X + 0.06) * 100, 1), round(2 * (HALF_W + 0.04) * 100, 1),
                              round((TARP_PEAK - CHASSIS_BOTTOM) * 100, 1)]},
        "dolly_box": {"center": to_unreal((0.025, 0.0, 0.75)), "size": [155.0, 240.0, 80.0]},
        "lamps": {"rear_x": round((REAR_X - 0.065) * 100, 1), "rear_z": 87.5, "front_x": round((FRONT_X + 0.03) * 100, 1),
                  "top_z": round((WALL_TOP - 0.05) * 100, 1), "half_width": round(HALF_W * 100, 1),
                  "side_x": [round(x * 100, 1) for x in (0.6, -1.5, -3.6, -5.8, -7.5)]},
    }
    with open(os.path.join(folder, "Acoplado_points.json"), "w", encoding="utf-8") as fh:
        json.dump(points, fh, ensure_ascii=False, indent=2)
    print("ACOPLADO_DONE")


main()
