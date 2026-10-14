"""Crea el mapa de pruebas L_Proto_Depot (blockout del MVP).

Contenido: suelo, tramo recto de ruta de dos carriles con banquinas, playa de
estacionamiento, depósito simple, iluminación dinámica (sol + cielo + niebla) y
PlayerStart. Todo con geometría provisional del motor y materiales de grilla.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/create_prototype_map.py --gui
No sobrescribe: si el mapa ya existe, aborta.

Unidades: Unreal usa centímetros. Los valores se escriben en metros y se convierten con M().
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"

CUBE = "/Engine/BasicShapes/Cube.Cube"  # 100 cm, pivote centrado
MAT_GROUND = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray.MI_PrototypeGrid_Gray"
MAT_DARK = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark.MI_PrototypeGrid_TopDark"
MAT_BUILDING = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray_02.MI_PrototypeGrid_Gray_02"


def M(meters):
    return meters * 100.0


# Dimensiones (metros). Calzada de ruta nacional de dos carriles: 2 x 3,65 m (= 7,3 m).
ROAD_LENGTH = 2000.0
ROAD_WIDTH = 7.3
SHOULDER_WIDTH = 2.5
ROAD_Y = 0.0
PARKING_SIZE = (120.0, 60.0)
PARKING_CENTER = (0.0, 50.0)
DEPOT_SIZE = (40.0, 25.0, 9.0)
DEPOT_CENTER = (0.0, 100.0)
GROUND_SIZE = (ROAD_LENGTH + 200.0, 400.0)

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary


def finish():
    unreal.SystemLibrary.quit_editor()


def fail(msg):
    unreal.log_error("PROTOMAP_ABORT: " + msg)
    finish()
    raise SystemExit(1)


def box(label, folder, center_m, size_m, material):
    """Bloque de cubo escalado. center_m = (x, y, z_base) en metros; la base queda en z_base."""
    x, y, z_base = center_m
    sx, sy, sz = size_m
    location = unreal.Vector(M(x), M(y), M(z_base + sz / 2.0))
    actor = actors.spawn_actor_from_object(eal.load_asset(CUBE), location)
    actor.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    smc = actor.static_mesh_component
    smc.set_material(0, eal.load_asset(material))
    smc.set_mobility(unreal.ComponentMobility.STATIC)
    return actor


def spawn(cls, label, folder, location=unreal.Vector(0, 0, 0), rotation=unreal.Rotator(0, 0, 0)):
    actor = actors.spawn_actor_from_class(cls, location, rotation)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


if eal.does_asset_exist(MAP_PATH):
    fail(f"{MAP_PATH} ya existe; borralo a mano si querés regenerarlo")

if not level_editor.new_level(MAP_PATH, False):
    fail("no se pudo crear el nivel")

# --- Terreno e infraestructura (la superficie superior de todo queda en z = 0) ---
box("Ground", "Environment", (0, 0, -1.0), (GROUND_SIZE[0], GROUND_SIZE[1], 1.0), MAT_GROUND)
box("Road_Main", "Environment/Road", (0, ROAD_Y, -0.98), (ROAD_LENGTH, ROAD_WIDTH, 1.0), MAT_DARK)
for side in (-1, 1):
    offset = side * (ROAD_WIDTH + SHOULDER_WIDTH) / 2.0
    name = "Road_Shoulder_" + ("S" if side < 0 else "N")
    box(name, "Environment/Road", (0, ROAD_Y + offset, -0.99), (ROAD_LENGTH, SHOULDER_WIDTH, 1.0), MAT_GROUND)

# Acceso ruta -> playa de estacionamiento
access_len = PARKING_CENTER[1] - PARKING_SIZE[1] / 2.0 - ROAD_WIDTH / 2.0
box("Road_Access", "Environment/Road", (0, ROAD_WIDTH / 2.0 + access_len / 2.0, -0.98), (12.0, access_len, 1.0), MAT_DARK)
box("Parking", "Environment/Depot", (PARKING_CENTER[0], PARKING_CENTER[1], -0.98), (PARKING_SIZE[0], PARKING_SIZE[1], 1.0), MAT_DARK)
box("Depot_Building", "Environment/Depot", (DEPOT_CENTER[0], DEPOT_CENTER[1], 0.0), DEPOT_SIZE, MAT_BUILDING)

# --- Iluminación dinámica (Lumen) ---
sun = spawn(unreal.DirectionalLight, "Sun", "Lighting", unreal.Vector(0, 0, M(50)), unreal.Rotator(0, -40, 30))
sun_comp = sun.get_component_by_class(unreal.DirectionalLightComponent)
sun_comp.set_editor_property("atmosphere_sun_light", True)
sun_comp.set_mobility(unreal.ComponentMobility.MOVABLE)

spawn(unreal.SkyAtmosphere, "SkyAtmosphere", "Lighting")
sky = spawn(unreal.SkyLight, "SkyLight", "Lighting", unreal.Vector(0, 0, M(50)))
sky_comp = sky.get_component_by_class(unreal.SkyLightComponent)
sky_comp.set_mobility(unreal.ComponentMobility.MOVABLE)
sky_comp.set_editor_property("real_time_capture", True)
spawn(unreal.ExponentialHeightFog, "HeightFog", "Lighting")
spawn(unreal.VolumetricCloud, "VolumetricCloud", "Lighting")

# --- Jugador: aparece en la playa, mirando hacia el depósito ---
spawn(unreal.PlayerStart, "PlayerStart", "Gameplay",
      unreal.Vector(M(PARKING_CENTER[0] - 20.0), M(PARKING_CENTER[1] - 15.0), M(1.0)),
      unreal.Rotator(0, 0, 90))

if not level_editor.save_current_level():
    fail("no se pudo guardar el nivel")

unreal.log("PROTOMAP_DONE")
finish()
