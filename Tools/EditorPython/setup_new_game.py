"""Nueva partida (D-069, D-071): datos en Unreal.

  1. DA_NewGame (UNewGameSpec): los galpones (DA_Garages: las ciudades de origen son las de Buenos Aires con galpón),
     la ciudad marcada al abrir (Junín), el camión de arranque (usado, 650.000 km), la plata inicial ($2.000.000) y la
     cinemática (por ahora un texto durante 10 s).
  2. DA_MenuStyle.NewGame = DA_NewGame (así aparece el botón "Nueva partida" en el menú).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_new_game.py   (después de setup_menu.py y setup_garages.py)
Para cambiar un valor (p. ej. los km o la duración), cambiarlo acá y volver a correrlo, o editar DA_NewGame a mano.
"""
import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
DATA_DIR = "/Game/ArgenTruck/Data/UI"

# El camión de arranque. Sin marcas (regla 7 y licencias de la pantalla inicial: "las marcas y vehículos del juego son
# ficticios"): el modelo real en que se inspira se nombra solo por su número.
TRUCK_NAME = "Camión 619"
TRUCK_DESCRIPTION = "Caja cerealera y acoplado cerealero. Viejo pero noble: lo que hay para arrancar."
TRUCK_KM = 650000
START_MONEY = 2000000          # el galpón y el camión ya están: alcanza para gasoil y salir a buscar trabajo (pedido)
START_PROVINCE = "Buenos Aires"
DEFAULT_TOWN = "Junín"
GARAGES = "/Game/ArgenTruck/Data/World/DA_Garages"
INTRO_SECONDS = 10.0
INTRO_TEXT = "Aquí va el video"


def fail(msg):
    unreal.log_error("NEWGAMESETUP_ABORT: " + msg)
    raise SystemExit(1)


spec = eal.load_asset(f"{DATA_DIR}/DA_NewGame")
if spec is None:
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.NewGameSpec)
    spec = tools.create_asset("DA_NewGame", DATA_DIR, unreal.NewGameSpec, f)
if spec is None:
    fail("no se pudo crear DA_NewGame (¿compilado?)")
spec.modify()
garages = eal.load_asset(GARAGES)
if garages is None:
    fail("no está DA_Garages (correr setup_garages.py)")
spec.set_editor_property("garages", garages)
spec.set_editor_property("start_province", START_PROVINCE)
spec.set_editor_property("default_town", DEFAULT_TOWN)
spec.set_editor_property("truck_name", unreal.Text(TRUCK_NAME))
spec.set_editor_property("truck_description", unreal.Text(TRUCK_DESCRIPTION))
spec.set_editor_property("truck_odometer_km", TRUCK_KM)
spec.set_editor_property("start_money", START_MONEY)
spec.set_editor_property("intro_seconds", INTRO_SECONDS)
spec.set_editor_property("intro_text", unreal.Text(INTRO_TEXT))
eal.save_loaded_asset(spec, only_if_is_dirty=False)

style = eal.load_asset(f"{DATA_DIR}/DA_MenuStyle")
if style is None:
    fail("no está DA_MenuStyle (correr antes setup_menu.py)")
style.modify()
style.set_editor_property("new_game", spec)
eal.save_loaded_asset(style, only_if_is_dirty=False)
sites = [s for s in garages.get_editor_property("sites") if s.get_editor_property("province") == START_PROVINCE]
unreal.log(f"NEWGAMESETUP_DONE {len(sites)} ciudades de {START_PROVINCE} con galpón, ${START_MONEY}, "
           f"{TRUCK_NAME} {TRUCK_KM} km, intro {INTRO_SECONDS:.0f} s, DA_NewGame en DA_MenuStyle")
