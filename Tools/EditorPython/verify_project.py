"""Chequeo de integridad del proyecto (sin interfaz).

Verifica:
  1. Que ningún asset propio (/Game/ArgenTruck) referencie paquetes /Game inexistentes.
     En contenido de terceros (p. ej. los maniquíes de Epic) solo se avisa: la plantilla
     ya trae referencias a mallas de vista previa que no incluye.
  2. Que no queden redirectores sin corregir.
  3. Que los mapas y el GameMode configurados en DefaultEngine.ini existan y carguen.

Uso: Tools/Scripts/editor_python.sh Tools/EditorPython/verify_project.py
Resultado: línea "VERIFY_OK" o "VERIFY_FAIL" en el log, con el detalle de cada problema.
"""
import unreal

registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)
eal = unreal.EditorAssetLibrary
problems = []
warnings = []
OWN_ROOT = "/Game/ArgenTruck/"

# 1. Referencias rotas -------------------------------------------------------------
deps_opts = unreal.AssetRegistryDependencyOptions(True, True, True, True, True)
packages = {str(a.package_name) for a in registry.get_assets_by_path("/Game", recursive=True)}
for pkg in sorted(packages):
    for dep in registry.get_dependencies(pkg, deps_opts) or []:
        dep = str(dep)
        if dep.startswith("/Game/") and dep not in packages:
            target = problems if pkg.startswith(OWN_ROOT) else warnings
            target.append(f"referencia rota: {pkg} -> {dep}")

# 2. Redirectores ------------------------------------------------------------------
redirector_filter = unreal.ARFilter(
    class_paths=[unreal.TopLevelAssetPath("/Script/CoreUObject", "ObjectRedirector")],
    package_paths=["/Game"],
    recursive_paths=True,
)
for a in registry.get_assets(redirector_filter):
    problems.append(f"redirector sin corregir: {a.package_name}")

# 3. Configuración de mapas y GameMode ---------------------------------------------
maps = unreal.GameMapsSettings.get_game_maps_settings()
for prop in ("game_default_map", "editor_startup_map"):
    path = str(maps.get_editor_property(prop).export_text())
    if not path or not eal.does_asset_exist(path.split(".")[0]):
        problems.append(f"{prop} apunta a un mapa inexistente: '{path}'")

game_mode_path = str(maps.get_editor_property("global_default_game_mode").export_text())
game_mode = unreal.load_class(None, game_mode_path) if game_mode_path else None
if not game_mode:
    problems.append(f"GlobalDefaultGameMode no carga: '{game_mode_path}'")
else:
    cdo = unreal.get_default_object(game_mode)
    for prop in ("default_pawn_class", "player_controller_class"):
        cls = cdo.get_editor_property(prop)
        unreal.log(f"VERIFY: GameMode.{prop} = {cls.get_path_name() if cls else None}")
        if not cls:
            problems.append(f"GameMode.{prop} está vacío")

if warnings:
    unreal.log_warning(f"VERIFY: {len(warnings)} referencias rotas en contenido de terceros (no bloquean)")
for w in warnings:
    unreal.log(f"VERIFY: [tercero] {w}")
for p in problems:
    unreal.log_error("VERIFY: " + p)
unreal.log("VERIFY_OK" if not problems else f"VERIFY_FAIL ({len(problems)} problemas)")
