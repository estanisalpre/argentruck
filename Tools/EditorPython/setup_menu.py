"""Menú principal y pantallas de carga (D-064): datos en Unreal.

  1. SourceArt/Data/UI/DT_LoadingTips.csv -> DT_LoadingTips (datos curiosos de rutas argentinas y consejos).
  2. SourceArt/UI/Loading/T_Loading_*.png -> texturas de interfaz (sin mipmaps) para la pantalla de carga.
  3. DA_MenuStyle: imágenes, consejos, licencias de la pantalla inicial, versión y tiempos.
  4. BP_ArgenTruckPlayerController: su menú (componente FrontEnd) usa DA_MenuStyle.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_menu.py --gui
"""
import glob
import os

import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = unreal.Paths.project_dir()
DATA_DIR = "/Game/ArgenTruck/Data/UI"
IMG_DIR = "/Game/ArgenTruck/UI/Loading"
PC_BP = "/Game/ArgenTruck/Core/BP_ArgenTruckPlayerController"

# Licencias y avisos de la pantalla inicial (una por renglón). Atribuciones obligatorias: OpenStreetMap (ODbL)
# y Copernicus DEM (ver D-039 y D-043); el resto, por buena práctica.
LICENSES = "\n".join([
    "Desarrollado con Unreal® Engine. Unreal® y su logo son marcas comerciales o marcas registradas de Epic Games, Inc. en los Estados Unidos y en otros países.",
    "Datos de mapas © colaboradores de OpenStreetMap, disponibles bajo la Open Database License (ODbL).",
    "Relieve: Copernicus DEM GLO-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, provisto en el marco del programa Copernicus por la Unión Europea y la ESA.",
    "Clima: normales climatológicas 1991-2020 del Servicio Meteorológico Nacional (SMN), vía NOAA/NCEI. Tipografía Roboto (Apache License 2.0). Contenido de Fab bajo su licencia.",
    "Las empresas, marcas y vehículos del juego son ficticios: cualquier parecido con marcas reales es pura coincidencia.",
    "© 2026 Camionero Argentino. Todos los derechos reservados.",
])


def fail(msg):
    unreal.log_error("MENUSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# 1. Datos curiosos y consejos.
factory = unreal.CSVImportFactory()
settings = factory.get_editor_property("automated_import_settings")
settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_DATA_TABLE)
settings.set_editor_property("import_row_struct", unreal.LoadingTipRow.static_struct())
factory.set_editor_property("automated_import_settings", settings)
task = unreal.AssetImportTask()
task.set_editor_property("filename", os.path.join(ROOT, "SourceArt", "Data", "UI", "DT_LoadingTips.csv"))
task.set_editor_property("destination_path", DATA_DIR)
task.set_editor_property("destination_name", "DT_LoadingTips")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("factory", factory)
tools.import_asset_tasks([task])
tips = eal.load_asset(f"{DATA_DIR}/DT_LoadingTips")
rows = unreal.DataTableFunctionLibrary.get_data_table_row_names(tips) if tips else []
if len(rows) < 10:
    fail(f"DT_LoadingTips con {len(rows)} filas")

# 2. Imágenes de la pantalla de carga.
images = []
for png in sorted(glob.glob(os.path.join(ROOT, "SourceArt", "UI", "Loading", "T_Loading_*.png"))):
    name = os.path.splitext(os.path.basename(png))[0]
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", png)
    task.set_editor_property("destination_path", IMG_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    tex = eal.load_asset(f"{IMG_DIR}/{name}")
    if tex is None:
        fail(f"no se importó {name}")
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("never_stream", True)
    eal.save_loaded_asset(tex, only_if_is_dirty=False)
    images.append(tex)

# 3. DA_MenuStyle.
style = eal.load_asset(f"{DATA_DIR}/DA_MenuStyle")
if style is None:
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.MenuStyle)
    style = tools.create_asset("DA_MenuStyle", DATA_DIR, unreal.MenuStyle, f)
style.modify()
style.set_editor_property("loading_images", images)
style.set_editor_property("tips", tips)
style.set_editor_property("licenses", unreal.Text(LICENSES))
style.set_editor_property("version_text", unreal.Text("Fase 8 · versión de desarrollo"))
eal.save_loaded_asset(style, only_if_is_dirty=False)

# 4. El menú del controlador del jugador usa el estilo.
bp = eal.load_asset(PC_BP)
if bp is None:
    fail("no está BP_ArgenTruckPlayerController")
cdo = unreal.get_default_object(bp.generated_class())
front = cdo.get_editor_property("front_end")
if front is None:
    fail("el controlador no tiene el componente FrontEnd (¿compilado?)")
front.set_editor_property("style", style)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp, only_if_is_dirty=False)
unreal.log(f"MENUSETUP_DONE {len(rows)} datos y consejos, {len(images)} imágenes, DA_MenuStyle en el controlador")
unreal.SystemLibrary.quit_editor()
