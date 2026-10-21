"""Prueba de los CRUCES del tránsito sin jugar (Fase 8, T5; D-062): Simulate en L_BuenosAires, centro de Junín.

Un cruce de 4 brazos del centro, con autos que llegan por los CUATRO lados (uno por brazo cada 3 s, a 60 m),
en dos tandas de 60 s (sin la aparición automática, para que cuente solo eso):
  sin_reglas   ArgenTruck.TransitoCruces 0: como antes de la T5 (en los cruces se atraviesan)
  con_reglas   ArgenTruck.TransitoCruces 1: ceden el paso, esperan al que está cruzando
Cada medio segundo cuenta: pares de vehículos que se pisan, cuántos ceden el paso y cuántos están trabados
(parados hace más de 30 s). Revisa (TRAFFICSIM5 ...): con reglas se pisan mucho menos (y casi nunca), alguien
cede el paso, siguen pasando autos (no se traba el cruce).
Captura: Saved/Screenshots/TrafficSim/cruces_junin.png. Resultado: TRAFFICSIM5_RESULT OK / FALLA.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic_junction.py --gui-tick
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "TrafficSim")
PHASES = [("sin_reglas", 0), ("con_reglas", 1)]
PHASE_S = 60.0
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"phase": "start", "frames": 0, "handle": None, "k": 0, "rows": {}, "last": -1.0}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def junin():
    towns = json.load(open(os.path.join(GEO, "towns.json"), encoding="utf-8"))
    t = next(t for t in towns if t["name"] == "Junín")
    return unreal.Vector(t["xy"][0] * 100.0, -t["xy"][1] * 100.0, 8000.0)


def busiest_junction(center):
    """El cruce de 4 brazos más cercano al centro de Junín, y de dónde llega cada brazo: [(punto a 60 m, rumbo)]."""
    data = json.load(open(os.path.join(GEO, "lanes.json"), encoding="utf-8"))
    best = min((j for j in data["junctions"] if j["kind"] == "cross" and len(j["approaches"]) == 4),
               key=lambda j: math.hypot(j["x"] * 100 - center.x, -j["y"] * 100 - center.y))
    c = unreal.Vector(best["x"] * 100.0, -best["y"] * 100.0, (best["z"] or 80.0) * 100.0)
    arms = []
    for a in best["approaches"]:
        h = math.radians(a["heading_deg"])          # rumbo del mapa (antihorario desde el este)
        fwd = unreal.Vector(math.cos(h), -math.sin(h), 0.0)   # en Unreal la Y va al sur
        arms.append((c - fwd * 6000.0, fwd))
    return c, arms


def start_phase(world, traffic):
    name, rules = PHASES[st["k"]]
    traffic.clear_all()
    unreal.SystemLibrary.execute_console_command(world, "ArgenTruck.Transito 0")
    unreal.SystemLibrary.execute_console_command(world, f"ArgenTruck.TransitoCruces {rules}")
    st["t0"] = unreal.GameplayStatics.get_time_seconds(world)
    st["last"] = -1.0
    st["next_spawn"] = 0.0
    st["spawned"] = 0
    unreal.log(f"TRAFFICSIM5 empieza {name} en el cruce {st['junction']}")


def feed(world, traffic):
    """Un auto por brazo, a 60 m del cruce, si no hay otro ahí (para no ponerlo encima de la fila)."""
    cars = [c.get_actor_location() for c in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TrafficVehicle)
            if not c.get_editor_property("hidden")]
    for loc, fwd in st["arms"]:
        res = traffic.get_lane_point_ahead(loc, fwd, 0.0)   # donde aparecería de verdad
        if res and all((c - res[0]).length() > 1500.0 for c in cars):
            st["spawned"] += traffic.spawn_ahead(loc, fwd, 1, 0.0, "TestCar")


def tick(delta):
    try:
        st["frames"] += 1
        if st["phase"] == "start":
            os.makedirs(OUT_DIR, exist_ok=True)
            level_editor.editor_play_simulate()
            st["phase"], st["frames"] = "wait", 0
            return
        world = editor.get_game_world()
        if world is None:
            return
        traffic = unreal.TrafficSubsystem.get(world)
        if st["phase"] == "wait":
            if st["frames"] < 60:
                return
            st["center"] = junin()
            st["junction"], st["arms"] = busiest_junction(st["center"])
            clock = next(iter(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DayNightCycle)), None)
            if clock:
                clock.set_time(1, 11.0)
            start_phase(world, traffic)
            st["phase"] = "run"
            return
        t = unreal.GameplayStatics.get_time_seconds(world) - st["t0"]
        name = PHASES[st["k"]][0]
        if t >= st["next_spawn"] and t < PHASE_S - 10.0:
            st["next_spawn"] = t + 3.0
            feed(world, traffic)
        if t - st["last"] >= 0.5:
            st["last"] = t
            report = traffic.get_report().split("\n")
            ov = traffic.get_overlap_count()
            if ov and name == "con_reglas" and st.get("dumped", 0) < 6:
                st["dumped"] = st.get("dumped", 0) + 1
                unreal.log(f"TRAFFICSIM5 se pisan a los {t:.1f} s:\n{traffic.get_overlap_report()}")
            st["rows"].setdefault(name, []).append({"t": t, "overlaps": ov, "spawned": st["spawned"],
                                                    "yield": sum(1 for l in report if l.endswith(" cede")),
                                                    "stuck": traffic.get_stuck_count(30.0), "n": traffic.get_vehicle_count()})
        if name == "con_reglas" and 40.0 < t and not st.get("shot"):
            c = st["junction"]
            eye = c + unreal.Vector(-3000.0, 0.0, 2600.0)
            editor.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, c))
            st["shot"] = st["frames"] + 40
        if st.get("shot") == st["frames"]:
            unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, "cruces_junin.png"))
        if t >= PHASE_S:
            if name == "con_reglas":
                unreal.log(f"TRAFFICSIM5 trabados:\n{traffic.get_stuck_report(30.0)}")
            st["k"] += 1
            if st["k"] >= len(PHASES):
                verdict()
                return
            start_phase(world, traffic)
    except Exception as e:  # noqa: BLE001
        finish(f"TRAFFICSIM5_RESULT FALLA: {e}")


def verdict():
    res = {}
    for name, _ in PHASES:
        rows = [r for r in st["rows"].get(name, []) if r["t"] > 10.0]
        if not rows:
            finish(f"TRAFFICSIM5_RESULT FALLA: sin datos en {name}")
            return
        res[name] = {"overlaps": sum(r["overlaps"] for r in rows) / len(rows),
                     "with_overlap": sum(1 for r in rows if r["overlaps"] > 0) / len(rows),
                     "yield": sum(r["yield"] for r in rows) / len(rows), "stuck": rows[-1]["stuck"], "n": rows[-1]["n"],
                     "spawned": rows[-1]["spawned"]}
        r = res[name]
        unreal.log(f"TRAFFICSIM5 {name}: llegaron {r['spawned']}, quedan {r['n']}; pares pisándose {r['overlaps']:.2f} en promedio "
                   f"({r['with_overlap'] * 100:.0f} % del tiempo con alguno); cediendo el paso {r['yield']:.1f}; trabados {r['stuck']}")
    fails = []
    a, b = res["sin_reglas"], res["con_reglas"]
    if b["overlaps"] > 0.5 or (a["overlaps"] > 0 and b["overlaps"] > 0.35 * a["overlaps"]):
        fails.append(f"con reglas se siguen pisando ({b['overlaps']:.2f} contra {a['overlaps']:.2f})")
    if b["yield"] <= 0.1:
        fails.append("nadie cede el paso")
    if b["stuck"] > 0.15 * max(b["n"], 1):
        fails.append(f"se traban ({b['stuck']} de {b['n']})")
    if b["spawned"] < 0.6 * a["spawned"]:
        fails.append(f"el cruce se tranca (llegaron {b['spawned']} contra {a['spawned']} sin reglas)")
    finish("TRAFFICSIM5_RESULT " + ("OK" if not fails else "FALLA: " + "; ".join(fails)))


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
