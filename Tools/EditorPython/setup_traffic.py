"""Datos del tránsito (Fase 8, T1; D-062) y conexión con la red del mapa.

  1. Importa SourceArt/Data/Traffic/DT_SpeedLimits.csv -> DT_SpeedLimits (art. 51, Ley 24.449).
  2. Tipos de vehículo de PRUEBA (cajas de colores hasta que estén los modelos de Blender):
     DA_TV_TestCar (auto, azul), DA_TV_TestTruck (camión con semi, rojo), DA_TV_TestMoto (moto, amarillo).
     Se rehacen con estos valores cada vez (no tocarlos a mano: cambiar acá).
  3. DA_Traffic: la tabla, los tipos, el material de las cajas, el perfil de los conductores y CUÁNTO
     tránsito hay (T3): por km de carril según la vía, según la hora y según la ruta (más camiones en algunas).
  4. Se lo pone a la red del tránsito (TrafficNetwork) de L_BuenosAires y lo guarda.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_traffic.py --gui
"""
import unreal

DATA_DIR = "/Game/ArgenTruck/Data/Traffic"
CSV = "SourceArt/Data/Traffic/DT_SpeedLimits.csv"
MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
CUBE = "/Engine/BasicShapes/Cube"
BOX_MATERIAL = "/Engine/BasicShapes/BasicShapeMaterial"   # tiene el parámetro "Color"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

# (nombre, tipo, tamaño m, acelera, frena normal, frena máx., máx. km/h, costado m/s², color, peso en ruta,
#  tiempo de seguimiento s, distancia quieto m, peso en pueblos)
# Valores típicos: auto ~2 m/s² de aceleración normal; camión cargado ~0,6; moto ~3; seguir a ~1,5 s (camión 2 s).
# Supuestos de diseño.
TEST_TYPES = [
    ("DA_TV_TestCar", unreal.TrafficVehicleKind.CAR, (4.3, 1.8, 1.5), 2.0, 2.2, 7.0, 150.0, 2.5, (0.10, 0.30, 0.90), 6.0, 1.5, 3.0, 10.0),
    ("DA_TV_TestTruck", unreal.TrafficVehicleKind.TRUCK, (18.5, 2.6, 3.8), 0.6, 1.5, 5.0, 95.0, 1.5, (0.85, 0.10, 0.08), 3.0, 2.0, 4.0, 1.0),
    ("DA_TV_TestMoto", unreal.TrafficVehicleKind.MOTO, (2.1, 0.8, 1.4), 3.0, 2.5, 7.5, 140.0, 3.5, (0.95, 0.80, 0.10), 1.0, 1.2, 2.5, 6.0),
]


# CUÁNTO tránsito (T3; supuestos de diseño, para ajustar jugando). Vehículos por km de CARRIL a la hora pico:
# en una ruta de doble mano, 0,7 = uno cada ~1,4 km por mano. Calles 0,1: un pueblo tiene cientos de km de calle.
C = unreal.TrafficRoadCategory
DENSITY = {C.RURAL: 0.7, C.SEMI_MOTORWAY: 0.8, C.MOTORWAY: 1.0, C.ROUTE_URBAN: 1.0, C.URBAN_AVENUE: 1.0, C.URBAN_STREET: 0.1}
# Por hora (0 = medianoche): poco a la madrugada, lleno de 8 a 19.
HOURS = [0.15, 0.1, 0.08, 0.08, 0.1, 0.25, 0.5, 0.8, 1.0, 1.0, 0.95, 0.95, 1.0, 0.95, 0.9, 0.95, 1.0, 1.0, 1.0, 0.9, 0.7, 0.5, 0.35, 0.25]
# Por ruta: las de los puertos y Buenos Aires, más cargadas y con más camiones (pedido del usuario).
ROUTE_DENSITY = {"RN7": 1.4, "RN8": 1.6, "RN9": 1.6, "RN12": 1.2, "RN188": 0.7}
ROUTE_TRUCKS = {"RN7": 1.5, "RN8": 1.8, "RN9": 1.6, "RN12": 1.3, "RN188": 0.8}


def fail(msg):
    unreal.log_error("TRAFFICSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def data_asset(name, cls):
    path = f"{DATA_DIR}/{name}"
    asset = eal.load_asset(path)
    if asset is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", cls)
        asset = tools.create_asset(name, DATA_DIR, cls, factory)
    return asset


# 1. Tabla de velocidades.
factory = unreal.CSVImportFactory()
settings = factory.get_editor_property("automated_import_settings")
settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_DATA_TABLE)
settings.set_editor_property("import_row_struct", unreal.TrafficSpeedLimitRow.static_struct())
factory.set_editor_property("automated_import_settings", settings)
task = unreal.AssetImportTask()
task.set_editor_property("filename", unreal.Paths.project_dir() + CSV)
task.set_editor_property("destination_path", DATA_DIR)
task.set_editor_property("destination_name", "DT_SpeedLimits")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("factory", factory)
tools.import_asset_tasks([task])
table = eal.load_asset(f"{DATA_DIR}/DT_SpeedLimits")
rows = [str(r) for r in unreal.DataTableFunctionLibrary.get_data_table_row_names(table)] if table else []
if len(rows) != 6:
    fail(f"DT_SpeedLimits con filas {rows} (se esperaban 6)")

# 2. Tipos de prueba.
cube = eal.load_asset(CUBE)
specs = []
for name, kind, size, acc, comfort, brake, vmax, lateral, color, weight, headway, gap, weight_town in TEST_TYPES:
    spec = data_asset(name, unreal.TrafficVehicleSpec)
    spec.modify()
    spec.set_editor_property("kind", kind)
    spec.set_editor_property("size_m", unreal.Vector(*size))
    spec.set_editor_property("max_accel", acc)
    spec.set_editor_property("comfort_decel", comfort)
    spec.set_editor_property("max_decel", brake)
    spec.set_editor_property("max_speed_kmh", vmax)
    spec.set_editor_property("lateral_accel", lateral)
    spec.set_editor_property("mesh", cube)
    spec.set_editor_property("color", unreal.LinearColor(*color, 1.0))
    spec.set_editor_property("weight", weight)
    spec.set_editor_property("time_headway", headway)
    spec.set_editor_property("min_gap_m", gap)
    spec.set_editor_property("weight_town", weight_town)
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    specs.append(spec)

# 3. DA_Traffic.
traffic = data_asset("DA_Traffic", unreal.TrafficSettings)
traffic.modify()
traffic.set_editor_property("speed_limits", table)
# Los tipos de prueba se rehacen; los modelos (setup_traffic_models.py) que ya estaban se conservan.
others = [v for v in traffic.get_editor_property("vehicles") if v and not v.get_name().startswith("DA_TV_Test")]
traffic.set_editor_property("vehicles", specs + others)
traffic.set_editor_property("test_material", eal.load_asset(BOX_MATERIAL))
traffic.set_editor_property("density_per_km", DENSITY)
traffic.set_editor_property("hour_factor", HOURS)
traffic.set_editor_property("route_density", {unreal.Name(k): v for k, v in ROUTE_DENSITY.items()})
traffic.set_editor_property("route_truck_factor", {unreal.Name(k): v for k, v in ROUTE_TRUCKS.items()})
eal.save_loaded_asset(traffic, only_if_is_dirty=False)

# 4. En la red del mapa.
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir L_BuenosAires")
network = next((a for a in actors.get_all_level_actors() if a.get_class().get_name() == "TrafficNetwork"), None)
if network is None:
    fail("L_BuenosAires no tiene TrafficNetwork (correr la cola transito)")
network.modify()
network.set_editor_property("settings", traffic)
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log(f"TRAFFICSETUP_DONE DT_SpeedLimits {rows}, {len(specs)} tipos de prueba, DA_Traffic en la red del mapa")
unreal.SystemLibrary.quit_editor()
