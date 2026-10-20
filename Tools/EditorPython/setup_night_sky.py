"""Pone el cielo estrellado (D-061) en los mapas que ya tienen reloj del día, sin rearmarlos:
L_Proto_Depot y L_BuenosAires (su DayNightCycle está siempre cargado). Crea M_NightSky si falta.
Re-ejecutable. Para cambiar el material: subir MATERIAL_VERSION en night_sky_tools.py y correr esto.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_night_sky.py --gui
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import night_sky_tools  # noqa: E402

MAPS = ["/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot", "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"]
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

night_sky_tools.ensure_material()
done = []
for path in MAPS:
    if not unreal.EditorAssetLibrary.does_asset_exist(path) or not level_editor.load_level(path):
        unreal.log_warning(f"NIGHTSKY no se pudo abrir {path}")
        continue
    clocks = [a for a in actors.get_all_level_actors() if a.get_class().get_name() == "DayNightCycle"]
    for clock in clocks:
        night_sky_tools.apply(clock)
    if clocks and level_editor.save_current_level():
        done.append(path.rsplit("/", 1)[-1])
unreal.log(f"NIGHTSKY_DONE estrellas en {', '.join(done) or 'ningún mapa'}")
unreal.SystemLibrary.quit_editor()
