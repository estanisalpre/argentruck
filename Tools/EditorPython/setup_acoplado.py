"""Arma el acoplado de 3 ejes (D-057) a partir de las mallas importadas (import_acoplado.py).

  1. Tren delantero: PHYS_AcopladoDolly (una caja alrededor del eje y el plato: la lanza NO choca),
     BP_AcopladoDolly_Wheel, DA_Trailer_AcopladoDolly y BP_AcopladoDolly (hijo de ATrailerDolly) con
     el ojo de la lanza (DrawbarEye).
  2. Caja: PHYS_Acoplado (una caja: carrocería + lona), BP_Acoplado_Wheel, DA_Trailer_Acoplado y
     BP_Acoplado (hijo de ATrailerVehicle) con el centro del plato (KingpinPoint), DollyClass =
     BP_AcopladoDolly, sin patas y nombrado "acoplado" en los mensajes.
Los Data Assets NO se pisan si existen (los ajusta el usuario). Puntos y cajas de colisión:
SourceArt/Vehicles/Trailers/Acoplado/Acoplado_points.json (Blender).

Suspensión pensada para el acoplado CARGADO (~18 t): el tándem lleva ~12 t (30.000 N por rueda ->
3000 N/cm = 10 cm de 20); el tren delantero ~10 t (51.000 N por rueda -> 5000 N/cm = 10 cm).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_acoplado.py --gui
No sobrescribe: si BP_Acoplado ya existe, aborta (ACOPLADOSETUP_ABORT).
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_vehicle  # noqa: E402

DEST = "/Game/ArgenTruck/Vehicles/Trailers/Acoplado"
DOLLY_DEST = DEST + "/Dolly"
SPEC_DIR = "/Game/ArgenTruck/Data/Vehicles"
POINTS = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trailers", "Acoplado", "Acoplado_points.json")

AXLE_COMMON = {"spring_preload": 0.0, "damping_ratio": 0.8, "max_raise": 20.0, "max_drop": 15.0, "rollbar_scaling": 0.2,
               "cornering_stiffness": 5000.0, "friction_multiplier": 3.0, "max_brake_torque": 7000.0,
               "max_handbrake_torque": 12000.0, "max_steer_angle": 0.0}
BODY_SPEC = {"mass_kg": 3800.0, "center_of_mass": (-300.0, 0.0, 160.0), "drag_coefficient": 0.6,
             "cargo_center_of_mass": (-335.0, 0.0, 200.0)}
BODY_AXLE = dict(AXLE_COMMON, spring_rate=3000.0)
DOLLY_SPEC = {"mass_kg": 900.0, "center_of_mass": (0.0, 0.0, 70.0), "drag_coefficient": 0.3}
DOLLY_AXLE = dict(AXLE_COMMON, spring_rate=5000.0)

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("ACOPLADOSETUP_ABORT: " + msg)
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
    b = unreal.KBoxElem()
    b.set_editor_property("center", vec(data["center"]))
    b.set_editor_property("x", data["size"][0])
    b.set_editor_property("y", data["size"][1])
    b.set_editor_property("z", data["size"][2])
    return b


def physics_asset(skm, folder, name, boxes):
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
        fail(f"{name}: no tiene cuerpo en 'root'")
    body = unreal.VehicleSetupLibrary.find_body_setup(phys, "root")
    agg = body.get_editor_property("agg_geom")
    for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
        agg.set_editor_property(elems, [])
    agg.set_editor_property("box_elems", [make_box(b) for b in boxes])
    body.set_editor_property("agg_geom", agg)
    phys.modify()
    skm.modify()
    skm.set_editor_property("physics_asset", phys)


def trailer_spec(name, data, axle):
    """DA_Trailer_* (UTrailerSpec); si existe se respeta."""
    spec = eal.load_asset(f"{SPEC_DIR}/{name}")
    if spec is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.TrailerSpec)
        spec = tools.create_asset(name, SPEC_DIR, unreal.TrailerSpec, factory)
        for prop, value in data.items():
            spec.set_editor_property(prop, vec(value) if isinstance(value, tuple) else value)
        a = unreal.TruckAxleSpec()
        for prop, value in axle.items():
            a.set_editor_property(prop, value)
        spec.set_editor_property("axle", a)
    else:
        unreal.log(f"ACOPLADOSETUP: {name} ya existe: se respetan sus valores")
    spec.modify()
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    return spec


def wheel_class(name, folder, radius, width):
    wbp, wcdo = new_blueprint(name, folder, unreal.ChaosVehicleWheel)
    for prop, value in {"wheel_radius": radius, "wheel_width": width, "wheel_mass": 160.0, "affected_by_steering": False,
                        "affected_by_engine": False, "affected_by_brake": True}.items():
        wcdo.set_editor_property(prop, value)
    return wbp.generated_class()


def setup_vehicle(bp, cdo, skm, spec, wheel_cls, bones, box):
    cdo.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", skm)
    cdo.set_editor_property("spec", spec)
    move = cdo.get_editor_property("vehicle_movement_component")
    move.set_editor_property("chassis_width", box["size"][1])
    move.set_editor_property("chassis_height", box["size"][2])
    setups = []
    for bone in bones:
        s = unreal.ChaosWheelSetup()
        s.set_editor_property("wheel_class", wheel_cls)
        s.set_editor_property("bone_name", bone)
        setups.append(s)
    move.set_editor_property("wheel_setups", setups)


if eal.does_asset_exist(f"{DEST}/BP_Acoplado"):
    fail("BP_Acoplado ya existe; borrarlo (reset_1114.py) para regenerarlo")
with open(POINTS, encoding="utf-8") as fh:
    P = json.load(fh)
skm_body = eal.load_asset(f"{DEST}/SKM_Acoplado")
skm_dolly = eal.load_asset(f"{DOLLY_DEST}/SKM_AcopladoDolly")
if skm_body is None or skm_dolly is None:
    fail("faltan las mallas: correr import_acoplado.py")
r, w = P["wheel_radius_cm"], P["dual_width_cm"]

# --- 1. Tren delantero ----------------------------------------------------------------------------
physics_asset(skm_dolly, DOLLY_DEST, "PHYS_AcopladoDolly", [P["dolly_box"]])
dolly_spec = trailer_spec("DA_Trailer_AcopladoDolly", DOLLY_SPEC, DOLLY_AXLE)
dolly_wheel = wheel_class("BP_AcopladoDolly_Wheel", DOLLY_DEST, r, w)
dolly_bp, dolly_cdo = new_blueprint("BP_AcopladoDolly", DOLLY_DEST, unreal.load_class(None, "/Script/ArgenTruck.TrailerDolly"))
setup_vehicle(dolly_bp, dolly_cdo, skm_dolly, dolly_spec, dolly_wheel, ["wheel_1l", "wheel_1r"], P["dolly_box"])
dolly_cdo.get_editor_property("drawbar_eye").set_editor_property("relative_location", vec(P["drawbar_eye"]))
dolly_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(dolly_bp)
for line in apply_spec_to_vehicle(dolly_bp):
    unreal.log(f"ACOPLADOSETUP: {line}")
for path in eal.list_assets(DOLLY_DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

# --- 2. Caja --------------------------------------------------------------------------------------
physics_asset(skm_body, DEST, "PHYS_Acoplado", [P["body_box"]])
body_spec = trailer_spec("DA_Trailer_Acoplado", BODY_SPEC, BODY_AXLE)
body_wheel = wheel_class("BP_Acoplado_Wheel", DEST, r, w)
bp, cdo = new_blueprint("BP_Acoplado", DEST, unreal.load_class(None, "/Script/ArgenTruck.TrailerVehicle"))
setup_vehicle(bp, cdo, skm_body, body_spec, body_wheel, ["wheel_2l", "wheel_2r", "wheel_3l", "wheel_3r"], P["body_box"])
cdo.get_editor_property("kingpin_point").set_editor_property("relative_location", vec(P["turntable"]))
cdo.set_editor_property("dolly_class", dolly_bp.generated_class())
cdo.set_editor_property("legs_shape_index", -1)
cdo.set_editor_property("kind_name", unreal.Text("acoplado"))
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
for line in apply_spec_to_vehicle(bp):
    unreal.log(f"ACOPLADOSETUP: {line}")
for path in eal.list_assets(DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

unreal.log("ACOPLADOSETUP_DONE")
unreal.SystemLibrary.quit_editor()
