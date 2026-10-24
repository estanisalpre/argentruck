"""Borra lo generado del acoplado cerealero (D-068) para regenerarlo desde cero.

Borra las carpetas Vehicles/Trailers/AcopladoCerealero (con Dolly) y Vehicles/Trailers/Paint (materiales de
pintura) y saca los acoplados cerealeros de L_Proto_Depot (el playón lo rehace setup_trailer_showroom.py).
NO borra los Data Assets (DA_Trailer_AcopladoCerealero*, DT_TrailerPaints, DA_Lights_*: en Data/Vehicles),
que guardan los ajustes del usuario.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/reset_acoplado_cerealero.py --gui
"""
import unreal

FOLDERS = ["/Game/ArgenTruck/Vehicles/Trailers/AcopladoCerealero/Dolly", "/Game/ArgenTruck/Vehicles/Trailers/AcopladoCerealero",
           "/Game/ArgenTruck/Vehicles/Trailers/Paint"]
MAPS = ["/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"]
CLASSES = {"BP_AcopladoCerealero_C", "BP_AcopladoCerealeroDolly_C"}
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
        unreal.log(f"ACCEREALRESET: {len(gone)} actores sacados de {map_path}")
level_editor.new_level("/Temp/Untitled_ResetCerealero")   # que ningún mapa abierto retenga los assets
count = 0
for folder in FOLDERS:
    for path in eal.list_assets(folder, recursive=False):
        if eal.delete_asset(path.split(".")[0]):
            count += 1
left = [p for f in FOLDERS for p in eal.list_assets(f, recursive=False)]
if left:
    unreal.log_error(f"ACCEREALRESET_ABORT: no se pudieron borrar {left}")
else:
    unreal.log(f"ACCEREALRESET_DONE {count} assets borrados")
unreal.SystemLibrary.quit_editor()
