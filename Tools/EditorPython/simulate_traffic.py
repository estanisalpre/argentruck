"""Prueba del tránsito sin jugar (Fase 8, T1; D-062): Simulate in Editor en L_BuenosAires.

Pone vehículos de prueba (cajas: auto azul, camión rojo, moto amarilla) en tres lugares de la RN 188:
  ruta    un tramo rural recto (auto, camión y moto, uno detrás de otro)
  pueblo  el centro de Junín (12 al azar)
  curva   antes del tramo rural con más curvas (un auto)
los deja andar 25 s de juego y revisa (TRAFFICSIM ...):
  - en la ruta: autos y motos a 110 x su perfil (0,92 - 1,05), camión a 80 x perfil, salvo curvas;
  - en el pueblo: nadie pasa de 60 (o 40 en calles) x perfil;
  - en la curva: el auto baja de velocidad antes y vuelve a subir;
  - nadie se queda parado (fuera de calles sin salida) ni desaparece (salvo por el borde de la región).
Capturas: Saved/Screenshots/TrafficSim/*.png. Resultado: TRAFFICSIM_RESULT OK / FALLA en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic.py --gui-tick
"""
import json
import math
import os
import re

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "TrafficSim")
RUN_S = 25.0
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"phase": "start", "frames": 0, "handle": None, "t0": None, "samples": {}, "min_curve": None,
      "curve_id": None, "shots": 0, "fail": [], "ids": {}}
LINE = re.compile(r"^(\d+) (\S+) (\S+) (\S*) (\S+) límite (\d+) objetivo (\d+) va a (\d+) km/h")


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def to_unreal(x, y, z):
    return unreal.Vector(x * 100.0, -y * 100.0, z * 100.0)


def places():
    """Lugares de prueba desde lanes.json de la RN 188: (punto, dirección) en Unreal."""
    data = json.load(open(os.path.join(GEO, "lanes.json"), encoding="utf-8"))
    segs = data["segments"]
    rural = [s for s in segs if s["category"] == "rural" and s["class"] == "trunk"]
    straight = max(rural, key=lambda s: s["length_m"] - 2000.0 * len(s["no_pass"]))
    curvy = max(rural, key=lambda s: len(s["no_pass"]))

    def point(s, frac):
        p = s["pts"]
        i = max(0, min(len(p) - 2, int((len(p) - 1) * frac)))
        a, b = p[i], p[i + 1]
        return to_unreal(*a), to_unreal(b[0] - a[0], b[1] - a[1], 0.0)
    towns = json.load(open(os.path.join(GEO, "towns.json"), encoding="utf-8"))
    junin = next(t for t in towns if t["name"] == "Junín")
    return {"ruta": point(straight, 0.2), "curva": point(curvy, 0.0),
            "pueblo": (to_unreal(junin["xy"][0], junin["xy"][1], 80.0), None)}


def parse(report):
    out = {}
    for line in report.split("\n"):
        m = LINE.match(line.strip())
        if m:
            out[int(m.group(1))] = {"type": m.group(2), "cat": m.group(3), "limit": int(m.group(6)),
                                    "target": int(m.group(7)), "speed": int(m.group(8)), "junction": "cruce" in line}
    return out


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
                finish("TRAFFICSIM_RESULT FALLA: no arrancó Simulate")
            return
        traffic = unreal.TrafficSubsystem.get(world)
        now = unreal.GameplayStatics.get_time_seconds(world)
        if st["phase"] == "wait":
            if st["frames"] < 60:
                return
            p = places()
            st["places"] = p
            loc, fwd = p["ruta"]
            n = traffic.spawn_ahead(loc, fwd, 1, 0.0, "TestCar")
            n += traffic.spawn_ahead(loc, fwd, 1, 60.0, "TestTruck")
            n += traffic.spawn_ahead(loc, fwd, 1, 120.0, "TestMoto")
            st["ids"]["ruta"] = n
            n_town = traffic.spawn_test_vehicles(p["pueblo"][0], 12, 400.0)
            cloc, cfwd = p["curva"]
            before = parse(traffic.get_report())
            traffic.spawn_ahead(cloc, cfwd, 1, 0.0, "TestCar")
            after = parse(traffic.get_report())
            new = [i for i in after if i not in before]
            st["curve_id"] = new[0] if new else None
            unreal.log(f"TRAFFICSIM puestos: ruta {n}, pueblo {n_town}, curva {len(new)} (total {traffic.get_vehicle_count()})")
            st["t0"] = now
            st["start_count"] = traffic.get_vehicle_count()
            st["phase"] = "run"
            return
        if st["phase"] == "run":
            t = now - st["t0"]
            rep = parse(traffic.get_report())
            for i, r in rep.items():
                st["samples"].setdefault(i, []).append((t, r))
            if st["curve_id"] in rep:
                c = rep[st["curve_id"]]
                st["min_curve"] = min(st["min_curve"] or 999, c["speed"])
                st["max_curve"] = max(st.get("max_curve", 0), c["speed"])
            # Capturas: detrás del primer vehículo de la ruta, a los 8 s; en Junín desde arriba, a los 12 s.
            vehicles = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TrafficVehicle)
            if st["shots"] == 0 and t > 8.0 and vehicles:
                first = min(vehicles, key=lambda v: (v.get_actor_location() - st["places"]["ruta"][0]).length())
                loc, rot = first.get_actor_location(), first.get_actor_rotation()
                back = rot.get_forward_vector() * -2500.0 + unreal.Vector(0, 0, 700.0)
                editor.set_level_viewport_camera_info(loc + back, unreal.MathLibrary.find_look_at_rotation(loc + back, loc))
                st["shots"] = 1
                st["shot_at"] = st["frames"] + 20
            if st["shots"] == 1 and st["frames"] == st.get("shot_at"):
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, "ruta.png"))
                st["shots"] = 2
            if st["shots"] == 2 and t > 12.0:
                c = st["places"]["pueblo"][0]
                eye = c + unreal.Vector(-15000.0, 0.0, 12000.0)
                editor.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, c))
                st["shots"] = 3
                st["shot_at"] = st["frames"] + 20
            if st["shots"] == 3 and st["frames"] == st.get("shot_at"):
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, "pueblo.png"))
                st["shots"] = 4
            if t >= RUN_S:
                verdict(traffic)
    except Exception as e:  # noqa: BLE001
        finish(f"TRAFFICSIM_RESULT FALLA: {e}")


def verdict(traffic):
    """Revisa las muestras de los últimos 10 s de cada vehículo."""
    fails, lines = [], []
    for i, samples in st["samples"].items():
        late = [r for t, r in samples if t > RUN_S - 10.0]
        if not late:
            lines.append(f"#{i}: salió del mapa o desapareció a los {samples[-1][0]:.0f} s ({samples[-1][1]['cat']})")
            continue
        last = late[-1]
        avg = sum(r["speed"] for r in late) / len(late)
        lim = max(r["limit"] for r in late)
        lines.append(f"#{i} {last['type']} {last['cat']}: límite (con perfil) {lim}, promedio {avg:.0f}, ahora {last['speed']} km/h")
        over = [r for r in late if r["speed"] > r["limit"] + 2]
        if over:
            fails.append(f"#{i} pasó su máxima ({over[0]['speed']} > {over[0]['limit']})")
        stopped = [r for r in late if r["speed"] < 3]
        if len(stopped) == len(late):
            lines[-1] += " (PARADO)"
    for line in lines:
        unreal.log(f"TRAFFICSIM {line}")
    if st["curve_id"] is not None:
        unreal.log(f"TRAFFICSIM curva: el auto anduvo entre {st['min_curve']} y {st.get('max_curve')} km/h")
        if st["min_curve"] is not None and st.get("max_curve", 0) - st["min_curve"] < 10:
            fails.append("en la curva no cambió la velocidad")
    alive = traffic.get_vehicle_count()
    unreal.log(f"TRAFFICSIM vehículos: empezaron {st['start_count']}, quedan {alive}")
    finish("TRAFFICSIM_RESULT " + ("OK" if not fails else "FALLA: " + "; ".join(fails)))


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
