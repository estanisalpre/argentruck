"""Genera la "mula" del semirremolque: semi de 3 ejes con medidas típicas, para Chaos Vehicles.

Qué produce:
  - SourceArt/Vehicles/Trailers/Mule/SKM_TrailerMule.fbx: malla esquelética con hueso "root"
    y un hueso por rueda: wheel_1l / wheel_1r (eje 1, el de adelante), wheel_2l/r, wheel_3l/r.
  - Opcional (--renders <carpeta>): imágenes de control con una persona de 1,75 m.

Convenciones (mule_common.py / D-015): metros, X adelante, +Y izquierda, Z arriba.
Origen = piso, JUSTO DEBAJO DEL PERNO REY (así enganchar es llevar ese punto a la quinta rueda).

Medidas típicas de un semirremolque furgón/sider de 3 ejes (no de una marca ni normativas):
largo 13,5 m, ancho 2,5 m, alto 4,1 m, perno rey a 1 m del frente y a 1,20 m de altura (la
misma de la quinta rueda de la mula del tractor), tridem con 1,31 m entre ejes.

Ejecutar con:
  Tools/Scripts/blender.sh Tools/Blender/make_trailer_mule.py [--renders <carpeta>]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import (box, build_armature, clear_scene, convert_to_centimeters, cylinder,  # noqa: E402
                         export_fbx, join_and_skin, make_materials, parse_args, render_previews,
                         report, wheel)

# ---------------------------------------------------------------------------------------
# Parámetros (metros). Cambiar acá y regenerar.
# ---------------------------------------------------------------------------------------
LENGTH = 13.5
WIDTH = 2.50
TOTAL_HEIGHT = 4.10
KINGPIN_SETBACK = 1.00       # del frente del semi al perno rey
KINGPIN_HEIGHT = 1.20        # apoyo sobre la quinta rueda (= FIFTH_WHEEL_HEIGHT del tractor)
FLOOR_THICKNESS = 0.20
AXLE_SPACING = 1.31
LAST_AXLE_TO_REAR = 1.60     # voladizo trasero
TIRE_DIAMETER = 1.0435       # 295/80 R22.5 (igual que el tractor)
TIRE_WIDTH = 0.295
RIM_RADIUS = 0.286
TRACK = 1.82                 # centro a centro del par de duales
DUAL_SPACING = 0.34
LEG_X = -2.20                # patas de apoyo: detrás del tractor enganchado
LEG_Y = 0.90
# Patas: con el semi nivelado a la altura de enganche, el pie queda 10 cm BAJO el piso. Así, suelto
# y apoyado en ellas, el perno rey descansa ~10 cm por encima de la quinta rueda y el tractor
# puede meterse debajo. Enganchado, las patas se recogen (hueso "legs", sube 35 cm).
LEG_FOOT_CLEARANCE = -0.15   # medido: suelto, el perno rey queda ~3 cm sobre la quinta rueda

FRONT_X = KINGPIN_SETBACK
REAR_X = KINGPIN_SETBACK - LENGTH
R = TIRE_DIAMETER / 2
FLOOR_BOTTOM = KINGPIN_HEIGHT
FLOOR_TOP = KINGPIN_HEIGHT + FLOOR_THICKNESS
LAST_AXLE_X = REAR_X + LAST_AXLE_TO_REAR
AXLES_X = [LAST_AXLE_X + 2 * AXLE_SPACING, LAST_AXLE_X + AXLE_SPACING, LAST_AXLE_X]  # 1 = adelante

WHEELS = {}
for i, ax in enumerate(AXLES_X, start=1):
    WHEELS[f"wheel_{i}l"] = (ax, TRACK / 2)
    WHEELS[f"wheel_{i}r"] = (ax, -TRACK / 2)

MATERIALS = {
    "M_Body": (0.75, 0.76, 0.78, 1.0),     # caja gris claro (distinta del tractor)
    "M_Chassis": (0.08, 0.08, 0.08, 1.0),
    "M_Tire": (0.02, 0.02, 0.02, 1.0),
    "M_Rim": (0.60, 0.60, 0.62, 1.0),
    "M_Light": (0.85, 0.15, 0.10, 1.0),    # luces traseras rojas
}


def build_body(m):
    half_w = WIDTH / 2
    # Piso (plataforma) y caja de carga hasta la altura total.
    box("Floor", REAR_X, FRONT_X, -half_w, half_w, FLOOR_BOTTOM, FLOOR_TOP, m["M_Chassis"])
    box("CargoBox", REAR_X, FRONT_X, -half_w, half_w, FLOOR_TOP, TOTAL_HEIGHT, m["M_Body"], bevel=0.04)
    # Largueros: desde detrás de las patas hasta atrás (adelante queda liso para la quinta rueda).
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        box(f"Beam_{s}", REAR_X + 0.2, LEG_X - 0.3, side * 0.35, side * 0.55, FLOOR_BOTTOM - 0.35, FLOOR_BOTTOM,
            m["M_Chassis"])
    # Perno rey: cilindro chico bajo el piso, en el origen.
    cylinder("Kingpin", (0.0, 0.0, FLOOR_BOTTOM - 0.04), 0.045, 0.08, "Z", m["M_Rim"], verts=16)
    # Patas de apoyo (fijas por ahora): poste + pie.
    foot_z = LEG_FOOT_CLEARANCE
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        box(f"Leg_{s}", LEG_X - 0.08, LEG_X + 0.08, side * (LEG_Y - 0.08), side * (LEG_Y + 0.08), foot_z + 0.05,
            FLOOR_BOTTOM, m["M_Rim"], "legs")
        box(f"LegFoot_{s}", LEG_X - 0.18, LEG_X + 0.18, side * (LEG_Y - 0.15), side * (LEG_Y + 0.15), foot_z,
            foot_z + 0.05, m["M_Chassis"], "legs")
    # Guardabarros sobre el tridem, paragolpes antiempotramiento y luces traseras.
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        y0, y1 = side * (TRACK / 2 - 0.40), side * (TRACK / 2 + 0.40)
        box(f"Mudguard_{s}", AXLES_X[2] - 0.65, AXLES_X[0] + 0.65, y0, y1, 1.08, 1.12, m["M_Chassis"])
        box(f"TailLight_{s}", REAR_X - 0.04, REAR_X - 0.01, side * 0.95, side * 1.15, 0.85, 0.97, m["M_Light"])
    box("UnderrideBar", REAR_X + 0.05, REAR_X + 0.20, -1.10, 1.10, 0.45, 0.60, m["M_Chassis"])
    box("UnderrideMount", REAR_X + 0.05, REAR_X + 0.20, -0.45, 0.45, 0.60, FLOOR_BOTTOM, m["M_Chassis"])


def main():
    renders = parse_args()
    fbx_path = os.path.join(os.getcwd(), "SourceArt", "Vehicles", "Trailers", "Mule", "SKM_TrailerMule.fbx")

    clear_scene()
    mats = make_materials(MATERIALS)
    build_body(mats)
    for name, (x, y) in WHEELS.items():
        wheel(name, x, y, R, TIRE_WIDTH, RIM_RADIUS, mats, dual=True, dual_spacing=DUAL_SPACING)
    bones = [(name, (x, y, R), "root") for name, (x, y) in WHEELS.items()]
    bones.append(("legs", (LEG_X, 0.0, FLOOR_BOTTOM), "root"))  # patas: se recogen al enganchar
    arm_obj = build_armature(bones)
    mesh = join_and_skin(arm_obj, "SKM_TrailerMule")
    report(mesh, arm_obj)
    if renders:
        mid = (FRONT_X + REAR_X) / 2
        render_previews(renders, target=(mid, 0.0, 1.8), person_location=(LEG_X, WIDTH / 2 + 0.6), ground_size=60.0,
                        views={"01_tres_cuartos_frente": (8.0, 12.0, 5.0), "02_lateral": (mid, 22.0, 2.0),
                               "03_atras": (REAR_X - 12.0, -6.0, 3.0)})
        print(f"MULE: renders en {renders}")
    convert_to_centimeters(arm_obj, mesh)
    export_fbx(fbx_path, arm_obj, mesh)
    print(f"MULE: exportado {fbx_path}")
    print("MULE_DONE")


main()
