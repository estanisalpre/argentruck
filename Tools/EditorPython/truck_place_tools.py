"""Coloca el camión del jugador CON su acoplado en un mapa (D-057).

Lo usan replace_truck_1114.py (cambia la mula por el 1114 en los mapas que ya existen) y
setup_region.py (al armar el mapa de cero). No se ejecuta solo.

El acoplado queda derecho detrás del camión, con el ojo de la lanza justo en el perno, y queda
anotado como "acoplado propio" del camión (StartingTrailer): al empezar una partida nueva aparece
enganchado; después la partida guarda dónde quedó.
Ejemplo: place_truck(actors, unreal.Vector(0, 0, 60), unreal.Rotator(0, 0, 90), "Province/Gameplay", True)
"""
import json
import math
import os

import unreal

TRUCK_BP = "/Game/ArgenTruck/Vehicles/Trucks/T1114/BP_Truck1114"
TRAILER_BP = "/Game/ArgenTruck/Vehicles/Trailers/Acoplado/BP_Acoplado"
# Camiones del jugador (para reconocerlos en un mapa): la mula vieja y el 1114.
TRUCK_CLASSES = {"BP_TruckMule_C", "BP_Truck1114_C"}
TRAILER_CLASSES = {"BP_Acoplado_C"}
SOURCE = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles")


def _points(*parts):
    with open(os.path.join(SOURCE, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def trailer_offset():
    """Dónde queda el origen del acoplado respecto del camión (cm, ejes del camión), derecho y
    enganchado: perno del camión menos el ojo de la lanza. Ejemplo: (-567, 0, 4)."""
    hitch = _points("Trucks", "T1114", "Truck1114_points.json")["hitch"]
    eye = _points("Trailers", "Acoplado", "Acoplado_points.json")["drawbar_eye"]
    return [hitch[i] - eye[i] for i in range(3)]


def place_truck(actors, location, rotation, folder, always_loaded, label="Truck_1114"):
    """Pone el 1114 en location/rotation y su acoplado detrás. Devuelve (camión, acoplado)."""
    eal = unreal.EditorAssetLibrary
    truck = actors.spawn_actor_from_class(eal.load_blueprint_class(TRUCK_BP), location, rotation)
    truck.set_actor_label(label)
    truck.set_folder_path(folder)
    off = trailer_offset()
    yaw = math.radians(rotation.yaw)
    trailer_loc = location + unreal.Vector(off[0] * math.cos(yaw) - off[1] * math.sin(yaw),
                                           off[0] * math.sin(yaw) + off[1] * math.cos(yaw), off[2])
    trailer = actors.spawn_actor_from_class(eal.load_blueprint_class(TRAILER_BP), trailer_loc, unreal.Rotator(0.0, 0.0, rotation.yaw))
    trailer.set_actor_label(label.replace("Truck", "Acoplado"))
    trailer.set_folder_path(folder)
    truck.set_editor_property("starting_trailer", trailer)
    if always_loaded:
        # World Partition: siempre cargados (viajan de celda en celda).
        truck.set_editor_property("is_spatially_loaded", False)
        trailer.set_editor_property("is_spatially_loaded", False)
    return truck, trailer
