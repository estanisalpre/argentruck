"""Grilla de carga del mapa de la provincia (D-051) sin regenerar: celdas de 4 km cargadas a menos
de 8 km del jugador, y el horizonte (SM_Horizon_*) siempre cargado. Lo mismo que hace
setup_region.py al armar una región; esto sirve para un mapa ya armado.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_province_streaming.py --gui
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if level_editor.load_level(MAP_PATH):
    world = unreal.EditorLevelLibrary.get_editor_world()
    descs = [d for d in (unreal.WorldPartitionBlueprintLibrary.get_intersecting_actor_descs(
        unreal.WorldPartitionBlueprintLibrary.get_editor_world_bounds()) or []) if str(d.label).startswith("SM_Horizon")]
    unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
    n = 0
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith("SM_Horizon") and a.get_editor_property("is_spatially_loaded"):
            a.set_editor_property("is_spatially_loaded", False)
            n += 1
    grids = unreal.GeoImportLibrary.configure_world_partition_streaming(world, 4000.0, 8000.0)
    level_editor.save_current_level()
    unreal.log(f"STREAMING {grids} grillas configuradas; {n} celdas de horizonte siempre cargadas")
unreal.SystemLibrary.quit_editor()
