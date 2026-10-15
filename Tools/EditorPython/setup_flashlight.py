"""Linterna del chofer (D-038): IA_Flashlight con la tecla E en IMC_OnFoot y asignada a
BP_DriverCharacter (FlashlightAction). La luz en sí es el componente Flashlight del personaje (C++).
Salida: FLASHLIGHT ... y FLASHLIGHT_DONE.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_flashlight.py --gui
"""
import unreal

ACTIONS = "/Game/ArgenTruck/Input/Actions"
IMC = "/Game/ArgenTruck/Input/Contexts/IMC_OnFoot"
DRIVER = "/Game/ArgenTruck/Characters/Driver/BP_DriverCharacter"
KEY = "E"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

path = f"{ACTIONS}/IA_Flashlight"
if eal.does_asset_exist(path):
    action = eal.load_asset(path)
else:
    action = tools.create_asset("IA_Flashlight", ACTIONS, unreal.InputAction, unreal.InputAction_Factory())
    action.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
    eal.save_loaded_asset(action, only_if_is_dirty=False)

imc = eal.load_asset(IMC)
mappings = imc.get_editor_property("default_key_mappings").get_editor_property("mappings")
on_key = [m.get_editor_property("action").get_name() for m in mappings
          if str(m.get_editor_property("key").get_editor_property("key_name")) == KEY and m.get_editor_property("action")]
unreal.log(f"FLASHLIGHT en IMC_OnFoot la tecla {KEY} ya tenía: {on_key}")
if "IA_Flashlight" not in on_key:
    if on_key:
        unreal.log_warning(f"FLASHLIGHT la tecla {KEY} ya se usa a pie para {on_key}: se agrega igual")
    imc.modify()
    k = unreal.Key()
    k.set_editor_property("key_name", KEY)
    imc.map_key(action, k)
    eal.save_loaded_asset(imc, only_if_is_dirty=False)

driver = eal.load_asset(DRIVER)
cdo = unreal.get_default_object(driver.generated_class())
cdo.set_editor_property("flashlight_action", action)
driver.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(driver)
eal.save_loaded_asset(driver, only_if_is_dirty=False)
unreal.log(f"FLASHLIGHT acción asignada: {cdo.get_editor_property('flashlight_action').get_name()}")
unreal.log("FLASHLIGHT_DONE")
