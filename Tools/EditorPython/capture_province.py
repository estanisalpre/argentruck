"""Prueba del MAPA DE LA PROVINCIA (D-051): L_BuenosAires con World Partition, con Play real.
Correr con (después borrar Saved/SaveGames/Partida_L_BuenosAires.sav, que la prueba deja):
  Tools/Scripts/editor_python.sh Tools/EditorPython/capture_province.py --gui-tick

  1. junin       -> arranque en Junín (RN 188): el camión apoyado, celdas cargadas alrededor.
  2. manejo      -> el camión anda 10 s de juego por la calle sin caerse.
  3. laguna      -> cámara libre sobre la laguna de Gómez (agua del pack, D-051).
  4. salto       -> el jugador pasa a la RN 8 (km 100, ~180 km): cuánto tarda en aparecer el
                    suelo; las celdas de Junín se descargan (World Partition).
  5. rn8         -> foto en la RN 8 y el mapa M dice "RN 8, km ..." (mojones de las dos rutas).
Salida: Saved/Screenshots/WindowsEditor/ y PROVCAP en el log.
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "handle": None, "ready": False, "checks": [], "d": {}}


def load(region, name):
    with open(os.path.join(GEO, region, name), encoding="utf-8") as f:
        return json.load(f)


RN8_POST = next(p for p in load("RN8", "kmposts.json") if p["km"] == 100)
LAKE = max(load("RN188", "water.json")["lakes"], key=lambda l: len(l["pts"]))
LAKE_C = (sum(p[0] for p in LAKE["pts"]) / len(LAKE["pts"]), sum(p[1] for p in LAKE["pts"]) / len(LAKE["pts"]))


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"PROVCAP {name}: {detail} -> {'bien' if ok else 'MAL'}")


def find_all(w, cls_name):
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == cls_name]


def ground_gap(w, loc, ignore=()):
    # Desde 500 m hacia abajo hasta -100 m (la provincia va de 0 a 1.200 m sobre el mar).
    top = unreal.Vector(loc.x, loc.y, max(loc.z + 200.0, 50000.0))
    hit = unreal.SystemLibrary.line_trace_single(w, top, unreal.Vector(loc.x, loc.y, -10000.0),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, list(ignore), unreal.DrawDebugTrace.NONE, True)
    return (loc.z - hit.to_tuple()[4].z) if hit else None   # negativo = el punto está bajo el suelo


def terrain_near(w, x, y, radius_cm):
    """Celdas de terreno cargadas a menos de radius_cm de (x, y)."""
    n = 0
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
        if a.get_actor_label().startswith("SM_Terrain"):
            p = a.get_actor_location()
            if math.hypot(p.x - x, p.y - y) < radius_cm:
                n += 1
    return n


def tick(delta):
    try:
        step()
    except Exception as e:
        done(f"PROVCAP_RESULT ERROR: {e}")


def step():
    if not st["started"]:
        st["started"] = True
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    f = st["frames"]
    d = st["d"]
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    truck = (find_all(w, "BP_Truck1114_C") or find_all(w, "BP_TruckMule_C"))[0]   # el 1114 (D-057) o la mula
    move = truck.get_editor_property("vehicle_movement_component")
    if not st["ready"]:
        if f < 150:
            return
        next(iter(find_all(w, "WeatherSystem"))).set_weather(unreal.WeatherKind.SUNNY, True)
        clock = find_all(w, "DayNightCycle")[0]
        clock.set_time(clock.get_day(), 11.0)
        gap = ground_gap(w, truck.get_actor_location(), [truck])
        loc = truck.get_actor_location()
        d["junin"] = (loc.x, loc.y)
        near = terrain_near(w, loc.x, loc.y, 1500000.0)
        check("junin", gap is not None and gap < 300.0 and near > 10,
              f"camión en ({loc.x / 100000:.0f}, {loc.y / 100000:.0f}) km del centro de la provincia, apoyado a "
              f"{gap if gap is None else round(gap)} cm; {near} celdas de terreno cargadas a menos de 15 km")
        geo = find_all(w, "GeoReference")[0]
        routes = sorted({p.get_editor_property("route") for p in geo.get_editor_property("km_posts")})
        check("mojones", len(routes) >= 2, f"rutas con mojones en el mapa: {routes}")
        st["ready"], st["frames"] = True, 0
        return
    shots = ["junin", "manejo", "laguna", "salto", "rn8", "mapa"]
    if st["k"] >= len(shots):
        done(f"PROVCAP_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if all(st['checks']) else 'FALLA'}")
        return
    name = shots[st["k"]]
    settle = 60
    if name == "manejo":
        settle = d.get("end", 10 ** 9)
        if f == 1:
            move.set_requires_controller_for_inputs(False)
            move.set_use_automatic_gears(True)
            move.set_parked(False)
            move.set_handbrake_input(False)
            truck.start_engine()
            d["t0"] = unreal.GameplayStatics.get_time_seconds(w)
            d["p0"] = truck.get_actor_location()
        t = unreal.GameplayStatics.get_time_seconds(w) - d["t0"]
        move.set_throttle_input(0.35 if 2.0 < t < 8.0 else 0.0)
        move.set_brake_input(1.0 if t >= 8.0 else 0.0)
        if t >= 10.0 and "end" not in d:
            d["end"] = f + 1
            dist = (truck.get_actor_location() - d["p0"]).length() / 100.0
            gap = ground_gap(w, truck.get_actor_location(), [truck])
            check("manejo", dist > 5.0 and gap is not None and gap < 300.0, f"anduvo {dist:.0f} m, apoyado a {gap if gap is None else round(gap)} cm")
    elif name == "laguna":
        if f == 1:
            pc.toggle_free_camera()
        if f == 10:
            cam = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor)[0]
            x, y = LAKE_C[0] * 100.0, -LAKE_C[1] * 100.0
            cam.set_actor_location_and_rotation(unreal.Vector(x - 150000.0, y, LAKE["z"] * 100.0 + 40000.0),
                                                unreal.Rotator(0, -15.0, 0.0), False, True)
        settle = 150
        if f == settle + 10:
            pc.toggle_free_camera()
    elif name == "salto":
        settle = d.get("loaded", 10 ** 9)
        if f == 1:
            # El jugador (a pie) a la banquina de la RN 8 km 100: World Partition carga lo de ahí.
            x, y = RN8_POST["xy"][0] * 100.0, -RN8_POST["xy"][1] * 100.0
            d["rn8"] = (x, y)
            pawn = pc.get_controlled_pawn()
            pawn.set_actor_location(unreal.Vector(x, y, 12000.0), False, True)
            d["ts"] = unreal.GameplayStatics.get_time_seconds(w)
        if "loaded" not in d and f % 10 == 0:
            x, y = d["rn8"]
            gap = ground_gap(w, unreal.Vector(x, y, 12000.0))
            waited = unreal.GameplayStatics.get_time_seconds(w) - d["ts"]
            if gap is not None or waited > 40.0:
                d["loaded"] = f + 30
                jx, jy = d["junin"]
                check("salto", gap is not None, f"suelo de la RN 8 cargado en {waited:.1f} s de juego")
                d["far"] = (jx, jy)
        if f == settle - 1:
            pawn = pc.get_controlled_pawn()
            x, y = d["rn8"]
            gap = ground_gap(w, unreal.Vector(x, y, 12000.0))
            hit_z = 12000.0 - (gap or 0.0)
            pawn.set_actor_location(unreal.Vector(x, y, hit_z + 120.0), False, True)
            h = math.radians(RN8_POST["heading_deg"])
            pc.set_control_rotation(unreal.Rotator(0, -4.0, math.degrees(math.atan2(-math.sin(h), math.cos(h)))))
    elif name == "rn8":
        settle = 200
        if f == 190:
            jx, jy = d["far"]
            left = terrain_near(w, jx, jy, 1500000.0)
            check("descarga", left == 0, f"celdas de terreno de Junín todavía cargadas: {left}")
    elif name == "mapa" and f == 1:
        pc.toggle_map()
        for _ in range(9):
            pc.zoom_step(1)
        settle = 100
    if f == settle:
        unreal.SystemLibrary.execute_console_command(w, "shot showui")
        unreal.log(f"PROVCAP foto {name}")
    elif f >= settle + 15:
        if name == "mapa":
            pc.toggle_map()
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
