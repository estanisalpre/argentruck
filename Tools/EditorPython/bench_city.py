"""Mide el RENDIMIENTO de una ciudad entera (prueba de carga, D-065) con Play real en L_Proto_CityLoad (15 x 15 manzanas).

Para cada vista, de día (15:00) y de noche (22:00, faroles y ventanas prendidos): pone la cámara, espera 2,5 s a que se
asiente y mide 6 s de cuadros (tiempo real): cuadros/s promedio, ms por cuadro y el peor cuadro.
  calle      a la altura de los ojos, en una calle que cruza toda la ciudad (se ve todo el fondo de la calle)
  alta       a 35 m, en el borde sur, mirando al centro (techos y árboles de muchas cuadras)
  aerea      a 300 m, se ve la ciudad entera
  manejando  la cámara avanza (hacia donde mira) por la calle a 50 km/h (carga de celdas y árboles que van apareciendo)
Escribe BENCHCITY <etiqueta> <vista> <hora> <fps> <ms> <peor> y lo agrega a Saved/Bench/city.csv.
Otro mapa y otras vistas (p. ej. Junín en L_BuenosAires, bench_junin.sh): "map" y "views" en el archivo de argumentos
(vistas: [nombre, hora, [x, y, z] cámara, [x, y, z] mira a, m/s], en m de Unreal); el jugador se lleva a la primera
vista (World Partition carga alrededor del jugador) y se espera "stream_s" segundos a que cargue.
La etiqueta sale de Saved/bench_city_args.json ({"label": "base"}); con "shots": true además saca una foto de cada vista
(Saved/Screenshots/CityLoad/<etiqueta>_<vista>_<hora>.png). Lo lanza Tools/Scripts/bench_city.sh "etiqueta".
"""
import glob
import json
import os
import shutil
import time

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_CityLoad"
_ARGS0 = os.path.join(unreal.Paths.project_saved_dir(), "bench_city_args.json")
if os.path.exists(_ARGS0):
    MAP_PATH = json.load(open(_ARGS0, encoding="utf-8")).get("map", MAP_PATH)
SAVED = unreal.Paths.project_saved_dir()
ARGS = os.path.join(SAVED, "bench_city_args.json")
CSV = os.path.join(SAVED, "Bench", "city.csv")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SETTLE_S, MEASURE_S = 2.5, 6.0
DRIVE_MS = 50 / 3.6
# (nombre, hora, cámara (m), mira a (m), avanza (m/s, en +Y))
VIEWS = [(n, h, eye, tgt, spd) for h in (15.0, 22.0) for n, eye, tgt, spd in (
    ("calle", (-2250, -745, 1.7), (-2250, 500, 1.7), 0.0),
    ("alta", (-2200, -820, 35.0), (-2200, 0, 0.0), 0.0),
    ("aerea", (-2200, -1400, 300.0), (-2200, 0, 0.0), 0.0),
    ("manejando", (-2250, -700, 1.7), (-2250, 500, 1.7), DRIVE_MS),
)]
st = {"started": False, "frames": 0, "k": 0, "phase": "set", "t0": 0.0, "times": [], "handle": None, "cam": None,
      "label": "sin_etiqueta", "rows": [], "shots": False}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def find(w, name):
    return next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name), None)


def aim(eye, target):
    loc = unreal.Vector(eye[0] * 100, eye[1] * 100, eye[2] * 100)
    return loc, unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(target[0] * 100, target[1] * 100, target[2] * 100))


def tick(delta):
    try:
        if not st["started"]:
            st["started"] = True
            if os.path.exists(ARGS):
                a = json.load(open(ARGS, encoding="utf-8"))
                st["label"], st["shots"] = a.get("label", st["label"]), a.get("shots", False)
                if a.get("views"):
                    VIEWS[:] = [(v[0], v[1], tuple(v[2]), tuple(v[3]), v[4]) for v in a["views"]]
                st["stream_s"] = a.get("stream_s", 0.0)
                st["settle_s"] = a.get("settle_s", SETTLE_S)
            ed = unreal.EditorLevelLibrary.get_editor_world()
            unreal.SystemLibrary.execute_console_command(ed, "ArgenTruck.Menu 0")
            first = VIEWS[0][2]
            cam = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
                unreal.CameraActor, unreal.Vector(first[0] * 100, first[1] * 100, first[2] * 100), unreal.Rotator(0, 0, 0), False)
            cam.tags = ["BenchCam"]
            try:
                cam.set_editor_property("is_spatially_loaded", False)   # World Partition: que esté siempre
            except Exception:  # noqa: BLE001
                pass
            cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
            level_editor.editor_request_begin_play()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        st["frames"] += 1
        if st["frames"] < 400:          # que cargue todo y compilen los sombreadores
            return
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        if st.get("stream_s", 0) > 0 and "streamed" not in st:
            # Mapa grande: el jugador (a pie) se lleva a la primera vista y se espera a que cargue lo de alrededor.
            if "stream_t0" not in st:
                first = VIEWS[0][2]
                pawn = pc.get_controlled_pawn()
                if pawn:
                    pawn.set_actor_location(unreal.Vector(first[0] * 100, first[1] * 100, first[2] * 100 + 200), False, True)
                st["stream_t0"] = time.perf_counter()
            if time.perf_counter() - st["stream_t0"] < st["stream_s"]:
                return
            st["streamed"] = True
        if st["cam"] is None:
            st["cam"] = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor)
                             if "BenchCam" in [str(t) for t in a.tags])
        name, hour, eye, target, speed = VIEWS[st["k"]]
        now = time.perf_counter()
        if st["phase"] == "set":
            clock, weather = find(w, "DayNightCycle"), find(w, "WeatherSystem")
            if clock:
                clock.set_time(15, hour)
                unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.Escala 0.1", pc)   # la hora casi quieta
            if weather:
                weather.set_weather(unreal.WeatherKind.SUNNY, True)
            loc, rot = aim(eye, target)
            st["cam"].set_actor_location_and_rotation(loc, rot, False, True)
            pc.set_view_target_with_blend(st["cam"], 0.0)
            st["phase"], st["t0"], st["times"] = "settle", now, []
            return
        if speed > 0:
            # Avanza hacia donde mira (en el plano). Ejemplo: 13,9 m/s = 50 km/h.
            loc, fwd = st["cam"].get_actor_location(), st["cam"].get_actor_forward_vector()
            flat = unreal.Vector(fwd.x, fwd.y, 0.0).normal()
            st["cam"].set_actor_location(loc + flat * (speed * 100 * delta), False, True)
        if st["phase"] == "settle":
            if now - st["t0"] >= st.get("settle_s", SETTLE_S):
                st["phase"], st["t0"], st["last"] = "measure", now, now
            return
        if st["phase"] == "shot":
            # Foto de la vista (opcional): se espera 1 s a que aparezca el archivo y se copia con su nombre.
            if now - st["t0"] > 1.0:
                new = sorted(set(glob.glob(os.path.join(SAVED, "Screenshots", "**", "ScreenShot*.png"), recursive=True))
                             - st["before"], key=os.path.getmtime)
                if new:
                    out = os.path.join(SAVED, "Screenshots", "CityLoad")
                    os.makedirs(out, exist_ok=True)
                    shutil.copy(new[-1], os.path.join(out, f"{st['label']}_{name}_{hour:.0f}.png"))
                next_view()
            return
        st["times"].append(now - st["last"])
        st["last"] = now
        if now - st["t0"] >= MEASURE_S:
            t = st["times"]
            fps = len(t) / sum(t)
            worst = max(t) * 1000
            lights = unreal.StreetLightSubsystem.get(w)
            active = lights.get_active_light_count() if lights else -1
            row = [st["label"], name, f"{hour:.0f}", f"{fps:.1f}", f"{1000 / fps:.2f}", f"{worst:.1f}", str(active)]
            st["rows"].append(row)
            unreal.log("BENCHCITY " + " ".join(row))
            # El generador del campo en esta vista (para ver si planta: cultivos, yuyos y banquina, grupos).
            for fd in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.FieldDressing):
                unreal.log(f"BENCHFIELD {name}: {fd.get_actor_label()} {fd.get_layer_stats()} pendientes {fd.get_pending_tiles()}")
            if st["shots"]:
                st["before"] = set(glob.glob(os.path.join(SAVED, "Screenshots", "**", "ScreenShot*.png"), recursive=True))
                unreal.SystemLibrary.execute_console_command(w, "Shot", pc)
                st["phase"], st["t0"] = "shot", now
                return
            next_view()
    except Exception as e:  # noqa: BLE001
        done(f"BENCHCITY_RESULT ERROR: {e}")


def next_view():
    """Pasa a la vista siguiente; al terminar todas, agrega las mediciones al CSV y cierra."""
    st["k"] += 1
    st["phase"] = "set"
    if st["k"] < len(VIEWS):
        return
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    new = not os.path.exists(CSV)
    with open(CSV, "a", encoding="utf-8") as f:
        if new:
            f.write("etiqueta,vista,hora,fps,ms,peor_ms,focos\n")
        for r in st["rows"]:
            f.write(",".join(r) + "\n")
    done(f"BENCHCITY_RESULT {len(st['rows'])} mediciones -> {CSV}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
