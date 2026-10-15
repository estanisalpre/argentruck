"""Fase 5.1: estación de servicio a mitad de camino (x = 1,5 km), del lado norte de la ruta.

Arma en L_Proto_Depot (blockout, formas simples):
  - Playón de cemento pegado a la banquina (90 x 56 m).
  - 2 islas con surtidor y playero (BP_FuelPump): se estaciona AL LADO de una isla, se apaga el
    motor, se baja y se le habla al playero (F). El camión tiene que quedar a menos de 12 m.
  - Techo (marquesina) sobre las islas, minimercado al fondo y cartel con el precio en la ruta.
  - Mostrador del minimercado con vendedor (BP_ShopCounter, productos de DT_ShopItems: correr
    antes setup_needs.py): F -> menú, 1..5 compra.
  - Hotel de ruta al lado del minimercado, con recepción (BP_HotelDesk): con cansancio >= 80 %
    se paga una noche y se duerme 8 h (cansancio, hambre y sed a 0).
El precio (VALOR DE PRUEBA, no real) y la velocidad de carga se guardan en BP_FuelPump.

Re-ejecutable: borra la carpeta "Station" del mapa y la vuelve a armar.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_service_station.py --gui
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blockout_tools import (CUBE, CYLINDER, MAT_BUILDING, MAT_DARK, MAT_PERSON, SPHERE, M, box,  # noqa: E402
                            get_or_create_bp, remove_folders, save_bp, set_mesh, text)

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
ECONOMY_DIR = "/Game/ArgenTruck/Gameplay/Economy"
PRICE_PER_LITER = 1500           # pesos, provisorio
FILL_RATE = 2.5                  # L/s (real ~1,3: se acelera un poco para no esperar tanto)
MAX_TRUCK_DISTANCE = 1200.0      # cm
SHOP_ITEMS = "/Game/ArgenTruck/Data/Shop/DT_ShopItems"
HOTEL_PRICE = 45000              # pesos la noche con desayuno, provisorio
NEEDS_DIR = "/Game/ArgenTruck/Gameplay/Needs"

# --- Medidas (metros) -------------------------------------------------------------------------
X0 = 1500.0
FORECOURT = {"center": (X0, 34.0), "size": (90.0, 56.0)}     # y de 6 (banquina) a 62
ISLANDS_Y = [24.0, 40.0]                                     # carril entre la ruta y la 1ª isla, y entre islas
CANOPY = {"center": (X0, 32.0), "size": (24.0, 26.0), "height": 6.5}
SHOP = {"center": (X0, 56.5), "size": (24.0, 10.0, 4.5)}     # frente en y = 51,5
HOTEL = {"center": (X0 + 26.0, 57.5), "size": (18.0, 12.0, 7.5)}  # 2 plantas, frente en y = 51,5

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("STATIONSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# --- BP_FuelPump: isla de 10 x 1,5 m (20 cm de alto), surtidor al medio, playero a un costado.
pump_bp = get_or_create_bp(ECONOMY_DIR, "BP_FuelPump", "FuelPump")
cdo = unreal.get_default_object(pump_bp.generated_class())
set_mesh(cdo.get_editor_property("island"), CUBE, (0.0, 0.0, 10.0), (10.0, 1.5, 0.2), MAT_BUILDING)
set_mesh(cdo.get_editor_property("dispenser"), CUBE, (0.0, 0.0, 130.0), (1.0, 0.7, 2.2), MAT_PERSON)
set_mesh(cdo.get_editor_property("attendant_body"), CYLINDER, (-250.0, 0.0, 95.0), (0.5, 0.5, 1.5), MAT_PERSON)
set_mesh(cdo.get_editor_property("attendant_head"), SPHERE, (-250.0, 0.0, 185.0), (0.25, 0.25, 0.25), MAT_PERSON)
cdo.set_editor_property("price_per_liter", PRICE_PER_LITER)
cdo.set_editor_property("fill_rate_liters_per_second", FILL_RATE)
cdo.set_editor_property("max_truck_distance", MAX_TRUCK_DISTANCE)
save_bp(pump_bp)

# --- BP_ShopCounter: mostrador de 2 x 0,8 x 1,1 m y el vendedor detrás, contra la pared.
shop_bp = get_or_create_bp(ECONOMY_DIR, "BP_ShopCounter", "ShopCounter")
cdo = unreal.get_default_object(shop_bp.generated_class())
set_mesh(cdo.get_editor_property("counter"), CUBE, (0.0, 0.0, 55.0), (2.0, 0.8, 1.1), MAT_BUILDING)
set_mesh(cdo.get_editor_property("vendor_body"), CYLINDER, (0.0, 80.0, 75.0), (0.5, 0.5, 1.5), MAT_PERSON)
set_mesh(cdo.get_editor_property("vendor_head"), SPHERE, (0.0, 80.0, 165.0), (0.25, 0.25, 0.25), MAT_PERSON)
items = unreal.EditorAssetLibrary.load_asset(SHOP_ITEMS)
if items is None:
    fail("falta DT_ShopItems: correr antes setup_needs.py")
cdo.set_editor_property("items", items)
save_bp(shop_bp)

# --- BP_HotelDesk: mostrador de recepción con la recepcionista detrás.
hotel_bp = get_or_create_bp(NEEDS_DIR, "BP_HotelDesk", "HotelDesk")
cdo = unreal.get_default_object(hotel_bp.generated_class())
set_mesh(cdo.get_editor_property("desk"), CUBE, (0.0, 0.0, 55.0), (2.4, 0.8, 1.1), MAT_BUILDING)
set_mesh(cdo.get_editor_property("receptionist_body"), CYLINDER, (0.0, 80.0, 75.0), (0.5, 0.5, 1.5), MAT_PERSON)
set_mesh(cdo.get_editor_property("receptionist_head"), SPHERE, (0.0, 80.0, 165.0), (0.25, 0.25, 0.25), MAT_PERSON)
cdo.set_editor_property("price_per_night", HOTEL_PRICE)
save_bp(hotel_bp)

# --- Mapa ---------------------------------------------------------------------------------------
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
unreal.log(f"STATIONSETUP: borrados {remove_folders(['Station'])} actores de una versión anterior")

box("Station_Forecourt", "Station", FORECOURT["center"], (FORECOURT["size"][0], FORECOURT["size"][1], 1.0), MAT_DARK, -0.98)
for i, y in enumerate(ISLANDS_Y, start=1):
    pump = actors.spawn_actor_from_class(pump_bp.generated_class(), unreal.Vector(M(X0), M(y), 0.0))
    pump.set_actor_label(f"Station_Pump_{i}")
    pump.set_folder_path("Station")
    for dx in (-4.5, 4.5):  # columnas del techo, sobre los extremos de la isla
        box(f"Station_Column_{i}_{'W' if dx < 0 else 'E'}", "Station/Canopy", (X0 + dx, y), (0.4, 0.4, CANOPY["height"]), MAT_BUILDING)
box("Station_Canopy", "Station/Canopy", CANOPY["center"], (CANOPY["size"][0], CANOPY["size"][1], 0.6), MAT_BUILDING, CANOPY["height"])
box("Station_Shop", "Station", SHOP["center"], SHOP["size"], MAT_BUILDING)
shop_front = SHOP["center"][1] - SHOP["size"][1] / 2.0
# Mostrador frente a la puerta del minimercado (el vendedor queda entre el mostrador y la pared).
counter = actors.spawn_actor_from_class(shop_bp.generated_class(), unreal.Vector(M(X0), M(shop_front - 1.2), 0.0))
counter.set_actor_label("Station_ShopCounter")
counter.set_folder_path("Station")
text("Station_ShopSign", "Station", "ESTACIÓN DE SERVICIO", (X0, shop_front - 0.1, 3.4), 70.0, unreal.Color(255, 220, 60, 255), yaw=-90.0)
# Cartel de precio junto a la ruta (se lee viniendo del depósito, desde la ruta).
box("Station_PriceSignPost", "Station", (X0 - 40.0, 8.0), (0.3, 0.3, 4.0), MAT_BUILDING)
text("Station_PriceSign", "Station", f"GASOIL ${PRICE_PER_LITER:,}".replace(",", "."), (X0 - 40.0, 7.8, 4.2), 90.0,
     unreal.Color(255, 220, 60, 255), yaw=-90.0)

# Hotel: edificio, cartel y recepción en la puerta.
box("Station_Hotel", "Station", HOTEL["center"], HOTEL["size"], MAT_BUILDING)
hotel_front = HOTEL["center"][1] - HOTEL["size"][1] / 2.0
text("Station_HotelSign", "Station", "HOTEL", (HOTEL["center"][0], hotel_front - 0.1, 6.2), 110.0, unreal.Color(255, 220, 60, 255), yaw=-90.0)
desk = actors.spawn_actor_from_class(hotel_bp.generated_class(), unreal.Vector(M(HOTEL["center"][0]), M(hotel_front - 1.2), 0.0))
desk.set_actor_label("Station_HotelDesk")
desk.set_folder_path("Station")

if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log("STATIONSETUP_DONE")
unreal.SystemLibrary.quit_editor()
