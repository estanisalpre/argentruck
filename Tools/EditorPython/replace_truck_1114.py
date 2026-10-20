"""Cambia el camión mula por el 1114 con su acoplado (D-057) en los mapas que ya existen.

En cada mapa (L_Proto_Depot y, si está armado, L_BuenosAires): busca el camión mula, pone en su
lugar (misma posición y rumbo, misma carpeta) el 1114 con el acoplado enganchado detrás, y borra la
mula. Si el mapa ya tiene el 1114, no hace nada. La partida guardada del usuario NO se toca: al
cargarla, el 1114 aparece donde había quedado el camión y el acoplado, enganchado detrás.
La mula (assets) NO se borra: la siguen usando las pruebas viejas (simulate_*).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/replace_truck_1114.py --gui
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_place_tools import TRAILER_CLASSES, place_truck  # noqa: E402

MAPS = ["/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot", "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"]
eal = unreal.EditorAssetLibrary
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
done = 0
for map_path in MAPS:
    if not eal.does_asset_exist(map_path):
        unreal.log(f"REPLACE1114: {map_path} no existe (no está armado): se saltea")
        continue
    if not level_editor.load_level(map_path):
        unreal.log_error(f"REPLACE1114_ABORT: no se pudo abrir {map_path}")
        raise SystemExit(1)
    level = list(actors.get_all_level_actors())
    if any(a.get_class().get_name() == "BP_Truck1114_C" for a in level):
        unreal.log(f"REPLACE1114: {map_path} ya tiene el 1114")
        continue
    mules = [a for a in level if a.get_class().get_name() == "BP_TruckMule_C"]
    if not mules:
        unreal.log_warning(f"REPLACE1114: {map_path} no tiene camión mula: no se pone nada")
        continue
    for a in level:   # acoplados sueltos de una corrida anterior
        if a.get_class().get_name() in TRAILER_CLASSES:
            actors.destroy_actor(a)
    for mule in mules:
        loc, rot = mule.get_actor_location(), mule.get_actor_rotation()
        folder = str(mule.get_folder_path())
        always = not mule.get_editor_property("is_spatially_loaded")
        truck, trailer = place_truck(actors, loc, unreal.Rotator(0.0, 0.0, rot.yaw), folder, always)
        unreal.log(f"REPLACE1114: {map_path}: {mule.get_actor_label()} -> {truck.get_actor_label()} + "
                   f"{trailer.get_actor_label()} en ({loc.x:.0f}, {loc.y:.0f}, {loc.z:.0f}), rumbo {rot.yaw:.0f}°")
        actors.destroy_actor(mule)
    if not level_editor.save_current_level():
        unreal.log_error(f"REPLACE1114_ABORT: no se pudo guardar {map_path}")
        raise SystemExit(1)
    done += 1
unreal.log(f"REPLACE1114_DONE {done} mapas")
unreal.SystemLibrary.quit_editor()
