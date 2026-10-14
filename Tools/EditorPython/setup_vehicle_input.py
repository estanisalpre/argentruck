"""Configura los controles de subir/bajar del camión (Fase 1, etapas 1.2 y 1.4).

Crea (si no existen):
  Input/Actions/IA_Interact      F a pie: usar lo que se mira (subir al camión)
  Input/Actions/IA_ExitVehicle   F en el camión: bajar
  Input/Actions/IA_ToggleCamera  C en el camión: cabina <-> exterior
  Input/Contexts/IMC_Vehicle     F -> IA_ExitVehicle, C -> IA_ToggleCamera
Y además:
  - agrega F -> IA_Interact a IMC_OnFoot,
  - asigna las acciones y contextos en BP_DriverCharacter, BP_ArgenTruckPlayerController y
    BP_TruckProto,
  - deja el ExitPoint de BP_TruckProto a nivel del piso (marca los pies del personaje),
  - se asegura de que BP_ArgenTruckGameMode use el HUD de C++ (AArgenTruckHUD).
Al final relee todo para verificar.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_vehicle_input.py
Se puede correr más de una vez: lo que ya existe no se duplica.
"""
import unreal

ACTIONS = "/Game/ArgenTruck/Input/Actions"
CONTEXTS = "/Game/ArgenTruck/Input/Contexts"
BP_DRIVER = "/Game/ArgenTruck/Characters/Driver/BP_DriverCharacter"
BP_PC = "/Game/ArgenTruck/Core/BP_ArgenTruckPlayerController"
BP_GAMEMODE = "/Game/ArgenTruck/Core/BP_ArgenTruckGameMode"
BP_TRUCK = "/Game/ArgenTruck/Vehicles/Trucks/Proto/BP_TruckProto"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
errors = []


def fail(msg):
    unreal.log_error("VEHINPUT_ABORT: " + msg)
    raise SystemExit(1)


def key(name):
    """unreal.Key a partir de su nombre. Ejemplo: key("F")."""
    k = unreal.Key()
    k.set_editor_property("key_name", name)
    return k


def get_or_create_action(name):
    path = f"{ACTIONS}/{name}"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    action = tools.create_asset(name, ACTIONS, unreal.InputAction, unreal.InputAction_Factory())
    action.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
    eal.save_loaded_asset(action)
    unreal.log(f"VEHINPUT: creada {path}")
    return action


def get_or_create_context(name):
    path = f"{CONTEXTS}/{name}"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    imc = tools.create_asset(name, CONTEXTS, unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    unreal.log(f"VEHINPUT: creado {path}")
    return imc


def mappings_of(imc):
    """Lista de (acción, tecla) de un contexto. Ejemplo: [("IA_Move", "W"), ...]."""
    data = imc.get_editor_property("default_key_mappings")
    result = []
    for m in data.get_editor_property("mappings"):
        action = m.get_editor_property("action")
        result.append((action.get_name() if action else None, str(m.get_editor_property("key").get_editor_property("key_name"))))
    return result


def ensure_mapping(imc, action, key_name):
    if (action.get_name(), key_name) not in mappings_of(imc):
        # map_key NO marca el asset como modificado: hay que marcarlo y forzar el guardado,
        # si no, la tecla queda solo en memoria y se pierde al cerrar.
        imc.modify()
        imc.map_key(action, key(key_name))
        if not eal.save_loaded_asset(imc, only_if_is_dirty=False):
            fail(f"no se pudo guardar {imc.get_name()}")
        unreal.log(f"VEHINPUT: {imc.get_name()}: {key_name} -> {action.get_name()}")


def cdo_of(bp_path):
    bp = eal.load_asset(bp_path)
    if bp is None:
        fail(f"no existe {bp_path}")
    return bp, unreal.get_default_object(bp.generated_class())


def save_bp(bp):
    bp.modify()
    if not eal.save_loaded_asset(bp, only_if_is_dirty=False):
        fail(f"no se pudo guardar {bp.get_path_name()}")


# --- Acciones y contextos ---
ia_interact = get_or_create_action("IA_Interact")
ia_exit = get_or_create_action("IA_ExitVehicle")
ia_toggle = get_or_create_action("IA_ToggleCamera")
ia_mouse_look = eal.load_asset(f"{ACTIONS}/IA_MouseLook")
ia_look = eal.load_asset(f"{ACTIONS}/IA_Look")
imc_on_foot = eal.load_asset(f"{CONTEXTS}/IMC_OnFoot")
imc_mouse_look = eal.load_asset(f"{CONTEXTS}/IMC_MouseLook")
imc_vehicle = get_or_create_context("IMC_Vehicle")
if None in (ia_mouse_look, ia_look, imc_on_foot, imc_mouse_look):
    fail("faltan acciones o contextos existentes (IA_Look, IA_MouseLook, IMC_OnFoot, IMC_MouseLook)")

ensure_mapping(imc_on_foot, ia_interact, "F")
ensure_mapping(imc_vehicle, ia_exit, "F")
ensure_mapping(imc_vehicle, ia_toggle, "C")

# --- Blueprints ---
bp, cdo = cdo_of(BP_DRIVER)
cdo.set_editor_property("interact_action", ia_interact)
save_bp(bp)

bp, cdo = cdo_of(BP_PC)
cdo.set_editor_property("on_foot_mapping_contexts", [imc_on_foot, imc_mouse_look])
cdo.set_editor_property("vehicle_mapping_contexts", [imc_vehicle, imc_mouse_look])
save_bp(bp)

bp, cdo = cdo_of(BP_TRUCK)
cdo.set_editor_property("mouse_look_action", ia_mouse_look)
cdo.set_editor_property("look_action", ia_look)
cdo.set_editor_property("exit_action", ia_exit)
cdo.set_editor_property("toggle_camera_action", ia_toggle)
exit_point = cdo.get_editor_property("exit_point")
loc = exit_point.get_editor_property("relative_location")
exit_point.set_editor_property("relative_location", unreal.Vector(loc.x, loc.y, 0.0))
save_bp(bp)

hud_class = unreal.load_class(None, "/Script/ArgenTruck.ArgenTruckHUD")
bp, cdo = cdo_of(BP_GAMEMODE)
if cdo.get_editor_property("hud_class") != hud_class:
    unreal.log(f"VEHINPUT: GameMode usaba {cdo.get_editor_property('hud_class')}; se cambia a ArgenTruckHUD")
    cdo.set_editor_property("hud_class", hud_class)
    save_bp(bp)

# --- Verificación (releer lo guardado) ---
unreal.log(f"VEHINPUT: IMC_OnFoot = {mappings_of(imc_on_foot)}")
unreal.log(f"VEHINPUT: IMC_MouseLook = {mappings_of(imc_mouse_look)}")
unreal.log(f"VEHINPUT: IMC_Vehicle = {mappings_of(imc_vehicle)}")
checks = [
    (BP_DRIVER, "interact_action", "IA_Interact"),
    (BP_TRUCK, "exit_action", "IA_ExitVehicle"),
    (BP_TRUCK, "toggle_camera_action", "IA_ToggleCamera"),
    (BP_TRUCK, "mouse_look_action", "IA_MouseLook"),
    (BP_GAMEMODE, "hud_class", "ArgenTruckHUD"),
]
for path, prop, expected in checks:
    value = cdo_of(path)[1].get_editor_property(prop)
    if value is None or value.get_name() != expected:
        errors.append(f"{path}.{prop} = {value}")
pc_cdo = cdo_of(BP_PC)[1]
for prop, expected in [("on_foot_mapping_contexts", ["IMC_OnFoot", "IMC_MouseLook"]),
                       ("vehicle_mapping_contexts", ["IMC_Vehicle", "IMC_MouseLook"])]:
    got = [c.get_name() for c in pc_cdo.get_editor_property(prop)]
    if got != expected:
        errors.append(f"BP_ArgenTruckPlayerController.{prop} = {got}")
exit_z = cdo_of(BP_TRUCK)[1].get_editor_property("exit_point").get_editor_property("relative_location").z
if abs(exit_z) > 0.5:
    errors.append(f"ExitPoint z = {exit_z}")

if errors:
    fail("; ".join(errors))
unreal.log("VEHINPUT_DONE")
