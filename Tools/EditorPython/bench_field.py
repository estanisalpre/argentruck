"""Medición de rendimiento del CAMPO (plantas) en L_BuenosAires, con Play real (D-060).

Sirve para comparar opciones con números (antes/después de un cambio). Hace:
  1. QUIETO: cámara a 3 m de altura (como un chofer de camión) en la banquina de la RN 188 (km 160),
     mirando un lote sembrado. Espera a que no queden baldosas por armar y mide 400 cuadros.
  2. ANDANDO: la cámara recorre la ruta a 90 km/h durante 20 s (del km 160 al 160,5) y mide los
     cuadros mientras se generan plantas nuevas (los "tirones").
Resultado en el log: BENCH quieto ... / BENCH andando ... / BENCH_RESULT, con cuadros por segundo
(mediana), el peor 5 % y el peor cuadro, y cuántas plantas hay.
Arranca una partida NUEVA (el chofer a pie, al que se lleva a cada lugar): Tools/Scripts/bench_field.sh
respalda la partida del usuario, la saca y la devuelve al terminar.
Ejecutar con: Tools/Scripts/bench_field.sh [etiqueta]
"""
import json
import math
import os
import sys

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
# Etiqueta y comandos de consola de la corrida: Saved/bench_args.json (lo escribe bench_field.sh).
# Ejemplo: {"label": "sin campo", "commands": ["ArgenTruck.Campo 0"]}
_args_file = os.path.join(unreal.Paths.project_saved_dir(), "bench_args.json")
ARGS = json.load(open(_args_file, encoding="utf-8")) if os.path.isfile(_args_file) else {}
LABEL = ARGS.get("label", "sin etiqueta")
with open(os.path.join(GEO_DIR, "kmposts.json"), encoding="utf-8") as _f:
    _posts = {p["km"]: p for p in json.load(_f)}
P0, P1 = _posts[160]["xy"], _posts[161]["xy"]
DIR = (P1[0] - P0[0], P1[1] - P0[1])
_L = math.hypot(*DIR)
DIR = (DIR[0] / _L, DIR[1] / _L)
SIDE = (-DIR[1], DIR[0])
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "phase": "load", "t": 0.0, "frames": 0, "dt": [], "cam": None, "handle": None, "out": [], "settle": 0}


def unreal_xy(x, y):
    return x * 100.0, -y * 100.0


def ground(w, x, y):
    top = unreal.Vector(x, y, 50000.0)
    hit = unreal.SystemLibrary.line_trace_single(w, top, top - unreal.Vector(0, 0, 100000.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    return t[4].z if t and t[0] else None


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def dressings(w):
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == "FieldDressing"]


def summary(name, dts, w):
    s = sorted(dts)
    med = s[len(s) // 2]
    p95 = s[int(len(s) * 0.95)]
    plants = sum(d.get_instance_count() for d in dressings(w))
    line = (f"BENCH {name} [{LABEL}]: {1.0 / med:.1f} cuadros/s (mediana), peor 5 % {p95 * 1000:.1f} ms, "
            f"peor cuadro {s[-1] * 1000:.1f} ms, {len(s)} cuadros, {plants} plantas")
    # Cuándo fueron los 5 peores cuadros (segundos desde el comienzo): ¿un tirón suelto al principio
    # (compilar un sombreador la primera vez) o tirones repartidos (al armar plantas)?
    acc, times = 0.0, []
    for dt in dts:
        acc += dt
        times.append(acc)
    worst = sorted(range(len(dts)), key=lambda i: -dts[i])[:5]
    line += " | peores en " + ", ".join(f"{times[i]:.1f} s ({dts[i] * 1000:.0f} ms)" for i in sorted(worst))
    unreal.log(line)
    st["out"].append(line)


def put_camera(w, x, y, yaw, z_extra=300.0):
    ux, uy = unreal_xy(x, y)
    g = ground(w, ux, uy)
    loc = unreal.Vector(ux, uy, (g if g is not None else 3500.0) + z_extra)
    st["cam"].set_actor_location(loc, False, True)
    st["cam"].set_editor_property("custom_time_dilation", 1.0)
    st["pc"].set_control_rotation(unreal.Rotator(0.0, -4.0, yaw))
    return g is not None


def tick(delta):
    try:
        step(delta)
    except Exception as e:  # noqa: BLE001
        done(f"BENCH_RESULT ERROR: {e}")


def step(delta):
    if not st["started"]:
        st["started"] = True
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    st["t"] += delta
    st["frames"] += 1
    # Rumbo de la ruta en Unreal (Y = -norte) y la cámara de costado, en la banquina (12 m del eje).
    road_yaw = math.degrees(math.atan2(-DIR[1], DIR[0]))
    if st["phase"] == "load":
        if st["frames"] < 200:   # que cargue la partida y el mapa
            return
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            if a.get_class().get_name() == "WeatherSystem":
                a.set_weather(unreal.WeatherKind.SUNNY, True)
            elif a.get_class().get_name() == "DayNightCycle":
                a.set_time(15, 13.0)
        for cmd in ARGS.get("commands", []):
            unreal.SystemLibrary.execute_console_command(w, cmd, pc)
        st["cam"] = pc.get_controlled_pawn()   # el chofer a pie (partida nueva): se lo lleva a cada lugar
        st["pc"] = pc
        st["phase"] = "settle"
        st["t"] = 0.0
    x, y = P0[0] + SIDE[0] * 12.0, P0[1] + SIDE[1] * 12.0
    if st["phase"] == "settle":
        on_ground = put_camera(w, x, y, road_yaw - 90.0)   # mirando hacia el campo (a la izquierda de la ruta)
        pending = sum(d.get_pending_tiles() for d in dressings(w))
        st["settle"] = st["settle"] + 1 if (on_ground and pending == 0 and st["t"] > 8.0) else 0
        if st["settle"] > 60:
            st["phase"], st["dt"] = "static", []
        elif st["t"] > 90.0:
            done("BENCH_RESULT ERROR: el campo no terminó de cargar en 90 s")
    elif st["phase"] == "static":
        put_camera(w, x, y, road_yaw - 90.0)
        st["dt"].append(delta)
        if len(st["dt"]) >= 400:
            summary("quieto", st["dt"], w)
            st["phase"], st["dt"], st["t"] = "drive", [], 0.0
            if ARGS.get("csv"):
                unreal.SystemLibrary.execute_console_command(w, "csvprofile start", st["pc"])
    elif st["phase"] == "drive":
        d = 25.0 * st["t"]   # 90 km/h
        put_camera(w, x + DIR[0] * d, y + DIR[1] * d, road_yaw - 30.0)
        st["dt"].append(delta)
        if st["t"] >= 20.0:
            summary("andando", st["dt"], w)
            if ARGS.get("csv"):
                unreal.SystemLibrary.execute_console_command(w, "csvprofile stop", st["pc"])
            done("BENCH_RESULT " + " | ".join(st["out"]))


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
