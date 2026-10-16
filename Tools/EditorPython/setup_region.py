"""Fase 7 (D-041): arma el mapa de una REGIÓN REAL desde la salida del pipeline geográfico
(SourceArt/Geo/<región>/): relieve, rutas con terraplén, puentes y distribuidores (D-043).

  1. Mapa nuevo Maps/Regions/L_Region_<id> (si ya existe, lo reusa y rehace lo generado).
  2. Materiales provisorios: asfalto, tierra y campo pampeano (surcos y lotes de cultivos, para
     que se sienta la velocidad).
  3. Terreno real (relieve de Copernicus, build_terrain.py): celdas de 2 km cerca de las rutas y
     horizonte de 10 km debajo.
  4. Rutas reales: GeoImportLibrary.build_road_meshes (cintas del ancho de cada clase con su
     demarcación argentina, celdas de 2 km, con colisión) -> un actor por celda.
  5. Cielo, sol, niebla y nubes; reloj del día y clima (como en L_Proto_Depot).
  6. GeoReference con la proyección y los mojones (para el mapa M y "km de ruta").
  7. Camión en el carril de ida (hacia Pergamino) en el km 55 y el jugador al lado.
Salida: REGION ... y REGION_DONE.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region.py --gui
"""
import json
import math
import os

import unreal

REGION = "RN8"
START_KM = 55                       # el camión arranca en este mojón, mirando hacia el siguiente
MAP_PATH = f"/Game/ArgenTruck/Maps/Regions/L_Region_{REGION}"
ROADS_PKG = f"/Game/ArgenTruck/World/Regions/{REGION}/Roads"
MAT_DIR = "/Game/ArgenTruck/World/Materials"
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", REGION)
TRUCK_BP = "/Game/ArgenTruck/Vehicles/Trucks/Mule/BP_TruckMule"
CUBE = "/Engine/BasicShapes/Cube.Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
CELL_M = 2000.0
# Terreno (D-043): horizonte en celdas de 10 km con un punto cada 400 m, hundido 2 m (abajo del
# detalle, que cubre ~3 km alrededor de las rutas con un punto cada 40 m).
HORIZON_CELL_M = 10000.0
HORIZON_SPACING_M = 400.0
HORIZON_DROP_M = 2.0
TERRAIN_PKG = f"/Game/ArgenTruck/World/Regions/{REGION}/Terrain"
# Obras: talud 1:3, tablero de 1,2 m, barandas de 0,9 x 0,4 m, pilares de 1,2 m cada 30 m.
STRUCTURES = {"slope_ratio": 3.0, "deck_thickness_m": 1.2, "barrier_height_m": 0.9, "barrier_width_m": 0.4,
              "pillar_spacing_m": 30.0, "pillar_size_m": 1.2, "pillar_min_clearance_m": 2.0}
# Perfil de calzada por clase de OSM: en Tools/GeoPipeline/road_profiles.json (el mismo que usa
# build_towns.py para saber dónde empiezan las manzanas).
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "GeoPipeline", "road_profiles.json"), encoding="utf-8") as _f:
    PROFILES = {k: v for k, v in json.load(_f).items() if not k.startswith("_")}
TOWNS_PKG = f"/Game/ArgenTruck/World/Regions/{REGION}/Towns"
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


def spawn(cls, label, folder, location=unreal.Vector(0, 0, 0), rotation=unreal.Rotator(0, 0, 0)):
    actor = actors.spawn_actor_from_class(cls, location, rotation)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


# --- 2. Materiales provisorios (HLSL chico: patrón del mundo, sin texturas) --------------------
def fresh_material(name):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def pattern_material(name, code, roughness):
    """Material cuyo color sale de un nodo HLSL con la posición del mundo (W, en cm)."""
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
if eal.does_asset_exist(MAP_PATH):
    if not level_editor.load_level(MAP_PATH):
        fail("no se pudo abrir el mapa")
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()).startswith("Region"):
            actors.destroy_actor(a)
    unreal.log("REGION mapa existente: se rehace lo generado (carpeta Region)")
else:
    if not level_editor.new_level(MAP_PATH, False):
        fail("no se pudo crear el mapa")
    unreal.log(f"REGION mapa nuevo {MAP_PATH}")
for pkg in (ROADS_PKG, TERRAIN_PKG, TOWNS_PKG):
    if eal.does_directory_exist(pkg):
        eal.delete_directory(pkg)

asphalt = pattern_material("M_Region_Asphalt", ASPHALT, 0.85)
dirt = pattern_material("M_Region_Dirt", DIRT, 0.95)
field = pattern_material("M_Region_Field", FIELD, 0.9)


def paint_material(name, color):
    """Pintura vial (termoplástica): color liso, algo brillante."""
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
t_meshes, t_locations = unreal.GeoImportLibrary.build_terrain_meshes(os.path.join(GEO_DIR, "terrain.json"), TERRAIN_PKG, field,
                                                                     HORIZON_CELL_M, HORIZON_SPACING_M, HORIZON_DROP_M)
if not t_meshes:
    fail("no se pudo armar el terreno (¿corriste build_terrain.py?)")
for mesh, loc in zip(t_meshes, t_locations):
    actor = actors.spawn_actor_from_object(mesh, loc)
    actor.set_actor_label(mesh.get_name())
    actor.set_folder_path("Region/Terrain")
    actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    # Fuera del trazado de rayos: con cientos de mallas grandes se pasa del presupuesto de memoria.
    actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
eal.save_directory(TERRAIN_PKG, only_if_is_dirty=False)
tiles = len(t_meshes)
unreal.log(f"REGION terreno: {tiles} celdas")

# --- 4. Rutas ---------------------------------------------------------------------------------
profiles = {}
for cls, values in PROFILES.items():
    prof = unreal.RoadClassProfile()
    for key, value in values.items():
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
    actor.set_folder_path("Region/Roads")
    actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    # Fuera del trazado de rayos: con cientos de mallas grandes se pasa del presupuesto de memoria.
    actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
eal.save_directory(ROADS_PKG, only_if_is_dirty=False)
unreal.log(f"REGION rutas: {len(meshes)} mallas")

# --- 4b. Pueblos y ciudades: manzanas, edificios de OSM y casas generadas (D-045) --------------
towns_json = os.path.join(GEO_DIR, "towns_geom.json")
town_meshes, town_locations = unreal.GeoImportLibrary.build_town_meshes(towns_json, TOWNS_PKG, sidewalk, wall, roof, CELL_M)
for mesh, loc in zip(town_meshes, town_locations):
    actor = actors.spawn_actor_from_object(mesh, loc)
    actor.set_actor_label(mesh.get_name())
    actor.set_folder_path("Region/Towns")
    actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    actor.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
houses = unreal.GeoImportLibrary.spawn_house_instances(unreal.EditorLevelLibrary.get_editor_world(), towns_json, TOWNS_PKG,
                                                       wall, CELL_M, "Region/Towns/Houses")
eal.save_directory(TOWNS_PKG, only_if_is_dirty=False)
unreal.log(f"REGION pueblos: {len(town_meshes)} mallas de manzanas y edificios, {houses} casas generadas")

# --- 5. Cielo, luz, reloj y clima (lo mismo que L_Proto_Depot) -------------------------------
by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
if "Sun" not in by_label:
    sun = spawn(unreal.DirectionalLight, "Sun", "Lighting", unreal.Vector(0, 0, 5000), unreal.Rotator(0, -40, 30))
    comp = sun.get_component_by_class(unreal.DirectionalLightComponent)
    comp.set_editor_property("atmosphere_sun_light", True)
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    spawn(unreal.SkyAtmosphere, "SkyAtmosphere", "Lighting")
    sky = spawn(unreal.SkyLight, "SkyLight", "Lighting", unreal.Vector(0, 0, 5000))
    sky_comp = sky.get_component_by_class(unreal.SkyLightComponent)
    sky_comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky_comp.set_editor_property("real_time_capture", True)
    spawn(unreal.ExponentialHeightFog, "HeightFog", "Lighting")
    spawn(unreal.VolumetricCloud, "VolumetricCloud", "Lighting")
    by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
for a in actors.get_all_level_actors():
    if a.get_class().get_name() in ("DayNightCycle", "WeatherSystem"):
        actors.destroy_actor(a)
sun, fog = by_label["Sun"], by_label["HeightFog"]
clock = spawn(unreal.DayNightCycle, "DayNightCycle", "Lighting", unreal.Vector(0, 0, 5000))
clock.set_editor_property("sun", sun)
clock.set_editor_property("fog", fog)
clock.set_editor_property("sun_intensity", sun.get_component_by_class(unreal.DirectionalLightComponent).get_editor_property("intensity"))
clock.set_editor_property("day_fog_color", fog.get_component_by_class(unreal.ExponentialHeightFogComponent).get_editor_property("fog_inscattering_luminance"))
weather = spawn(unreal.WeatherSystem, "WeatherSystem", "Lighting", unreal.Vector(0, 0, 5200))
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

# --- 6. Referencia geográfica -----------------------------------------------------------------
proj = region["projection"]
geo = spawn(unreal.GeoReference, "GeoReference", "Region")
geo.set_editor_property("region_name", region["name"])
geo.set_editor_property("route_ref", "RN " + region["route"]["ref"].replace("RN", "").strip())
geo.set_editor_property("lat0", proj["lat_0"])
geo.set_editor_property("lon0", proj["lon_0"])
geo.set_editor_property("origin_easting", proj["origin_easting_m"])
geo.set_editor_property("origin_northing", proj["origin_northing_m"])
posts = []
for k in kmposts:
    post = unreal.GeoKmPost()
    post.set_editor_property("km", k["km"])
    post.set_editor_property("xy", unreal.Vector2D(k["xy"][0], k["xy"][1]))
    posts.append(post)
geo.set_editor_property("km_posts", posts)

# --- 7. Camión en el carril de ida en el km de inicio, y el jugador al lado -------------------
by_km = {k["km"]: k["xy"] for k in kmposts}
p0, p1 = by_km[START_KM], by_km[START_KM + 1]
want = (p1[0] - p0[0], p1[1] - p0[1])
best = None
for e in roads["edges"]:
    if not e["main_path"] or not e["oneway"]:
        continue
    pts = e["xy"][::-1] if e["reversed"] else e["xy"]
    zs = e["z"][::-1] if e["reversed"] else e["z"]
    for a, b, za in zip(pts, pts[1:], zs):
        seg = (b[0] - a[0], b[1] - a[1])
        length = math.hypot(*seg)
        if length < 1.0 or (seg[0] * want[0] + seg[1] * want[1]) <= 0:
            continue   # carril de vuelta: va para el otro lado
        t = max(0.0, min(1.0, ((p0[0] - a[0]) * seg[0] + (p0[1] - a[1]) * seg[1]) / (length * length)))
        q = (a[0] + seg[0] * t, a[1] + seg[1] * t)
        d = math.hypot(q[0] - p0[0], q[1] - p0[1])
        if best is None or d < best[0]:
            best = (d, q, seg, za)
if best is None:
    fail("no encontré el carril de ida cerca del mojón de inicio")
_, q, seg, road_z = best
yaw = math.degrees(math.atan2(-seg[1], seg[0]))         # Unreal: Y = -norte
truck_loc = unreal.Vector(q[0] * 100.0, -q[1] * 100.0, road_z * 100.0 + 60.0)
truck = spawn(eal.load_blueprint_class(TRUCK_BP), "Truck_Mule", "Region/Gameplay", truck_loc, unreal.Rotator(0, 0, yaw))
rad = math.radians(yaw)
right = unreal.Vector(-math.sin(rad), math.cos(rad), 0.0)
fwd = unreal.Vector(math.cos(rad), math.sin(rad), 0.0)
# El jugador, 4 m a la izquierda (lado del conductor) y 3 m adelante, mirando al camión.
start = truck_loc + right * -400.0 + fwd * 300.0 + unreal.Vector(0, 0, 60.0)
spawn(unreal.PlayerStart, "PlayerStart", "Region/Gameplay", start, unreal.Rotator(0, 0, yaw + 120.0))
unreal.log(f"REGION camión en el km {START_KM}: ({q[0]:.0f}, {q[1]:.0f}) m, rumbo {yaw:.1f}°, a {best[0]:.0f} m del mojón")

if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log(f"REGION_DONE {MAP_PATH}: {houses} casas, {tiles} celdas de terreno, {len(meshes)} mallas de ruta, {len(posts)} mojones")
unreal.SystemLibrary.quit_editor()
