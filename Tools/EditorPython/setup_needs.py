"""Fase 5.2: necesidades del chofer y productos del minimercado.

  1. DA_DriverNeeds (Data/Needs, UDriverNeedsSpec): velocidades y efectos. Si ya existe NO se
     pisa (se ajusta a mano en el editor).
  2. Se lo asigna al componente Needs de BP_DriverCharacter.
  3. Importa SourceArt/Data/Shop/DT_ShopItems.csv como DT_ShopItems (Data/Shop), filas
     FShopItem. Si ya existe, lo REIMPORTA (el CSV es la fuente de verdad). Precios de prueba.
El mostrador (BP_ShopCounter) lo arma setup_service_station.py.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_needs.py --gui
"""
import unreal

NEEDS_DIR = "/Game/ArgenTruck/Data/Needs"
SHOP_DIR = "/Game/ArgenTruck/Data/Shop"
CSV = "SourceArt/Data/Shop/DT_ShopItems.csv"
DRIVER_BP = "/Game/ArgenTruck/Characters/Driver/BP_DriverCharacter"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fail(msg):
    unreal.log_error("NEEDSSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# 1. Data Asset (valores por defecto de la clase C++).
spec = eal.load_asset(f"{NEEDS_DIR}/DA_DriverNeeds")
if spec is None:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.DriverNeedsSpec)
    spec = tools.create_asset("DA_DriverNeeds", NEEDS_DIR, unreal.DriverNeedsSpec, factory)
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    unreal.log("NEEDSSETUP: creado DA_DriverNeeds")

# 2. Personaje.
bp = eal.load_asset(DRIVER_BP)
if bp is None:
    fail("no existe BP_DriverCharacter")
cdo = unreal.get_default_object(bp.generated_class())
cdo.get_editor_property("needs").set_editor_property("spec", spec)
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp, only_if_is_dirty=False)

# 3. Productos.
factory = unreal.CSVImportFactory()
settings = factory.get_editor_property("automated_import_settings")
settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_DATA_TABLE)
settings.set_editor_property("import_row_struct", unreal.ShopItem.static_struct())
factory.set_editor_property("automated_import_settings", settings)
task = unreal.AssetImportTask()
task.set_editor_property("filename", unreal.Paths.project_dir() + CSV)
task.set_editor_property("destination_path", SHOP_DIR)
task.set_editor_property("destination_name", "DT_ShopItems")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("factory", factory)
tools.import_asset_tasks([task])
table = eal.load_asset(f"{SHOP_DIR}/DT_ShopItems")
rows = unreal.DataTableFunctionLibrary.get_data_table_row_names(table) if table else []
if len(rows) == 0:
    fail("DT_ShopItems quedó vacía: revisar el CSV")
unreal.log(f"NEEDSSETUP_DONE productos: {[str(r) for r in rows]}")
unreal.SystemLibrary.quit_editor()
