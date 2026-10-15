"""Fase 4.1: contratos y tablero de trabajos.

  1. Importa SourceArt/Data/Jobs/DT_Contracts.csv como DT_Contracts (Data/Cargo), con filas
     FCargoContract. Si ya existe, lo REIMPORTA (el CSV es la fuente de verdad: editar ahí).
  2. Crea BP_JobBoard (Gameplay/Jobs): poste + panel con formas simples y la tabla asignada.
     También los LUGARES de la playa donde aparece el semi (cargado) de cada oferta.
  3. Lo coloca frente al depósito de L_Proto_Depot (si no hay uno ya) y saca del mapa los semis
     sueltos (Trailer_Mule de la Fase 3): ahora cada semi pertenece a un contrato.

Formato del CSV: primera columna "---" = nombre de la fila (Id del contrato, sin espacios);
el resto, una columna por campo de FCargoContract. Pesos en números enteros (1150000).
Valores PROVISORIOS de prueba, no tarifas reales.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_jobs.py --gui
"""
import unreal

CSV = "SourceArt/Data/Jobs/DT_Contracts.csv"
TABLE_DIR = "/Game/ArgenTruck/Data/Cargo"
BOARD_DIR = "/Game/ArgenTruck/Gameplay/Jobs"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
CUBE = "/Engine/BasicShapes/Cube.Cube"
MAT_POST = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark.MI_PrototypeGrid_TopDark"
MAT_PANEL = "/Game/LevelPrototyping/Materials/MI_DefaultColorway.MI_DefaultColorway"
# Frente del depósito (su cara mira a la playa, hacia -Y), 2 m adelante.
BOARD_LOCATION = (-1000.0, 8550.0, 0.0)
# Lugares de los semis de las ofertas, en coordenadas del MAPA (se pasan a relativas al tablero).
# Perno rey en x = 25 m, filas a 8 m (y = 52/60/68 m), mirando a +X: la carrocería se extiende
# 13,5 m hacia -X. El camión (x = -16 m, y = 43 m) los rodea y retrocede para engancharlos.
# z = 20: las patas llegan 15 cm bajo el origen -> aparece 5 cm sobre el piso.
TRAILER_SLOTS = [(2500.0, 5200.0, 20.0), (2500.0, 6000.0, 20.0), (2500.0, 6800.0, 20.0)]

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("JOBSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# --- 1. Tabla de contratos ----------------------------------------------------------------
factory = unreal.CSVImportFactory()
settings = factory.get_editor_property("automated_import_settings")
settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_DATA_TABLE)
settings.set_editor_property("import_row_struct", unreal.CargoContract.static_struct())
factory.set_editor_property("automated_import_settings", settings)
task = unreal.AssetImportTask()
task.set_editor_property("filename", unreal.Paths.project_dir() + CSV)
task.set_editor_property("destination_path", TABLE_DIR)
task.set_editor_property("destination_name", "DT_Contracts")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("factory", factory)
tools.import_asset_tasks([task])
table = eal.load_asset(f"{TABLE_DIR}/DT_Contracts")
if table is None:
    fail("no se pudo importar DT_Contracts")
rows = unreal.DataTableFunctionLibrary.get_data_table_row_names(table)
unreal.log(f"JOBSETUP: DT_Contracts con filas {[str(r) for r in rows]}")
if len(rows) == 0:
    fail("DT_Contracts quedó vacía: revisar el CSV")

# --- 2. BP_JobBoard -----------------------------------------------------------------------
bp = eal.load_asset(f"{BOARD_DIR}/BP_JobBoard")
if bp is None:
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.load_class(None, "/Script/ArgenTruck.JobBoard"))
    bp = tools.create_asset("BP_JobBoard", BOARD_DIR, unreal.Blueprint, f)
cdo = unreal.get_default_object(bp.generated_class())
cube = eal.load_asset(CUBE)
post = cdo.get_editor_property("post")
post.set_editor_property("static_mesh", cube)
post.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 110.0))   # cubo de 1 m centrado
post.set_editor_property("relative_scale3d", unreal.Vector(0.15, 0.15, 2.2))   # poste de 2,2 m
post.set_material(0, eal.load_asset(MAT_POST))
panel = cdo.get_editor_property("panel")
panel.set_editor_property("static_mesh", cube)
panel.set_editor_property("relative_location", unreal.Vector(0.0, -12.0, 165.0))  # centro a 1,65 m, delante del poste
panel.set_editor_property("relative_scale3d", unreal.Vector(1.6, 0.08, 1.0))      # panel de 1,6 x 1 m, mira a -Y
panel.set_material(0, eal.load_asset(MAT_PANEL))
cdo.set_editor_property("contracts", table)
slots = []
for x, y, z in TRAILER_SLOTS:
    rel = unreal.Vector(x - BOARD_LOCATION[0], y - BOARD_LOCATION[1], z - BOARD_LOCATION[2])
    slots.append(unreal.Transform(location=rel, rotation=unreal.Rotator(0.0, 0.0, 0.0), scale=unreal.Vector(1, 1, 1)))
cdo.set_editor_property("trailer_slots", slots)
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp, only_if_is_dirty=False)

# --- 3. En el mapa --------------------------------------------------------------------------
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
if not any(a.get_class().get_name() == "BP_JobBoard_C" for a in actors.get_all_level_actors()):
    board = actors.spawn_actor_from_class(bp.generated_class(), unreal.Vector(*BOARD_LOCATION))
    board.set_actor_label("JobBoard_Depot")
    board.set_folder_path("Gameplay/Jobs")
for actor in actors.get_all_level_actors():
    if actor.get_class().get_name() == "BP_TrailerMule_C":
        unreal.log(f"JOBSETUP: se saca el semi suelto {actor.get_actor_label()}")
        actors.destroy_actor(actor)
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")

unreal.log("JOBSETUP_DONE")
unreal.SystemLibrary.quit_editor()
