"""Luces y limpiaparabrisas de los vehículos (camión mula y semi mula).

  1. Materiales: M_VehicleLamp (vidrio de luz: LensColor oscuro apagado, Emissive al prender) y
     M_WiperRubber (escobilla de goma). Se rehacen siempre (de cero).
  2. Controles: IA_Lights (L), IA_HighBeam (K), IA_Hazards (B), IA_Wipers (P) en IMC_Vehicle, y
     asignados en BP_TruckBase. Los guiños (´ y +) los toma el PlayerController por carácter.
  3. MPC_Weather: agrega "WipeTime" (cuándo pasó la escobilla; el vidrio borra las gotas).
  4. DA_Lights_TruckMule y DA_Lights_TrailerMule (Data/Vehicles): TODAS las luces, con sus
     posiciones según la geometría de las mulas (Tools/Blender/make_*_mule.py), y se asignan al
     componente "Lights" de BP_TruckMule y BP_TrailerMule. Se rehacen siempre (los datos viven acá).
  5. DA_Lights_Truck1114 y DA_Lights_Acoplado (D-057), si existen BP_Truck1114 / BP_Acoplado: las
     posiciones salen de los *_points.json que escribe Blender. Los faros del 1114 son REDONDOS
     (SM_LampRound) y los limpiaparabrisas cuelgan de arriba del parabrisas.
  6. DA_Lights_AcopladoCerealero (D-068), si existe BP_AcopladoCerealero: las luces de atrás se prenden en
     los faros redondos que trae el modelo (rear_lenses del points.json).

Las luces chicas (guiños, freno) son FOCOS que miran hacia afuera: puntuales pegadas al vidrio
pintaban de rojo/naranja toda la chapa donde están montadas.
Coordenadas: espacio de la malla, cm. X adelante, Y derecha, Z arriba. En Blender la izquierda
es +Y; en Unreal es -Y (por eso "izquierda" usa y negativa). Un camión nuevo: copiar el bloque
del camión con sus medidas.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_vehicle_lights.py --gui
Después: setup_truck_mule_glass.py (el vidrio usa WipeTime).
"""
import json
import os

import unreal

ACTIONS = "/Game/ArgenTruck/Input/Actions"
CONTEXTS = "/Game/ArgenTruck/Input/Contexts"
MAT_DIR = "/Game/ArgenTruck/Materials"
DATA_DIR = "/Game/ArgenTruck/Data/Vehicles"
TRUCK_BASE = "/Game/ArgenTruck/Vehicles/Base/BP_TruckBase"
TRUCK_BP = "/Game/ArgenTruck/Vehicles/Trucks/Mule/BP_TruckMule"
TRAILER_BP = "/Game/ArgenTruck/Vehicles/Trailers/Mule/BP_TrailerMule"
T1114_BP = "/Game/ArgenTruck/Vehicles/Trucks/T1114/BP_Truck1114"
ACOPLADO_BP = "/Game/ArgenTruck/Vehicles/Trailers/Acoplado/BP_Acoplado"
ACOPLADO_CEREALERO_BP = "/Game/ArgenTruck/Vehicles/Trailers/AcopladoCerealero/BP_AcopladoCerealero"
LAMP_ROUND = "/Game/ArgenTruck/Vehicles/Lights/SM_LampRound"
SOURCE = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles")
MPC_PATH = f"{MAT_DIR}/MPC_Weather"
CUBE = "/Engine/BasicShapes/Cube.Cube"
IES_LOW = "/Engine/EngineLightProfiles/NarrowComplex_IES.NarrowComplex_IES"
IES_HIGH = "/Engine/EngineLightProfiles/Narrow1000_IES.Narrow1000_IES"
IES_WIDE = "/Engine/EngineLightProfiles/90Degree_IES.90Degree_IES"

# Colores (lineales). Ámbar y rojo reglamentarios, blancos de faro levemente cálidos.
WHITE_HEAD = (1.0, 0.93, 0.82)
WHITE_HIGH = (0.95, 0.96, 1.0)
WHITE = (1.0, 1.0, 1.0)
AMBER = (1.0, 0.42, 0.0)
RED = (1.0, 0.03, 0.02)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
F = unreal.VehicleLampFunction
K = unreal.VehicleLightKind


def fail(msg):
    unreal.log_error("LIGHTSSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def fresh_material(name):
    """Material nuevo (se borra el anterior: delete_all_material_expressions deja nodos sueltos)."""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


# --- 1. Materiales ----------------------------------------------------------------------------
lamp_mat = fresh_material("M_VehicleLamp")
lens_color = mel.create_material_expression(lamp_mat, unreal.MaterialExpressionVectorParameter, -700, 0)
lens_color.set_editor_property("parameter_name", "LensColor")
lens_color.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
emissive = mel.create_material_expression(lamp_mat, unreal.MaterialExpressionScalarParameter, -700, 200)
emissive.set_editor_property("parameter_name", "Emissive")
emissive.set_editor_property("default_value", 0.0)
# Apagado: el vidrio se ve de su color pero oscuro (rojo oscuro, ámbar oscuro...).
dark = mel.create_material_expression(lamp_mat, unreal.MaterialExpressionMultiply, -400, -50)
dark.set_editor_property("const_b", 0.12)
mel.connect_material_expressions(lens_color, "", dark, "A")
mel.connect_material_property(dark, "", unreal.MaterialProperty.MP_BASE_COLOR)
glow = mel.create_material_expression(lamp_mat, unreal.MaterialExpressionMultiply, -400, 120)
mel.connect_material_expressions(lens_color, "", glow, "A")
mel.connect_material_expressions(emissive, "", glow, "B")
mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
rough = mel.create_material_expression(lamp_mat, unreal.MaterialExpressionConstant, -400, 260)
rough.set_editor_property("r", 0.08)   # vidrio liso: brilla con los reflejos
mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(lamp_mat)
eal.save_loaded_asset(lamp_mat, only_if_is_dirty=False)

rubber = fresh_material("M_WiperRubber")
rubber_color = mel.create_material_expression(rubber, unreal.MaterialExpressionConstant3Vector, -400, 0)
rubber_color.set_editor_property("constant", unreal.LinearColor(0.015, 0.015, 0.015, 1))
mel.connect_material_property(rubber_color, "", unreal.MaterialProperty.MP_BASE_COLOR)
rubber_rough = mel.create_material_expression(rubber, unreal.MaterialExpressionConstant, -400, 120)
rubber_rough.set_editor_property("r", 0.55)
mel.connect_material_property(rubber_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(rubber)
eal.save_loaded_asset(rubber, only_if_is_dirty=False)

# --- 2. Controles -----------------------------------------------------------------------------
def get_or_create_action(name):
    path = f"{ACTIONS}/{name}"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    action = tools.create_asset(name, ACTIONS, unreal.InputAction, unreal.InputAction_Factory())
    action.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
    eal.save_loaded_asset(action, only_if_is_dirty=False)
    return action


def key(name):
    k = unreal.Key()
    k.set_editor_property("key_name", name)
    return k


actions = {"lights_action": ("IA_Lights", "L"), "high_beam_action": ("IA_HighBeam", "K"),
           "hazards_action": ("IA_Hazards", "B"), "wipers_action": ("IA_Wipers", "P")}
imc = eal.load_asset(f"{CONTEXTS}/IMC_Vehicle")
existing = {(m.get_editor_property("action").get_name() if m.get_editor_property("action") else None,
             str(m.get_editor_property("key").get_editor_property("key_name")))
            for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")}
imc.modify()
loaded = {}
for prop, (name, key_name) in actions.items():
    action = get_or_create_action(name)
    loaded[prop] = action
    if (name, key_name) not in existing:
        imc.map_key(action, key(key_name))
eal.save_loaded_asset(imc, only_if_is_dirty=False)
base_bp = eal.load_asset(TRUCK_BASE)
base_cdo = unreal.get_default_object(base_bp.generated_class())
for prop, action in loaded.items():
    base_cdo.set_editor_property(prop, action)
base_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(base_bp)
eal.save_loaded_asset(base_bp, only_if_is_dirty=False)

# --- 3. MPC: WipeTime -------------------------------------------------------------------------
mpc = eal.load_asset(MPC_PATH)
if mpc is None:
    fail("falta MPC_Weather (correr antes setup_weather.py)")
scalars = mpc.get_editor_property("scalar_parameters")
if not any(str(p.get_editor_property("parameter_name")) == "WipeTime" for p in scalars):
    param = unreal.CollectionScalarParameter()
    param.set_editor_property("parameter_name", "WipeTime")
    param.set_editor_property("default_value", -1000.0)
    scalars.append(param)
    mpc.set_editor_property("scalar_parameters", scalars)
eal.save_loaded_asset(mpc, only_if_is_dirty=False)

# --- 4. Datos de luces --------------------------------------------------------------------------
profiles = {"low": eal.load_asset(IES_LOW), "high": eal.load_asset(IES_HIGH), "wide": eal.load_asset(IES_WIDE)}


def lamp(function, location, size, color, emissive=40.0, yaw=0.0, bone="", kind=K.NONE, intensity=0.0,
         radius=0.0, inner=20.0, outer=40.0, aim=0.0, profile=None, shadows=False, mesh=None):
    """Una luz. Ejemplo: lamp(F.LOW_BEAM, (323.5, -103.5, 149), (1, 16, 14), WHITE_HEAD, 60, ...)."""
    d = unreal.VehicleLampDef()
    d.set_editor_property("function", function)
    d.set_editor_property("bone", bone)
    d.set_editor_property("location", unreal.Vector(*location))
    d.set_editor_property("rotation", unreal.Rotator(0.0, 0.0, yaw))   # (roll, pitch, yaw)
    d.set_editor_property("size", unreal.Vector(*size))
    d.set_editor_property("color", unreal.LinearColor(*color, 1.0))
    d.set_editor_property("lens_emissive", emissive)
    d.set_editor_property("light_kind", kind)
    d.set_editor_property("intensity", intensity)
    d.set_editor_property("attenuation_radius", radius)
    d.set_editor_property("inner_cone", inner)
    d.set_editor_property("outer_cone", outer)
    d.set_editor_property("aim_pitch", aim)
    d.set_editor_property("profile", profiles.get(profile))
    d.set_editor_property("cast_shadows", shadows)
    if mesh is not None:
        d.set_editor_property("mesh", mesh)   # forma propia (p. ej. faro redondo)
    return d


def both_sides(make):
    """make(s) con s = -1 (izquierda, Y negativa) y +1 (derecha)."""
    return [make(-1), make(1)]


# Camión mula (make_truck_mule.py): frente de la cabina x = 325 cm, cola del chasis x = -270.
# Faros: núcleo chico (cono interior) y cono exterior ancho = bordes del haz muy difuminados.
# Sin perfil IES (dibujaba anillos en el piso) e intensidades para la exposición nocturna del
# juego (con 10.000/40.000 cd el piso de adelante quedaba blanco quemado).
truck_lamps = []
for s in (-1, 1):
    side_yaw = 90.0 * s   # luces laterales: miran hacia afuera
    truck_lamps += [
        # Faro (en la cabina, que se mece): parte exterior = baja; interior = alta.
        lamp(F.LOW_BEAM, (323.5, s * 103.5, 149), (1, 16, 14), WHITE_HEAD, 60, bone="cab", kind=K.SPOT,
             intensity=3000, radius=5000, inner=4, outer=55, aim=-3.0, shadows=True),
        lamp(F.HIGH_BEAM, (323.5, s * 87, 149), (1, 12, 12), WHITE_HIGH, 80, bone="cab", kind=K.SPOT,
             intensity=10000, radius=15000, inner=2, outer=32, aim=0.0),
        lamp(F.POSITION, (323.5, s * 115, 161), (1, 7, 3), WHITE, 25, bone="cab"),
        # Guiños: paragolpes delantero, repetidor en el costado de la cabina, y atrás.
        lamp(F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT, (330.5, s * 110, 90), (1, 14, 7), AMBER, 50,
             kind=K.SPOT, intensity=150, radius=400, inner=50, outer=80, aim=-10.0),
        lamp(F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT, (295, s * 124.5, 150), (1, 8, 4), AMBER, 40,
             yaw=side_yaw, bone="cab"),
        lamp(F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT, (-277.5, s * 91.5, 70), (1, 7, 9), AMBER, 50,
             yaw=180.0, kind=K.SPOT, intensity=100, radius=300, inner=50, outer=80, aim=-10.0),
        # Calavera trasera: posición tenue / freno fuerte, y marcha atrás.
        lamp(F.TAIL_BRAKE, (-277.5, s * 83, 70), (1, 10, 9), RED, 60, yaw=180.0, kind=K.SPOT, intensity=60, radius=300, inner=50, outer=80, aim=-10.0),
        lamp(F.REVERSE, (-277.5, s * 74, 70), (1, 8, 9), WHITE, 50, yaw=180.0, kind=K.SPOT, intensity=3000,
             radius=1500, inner=30, outer=60, aim=-10.0, profile="wide"),
        # Laterales ámbar: costado de la cabina y guardabarros traseros.
        lamp(F.SIDE_MARKER, (240, s * 124.5, 135), (1, 6, 4), AMBER, 20, yaw=side_yaw, bone="cab"),
        lamp(F.SIDE_MARKER, (-185, s * 131.5, 112), (1, 6, 3), AMBER, 20, yaw=side_yaw),
    ]
# Gálibo: 5 luces ámbar arriba del parabrisas (típico de camión).
for y in (-60, -30, 0, 30, 60):
    truck_lamps.append(lamp(F.CLEARANCE, (323.5, y, 340), (1, 6, 4), AMBER, 25, bone="cab"))

# Limpiaparabrisas (paralelos, conducción a la izquierda): ejes abajo del parabrisas, apuntando
# a la derecha en reposo y barriendo ~95° hacia arriba.
def wiper(pivot, length, rest=5.0, sweep=95.0):
    w = unreal.VehicleWiperDef()
    w.set_editor_property("bone", "cab")
    w.set_editor_property("pivot", unreal.Vector(*pivot))
    w.set_editor_property("length", length)
    w.set_editor_property("rest_angle", rest)
    w.set_editor_property("sweep_angle", sweep)
    return w


truck_wipers = [wiper((324.5, -70, 240), 80.0), wiper((324.5, 25, 240), 75.0)]

# Semi mula (make_trailer_mule.py): frente x = 100, cola x = -1250, caja de 2,50 m de ancho y
# 4,10 m de alto, calaveras a 0,91 m.
trailer_lamps = []
for s in (-1, 1):
    side_yaw = 90.0 * s
    trailer_lamps += [
        lamp(F.TAIL_BRAKE, (-1254.5, s * 103.5, 91), (1, 9, 11), RED, 60, yaw=180.0, kind=K.SPOT, intensity=60, radius=300, inner=50, outer=80, aim=-10.0),
        lamp(F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT, (-1254.5, s * 111.5, 91), (1, 7, 11), AMBER, 50,
             yaw=180.0, kind=K.SPOT, intensity=100, radius=300, inner=50, outer=80, aim=-10.0),
        lamp(F.REVERSE, (-1254.5, s * 97, 91), (1, 4, 11), WHITE, 50, yaw=180.0, kind=K.SPOT, intensity=3000,
             radius=1500, inner=30, outer=60, aim=-10.0, profile="wide"),
        # Gálibo: blancas adelante arriba, rojas atrás arriba.
        lamp(F.CLEARANCE, (101, s * 118, 400), (1, 6, 4), WHITE, 25),
        lamp(F.CLEARANCE, (-1252, s * 118, 400), (1, 6, 4), RED, 25, yaw=180.0),
    ]
    # Laterales a lo largo del semi: ámbar, la última roja (como manda la norma).
    for i, x in enumerate((0, -280, -560, -840, -1120, -1230)):
        trailer_lamps.append(lamp(F.SIDE_MARKER, (x, s * 125.6, 150), (1, 6, 4), RED if i == 5 else AMBER, 20, yaw=side_yaw))


def make_spec(name, lamps, wipers):
    # Si existe se reescribe entero (borrarlo falla si un Blueprint lo está usando).
    path = f"{DATA_DIR}/{name}"
    spec = eal.load_asset(path)
    if spec is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.VehicleLightsSpec)
        spec = tools.create_asset(name, DATA_DIR, unreal.VehicleLightsSpec, factory)
    spec.modify()
    spec.set_editor_property("lamps", lamps)
    spec.set_editor_property("wipers", wipers)
    spec.set_editor_property("lamp_mesh", eal.load_asset(CUBE))
    spec.set_editor_property("lamp_material", lamp_mat)
    spec.set_editor_property("wiper_mesh", eal.load_asset(CUBE))
    spec.set_editor_property("wiper_material", rubber)
    spec.set_editor_property("wet_params", mpc)
    spec.set_editor_property("daylight_light_factor", 0.008)   # de día, los faros casi no se notan
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    return spec


truck_spec = make_spec("DA_Lights_TruckMule", truck_lamps, truck_wipers)
trailer_spec = make_spec("DA_Lights_TrailerMule", trailer_lamps, [])
assign = [(TRUCK_BP, truck_spec), (TRAILER_BP, trailer_spec)]


def lamps_1114(P, round_mesh):
    """Camión 1114 (make_truck_1114.py): faros redondos en los guardabarros (baja visible; la alta
    detrás de la baja, así no tapa su brillo), guiños y posición en el frente del guardabarros,
    barra de luces atrás, laterales en la caja y gálibo en el techo y arriba atrás."""
    L = P["lamps"]
    out = []
    hx, hy, hz = L["headlight"][0], abs(L["headlight"][1]), L["headlight"][2]
    d = L["headlight_radius_cm"] * 2
    for s in (-1, 1):
        side_yaw = 90.0 * s
        ind = F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT
        out += [
            lamp(F.LOW_BEAM, (hx + 0.5, s * hy, hz), (1, d - 1, d - 1), WHITE_HEAD, 60, kind=K.SPOT, intensity=2500, radius=4500,
                 inner=4, outer=55, aim=-3.0, shadows=True, mesh=round_mesh),
            lamp(F.HIGH_BEAM, (hx - 0.6, s * hy, hz), (0.5, d - 3, d - 3), WHITE_HIGH, 80, kind=K.SPOT, intensity=8000,
                 radius=12000, inner=2, outer=32, aim=0.0, mesh=round_mesh),
            lamp(F.POSITION, (hx, s * (hy + 13), hz - 13), (1, 6, 6), WHITE, 25, mesh=round_mesh),
            lamp(ind, (L["indicator_front"][0] + 0.5, s * abs(L["indicator_front"][1]), L["indicator_front"][2]), (1, 9, 9),
                 AMBER, 50, kind=K.SPOT, intensity=150, radius=400, inner=50, outer=80, aim=-10.0, mesh=round_mesh),
            lamp(ind, (L["tail_indicator"][0], s * abs(L["tail_indicator"][1]), L["tail_indicator"][2]), (1, 10, 9), AMBER, 50,
                 yaw=180.0, kind=K.SPOT, intensity=100, radius=300, inner=50, outer=80, aim=-10.0),
            lamp(F.TAIL_BRAKE, (L["tail"][0], s * abs(L["tail"][1]), L["tail"][2]), (1, 12, 9), RED, 60, yaw=180.0, kind=K.SPOT,
                 intensity=60, radius=300, inner=50, outer=80, aim=-10.0),
            lamp(F.REVERSE, (L["reverse"][0], s * abs(L["reverse"][1]), L["reverse"][2]), (1, 9, 9), WHITE, 50, yaw=180.0,
                 kind=K.SPOT, intensity=3000, radius=1500, inner=30, outer=60, aim=-10.0, profile="wide"),
            lamp(F.CLEARANCE, (L["box_rear_top"][0], s * abs(L["box_rear_top"][1]), L["box_rear_top"][2]), (1, 6, 4), RED, 25,
                 yaw=180.0),
        ]
        for i, x in enumerate(L["box_side_x"]):
            out.append(lamp(F.SIDE_MARKER, (x, s * L["box_side_y"], L["box_side_z"]), (1, 6, 4),
                            RED if i == 0 else AMBER, 20, yaw=side_yaw))
    for y in (-25, 0, 25):   # tres de gálibo sobre el parabrisas (típico de los camiones de antes)
        out.append(lamp(F.CLEARANCE, (L["roof_front_x"], y, L["roof_z"]), (1, 6, 4), AMBER, 25, bone="cab"))
    # Limpiaparabrisas colgados de arriba: en reposo apuntan a la derecha (0°) y barren hacia abajo.
    wipers = [wiper(tuple(w["pivot"]), w["length"], rest=0.0, sweep=-95.0) for w in P["wipers"]]
    return out, wipers


def lamps_acoplado(P):
    """Acoplado (make_acoplado.py): barra de luces atrás, gálibo blanco adelante y rojo atrás arriba,
    laterales ámbar (la última roja)."""
    L = P["lamps"]
    out = []
    for s in (-1, 1):
        side_yaw = 90.0 * s
        ind = F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT
        out += [
            lamp(F.TAIL_BRAKE, (L["rear_x"], s * 103.0, L["rear_z"]), (1, 12, 10), RED, 60, yaw=180.0, kind=K.SPOT, intensity=60,
                 radius=300, inner=50, outer=80, aim=-10.0),
            lamp(ind, (L["rear_x"], s * 89.0, L["rear_z"]), (1, 10, 10), AMBER, 50, yaw=180.0, kind=K.SPOT, intensity=100,
                 radius=300, inner=50, outer=80, aim=-10.0),
            lamp(F.REVERSE, (L["rear_x"], s * 76.0, L["rear_z"]), (1, 8, 10), WHITE, 50, yaw=180.0, kind=K.SPOT, intensity=3000,
                 radius=1500, inner=30, outer=60, aim=-10.0, profile="wide"),
            lamp(F.CLEARANCE, (L["front_x"], s * (L["half_width"] - 8), L["top_z"]), (1, 6, 4), WHITE, 25),
            lamp(F.CLEARANCE, (L["rear_x"] + 1.0, s * (L["half_width"] - 8), L["top_z"]), (1, 6, 4), RED, 25, yaw=180.0),
        ]
        last = len(L["side_x"]) - 1
        for i, x in enumerate(L["side_x"]):
            out.append(lamp(F.SIDE_MARKER, (x, s * (L["half_width"] + 4.5), 150), (1, 6, 4), RED if i == last else AMBER, 20,
                            yaw=side_yaw))
    return out


def lamps_acoplado_cerealero(P, round_mesh):
    """Acoplado cerealero (make_acoplado_cerealero.py): en cada lado de atrás el modelo trae 4 faros
    redondos (de afuera hacia adentro: ámbar, rojo, rojo, rojo): guiño, posición/freno x2 y posición.
    Marcha atrás blanca más abajo, gálibo blanco adelante y rojo atrás arriba, laterales ámbar (la última roja)."""
    L = P["lamps"]
    out = []
    for lens in P["rear_lenses"]:
        s = -1 if lens["y"] < 0 else 1
        size = (1, lens["size"] - 1.0, lens["size"] - 1.0)
        at = (lens["x"], lens["y"], lens["z"])
        if lens["color"] == "amber":
            out.append(lamp(F.INDICATOR_LEFT if s < 0 else F.INDICATOR_RIGHT, at, size, AMBER, 50, yaw=180.0,
                            kind=K.SPOT, intensity=100, radius=300, inner=50, outer=80, aim=-10.0, mesh=round_mesh))
        else:
            out.append(lamp(F.TAIL_BRAKE, at, size, RED, 60, yaw=180.0, kind=K.SPOT, intensity=40, radius=300,
                            inner=50, outer=80, aim=-10.0, mesh=round_mesh))
    for s in (-1, 1):
        out += [
            lamp(F.REVERSE, (L["rear_x"], s * 42.0, L["rear_z"] - 14.0), (1, 9, 9), WHITE, 50, yaw=180.0, kind=K.SPOT,
                 intensity=3000, radius=1500, inner=30, outer=60, aim=-10.0, profile="wide", mesh=round_mesh),
            lamp(F.CLEARANCE, (L["front_x"], s * (L["half_width"] - 8), L["top_z"]), (1, 6, 4), WHITE, 25),
            lamp(F.CLEARANCE, (L["rear_x"] - 10.0, s * (L["half_width"] - 8), L["top_z"]), (1, 6, 4), RED, 25, yaw=180.0),
        ]
        last = len(L["side_x"]) - 1
        for i, x in enumerate(L["side_x"]):
            out.append(lamp(F.SIDE_MARKER, (x, s * (L["half_width"] + 4.5), L["side_z"]), (1, 6, 4),
                            RED if i == last else AMBER, 20, yaw=90.0 * s))
    return out


if eal.does_asset_exist(T1114_BP):
    with open(os.path.join(SOURCE, "Trucks", "T1114", "Truck1114_points.json"), encoding="utf-8") as fh:
        lamps_t, wipers_t = lamps_1114(json.load(fh), eal.load_asset(LAMP_ROUND))
    assign.append((T1114_BP, make_spec("DA_Lights_Truck1114", lamps_t, wipers_t)))
if eal.does_asset_exist(ACOPLADO_BP):
    with open(os.path.join(SOURCE, "Trailers", "Acoplado", "Acoplado_points.json"), encoding="utf-8") as fh:
        assign.append((ACOPLADO_BP, make_spec("DA_Lights_Acoplado", lamps_acoplado(json.load(fh)), [])))
if eal.does_asset_exist(ACOPLADO_CEREALERO_BP):
    with open(os.path.join(SOURCE, "Trailers", "AcopladoCerealero", "AcopladoCerealero_points.json"), encoding="utf-8") as fh:
        assign.append((ACOPLADO_CEREALERO_BP, make_spec("DA_Lights_AcopladoCerealero",
                                                        lamps_acoplado_cerealero(json.load(fh), eal.load_asset(LAMP_ROUND)), [])))
for bp_path, spec in assign:
    bp = eal.load_asset(bp_path)
    cdo = unreal.get_default_object(bp.generated_class())
    cdo.get_editor_property("lights").set_editor_property("spec", spec)
    bp.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, only_if_is_dirty=False)

unreal.log(f"LIGHTSSETUP_DONE camión {len(truck_lamps)} luces + {len(truck_wipers)} escobillas, semi {len(trailer_lamps)} luces, "
           f"{len(assign)} vehículos")
unreal.SystemLibrary.quit_editor()
