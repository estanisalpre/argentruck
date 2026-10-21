"""Capturas de estaciones de servicio en L_BuenosAires (D-059), en el editor (sin jugar).

Para algunas estaciones de fuel.json (la primera de cada región elegida): carga los actores de
World Partition alrededor (1,5 km), comprueba que la estación esté en el mapa con sus surtidores, y
saca dos capturas desde la ruta (de lejos y de cerca).
Salida: Saved/Screenshots/FuelProvince/*.png y FUELCAP ... / FUELCAP_RESULT en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_fuel_province.py --gui-tick
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "FuelProvince")
PICKS = [("RN188", 0), ("RN7", 2), ("RN9", 1), ("RN8", 0), ("RN7W", 0)]
SETTLE = 150
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
st = {"k": 0, "frames": 0, "handle": None, "shots": [], "found": 0, "report": []}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    unreal.SystemLibrary.quit_editor()


def prepare():
    for rid, idx in PICKS:
        path = os.path.join(GEO, rid, "fuel.json")
        if not os.path.isfile(path):
            continue
        stations = json.load(open(path, encoding="utf-8"))["stations"]
        if idx >= len(stations):
            continue
        s = stations[idx]
        c = unreal.Vector(s["x"] * 100.0, -s["y"] * 100.0, s["z"] * 100.0)
        box = unreal.Box(c - unreal.Vector(150000, 150000, 100000), c + unreal.Vector(150000, 150000, 100000))
        descs = unreal.WorldPartitionBlueprintLibrary.get_intersecting_actor_descs(box) or []
        unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
        label = f"GasStation_"
        station = None
        for a in actors_sub.get_all_level_actors():
            if a.get_actor_label().startswith(label) and (a.get_actor_location() - c).length() < 500.0:
                station = a
                break
        pumps = len(station.get_components_by_class(unreal.ChildActorComponent)) - 1 if station else 0
        line = f"FUELCAP {rid} #{idx} {s['variant']} ({s['road']}, {s['name'] or 'sin nombre'}): " + (
            f"en el mapa, {pumps} surtidores" if station else "NO ESTÁ EN EL MAPA")
        unreal.log(line)
        st["report"].append(line)
        if not station:
            continue
        st["found"] += 1
        yaw = math.radians(s["unreal_yaw"])
        # Ejes de la estación en Unreal: X a lo largo de la ruta, +Y hacia la ruta (el lote va a -Y).
        fx, fy = math.cos(yaw), math.sin(yaw)
        rx, ry = -math.sin(yaw), math.cos(yaw)

        def at(u, v, z):
            return c + unreal.Vector(fx * u + rx * v, fy * u + ry * v, z)
        st["shots"] += [(f"{rid}_{idx}_lejos", at(-9000, 6000, 2500), at(0, -3500, 300)),
                        (f"{rid}_{idx}_cerca", at(-4500, 1500, 300), at(0, -3000, 400))]


def tick(delta):
    try:
        if not st["shots"] and st["k"] == 0 and st["frames"] == 0:
            os.makedirs(OUT_DIR, exist_ok=True)
            prepare()
            st["frames"] = 1
            if not st["shots"]:
                finish("FUELCAP_RESULT ERROR: ninguna estación en el mapa")
            return
        if st["k"] >= len(st["shots"]):
            finish(f"FUELCAP_RESULT {st['found']} estaciones encontradas, {len(st['shots'])} capturas en {OUT_DIR}")
            return
        name, loc, aim = st["shots"][st["k"]]
        editor.set_level_viewport_camera_info(loc, unreal.MathLibrary.find_look_at_rotation(loc, aim))
        st["frames"] += 1
        if st["frames"] == SETTLE:
            unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, name + ".png"))
        elif st["frames"] >= SETTLE + 30:
            st["k"] += 1
            st["frames"] = 1
    except Exception as e:  # noqa: BLE001
        finish(f"FUELCAP_RESULT ERROR: {e}")


if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
