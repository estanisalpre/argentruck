"""Prueba con capturas de la región RN 188 (Junín - Lincoln, D-047), con Play real.
Correr con (después borrar Saved/SaveGames/Partida_L_Region_RN188.sav, que la prueba deja):
  Tools/Scripts/editor_python.sh Tools/EditorPython/capture_junin.py --gui-tick

  1. junin_calle   -> el jugador al lado del camión en una calle del centro de Junín.
  2. arranque      -> el camión anda 8 s de juego despacio por esa calle sin caerse.
  3. mojon         -> el jugador a pie frente a un mojón de la RN 188 (placa "RN 188 / km").
  4. junin_arriba  -> cámara libre a 150 m sobre Junín.
  5. mapa_zoom     -> mapa M acercado: "Estás en ... Junín".
Salida: Saved/Screenshots/WindowsEditor/ y JUNINCAP en el log.
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Regions/L_Region_RN188"
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "handle": None, "ready": False, "checks": [], "d": {}}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"JUNINCAP {name}: {detail} -> {'bien' if ok else 'MAL'}")


def find_all(w, cls_name):
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == cls_name]


def under(w, actor):
    loc = actor.get_actor_location()
    hit = unreal.SystemLibrary.line_trace_single(w, loc + unreal.Vector(0, 0, 100), loc - unreal.Vector(0, 0, 500),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [actor], unreal.DrawDebugTrace.NONE, True)
    return (loc.z - hit.to_tuple()[4].z) if hit else 9999.0


def tick(delta):
    try:
        step()
    except Exception as e:
        done(f"JUNINCAP_RESULT ERROR: {e}")


def step():
    if not st["started"]:
        st["started"] = True
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    f = st["frames"]
    d = st["d"]
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    truck = find_all(w, "BP_TruckMule_C")[0]
    move = truck.get_editor_property("vehicle_movement_component")
    if not st["ready"]:
        if f < 90:
            return
        next(iter(find_all(w, "WeatherSystem"))).set_weather(unreal.WeatherKind.SUNNY, True)
        clock = find_all(w, "DayNightCycle")[0]
        clock.set_time(clock.get_day(), 11.0)
        posts = find_all(w, "KmPost")
        kms = sorted(p.get_editor_property("km") for p in posts)
        check("mojones", len(posts) > 70 and kms == list(range(kms[0], kms[0] + len(kms))),
              f"{len(posts)} mojones de la {posts[0].get_editor_property('route_ref') if posts else '?'}, km {kms[0] if kms else '-'} a {kms[-1] if kms else '-'}, sin saltos")
        gap = under(w, truck)
        check("camión en Junín", gap < 300.0, f"camión apoyado a {gap:.0f} cm del piso")
        st["ready"], st["frames"] = True, 0
        return
    shots = ["junin_calle", "arranque", "mojon", "junin_arriba", "mapa_zoom"]
    if st["k"] >= len(shots):
        done(f"JUNINCAP_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if all(st['checks']) else 'FALLA'}")
        return
    name = shots[st["k"]]
    settle = 60
    if name == "junin_calle" and f == 1:
        pawn = pc.get_controlled_pawn()
        pc.set_control_rotation(unreal.Rotator(0, -5, unreal.MathLibrary.find_look_at_rotation(pawn.get_actor_location(), truck.get_actor_location()).yaw))
    elif name == "arranque":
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
            gap = under(w, truck)
            check("arranque", dist > 5.0 and gap < 300.0, f"anduvo {dist:.0f} m por la calle, apoyado a {gap:.0f} cm del piso")
    elif name == "mojon" and f == 1:
        posts = find_all(w, "KmPost")
        loc = truck.get_actor_location()
        post = min(posts, key=lambda p: (p.get_actor_location() - loc).length())
        fwd = post.get_actor_forward_vector()
        pawn = pc.get_controlled_pawn()
        eye = post.get_actor_location() + fwd * 400.0 + unreal.Vector(0, 0, 60.0)
        pawn.set_actor_location(eye, False, True)
        rot = unreal.MathLibrary.find_look_at_rotation(eye + unreal.Vector(0, 0, 100), post.get_actor_location() + unreal.Vector(0, 0, 110))
        pc.set_control_rotation(unreal.Rotator(0, rot.pitch, rot.yaw))
        unreal.log(f"JUNINCAP mojón más cercano: {post.get_editor_property('route_ref')} km {post.get_editor_property('km')}")
    elif name == "junin_arriba":
        if f == 1:
            pc.toggle_free_camera()
        if f == 10:
            with open(os.path.join(GEO_DIR, "towns.json"), encoding="utf-8") as fh:
                c = next(t["xy"] for t in json.load(fh) if t["name"] == "Junín")
            cam = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor)[0]
            cam.set_actor_location_and_rotation(unreal.Vector(c[0] * 100.0 - 60000.0, -c[1] * 100.0 + 60000.0, 25000.0),
                                                unreal.Rotator(0, -25.0, -45.0), False, True)
        if f == settle + 10:
            pc.toggle_free_camera()
        settle = 80
    elif name == "mapa_zoom" and f == 1:
        pc.toggle_map()
        for _ in range(9):
            pc.zoom_step(1)
        settle = 100
    if f == settle:
        unreal.SystemLibrary.execute_console_command(w, "shot showui")
        unreal.log(f"JUNINCAP foto {name}")
    elif f >= settle + 15:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
