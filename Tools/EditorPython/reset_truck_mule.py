"""Borra la mula y todo lo generado a partir de ella, para regenerarla desde cero.

Quita las instancias de BP_TruckMule del mapa y borra los assets de Vehicles/Trucks/Mule/
(todos generados por import_truck_mule.py / setup_truck_mule.py). Antes comprueba que nada
FUERA de esa carpeta (salvo el mapa de pruebas) los use; si algo los usa, aborta.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/reset_truck_mule.py --gui
(o todo junto con Tools/Scripts/rebuild_truck_mule.sh)
"""
import unreal

MULE = "/Game/ArgenTruck/Vehicles/Trucks/Mule"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
eal = unreal.EditorAssetLibrary
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("RESETMULE_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


reg = unreal.AssetRegistryHelpers.get_asset_registry()
packages = [p.split(".")[0] for p in eal.list_assets(MULE, recursive=False)]
for pkg in packages:
    for ref in reg.get_referencers(pkg, unreal.AssetRegistryDependencyOptions()) or []:
        ref = str(ref)
        if not ref.startswith(MULE) and ref != MAP_PATH:
            fail(f"{pkg} lo usa {ref}")

if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
for actor in actors.get_all_level_actors():
    if actor.get_class().get_name() == "BP_TruckMule_C":
        actors.destroy_actor(actor)
level_editor.save_current_level()

for pkg in packages:
    eal.delete_asset(pkg)
left = eal.list_assets(MULE, recursive=False)
if left:
    fail(f"no se pudieron borrar: {left}")
unreal.log(f"RESETMULE_DONE borrados {len(packages)} assets")
unreal.SystemLibrary.quit_editor()
