"""Nueva partida (D-069): datos en Unreal.

  1. DA_NewGame (UNewGameSpec): ciudades de origen (hoy solo Junín se puede elegir), el camión de arranque (usado,
     650.000 km), la plata inicial y la cinemática (por ahora un texto durante 10 s).
  2. DA_MenuStyle.NewGame = DA_NewGame (así aparece el botón "Nueva partida" en el menú).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_new_game.py   (después de setup_menu.py)
Para cambiar un valor (p. ej. los km o la duración), cambiarlo acá y volver a correrlo, o editar DA_NewGame a mano.
"""
import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
DATA_DIR = "/Game/ArgenTruck/Data/UI"

# Ciudades de origen, en el orden en que se ven. map: número de "ArgenTruck.Mapa" (1 = L_BuenosAires). tag: PlayerStart
# donde aparece (vacío = el arranque normal del mapa, que en L_BuenosAires es Junín). Cuando esté el galpón de Junín,
# su PlayerStart va acá (p. ej. "Garage_Junin").
CITIES = [
    # (Id, nombre, provincia, se puede elegir, mapa, PlayerStart)
    ("Junin", "Junín", "Buenos Aires", True, 1, ""),
    ("Pergamino", "Pergamino", "Buenos Aires", False, 1, ""),
    ("Lincoln", "Lincoln", "Buenos Aires", False, 1, ""),
    ("Chacabuco", "Chacabuco", "Buenos Aires", False, 1, ""),
    ("SanNicolas", "San Nicolás de los Arroyos", "Buenos Aires", False, 1, ""),
]

# El camión de arranque. Sin marcas (regla 7 y licencias de la pantalla inicial: "las marcas y vehículos del juego son
# ficticios"): el modelo real en que se inspira se nombra solo por su número.
TRUCK_NAME = "Camión 619"
TRUCK_DESCRIPTION = "Caja cerealera y acoplado cerealero. Viejo pero noble: lo que hay para arrancar."
TRUCK_KM = 650000
START_MONEY = 0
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
cities = []
for cid, name, province, available, map_index, tag in CITIES:
    c = unreal.StartCity()
    c.set_editor_property("id", cid)
    c.set_editor_property("name", unreal.Text(name))
    c.set_editor_property("province", unreal.Text(province))
    c.set_editor_property("available", available)
    c.set_editor_property("map_index", map_index)
    c.set_editor_property("start_tag", tag)
    cities.append(c)
spec.set_editor_property("cities", cities)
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
unreal.log(f"NEWGAMESETUP_DONE {len(cities)} ciudades ({sum(1 for c in CITIES if c[3])} disponibles), "
           f"{TRUCK_NAME} {TRUCK_KM} km, intro {INTRO_SECONDS:.0f} s, DA_NewGame en DA_MenuStyle")
