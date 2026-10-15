"""Etapa 2.2: arma el camión manejable con física de Chaos a partir de la mula importada.

Pasos:
  0. Retira el camión de cajas de la Fase 1 (BP_TruckProto y su instancia en el mapa).
  1. Controles de manejo: IA_Throttle (W), IA_Brake (S), IA_Steering (A/D), IA_Handbrake
     (Espacio) en IMC_Vehicle, más gatillos y stick del joystick.
  2. Physics Asset PHYS_TruckMule: UN cuerpo (el chasis, una caja) en el hueso "root".
  3. Ruedas: BP_TruckMule_WheelFront (dirección) y BP_TruckMule_WheelRear (tracción, duales).
  4. DA_Truck_Mule (UTruckSpec, en Data/Vehicles): masa, centro de masa, motor, caja, ejes y
     volante. BP_TruckMule (hijo de ATruckVehicle): malla, Spec, diferencial, ruedas, puntos
     de puerta/asiento/bajada y controles. Los ejes del Spec se copian a las clases de rueda.
  5. Lo estaciona en la playa de L_Proto_Depot, con la puerta del conductor hacia el jugador.

Los valores son un punto de partida razonable para un tractor 4x2 de ~8,5 t; se ajustan
probando (etapas 2.2 y 2.3). Verificación desde disco: Tools/EditorPython/check_truck_mule_physics.py

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_truck_mule.py --gui
No sobrescribe: si BP_TruckMule ya existe, aborta.
"""
import os
import sys

import unreal

MULE = "/Game/ArgenTruck/Vehicles/Trucks/Mule"
PROTO_BP = "/Game/ArgenTruck/Vehicles/Trucks/Proto/BP_TruckProto"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
ACTIONS = "/Game/ArgenTruck/Input/Actions"
CONTEXTS = "/Game/ArgenTruck/Input/Contexts"

# --- Datos del camión (cm, kg, Nm): van al Data Asset DA_Truck_Mule (UTruckSpec) ----------
# Chasis, motor, caja y volante se aplican solos al dar Play (UTruckMovementComponent);
# los ejes se copian a las clases de rueda (truck_spec_tools.apply_spec_to_truck).
CHASSIS_BOX = {"center": (26.5, 0.0, 217.5), "size": (607.0, 248.0, 345.0)}  # medidas generales (aerodinámica)
# Colisión en DOS cajas (base a 45 cm): la cabina (alta) y el chasis BAJO, por debajo de la quinta
# rueda (120 cm), para que el frente del semi pueda pasar por encima al enganchar.
CAB_BOX = {"center": (212.5, 0.0, 217.5), "size": (235.0, 248.0, 345.0)}
FRAME_BOX = {"center": (-91.0, 0.0, 78.5), "size": (372.0, 248.0, 67.0)}
FIFTH_WHEEL = (-145.0, 0.0, 120.0)     # plato de la quinta rueda (perno rey del semi)

# Curva de par normalizada (RPM -> fracción de max_torque) en un CSV versionado, sin
# encabezado, una fila por punto: "rpm,fracción". Ejemplo: "1000,1.00" = par máximo a 1000 rpm.
# Se importa como asset Curve_ (Python no puede escribir curvas "embebidas").
TORQUE_CSV = "SourceArt/Data/Vehicles/Curve_Engine_Torque_Mule.csv"
CURVES = "/Game/ArgenTruck/Data/Vehicles"
SPEC_DIR = "/Game/ArgenTruck/Data/Vehicles"

SPEC = {
    "mass_kg": 8500.0,
    "center_of_mass": (55.0, 0.0, 110.0),   # adelantado: ~65 % del peso sobre el eje delantero
    "drag_coefficient": 0.7,
    "max_torque": 2300.0,                    # Nm (motor de ~460 CV)
    "max_rpm": 2200.0,
    "idle_rpm": 600.0,
    "engine_brake_effect": 0.3,
    "engine_rev_up_moi": 20.0,               # diésel pesado: sube de vueltas despacio
    "engine_rev_down_rate": 400.0,
    "automatic": False,                      # secuencial: Shift sube, Ctrl baja (embrague: más adelante)
    "forward_gear_ratios": [12.3, 8.6, 6.1, 4.3, 3.1, 2.2, 1.6, 1.25, 1.0],
    "reverse_gear_ratios": [11.0],
    "final_ratio": 3.4,
    "change_up_rpm": 1800.0,
    "change_down_rpm": 1100.0,
    "gear_change_time": 0.6,
}
# Suspensión NEUMÁTICA (camión de ruta moderno, ~1 oscilación por segundo): resortes en N/cm
# (Chaos multiplica por 100 y usa cm). Carga por rueda: adelante ~27.000 N, atrás ~14.600 N ->
# hundimiento quieto ~15 cm, dentro de los 20 cm de recorrido (si hace tope, Chaos aplica
# fuerzas enormes y vuelca). Amortiguación alta para que vuelva lento y casi sin mecerse.
# Medido con simulate_truck_drive.py: chasis 2° de cabeceo al frenar y 3,7° en curva.
AXLE_COMMON = {"spring_preload": 0.0, "damping_ratio": 1.2, "max_raise": 20.0, "max_drop": 15.0,
               "rollbar_scaling": 0.1, "cornering_stiffness": 5000.0, "friction_multiplier": 3.0,
               "max_brake_torque": 8000.0}
FRONT_AXLE = dict(AXLE_COMMON, spring_rate=1800.0, max_handbrake_torque=0.0, max_steer_angle=50.0)  # real: 45–50°
# Trasero dimensionado para un semi CARGADO (Fase 4; ver D-024): con 33 t, ~13 t caen sobre la
# quinta rueda -> ~81.000 N por rueda trasera. Con 6000 N/cm: solo ~3 cm, cargado ~13 cm (de 20).
# (Fase 3, semi vacío: 1000 hacía tope y el semi "miraba el piso"; 2200 alcanzaba.)
REAR_AXLE = dict(AXLE_COMMON, spring_rate=6000.0, max_handbrake_torque=16000.0, max_steer_angle=0.0)
# Volante simulado (ver FTruckSteeringSpec): valores ajustados por el usuario (2026-10-14).
STEERING = {"steering_wheel_max_angle": 900.0, "turn_rate_low_speed": 360.0, "turn_rate_high_speed": 720.0,
            "high_speed_kmh": 20.0, "return_rate_stopped": 100.0, "return_rate_moving": 900.0,
            "return_full_speed_kmh": 20.0}

# Geometría de cada rueda (va con la malla, no con el Spec): radio, ancho, masa, tracción.
WHEEL_FRONT = {"wheel_radius": 52.2, "wheel_width": 29.5, "wheel_mass": 100.0,   # 295/80 R22.5
               "affected_by_steering": True, "affected_by_engine": False, "affected_by_brake": True}
WHEEL_REAR = {"wheel_radius": 52.2, "wheel_width": 63.5, "wheel_mass": 200.0,    # duales
              "affected_by_steering": False, "affected_by_engine": True, "affected_by_brake": True}
WHEEL_BONES = [("wheel_fl", "Front"), ("wheel_fr", "Front"), ("wheel_rl", "Rear"), ("wheel_rr", "Rear")]

# Puntos de entrada/salida sobre la mula (cm, relativos al origen: piso entre ejes).
DOOR_CENTER = (268.0, -130.0, 240.0)   # puerta del conductor, lado -Y
DOOR_HALF_SIZE = (42.0, 8.0, 95.0)
DRIVER_SEAT = (250.0, -62.0, 225.0)
CABIN_CAMERA = (10.0, 0.0, 60.0)       # relativa al asiento: ojos a ~2,85 m del piso
EXIT_POINT = (265.0, -200.0, 0.0)      # pies del personaje al bajar
ENGINE_SOUND = (210.0, 0.0, 100.0)     # motor: debajo de la cabina, entre los largueros
EXTERIOR_ARM = (0.0, 0.0, 300.0)
EXTERIOR_ARM_LENGTH = 1400.0

TRUCK_LOCATION = (-1600.0, 4300.0, 10.0)  # mismo lugar que el camión de cajas, 10 cm sobre el piso
TRUCK_YAW = 0.0

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def finish():
    unreal.SystemLibrary.quit_editor()


def fail(msg):
    unreal.log_error("TRUCKSETUP_ABORT: " + msg)
    finish()
    raise SystemExit(1)


def vec(t):
    return unreal.Vector(*t)


def key(name):
    k = unreal.Key()
    k.set_editor_property("key_name", name)
    return k


def apply_props(obj, props):
    """Carga un diccionario de propiedades. Ejemplo: apply_props(rueda, {"wheel_radius": 52.2})."""
    for name, value in props.items():
        obj.set_editor_property(name, value)


def rename_clean(asset, folder, new_name):
    """Renombra y repara referencias para no dejar redirectores (ver CLAUDE.md, trampas)."""
    if asset.get_name() == new_name:
        return eal.load_asset(f"{folder}/{new_name}")
    old_path = asset.get_path_name().split(".")[0]
    if not tools.rename_assets([unreal.AssetRenameData(asset=asset, new_package_path=folder, new_name=new_name)]):
        fail(f"no se pudo renombrar {asset.get_name()} a {new_name}")
    if eal.does_asset_exist(old_path):
        redirector = eal.load_asset(old_path)
        if redirector and redirector.get_class().get_name() == "ObjectRedirector":
            tools.fixup_referencers([redirector])
    return eal.load_asset(f"{folder}/{new_name}")


def new_blueprint(name, folder, parent_class):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_class)
    bp = tools.create_asset(name, folder, unreal.Blueprint, factory)
    if bp is None:
        fail(f"no se pudo crear {name}")
    return bp, unreal.get_default_object(bp.generated_class())


# --- 0. Retirar el camión de cajas -------------------------------------------------------
if eal.does_asset_exist(f"{MULE}/BP_TruckMule"):
    fail("BP_TruckMule ya existe; borralo a mano si querés regenerarlo")
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
for actor in actors.get_all_level_actors():
    if actor.get_class().get_name() == "BP_TruckProto_C":
        unreal.log(f"TRUCKSETUP: se quita {actor.get_actor_label()} del mapa")
        actors.destroy_actor(actor)
if eal.does_asset_exist(PROTO_BP):
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    refs = [str(r) for r in reg.get_referencers(PROTO_BP, unreal.AssetRegistryDependencyOptions()) or []]
    refs = [r for r in refs if r != MAP_PATH]
    if refs:
        fail(f"BP_TruckProto todavía se usa en: {refs}")
    level_editor.save_current_level()
    eal.delete_asset(PROTO_BP)
    unreal.log("TRUCKSETUP: BP_TruckProto borrado")

# --- 1. Controles de manejo ----------------------------------------------------------------
def get_or_create_action(name, value_type):
    path = f"{ACTIONS}/{name}"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    action = tools.create_asset(name, ACTIONS, unreal.InputAction, unreal.InputAction_Factory())
    action.set_editor_property("value_type", value_type)
    eal.save_loaded_asset(action, only_if_is_dirty=False)
    return action


AXIS = unreal.InputActionValueType.AXIS1D
ia_throttle = get_or_create_action("IA_Throttle", AXIS)
ia_brake = get_or_create_action("IA_Brake", AXIS)
ia_steering = get_or_create_action("IA_Steering", AXIS)
ia_handbrake = get_or_create_action("IA_Handbrake", unreal.InputActionValueType.BOOLEAN)
ia_engine = get_or_create_action("IA_EngineToggle", unreal.InputActionValueType.BOOLEAN)
ia_shift_up = get_or_create_action("IA_ShiftUp", unreal.InputActionValueType.BOOLEAN)
ia_shift_down = get_or_create_action("IA_ShiftDown", unreal.InputActionValueType.BOOLEAN)
ia_couple = get_or_create_action("IA_Couple", unreal.InputActionValueType.BOOLEAN)

imc = eal.load_asset(f"{CONTEXTS}/IMC_Vehicle")
wanted = [(ia_throttle, "W", False), (ia_brake, "S", False), (ia_steering, "D", False),
          (ia_steering, "A", True), (ia_handbrake, "SpaceBar", False),
          (ia_throttle, "Gamepad_RightTriggerAxis", False), (ia_brake, "Gamepad_LeftTriggerAxis", False),
          (ia_steering, "Gamepad_LeftX", False),
          (ia_engine, "E", False), (ia_shift_up, "LeftShift", False), (ia_shift_down, "LeftControl", False),
          (ia_shift_up, "Gamepad_RightShoulder", False), (ia_shift_down, "Gamepad_LeftShoulder", False),
          (ia_couple, "J", False)]
existing = {(m.get_editor_property("action").get_name() if m.get_editor_property("action") else None,
             str(m.get_editor_property("key").get_editor_property("key_name")))
            for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")}
imc.modify()
for action, key_name, _ in wanted:
    if (action.get_name(), key_name) not in existing:
        imc.map_key(action, key(key_name))
# A = dirección hacia la izquierda: mismo eje que D, pero invertido (modificador Negate).
# Python no puede editar modificadores: lo hace la librería de editor (C++).
if not unreal.VehicleSetupLibrary.map_key_negated(imc, ia_steering, "A"):
    fail("no se pudo mapear A con Negate")
eal.save_loaded_asset(imc, only_if_is_dirty=False)

# --- 2. Physics Asset: un solo cuerpo (caja del chasis) en "root" --------------------------
skm = eal.load_asset(f"{MULE}/SKM_TruckMule")
phys = skm.get_editor_property("physics_asset")
if phys is None and eal.does_asset_exist(f"{MULE}/PHYS_TruckMule"):
    phys = eal.load_asset(f"{MULE}/PHYS_TruckMule")  # quedó de una corrida anterior
if phys is None:
    phys = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).create_physics_asset(skm, True, 0)
    if phys is None:
        fail("no se pudo crear el Physics Asset")
phys = rename_clean(phys, MULE, "PHYS_TruckMule")
if not unreal.VehicleSetupLibrary.keep_only_body(phys, "root"):
    fail("el Physics Asset no tiene cuerpo en 'root'")
# Python no puede leer la lista de cuerpos: se pide el de "root" a la librería de editor.
body = unreal.VehicleSetupLibrary.find_body_setup(phys, "root")
def make_box(data):
    """Caja de colisión. x/y/z son medidas TOTALES (volumen = x*y*z), relativas al hueso root."""
    b = unreal.KBoxElem()
    b.set_editor_property("center", vec(data["center"]))
    b.set_editor_property("x", data["size"][0])
    b.set_editor_property("y", data["size"][1])
    b.set_editor_property("z", data["size"][2])
    return b


agg = body.get_editor_property("agg_geom")
for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
    agg.set_editor_property(elems, [])
agg.set_editor_property("box_elems", [make_box(CAB_BOX), make_box(FRAME_BOX)])
body.set_editor_property("agg_geom", agg)
phys.modify()
skm.modify()
skm.set_editor_property("physics_asset", phys)

# --- 3. Ruedas ---------------------------------------------------------------------------
wheel_classes = {}
for suffix, props in (("Front", WHEEL_FRONT), ("Rear", WHEEL_REAR)):
    wbp, wcdo = new_blueprint(f"BP_TruckMule_Wheel{suffix}", MULE, unreal.ChaosVehicleWheel)
    apply_props(wcdo, props)
    wheel_classes[suffix] = wbp.generated_class()

# --- 4. BP_TruckMule ---------------------------------------------------------------------
# Curva de par (CSV -> Curve_Engine_Torque_Mule).
torque_asset = f"{CURVES}/Curve_Engine_Torque_Mule"
if not eal.does_asset_exist(torque_asset):
    csv_factory = unreal.CSVImportFactory()
    settings = csv_factory.get_editor_property("automated_import_settings")
    settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_CURVE_FLOAT)
    settings.set_editor_property("import_curve_interp_mode", unreal.RichCurveInterpMode.RCIM_LINEAR)
    csv_factory.set_editor_property("automated_import_settings", settings)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", unreal.Paths.project_dir() + TORQUE_CSV)
    task.set_editor_property("destination_path", CURVES)
    task.set_editor_property("destination_name", "Curve_Engine_Torque_Mule")
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("factory", csv_factory)
    tools.import_asset_tasks([task])
torque = eal.load_asset(torque_asset)
if torque is None:
    fail(f"no se pudo importar {TORQUE_CSV}")

# Data Asset DA_Truck_Mule: todos los números del camión.
spec_path = f"{SPEC_DIR}/DA_Truck_Mule"
# Si ya existe NO se pisa: el Data Asset es la fuente de verdad y el usuario lo ajusta en el
# editor. Los valores de arriba son solo los iniciales para crearlo desde cero.
spec = eal.load_asset(spec_path)
if spec is None:
    da_factory = unreal.DataAssetFactory()
    da_factory.set_editor_property("data_asset_class", unreal.TruckSpec)
    spec = tools.create_asset("DA_Truck_Mule", SPEC_DIR, unreal.TruckSpec, da_factory)
    for name, value in SPEC.items():
        spec.set_editor_property(name, vec(value) if name == "center_of_mass" else value)
    for prop, data, struct in (("front_axle", FRONT_AXLE, unreal.TruckAxleSpec),
                               ("rear_axle", REAR_AXLE, unreal.TruckAxleSpec),
                               ("steering", STEERING, unreal.TruckSteeringSpec)):
        value = struct()
        apply_props(value, data)
        spec.set_editor_property(prop, value)
else:
    unreal.log("TRUCKSETUP: DA_Truck_Mule ya existe: se respetan sus valores")
if spec.get_editor_property("torque_curve") is None:
    spec.set_editor_property("torque_curve", torque)
spec.modify()
eal.save_loaded_asset(spec, only_if_is_dirty=False)

# BP_TruckBase: padre común de TODOS los camiones, con los controles ya asignados. Un camión
# nuevo hereda de él y solo agrega malla, Spec, ruedas y puntos de puerta/asiento.
BASE_DIR = "/Game/ArgenTruck/Vehicles/Base"
base_bp = eal.load_asset(f"{BASE_DIR}/BP_TruckBase")
if base_bp is None:
    base_bp, base_cdo = new_blueprint("BP_TruckBase", BASE_DIR, unreal.load_class(None, "/Script/ArgenTruck.TruckVehicle"))
else:
    base_cdo = unreal.get_default_object(base_bp.generated_class())
for prop, path in (("mouse_look_action", "IA_MouseLook"), ("look_action", "IA_Look"),
                   ("exit_action", "IA_ExitVehicle"), ("toggle_camera_action", "IA_ToggleCamera"),
                   ("throttle_action", "IA_Throttle"), ("brake_action", "IA_Brake"),
                   ("steering_action", "IA_Steering"), ("handbrake_action", "IA_Handbrake"),
                   ("engine_action", "IA_EngineToggle"), ("shift_up_action", "IA_ShiftUp"),
                   ("shift_down_action", "IA_ShiftDown"), ("couple_action", "IA_Couple")):
    base_cdo.set_editor_property(prop, eal.load_asset(f"{ACTIONS}/{path}"))
base_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(base_bp)
eal.save_loaded_asset(base_bp, only_if_is_dirty=False)

bp, cdo = new_blueprint("BP_TruckMule", MULE, base_bp.generated_class())
cdo.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", skm)
cdo.set_editor_property("spec", spec)

move = cdo.get_editor_property("vehicle_movement_component")
apply_props(move, {
    "chassis_width": CHASSIS_BOX["size"][1],
    "chassis_height": CHASSIS_BOX["size"][2],
})

setups = []
for bone, suffix in WHEEL_BONES:
    s = unreal.ChaosWheelSetup()
    s.set_editor_property("wheel_class", wheel_classes[suffix])
    s.set_editor_property("bone_name", bone)
    setups.append(s)
move.set_editor_property("wheel_setups", setups)

# Motor, caja, masa y centro de masa NO se escriben acá: los aplica UTruckMovementComponent
# desde DA_Truck_Mule al dar Play. El diferencial (tracción trasera) sí es del Blueprint.
diff = move.get_editor_property("differential_setup")
diff.set_editor_property("differential_type", unreal.VehicleDifferential.REAR_WHEEL_DRIVE)
move.set_editor_property("differential_setup", diff)

door = cdo.get_editor_property("door_interaction")
door.set_editor_property("relative_location", vec(DOOR_CENTER))
door.set_editor_property("box_extent", vec(DOOR_HALF_SIZE))
cdo.get_editor_property("driver_seat").set_editor_property("relative_location", vec(DRIVER_SEAT))
cdo.get_editor_property("cabin_camera").set_editor_property("relative_location", vec(CABIN_CAMERA))
cdo.get_editor_property("exit_point").set_editor_property("relative_location", vec(EXIT_POINT))
cdo.get_editor_property("engine_sound").set_editor_property("relative_location", vec(ENGINE_SOUND))
cdo.get_editor_property("fifth_wheel").set_editor_property("relative_location", vec(FIFTH_WHEEL))
arm = cdo.get_editor_property("exterior_spring_arm")
arm.set_editor_property("relative_location", vec(EXTERIOR_ARM))
arm.set_editor_property("target_arm_length", EXTERIOR_ARM_LENGTH)

# Los controles los hereda de BP_TruckBase.
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)

# Ejes del Spec -> clases de rueda (Chaos lee las ruedas de su clase).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_truck  # noqa: E402
for line in apply_spec_to_truck(bp):
    unreal.log(f"TRUCKSETUP: {line}")

# Guardar todo a la fuerza (ver trampas en CLAUDE.md).
for path in eal.list_assets(MULE, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

# --- 5. Estacionarlo en la playa ----------------------------------------------------------
truck = actors.spawn_actor_from_class(bp.generated_class(), vec(TRUCK_LOCATION), unreal.Rotator(pitch=0.0, yaw=TRUCK_YAW, roll=0.0))
truck.set_actor_label("Truck_Mule")
truck.set_folder_path("Gameplay/Vehicles")
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")

unreal.log("TRUCKSETUP_DONE (verificar con Tools/EditorPython/check_truck_mule_physics.py)")
finish()
