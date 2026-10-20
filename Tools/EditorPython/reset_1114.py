"""Borra lo generado del camión 1114 y del acoplado (D-057) para regenerarlo desde cero.

Borra las carpetas Vehicles/Trucks/T1114 y Vehicles/Trailers/Acoplado (con Dolly) y SM_LampRound.
NO borra los Data Assets (DA_Truck_1114, DA_Trailer_Acoplado*, en Data/Vehicles): guardan los
ajustes del usuario. Antes saca el 1114 y los acoplados de los mapas (los vuelve a poner
replace_truck_1114.py, que en ese caso necesita la mula: correr esto solo para regenerar).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/reset_1114.py --gui
"""
import unreal

FOLDERS = ["/Game/ArgenTruck/Vehicles/Trucks/T1114", "/Game/ArgenTruck/Vehicles/Trailers/Acoplado/Dolly",
           "/Game/ArgenTruck/Vehicles/Trailers/Acoplado"]
EXTRA = ["/Game/ArgenTruck/Vehicles/Lights/SM_LampRound"]
MAPS = ["/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot", "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"]
CLASSES = {"BP_Truck1114_C", "BP_Acoplado_C", "BP_AcopladoDolly_C"}
eal = unreal.EditorAssetLibrary
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

for map_path in MAPS:
    if not eal.does_asset_exist(map_path) or not level_editor.load_level(map_path):
        continue
    gone = [a for a in actors.get_all_level_actors() if a.get_class().get_name() in CLASSES]
    for a in gone:
        actors.destroy_actor(a)
    if gone:
        level_editor.save_current_level()
        unreal.log(f"RESET1114: {len(gone)} actores sacados de {map_path}")
level_editor.new_level("/Temp/Untitled_Reset1114")   # que ningún mapa abierto retenga los assets
count = 0
for folder in FOLDERS:
    for path in eal.list_assets(folder, recursive=False):
        if eal.delete_asset(path.split(".")[0]):
            count += 1
for path in EXTRA:
    if eal.does_asset_exist(path) and eal.delete_asset(path):
        count += 1
left = [p for f in FOLDERS for p in eal.list_assets(f, recursive=False)]
if left:
    unreal.log_error(f"RESET1114_ABORT: no se pudieron borrar {left}")
else:
    unreal.log(f"RESET1114_DONE {count} assets borrados")
unreal.SystemLibrary.quit_editor()
