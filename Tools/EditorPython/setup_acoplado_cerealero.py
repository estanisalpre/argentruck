"""Arma el acoplado cerealero de 4 ejes (D-068) a partir de las mallas importadas (import_acoplado_cerealero.py).

  1. Pintura por acoplado: M_TrailerPaint_Body (barandas) y M_TrailerPaint_Tarp (lona) con el parámetro
     PaintColor (cada acoplado lo cambia jugando, desde DT_TrailerPaints); MI_TrailerPaint_Trim
     = barandas un 30 % más oscuras (parantes y herrajes). El BP los tiene por ranura (PaintMaterials: M_Body,
     M_BodyTrim y M_Tarp) y el acoplado los pone jugando con su color.
  2. DT_TrailerPaints desde SourceArt/Data/Vehicles/DT_TrailerPaints.csv (11 combinaciones de colores).
  3. Tren delantero (2 ejes): PHYS (una caja alrededor de los ejes y el plato: la lanza NO choca), rueda,
     DA_Trailer_AcopladoCerealeroDolly y BP_AcopladoCerealeroDolly con el ojo de la lanza.
  4. Caja: PHYS (carrocería + lona), rueda, DA_Trailer_AcopladoCerealero y BP_AcopladoCerealero con el plato,
     el tren delantero, la tabla de colores y los 3 carteles del nombre del dueño (costados y atrás de la lona).
Los Data Assets NO se pisan si existen (los ajusta el usuario). Puntos: AcopladoCerealero_points.json (Blender).

Suspensión pensada CARGADO (~25 t de grano): el tándem lleva ~18 t (45.000 N por rueda doble ->
4500 N/cm = 10 cm de 20) y el tren delantero ~16 t (40.000 N -> 4000 N/cm).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_acoplado_cerealero.py --gui
No sobrescribe: si BP_AcopladoCerealero ya existe, aborta (ACCEREALSETUP_ABORT).
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_vehicle  # noqa: E402

NAME = "AcopladoCerealero"
DEST = f"/Game/ArgenTruck/Vehicles/Trailers/{NAME}"
DOLLY_DEST = DEST + "/Dolly"
SPEC_DIR = "/Game/ArgenTruck/Data/Vehicles"
PAINT_DIR = "/Game/ArgenTruck/Vehicles/Trailers/Paint"
PROJECT = unreal.Paths.project_dir()
POINTS = os.path.join(PROJECT, "SourceArt", "Vehicles", "Trailers", NAME, f"{NAME}_points.json")
PAINTS_CSV = os.path.join(PROJECT, "SourceArt", "Data", "Vehicles", "DT_TrailerPaints.csv")
DEFAULT_OWNER_TEXT = "TRANSPORTE ARGENTRUCK"   # hasta que el jugador elija el suyo

AXLE_COMMON = {"spring_preload": 0.0, "damping_ratio": 0.8, "max_raise": 20.0, "max_drop": 15.0, "rollbar_scaling": 0.2,
               "cornering_stiffness": 5000.0, "friction_multiplier": 3.0, "max_brake_torque": 7000.0,
               "max_handbrake_torque": 12000.0, "max_steer_angle": 0.0}
BODY_SPEC = {"mass_kg": 4300.0, "center_of_mass": (-330.0, 0.0, 160.0), "drag_coefficient": 0.6,
             "cargo_center_of_mass": (-335.0, 0.0, 190.0)}
BODY_AXLE = dict(AXLE_COMMON, spring_rate=4500.0)
DOLLY_SPEC = {"mass_kg": 1500.0, "center_of_mass": (0.0, 0.0, 70.0), "drag_coefficient": 0.3}
DOLLY_AXLE = dict(AXLE_COMMON, spring_rate=4000.0)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("ACCEREALSETUP_ABORT: " + msg)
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


# --- 1. Pintura ------------------------------------------------------------------------------------
def paint_material(name, default_color, roughness, metallic):
    """Material pintable: Base Color = PaintColor x Shade. Cada acoplado le pone su color jugando (material
    dinámico, ATrailerVehicle::ApplyLook). Ejemplo: M_TrailerPaint_Tarp con PaintColor = la lona."""
    path = f"{PAINT_DIR}/{name}"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mat = tools.create_asset(name, PAINT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    # Usos ANTES de guardar (si no, jugando sale gris; ver trampas en CLAUDE.md).
    mat.set_editor_property("used_with_skeletal_mesh", True)
    color = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, -100)
    color.set_editor_property("parameter_name", "PaintColor")
    color.set_editor_property("default_value", unreal.LinearColor(*default_color, 1.0))
    shade = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 150)
    shade.set_editor_property("parameter_name", "Shade")
    shade.set_editor_property("default_value", 1.0)
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 0)
    mel.connect_material_expressions(color, "", mul, "A")
    mel.connect_material_expressions(shade, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for prop, pname, value, y in ((unreal.MaterialProperty.MP_ROUGHNESS, "Roughness", roughness, 300),
                                  (unreal.MaterialProperty.MP_METALLIC, "Metallic", metallic, 420)):
        p = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, y)
        p.set_editor_property("parameter_name", pname)
        p.set_editor_property("default_value", value)
        mel.connect_material_property(p, "", prop)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def trim_instance(body_mat):
    path = f"{PAINT_DIR}/MI_TrailerPaint_Trim"
    mi = eal.load_asset(path) or tools.create_asset("MI_TrailerPaint_Trim", PAINT_DIR, unreal.MaterialInstanceConstant,
                                                    unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, body_mat)
    mel.set_material_instance_scalar_parameter_value(mi, "Shade", 0.7)
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def import_paints():
    factory = unreal.CSVImportFactory()
    settings = factory.get_editor_property("automated_import_settings")
    settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_DATA_TABLE)
    settings.set_editor_property("import_row_struct", unreal.TrailerPaint.static_struct())
    factory.set_editor_property("automated_import_settings", settings)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", PAINTS_CSV)
    task.set_editor_property("destination_path", SPEC_DIR)
    task.set_editor_property("destination_name", "DT_TrailerPaints")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("factory", factory)
    tools.import_asset_tasks([task])
    table = eal.load_asset(f"{SPEC_DIR}/DT_TrailerPaints")
    if table is None:
        fail("no se pudo importar DT_TrailerPaints")
    rows = unreal.DataTableFunctionLibrary.get_data_table_row_names(table)
    unreal.log(f"ACCEREALSETUP: DT_TrailerPaints con {len(rows)} combinaciones: {[str(r) for r in rows]}")
    return table


# --- 2. Física y Blueprints (igual que setup_acoplado.py, D-057) --------------------------------------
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
        unreal.log(f"ACCEREALSETUP: {name} ya existe: se respetan sus valores")
    spec.modify()
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    return spec


def wheel_class(name, folder, radius, width):
    wbp, wcdo = new_blueprint(name, folder, unreal.ChaosVehicleWheel)
    for prop, value in {"wheel_radius": radius, "wheel_width": width, "wheel_mass": 160.0, "affected_by_steering": False,
                        "affected_by_engine": False, "affected_by_brake": True}.items():
        wcdo.set_editor_property(prop, value)
    return wbp.generated_class()


def setup_vehicle(cdo, skm, spec, wheel_cls, bones, box):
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


def place_owner_texts(cdo, text):
    """Los 3 carteles del nombre del dueño, mirando hacia afuera de la lona.
    Un cartel de texto se lee desde su +X: izquierda (-Y) = giro -90°, derecha = +90°, atrás = 180°."""
    for prop, key, yaw in (("owner_text_left", "left", -90.0), ("owner_text_right", "right", 90.0),
                           ("owner_text_back", "back", 180.0)):
        comp = cdo.get_editor_property(prop)
        comp.set_editor_property("relative_location", vec(text[key]))
        comp.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, yaw))
        comp.set_editor_property("world_size", text["height_cm"])
    cdo.set_editor_property("has_owner_text", True)
    cdo.set_editor_property("side_text_max_width", text["side_max_width_cm"])
    cdo.set_editor_property("back_text_max_width", text["back_max_width_cm"])


if eal.does_asset_exist(f"{DEST}/BP_{NAME}"):
    fail(f"BP_{NAME} ya existe; borrarlo (reset_acoplado_cerealero.py) para regenerarlo")
with open(POINTS, encoding="utf-8") as fh:
    P = json.load(fh)
skm_body = eal.load_asset(f"{DEST}/SKM_{NAME}")
skm_dolly = eal.load_asset(f"{DOLLY_DEST}/SKM_{NAME}Dolly")
if skm_body is None or skm_dolly is None:
    fail("faltan las mallas: correr import_acoplado_cerealero.py")
r, w = P["wheel_radius_cm"], P["dual_width_cm"]

# --- Pintura y colores --------------------------------------------------------------------------------
body_mat = paint_material("M_TrailerPaint_Body", (0.46, 0.015, 0.011), 0.45, 0.25)
tarp_mat = paint_material("M_TrailerPaint_Tarp", (0.014, 0.042, 0.195), 0.9, 0.0)
by_slot = {P["paint_slots"]["body"]: body_mat, P["paint_slots"]["trim"]: trim_instance(body_mat),
           P["paint_slots"]["tarp"]: tarp_mat}
paints = import_paints()

# --- Tren delantero -----------------------------------------------------------------------------------
physics_asset(skm_dolly, DOLLY_DEST, f"PHYS_{NAME}Dolly", [P["dolly_box"]])
dolly_spec = trailer_spec(f"DA_Trailer_{NAME}Dolly", DOLLY_SPEC, DOLLY_AXLE)
dolly_wheel = wheel_class(f"BP_{NAME}Dolly_Wheel", DOLLY_DEST, r, w)
dolly_bp, dolly_cdo = new_blueprint(f"BP_{NAME}Dolly", DOLLY_DEST, unreal.load_class(None, "/Script/ArgenTruck.TrailerDolly"))
setup_vehicle(dolly_cdo, skm_dolly, dolly_spec, dolly_wheel, ["wheel_1l", "wheel_1r", "wheel_2l", "wheel_2r"], P["dolly_box"])
dolly_cdo.get_editor_property("drawbar_eye").set_editor_property("relative_location", vec(P["drawbar_eye"]))
dolly_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(dolly_bp)
for line in apply_spec_to_vehicle(dolly_bp):
    unreal.log(f"ACCEREALSETUP: {line}")
for path in eal.list_assets(DOLLY_DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

# --- Caja ---------------------------------------------------------------------------------------------
physics_asset(skm_body, DEST, f"PHYS_{NAME}", [P["body_box"]])
body_spec = trailer_spec(f"DA_Trailer_{NAME}", BODY_SPEC, BODY_AXLE)
body_wheel = wheel_class(f"BP_{NAME}_Wheel", DEST, r, w)
bp, cdo = new_blueprint(f"BP_{NAME}", DEST, unreal.load_class(None, "/Script/ArgenTruck.TrailerVehicle"))
setup_vehicle(cdo, skm_body, body_spec, body_wheel, ["wheel_3l", "wheel_3r", "wheel_4l", "wheel_4r"], P["body_box"])
cdo.get_editor_property("kingpin_point").set_editor_property("relative_location", vec(P["turntable"]))
cdo.set_editor_property("dolly_class", dolly_bp.generated_class())
cdo.set_editor_property("legs_shape_index", -1)
cdo.set_editor_property("kind_name", unreal.Text("acoplado"))
cdo.set_editor_property("paint_table", paints)
# Material pintable de cada ranura (lo pone el acoplado jugando; la malla conserva los importados).
cdo.set_editor_property("paint_materials", {unreal.Name(k): v for k, v in by_slot.items()})
cdo.set_editor_property("owner_text", unreal.Text(DEFAULT_OWNER_TEXT))
place_owner_texts(cdo, P["text"])
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
for line in apply_spec_to_vehicle(bp):
    unreal.log(f"ACCEREALSETUP: {line}")
for path in eal.list_assets(DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

unreal.log("ACCEREALSETUP_DONE")
unreal.SystemLibrary.quit_editor()
