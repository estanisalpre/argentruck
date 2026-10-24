"""Capturas de la MANZANA DE PRUEBA con Play real (D-065), en L_Proto_Depot: de día (calle, esquina, plaza, vereda de cerca,
desde arriba) y de noche (faroles). En cada una: CITYCAP <nombre> y cuántos faroles hay y cuántos alumbran.
La cámara es una CameraActor (se pone en el mapa del editor antes de Play, sin guardarlo) que se mueve a cada lugar (sin HUD). Capturas en Saved/Screenshots/City/<nombre>.png.
Lo lanza Tools/Scripts/capture_city.sh (respalda la partida del mapa de prueba y la devuelve).
Lugares (m de Unreal): manzana X -995..-905, Y 65..155; plaza X -895..-805; calles de 10 m alrededor.
"""
import glob
import os
import shutil

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "City")
SHOT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "wait": 0, "handle": None, "before": set(), "cam": None}

# (nombre, hora, cámara (m), mira a (m)). Ejemplo: "calle" a las 15:00 desde la calle del sur mirando al este.
SHOTS = [
    ("calle", 15.0, (-990, 58, 1.7), (-930, 70, 4.0)),
    ("esquina", 15.0, (-1012, 48, 9.0), (-960, 100, 2.0)),
    ("frente_norte", 15.0, (-920, 162, 1.7), (-975, 150, 4.0)),
    ("plaza", 15.0, (-899, 100, 2.0), (-850, 115, 1.0)),
    ("vereda", 15.0, (-962, 61.0, 1.6), (-957, 65.5, 0.0)),
    ("aerea", 15.0, (-905, -15, 95.0), (-900, 105, 0.0)),
    ("tarde", 19.0, (-990, 58, 1.7), (-930, 70, 4.0)),
    ("prendiendo", 20.0, (-990, 58, 1.7), (-930, 70, 4.0)),
    ("noche_farol", 22.0, (-945, 57.5, 2.0), (-950, 63.8, 7.3)),
    ("noche_calle", 22.0, (-990, 58, 1.7), (-930, 70, 4.0)),
    ("noche_esquina", 22.0, (-1012, 48, 9.0), (-960, 100, 2.0)),
    ("noche_aerea", 22.0, (-905, -15, 95.0), (-900, 105, 0.0)),
]


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def find(w, name):
    return next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name), None)


def shots_now():
    return set(glob.glob(os.path.join(SHOT_DIR, "**", "ScreenShot*.png"), recursive=True))


def place_camera(w, pc, eye, target):
    loc = unreal.Vector(eye[0] * 100, eye[1] * 100, eye[2] * 100)
    rot = unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(target[0] * 100, target[1] * 100, target[2] * 100))
    if st["cam"] is None:
        # La cámara se puso en el mapa del editor antes de Play (Python no crea actores en el mundo de juego): acá está su copia.
        st["cam"] = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor)
                          if "CityCaptureCam" in [str(t) for t in a.tags]), None)
        if st["cam"] is None:
            raise RuntimeError("no está la cámara CityCaptureCam en el mundo de juego")
    st["cam"].set_actor_location_and_rotation(loc, rot, False, True)
    pc.set_view_target_with_blend(st["cam"], 0.0)


def tick(delta):
    try:
        if not st["started"]:
            st["started"] = True
            os.makedirs(OUT_DIR, exist_ok=True)
            unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")
            cam = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
                unreal.CameraActor, unreal.Vector(-95000, 5800, 170), unreal.Rotator(0, 0, 0), False)
            cam.set_actor_label("CityCaptureCam")
            cam.tags = ["CityCaptureCam"]
            cam.camera_component.set_editor_property("field_of_view", 75.0)
            cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
            level_editor.editor_request_begin_play()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        st["frames"] += 1
        if st["frames"] < 300:          # que cargue la partida y compilen los materiales nuevos
            return
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        name, hour, eye, target = SHOTS[st["k"]]
        st["wait"] += 1
        if st["wait"] == 1:
            clock, weather = find(w, "DayNightCycle"), find(w, "WeatherSystem")
            if clock:
                clock.set_time(15, hour)
            if weather:
                weather.set_weather(unreal.WeatherKind.SUNNY, True)
            place_camera(w, pc, eye, target)
        elif st["wait"] == (400 if st["k"] == 0 else 150):
            lights = unreal.StreetLightSubsystem.get(w)
            info = f"faroles {lights.get_lamp_count()}, alumbrando {lights.get_active_light_count()}" if lights else "sin subsistema de faroles"
            unreal.log(f"CITYCAP {name} {hour:.1f} h: {info}")
            st["before"] = shots_now()
            unreal.SystemLibrary.execute_console_command(w, "Shot", pc)
        elif st["wait"] > (420 if st["k"] == 0 else 170):
            new = sorted(shots_now() - st["before"], key=os.path.getmtime)
            if new or st["wait"] > 600:
                if new:
                    shutil.copy(new[-1], os.path.join(OUT_DIR, name + ".png"))
                else:
                    unreal.log(f"CITYCAP {name}: NO se guardó la captura")
                st["k"] += 1
                st["wait"] = 0
                if st["k"] >= len(SHOTS):
                    done(f"CITYCAP_RESULT {len(SHOTS)} capturas en {OUT_DIR}")
    except Exception as e:  # noqa: BLE001
        done(f"CITYCAP_RESULT ERROR: {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
