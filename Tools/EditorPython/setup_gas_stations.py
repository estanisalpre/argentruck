"""Estaciones de servicio de marca en Unreal (D-056 / D-058), a partir de lo que exporta
Tools/Blender/make_gas_stations.py (SourceArt/GasStations).

  1. Materiales M_GS_Paint / M_GS_Metal / M_GS_Glass / M_GS_Emissive: el color sale de los
     VÉRTICES (una paleta pinta toda la estación). Se crean si no existen (--materials los rehace).
  2. Importa (o reimporta, si el FBX es más nuevo) las mallas: 9 estaciones + sus vidrios y, por
     marca, isla, surtidor y mostrador. Colisión y sockets: los del <malla>.mesh.json que escribe
     Blender (la importación de FBX de Unreal 5.8 no trae confiables los UCX_ ni los SOCKET_); la
     colisión simple se usa también para los rayos (las ruedas apoyan en el playón liso). SIN Nanite
     (su versión simplificada rompía logos y letras).
  3. Blueprints (World/GasStations/Blueprints):
       BP_FuelPump_<Marca>     hijo de BP_FuelPump (cobra el gasoil): isla y surtidor de la marca
       BP_ShopCounter_<Marca>  hijo de BP_ShopCounter (vende): el mostrador de la marca
       BP_GasStation_<ID>      hijo de AGasStation: la estación con sus surtidores, caja y precios
     Se actualizan si ya existen.
  4. L_Proto_Depot: una de cada marca junto a la ruta de pruebas (carpeta "GasStations"), para
     probarlas con el 1114. Se rehace en cada corrida.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_gas_stations.py --gui [--materials]
"""
import json
import os
import sys

import unreal

ROOT = unreal.Paths.project_dir()
SRC = os.path.join(ROOT, "SourceArt", "GasStations")
DATA = os.path.join(ROOT, "Tools", "Blender", "gas_stations.json")
BASE = "/Game/ArgenTruck/World/GasStations"
MAT_DIR, MESH_DIR, BP_DIR = f"{BASE}/Materials", f"{BASE}/Meshes", f"{BASE}/Blueprints"
PUMP_BP = "/Game/ArgenTruck/Gameplay/Economy/BP_FuelPump"
COUNTER_BP = "/Game/ArgenTruck/Gameplay/Economy/BP_ShopCounter"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
# Prueba en L_Proto_Depot: (estación, x de la ruta en m, lado). La ruta corre por y = 0 y su
# banquina termina a 6,15 m: lado norte = el lote hacia +Y (giro 180°), sur = hacia -Y.
PLACEMENTS = [("CPF_V1", -500.0, "north"), ("MAXION_V1", -500.0, "south"), ("BHELL_V3", 700.0, "north")]
ROAD_EDGE = 6.15

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("GASSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# --- 1. Materiales ----------------------------------------------------------------------------
def material(name, build):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path) and "--materials" not in sys.argv:
        return eal.load_asset(path)
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    color = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -600, 0)
    build(mat, color)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def constant(mat, value, x, y):
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    c.set_editor_property("r", value)
    return c


def build_paint(mat, color):
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(constant(mat, 0.6, -300, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)


def build_metal(mat, color):
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(constant(mat, 0.8, -300, 150), "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(constant(mat, 0.35, -300, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)


def build_glass(mat, color):
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(constant(mat, 0.3, -300, 150), "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(constant(mat, 0.05, -300, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)


def build_emissive(mat, color):
    """Carteles, LED y pantallas: brillan con su color. "Glow" = cuánto (ajustable en una instancia)."""
    glow = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 200)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 3.0)
    mult = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 100)
    mel.connect_material_expressions(color, "", mult, "A")
    mel.connect_material_expressions(glow, "", mult, "B")
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(mult, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decal_tools  # noqa: E402  (manchas, frenadas y asfalto: D-060)

DECALS = decal_tools.ensure_materials()
MATS = {"M_GS_Paint": material("M_GS_Paint", build_paint), "M_GS_Metal": material("M_GS_Metal", build_metal),
        "M_GS_Glass": material("M_GS_Glass", build_glass), "M_GS_Emissive": material("M_GS_Emissive", build_emissive),
        "M_GS_Asphalt": DECALS["asphalt"]}


# --- 2. Mallas ---------------------------------------------------------------------------------
def import_mesh(name, nanite):
    """Importa SourceArt/GasStations/<name>.fbx (si falta o si el FBX es más nuevo) y lo deja listo:
    materiales por ranura, colisión simple también para rayos, Nanite si corresponde."""
    fbx = os.path.join(SRC, name + ".fbx")
    if not os.path.isfile(fbx):
        fail(f"falta {fbx}: correr Tools/Blender/make_gas_stations.py")
    asset_file = os.path.join(ROOT, "Content", "ArgenTruck", "World", "GasStations", "Meshes", name + ".uasset")
    path = f"{MESH_DIR}/{name}"
    stale = os.path.isfile(asset_file) and os.path.getmtime(fbx) > os.path.getmtime(asset_file)
    if not eal.does_asset_exist(path) or stale:
        options = unreal.FbxImportUI()
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        data = options.static_mesh_import_data
        data.set_editor_property("auto_generate_collision", False)
        data.set_editor_property("one_convex_hull_per_ucx", True)
        data.set_editor_property("generate_lightmap_u_vs", False)
        data.set_editor_property("combine_meshes", True)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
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
    boxes = apply_mesh_json(mesh, os.path.join(SRC, name + ".mesh.json"))
    slots = mesh.get_editor_property("static_materials")
    for i, slot in enumerate(slots):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        key = next((k for k in MATS if slot_name.startswith(k)), None)
        if key:
            slot.set_editor_property("material_interface", MATS[key])
            slots[i] = slot
    mesh.set_editor_property("static_materials", slots)
    body = mesh.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX if boxes
                                 else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    settings = mesh.get_editor_property("nanite_settings")
    if settings.enabled != nanite:
        settings.enabled = nanite
        mesh.set_editor_property("nanite_settings", settings)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    return mesh, boxes


def apply_mesh_json(mesh, path):
    """Cajas de colisión y sockets de la malla, desde el JSON de Blender. Devuelve cuántas cajas.
    Sin JSON (los vidrios) la malla queda sin colisión."""
    if not os.path.isfile(path):
        return 0
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    body = mesh.get_editor_property("body_setup")
    if body is None and data["boxes"]:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
        body = mesh.get_editor_property("body_setup")
    if body is not None:
        agg = body.get_editor_property("agg_geom")
        for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
            agg.set_editor_property(elems, [])
        out = []
        for b in data["boxes"]:
            k = unreal.KBoxElem()
            k.set_editor_property("center", unreal.Vector(*b["center"]))
            k.set_editor_property("rotation", unreal.Rotator(roll=0.0, pitch=b["pitch"], yaw=b["yaw"]))
            k.set_editor_property("x", b["size"][0])
            k.set_editor_property("y", b["size"][1])
            k.set_editor_property("z", b["size"][2])
            out.append(k)
        agg.set_editor_property("box_elems", out)
        body.set_editor_property("agg_geom", agg)
    # Primero se borran TODOS (la importación puede agregar los suyos con otros nombres: aparecían
    # surtidores repetidos); después, los del JSON.
    removed = unreal.VehicleSetupLibrary.remove_all_static_mesh_sockets(mesh)
    if removed and removed != len(data["sockets"]):
        unreal.log(f"GASSETUP: {mesh.get_name()}: tenía {removed} sockets, quedan {len(data['sockets'])}")
    for sk in data["sockets"]:
        socket = unreal.StaticMeshSocket(mesh)
        socket.set_editor_property("socket_name", sk["name"])
        socket.set_editor_property("relative_location", unreal.Vector(*sk["location"]))
        socket.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=sk["yaw"]))
        mesh.add_socket(socket)
    return len(data["boxes"])


# --- 3. Blueprints -------------------------------------------------------------------------------
def blueprint(name, parent_class):
    """El Blueprint si existe (se actualiza) o uno nuevo hijo de parent_class."""
    path = f"{BP_DIR}/{name}"
    bp = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if bp is None:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", parent_class)
        bp = tools.create_asset(name, BP_DIR, unreal.Blueprint, factory)
        if bp is None:
            fail(f"no se pudo crear {name}")
    return bp, unreal.get_default_object(bp.generated_class())


def set_mesh(component, mesh, z=0.0):
    component.set_editor_property("static_mesh", mesh)
    component.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z))
    component.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
    component.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
    component.set_editor_property("override_materials", [])


def save_bp(bp):
    bp.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, only_if_is_dirty=False)


def hex_color(h):
    h = h.lstrip("#")
    return unreal.Color(r=int(h[0:2], 16), g=int(h[2:4], 16), b=int(h[4:6], 16), a=255)


with open(DATA, encoding="utf-8") as fh:
    data = json.load(fh)
island_h = data["defaults"]["island_height"] * 100.0
pump_parent = eal.load_blueprint_class(PUMP_BP)
counter_parent = eal.load_blueprint_class(COUNTER_BP)
if pump_parent is None or counter_parent is None:
    fail("faltan BP_FuelPump / BP_ShopCounter (los crea setup_service_station.py)")
brand_classes = {}
for key, brand in data["brands"].items():
    tag = brand["name"].upper()
    island, _ = import_mesh(f"SM_GS_{tag}_Island", False)
    dispenser, _ = import_mesh(f"SM_GS_{tag}_Dispenser", False)
    counter, _ = import_mesh(f"SM_GS_{tag}_Counter", False)   # tiene vidrio (vitrina): sin Nanite
    pbp, pcdo = blueprint(f"BP_FuelPump_{tag}", pump_parent)
    set_mesh(pcdo.get_editor_property("island"), island)
    set_mesh(pcdo.get_editor_property("dispenser"), dispenser, island_h)   # el surtidor va arriba de la isla
    save_bp(pbp)
    cbp, ccdo = blueprint(f"BP_ShopCounter_{tag}", counter_parent)
    set_mesh(ccdo.get_editor_property("counter"), counter)
    save_bp(cbp)
    brand_classes[key] = (pbp.generated_class(), cbp.generated_class(), hex_color(brand["palette"]["led"]))
    unreal.log(f"GASSETUP: marca {brand['name']}: BP_FuelPump_{tag}, BP_ShopCounter_{tag}")

station_class = unreal.load_class(None, "/Script/ArgenTruck.GasStation")
stations = {}
for v in data["variants"]:
    vid = v["id"]
    with open(os.path.join(SRC, vid + ".json"), encoding="utf-8") as fh:
        info = json.load(fh)
    # Sin Nanite: su versión simplificada se comía logos, letras y pantallas (salían como
    # triángulos rotos). Con ~50.000 triángulos por estación no hace falta.
    structure, convex = import_mesh(f"SM_GS_{vid}", False)
    glass, _ = import_mesh(f"SM_GS_{vid}_Glass", False)
    # Python no puede leer la lista de sockets: se busca cada uno de los que exportó Blender.
    missing = [sk["name"] for sk in info["sockets"] if structure.find_socket(sk["name"]) is None]
    if missing:
        fail(f"SM_GS_{vid}: no llegaron los sockets {missing[:5]}... (revisar la exportación)")
    sockets = len(info["sockets"])
    if convex != info["colliders"]:
        fail(f"SM_GS_{vid}: {convex} cajas de colisión de {info['colliders']}")
    pump_cls, counter_cls, led = brand_classes[v["brand"]]
    bp, cdo = blueprint(f"BP_GasStation_{vid}", station_class)
    cdo.get_editor_property("structure").set_editor_property("static_mesh", structure)
    cdo.get_editor_property("glass").set_editor_property("static_mesh", glass)
    cdo.set_editor_property("pump_class", pump_cls)
    cdo.set_editor_property("counter_class", counter_cls)
    cdo.set_editor_property("price_color", led)
    cdo.set_editor_property("oil_decal", DECALS["oil"])
    cdo.set_editor_property("skid_decal", DECALS["skid"])
    save_bp(bp)
    stations[vid] = bp.generated_class()
    unreal.log(f"GASSETUP: BP_GasStation_{vid}: {sockets} sockets, {convex} colisiones, "
               f"{sum(1 for s in info['sockets'] if s['name'].startswith('Pump_'))} surtidores")

# --- 4. Prueba en L_Proto_Depot ---------------------------------------------------------------------
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir L_Proto_Depot")
for a in actors.get_all_level_actors():
    if str(a.get_folder_path()) == "GasStations":
        actors.destroy_actor(a)
for vid, x, side in PLACEMENTS:
    y, yaw = (ROAD_EDGE, 180.0) if side == "north" else (-ROAD_EDGE, 0.0)
    st = actors.spawn_actor_from_class(stations[vid], unreal.Vector(x * 100.0, y * 100.0, 2.0), unreal.Rotator(0.0, 0.0, yaw))
    st.set_actor_label(f"GasStation_{vid}")
    st.set_folder_path("GasStations")
    unreal.log(f"GASSETUP: {vid} en la ruta de pruebas, x = {x:.0f} m, lado {side}")
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log("GASSETUP_DONE")
unreal.SystemLibrary.quit_editor()
