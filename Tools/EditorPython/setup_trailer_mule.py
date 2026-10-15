"""Etapa 3.1: arma el semirremolque con física de Chaos a partir de la mula importada.

Pasos:
  1. Physics Asset PHYS_TrailerMule: UN cuerpo ("root") con DOS cajas: la carrocería (desde el
     plano del perno rey hacia arriba) y las patas de apoyo (para que, suelto, se apoye en ellas).
  2. Rueda BP_TrailerMule_Wheel (sin motor ni dirección; con freno), igual para las 6.
  3. DA_Trailer_Mule (UTrailerSpec): masa, centro de masa, eje. Si ya existe NO se pisa.
  4. BP_TrailerMule (hijo de ATrailerVehicle): malla, Spec, 6 ruedas, perno rey.
  5. Solo con --place: lo estaciona en la playa DETRÁS del camión, alineado (prueba suelta de
     la etapa 3.2). Desde la Fase 4 los semis los pone el tablero de trabajos (uno por contrato),
     así que por defecto NO se coloca ninguno.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_trailer_mule.py --gui
No sobrescribe: si BP_TrailerMule ya existe, aborta.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_vehicle  # noqa: E402

DEST = "/Game/ArgenTruck/Vehicles/Trailers/Mule"
SPEC_DIR = "/Game/ArgenTruck/Data/Vehicles"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"

# --- Datos (cm, kg). Origen del semi = piso debajo del perno rey. -------------------------
KINGPIN = (0.0, 0.0, 120.0)
BODY_BOX = {"center": (-577.0, 0.0, 265.0), "size": (1354.0, 250.0, 290.0)}  # del plano del perno rey (120) al techo
LEGS_BOX = {"center": (-220.0, 0.0, 52.5), "size": (36.0, 196.0, 135.0)}    # patas: pie 15 cm bajo el nivel de enganche

# Valores iniciales del Data Asset (solo si no existe).
SPEC = {"mass_kg": 7000.0, "center_of_mass": (-600.0, 0.0, 170.0), "drag_coefficient": 0.5}
# Suspensión dimensionada para el semi CARGADO (Fase 4; ver D-024): con 33 t el tridem lleva
# ~20 t (~33.000 N por rueda) -> 2700 N/cm = ~12 cm de 20; vacío, ~3 cm. (Con 720, el valor
# para el semi vacío de la Fase 3, cargado hacía tope.) Freno de mano = freno de resorte.
AXLE = {"spring_rate": 2700.0, "spring_preload": 0.0, "damping_ratio": 1.2, "max_raise": 20.0, "max_drop": 15.0,
        "rollbar_scaling": 0.1, "cornering_stiffness": 5000.0, "friction_multiplier": 3.0,
        "max_brake_torque": 8000.0, "max_handbrake_torque": 16000.0, "max_steer_angle": 0.0}
WHEEL = {"wheel_radius": 52.2, "wheel_width": 63.5, "wheel_mass": 200.0,       # duales 295/80 R22.5
         "affected_by_steering": False, "affected_by_engine": False, "affected_by_brake": True}
WHEEL_BONES = ["wheel_1l", "wheel_1r", "wheel_2l", "wheel_2r", "wheel_3l", "wheel_3r"]

# Detrás del camión (camión en x = -1600, mirando a +X; su quinta rueda en x = -1745): el perno
# rey queda 8,5 m más atrás, en línea, para retroceder y enganchar.
TRAILER_LOCATION = (-2600.0, 4300.0, 20.0)   # las patas llegan 15 cm bajo el origen: aparece 5 cm sobre el piso

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("TRAILERSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def vec(t):
    return unreal.Vector(*t)


def new_blueprint(name, folder, parent_class):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_class)
    bp = tools.create_asset(name, folder, unreal.Blueprint, factory)
    if bp is None:
        fail(f"no se pudo crear {name}")
    return bp, unreal.get_default_object(bp.generated_class())


def make_box(data):
    box = unreal.KBoxElem()
    box.set_editor_property("center", vec(data["center"]))
    box.set_editor_property("x", data["size"][0])  # medidas TOTALES (volumen = x*y*z)
    box.set_editor_property("y", data["size"][1])
    box.set_editor_property("z", data["size"][2])
    return box


if eal.does_asset_exist(f"{DEST}/BP_TrailerMule"):
    fail("BP_TrailerMule ya existe; correr reset_trailer_mule.py para regenerarlo")

# --- 1. Physics Asset ----------------------------------------------------------------------
skm = eal.load_asset(f"{DEST}/SKM_TrailerMule")
if skm is None:
    fail("no existe SKM_TrailerMule: correr import_trailer_mule.py")
phys = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).create_physics_asset(skm, True, 0)
if phys is None:
    fail("no se pudo crear el Physics Asset")
if phys.get_name() != "PHYS_TrailerMule":
    old_path = phys.get_path_name().split(".")[0]
    tools.rename_assets([unreal.AssetRenameData(asset=phys, new_package_path=DEST, new_name="PHYS_TrailerMule")])
    if eal.does_asset_exist(old_path):
        redirector = eal.load_asset(old_path)
        if redirector and redirector.get_class().get_name() == "ObjectRedirector":
            tools.fixup_referencers([redirector])
    phys = eal.load_asset(f"{DEST}/PHYS_TrailerMule")
if not unreal.VehicleSetupLibrary.keep_only_body(phys, "root"):
    fail("el Physics Asset no tiene cuerpo en 'root'")
body = unreal.VehicleSetupLibrary.find_body_setup(phys, "root")
agg = body.get_editor_property("agg_geom")
for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
    agg.set_editor_property(elems, [])
agg.set_editor_property("box_elems", [make_box(BODY_BOX), make_box(LEGS_BOX)])
body.set_editor_property("agg_geom", agg)
phys.modify()
skm.modify()
skm.set_editor_property("physics_asset", phys)

# --- 2. Rueda --------------------------------------------------------------------------------
wheel_bp, wheel_cdo = new_blueprint("BP_TrailerMule_Wheel", DEST, unreal.ChaosVehicleWheel)
for name, value in WHEEL.items():
    wheel_cdo.set_editor_property(name, value)

# --- 3. Data Asset (no se pisa si existe) ----------------------------------------------------
spec_path = f"{SPEC_DIR}/DA_Trailer_Mule"
spec = eal.load_asset(spec_path)
if spec is None:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.TrailerSpec)
    spec = tools.create_asset("DA_Trailer_Mule", SPEC_DIR, unreal.TrailerSpec, factory)
    for name, value in SPEC.items():
        spec.set_editor_property(name, vec(value) if name == "center_of_mass" else value)
    axle = unreal.TruckAxleSpec()
    for name, value in AXLE.items():
        axle.set_editor_property(name, value)
    spec.set_editor_property("axle", axle)
else:
    unreal.log("TRAILERSETUP: DA_Trailer_Mule ya existe: se respetan sus valores")
spec.modify()
eal.save_loaded_asset(spec, only_if_is_dirty=False)

# --- 4. BP_TrailerMule ---------------------------------------------------------------------
bp, cdo = new_blueprint("BP_TrailerMule", DEST, unreal.load_class(None, "/Script/ArgenTruck.TrailerVehicle"))
cdo.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", skm)
cdo.set_editor_property("spec", spec)
cdo.get_editor_property("kingpin_point").set_editor_property("relative_location", vec(KINGPIN))
move = cdo.get_editor_property("vehicle_movement_component")
move.set_editor_property("chassis_width", BODY_BOX["size"][1])
move.set_editor_property("chassis_height", BODY_BOX["size"][2])
setups = []
for bone in WHEEL_BONES:
    s = unreal.ChaosWheelSetup()
    s.set_editor_property("wheel_class", wheel_bp.generated_class())
    s.set_editor_property("bone_name", bone)
    setups.append(s)
move.set_editor_property("wheel_setups", setups)
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
for line in apply_spec_to_vehicle(bp):  # eje del Spec -> clase de rueda
    unreal.log(f"TRAILERSETUP: {line}")
for path in eal.list_assets(DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

# --- 5. Estacionarlo detrás del camión (opcional) ----------------------------------------------
if "--place" not in sys.argv:
    unreal.log("TRAILERSETUP_DONE (sin colocar: los semis los pone BP_JobBoard)")
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(0)
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
trailer = actors.spawn_actor_from_class(bp.generated_class(), vec(TRAILER_LOCATION),
                                        unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
trailer.set_actor_label("Trailer_Mule")
trailer.set_folder_path("Gameplay/Vehicles")
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")

unreal.log("TRAILERSETUP_DONE")
unreal.SystemLibrary.quit_editor()
