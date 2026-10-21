"""HUD del jugador (D-063): estilo y clase del HUD en el juego.

  1. DA_HUDStyle (Data/UI): tipografía Roboto del motor, colores y tamaños (los valores por defecto de
     UHudStyle; para cambiarlos, editar el Data Asset o este script).
  2. BP_ArgenTruckHUD (UI/HUD): hijo de AArgenTruckHUD con ese estilo.
  3. BP_ArgenTruckGameMode usa BP_ArgenTruckHUD como HUD.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_hud.py --gui
"""
import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
DATA_DIR = "/Game/ArgenTruck/Data/UI"
HUD_DIR = "/Game/ArgenTruck/UI/HUD"
GAMEMODE = "/Game/ArgenTruck/Core/BP_ArgenTruckGameMode"
FONT = "/Engine/EngineFonts/Roboto"


def fail(msg):
    unreal.log_error("HUDSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# 1. Estilo.
style = eal.load_asset(f"{DATA_DIR}/DA_HUDStyle")
if style is None:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.HudStyle)
    style = tools.create_asset("DA_HUDStyle", DATA_DIR, unreal.HudStyle, factory)
font = eal.load_asset(FONT)
if font is None:
    fail(f"no está la tipografía {FONT}")
style.modify()
style.set_editor_property("font", font)
eal.save_loaded_asset(style, only_if_is_dirty=False)

# 2. BP del HUD con el estilo.
bp = eal.load_asset(f"{HUD_DIR}/BP_ArgenTruckHUD")
if bp is None:
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.load_class(None, "/Script/ArgenTruck.ArgenTruckHUD"))
    bp = tools.create_asset("BP_ArgenTruckHUD", HUD_DIR, unreal.Blueprint, factory)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("style", style)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp, only_if_is_dirty=False)

# 3. El GameMode usa ese HUD.
gm = eal.load_asset(GAMEMODE)
if gm is None:
    fail("no está BP_ArgenTruckGameMode")
gm_cdo = unreal.get_default_object(gm.generated_class())
gm_cdo.set_editor_property("hud_class", bp.generated_class())
unreal.BlueprintEditorLibrary.compile_blueprint(gm)
eal.save_loaded_asset(gm, only_if_is_dirty=False)
unreal.log(f"HUDSETUP_DONE estilo {style.get_path_name()}, HUD {bp.get_path_name()}, GameMode {gm.get_path_name()}")
unreal.SystemLibrary.quit_editor()
