"""Arma el camión 1114 manejable (D-057) a partir de la malla importada (import_truck_1114.py).

  1. PHYS_Truck1114: un cuerpo ("root") con DOS cajas: cabina + trompa, y caja cerealera.
  2. Ruedas: BP_Truck1114_WheelFront (dirección) y BP_Truck1114_WheelRear (tracción, duales).
  3. DA_Truck_1114 (UTruckSpec): motor OM 352 (130 CV DIN a 2800 rpm, 363 Nm a 2000), caja de 5
     marchas de la ficha (6,08 / 4,78 / 2,75 / 1,66 / 1,00), elásticos de hoja, tanque de 140 L y
     enganche con LANZA (juego vertical, ver D-057). Si ya existe NO se pisa (lo ajusta el usuario).
  4. BP_Truck1114 (hijo de BP_TruckBase: hereda los controles): malla, Spec, ruedas, puerta, asiento,
     cámara de cabina, bajada, sonido del motor y perno de enganche (componente FifthWheel). Los
     puntos salen de SourceArt/Vehicles/Trucks/T1114/Truck1114_points.json (Blender).
Los valores de manejo son un punto de partida para probar; se ajustan en DA_Truck_1114.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_truck_1114.py --gui
No sobrescribe: si BP_Truck1114 ya existe, aborta (TRUCK1114_ABORT).
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_truck  # noqa: E402

DEST = "/Game/ArgenTruck/Vehicles/Trucks/T1114"
SPEC_DIR = "/Game/ArgenTruck/Data/Vehicles"
BASE_BP = "/Game/ArgenTruck/Vehicles/Base/BP_TruckBase"
TORQUE_CSV = "SourceArt/Data/Vehicles/Curve_Engine_Torque_1114.csv"
POINTS = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trucks", "T1114", "Truck1114_points.json")

# --- Datos del Data Asset (solo si no existe) ----------------------------------------------------
SPEC = {
    "mass_kg": 5200.0,                       # chasis-cabina ~3,9 t + caja cerealera de madera
    "center_of_mass": (10.0, 0.0, 100.0),    # vacío, casi mitad y mitad entre los ejes
    "drag_coefficient": 0.8,
    "max_torque": 363.0,                     # 37 kgm DIN a 2000 rpm (ficha)
    "max_rpm": 2800.0,
    "idle_rpm": 650.0,
    "engine_brake_effect": 0.2,
    "engine_rev_up_moi": 6.0,                # motor chico: sube de vueltas más rápido que el de la mula
    "engine_rev_down_rate": 600.0,
    "automatic": False,
    "forward_gear_ratios": [6.08, 4.78, 2.75, 1.66, 1.00],
    "reverse_gear_ratios": [6.5],            # la ficha no la da: parecida a la 1ra
    "final_ratio": 6.0,                      # con 9.00-20, ~90 km/h en 5ta a 2800 rpm
    "change_up_rpm": 2500.0,
    "change_down_rpm": 1300.0,
    "gear_change_time": 0.8,
}
# Elásticos de hoja (rebotan más que la suspensión neumática de la mula).
AXLE_COMMON = {"spring_preload": 0.0, "damping_ratio": 0.7, "max_raise": 12.0, "max_drop": 10.0,
               "rollbar_scaling": 0.3, "cornering_stiffness": 5000.0, "friction_multiplier": 3.0,
               "max_brake_torque": 6000.0}
FRONT_AXLE = dict(AXLE_COMMON, spring_rate=2600.0, max_handbrake_torque=0.0, max_steer_angle=40.0)
REAR_AXLE = dict(AXLE_COMMON, spring_rate=3500.0, max_handbrake_torque=12000.0, max_steer_angle=0.0)
STEERING = {"steering_wheel_max_angle": 900.0, "turn_rate_low_speed": 360.0, "turn_rate_high_speed": 720.0,
            "high_speed_kmh": 20.0, "return_rate_stopped": 100.0, "return_rate_moving": 900.0,
            "return_full_speed_kmh": 20.0}
# Enganche con LANZA: el ojo puede quedar más arriba o abajo que el perno (la lanza se articula),
# la lanza gira mucho más que un semi y hay que acercarse bien en planta.
COUPLING = {"coupling_distance": 40.0, "coupling_height_tolerance": 45.0, "coupling_height_below": 45.0,
            "coupling_max_angle": 35.0, "max_uncouple_speed_kmh": 3.0, "articulation_max_pitch": 30.0,
            "articulation_max_roll": 10.0, "jackknife_angle": 80.0, "coupled_kingpin_lift": 0.0,
            "hitch_vertical_play": 40.0}
CAB = {"pitch_per_g": 1.5, "roll_per_g": 1.5, "max_pitch": 2.0, "max_roll": 2.0, "frequency": 2.0, "damping_ratio": 0.5}
FUEL = {"tank_liters": 140.0, "starting_liters": 100.0}

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("TRUCK1114_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def vec(t):
    return unreal.Vector(*t)


def apply_props(obj, props):
    for name, value in props.items():
        obj.set_editor_property(name, value)


def new_blueprint(name, folder, parent_class):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_class)
    bp = tools.create_asset(name, folder, unreal.Blueprint, factory)
    if bp is None:
        fail(f"no se pudo crear {name}")
    return bp, unreal.get_default_object(bp.generated_class())


def make_box(data):
    """Caja de colisión (medidas TOTALES, relativas al hueso root)."""
    b = unreal.KBoxElem()
    b.set_editor_property("center", vec(data["center"]))
    b.set_editor_property("x", data["size"][0])
    b.set_editor_property("y", data["size"][1])
    b.set_editor_property("z", data["size"][2])
    return b


def physics_asset(skm, folder, name, boxes):
    """Physics Asset con UN cuerpo en root y las cajas pedidas."""
    phys = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).create_physics_asset(skm, True, 0)
    if phys is None:
        fail("no se pudo crear el Physics Asset")
    if phys.get_name() != name:
        old_path = phys.get_path_name().split(".")[0]
        tools.rename_assets([unreal.AssetRenameData(asset=phys, new_package_path=folder, new_name=name)])
        if eal.does_asset_exist(old_path):
            redirector = eal.load_asset(old_path)
            if redirector and redirector.get_class().get_name() == "ObjectRedirector":
                tools.fixup_referencers([redirector])
        phys = eal.load_asset(f"{folder}/{name}")
    if not unreal.VehicleSetupLibrary.keep_only_body(phys, "root"):
        fail("el Physics Asset no tiene cuerpo en 'root'")
    body = unreal.VehicleSetupLibrary.find_body_setup(phys, "root")
    agg = body.get_editor_property("agg_geom")
    for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
        agg.set_editor_property(elems, [])
    agg.set_editor_property("box_elems", [make_box(b) for b in boxes])
    body.set_editor_property("agg_geom", agg)
    phys.modify()
    skm.modify()
    skm.set_editor_property("physics_asset", phys)
    return phys


def import_curve(csv, folder, name):
    path = f"{folder}/{name}"
    if not eal.does_asset_exist(path):
        factory = unreal.CSVImportFactory()
        settings = factory.get_editor_property("automated_import_settings")
        settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_CURVE_FLOAT)
        settings.set_editor_property("import_curve_interp_mode", unreal.RichCurveInterpMode.RCIM_LINEAR)
        factory.set_editor_property("automated_import_settings", settings)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", unreal.Paths.project_dir() + csv)
        task.set_editor_property("destination_path", folder)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("factory", factory)
        tools.import_asset_tasks([task])
    curve = eal.load_asset(path)
    if curve is None:
        fail(f"no se pudo importar {csv}")
    return curve


if eal.does_asset_exist(f"{DEST}/BP_Truck1114"):
    fail("BP_Truck1114 ya existe; borrarlo (reset_1114.py) para regenerarlo")
with open(POINTS, encoding="utf-8") as fh:
    P = json.load(fh)
skm = eal.load_asset(f"{DEST}/SKM_Truck1114")
if skm is None:
    fail("no existe SKM_Truck1114: correr import_truck_1114.py")

# --- 1. Física --------------------------------------------------------------------------------
physics_asset(skm, DEST, "PHYS_Truck1114", [P["cab_box"], P["cargo_box"]])

# --- 2. Ruedas ---------------------------------------------------------------------------------
r = P["wheel_radius_cm"]
wheel_classes = {}
for suffix, props in (("Front", {"wheel_radius": r, "wheel_width": P["tire_width_cm"], "wheel_mass": 80.0,
                                 "affected_by_steering": True, "affected_by_engine": False, "affected_by_brake": True}),
                      ("Rear", {"wheel_radius": r, "wheel_width": P["dual_width_cm"], "wheel_mass": 160.0,
                                "affected_by_steering": False, "affected_by_engine": True, "affected_by_brake": True})):
    wbp, wcdo = new_blueprint(f"BP_Truck1114_Wheel{suffix}", DEST, unreal.ChaosVehicleWheel)
    apply_props(wcdo, props)
    wheel_classes[suffix] = wbp.generated_class()

# --- 3. Data Asset -------------------------------------------------------------------------------
torque = import_curve(TORQUE_CSV, SPEC_DIR, "Curve_Engine_Torque_1114")
spec = eal.load_asset(f"{SPEC_DIR}/DA_Truck_1114")
if spec is None:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.TruckSpec)
    spec = tools.create_asset("DA_Truck_1114", SPEC_DIR, unreal.TruckSpec, factory)
    for name, value in SPEC.items():
        spec.set_editor_property(name, vec(value) if name == "center_of_mass" else value)
    for prop, data, struct in (("front_axle", FRONT_AXLE, unreal.TruckAxleSpec), ("rear_axle", REAR_AXLE, unreal.TruckAxleSpec),
                               ("steering", STEERING, unreal.TruckSteeringSpec), ("coupling", COUPLING, unreal.TruckCouplingSpec)):
        value = struct()
        apply_props(value, data)
        spec.set_editor_property(prop, value)
    cab = spec.get_editor_property("cab")
    apply_props(cab, CAB)
    spec.set_editor_property("cab", cab)
    fuel = spec.get_editor_property("fuel")
    apply_props(fuel, FUEL)
    spec.set_editor_property("fuel", fuel)
    spec.set_editor_property("torque_curve", torque)
else:
    unreal.log("TRUCK1114: DA_Truck_1114 ya existe: se respetan sus valores")
spec.modify()
eal.save_loaded_asset(spec, only_if_is_dirty=False)

# --- 4. Blueprint ---------------------------------------------------------------------------------
base_bp = eal.load_asset(BASE_BP)
if base_bp is None:
    fail("falta BP_TruckBase (lo crea setup_truck_mule.py)")
bp, cdo = new_blueprint("BP_Truck1114", DEST, base_bp.generated_class())
cdo.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", skm)
cdo.set_editor_property("spec", spec)
cdo.set_editor_property("steering_wheel_axis", vec(P["steering_wheel_axis"]))
move = cdo.get_editor_property("vehicle_movement_component")
move.set_editor_property("chassis_width", P["cargo_box"]["size"][1])
move.set_editor_property("chassis_height", P["cab_box"]["size"][2])
setups = []
for bone, suffix in (("wheel_fl", "Front"), ("wheel_fr", "Front"), ("wheel_rl", "Rear"), ("wheel_rr", "Rear")):
    s = unreal.ChaosWheelSetup()
    s.set_editor_property("wheel_class", wheel_classes[suffix])
    s.set_editor_property("bone_name", bone)
    setups.append(s)
move.set_editor_property("wheel_setups", setups)
diff = move.get_editor_property("differential_setup")
diff.set_editor_property("differential_type", unreal.VehicleDifferential.REAR_WHEEL_DRIVE)
move.set_editor_property("differential_setup", diff)

door = cdo.get_editor_property("door_interaction")
door.set_editor_property("relative_location", vec(P["door_center"]))
door.set_editor_property("box_extent", vec(P["door_half_size"]))
cdo.get_editor_property("driver_seat").set_editor_property("relative_location", vec(P["driver_seat"]))
cdo.get_editor_property("cabin_camera").set_editor_property("relative_location", vec(P["cabin_camera_offset"]))
cdo.get_editor_property("exit_point").set_editor_property("relative_location", vec(P["exit_point"]))
cdo.get_editor_property("engine_sound").set_editor_property("relative_location", vec(P["engine_sound"]))
cdo.get_editor_property("fifth_wheel").set_editor_property("relative_location", vec(P["hitch"]))   # perno de la lanza
arm = cdo.get_editor_property("exterior_spring_arm")
arm.set_editor_property("relative_location", vec((0.0, 0.0, 250.0)))
arm.set_editor_property("target_arm_length", 1200.0)
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
for line in apply_spec_to_truck(bp):
    unreal.log(f"TRUCK1114: {line}")
for path in eal.list_assets(DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

unreal.log("TRUCK1114_DONE")
unreal.SystemLibrary.quit_editor()
