"""Prueba de APARECER Y DESAPARECER del tránsito sin jugar (Fase 8, T3; D-062): Simulate en L_BuenosAires.

Un "jugador de mentira" (foco de prueba del subsistema) en la RN 188, a las 10 de la mañana:
  quieto     20 s en un tramo rural: el tránsito tiene que llegar a la cantidad pedida
  andando    80 s a 90 km/h por la ruta: tiene que seguir habiendo tránsito, sin que nadie aparezca a la vista
  pueblo     20 s en el centro de Junín (más cantidad: calles y avenidas)
  noche      las 3 de la mañana en el mismo lugar: mucho menos
y revisa (TRAFFICSIM3 ...): nadie aparece a menos de 500 m ni a la vista (adelante, a menos de 1,3 km), la
cantidad sigue al objetivo, y el tránsito tarda menos de 1 ms por cuadro.
Capturas: Saved/Screenshots/TrafficSim/anillo_*.png. Resultado: TRAFFICSIM3_RESULT OK / FALLA.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic_ring.py --gui-tick
"""
import json
import os
import re

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "TrafficSim")
DRIVE_KMH = 90.0
PHASES = [("quieto", 20.0), ("andando", 80.0), ("pueblo", 20.0), ("noche", 15.0)]
STATS = re.compile(r"objetivo ([\d.]+), cerca (\d+), en total (\d+), aparecieron (\d+) \(más cerca (\d+) m, a la vista (\d+)\), "
                   r"se fueron (\d+), guardados (\d+), tiempo ([\d.]+) ms")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"phase": "start", "frames": 0, "handle": None, "k": 0, "rows": {}, "fails": []}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def to_unreal(x, y, z):
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


def places():
    segs = json.load(open(os.path.join(GEO, "lanes.json"), encoding="utf-8"))["segments"]
    rural = max([s for s in segs if s["category"] == "rural" and s["class"] == "trunk"],
                key=lambda s: s["length_m"] - 2000.0 * len(s["no_pass"]))
    p = rural["pts"]
    a, b = p[1], p[2]
    towns = json.load(open(os.path.join(GEO, "towns.json"), encoding="utf-8"))
    junin = next(t for t in towns if t["name"] == "Junín")
    return (to_unreal(*a), to_unreal(b[0] - a[0], b[1] - a[1], 0.0)), to_unreal(junin["xy"][0], junin["xy"][1], 80.0)


def stats(traffic):
    m = STATS.search(traffic.get_stats())
    if not m:
        return None
    g = m.groups()
    return {"target": float(g[0]), "near": int(g[1]), "total": int(g[2]), "spawned": int(g[3]), "min_dist": int(g[4]),
            "in_view": int(g[5]), "gone": int(g[6]), "pool": int(g[7]), "ms": float(g[8])}


def set_hour(world, hour):
    clock = next(iter(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.DayNightCycle)), None)
    if clock:
        clock.set_time(1, hour)


def tick(delta):
    try:
        st["frames"] += 1
        if st["phase"] == "start":
            os.makedirs(OUT_DIR, exist_ok=True)
            level_editor.editor_play_simulate()
            st["phase"] = "wait"
            st["frames"] = 0
            return
        world = editor.get_game_world()
        if world is None:
            if st["frames"] > 600:
                finish("TRAFFICSIM3_RESULT FALLA: no arrancó Simulate")
            return
        traffic = unreal.TrafficSubsystem.get(world)
        now = unreal.GameplayStatics.get_time_seconds(world)
        if st["phase"] == "wait":
            if st["frames"] < 60:
                return
            (p, f), junin = places()
            st["focus"], st["fwd"], st["junin"] = p, f, junin
            set_hour(world, 10.0)
            traffic.set_test_focus(p, f)
            st["phase"], st["t0"] = PHASES[0][0], now
            return

        name, length = PHASES[st["k"]]
        t = now - st["t0"]
        # Mover el foco: andando, 90 km/h por el carril; en el pueblo, al centro de Junín.
        if name == "andando":
            res = traffic.get_lane_point_ahead(st["focus"], st["fwd"], DRIVE_KMH / 3.6 * delta)
            if res:
                st["focus"], rot = res
                st["fwd"] = rot.get_forward_vector()
                traffic.set_test_focus(st["focus"], st["fwd"])
            # Cámara "del conductor": 3 m de alto, mirando adelante.
            eye = st["focus"] + unreal.Vector(0, 0, 300.0)
            editor.set_level_viewport_camera_info(eye, unreal.MathLibrary.make_rot_from_x(st["fwd"]))
            if 50.0 < t and not st.get("shot1"):
                st["shot1"] = st["frames"] + 5
            if st.get("shot1") == st["frames"]:
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, "anillo_ruta.png"))
        if name == "pueblo" and t > 15.0 and not st.get("shot2"):
            c = st["junin"]
            eye = c + unreal.Vector(-60000.0, 0.0, 45000.0)
            editor.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, c))
            st["shot2"] = st["frames"] + 30
        if st.get("shot2") == st["frames"]:
            unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, "anillo_pueblo.png"))
        s = stats(traffic)
        if s:
            st["rows"].setdefault(name, []).append((t, s))
        if t >= length:
            st["k"] += 1
            if st["k"] >= len(PHASES):
                verdict()
                return
            nxt = PHASES[st["k"]][0]
            if nxt == "pueblo":
                traffic.set_test_focus(st["junin"], unreal.Vector(1, 0, 0))
            if nxt == "noche":
                set_hour(world, 3.0)
            st["t0"] = now
    except Exception as e:  # noqa: BLE001
        finish(f"TRAFFICSIM3_RESULT FALLA: {e}")


def verdict():
    fails = st["fails"]
    day_target = None
    for name, length in PHASES:
        rows = st["rows"].get(name, [])
        if not rows:
            fails.append(f"sin datos en {name}")
            continue
        settled = [s for t, s in rows if t > length * 0.5]
        avg_near = sum(s["near"] for s in settled) / len(settled)
        avg_target = sum(s["target"] for s in settled) / len(settled)
        avg_ms = sum(s["ms"] for s in settled) / len(settled)
        last = rows[-1][1]
        unreal.log(f"TRAFFICSIM3 {name}: objetivo {avg_target:.1f}, hay {avg_near:.1f} cerca ({last['total']} en total), "
                   f"aparecieron {last['spawned']} (el más cerca a {last['min_dist']} m, a la vista {last['in_view']}), "
                   f"se fueron {last['gone']}, reciclados guardados {last['pool']}, {avg_ms:.2f} ms por cuadro")
        if last["in_view"] > 0:
            fails.append(f"{name}: aparecieron a la vista")
        if last["spawned"] and last["min_dist"] < 499:
            fails.append(f"{name}: apareció uno a {last['min_dist']} m")
        if name in ("quieto", "andando", "pueblo") and avg_target >= 3 and avg_near < 0.6 * min(avg_target, 70):
            fails.append(f"{name}: poco tránsito ({avg_near:.1f} de {avg_target:.1f})")
        if avg_ms > 1.0:
            fails.append(f"{name}: el tránsito tarda {avg_ms:.2f} ms por cuadro")
        if name == "pueblo":
            day_target = avg_target   # la noche es en el mismo lugar (Junín)
        if name == "noche" and day_target and avg_target > 0.25 * day_target:
            fails.append(f"de noche no baja la cantidad ({avg_target:.1f} contra {day_target:.1f})")
    finish("TRAFFICSIM3_RESULT " + ("OK" if not fails else "FALLA: " + "; ".join(fails)))


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
