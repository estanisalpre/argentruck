"""Modelos del tránsito en Unreal (Fase 8; D-062): importa los vehículos de SourceArt/Traffic/<Id>/ y los
suma al tránsito.

Para cada modelo de MODELS (los arma Tools/Blender/import_traffic_model.py o los scripts de Blender propios):
  1. Importa SM_TV_<Id>.fbx (carrocería) y SM_TV_<Id>_Wheel.fbx (rueda izquierda), con Nanite (muchos
     triángulos, sin detalles chicos de texto) y los colores de los vértices.
  2. Materiales por ranura: Paint (el color lo elige cada vehículo), Trim (plásticos y gomas), Metal
     (llantas, barras), Glass (vidrios: opacos y oscuros, Nanite no tiene transparencias), Lights.
  3. Colisión: la caja del .mesh.json (más simple que la malla: choca con el jugador).
  4. DA_TV_<Id>: tipo, tamaño, manejo y ruedas (centros y radio del .mesh.json), y lo agrega a DA_Traffic.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_traffic_models.py --gui
"""
import json
import os

import unreal

ROOT = unreal.Paths.project_dir()
SRC = os.path.join(ROOT, "SourceArt", "Traffic")
BASE = "/Game/ArgenTruck/Vehicles/Traffic"
MESH_DIR = f"{BASE}/Meshes"
MAT_DIR = f"{BASE}/Materials"
DATA_DIR = "/Game/ArgenTruck/Data/Traffic"
MAT_VERSION = "2"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

# (Id, tipo, color de pintura lineal, acelera, frena normal, frena máx., máx. km/h, costado, seguir s, quieto m,
#  peso en ruta, peso en pueblos). Supuestos de diseño (camioneta: como un auto, un poco más pesada).
MODELS = [
    ("PICKUP_01", unreal.TrafficVehicleKind.PICKUP, (0.11, 0.115, 0.125), 1.8, 2.2, 7.0, 160.0, 2.3, 1.5, 3.0, 6.0, 5.0),
]
KIND_NAME = {unreal.TrafficVehicleKind.PICKUP: "Pickup", unreal.TrafficVehicleKind.CAR: "Car", unreal.TrafficVehicleKind.VAN: "Van",
             unreal.TrafficVehicleKind.TRUCK: "Truck", unreal.TrafficVehicleKind.MOTO: "Moto", unreal.TrafficVehicleKind.BUS: "Bus"}


def fail(msg):
    unreal.log_error("TRAFFICMODELS_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def new_material(name):
    """Material nuevo (o None si ya existe con esta versión)."""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
        if eal.get_metadata_tag(mat, "TrafficMatVersion") == MAT_VERSION:
            return None
        eal.delete_asset(path)
    return tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def finish_material(mat):
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "TrafficMatVersion", MAT_VERSION)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)


def const(mat, value, x, y):
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    c.set_editor_property("r", value)
    return c


def ensure_materials():
    """M_TV_Paint/Trim/Metal/Glass/Lights. Ejemplo: Paint toma el color de cada vehículo (Custom Primitive Data 0..2)."""
    m = new_material("M_TV_Paint")
    if m:
        p = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 0)
        p.set_editor_property("parameter_name", "PaintColor")
        p.set_editor_property("use_custom_primitive_data", True)
        p.set_editor_property("primitive_data_index", 0)
        p.set_editor_property("default_value", unreal.LinearColor(0.11, 0.115, 0.125, 1.0))
        mel.connect_material_property(p, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(const(m, 0.25, -300, 150), "", unreal.MaterialProperty.MP_METALLIC)
        mel.connect_material_property(const(m, 0.38, -300, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
        finish_material(m)
    for name, metallic, rough in (("M_TV_Trim", 0.0, 0.7), ("M_TV_Metal", 0.85, 0.3), ("M_TV_Lights", 0.0, 0.15)):
        m = new_material(name)
        if m:
            vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -500, 0)
            mel.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)
            mel.connect_material_property(const(m, metallic, -300, 150), "", unreal.MaterialProperty.MP_METALLIC)
            mel.connect_material_property(const(m, rough, -300, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
            finish_material(m)
    m = new_material("M_TV_Glass")
    if m:
        c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 0)
        c.set_editor_property("constant", unreal.LinearColor(0.01, 0.012, 0.015, 1.0))
        mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(const(m, 0.05, -300, 150), "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(const(m, 1.0, -300, 250), "", unreal.MaterialProperty.MP_SPECULAR)
        finish_material(m)
    return {k: eal.load_asset(f"{MAT_DIR}/M_TV_{k}") for k in ("Paint", "Trim", "Metal", "Glass", "Lights")}


def import_mesh(fbx, name, mats):
    path = f"{MESH_DIR}/{name}"
    asset_file = os.path.join(ROOT, "Content", "ArgenTruck", "Vehicles", "Traffic", "Meshes", name + ".uasset")
    if not eal.does_asset_exist(path) or os.path.getmtime(fbx) > os.path.getmtime(asset_file):
        options = unreal.FbxImportUI()
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        data = options.static_mesh_import_data
        data.set_editor_property("auto_generate_collision", False)
        data.set_editor_property("generate_lightmap_u_vs", False)
        data.set_editor_property("combine_meshes", True)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)   # las suaves de Blender
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", fbx)
        task.set_editor_property("destination_path", MESH_DIR)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("options", options)
        tools.import_asset_tasks([task])
    mesh = eal.load_asset(path)
    if mesh is None:
        fail(f"no se importó {name}")
    mesh.modify()
    slots = mesh.get_editor_property("static_materials")
    for i, slot in enumerate(slots):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        key = next((k for k in mats if slot_name.startswith(k)), None)
        if key:
            slot.set_editor_property("material_interface", mats[key])
            slots[i] = slot
    mesh.set_editor_property("static_materials", slots)
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = True
    mesh.set_editor_property("nanite_settings", nanite)
    return mesh


def apply_collision(mesh, boxes):
    """Caja(s) de colisión del .mesh.json (sin colisión compleja: más barato y más estable)."""
    if mesh.get_editor_property("body_setup") is None:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    body = mesh.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
        agg.set_editor_property(elems, [])
    out = []
    for b in boxes:
        k = unreal.KBoxElem()
        k.set_editor_property("center", unreal.Vector(*b["center"]))
        k.set_editor_property("x", b["size"][0])
        k.set_editor_property("y", b["size"][1])
        k.set_editor_property("z", b["size"][2])
        out.append(k)
    agg.set_editor_property("box_elems", out)
    body.set_editor_property("agg_geom", agg)
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)


mats = ensure_materials()
traffic = eal.load_asset(f"{DATA_DIR}/DA_Traffic")
if traffic is None:
    fail("falta DA_Traffic (correr setup_traffic.py)")
specs = list(traffic.get_editor_property("vehicles"))
for model_id, kind, color, acc, comfort, brake, vmax, lateral, headway, gap, weight, weight_town in MODELS:
    folder = os.path.join(SRC, model_id)
    info = json.load(open(os.path.join(folder, f"SM_TV_{model_id}.mesh.json"), encoding="utf-8"))
    body = import_mesh(os.path.join(folder, f"SM_TV_{model_id}.fbx"), f"SM_TV_{model_id}", mats)
    wheel = import_mesh(os.path.join(folder, f"SM_TV_{model_id}_Wheel.fbx"), f"SM_TV_{model_id}_Wheel", mats)
    apply_collision(body, info["boxes"])
    for m in (body, wheel):
        eal.save_loaded_asset(m, only_if_is_dirty=False)
    name = f"DA_TV_{model_id}"
    spec = eal.load_asset(f"{DATA_DIR}/{name}")
    if spec is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.TrafficVehicleSpec)
        spec = tools.create_asset(name, DATA_DIR, unreal.TrafficVehicleSpec, factory)
    spec.modify()
    for prop, value in (("kind", kind), ("size_m", unreal.Vector(*info["size_m"])), ("max_accel", acc), ("comfort_decel", comfort),
                        ("max_decel", brake), ("max_speed_kmh", vmax), ("lateral_accel", lateral), ("time_headway", headway),
                        ("min_gap_m", gap), ("weight", weight), ("weight_town", weight_town), ("mesh", body),
                        ("stretch_mesh", False), ("color", unreal.LinearColor(*color, 1.0)), ("wheel_mesh", wheel),
                        ("wheel_offsets", [unreal.Vector(*w) for w in info["wheels"]]), ("wheel_radius", info["wheel_radius_cm"])):
        spec.set_editor_property(prop, value)
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    if not any(s and s.get_name() == name for s in specs):
        specs.append(spec)
    unreal.log(f"TRAFFICMODELS {model_id}: {info['size_m']} m, {info['triangles']} triángulos (Nanite), "
               f"{len(info['wheels'])} ruedas de {info['wheel_radius_cm']} cm")
traffic.modify()
traffic.set_editor_property("vehicles", specs)
eal.save_loaded_asset(traffic, only_if_is_dirty=False)
unreal.log(f"TRAFFICMODELS_DONE {len(MODELS)} modelos; DA_Traffic con {len(specs)} tipos")
unreal.SystemLibrary.quit_editor()
