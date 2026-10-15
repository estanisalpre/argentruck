"""Genera la "mula": tractor 4x2 provisional con medidas reales, listo para Chaos Vehicles.

Qué produce:
  - SourceArt/Vehicles/Trucks/Mule/SKM_TruckMule.fbx: malla esquelética con un hueso raíz
    ("root"), uno por rueda ("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"), la cabina ("cab",
    con suspensión propia) y el volante ("steering_wheel", cuelga de la cabina).
    Cada pieza está pegada 100 % a su hueso; chasis, tanque, escalones, etc., a "root".
  - Opcional (--renders <carpeta>): imágenes de control desde varios ángulos, con una
    persona de 1,75 m como referencia de escala.

Es un modelo de ingeniería, no arte final: formas simples con medidas correctas. El modelo
definitivo lo reemplaza más adelante manteniendo los MISMOS nombres de huesos.

Ejecutar con:
  Tools/Scripts/blender.sh Tools/Blender/make_truck_mule.py [--renders <carpeta>]

Convenciones (Blender, metros):
  X = adelante, +Y = IZQUIERDA (lado del conductor), Z = arriba.
  Origen = piso, en el punto medio entre los dos ejes.
  Al importar en Unreal, +Y de Blender pasa a -Y (Unreal es "mano izquierda"): el lado del
  conductor queda en -Y, igual que BP_TruckProto.

Medidas típicas de un tractor 4x2 de larga distancia (no de una marca en particular):
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import (box, build_armature, clear_scene, convert_to_centimeters, cylinder,  # noqa: E402
                         export_fbx, finish_part, join_and_skin, make_materials, parse_args,
                         render_previews, report)
from mule_common import wheel as mule_wheel  # noqa: E402

# ---------------------------------------------------------------------------------------
# Parámetros (metros). Cambiar acá y regenerar.
# ---------------------------------------------------------------------------------------
WHEELBASE = 3.70            # distancia entre ejes
FRONT_OVERHANG = 1.40       # del eje delantero al paragolpes
REAR_OVERHANG = 0.85        # del eje trasero al final del chasis
TIRE_DIAMETER = 1.0435      # cubierta 295/80 R22.5: 22,5" + 2 x 80 % x 295 mm
TIRE_WIDTH = 0.295
RIM_RADIUS = 0.286          # llanta de 22,5"
FRONT_TRACK = 2.05          # trocha delantera (centro a centro de cubierta)
REAR_TRACK = 1.82           # trocha trasera (centro a centro del par de duales)
DUAL_SPACING = 0.34         # separación entre las dos cubiertas de un dual
FRAME_TOP = 1.02            # altura de la cara superior de los largueros
FRAME_RAIL_GAP = 0.86       # separación exterior entre largueros
FIFTH_WHEEL_HEIGHT = 1.20   # altura del plato de la quinta rueda
FIFTH_WHEEL_OFFSET = 0.40   # quinta rueda adelantada respecto del eje trasero
CAB_LENGTH = 2.30
CAB_WIDTH = 2.48
CAB_FLOOR = 1.25            # altura de la parte baja de la cabina
CAB_ROOF = 3.55
DEFLECTOR_TOP = 3.90        # altura total con deflector de techo

# Cabina con suspensión propia (hueso "cab"): pivota en el piso de la cabina.
CAB_PIVOT = (2.10, 0.0, CAB_FLOOR)
# Volante (hueso "steering_wheel", cuelga de "cab"): frente al asiento del conductor (+Y en
# Blender = izquierda), columna inclinada 60° sobre la horizontal apuntando al conductor.
STEERING_WHEEL_CENTER = (2.88, 0.62, 2.42)
STEERING_WHEEL_RADIUS = 0.22      # aro de 44 cm
STEERING_COLUMN_TILT = 30.0       # grados del eje respecto de la vertical (hacia atrás)

FRONT_X = WHEELBASE / 2 + FRONT_OVERHANG
REAR_X = -(WHEELBASE / 2 + REAR_OVERHANG)
R = TIRE_DIAMETER / 2

# Huesos de rueda: nombre -> (x, y, centro de la cubierta o del par de duales)
WHEELS = {
    "wheel_fl": (WHEELBASE / 2, FRONT_TRACK / 2),
    "wheel_fr": (WHEELBASE / 2, -FRONT_TRACK / 2),
    "wheel_rl": (-WHEELBASE / 2, REAR_TRACK / 2),
    "wheel_rr": (-WHEELBASE / 2, -REAR_TRACK / 2),
}

# Materiales: nombre -> color (RGBA). En Unreal aparecen como ranuras de material.
MATERIALS = {
    "M_Body": (0.10, 0.25, 0.55, 1.0),
    "M_Glass": (0.05, 0.07, 0.10, 1.0),
    "M_Chassis": (0.08, 0.08, 0.08, 1.0),
    "M_Tire": (0.02, 0.02, 0.02, 1.0),
    "M_Rim": (0.60, 0.60, 0.62, 1.0),
    "M_Light": (0.95, 0.90, 0.70, 1.0),
}


def wheel(bone, x, y, mats, dual):
    """Rueda de la mula (cubierta 295/80 R22.5); dual = par de cubiertas (eje trasero)."""
    mule_wheel(bone, x, y, R, TIRE_WIDTH, RIM_RADIUS, mats, dual, DUAL_SPACING)


def build_body(m):
    rail_y = FRAME_RAIL_GAP / 2
    # Chasis: dos largueros y travesaños.
    for side in (1, -1):
        box(f"Rail_{'L' if side > 0 else 'R'}", REAR_X, FRONT_X - 0.20, side * (rail_y - 0.10), side * rail_y,
            FRAME_TOP - 0.28, FRAME_TOP, m["M_Chassis"])
    for i, x in enumerate((REAR_X + 0.10, -WHEELBASE / 2, 0.0, WHEELBASE / 2)):
        box(f"Crossmember_{i}", x - 0.06, x + 0.06, -rail_y, rail_y, FRAME_TOP - 0.22, FRAME_TOP - 0.06, m["M_Chassis"])

    # Cabina (cab-over: el eje delantero queda debajo) y deflector de techo.
    cab_x0 = FRONT_X - CAB_LENGTH
    half_w = CAB_WIDTH / 2
    box("Cab", cab_x0, FRONT_X - 0.05, -half_w, half_w, CAB_FLOOR, CAB_ROOF, m["M_Body"], "cab", bevel=0.08)
    box("RoofDeflector", cab_x0 + 0.30, FRONT_X - 0.40, -half_w + 0.10, half_w - 0.10, CAB_ROOF, DEFLECTOR_TOP,
        m["M_Body"], "cab", bevel=0.10)

    # Parabrisas, ventanillas, parrilla y faros.
    box("Windshield", FRONT_X - 0.07, FRONT_X - 0.03, -half_w + 0.12, half_w - 0.12, 2.35, 3.30, m["M_Glass"], "cab")
    for side in (1, -1):
        y = side * (half_w + 0.005)
        box(f"SideWindow_{'L' if side > 0 else 'R'}", FRONT_X - 0.95, FRONT_X - 0.25, y - 0.01, y + 0.01,
            2.40, 3.20, m["M_Glass"], "cab")
        box(f"Headlight_{'L' if side > 0 else 'R'}", FRONT_X - 0.07, FRONT_X - 0.02, side * (half_w - 0.45),
            side * (half_w - 0.12), 1.40, 1.58, m["M_Light"], "cab")
    box("Grille", FRONT_X - 0.08, FRONT_X - 0.02, -0.80, 0.80, 1.45, 2.20, m["M_Chassis"], "cab")
    box("Bumper", FRONT_X - 0.20, FRONT_X + 0.05, -half_w + 0.02, half_w - 0.02, 0.55, 1.00, m["M_Chassis"], bevel=0.04)

    # Escalones de ambas puertas y espejos.
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        for j, z in enumerate((0.55, 0.92)):
            box(f"Step_{s}{j}", FRONT_X - 0.85, FRONT_X - 0.40, side * (half_w - 0.30), side * (half_w - 0.02),
                z - 0.03, z + 0.03, m["M_Chassis"])
        box(f"MirrorArm_{s}", FRONT_X - 0.35, FRONT_X - 0.30, side * half_w, side * (half_w + 0.25), 2.95, 3.00,
            m["M_Chassis"], "cab")
        box(f"Mirror_{s}", FRONT_X - 0.36, FRONT_X - 0.29, side * (half_w + 0.20), side * (half_w + 0.32), 2.55, 3.05,
            m["M_Chassis"], "cab")

    # Tanque de combustible (lado conductor), caja de baterías/tanques de aire y escape.
    cylinder("FuelTank", (0.20, rail_y + 0.40, 0.72), 0.33, 1.20, "X", m["M_Rim"], verts=32)
    box("BatteryBox", -0.30, 0.70, -(rail_y + 0.55), -rail_y, 0.50, 1.00, m["M_Chassis"], bevel=0.02)
    cylinder("ExhaustStack", (cab_x0 - 0.12, -(half_w - 0.20), 2.40), 0.07, 2.90, "Z", m["M_Rim"], verts=16)

    # Quinta rueda: soporte + plato a FIFTH_WHEEL_HEIGHT.
    fw_x = -WHEELBASE / 2 + FIFTH_WHEEL_OFFSET
    box("FifthWheelMount", fw_x - 0.40, fw_x + 0.40, -rail_y, rail_y, FRAME_TOP, FIFTH_WHEEL_HEIGHT - 0.08, m["M_Chassis"])
    cylinder("FifthWheelPlate", (fw_x, 0.0, FIFTH_WHEEL_HEIGHT - 0.04), 0.45, 0.08, "Z", m["M_Rim"], verts=32)

    # Guardabarros traseros y paragolpes trasero con luces.
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        y0, y1 = side * (REAR_TRACK / 2 - 0.40), side * (REAR_TRACK / 2 + 0.40)
        box(f"Mudguard_{s}", -WHEELBASE / 2 - 0.65, -WHEELBASE / 2 + 0.65, y0, y1, 1.10, 1.14, m["M_Chassis"])
        box(f"MudFlap_{s}", -WHEELBASE / 2 - 0.70, -WHEELBASE / 2 - 0.66, y0, y1, 0.30, 1.10, m["M_Chassis"])
    box("RearBumper", REAR_X - 0.05, REAR_X + 0.10, -1.00, 1.00, 0.60, 0.80, m["M_Chassis"])
    for side in (1, -1):
        box(f"TailLight_{'L' if side > 0 else 'R'}", REAR_X - 0.07, REAR_X - 0.04, side * 0.70, side * 0.95,
            0.65, 0.75, m["M_Light"])


def build_steering_wheel(m):
    """Volante: aro, 3 rayos (3, 9 y 6 en punto), marca clara a las 12 y "logo" central con una
    barra descentrada (para que se note el giro). Se arma acostado (eje Z) y después se inclina
    y se ubica frente al asiento. Todo va al hueso "steering_wheel"."""
    g = "steering_wheel"
    parts = []
    bpy.ops.mesh.primitive_torus_add(major_radius=STEERING_WHEEL_RADIUS, minor_radius=0.02,
                                     major_segments=48, minor_segments=12, location=(0.0, 0.0, 0.0))
    parts.append(finish_part(bpy.context.active_object, "SW_Rim", m["M_Chassis"], g, smooth=True))
    parts.append(cylinder("SW_Hub", (0.0, 0.0, 0.0), 0.055, 0.06, "Z", m["M_Rim"], g))
    r = STEERING_WHEEL_RADIUS
    spokes = ((0.0, r * 0.6, 0.035, r * 0.8), (0.0, -r * 0.6, 0.035, r * 0.8), (-r * 0.6, 0.0, r * 0.8, 0.035))
    for i, (x, y, sx, sy) in enumerate(spokes):
        parts.append(box(f"SW_Spoke{i}", x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, -0.0075, 0.0075, m["M_Chassis"], g))
    # Local +X = "arriba" del volante (las 12) una vez inclinado hacia el conductor.
    parts.append(box("SW_TopMark", r - 0.025, r + 0.025, -0.025, 0.025, -0.025, 0.025, m["M_Light"], g))
    parts.append(cylinder("SW_Logo", (0.0, 0.0, 0.035), 0.04, 0.012, "Z", m["M_Light"], g))
    parts.append(box("SW_LogoBar", 0.0, 0.035, -0.008, 0.008, 0.041, 0.046, m["M_Chassis"], g))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    wheel = bpy.context.active_object
    wheel.name = "SteeringWheel"
    # Rotar en Y lleva el eje Z hacia atrás (-X): el volante "mira" al conductor.
    wheel.rotation_euler = (0.0, math.radians(-STEERING_COLUMN_TILT), 0.0)
    wheel.location = STEERING_WHEEL_CENTER
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    wheel.select_set(False)


def build_truck_armature():
    """root + ruedas + cabina (cuelga de root) + volante (cuelga de la cabina)."""
    bones = [(name, (x, y, R), "root") for name, (x, y) in WHEELS.items()]
    bones.append(("cab", CAB_PIVOT, "root"))
    bones.append(("steering_wheel", STEERING_WHEEL_CENTER, "cab"))
    return build_armature(bones)


def main():
    renders = parse_args()
    project = os.getcwd()  # blender.sh ejecuta desde la raíz del proyecto
    fbx_path = os.path.join(project, "SourceArt", "Vehicles", "Trucks", "Mule", "SKM_TruckMule.fbx")

    clear_scene()
    mats = make_materials(MATERIALS)
    build_body(mats)
    for name, (x, y) in WHEELS.items():
        wheel(name, x, y, mats, dual=name.startswith("wheel_r"))
    build_steering_wheel(mats)
    arm_obj = build_truck_armature()
    mesh = join_and_skin(arm_obj, "SKM_TruckMule")
    report(mesh, arm_obj)
    if renders:  # los renders se hacen en metros, antes de pasar a centímetros
        render_previews(renders, target=(0.3, 0.0, 1.6), person_location=(FRONT_X - 0.6, CAB_WIDTH / 2 + 0.6),
                        views={"01_tres_cuartos_conductor": (10.0, 9.0, 4.0), "02_lateral_conductor": (0.3, 14.0, 1.8),
                               "03_frente": (14.0, 0.0, 2.0), "04_atras_acompanante": (-10.0, -8.0, 3.5)})
        print(f"MULE: renders en {renders}")
    convert_to_centimeters(arm_obj, mesh)
    bone = arm_obj.data.bones["wheel_fl"].head_local
    print(f"MULE: en cm, hueso wheel_fl en ({bone.x:.1f}, {bone.y:.1f}, {bone.z:.1f})")
    export_fbx(fbx_path, arm_obj, mesh)
    print(f"MULE: exportado {fbx_path}")
    print("MULE_DONE")


main()
