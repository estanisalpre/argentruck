"""Fase 7 (D-041): arma el mapa de una REGIÓN REAL desde la salida del pipeline geográfico
(SourceArt/Geo/<región>/): relieve, rutas con terraplén, puentes y distribuidores (D-043).

  1. Mapa: con "frame" en la región (todas las de hoy), el de la provincia Maps/Provinces/L_BuenosAires
     con World Partition, cada región en su carpeta Regions/<id> (D-051); sin "frame", un mapa
     propio Maps/Regions/L_Region_<id> (modo viejo). Si existe, se rehace solo lo de la región.
  2. Materiales provisorios: asfalto, tierra y campo pampeano (surcos y lotes de cultivos, para
     que se sienta la velocidad).
  3. Terreno real (relieve de Copernicus, build_terrain.py): celdas de 2 km cerca de las rutas y
     horizonte de 10 km debajo.
  4. Rutas reales: GeoImportLibrary.build_road_meshes (cintas del ancho de cada clase con su
     demarcación argentina, celdas de 2 km, con colisión) -> un actor por celda.
  5. Cielo, sol, niebla y nubes; reloj del día y clima (como en L_Proto_Depot).
  6. GeoReference con la proyección y los mojones (para el mapa M y "km de ruta"), y los
     MOJONES visibles (AKmPost) cada 1 km exacto en la banquina derecha (D-047).
     CAMPO (D-050, field_tools.py): suelo con el Grass Material Pack y los lotes, alambrados y el
     generador de cultivos, yuyos y grupos de plantas (si la región pasó por build_fields.py).
  7. Camión donde diga la región ("game.start" en su JSON): en un km de la ruta (carril de ida)
     o en una calle principal del centro de un pueblo; el jugador al lado.
Qué región: la de REGION_CFG_NAME (por defecto la RN 8). Para otra, un script corto que la fije
y ejecute este (ver setup_region_rn188.py).
POR ETAPAS (D-053): STAGE = "terrain" | "roads" | "towns" | "city" | "water" | "field" | "globals" | "fuel" | "garages" | "decals" | "traffic" | "all"
("fuel", D-059: las estaciones de servicio de fuel.json, de Tools/GeoPipeline/build_fuel.py)
("decals", D-060: frenadas y manchas de aceite sobre las rutas, pocas; decal_tools.road_decals)
("traffic", D-062: red de carriles del tránsito, de lanes.json -> DA_TrafficLanes + TrafficNetwork_Province)
(por defecto "all"). Cada etapa en su propia sesión del editor usa mucha menos memoria; la arma
el armador desatendido (Tools/Scripts/build_queue.ps1 -> build_stage.py). Una etapa:
  1. carga solo los actores de su tipo en el rectángulo de la región (World Partition);
  2. arma sus mallas en una carpeta NUEVA (p. ej. Regions/RN8/Roads_20261019_101500);
  3. cambia los actores viejos por los nuevos y GUARDA el mapa;
  4. recién después borra las carpetas viejas de esa etapa.
Si el editor se cae en el medio, el mapa del disco queda como estaba (no se rompe la región).
Salida: REGION ... y REGION_DONE.
Ejecutar: lo normal es el armador por etapas (Tools/Scripts/build_queue.sh <cola>, D-053). A mano,
todas las etapas juntas (puede quedarse sin memoria en regiones grandes):
              Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region.py --gui        (RN 8)
              Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn188.py --gui  (RN 188)
"""
import json
import math
import os

import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython"))
import field_tools  # noqa: E402  (el campo: D-050)
from truck_place_tools import TRUCK_CLASSES, place_truck  # noqa: E402  (el 1114 con su acoplado: D-057)
import decal_tools  # noqa: E402  (frenadas y manchas: D-060)
import night_sky_tools  # noqa: E402  (cielo estrellado: D-061)

REGION_CFG_NAME = globals().get("REGION_CFG_NAME", "rn8_pilar_pergamino")
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "GeoPipeline", "regions", f"{REGION_CFG_NAME}.json"), encoding="utf-8") as _f:
    REGION_CFG = json.load(_f)
REGION = REGION_CFG["id"]
START = REGION_CFG["game"]["start"]   # {"km": 55} o {"town": "Junín"}
# Marco común (provincia, D-051): todas sus regiones van al MISMO mapa con World Partition (se
# carga por celdas alrededor del jugador), cada una en su carpeta Regions/<id>. Sin marco: un mapa
# por región (L_Region_<id>), como antes.
FRAME = None
if REGION_CFG.get("frame"):
    with open(os.path.join(unreal.Paths.project_dir(), "Tools", "GeoPipeline", "frames", f"{REGION_CFG['frame']}.json"), encoding="utf-8") as _f:
        FRAME = json.load(_f)
MAP_PATH = f"/Game/ArgenTruck/Maps/Provinces/{FRAME['map']}" if FRAME else f"/Game/ArgenTruck/Maps/Regions/L_Region_{REGION}"
GEN = f"Regions/{REGION}" if FRAME else "Region"            # carpeta de lo generado de esta región
GLOBAL = "Province" if FRAME else "Region"                  # GeoReference y jugador (uno por mapa)
# ¿Esta región pone el camión y el jugador? Sin marco, siempre; con marco, la "start_region".
OWNS_START = (not FRAME) or FRAME.get("start_region") == REGION
STAGE = globals().get("STAGE", "all")
STAGES = ("terrain", "roads", "towns", "city", "water", "field", "globals", "fuel", "garages", "decals", "traffic")
if STAGE != "all" and STAGE not in STAGES:
    raise SystemExit(f"STAGE desconocida: {STAGE}")


def want(stage):
    """¿Esta corrida hace esa etapa? Ejemplo: STAGE = "roads" -> solo want("roads")."""
    return STAGE == "all" or STAGE == stage


import time as _time  # noqa: E402
STAMP = _time.strftime("%Y%m%d_%H%M%S")
REGION_PKG = f"/Game/ArgenTruck/World/Regions/{REGION}"
# Carpeta NUEVA por armado (las viejas se borran recién después de guardar el mapa).
ROADS_PKG = f"{REGION_PKG}/Roads_{STAMP}"
MAT_DIR = "/Game/ArgenTruck/World/Materials"
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", REGION)
# El camión del jugador (el 1114 con su acoplado, D-057): truck_place_tools.place_truck.
CUBE = "/Engine/BasicShapes/Cube.Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
CELL_M = 2000.0
# World Partition (mapa de provincia, D-051): celdas de carga de 4 km y radio de 8 km (a 120 km/h
# son 4 minutos de margen para cargar lo de adelante).
STREAM_CELL_M = 4000.0
STREAM_RANGE_M = 8000.0
# Terreno (D-043): horizonte en celdas de 10 km con un punto cada 400 m, hundido 2 m (abajo del
# detalle, que cubre ~3 km alrededor de las rutas con un punto cada 40 m).
HORIZON_CELL_M = 10000.0
HORIZON_SPACING_M = 400.0
HORIZON_DROP_M = 2.0
TERRAIN_PKG = f"{REGION_PKG}/Terrain_{STAMP}"
# Obras: talud 1:3, tablero de 1,2 m, barandas de 0,9 x 0,4 m, pilares de 1,2 m cada 30 m.
STRUCTURES = {"slope_ratio": 3.0, "deck_thickness_m": 1.2, "barrier_height_m": 0.9, "barrier_width_m": 0.4,
              "pillar_spacing_m": 30.0, "pillar_size_m": 1.2, "pillar_min_clearance_m": 2.0}
# Perfil de calzada por clase de OSM: en Tools/GeoPipeline/road_profiles.json (el mismo que usa
# build_towns.py para saber dónde empiezan las manzanas).
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "GeoPipeline", "road_profiles.json"), encoding="utf-8") as _f:
    PROFILES = {k: v for k, v in json.load(_f).items() if not k.startswith("_")}
TOWNS_PKG = f"{REGION_PKG}/Towns_{STAMP}"
# Qué actores son de cada etapa (por el comienzo del nombre) y en qué subcarpeta del mapa van.
STAGE_ACTORS = {"terrain": (("SM_Terrain_", "SM_Horizon_"), "Terrain"), "roads": (("SM_Road_",), "Roads"),
                "towns": (("SM_Town_", "Houses_"), "Towns"), "water": (("SM_Water_",), "Water"),
                "field": (("Fences_", "FieldDressing_"), "Field"), "globals": (("Km_",), "KmPosts"),
                "fuel": (("GasStation_",), "Fuel"), "decals": (("Decal_",), "Decals"),
                "traffic": (("TrafficNetwork_",), "Traffic"), "city": (("SM_City_", "CityProps_"), "City"),
                "garages": (("Garage_",), "Garages")}
STAGE_PKGS = {"terrain": "Terrain", "roads": "Roads", "towns": "Towns", "water": "Water", "city": "City"}
# Lo que una etapa necesita cargado además de lo suyo. Ejemplo: los alambrados se apoyan en el
# suelo con un rayo -> "field" carga el terreno de detalle y las rutas de la región.
# "garages" también carga los alambrados (Fences_): se les sacan los paños que caen adentro de cada galpón.
STAGE_NEEDS = {"field": ("SM_Terrain_", "SM_Road_"), "garages": ("Fences_",)}
# Demarcación común (Manual DNV): trazos 3 m / 9 m; doble amarilla en curvas de radio < 450 m y
# en puentes, 100 m antes y después; sin pintura a 15 m de los cruces.
MARKING = {"dash_m": 3.0, "gap_m": 9.0, "paint_height_m": 0.015, "no_passing_radius_m": 450.0,
           "no_passing_extend_m": 100.0, "junction_clear_m": 15.0, "double_line_gap_m": 0.12}

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("REGION_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def load_json(name):
    with open(os.path.join(GEO_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def spawn(cls, label, folder, location=unreal.Vector(0, 0, 0), rotation=unreal.Rotator(0, 0, 0), always_loaded=False):
    """Actor nuevo. always_loaded = no se carga por celdas (World Partition): cielo, reloj,
    clima, referencia geográfica, camión, generador del campo. Ejemplo: el camión, que viaja."""
    actor = actors.spawn_actor_from_class(cls, location, rotation)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    if always_loaded and FRAME:
        actor.set_editor_property("is_spatially_loaded", False)
    return actor


# --- 2. Materiales provisorios (HLSL chico: patrón del mundo, sin texturas) --------------------
# Los materiales de la región se crean UNA vez: si ya existen se usan como están (así no se pisan
# las mejoras visuales, p. ej. texturas de asfalto). Para volver a los provisorios, poner
# REBUILD_MATERIALS = True en un script que ejecute este (D-048).
REBUILD_MATERIALS = globals().get("REBUILD_MATERIALS", False)


def existing_material(name):
    """El material si ya existe y no se pidió rehacerlos; si no, None."""
    # Primero la instancia del pack CitySample (D-049), p. ej. M_Region_Asphalt -> MI_Region_Asphalt.
    pack = f"{MAT_DIR}/{name.replace('M_Region_', 'MI_Region_', 1)}"
    if not REBUILD_MATERIALS and eal.does_asset_exist(pack):
        unreal.log(f"REGION material {name}: se usa {pack.rsplit('/', 1)[1]} (pack CitySample)")
        return eal.load_asset(pack)
    path = f"{MAT_DIR}/{name}"
    if not REBUILD_MATERIALS and eal.does_asset_exist(path):
        unreal.log(f"REGION material {name}: se usa el que ya está")
        return eal.load_asset(path)
    return None


def fresh_material(name):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def pattern_material(name, code, roughness):
    """Material cuyo color sale de un nodo HLSL con la posición del mundo (W, en cm)."""
    kept = existing_material(name)
    if kept:
        return kept
    mat = fresh_material(name)
    world = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -700, 0)
    custom = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -400, 0)
    custom.set_editor_property("code", code)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    inp = unreal.CustomInput()
    inp.set_editor_property("input_name", "W")
    custom.set_editor_property("inputs", [inp])
    mel.connect_material_expressions(world, "", custom, "W")
    mel.connect_material_property(custom, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property("r", roughness)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


HASH = "frac(sin(dot({0}, float2(12.9898, 78.233))) * 43758.5453)"
# Asfalto gris oscuro con parches (bacheos, desgaste) de 2 m y grano de 40 cm.
ASPHALT = f"""
float2 p = W.xy / 100.0;
float big = {HASH.format('floor(p / 2.0)')};
float fine = {HASH.format('floor(p / 0.4)')};
return float3(0.028, 0.028, 0.03) * (0.85 + 0.25 * big + 0.12 * fine);
"""
# Tierra apisonada marrón con manchones.
DIRT = f"""
float2 p = W.xy / 100.0;
float big = {HASH.format('floor(p / 3.0)')};
float fine = {HASH.format('floor(p / 0.5)')};
return float3(0.20, 0.13, 0.07) * (0.8 + 0.3 * big + 0.1 * fine);
"""
# Campo pampeano: lotes de ~400 m (soja, trigo, pastura, rastrojo) con surcos cada 52 cm en una
# dirección por lote; los surcos se apagan de lejos (si no, hacen "moiré").
FIELD = f"""
float2 p = W.xy / 100.0;
float h = {HASH.format('floor(p / 400.0)')};
float3 c = h < 0.35 ? float3(0.10, 0.17, 0.04) : (h < 0.55 ? float3(0.33, 0.27, 0.10) : (h < 0.8 ? float3(0.13, 0.20, 0.06) : float3(0.22, 0.17, 0.09)));
float ang = h * 3.14159;
float d = dot(p, float2(cos(ang), sin(ang))) / 0.52;
float rows = frac(d);
float row = smoothstep(0.0, 0.15, rows) * smoothstep(0.6, 0.45, rows);
float fade = saturate(1.0 - fwidth(d) * 2.0);
c *= lerp(1.0, lerp(0.72, 1.05, row), fade);
c *= 0.9 + 0.2 * {HASH.format('floor(p / 7.0)')};
return c;
"""

# --- 1. Mapa ----------------------------------------------------------------------------------
def region_box():
    """Rectángulo de la región (cm de Unreal), con 10 km de margen."""
    with open(os.path.join(GEO_DIR, "terrain.json"), encoding="utf-8") as _f:
        _t = json.load(_f)
    lo = unreal.Vector(_t["x0"] * 100.0 - 1000000.0, -(_t["y0"] + _t["ny"] * _t["spacing_m"]) * 100.0 - 1000000.0, -1.0e6)
    hi = unreal.Vector((_t["x0"] + _t["nx"] * _t["spacing_m"]) * 100.0 + 1000000.0, -_t["y0"] * 100.0 + 1000000.0, 1.0e6)
    return unreal.Box(lo, hi)


def stage_folders():
    """Subcarpetas del mapa que rehace esta corrida. Ejemplo: STAGE "roads" -> ["Regions/RN8/Roads"]."""
    if STAGE == "all":
        return [GEN]
    return [f"{GEN}/{STAGE_ACTORS[STAGE][1]}"]


if eal.does_asset_exist(MAP_PATH):
    if not level_editor.load_level(MAP_PATH):
        fail("no se pudo abrir el mapa")
    if FRAME:
        # World Partition: el editor no tiene cargados los actores de celdas que no se abrieron.
        # Se cargan los de ESTA etapa en el rectángulo de la región (por el comienzo del nombre),
        # no todo: así la memoria alcanza (D-053). Con "all", todo el rectángulo, como antes.
        descs = unreal.WorldPartitionBlueprintLibrary.get_intersecting_actor_descs(region_box()) or []
        if STAGE != "all":
            prefixes = STAGE_ACTORS[STAGE][0] + STAGE_NEEDS.get(STAGE, ())
            descs = [d for d in descs if str(d.label).startswith(prefixes)]
        unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
        unreal.log(f"REGION World Partition: {len(descs)} actores cargados ({STAGE}) del rectángulo de {REGION}")
    # Se sacan los actores viejos (en memoria: el disco no cambia hasta guardar el mapa).
    for a in actors.get_all_level_actors():
        folder = str(a.get_folder_path())
        if any(folder == f or folder.startswith(f + "/") for f in stage_folders()):
            actors.destroy_actor(a)
    unreal.log(f"REGION mapa existente: se rehace {STAGE} de {REGION} ({', '.join(stage_folders())})")
else:
    # Con marco: mapa con World Partition (is_partitioned_world = True).
    if not level_editor.new_level(MAP_PATH, bool(FRAME)):
        fail("no se pudo crear el mapa")
    unreal.log(f"REGION mapa nuevo {MAP_PATH}")
if FRAME:
    # Grilla de carga: celdas de 4 km cargadas a menos de 8 km del jugador (D-051).
    unreal.GeoImportLibrary.configure_world_partition_streaming(unreal.EditorLevelLibrary.get_editor_world(),
                                                               STREAM_CELL_M, STREAM_RANGE_M)


def old_package_folders():
    """Carpetas de mallas viejas de las etapas de esta corrida (a borrar DESPUÉS de guardar).
    Ejemplo: "roads" -> Regions/RN8/Roads y Regions/RN8/Roads_20261016_..., menos la nueva."""
    kinds = [STAGE_PKGS[st] for st in STAGE_PKGS if want(st)]
    found = []
    for path in eal.list_assets(REGION_PKG, recursive=False, include_folder=True):
        name = path.rstrip("/").rsplit("/", 1)[-1]
        if path.endswith("/") and any(name == k or name.startswith(k + "_") for k in kinds) and not name.endswith(STAMP):
            found.append(path.rstrip("/"))
    return found


# Modelos y materiales del campo (D-050) antes que los de ruta: crea el lodo (MI_Region_Dirt)
# que usan los caminos de tierra.
field_tools.ensure_shared_assets()
asphalt = pattern_material("M_Region_Asphalt", ASPHALT, 0.85)
dirt = pattern_material("M_Region_Dirt", DIRT, 0.95)
field = pattern_material("M_Region_Field", FIELD, 0.9)


def paint_material(name, color):
    """Pintura vial (termoplástica): color liso, algo brillante."""
    kept = existing_material(name)
    if kept:
        return kept
    mat = fresh_material(name)
    col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    col.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 160)
    rough.set_editor_property("r", 0.55)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


white_paint = paint_material("M_Region_PaintWhite", (0.75, 0.75, 0.72))
concrete = paint_material("M_Region_Concrete", (0.32, 0.31, 0.29))
# Pasto de banquinas y taludes: verde con manchas.
GRASS = f"""
float2 p = W.xy / 100.0;
float big = {HASH.format('floor(p / 3.0)')};
float fine = {HASH.format('floor(p / 0.3)')};
return float3(0.07, 0.13, 0.03) * (0.8 + 0.3 * big + 0.15 * fine);
"""
grass = pattern_material("M_Region_Grass", GRASS, 0.95)
# Ciudades (D-045), en gris por ahora: calle (hormigón/asfalto más claro que la ruta), vereda,
# paredes y techos.
STREET = f"""
float2 p = W.xy / 100.0;
float big = {HASH.format('floor(p / 4.0)')};
float fine = {HASH.format('floor(p / 0.5)')};
return float3(0.11, 0.11, 0.105) * (0.85 + 0.2 * big + 0.08 * fine);
"""
street = pattern_material("M_Region_Street", STREET, 0.8)
sidewalk = paint_material("M_Region_Sidewalk", (0.42, 0.41, 0.39))
wall = paint_material("M_Region_BuildingWall", (0.36, 0.35, 0.33))
roof = paint_material("M_Region_BuildingRoof", (0.16, 0.16, 0.16))
yellow_paint = paint_material("M_Region_PaintYellow", (0.85, 0.48, 0.02))

region = load_json("region.json")
roads = load_json("roads.json")
kmposts = load_json("kmposts.json")

# --- 3. Terreno real ---------------------------------------------------------------------------
def stage_terrain():
    """Relieve (build_terrain.py): celdas de detalle y horizonte. Devuelve cuántas celdas."""
    # Suelo del campo (D-050): base del Grass Material Pack y lotes con su cultivo. Sin datos de
    # campo (build_fields.py), el provisorio de siempre.
    farmland = field_tools.prepare_region(REGION, GEO_DIR) or field
    t_meshes, t_locations = unreal.GeoImportLibrary.build_terrain_meshes(os.path.join(GEO_DIR, "terrain.json"), TERRAIN_PKG, farmland,
                                                                         HORIZON_CELL_M, HORIZON_SPACING_M, HORIZON_DROP_M)
    if not t_meshes:
        fail("no se pudo armar el terreno (¿corriste build_terrain.py?)")
    for mesh, loc in zip(t_meshes, t_locations):
        actor = actors.spawn_actor_from_object(mesh, loc)
        actor.set_actor_label(mesh.get_name())
        actor.set_folder_path(f"{GEN}/Terrain")
        if FRAME and mesh.get_name().startswith("SM_Horizon"):
            # El horizonte (10 km, un punto cada 400 m) siempre cargado: es la vista lejana (D-051).
            actor.set_editor_property("is_spatially_loaded", False)
        actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        # Fuera del trazado de rayos: con cientos de mallas grandes se pasa del presupuesto de memoria.
        actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
    eal.save_directory(TERRAIN_PKG, only_if_is_dirty=False)
    unreal.log(f"REGION terreno: {len(t_meshes)} celdas")
    return len(t_meshes)


# --- 4. Rutas ---------------------------------------------------------------------------------
def stage_roads():
    """Rutas con su demarcación, puentes y distribuidores. Devuelve cuántas mallas."""
    profiles = {}
    for cls, values in PROFILES.items():
        prof = unreal.RoadClassProfile()
        for key, value in values.items():
            if key != "fence_offset_m":   # el alambrado lo usa build_fields.py, no las mallas de ruta
                prof.set_editor_property(key, value)
        profiles[cls] = prof
    style = unreal.RoadMarkingStyle()
    for key, value in MARKING.items():
        style.set_editor_property(key, value)
    structures = unreal.RoadStructureStyle()
    for key, value in STRUCTURES.items():
        structures.set_editor_property(key, value)
    meshes, locations = unreal.GeoImportLibrary.build_road_meshes(os.path.join(GEO_DIR, "roads.json"), ROADS_PKG, profiles, style,
                                                                  structures, asphalt, dirt, white_paint, yellow_paint, grass,
                                                                  concrete, street, CELL_M)
    for mesh, loc in zip(meshes, locations):
        actor = actors.spawn_actor_from_object(mesh, loc)
        actor.set_actor_label(mesh.get_name())
        actor.set_folder_path(f"{GEN}/Roads")
        actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
    eal.save_directory(ROADS_PKG, only_if_is_dirty=False)
    unreal.log(f"REGION rutas: {len(meshes)} mallas")
    return len(meshes)


# --- 4b. Pueblos y ciudades: manzanas, edificios de OSM y casas generadas (D-045) --------------
def stage_towns():
    """Manzanas, edificios y casas. Devuelve cuántas casas."""
    # Sin las ciudades armadas con el sistema nuevo (build_city.py, D-066): esas las pone la etapa "city".
    towns_json = os.path.join(GEO_DIR, "towns_geom.json")
    if os.path.isfile(os.path.join(GEO_DIR, "towns_geom_nocity.json")):
        towns_json = os.path.join(GEO_DIR, "towns_geom_nocity.json")
        unreal.log("REGION pueblos: sin la ciudad nueva (towns_geom_nocity.json)")
    town_meshes, town_locations = unreal.GeoImportLibrary.build_town_meshes(towns_json, TOWNS_PKG, sidewalk, wall, roof, CELL_M)
    for mesh, loc in zip(town_meshes, town_locations):
        actor = actors.spawn_actor_from_object(mesh, loc)
        actor.set_actor_label(mesh.get_name())
        actor.set_folder_path(f"{GEN}/Towns")
        actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
    houses = unreal.GeoImportLibrary.spawn_house_instances(unreal.EditorLevelLibrary.get_editor_world(), towns_json, TOWNS_PKG,
                                                           wall, CELL_M, f"{GEN}/Towns/Houses")
    eal.save_directory(TOWNS_PKG, only_if_is_dirty=False)
    unreal.log(f"REGION pueblos: {len(town_meshes)} mallas de manzanas y edificios, {houses} casas generadas")
    return houses


# --- 4b'. Ciudad con el sistema nuevo (build_city.py, D-066): cordón, veredas, casas de colores, faroles y árboles -----
CITY_PKG = f"{REGION_PKG}/City_{STAMP}"
CITY_MESH_CELL_M = 1000.0      # piso de la ciudad: mallas de 1 km
CITY_PROPS_CELL_M = 400.0      # casas, faroles y árboles: actores de 400 m (se cargan por partes con World Partition)


def stage_city():
    """La ciudad de city.json, si la región tiene una. Devuelve cuántas instancias puso (0 = sin ciudad).
    También vuelve a importar la máscara y las zonas del campo (build_city.py las corrigió: en la ciudad no se planta)."""
    city_json = os.path.join(GEO_DIR, "city.json")
    if not os.path.isfile(city_json):
        unreal.log("REGION ciudad: sin city.json (correr build_city.py)")
        return 0
    field_tools.prepare_region(REGION, GEO_DIR)
    city_mats = "/Game/ArgenTruck/World/City/Materials"
    by_group = {"street": eal.load_asset(f"{MAT_DIR}/MI_Region_Asphalt"), "curb": eal.load_asset(f"{MAT_DIR}/MI_Region_Concrete"),
                "lot": eal.load_asset(f"{MAT_DIR}/MI_Region_Grass"), "park": eal.load_asset(f"{MAT_DIR}/MI_Region_Grass"),
                "pit": eal.load_asset(f"{MAT_DIR}/MI_Region_Dirt")}
    for i in range(5):
        by_group[f"sidewalk_{i}"] = eal.load_asset(f"{city_mats}/MI_CitySidewalk_{i}")
    with open(city_json, encoding="utf-8") as f:
        groups = json.load(f)["groups"]
    missing = [g for g in groups if by_group.get(g) is None]
    catalog = eal.load_asset("/Game/ArgenTruck/Data/City/DA_CityCatalog")
    lights = eal.load_asset("/Game/ArgenTruck/Data/City/DA_CityLights")
    if missing or catalog is None or lights is None:
        fail(f"ciudad: faltan materiales {missing} o DA_CityCatalog/DA_CityLights (correr setup_city.py)")
    meshes, locations = unreal.GeoImportLibrary.build_city_meshes(city_json, CITY_PKG, [by_group[g] for g in groups], CITY_MESH_CELL_M)
    for mesh, loc in zip(meshes, locations):
        actor = actors.spawn_actor_from_object(mesh, loc)
        actor.set_actor_label(mesh.get_name())
        actor.set_folder_path(f"{GEN}/City")
        actor.tags = ["NoPlants"]            # el campo no planta sobre la ciudad (D-060)
        actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
    count = unreal.GeoImportLibrary.spawn_city_props(unreal.EditorLevelLibrary.get_editor_world(), city_json, catalog, lights,
                                                     CITY_PROPS_CELL_M, f"{GEN}/City/Props")
    eal.save_directory(CITY_PKG, only_if_is_dirty=False)
    unreal.log(f"REGION ciudad: {len(meshes)} mallas de piso, {count} casas, faroles y árboles")
    return count


# --- 4c. Agua: lagunas, lagos, ríos y arroyos (build_water.py, D-051) ------------------------
WATER_PKG = f"{REGION_PKG}/Water_{STAMP}"


def stage_water():
    """Lagunas y ríos (sin colisión). Devuelve cuántas mallas."""
    if not os.path.isfile(os.path.join(GEO_DIR, "water.json")):
        return 0
    water_meshes, water_locations = unreal.GeoImportLibrary.build_water_meshes(
        os.path.join(GEO_DIR, "water.json"), WATER_PKG, eal.load_asset(f"{MAT_DIR}/MI_Region_Lake"),
        eal.load_asset(f"{MAT_DIR}/MI_Region_River"), CELL_M)
    for mesh, loc in zip(water_meshes, water_locations):
        actor = actors.spawn_actor_from_object(mesh, loc)
        actor.set_actor_label(mesh.get_name())
        actor.set_folder_path(f"{GEN}/Water")
        comp = actor.static_mesh_component
        comp.set_mobility(unreal.ComponentMobility.STATIC)
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)   # el agua no frena al camión
        comp.set_editor_property("visible_in_ray_tracing", False)
        comp.set_editor_property("cast_shadow", False)
    eal.save_directory(WATER_PKG, only_if_is_dirty=False)
    unreal.log(f"REGION agua: {len(water_meshes)} mallas")
    return len(water_meshes)


# --- 5. Cielo, luz, reloj y clima (lo mismo que L_Proto_Depot) -------------------------------
def stage_sky():
    by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
    if "Sun" not in by_label:
        sun = spawn(unreal.DirectionalLight, "Sun", "Lighting", unreal.Vector(0, 0, 5000), unreal.Rotator(0, -40, 30), always_loaded=True)
        comp = sun.get_component_by_class(unreal.DirectionalLightComponent)
        comp.set_editor_property("atmosphere_sun_light", True)
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        spawn(unreal.SkyAtmosphere, "SkyAtmosphere", "Lighting", always_loaded=True)
        sky = spawn(unreal.SkyLight, "SkyLight", "Lighting", unreal.Vector(0, 0, 5000), always_loaded=True)
        sky_comp = sky.get_component_by_class(unreal.SkyLightComponent)
        sky_comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        sky_comp.set_editor_property("real_time_capture", True)
        spawn(unreal.ExponentialHeightFog, "HeightFog", "Lighting", always_loaded=True)
        spawn(unreal.VolumetricCloud, "VolumetricCloud", "Lighting", always_loaded=True)
        by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
    for a in actors.get_all_level_actors():
        if a.get_class().get_name() in ("DayNightCycle", "WeatherSystem"):
            actors.destroy_actor(a)
    sun, fog = by_label["Sun"], by_label["HeightFog"]
    clock = spawn(unreal.DayNightCycle, "DayNightCycle", "Lighting", unreal.Vector(0, 0, 5000), always_loaded=True)
    clock.set_editor_property("sun", sun)
    clock.set_editor_property("fog", fog)
    clock.set_editor_property("sun_intensity", sun.get_component_by_class(unreal.DirectionalLightComponent).get_editor_property("intensity"))
    clock.set_editor_property("day_fog_color", fog.get_component_by_class(unreal.ExponentialHeightFogComponent).get_editor_property("fog_inscattering_luminance"))
    night_sky_tools.apply(clock)   # cielo estrellado (D-061)
    weather = spawn(unreal.WeatherSystem, "WeatherSystem", "Lighting", unreal.Vector(0, 0, 5200), always_loaded=True)
    weather.set_editor_property("spec", eal.load_asset("/Game/ArgenTruck/Data/Climate/DA_Weather"))
    weather.set_editor_property("climate", eal.load_asset("/Game/ArgenTruck/Data/Climate/DT_Climate_Pampa"))
    weather.set_editor_property("clouds", by_label["VolumetricCloud"])
    weather.set_editor_property("fog", fog)
    rain = eal.load_asset("/Game/ArgenTruck/Materials/M_Rain")
    for prop, scale in {"rain_curtain": (10.0, 10.0, 14.0), "rain_curtain_mid": (30.0, 30.0, 30.0), "rain_curtain_far": (80.0, 80.0, 50.0)}.items():
        curtain = weather.get_editor_property(prop)
        curtain.set_static_mesh(eal.load_asset(CYLINDER))
        curtain.set_material(0, rain)
        curtain.set_editor_property("relative_scale3d", unreal.Vector(*scale))
    weather.set_editor_property("screen_drops_material", eal.load_asset("/Game/ArgenTruck/Materials/M_ScreenRainDrops"))
    weather.set_editor_property("weather_params", eal.load_asset("/Game/ArgenTruck/Materials/MPC_Weather"))


# --- 6. Referencia geográfica y mojones visibles ----------------------------------------------
def stage_kmposts(kmposts):
    """GeoReference (uno por mapa, con los mojones de todas las rutas) y los mojones visibles
    cada 1 km (D-047). Devuelve cuántos mojones tiene el mapa."""
    proj = region["projection"]
    # Con marco hay UNO por mapa (carpeta Province) con los mojones de todas las regiones: se
    # reemplazan solo los de esta región. Ejemplo: armar la RN 8 no borra los mojones de la RN 188.
    route_name = "RN " + region["route"]["ref"].replace("RN", "").strip()
    geo = next((a for a in actors.get_all_level_actors() if a.get_class().get_name() == "GeoReference"), None) if FRAME else None
    if geo is None:
        geo = spawn(unreal.GeoReference, "GeoReference", GLOBAL, always_loaded=True)
    geo.set_editor_property("region_name", FRAME["name"] if FRAME else region["name"])
    if not FRAME or OWNS_START:
        geo.set_editor_property("route_ref", route_name)
    geo.set_editor_property("lat0", proj["lat_0"])
    geo.set_editor_property("lon0", proj["lon_0"])
    geo.set_editor_property("origin_easting", proj["origin_easting_m"])
    geo.set_editor_property("origin_northing", proj["origin_northing_m"])
    # Se reemplazan los de ESTA región: su ruta dentro de su rango de km (la RN 188 tiene tres regiones).
    km_lo, km_hi = region["route"]["km_from"], region["route"]["km_to"]
    posts = [p for p in geo.get_editor_property("km_posts") if FRAME and not (
        p.get_editor_property("route") in ("", route_name) and km_lo <= p.get_editor_property("km") <= km_hi)]
    others = len(posts)
    for k in kmposts:
        post = unreal.GeoKmPost()
        post.set_editor_property("km", k["km"])
        post.set_editor_property("xy", unreal.Vector2D(k["xy"][0], k["xy"][1]))
        post.set_editor_property("route", k.get("route", route_name))
        posts.append(post)
    geo.set_editor_property("km_posts", posts)
    if FRAME:
        unreal.log(f"REGION mojones en el GeoReference del mapa: {len(posts) - others} de {route_name} + {others} de otras rutas")
    # Mojones visibles. La altura sale de roads.json (la calzada más cercana del recorrido, 30 cm
    # más abajo: el mojón está en la banquina), no de un rayo: así esta etapa no necesita cargar
    # el terreno ni las rutas. Ejemplo: calzada a 72,40 m -> pie del mojón a 72,10 m.
    band = paint_material("M_Region_KmBand", (0.01, 0.01, 0.01))
    plate = paint_material("M_Region_KmPlate", (0.8, 0.8, 0.78))
    post_mat = paint_material("M_Region_KmPost", (0.03, 0.04, 0.06))
    cube_mesh = eal.load_asset(CUBE)
    route_pts = [(px, py, pz) for e in roads["edges"] if e.get("main_path") for (px, py), pz in zip(e["xy"], e["z"])]
    for k in kmposts:
        x, y = k["xy"]
        near = min(route_pts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2) if route_pts else (x, y, 0.0)
        z = (near[2] - 0.3) * 100.0
        # La placa mira a los que vienen (rumbo de circulación + 180°; en Unreal la Y va al sur).
        yaw = -k["heading_deg"] + 180.0
        km_post = spawn(unreal.KmPost, f"Km_{k['km']}", f"{GEN}/KmPosts", unreal.Vector(x * 100.0, -y * 100.0, z), unreal.Rotator(0, 0, yaw))
        km_post.set_editor_property("route_ref", k["route"])
        km_post.set_editor_property("km", k["km"])
        km_post.set_editor_property("box_mesh", cube_mesh)
        km_post.set_editor_property("post_material", post_mat)
        km_post.set_editor_property("plate_material", plate)
        km_post.set_editor_property("band_material", band)
        km_post.rebuild()
    unreal.log(f"REGION mojones: {len(kmposts)} (km {kmposts[0]['km']} a {kmposts[-1]['km']})")
    return len(posts)


# --- 7. Camión donde arranca la región, y el jugador al lado -----------------------------------
def start_on_route(km):
    """Carril de ida (sentido de km creciente) a la altura del mojón km."""
    by_km = {k["km"]: k for k in kmposts}
    p0, p1 = by_km[km]["xy"], by_km[km + 1]["xy"]
    want_dir = (p1[0] - p0[0], p1[1] - p0[1])
    best = None
    for e in roads["edges"]:
        if not e["main_path"]:
            continue
        pts = e["xy"][::-1] if e["reversed"] else e["xy"]
        zs = e["z"][::-1] if e["reversed"] else e["z"]
        for a, b, za in zip(pts, pts[1:], zs):
            seg = (b[0] - a[0], b[1] - a[1])
            length = math.hypot(*seg)
            if length < 1.0 or (seg[0] * want_dir[0] + seg[1] * want_dir[1]) <= 0:
                continue   # carril de vuelta: va para el otro lado
            t = max(0.0, min(1.0, ((p0[0] - a[0]) * seg[0] + (p0[1] - a[1]) * seg[1]) / (length * length)))
            q = (a[0] + seg[0] * t, a[1] + seg[1] * t)
            d = math.hypot(q[0] - p0[0], q[1] - p0[1])
            if best is None or d < best[0]:
                best = (d, q, seg, za, e)
    return best


def start_in_town(name):
    """Una calle principal (o la más cercana) cerca del centro del pueblo."""
    with open(os.path.join(GEO_DIR, "towns.json"), encoding="utf-8") as f:
        center = next(t["xy"] for t in json.load(f) if t["name"] == name)
    rank = {"primary": 0, "secondary": 1, "tertiary": 2, "residential": 3}
    best = None
    for e in roads["edges"]:
        if e["highway"] not in rank or e["bridge"]:
            continue
        for a, b, za in zip(e["xy"], e["xy"][1:], e["z"]):
            seg = (b[0] - a[0], b[1] - a[1])
            length = math.hypot(*seg)
            if length < 8.0:
                continue
            q = (a[0] + seg[0] * 0.5, a[1] + seg[1] * 0.5)
            d = math.hypot(q[0] - center[0], q[1] - center[1]) + rank[e["highway"]] * 150.0
            if best is None or d < best[0]:
                best = (d, q, seg, za, e)
    return best


def stage_start():
    """El camión y el jugador (solo la región de arranque, y solo si el camión no está ya)."""
    owns = OWNS_START
    if owns and FRAME and any(a.get_class().get_name() in TRUCK_CLASSES for a in actors.get_all_level_actors()):
        # El camión ya está en el mapa de la provincia: no se lo vuelve a poner en el arranque (el
        # usuario sigue donde dejó: la posición la trae su partida guardada).
        unreal.log("REGION camión: ya estaba en el mapa, no se lo mueve")
        return
    if not owns:
        return
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()) == f"{GLOBAL}/Gameplay":
            actors.destroy_actor(a)
    best = start_on_route(START["km"]) if "km" in START else start_in_town(START["town"])
    if best is None:
        fail(f"no encontré dónde poner el camión ({START})")
    # El camión y el jugador: siempre cargados (el camión viaja de celda en celda; si se cargara por
    # celdas, desaparecería al descargarse la celda donde estaba al empezar).
    _, q, seg, road_z, start_edge = best
    n = math.hypot(*seg)
    if not start_edge["oneway"]:
        # Doble mano: en el carril derecho (medio carril a la derecha del eje).
        q = (q[0] + seg[1] / n * 1.8, q[1] - seg[0] / n * 1.8)
    yaw = math.degrees(math.atan2(-seg[1], seg[0]))         # Unreal: Y = -norte
    truck_loc = unreal.Vector(q[0] * 100.0, -q[1] * 100.0, road_z * 100.0 + 60.0)
    place_truck(actors, truck_loc, unreal.Rotator(0, 0, yaw), f"{GLOBAL}/Gameplay", bool(FRAME))   # con su acoplado
    rad = math.radians(yaw)
    right = unreal.Vector(-math.sin(rad), math.cos(rad), 0.0)
    fwd = unreal.Vector(math.cos(rad), math.sin(rad), 0.0)
    # El jugador, 4 m a la izquierda (lado del conductor) y 3 m adelante, mirando al camión.
    start = truck_loc + right * -400.0 + fwd * 300.0 + unreal.Vector(0, 0, 60.0)
    spawn(unreal.PlayerStart, "PlayerStart", f"{GLOBAL}/Gameplay", start, unreal.Rotator(0, 0, yaw + 120.0), always_loaded=True)
    unreal.log(f"REGION camión en {START}: ({q[0]:.0f}, {q[1]:.0f}) m, {start_edge['highway']} {start_edge['name']}, rumbo {yaw:.1f}°")


def stage_fuel():
    """Estaciones de servicio (D-059): una BP_GasStation_<modelo> en cada lugar de fuel.json, con el
    frente al borde de la ruta y a su altura. Se cargan por celdas (World Partition) como el resto."""
    path = os.path.join(GEO_DIR, "fuel.json")
    if not os.path.isfile(path):
        unreal.log("REGION estaciones: no hay fuel.json (correr build_fuel.py)")
        return 0
    with open(path, encoding="utf-8") as fh:
        stations = json.load(fh)["stations"]
    n = 0
    for i, s in enumerate(stations):
        cls = eal.load_blueprint_class(f"/Game/ArgenTruck/World/GasStations/Blueprints/BP_GasStation_{s['variant']}")
        if cls is None:
            fail(f"falta BP_GasStation_{s['variant']} (correr setup_gas_stations.py)")
        loc = unreal.Vector(s["x"] * 100.0, -s["y"] * 100.0, s["z"] * 100.0 + 2.0)
        spawn(cls, f"GasStation_{REGION}_{i:02d}_{s['variant']}", f"{GEN}/Fuel", loc, unreal.Rotator(0.0, 0.0, s["unreal_yaw"]))
        n += 1
    unreal.log(f"REGION estaciones de servicio: {n}")
    return n


def stage_garages():
    """Un galpón en cada pueblo (D-071): un AGarage por lugar de garages.json (build_garages.py), con su disposición
    (DA_GarageLayout), y se suman al catálogo DA_Garages (nombre, pueblo, provincia, precio, lugar en el mundo).
    También saca del campo los alambrados que quedaron adentro de cada lugar (si el campo se armó antes)."""
    path = os.path.join(GEO_DIR, "garages.json")
    if not os.path.isfile(path):
        unreal.log("REGION galpones: no hay garages.json (correr build_city.py o build_garages.py)")
        return 0
    with open(path, encoding="utf-8") as fh:
        sites = json.load(fh)["garages"]
    layout = eal.load_asset("/Game/ArgenTruck/Data/World/DA_GarageLayout")
    catalog = eal.load_asset("/Game/ArgenTruck/Data/World/DA_Garages")
    if layout is None or catalog is None:
        fail("faltan DA_GarageLayout / DA_Garages (correr setup_garages.py)")
    kept = [s for s in catalog.get_editor_property("sites") if str(s.get_editor_property("region")) != REGION]
    boxes = []
    for g in sites:
        loc = unreal.Vector(g["x"] * 100.0, -g["y"] * 100.0, g["z"] * 100.0)
        rot = unreal.Rotator(0.0, 0.0, g["unreal_yaw"])
        a = spawn(unreal.Garage, g["id"], f"{GEN}/Garages", loc, rot)
        a.set_editor_property("garage_id", g["id"])
        a.set_editor_property("town_name", g["town"])
        a.set_editor_property("price", g["price"])
        a.set_editor_property("slots", g["slots"])
        a.set_editor_property("layout", layout)
        a.set_editor_property("driveway_length_m", g["driveway_m"])
        a.set_editor_property("driveway_drop_m", g["driveway_drop_m"])
        site = unreal.GarageSite()
        site.set_editor_property("id", g["id"])
        site.set_editor_property("town", g["town"])
        site.set_editor_property("province", g["province"])
        site.set_editor_property("region", REGION)
        site.set_editor_property("map_index", 1)
        site.set_editor_property("price", g["price"])
        site.set_editor_property("slots", g["slots"])
        site.set_editor_property("transform", unreal.Transform(loc, rot, unreal.Vector(1, 1, 1)))
        kept.append(site)
        boxes.append(unreal.Transform(unreal.Vector(loc.x, loc.y, 0.0), rot, unreal.Vector(1, 1, 1)))
    catalog.modify()
    catalog.set_editor_property("sites", kept)
    eal.save_loaded_asset(catalog, only_if_is_dirty=False)
    # Alambrados del campo adentro del lugar (50 x 44 m desde el centro del lugar, que va de y -38 a 50 m).
    removed = 0
    if boxes:
        shifted = []
        for g, b in zip(sites, boxes):
            r = math.radians(g["unreal_yaw"])
            c = unreal.Vector(b.translation.x - math.sin(r) * 600.0, b.translation.y + math.cos(r) * 600.0, 0.0)   # centro del lugar: +6 m hacia el frente
            shifted.append(unreal.Transform(c, b.rotation.rotator(), unreal.Vector(1, 1, 1)))
        removed = unreal.GeoImportLibrary.remove_instances_in_boxes(unreal.EditorLevelLibrary.get_editor_world(), f"{GEN}/Field",
                                                                    shifted, unreal.Vector2D(5200.0, 4600.0))
    unreal.log(f"REGION galpones: {len(sites)} en {REGION}, {removed} paños/postes de alambrado sacados de adentro")
    return len(sites)


def stage_traffic():
    """Red de carriles del tránsito (Fase 8, T0; D-062): importa lanes.json (build_lanes.py) a
    Regions/<id>/Traffic/DA_TrafficLanes y la suma al actor de la red del mapa (TrafficNetwork_Province,
    siempre cargado; uno por mapa, con las redes de todas las regiones). Devuelve cuántos carriles hay."""
    path = os.path.join(GEO_DIR, "lanes.json")
    if not os.path.isfile(path):
        unreal.log("REGION tránsito: no hay lanes.json (correr build_lanes.py)")
        return 0
    folder = f"{REGION_PKG}/Traffic"
    graph = eal.load_asset(f"{folder}/DA_TrafficLanes")
    if graph is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.TrafficLaneGraph)
        graph = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_TrafficLanes", folder, unreal.TrafficLaneGraph, factory)
    if not unreal.GeoImportLibrary.import_traffic_lanes(path, graph):
        fail("no se pudo importar lanes.json")
    eal.save_loaded_asset(graph, only_if_is_dirty=False)
    label = f"TrafficNetwork_{'Province' if FRAME else 'Region'}"
    network = next((a for a in actors.get_all_level_actors() if a.get_class().get_name() == "TrafficNetwork"), None)
    if network is None:
        network = spawn(unreal.TrafficNetwork, label, f"{GLOBAL}/Traffic", always_loaded=True)
    graphs = [g for g in network.get_editor_property("graphs") if g is not None and g.get_path_name() != graph.get_path_name()]
    graphs.append(graph)
    network.set_editor_property("graphs", graphs)
    settings = eal.load_asset("/Game/ArgenTruck/Data/Traffic/DA_Traffic")   # de setup_traffic.py (T1)
    if settings is not None:
        network.set_editor_property("settings", settings)
    unreal.log(f"REGION tránsito: {graph.get_summary()}; la red del mapa tiene {len(graphs)} regiones")
    with open(path, encoding="utf-8") as fh:
        return len(json.load(fh)["lanes"])


def stage_decals():
    """Frenadas y manchas de aceite sobre las rutas (D-060): pocas, sorteadas siempre igual por región
    (decal_tools.road_decals). Cada una, un DecalActor que proyecta hacia abajo, cargado por celdas."""
    mats = decal_tools.ensure_materials()

    def half_width(e):
        prof = PROFILES.get(e["highway"].replace("_link", ""), PROFILES["default"])
        return (max(1, e["lanes"]) * prof["lane_width_m"] + prof["extra_width_m"]) / 2.0

    items = decal_tools.road_decals(roads, REGION, half_width)
    for i, (kind, x, y, z, yaw, length, width) in enumerate(items):
        actor = spawn(unreal.DecalActor, f"Decal_{REGION}_{i:04d}_{kind}", f"{GEN}/Decals",
                      unreal.Vector(x * 100.0, -y * 100.0, z * 100.0 + 20.0), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=yaw))
        decal = actor.get_editor_property("decal")
        decal.set_decal_material(mats[kind])
        decal.set_editor_property("decal_size", unreal.Vector(80.0, length / 2.0, width / 2.0))
        decal.set_editor_property("fade_screen_size", 0.004)
    n_skid = sum(1 for it in items if it[0] == "skid")
    unreal.log(f"REGION frenadas y manchas: {n_skid} frenadas, {len(items) - n_skid} manchas")
    return len(items)


# --- Corrida: las etapas pedidas, guardar, y recién ahí borrar las mallas viejas ----------------
region = load_json("region.json")
roads = load_json("roads.json")
kmposts = load_json("kmposts.json")
result = {}
if want("terrain"):
    result["celdas de terreno"] = stage_terrain()
if want("roads"):
    result["mallas de ruta"] = stage_roads()
if want("towns"):
    result["casas"] = stage_towns()
if want("city"):
    result["instancias de ciudad"] = stage_city()
if want("water"):
    result["mallas de agua"] = stage_water()
if want("globals"):
    stage_sky()
    result["mojones en el mapa"] = stage_kmposts(kmposts)
if want("field"):
    # Alambrados (apoyados en el suelo: terreno y rutas ya en el mapa) y el generador del campo (D-050).
    result["paños de alambrado"] = field_tools.place_region(unreal.EditorLevelLibrary.get_editor_world(), REGION, GEO_DIR,
                                                            actors, GEN, bool(FRAME))
    unreal.log(f"REGION campo: {result['paños de alambrado']} paños de alambrado")
if want("globals"):
    stage_start()
if want("fuel"):
    result["estaciones de servicio"] = stage_fuel()
if want("garages"):
    result["galpones"] = stage_garages()
if want("decals"):
    result["frenadas y manchas"] = stage_decals()
if want("traffic"):
    result["carriles de tránsito"] = stage_traffic()

if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
# El mapa ya apunta a las mallas nuevas: las carpetas viejas de estas etapas sobran.
for folder in old_package_folders():
    eal.delete_directory(folder)
    unreal.log(f"REGION borrada la carpeta vieja {folder}")
unreal.log(f"REGION_DONE {MAP_PATH} [{REGION} {STAGE}]: " + ", ".join(f"{v} {k}" for k, v in result.items()))
unreal.log(f"STAGE_DONE {REGION} {STAGE}")
unreal.SystemLibrary.quit_editor()
