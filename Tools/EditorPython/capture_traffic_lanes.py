"""Revisión de la red de carriles del tránsito (Fase 8, T0; D-062) en L_BuenosAires, sin jugar.

1. Busca TrafficNetwork_Province y escribe el resumen de cada región (TRAFFICCAP ...).
2. Prende el dibujo de depuración (ArgenTruck.TransitoDebug 1) y saca capturas desde arriba en:
   un cruce de rutas candidato a semáforo de la RN 188 (Junín), junto al camión, una esquina del centro
   de Junín y la ruta en el campo (el tramo rural más largo, con curvas si hay).
Colores: ver Source/ArgenTruck/Traffic/TrafficNetwork.h. (Los carteles de texto de los cruces solo se
ven jugando: en el editor no se dibujan.)
Salida: Saved/Screenshots/TrafficLanes/*.png y TRAFFICCAP_RESULT en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_traffic_lanes.py --gui-tick
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
LANES = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188", "lanes.json")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "TrafficLanes")
SETTLE = 120
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
st = {"handle": None, "shots": [], "k": 0, "frames": 0, "ready": False}


def finish(text):
    unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.TransitoDebug 0")
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    unreal.SystemLibrary.quit_editor()


def to_unreal(x, y, z):
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


def prepare():
    all_actors = actors_sub.get_all_level_actors()
    network = next((a for a in all_actors if a.get_class().get_name() == "TrafficNetwork"), None)
    if network is None:
        return "no hay TrafficNetwork en el mapa (correr la cola transito)"
    for line in network.get_summary().split("\n"):
        unreal.log(f"TRAFFICCAP {line}")
    data = json.load(open(LANES, encoding="utf-8"))
    junctions = data["junctions"]
    segs = data["segments"]
    # Lugares: el primer cruce candidato a semáforo, el camión y la esquina más cerca del centro de Junín.
    places = []
    sig = next((j for j in junctions if j["signal_candidate"]), None)
    if sig:
        places.append(("semaforo_futuro", to_unreal(sig["x"], sig["y"], sig["z"] or 0.0), 9000.0))
    truck = next((a for a in all_actors if "Truck" in a.get_class().get_name() and "Trailer" not in a.get_class().get_name()), None)
    if truck:
        places.append(("ruta_camion", truck.get_actor_location(), 4500.0))
    towns = json.load(open(os.path.join(os.path.dirname(LANES), "towns.json"), encoding="utf-8"))
    junin = next((t for t in towns if t["name"] == "Junín"), None)
    if junin:
        cx, cy = junin["xy"]
        best = min((j for j in junctions if j["kind"] == "cross"), key=lambda j: math.hypot(j["x"] - cx, j["y"] - cy))
        places.append(("centro_junin", to_unreal(best["x"], best["y"], best["z"] or 0.0), 7000.0))
    # La ruta en el campo: el tramo rural más largo de la RN 188 (con alguna curva, si la hay).
    rural = [g for g in segs if g["category"] == "rural" and g["class"] == "trunk"]
    if rural:
        g = max(rural, key=lambda g: (len(g["no_pass"]), g["length_m"]))
        x, y, z = g["pts"][len(g["pts"]) // 2]
        places.append(("ruta_campo", to_unreal(x, y, z), 6000.0))
    # Carga lo que hay alrededor (rutas, casas) para que se vea dónde caen los carriles.
    for name, c, h in places:
        box = unreal.Box(c - unreal.Vector(60000, 60000, 50000), c + unreal.Vector(60000, 60000, 50000))
        descs = unreal.WorldPartitionBlueprintLibrary.get_intersecting_actor_descs(box) or []
        unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
        # Desde arriba, un poco inclinado (hacia el norte de la pantalla).
        eye = c + unreal.Vector(-h * 0.35, 0.0, h)
        st["shots"].append((name, eye, unreal.MathLibrary.find_look_at_rotation(eye, c), c))
    st["network"] = network
    unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.TransitoDebug 1")
    unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.TransitoDebugRadio 250")
    return None


def tick(delta):
    try:
        if not st["ready"]:
            os.makedirs(OUT_DIR, exist_ok=True)
            st["ready"] = True
            err = prepare()
            if err:
                finish(f"TRAFFICCAP_RESULT ERROR: {err}")
            return
        if st["k"] >= len(st["shots"]):
            finish(f"TRAFFICCAP_RESULT {len(st['shots'])} capturas en {OUT_DIR}")
            return
        name, eye, rot, center = st["shots"][st["k"]]
        editor.set_level_viewport_camera_info(eye, rot)
        st["frames"] += 1
        if st["frames"] == 1:
            st["network"].draw_debug_at(center, 250.0, 8.0)   # en el editor el actor no se actualiza solo
        if st["frames"] == SETTLE:
            unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, name + ".png"))
        elif st["frames"] >= SETTLE + 30:
            st["k"] += 1
            st["frames"] = 0
    except Exception as e:  # noqa: BLE001
        finish(f"TRAFFICCAP_RESULT ERROR: {e}")


if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
