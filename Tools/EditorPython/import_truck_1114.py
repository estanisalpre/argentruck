"""Importa el camión 1114 (D-057) y el vidrio redondo de los faros, y verifica que llegaron bien.

Crea:
  /Game/ArgenTruck/Vehicles/Trucks/T1114/: SKM_Truck1114, SK_Truck1114 y MI_Truck1114_* (una
      instancia de material por ranura: carrocería, cromo, caja, tapizado...).
  /Game/ArgenTruck/Vehicles/Lights/SM_LampRound: vidrio redondo (lo usan las luces del 1114).
Las medidas y huesos esperados salen de SourceArt/Vehicles/Trucks/T1114/Truck1114_points.json
(lo escribe Tools/Blender/make_truck_1114.py): si no coinciden, aborta (T1114IMPORT_ABORT).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/import_truck_1114.py --gui
(o todo junto con Tools/Scripts/rebuild_1114.sh). No sobrescribe: si SKM_Truck1114 ya existe, aborta.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import import_vehicle  # noqa: E402

PROJECT = unreal.Paths.project_dir()
DEST = "/Game/ArgenTruck/Vehicles/Trucks/T1114"
FOLDER = os.path.join(PROJECT, "SourceArt", "Vehicles", "Trucks", "T1114")
LAMP_DEST = "/Game/ArgenTruck/Vehicles/Lights"
LAMP_FBX = os.path.join(PROJECT, "SourceArt", "Vehicles", "Lights", "SM_LampRound.fbx")
eal = unreal.EditorAssetLibrary


def import_static(fbx, dest, name):
    """Importa una malla estática simple (sin materiales: la luz pone el suyo)."""
    if eal.does_asset_exist(f"{dest}/{name}"):
        return
    options = unreal.FbxImportUI()
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = eal.load_asset(f"{dest}/{name}")
    if mesh is None:
        raise RuntimeError(f"no se pudo importar {name}")
    extent = mesh.get_bounds().box_extent
    unreal.log(f"T1114IMPORT: {name} mide {extent.x * 2:.0f} x {extent.y * 2:.0f} x {extent.z * 2:.0f} cm")
    if abs(extent.x * 2 - 100) > 2 or abs(extent.y * 2 - 100) > 2:
        raise RuntimeError(f"{name} no mide 100 cm (revisar la exportación en cm)")


try:
    with open(os.path.join(FOLDER, "Truck1114_points.json"), encoding="utf-8") as fh:
        points = json.load(fh)
    bones = {name: tuple(p) for name, p in points["bones"].items()}
    import_vehicle(os.path.join(FOLDER, "SKM_Truck1114.fbx"), DEST, "Truck1114", points["length_cm"], points["height_cm"],
                   bones, log=lambda m: unreal.log(f"T1114IMPORT: {m}"), expected_min_z=points["min_z_cm"])
    import_static(LAMP_FBX, LAMP_DEST, "SM_LampRound")
    unreal.log("T1114IMPORT_DONE")
except (RuntimeError, OSError, KeyError) as error:
    unreal.log_error(f"T1114IMPORT_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
