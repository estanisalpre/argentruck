"""Etapa 1.1b: limpieza del soporte táctil y del salto heredados de la plantilla.

  1. Saca la interfaz BPI_TouchInterface de BP_DriverCharacter (con UVehicleSetupLibrary:
     Python no puede quitar interfaces) y lo guarda.
  2. Comprueba con el Asset Registry que nadie más use Input/Touch/* ni IA_Jump.
  3. Los borra (si algo los sigue usando, NO borra y avisa).
Salida: CLEANUP ... y CLEANUP_DONE / CLEANUP_FAIL.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/cleanup_touch.py --gui
"""
import unreal

DRIVER = "/Game/ArgenTruck/Characters/Driver/BP_DriverCharacter"
INTERFACE = "/Game/ArgenTruck/Input/Touch/BPI_TouchInterface"
# Orden: primero lo que usa a los demás.
TO_DELETE = ["/Game/ArgenTruck/Input/Touch/UI_TouchSimple", "/Game/ArgenTruck/Input/Touch/UI_Thumbstick",
             INTERFACE, "/Game/ArgenTruck/Input/Actions/IA_Jump"]
eal = unreal.EditorAssetLibrary

# 1. Interfaz fuera del personaje.
driver = eal.load_asset(DRIVER)
interface = eal.load_blueprint_class(INTERFACE)
removed = unreal.VehicleSetupLibrary.remove_blueprint_interface(driver, interface)
eal.save_loaded_asset(driver, only_if_is_dirty=False)
unreal.log(f"CLEANUP interfaz táctil quitada de BP_DriverCharacter: {removed}")

# 2 y 3. Referencias y borrado. (El personaje ya guardado no debe aparecer.)
reg = unreal.AssetRegistryHelpers.get_asset_registry()
opts = unreal.AssetRegistryDependencyOptions(True, True, True, True, True)
ok = True
for path in TO_DELETE:
    if not eal.does_asset_exist(path):
        unreal.log(f"CLEANUP {path}: ya no existe")
        continue
    reg.scan_modified_asset_files([eal.get_path_name_for_loaded_asset(eal.load_asset(DRIVER)).split(".")[0]])
    users = [str(r) for r in (reg.get_referencers(path, opts) or []) if str(r) not in TO_DELETE]
    if users:
        ok = False
        unreal.log_warning(f"CLEANUP {path}: lo usan {users} -> no se borra")
        continue
    unreal.log(f"CLEANUP {path}: sin usos -> borrado {eal.delete_asset(path)}")
if eal.does_directory_exist("/Game/ArgenTruck/Input/Touch") and not eal.list_assets("/Game/ArgenTruck/Input/Touch"):
    eal.delete_directory("/Game/ArgenTruck/Input/Touch")
unreal.log("CLEANUP_DONE" if ok else "CLEANUP_FAIL")
