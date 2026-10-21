"""Prueba y capturas de las estaciones de servicio de L_Proto_Depot (D-058), sin jugar.

En Simulate a las 12 h (y a las 21 h, para ver los carteles de noche):
  - Cuenta los surtidores y cajas que creó cada estación (child actors) y lee el cartel de precios.
  - Rayos: el piso del playón tiene colisión (las ruedas apoyan), la pared del minimercado frena,
    y por la PUERTA abierta se pasa (el rayo llega hasta la caja).
  - Capturas: frente desde la ruta, tótem, isla con surtidor, minimercado por dentro.
Salida: Saved/Screenshots/GasStations/*.png y GASCAP ... / GASCAP_RESULT en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_gas_stations.py --gui-tick
"""
import json
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "GasStations")
SRC = os.path.join(unreal.Paths.project_dir(), "SourceArt", "GasStations")
SETTLE = 60
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"started": False, "t": 0.0, "checked": False, "shots": [], "k": 0, "frames": 0, "handle": None, "report": []}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def bl(p):
    """Metros de Blender (JSON de la estación) -> cm en ejes de la malla de Unreal."""
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


def trace(w, a, b, ignore=()):
    hit = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, list(ignore),
                                                 unreal.DrawDebugTrace.NONE, True)
    return hit


def hit_actor(hit):
    if hit is None:
        return None
    t = hit.to_tuple()
    return t[9] if len(t) > 9 else None   # HitActor


def check(w, stations):
    ok = True
    for station in stations:
        vid = station.get_class().get_name().replace("BP_GasStation_", "").replace("_C", "")
        with open(os.path.join(SRC, vid + ".json"), encoding="utf-8") as fh:
            info = json.load(fh)
        kids = station.get_components_by_class(unreal.ChildActorComponent)
        names = [k.get_editor_property("child_actor_class").get_name() if k.get_editor_property("child_actor_class") else "?"
                 for k in kids]
        pumps = sum(1 for n in names if n.startswith("BP_FuelPump"))
        counters = sum(1 for n in names if n.startswith("BP_ShopCounter"))
        texts = [t.get_editor_property("text") for t in station.get_components_by_class(unreal.TextRenderComponent)]
        want = sum(1 for s in info["sockets"] if s["name"].startswith("Pump_"))
        xf = station.get_actor_transform()
        sockets = {s["name"]: s for s in info["sockets"]}
        # Piso: un rayo de arriba hacia abajo entre el techo y el minimercado.
        door = bl(sockets["ShopDoor"]["location_m"])
        floor_pt = xf.transform_location(unreal.Vector(door.x, door.y + 2000.0, 0.0))
        floor_hit = trace(w, floor_pt + unreal.Vector(0, 0, 300), floor_pt - unreal.Vector(0, 0, 300))
        floor_ok = hit_actor(floor_hit) == station
        # Pared: un rayo horizontal a 1,5 m de altura hacia el frente vidriado, 3 m al costado de la puerta.
        a = xf.transform_location(unreal.Vector(door.x + 300.0, door.y + 300.0, 150.0))
        b = xf.transform_location(unreal.Vector(door.x + 300.0, door.y - 300.0, 150.0))
        wall_ok = hit_actor(trace(w, a, b)) == station
        # Puerta: por el medio de la puerta el rayo pasa el frente y llega adentro (choca recién con
        # el mostrador u otra cosa, a más de 2 m del frente).
        a = xf.transform_location(unreal.Vector(door.x, door.y + 300.0, 120.0))
        b = xf.transform_location(unreal.Vector(door.x, door.y - 400.0, 120.0))
        hit = trace(w, a, b)
        door_dist = hit.to_tuple()[3] if hit and hit.to_tuple()[0] else 9999.0
        door_ok = door_dist > 400.0
        good = pumps == want and counters == 1 and floor_ok and wall_ok and door_ok
        ok = ok and good
        line = (f"GASCAP {vid}: surtidores {pumps}/{want}, caja {counters}, cartel {[str(t) for t in texts][:4]}, piso {floor_ok}, "
                f"pared {wall_ok}, puerta libre {door_ok} ({door_dist:.0f} cm) -> {'OK' if good else 'PROBLEMA'}")
        unreal.log(line)
        st["report"].append(line)
        # Capturas de esta estación (relativas a ella; la ruta queda del lado -Y de la malla... o +Y,
        # según el giro: se usa el transform).
        totem = bl(sockets["PriceSign"]["location_m"])
        pump = bl(sockets["Pump_01"]["location_m"])
        st["shots"] += [
            (f"{vid}_ruta", xf.transform_location(unreal.Vector(-4500, 2500, 400)), xf.transform_location(unreal.Vector(0, -3500, 400)), 12.0),
            (f"{vid}_noche", xf.transform_location(unreal.Vector(-4500, 2500, 400)), xf.transform_location(unreal.Vector(0, -3500, 400)), 21.0),
            (f"{vid}_totem", xf.transform_location(totem + unreal.Vector(900, 300, -150)), xf.transform_location(totem), 12.0),
            (f"{vid}_surtidor", xf.transform_location(pump + unreal.Vector(300, 450, 220)), xf.transform_location(pump + unreal.Vector(0, 0, 120)), 12.0),
            (f"{vid}_adentro", xf.transform_location(unreal.Vector(door.x - 150, door.y - 150, 170)),
             xf.transform_location(bl(sockets["ShopCounter"]["location_m"]) + unreal.Vector(0, 0, 110)), 12.0),
        ]
    return ok


def tick(delta):
    try:
        step(delta)
    except Exception as e:  # noqa: BLE001
        finish(f"GASCAP_RESULT ERROR: {e}")


def step(delta):
    if not st["started"]:
        st["started"] = True
        os.makedirs(OUT_DIR, exist_ok=True)
        level_editor.editor_play_simulate()
        return
    w = editor.get_game_world()
    if w is None:
        return
    st["t"] += delta
    if st["t"] < 1.5:
        return
    actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
    clock = next((a for a in actors if a.get_class().get_name() == "DayNightCycle"), None)
    weather = next((a for a in actors if a.get_class().get_name() == "WeatherSystem"), None)
    if not st["checked"]:
        st["checked"] = True
        if weather:
            weather.set_weather(unreal.WeatherKind.SUNNY, True)
        stations = [a for a in actors if a.get_class().get_name().startswith("BP_GasStation_")]
        if not stations:
            finish("GASCAP_RESULT ERROR: no hay estaciones en el mapa (correr setup_gas_stations.py)")
            return
        st["ok"] = check(w, stations)
        return
    if st["k"] >= len(st["shots"]):
        finish(f"GASCAP_RESULT {'OK' if st['ok'] else 'PROBLEMA'}: {len(st['shots'])} capturas en {OUT_DIR}")
        return
    name, loc, aim, hour = st["shots"][st["k"]]
    if clock:
        clock.set_time(1, hour)
    editor.set_level_viewport_camera_info(loc, unreal.MathLibrary.find_look_at_rotation(loc, aim))
    st["frames"] += 1
    if st["frames"] == SETTLE:
        unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, name + ".png"))
    elif st["frames"] >= SETTLE + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
