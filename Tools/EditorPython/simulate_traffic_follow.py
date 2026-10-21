"""Prueba de SEGUIR Y FRENAR del tránsito sin jugar (Fase 8, T2; D-062): Simulate en L_BuenosAires.

Dos casos en tramos rectos de la RN 188 rural (TRAFFICSIM2 ...):
  seguir   un camión de prueba (80 km/h) y, 150 m atrás, un auto (110): el auto lo alcanza y lo sigue a
           su velocidad, a ~1,5 s de distancia, sin tocarlo nunca.
  parado   el camión DEL JUGADOR (el 1114 del mapa, con su acoplado) parado en el carril, y dos autos que
           llegan a 110: el primero se detiene a ~3 m del acoplado y el segundo a ~3 m del primero (fila).
           Después el camión se corre 400 m adelante (como si arrancara): los autos tienen que arrancar.
Resultado: TRAFFICSIM2_RESULT OK / FALLA. Captura de la fila: Saved/Screenshots/TrafficSim/fila_detras_del_camion.png.
La partida del usuario no se toca (Simulate no guarda), igual conviene respaldarla.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic_follow.py --gui-tick
"""
import json
import os
import re

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "TrafficSim")
PHASE_A_S = 35.0     # andan hasta acá con el camión parado
PHASE_B_S = 12.0     # después de que el camión "arranca"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
LINE = re.compile(r"^(\d+) (\S+) .* va a (\d+) km/h(?: \(en un cruce\))?(?: hueco ([\d.]+) m( \(jugador\))?)?")
st = {"phase": "start", "frames": 0, "handle": None, "samples": {}, "ids": {}, "fails": []}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def to_unreal(x, y, z):
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


def straight_places():
    """Dos lugares en los tramos rurales rectos más largos de la RN 188: (punto, dirección)."""
    segs = json.load(open(os.path.join(GEO, "lanes.json"), encoding="utf-8"))["segments"]
    rural = sorted([s for s in segs if s["category"] == "rural" and s["class"] == "trunk"],
                   key=lambda s: s["length_m"] - 2000.0 * len(s["no_pass"]), reverse=True)
    out = []
    for s in rural[:2]:
        p = s["pts"]
        i = max(0, int(len(p) * 0.25))
        a, b = p[i], p[min(i + 1, len(p) - 1)]
        out.append((to_unreal(*a), to_unreal(b[0] - a[0], b[1] - a[1], 0.0)))
    return out


def report(traffic):
    out = {}
    for line in traffic.get_report().split("\n"):
        m = LINE.match(line.strip())
        if m:
            out[int(m.group(1))] = {"type": m.group(2), "speed": int(m.group(3)),
                                    "gap": float(m.group(4)) if m.group(4) else None, "player": bool(m.group(5))}
    return out


def spawn(traffic, loc, fwd, dist, kind):
    """Pone un vehículo y devuelve su número."""
    before = set(report(traffic))
    traffic.spawn_ahead(loc, fwd, 1, dist, kind)
    new = [i for i in report(traffic) if i not in before]
    return new[0] if new else None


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
                finish("TRAFFICSIM2_RESULT FALLA: no arrancó Simulate")
            return
        traffic = unreal.TrafficSubsystem.get(world)
        now = unreal.GameplayStatics.get_time_seconds(world)

        if st["phase"] == "wait" and st["frames"] == 60:
            (p1, f1), (p2, f2) = straight_places()
            st["p2"], st["f2"] = p2, f2
            # Cámara al lugar del camión: con World Partition, así se cargan la ruta y el suelo de ahí.
            editor.set_level_viewport_camera_info(p2 + unreal.Vector(0, 0, 3000.0), unreal.Rotator(0, -60, 0))
            # Caso "seguir": camión de prueba adelante, auto 150 m atrás.
            st["ids"]["lento"] = spawn(traffic, p1, f1, 150.0, "TestTruck")
            st["ids"]["seguidor"] = spawn(traffic, p1, f1, 0.0, "TestCar")
            return
        if st["phase"] == "wait" and st["frames"] == 240:
            # Caso "parado": el camión del jugador en el carril, quieto, con el acoplado detrás.
            trucks = [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TruckVehicle)]
            if not trucks:
                finish("TRAFFICSIM2_RESULT FALLA: no hay camión del jugador en el mapa")
                return
            truck = trucks[0]
            res = traffic.get_lane_point_ahead(st["p2"], st["f2"], 0.0)   # (punto, giro) o None
            if not res:
                finish("TRAFFICSIM2_RESULT FALLA: no hay carril en el lugar del camión")
                return
            loc, rot = res
            truck.set_actor_location_and_rotation(loc + unreal.Vector(0, 0, 80.0), rot, False, True)
            # En Simulate el acoplado puede no estar enganchado: igual se lo pone detrás (el propio del camión).
            trailer = truck.get_coupled_trailer() or truck.get_starting_trailer()
            if trailer:
                truck.place_trailer_behind(trailer)
            st["trailer"] = trailer
            st["truck"], st["truck_z"] = truck, loc.z
            back = rot.get_forward_vector() * -1.0
            # Dos autos que llegan: 300 y 380 m detrás del camión.
            st["ids"]["primero"] = spawn(traffic, loc + back * 30000.0, st["f2"], 0.0, "TestCar")
            st["ids"]["segundo"] = spawn(traffic, loc + back * 38000.0, st["f2"], 0.0, "TestCar")
            unreal.log(f"TRAFFICSIM2 puestos: {st['ids']} (acoplado: {'sí' if trailer else 'no'})")
            st["t0"] = now
            st["phase"] = "A"
            return
        if st["phase"] in ("A", "B"):
            t = now - st["t0"]
            rep = report(traffic)
            for name, i in st["ids"].items():
                if i in rep:
                    st["samples"].setdefault(name, []).append((t, rep[i]))
            if st["phase"] == "A" and t > PHASE_A_S - 3.0 and not st.get("shot"):
                # Captura de la fila desde atrás y arriba.
                loc = st["truck"].get_actor_location()
                f = st["f2"]
                n = (f.x ** 2 + f.y ** 2) ** 0.5
                eye = loc - unreal.Vector(f.x / n, f.y / n, 0.0) * 6000.0 + unreal.Vector(0, 0, 1800.0)
                editor.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, loc - unreal.Vector(f.x / n, f.y / n, 0.0) * 1500.0))
                st["shot"] = st["frames"] + 30
            if st.get("shot") and st["frames"] == st["shot"]:
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, "fila_detras_del_camion.png"))
            if st["phase"] == "A" and t >= PHASE_A_S:
                check_a()
                truck = st["truck"]
                st["truck_drop"] = st["truck_z"] - truck.get_actor_location().z
                # El camión "arranca": se corre 400 m adelante (con su acoplado).
                loc, rot = traffic.get_lane_point_ahead(truck.get_actor_location(), st["f2"], 400.0)
                truck.set_actor_location_and_rotation(loc + unreal.Vector(0, 0, 80.0), rot, False, True)
                if st.get("trailer"):
                    truck.place_trailer_behind(st["trailer"])
                st["phase"] = "B"
                st["tB"] = t
                return
            if st["phase"] == "B" and t >= st["tB"] + PHASE_B_S:
                check_b()
                finish("TRAFFICSIM2_RESULT " + ("OK" if not st["fails"] else "FALLA: " + "; ".join(st["fails"])))
    except Exception as e:  # noqa: BLE001
        finish(f"TRAFFICSIM2_RESULT FALLA: {e}")


def series(name):
    return st["samples"].get(name, [])


def check_a():
    fails = st["fails"]
    lento, seg = series("lento"), series("seguidor")
    if lento and seg:
        gaps = [r["gap"] for t, r in seg if r["gap"] is not None]
        last = seg[-1][1]
        unreal.log(f"TRAFFICSIM2 seguir: camión {lento[-1][1]['speed']} km/h, auto {last['speed']} km/h, "
                   f"distancia {last['gap']} m (mínima {min(gaps) if gaps else '-'} m)")
        if last["gap"] is None or abs(last["speed"] - lento[-1][1]["speed"]) > 6:
            fails.append("el auto no quedó siguiendo al camión a su velocidad")
        elif not 20.0 <= last["gap"] <= 70.0:
            fails.append(f"distancia de seguimiento rara ({last['gap']} m)")
        if gaps and min(gaps) < 1.0:
            fails.append("el auto llegó a tocar al camión")
    else:
        fails.append("faltan los vehículos del caso seguir")
    for name in ("primero", "segundo"):
        s = series(name)
        if not s:
            fails.append(f"falta el auto {name}")
            continue
        last = s[-1][1]
        gaps = [r["gap"] for t, r in s if r["gap"] is not None]
        unreal.log(f"TRAFFICSIM2 parado ({name}): {last['speed']} km/h, a {last['gap']} m de "
                   f"{'el camión del jugador' if last['player'] else 'el de adelante'} (mínima {min(gaps) if gaps else '-'} m)")
        if last["speed"] > 2 or last["gap"] is None or not 1.0 <= last["gap"] <= 7.0:
            fails.append(f"el auto {name} no quedó detenido a unos metros")
        if name == "primero" and not last["player"]:
            fails.append("el primero no frenó por el camión del jugador")
        if gaps and min(gaps) < 0.5:
            fails.append(f"el auto {name} tocó al de adelante")


def check_b():
    for name in ("primero", "segundo"):
        s = [r for t, r in series(name) if t > st["tB"] + PHASE_B_S - 2.0]
        speed = s[-1]["speed"] if s else 0
        unreal.log(f"TRAFFICSIM2 arranque ({name}): {speed} km/h después de {PHASE_B_S:.0f} s")
        if speed < 20:
            st["fails"].append(f"el auto {name} no arrancó cuando se fue el camión")
    unreal.log(f"TRAFFICSIM2 el camión bajó {st.get('truck_drop', 0):.0f} cm al quedar parado (suelo cargado)")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
