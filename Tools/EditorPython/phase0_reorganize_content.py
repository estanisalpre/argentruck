"""Fase 0: limpia el contenido de la plantilla y lo mueve a /Game/ArgenTruck.

- Borra las variantes de la plantilla (Combat, Platforming, SideScrolling), el mapa
  de la plantilla y los interactuables de LevelPrototyping que solo usaban esos mapas.
- Mueve los Blueprints e Input que sí reutilizamos a la estructura del proyecto.
- Corrige redirectores para que no queden referencias colgadas.

Aborta sin modificar nada si algún asset a borrar es referenciado desde fuera del
conjunto a borrar. Script de un solo uso: se conserva como registro de la migración.
"""
import os
import shutil

import unreal

DELETE_DIRS = [
    "/Game/Variant_Combat",
    "/Game/Variant_Platforming",
    "/Game/Variant_SideScrolling",
    "/Game/LevelPrototyping/Interactable",
]
# Los actores externos (One File Per Actor) de los mapas borrados no se pueden cargar
# una vez borrado su mapa, por lo que DeleteDirectory falla. Solo los referencian sus
# propios mapas, así que se eliminan del disco tras borrar los mapas.
EXTERNAL_DIRS = [
    f"{root}/{folder}"
    for root in ("__ExternalActors__", "__ExternalObjects__")
    for folder in ("Variant_Combat", "Variant_Platforming", "Variant_SideScrolling", "ThirdPerson")
]
DELETE_ASSETS = [
    "/Game/ThirdPerson/Lvl_ThirdPerson",
    "/Game/ThirdPerson/MI_ThirdPersonColWay",
]
MOVES = {
    "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter": "/Game/ArgenTruck/Characters/Driver/BP_DriverCharacter",
    "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode": "/Game/ArgenTruck/Core/BP_ArgenTruckGameMode",
    "/Game/ThirdPerson/Blueprints/BP_ThirdPersonPlayerController": "/Game/ArgenTruck/Core/BP_ArgenTruckPlayerController",
    "/Game/Input/Actions/IA_Jump": "/Game/ArgenTruck/Input/Actions/IA_Jump",
    "/Game/Input/Actions/IA_Look": "/Game/ArgenTruck/Input/Actions/IA_Look",
    "/Game/Input/Actions/IA_MouseLook": "/Game/ArgenTruck/Input/Actions/IA_MouseLook",
    "/Game/Input/Actions/IA_Move": "/Game/ArgenTruck/Input/Actions/IA_Move",
    "/Game/Input/IMC_Default": "/Game/ArgenTruck/Input/Contexts/IMC_OnFoot",
    "/Game/Input/IMC_MouseLook": "/Game/ArgenTruck/Input/Contexts/IMC_MouseLook",
    # Soporte táctil heredado de la plantilla: se elimina al rehacer el personaje (Fase 1).
    "/Game/Input/Touch/BPI_TouchInterface": "/Game/ArgenTruck/Input/Touch/BPI_TouchInterface",
    "/Game/Input/Touch/UI_Thumbstick": "/Game/ArgenTruck/Input/Touch/UI_Thumbstick",
    "/Game/Input/Touch/UI_TouchSimple": "/Game/ArgenTruck/Input/Touch/UI_TouchSimple",
}
REMOVE_EMPTY_DIRS = ["/Game/ThirdPerson", "/Game/Input"]

eal = unreal.EditorAssetLibrary
registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)
deps_opts = unreal.AssetRegistryDependencyOptions(True, True, True, True, True)


def packages_in(path):
    return {str(a.package_name) for a in registry.get_assets_by_path(path, recursive=True)}


def finish():
    # En modo --gui (editor completo) el editor queda abierto si no se cierra explícitamente.
    if not unreal.SystemLibrary.is_unattended() or unreal.SystemLibrary.get_command_line().find("-run=") == -1:
        unreal.SystemLibrary.quit_editor()


def fail(msg):
    unreal.log_error("PHASE0_ABORT: " + msg)
    finish()
    raise SystemExit(1)


# 1. Verificación de dependencias -------------------------------------------------
to_delete = set(DELETE_ASSETS)
for d in DELETE_DIRS:
    to_delete |= packages_in(d)

blocking = []
for pkg in sorted(to_delete):
    for ref in registry.get_referencers(pkg, deps_opts) or []:
        ref = str(ref)
        if ref.startswith("/Game/") and ref not in to_delete:
            blocking.append(f"{pkg} <- {ref}")
if blocking:
    fail("referencias externas a contenido a borrar:\n" + "\n".join(blocking))

pending_moves = {}
for src, dst in MOVES.items():
    if eal.does_asset_exist(dst):
        continue  # ya movido en una ejecución anterior
    if not eal.does_asset_exist(src):
        fail(f"no existe {src}")
    pending_moves[src] = dst

unreal.log(f"PHASE0: verificación OK, {len(to_delete)} paquetes a borrar")

# 2. Borrado ---------------------------------------------------------------------
for asset in DELETE_ASSETS:
    if eal.does_asset_exist(asset) and not eal.delete_asset(asset):
        fail(f"no se pudo borrar {asset}")
for d in DELETE_DIRS:
    if eal.does_directory_exist(d) and not eal.delete_directory(d):
        fail(f"no se pudo borrar {d}")
content_dir = unreal.Paths.project_content_dir()
for d in EXTERNAL_DIRS:
    shutil.rmtree(os.path.join(content_dir, d), ignore_errors=True)

# 3. Movimientos -----------------------------------------------------------------
# En lote: AssetTools resuelve juntas las referencias cruzadas entre los assets movidos
# (p. ej. el GameMode que apunta al personaje). Moverlos de a uno falla en el commandlet.
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
rename_data = []
for src, dst in pending_moves.items():
    package_path, name = dst.rsplit("/", 1)
    rename_data.append(unreal.AssetRenameData(eal.load_asset(src), package_path, name))
if rename_data:
    if not asset_tools.rename_assets(rename_data):
        fail("falló el movimiento en lote")
    unreal.log(f"PHASE0: {len(rename_data)} assets movidos")

# 4. Redirectores ----------------------------------------------------------------
registry.search_all_assets(True)
redirector_filter = unreal.ARFilter(
    class_paths=[unreal.TopLevelAssetPath("/Script/CoreUObject", "ObjectRedirector")],
    package_paths=["/Game"],
    recursive_paths=True,
)
redirectors = [a.get_asset() for a in registry.get_assets(redirector_filter)]
if redirectors:
    asset_tools.fixup_referencers(redirectors)
    unreal.log(f"PHASE0: {len(redirectors)} redirectores corregidos")

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

for d in REMOVE_EMPTY_DIRS:
    if eal.does_directory_exist(d) and not eal.does_directory_have_assets(d, recursive=True):
        eal.delete_directory(d)

unreal.log("PHASE0_DONE")
finish()
