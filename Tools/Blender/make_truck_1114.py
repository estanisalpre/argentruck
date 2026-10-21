"""make_truck_1114.py
El camión del juego (D-057): un "1114 trompudo" (camión rígido 4x2 de los 70/80, el clásico de las
rutas argentinas) con caja cerealera de madera, armado por código igual que las mulas. SIN marcas:
la parrilla lleva un emblema propio (aro con una barra), no la estrella.

Medidas de la ficha técnica del L/LS 1114/48 (blog Camión Argentino, ver D-057): 4,83 m entre
ejes, 7,5 m de largo, 2,30 m de ancho, 2,51 m de alto de cabina, trocha 1,92 m adelante y
1,746 m atrás, cubiertas 9.00-20 (1,02 m de diámetro), chasis a 0,84 m. La forma y los colores,
de la foto del usuario (Saved/Previews/screenshots/trucks/): cabina azul, parrilla cromada,
faros redondos en los guardabarros, caja cerealera crema de tablas verticales. El interior, de la
foto del interior: tablero oscuro con relojes redondos, consola con perillas, volante grande de
3 rayos, palanca larga y asientos tapizados "a cuadritos" de colores.

Qué produce:
  - SourceArt/Vehicles/Trucks/T1114/SKM_Truck1114.fbx: malla esquelética. Huesos: root, wheel_fl,
    wheel_fr, wheel_rl, wheel_rr, cab (cabina sobre tacos de goma) y steering_wheel (cuelga de cab).
    Mismos nombres que la mula: el código del camión no cambia.
  - SourceArt/Vehicles/Lights/SM_LampRound.fbx: vidrio redondo para los faros (lo usan las luces).
  - SourceArt/Vehicles/Trucks/T1114/Truck1114_points.json: medidas y puntos ya pasados a Unreal
    (cm, izquierda = -Y): huesos, enganche, asiento, puerta, luces... Los scripts de Unreal los leen
    de acá (una sola fuente de verdad).
  - Opcional (--renders <carpeta>): imágenes de control.

La cabina es HUECA (paneles con espesor, no un bloque): desde el asiento se ve el interior.

Ejecutar con: Tools/Scripts/blender.sh Tools/Blender/make_truck_1114.py [--renders <carpeta>]
Convenciones (mule_common.py / D-015): metros, X adelante, +Y IZQUIERDA (lado del chofer), Z arriba,
origen en el piso, a mitad de camino entre los dos ejes.
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import (box, build_armature, clear_scene, convert_to_centimeters, cylinder,  # noqa: E402
                         export_fbx, finish_part, join_and_skin, make_materials, parse_args,
                         render_previews, report, wheel)
from vehicle_shapes import (beam, loft, patterned_panel, prism_xz, quad_slab, rounded_section,  # noqa: E402
                            torus)

# ---------------------------------------------------------------------------------------------
# Medidas (metros). Cambiar acá y regenerar.
# ---------------------------------------------------------------------------------------------
WHEELBASE = 4.83
XF, XR = WHEELBASE / 2, -WHEELBASE / 2     # ejes delantero y trasero
TIRE_DIAMETER = 1.018                      # 9.00-20
R = TIRE_DIAMETER / 2
TIRE_WIDTH = 0.26
RIM_RADIUS = 0.28
FRONT_TRACK = 1.92
REAR_TRACK = 1.746
DUAL_SPACING = 0.30
FRAME_TOP = 0.84                           # altura del chasis (ficha: 839 mm)
RAIL_Y0, RAIL_Y1 = 0.34, 0.43              # largueros (cara interior / exterior)
NOSE_X = 3.585                             # frente de la trompa (atrás de la parrilla)
BUMPER_X = 3.78                            # frente del paragolpes (largo total 7,5 m)
REAR_X = -3.25                             # fin del chasis y de la caja

# Cabina (hueso "cab"): atrás en x = 1,62; parabrisas de 2,80 (abajo) a 2,70 (arriba).
CAB_BACK = 1.62
CAB_COWL = 2.80
CAB_W = 1.05                               # media cabina (ancho 2,10 m; con guardabarros 2,30)
CAB_FLOOR = 1.00
BELT = 1.88                                # línea de las ventanillas
ROOF = 2.51
WS_TOP_X, WS_TOP_Z = 2.70, 2.37            # arriba del parabrisas
CAB_PIVOT = (2.20, 0.0, CAB_FLOOR)

# Caja cerealera.
BOX_FRONT, BOX_BACK = 1.48, REAR_X
BOX_W = 1.20                               # media caja (2,40 m)
BOX_FLOOR = 1.20                           # abajo del piso (las ruedas pasan por debajo)
BOX_TOP = 2.80

# Interior.
SEAT_Y_DRIVER = 0.53
STEERING_WHEEL_CENTER = (2.40, SEAT_Y_DRIVER, 1.93)
STEERING_WHEEL_RADIUS = 0.24               # volante grande, sin dirección asistida
STEERING_COLUMN_TILT = 35.0                # grados del eje respecto de la vertical

# Enganche del acoplado: perno en el travesaño de atrás.
HITCH = (REAR_X - 0.12, 0.0, 0.70)

WHEELS = {
    "wheel_fl": (XF, FRONT_TRACK / 2), "wheel_fr": (XF, -FRONT_TRACK / 2),
    "wheel_rl": (XR, REAR_TRACK / 2), "wheel_rr": (XR, -REAR_TRACK / 2),
}

# Colores (lineales, como los usa el Principled BSDF). Ejemplo: M_Body = azul gastado de la foto.
MATERIALS = {
    "M_Body": (0.028, 0.115, 0.33, 1.0),
    "M_Chrome": (0.62, 0.62, 0.64, 1.0),
    "M_Bumper": (0.18, 0.19, 0.21, 1.0),
    "M_Chassis": (0.02, 0.02, 0.02, 1.0),
    "M_Tire": (0.015, 0.015, 0.015, 1.0),
    "M_Rim": (0.035, 0.04, 0.055, 1.0),
    "M_Glass": (0.05, 0.07, 0.10, 1.0),
    "M_Light": (0.85, 0.85, 0.78, 1.0),
    "M_LightAmber": (0.9, 0.35, 0.02, 1.0),
    "M_EmblemBlue": (0.01, 0.03, 0.15, 1.0),
    "M_BoxCream": (0.72, 0.62, 0.36, 1.0),
    "M_BoxFrame": (0.50, 0.42, 0.22, 1.0),
    "M_BoxDark": (0.20, 0.15, 0.08, 1.0),
    "M_Dash": (0.025, 0.025, 0.028, 1.0),
    "M_Panel": (0.10, 0.10, 0.11, 1.0),
    "M_Headliner": (0.40, 0.40, 0.38, 1.0),
    "M_Floor": (0.03, 0.03, 0.03, 1.0),
    "M_Gauge": (0.006, 0.006, 0.008, 1.0),
    "M_Knob": (0.55, 0.02, 0.02, 1.0),
    "M_SeatA": (0.12, 0.03, 0.25, 1.0),   # violeta
    "M_SeatB": (0.02, 0.25, 0.25, 1.0),   # verde agua
    "M_SeatC": (0.45, 0.05, 0.18, 1.0),   # fucsia
    "M_SeatD": (0.02, 0.04, 0.15, 1.0),   # azul noche
}


def mirror_sides():
    """+1 = izquierda (chofer, +Y en Blender), -1 = derecha."""
    return (1, -1)


# ---------------------------------------------------------------------------------------------
# Trompa, parrilla, guardabarros y paragolpes (hueso root: van sobre el chasis)
# ---------------------------------------------------------------------------------------------
def build_front(m):
    # Trompa: cortes redondeados de adelante (más angosta y baja: punta redondeada) hacia atrás.
    hood = [(3.585, 0.54, 1.70), (3.575, 0.58, 1.75), (3.56, 0.61, 1.78), (3.53, 0.62, 1.80), (3.40, 0.62, 1.81),
            (3.20, 0.62, 1.83), (3.00, 0.63, 1.85), (2.80, 0.64, 1.86)]
    loft("Hood", [rounded_section(x, w, 1.00, top, 0.16) for x, w, top in hood], m["M_Body"], smooth=True)

    # Parrilla: marco cromado, fondo negro, 9 barras horizontales y emblema propio (aro con barra).
    loft("GrilleFrame", [rounded_section(x, 0.52, 0.99, 1.72, 0.12) for x in (3.58, 3.625)], m["M_Chrome"], smooth=True)
    box("GrilleBack", 3.625, 3.632, -0.46, 0.46, 1.05, 1.66, m["M_Chassis"])
    for i in range(9):
        z = 1.09 + i * 0.065
        box(f"GrilleBar{i}", 3.632, 3.650, -0.46, 0.46, z, z + 0.022, m["M_Chrome"], bevel=0.004)
    torus("EmblemRing", (3.665, 0.0, 1.46), 0.085, 0.012, "X", m["M_Chrome"])
    cylinder("EmblemDisc", (3.658, 0.0, 1.46), 0.078, 0.012, "X", m["M_EmblemBlue"], verts=32)
    box("EmblemBar", 3.664, 3.672, -0.06, 0.06, 1.452, 1.468, m["M_Chrome"])

    # Guardabarros redondeados ("trompudo"): cortes a lo largo de X; abajo siguen el arco de la rueda.
    arch_r, arch_z = 0.62, 0.53
    profile = [(3.620, 0.66, 1.10, 1.22, 0.84), (3.600, 0.62, 1.13, 1.28, 0.82), (3.570, 0.60, 1.15, 1.31, 0.80),
               (3.50, 0.60, 1.15, 1.32, 0.80), (3.40, 0.60, 1.15, 1.33, 0.80), (3.25, 0.60, 1.15, 1.335, 0.80),
               (3.10, 0.60, 1.15, 1.34, 0.80)]
    x = 3.00
    while x > 1.98:
        profile.append((x, 0.60, 1.15, 1.34 if x > 2.15 else 1.34 - (2.15 - x) * 1.0, 0.80))
        x -= 0.06
    profile += [(1.95, 0.60, 1.15, 1.10, 0.80), (1.90, 0.60, 1.15, 0.98, 0.80), (1.86, 0.60, 1.15, 0.92, 0.80)]
    for side in mirror_sides():
        secs = []
        for x, y_in, y_out, top, bottom in profile:
            dx = x - XF
            if abs(dx) < arch_r:
                bottom = max(bottom, arch_z + math.sqrt(arch_r ** 2 - dx ** 2))
            bottom = min(bottom, top - 0.06)
            half = (y_out - y_in) / 2
            secs.append(rounded_section(x, half, bottom, top, 0.13, 0.0, 6, side * (y_in + half)))
        loft(f"Fender_{'L' if side > 0 else 'R'}", secs, m["M_Body"], smooth=True)
        s = "L" if side > 0 else "R"
        # Faro redondo en el frente del guardabarros: aro cromado + vidrio (las luces del juego
        # ponen el brillo encima, ver setup_truck_1114_lights) y el guiño ámbar debajo.
        y = side * 0.87
        torus(f"HeadlightRing_{s}", (3.628, y, 1.13), 0.098, 0.016, "X", m["M_Chrome"])
        cylinder(f"HeadlightLens_{s}", (3.618, y, 1.13), 0.09, 0.02, "X", m["M_Light"], verts=32)
        cylinder(f"Indicator_{s}", (3.615, side * 0.87, 0.93), 0.045, 0.02, "X", m["M_LightAmber"], verts=20)

    # Faldón bajo la parrilla y paragolpes (gris, con bisel).
    box("Apron", 3.54, 3.60, -0.60, 0.60, 0.80, 1.00, m["M_Chassis"])
    box("Bumper", 3.64, BUMPER_X, -1.12, 1.12, 0.56, 0.78, m["M_Bumper"], bevel=0.02)
    for side in mirror_sides():
        box(f"BumperBracket_{'L' if side > 0 else 'R'}", 3.45, 3.65, side * 0.36, side * 0.46, 0.60, 0.74, m["M_Chassis"])
        box(f"TowHook_{'L' if side > 0 else 'R'}", 3.70, 3.84, side * 0.55, side * 0.62, 0.48, 0.56, m["M_Chassis"])


# ---------------------------------------------------------------------------------------------
# Cabina (hueso cab): paneles con espesor, hueca por dentro
# ---------------------------------------------------------------------------------------------
def build_cab(m):
    g = "cab"
    t = 0.04   # espesor de chapa
    box("CabFloor", CAB_BACK + 0.04, CAB_COWL - 0.02, -CAB_W + t, CAB_W - t, CAB_FLOOR, CAB_FLOOR + 0.05, m["M_Floor"], g)
    box("EngineTunnel", 2.25, CAB_COWL - 0.02, -0.28, 0.28, CAB_FLOOR + 0.05, 1.40, m["M_Panel"], g, bevel=0.03)
    for side in mirror_sides():
        s = "L" if side > 0 else "R"
        # Joroba del guardabarros adentro (al costado de los pies).
        box(f"WheelHump_{s}", 2.15, CAB_COWL - 0.02, side * 0.72, side * (CAB_W - t), CAB_FLOOR + 0.05, 1.38, m["M_Panel"], g, bevel=0.03)
        # Puerta: atrás llega abajo (detrás de la rueda); adelante, arriba del guardabarros.
        y0, y1 = side * (CAB_W - t), side * CAB_W
        box(f"DoorRear_{s}", CAB_BACK, 2.06, min(y0, y1), max(y0, y1), CAB_FLOOR, BELT, m["M_Body"], g)
        box(f"DoorFront_{s}", 2.06, CAB_COWL, min(y0, y1), max(y0, y1), 1.36, BELT, m["M_Body"], g)
        box(f"DoorTrim_{s}", CAB_BACK + 0.06, CAB_COWL - 0.04, min(side * (CAB_W - t - 0.02), side * (CAB_W - t)),
            max(side * (CAB_W - t - 0.02), side * (CAB_W - t)), 1.40, BELT - 0.04, m["M_Panel"], g)
        # Juntas de la puerta y manija.
        for x in (1.70, CAB_COWL - 0.03):
            box(f"DoorSeam_{s}{x:.2f}", x - 0.006, x + 0.006, side * CAB_W, side * (CAB_W + 0.004), CAB_FLOOR + 0.02, BELT, m["M_Chassis"], g)
        box(f"DoorHandle_{s}", 1.74, 1.86, side * CAB_W, side * (CAB_W + 0.025), 1.76, 1.79, m["M_Chrome"], g)
        # Ventanilla: parante de atrás, riel de arriba, parante del parabrisas y ventilete.
        box(f"BPillar_{s}", CAB_BACK, 1.70, min(y0, y1), max(y0, y1), BELT, ROOF - 0.09, m["M_Body"], g)
        box(f"WindowTop_{s}", CAB_BACK, WS_TOP_X, min(y0, y1), max(y0, y1), WS_TOP_Z, ROOF - 0.09, m["M_Body"], g)
        beam(f"APillar_{s}", (CAB_COWL, side * (CAB_W - 0.02), BELT), (WS_TOP_X, side * (CAB_W - 0.02), WS_TOP_Z + 0.04),
             0.05, 0.07, m["M_Body"], g, up=(1.0, 0.0, 0.0))
        box(f"VentBar_{s}", 2.515, 2.530, min(y0, y1), max(y0, y1), BELT, WS_TOP_Z, m["M_Chrome"], g)
        prism_xz(f"SideGlass_{s}", [(1.70, BELT), (CAB_COWL - 0.01, BELT), (WS_TOP_X + 0.005, WS_TOP_Z), (1.70, WS_TOP_Z)],
                 side * (CAB_W - 0.03), side * (CAB_W - 0.02), m["M_Glass"], g)
        # Espejo grande sobre brazo cromado.
        beam(f"MirrorArm_{s}", (2.72, side * CAB_W, 1.98), (2.72, side * (CAB_W + 0.24), 2.02), 0.025, 0.025, m["M_Chrome"], g)
        box(f"Mirror_{s}", 2.68, 2.72, side * (CAB_W + 0.18), side * (CAB_W + 0.32), 1.84, 2.20, m["M_Chassis"], g, bevel=0.01)

    # Pared de atrás con luneta.
    for name, y0, y1, z0, z1 in (("BackLow", -CAB_W, CAB_W, CAB_FLOOR, 1.98), ("BackTop", -CAB_W, CAB_W, 2.28, ROOF - 0.09),
                                 ("BackL", 0.45, CAB_W, 1.98, 2.28), ("BackR", -CAB_W, -0.45, 1.98, 2.28)):
        box(name, CAB_BACK, CAB_BACK + t, y0, y1, z0, z1, m["M_Body"], g)
    box("RearWindow", CAB_BACK + 0.015, CAB_BACK + 0.025, -0.45, 0.45, 1.98, 2.28, m["M_Glass"], g)
    box("BackTrim", CAB_BACK + t, CAB_BACK + t + 0.02, -CAB_W + 0.06, CAB_W - 0.06, 1.40, 1.96, m["M_Panel"], g)

    # Frente: torpedo bajo el parabrisas, parabrisas en dos paños con parante al medio, dintel.
    box("Cowl", CAB_COWL - 0.03, CAB_COWL + 0.04, -CAB_W, CAB_W, 1.60, BELT, m["M_Body"], g)
    for side in mirror_sides():
        quad_slab(f"Windshield_{'L' if side > 0 else 'R'}",
                  [(CAB_COWL, side * 0.02, BELT + 0.01), (CAB_COWL, side * (CAB_W - 0.05), BELT + 0.01),
                   (WS_TOP_X, side * (CAB_W - 0.05), WS_TOP_Z), (WS_TOP_X, side * 0.02, WS_TOP_Z)], 0.008, m["M_Glass"], g)
    beam("WindshieldDivider", (CAB_COWL + 0.005, 0.0, BELT), (WS_TOP_X + 0.005, 0.0, WS_TOP_Z), 0.035, 0.025, m["M_Chassis"], g,
         up=(1.0, 0.0, 0.0))
    beam("WindshieldRubberLow", (CAB_COWL + 0.005, -CAB_W + 0.04, BELT + 0.005), (CAB_COWL + 0.005, CAB_W - 0.04, BELT + 0.005),
         0.02, 0.025, m["M_Chassis"], g)
    box("Header", WS_TOP_X - 0.08, WS_TOP_X + 0.02, -CAB_W, CAB_W, WS_TOP_Z, ROOF - 0.08, m["M_Body"], g)

    # Techo levemente abombado (bordes redondeados) y forro interior.
    roof = [(CAB_BACK, 0.10, ROOF - 0.03), (CAB_BACK + 0.04, 0.11, ROOF), (WS_TOP_X - 0.04, 0.11, ROOF),
            (WS_TOP_X + 0.02, 0.10, ROOF - 0.03)]
    loft("Roof", [rounded_section(x, CAB_W, ROOF - 0.10, top, r) for x, r, top in roof], m["M_Body"], g, smooth=True)
    box("Headliner", CAB_BACK + 0.05, WS_TOP_X - 0.06, -CAB_W + 0.05, CAB_W - 0.05, ROOF - 0.125, ROOF - 0.105, m["M_Headliner"], g)
    for side in mirror_sides():
        box(f"SunVisor_{'L' if side > 0 else 'R'}", WS_TOP_X - 0.10, WS_TOP_X - 0.05, side * 0.18, side * 0.82,
            WS_TOP_Z - 0.10, WS_TOP_Z - 0.05, m["M_Headliner"], g)
    box("InnerMirror", WS_TOP_X - 0.10, WS_TOP_X - 0.07, -0.12, 0.12, WS_TOP_Z - 0.12, WS_TOP_Z - 0.06, m["M_Chassis"], g)
    # Escalones (detrás de la rueda delantera, sobre el chasis: van en root).
    for side in mirror_sides():
        s = "L" if side > 0 else "R"
        box(f"Step_{s}", 1.66, 1.88, side * 0.92, side * 1.10, 0.55, 0.58, m["M_Chassis"])
        box(f"StepBracket_{s}", 1.74, 1.80, side * RAIL_Y1, side * 0.95, 0.55, 0.62, m["M_Chassis"])


def build_dashboard(m):
    g = "cab"
    W = CAB_W - 0.05
    box("DashMain", 2.60, CAB_COWL - 0.02, -W, W, 1.50, 1.82, m["M_Dash"], g)
    box("DashTop", 2.54, CAB_COWL - 0.02, -W, W, 1.80, 1.86, m["M_Dash"], g, bevel=0.02)
    box("Firewall", 2.72, CAB_COWL - 0.02, -W, W, CAB_FLOOR + 0.05, 1.50, m["M_Panel"], g)
    # Relojes frente al chofer (3 redondos, como la foto), con aro cromado y aguja clara.
    y0 = SEAT_Y_DRIVER
    box("Cluster", 2.52, 2.60, y0 - 0.30, y0 + 0.30, 1.60, 1.84, m["M_Dash"], g, bevel=0.015)
    for i, dy in enumerate((-0.19, 0.0, 0.19)):
        c = (2.515, y0 + dy, 1.73)
        cylinder(f"Gauge{i}", c, 0.07, 0.012, "X", m["M_Gauge"], g, verts=32)
        torus(f"GaugeRing{i}", (2.512, y0 + dy, 1.73), 0.072, 0.007, "X", m["M_Chrome"], g)
        beam(f"Needle{i}", (2.507, y0 + dy, 1.73), (2.507, y0 + dy + 0.035, 1.765), 0.006, 0.004, m["M_Light"], g,
             up=(1.0, 0.0, 0.0))
    for i, (dy, mat) in enumerate(((-0.27, "M_Knob"), (-0.24, "M_LightAmber"))):
        box(f"Warning{i}", 2.514, 2.52, y0 + dy - 0.012, y0 + dy + 0.012, 1.79, 1.815, m[mat], g)
    # Consola central con perillas (rojas y blancas) y rejillas de aire; guantera a la derecha.
    box("Console", 2.575, 2.60, -0.36, 0.18, 1.60, 1.82, m["M_Panel"], g, bevel=0.01)
    for i, dy in enumerate((-0.28, -0.18, -0.08, 0.02)):
        cylinder(f"Knob{i}", (2.565, dy, 1.77), 0.022, 0.03, "X", m["M_Knob"] if i in (0, 2) else m["M_Light"], g, verts=16)
    for i, z in enumerate((1.64, 1.69)):
        box(f"Vent{i}", 2.570, 2.576, -0.32, -0.02, z, z + 0.03, m["M_Chassis"], g)
    box("Glovebox", 2.585, 2.60, -0.90, -0.45, 1.60, 1.76, m["M_Panel"], g, bevel=0.01)
    box("GloveHandle", 2.578, 2.586, -0.70, -0.62, 1.73, 1.745, m["M_Chrome"], g)
    # Columna de dirección (fija; el volante gira en su hueso).
    tilt = math.radians(STEERING_COLUMN_TILT)
    c = STEERING_WHEEL_CENTER
    axis = (math.sin(tilt), 0.0, math.cos(tilt))  # hacia el tablero y abajo (al revés del conductor)
    beam("SteeringColumn", (c[0] + axis[0] * 0.05, c[1], c[2] - axis[2] * 0.05),
         (c[0] + axis[0] * 0.45, c[1], c[2] - axis[2] * 0.45), 0.06, 0.06, m["M_Dash"], g)
    # Pedales, palanca de cambios larga (con fuelle) y freno de mano.
    for i, dy in enumerate((0.16, 0.0, -0.16)):
        box(f"Pedal{i}", 2.60, 2.64, y0 + dy - 0.04, y0 + dy + 0.04, CAB_FLOOR + 0.10, CAB_FLOOR + 0.22, m["M_Chassis"], g)
        beam(f"PedalArm{i}", (2.62, y0 + dy, CAB_FLOOR + 0.20), (2.70, y0 + dy, 1.45), 0.02, 0.02, m["M_Chassis"], g)
    cylinder("GearBoot", (2.40, 0.10, 1.42), 0.06, 0.06, "Z", m["M_Floor"], g, verts=16)
    beam("GearLever", (2.40, 0.10, 1.42), (2.24, 0.14, 1.88), 0.022, 0.022, m["M_Chrome"], g)
    cylinder("GearKnob", (2.235, 0.14, 1.90), 0.035, 0.06, "Z", m["M_Dash"], g, verts=16)
    beam("Handbrake", (2.10, 0.22, 1.40), (2.04, 0.22, 1.62), 0.03, 0.02, m["M_Dash"], g)


def build_seats(m):
    """Asiento del chofer y banqueta del acompañante, con tapizado de cuadritos de 4 colores."""
    g = "cab"
    fabric = [m["M_SeatA"], m["M_SeatB"], m["M_SeatC"], m["M_SeatD"]]
    seats = (("Driver", SEAT_Y_DRIVER - 0.25, SEAT_Y_DRIVER + 0.25, 11), ("Bench", -0.95, -0.10, 12))
    for name, y0, y1, seed in seats:
        box(f"SeatBase_{name}", 1.84, 2.22, y0 + 0.03, y1 - 0.03, CAB_FLOOR + 0.05, 1.38, m["M_Panel"], g)
        patterned_panel(f"SeatCushion_{name}", 1.80, 2.25, y0, y1, 1.38, 1.50, fabric, g, cells=(9, 10), seed=seed, face="top")
        patterned_panel(f"SeatBack_{name}", 1.70, 1.80, y0, y1, 1.50, 2.18, fabric, g, cells=(10, 12), seed=seed + 7, face="front")


def build_steering_wheel(m):
    """Volante de 48 cm, 3 rayos (dos casi horizontales y uno abajo, como la foto) y centro liso.
    Se arma acostado (eje Z) y después se inclina hacia el chofer. Todo en el hueso steering_wheel.
    Local +X = "arriba" del volante (las 12)."""
    g = "steering_wheel"
    parts = []
    bpy.ops.mesh.primitive_torus_add(major_radius=STEERING_WHEEL_RADIUS, minor_radius=0.017, major_segments=56,
                                     minor_segments=12, location=(0.0, 0.0, 0.0))
    parts.append(finish_part(bpy.context.active_object, "SW_Rim", m["M_Dash"], g, smooth=True))
    parts.append(cylinder("SW_Hub", (0.0, 0.0, 0.02), 0.07, 0.05, "Z", m["M_Dash"], g))
    parts.append(cylinder("SW_Cap", (0.0, 0.0, 0.047), 0.045, 0.006, "Z", m["M_Panel"], g))
    r = STEERING_WHEEL_RADIUS
    for i, ang in enumerate((-100.0, 100.0, 180.0)):   # izquierda, derecha (un poco abajo) y abajo
        a = math.radians(ang)
        parts.append(beam(f"SW_Spoke{i}", (0.05 * math.cos(a), 0.05 * math.sin(a), 0.0),
                          ((r - 0.01) * math.cos(a), (r - 0.01) * math.sin(a), 0.0), 0.045, 0.012, m["M_Dash"], g))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    sw = bpy.context.active_object
    sw.name = "SteeringWheel"
    sw.rotation_euler = (0.0, math.radians(-STEERING_COLUMN_TILT), 0.0)
    sw.location = STEERING_WHEEL_CENTER
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    sw.select_set(False)


# ---------------------------------------------------------------------------------------------
# Chasis, ejes, tanque, enganche (root)
# ---------------------------------------------------------------------------------------------
def build_chassis(m):
    for side in mirror_sides():
        s = "L" if side > 0 else "R"
        box(f"Rail_{s}", REAR_X, 3.55, side * RAIL_Y0, side * RAIL_Y1, FRAME_TOP - 0.22, FRAME_TOP, m["M_Chassis"])
        # Elásticos (ballestas) delanteros y traseros.
        box(f"LeafFront_{s}", XF - 0.55, XF + 0.55, side * 0.36, side * 0.45, 0.55, 0.63, m["M_Chassis"])
        box(f"LeafRear_{s}", XR - 0.70, XR + 0.70, side * 0.36, side * 0.45, 0.56, 0.67, m["M_Chassis"])
    for i, x in enumerate((REAR_X + 0.06, XR - 0.75, -1.2, 0.4, 1.8, 3.40)):
        box(f"Crossmember{i}", x - 0.05, x + 0.05, -RAIL_Y0, RAIL_Y0, FRAME_TOP - 0.20, FRAME_TOP - 0.04, m["M_Chassis"])
    box("FrontAxle", XF - 0.05, XF + 0.05, -0.80, 0.80, R - 0.08, R + 0.02, m["M_Chassis"])
    cylinder("RearAxle", (XR, 0.0, R), 0.07, 1.50, "Y", m["M_Chassis"], verts=16)
    cylinder("Differential", (XR, 0.0, R), 0.20, 0.30, "Y", m["M_Chassis"], verts=24)
    box("OilPan", 2.60, 3.40, -0.30, 0.30, 0.55, FRAME_TOP - 0.10, m["M_Chassis"])
    # Tanque de gasoil (lado del chofer) con sus zunchos, batería y tanque de aire (derecha), escape.
    cylinder("FuelTank", (0.70, 0.78, 0.62), 0.24, 0.90, "X", m["M_Chrome"], verts=32)
    for x in (0.40, 1.00):
        cylinder(f"TankStrap{x}", (x, 0.78, 0.62), 0.245, 0.04, "X", m["M_Chassis"], verts=32)
    box("BatteryBox", 0.55, 1.15, -0.85, -0.45, 0.45, 0.80, m["M_Chassis"], bevel=0.01)
    cylinder("AirTank", (-0.60, -0.70, 0.62), 0.12, 0.80, "X", m["M_Chassis"], verts=20)
    cylinder("Muffler", (1.00, -0.62, 0.45), 0.12, 0.70, "X", m["M_Chrome"], verts=20)
    cylinder("ExhaustPipe", (0.20, -0.62, 0.45), 0.04, 1.00, "X", m["M_Chrome"], verts=12)
    # Travesaño de atrás con el perno de enganche (gancho) y la barra de luces.
    box("RearCrossmember", REAR_X - 0.03, REAR_X + 0.07, -0.45, 0.45, 0.60, FRAME_TOP, m["M_Chassis"])
    box("HitchJaw", HITCH[0] - 0.05, REAR_X - 0.03, -0.09, 0.09, HITCH[2] - 0.08, HITCH[2] + 0.08, m["M_Bumper"], bevel=0.01)
    cylinder("HitchPin", (HITCH[0], 0.0, HITCH[2]), 0.022, 0.24, "Z", m["M_Chrome"], verts=12)
    box("LightBar", REAR_X - 0.06, REAR_X, -1.12, 1.12, 0.72, 0.84, m["M_Chassis"])
    # Guardabarros traseros (bajo la caja) con barreros.
    for side in mirror_sides():
        s = "L" if side > 0 else "R"
        y0, y1 = side * (REAR_TRACK / 2 - 0.36), side * (REAR_TRACK / 2 + 0.36)
        box(f"RearMudguard_{s}", XR - 0.68, XR + 0.68, min(y0, y1), max(y0, y1), 1.14, 1.17, m["M_Chassis"])
        box(f"MudFlap_{s}", XR - 0.72, XR - 0.69, min(y0, y1), max(y0, y1), 0.30, 1.14, m["M_Chassis"])


# ---------------------------------------------------------------------------------------------
# Caja cerealera (root): tablas verticales crema, parantes, barandas y portones
# ---------------------------------------------------------------------------------------------
def build_cargo_box(m):
    # Bastidor sobre el chasis (largueros y travesaños de madera oscura) y piso.
    for side in mirror_sides():
        box(f"SubframeBeam_{'L' if side > 0 else 'R'}", BOX_BACK, BOX_FRONT, side * 0.34, side * 0.46, FRAME_TOP, 1.00, m["M_BoxDark"])
    x = BOX_BACK + 0.10
    i = 0
    while x < BOX_FRONT:
        box(f"BoxCrossbeam{i}", x - 0.05, x + 0.05, -BOX_W, BOX_W, 1.00, BOX_FLOOR, m["M_BoxDark"])
        x += 0.55
        i += 1
    box("BoxFloor", BOX_BACK, BOX_FRONT, -BOX_W, BOX_W, BOX_FLOOR, BOX_FLOOR + 0.08, m["M_BoxDark"])

    z0, z1 = BOX_FLOOR + 0.08, BOX_TOP
    posts = [BOX_BACK, -2.05, -0.85, 0.30, BOX_FRONT]
    for side in mirror_sides():
        s = "L" if side > 0 else "R"
        yo, yi = side * BOX_W, side * (BOX_W - 0.06)
        lo, hi = min(yo, yi), max(yo, yi)
        box(f"SideBacking_{s}", BOX_BACK, BOX_FRONT, min(side * (BOX_W - 0.06), side * (BOX_W - 0.04)),
            max(side * (BOX_W - 0.06), side * (BOX_W - 0.04)), z0, z1, m["M_BoxDark"])
        xb = BOX_BACK + 0.08
        k = 0
        while xb < BOX_FRONT - 0.06:
            box(f"Board_{s}{k}", xb - 0.055, xb + 0.055, min(side * (BOX_W - 0.04), yo), max(side * (BOX_W - 0.04), yo),
                z0 + 0.04, z1 - 0.06, m["M_BoxCream"])
            xb += 0.125
            k += 1
        for name, za, zb in (("Low", z0 - 0.04, z0 + 0.08), ("Mid", 1.98, 2.06), ("Top", z1 - 0.10, z1 + 0.02)):
            box(f"Rail{name}_{s}", BOX_BACK, BOX_FRONT, min(lo, side * (BOX_W + 0.03)), max(hi, side * (BOX_W + 0.03)),
                za, zb, m["M_BoxFrame"])
        for j, px in enumerate(posts):
            box(f"Post_{s}{j}", px - 0.05, px + 0.05, min(lo, side * (BOX_W + 0.04)), max(hi, side * (BOX_W + 0.04)),
                z0 - 0.06, z1 + 0.04, m["M_BoxFrame"])
            box(f"Hinge_{s}{j}", px - 0.08, px + 0.08, min(side * (BOX_W + 0.04), side * (BOX_W + 0.05)),
                max(side * (BOX_W + 0.04), side * (BOX_W + 0.05)), z0 + 0.10, z0 + 0.16, m["M_Chassis"])
    # Frente (pegado a la cabina, un poco más alto) y portones de atrás (dos hojas con parante al medio).
    for name, xa, xb, top in (("Front", BOX_FRONT - 0.06, BOX_FRONT, z1 + 0.15), ("Back", BOX_BACK, BOX_BACK + 0.06, z1)):
        box(f"{name}Backing", xa, xb, -BOX_W, BOX_W, z0, top, m["M_BoxDark"])
        outer = xb if name == "Front" else xa
        board_x = (outer - 0.0, outer + 0.04) if name == "Front" else (outer - 0.04, outer)
        y = -BOX_W + 0.10
        k = 0
        while y < BOX_W - 0.08:
            box(f"{name}Board{k}", board_x[0], board_x[1], y - 0.055, y + 0.055, z0 + 0.04, top - 0.06, m["M_BoxCream"])
            y += 0.125
            k += 1
        bx = (outer, outer + 0.05) if name == "Front" else (outer - 0.05, outer)
        for rname, za, zb in (("Low", z0 - 0.04, z0 + 0.08), ("Top", top - 0.10, top + 0.02)):
            box(f"{name}Rail{rname}", bx[0], bx[1], -BOX_W - 0.03, BOX_W + 0.03, za, zb, m["M_BoxFrame"])
    box("BackCenterPost", BOX_BACK - 0.06, BOX_BACK, -0.05, 0.05, z0 - 0.04, z1 + 0.02, m["M_BoxFrame"])
    for side in mirror_sides():
        box(f"BackLatch_{'L' if side > 0 else 'R'}", BOX_BACK - 0.07, BOX_BACK - 0.05, side * 0.08, side * 0.30,
            1.95, 2.00, m["M_Chassis"])


def build_truck_armature():
    bones = [(name, (x, y, R), "root") for name, (x, y) in WHEELS.items()]
    bones.append(("cab", CAB_PIVOT, "root"))
    bones.append(("steering_wheel", STEERING_WHEEL_CENTER, "cab"))
    return build_armature(bones)


def to_unreal(p):
    """Metros de Blender -> cm de Unreal (la izquierda pasa a -Y). Ejemplo: (1, 0.5, 2) -> (100, -50, 200)."""
    return [round(p[0] * 100, 1), round(-p[1] * 100, 1), round(p[2] * 100, 1)]


def points_json(mesh, arm_obj):
    """Lo que necesitan los scripts de Unreal, ya en cm y con la izquierda en -Y."""
    xs = [v.co.x for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    bones = {b.name: to_unreal(b.head_local) for b in arm_obj.data.bones}
    tilt = math.radians(STEERING_COLUMN_TILT)
    return {
        "_comentario": "Generado por Tools/Blender/make_truck_1114.py. cm, ejes de Unreal (izquierda = -Y).",
        "length_cm": round((max(xs) - min(xs)) * 100, 1), "height_cm": round((max(zs) - min(zs)) * 100, 1),
        "min_z_cm": round(min(zs) * 100, 1), "bones": bones,
        "wheel_radius_cm": round(R * 100, 1), "tire_width_cm": round(TIRE_WIDTH * 100, 1),
        "dual_width_cm": round((DUAL_SPACING + TIRE_WIDTH) * 100, 1),
        "hitch": to_unreal(HITCH),
        "door_center": to_unreal((2.15, CAB_W + 0.04, 1.62)), "door_half_size": [45.0, 10.0, 55.0],
        "driver_seat": to_unreal((1.96, SEAT_Y_DRIVER, 1.50)),
        "cabin_camera_offset": [0.0, 0.0, 72.0],
        "exit_point": to_unreal((2.10, 1.85, 0.0)),
        "engine_sound": to_unreal((3.05, 0.0, 1.10)),
        # Ejes de la columna (hacia el conductor) ya en Unreal: X y Z iguales, Y no cambia (está en el plano XZ).
        "steering_wheel_axis": [round(-math.sin(tilt), 4), 0.0, round(math.cos(tilt), 4)],
        "cab_box": {"center": to_unreal(((CAB_BACK + BUMPER_X) / 2, 0.0, (0.50 + ROOF) / 2)),
                    "size": [round((BUMPER_X - CAB_BACK) * 100, 1), 230.0, round((ROOF - 0.50) * 100, 1)]},
        "cargo_box": {"center": to_unreal(((REAR_X - 0.06 + BOX_FRONT) / 2, 0.0, (0.60 + BOX_TOP) / 2)),
                      "size": [round((BOX_FRONT - REAR_X + 0.06) * 100, 1), round(2 * (BOX_W + 0.04) * 100, 1),
                               round((BOX_TOP - 0.60) * 100, 1)]},
        "windshield_min_x_cm": round((WS_TOP_X - 0.03) * 100, 1),
        # Luces (centro del vidrio, cm, Unreal). Faros redondos en los guardabarros.
        "lamps": {
            "headlight": to_unreal((3.632, 0.87, 1.13)), "headlight_radius_cm": 9.0,
            "indicator_front": to_unreal((3.63, 0.87, 0.93)),
            "tail": to_unreal((REAR_X - 0.065, 1.00, 0.78)), "tail_indicator": to_unreal((REAR_X - 0.065, 0.86, 0.78)),
            "reverse": to_unreal((REAR_X - 0.065, 0.72, 0.78)),
            "box_side_x": [round(x * 100, 1) for x in (-2.9, -1.6, -0.3, 1.0)], "box_side_y": round(BOX_W * 100 + 5, 1),
            "box_side_z": 125.0, "box_rear_top": to_unreal((BOX_BACK - 0.01, BOX_W - 0.08, BOX_TOP - 0.05)),
            "roof_front_x": round((WS_TOP_X - 0.02) * 100, 1), "roof_z": round((ROOF + 0.02) * 100, 1),
        },
        # Limpiaparabrisas colgados de ARRIBA del parabrisas (como los Mercedes de cabina con trompa).
        "wipers": [{"pivot": to_unreal((WS_TOP_X + 0.03, 0.85, WS_TOP_Z - 0.03)), "length": 52.0},
                   {"pivot": to_unreal((WS_TOP_X + 0.03, -0.05, WS_TOP_Z - 0.03)), "length": 52.0}],
    }


def render_view(folder, name, location, target, lens=35):
    """Una captura más con la cámara de la escena (después de render_previews)."""
    from mathutils import Vector
    scene = bpy.context.scene
    cam = scene.camera
    cam.data.lens = lens
    cam.location = location
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(folder, name + ".png")
    bpy.ops.render.render(write_still=True)


def export_lamp_round(path):
    """Vidrio redondo para las luces: cilindro de 100 cm de diámetro y 100 cm de espesor a lo largo de
    X, centrado (misma convención que el cubo de Unreal: la luz lo escala con su Size)."""
    clear_scene()
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=50.0, depth=100.0, location=(0, 0, 0),
                                        rotation=(0.0, math.pi / 2, 0.0))
    obj = bpy.context.active_object
    obj.name = "SM_LampRound"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE",
                             mesh_smooth_type="FACE", bake_anim=False)


def main():
    renders = parse_args()
    project = os.getcwd()   # blender.sh ejecuta desde la raíz del proyecto
    folder = os.path.join(project, "SourceArt", "Vehicles", "Trucks", "T1114")
    os.makedirs(folder, exist_ok=True)

    clear_scene()
    bpy.context.scene.unit_settings.scale_length = 1.0
    mats = make_materials(MATERIALS)
    build_front(mats)
    build_cab(mats)
    build_dashboard(mats)
    build_seats(mats)
    build_chassis(mats)
    build_cargo_box(mats)
    for name, (x, y) in WHEELS.items():
        wheel(name, x, y, R, TIRE_WIDTH, RIM_RADIUS, mats, dual=name.startswith("wheel_r"), dual_spacing=DUAL_SPACING)
    build_steering_wheel(mats)
    arm_obj = build_truck_armature()
    mesh = join_and_skin(arm_obj, "SKM_Truck1114")
    report(mesh, arm_obj)
    points = points_json(mesh, arm_obj)
    with open(os.path.join(folder, "Truck1114_points.json"), "w", encoding="utf-8") as fh:
        json.dump(points, fh, ensure_ascii=False, indent=2)
    print(f"T1114: largo {points['length_cm']} cm, alto {points['height_cm']} cm, enganche {points['hitch']}")
    if renders:
        render_previews(renders, target=(0.3, 0.0, 1.4), person_location=(2.1, CAB_W + 0.7),
                        views={"T1114_01_tres_cuartos": (9.0, 8.0, 3.5), "T1114_02_lateral": (0.0, 13.0, 1.6),
                               "T1114_03_frente": (12.0, 0.0, 1.6), "T1114_04_atras": (-10.0, -7.0, 3.0)})
        # Desde los ojos del chofer, mirando el tablero (la cámara del juego va ahí).
        render_view(renders, "T1114_05_cabina", (1.98, SEAT_Y_DRIVER, 2.22), (2.80, 0.05, 1.70), lens=18)
        print(f"T1114: renders en {renders}")
    convert_to_centimeters(arm_obj, mesh)
    fbx_path = os.path.join(folder, "SKM_Truck1114.fbx")
    export_fbx(fbx_path, arm_obj, mesh)
    print(f"T1114: exportado {fbx_path}")
    export_lamp_round(os.path.join(project, "SourceArt", "Vehicles", "Lights", "SM_LampRound.fbx"))
    print("T1114_DONE")


main()
