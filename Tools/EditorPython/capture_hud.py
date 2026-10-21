"""Capturas del HUD con Play real (D-063), en L_BuenosAires con una partida NUEVA (el chofer a pie en Junín).

  a_pie            a la tarde, soleado, a pie (dinero, reloj, necesidades, punto de mira)
  camion           arriba del camión con el motor andando (tablero abajo a la derecha)
  camion_noche     de noche y con lluvia (íconos del clima, luces)
  desarrollo       con ArgenTruck.HudDev 1 (el HUD de siempre, con teclas)
Las capturas incluyen el HUD (comando "Shot showui"); se copian a Saved/Screenshots/HUD/<nombre>.png.
Lo lanza Tools/Scripts/capture_hud.sh (respalda la partida del usuario y la devuelve).
"""
import glob
import os
import shutil

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "HUD")
SHOT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "handle": None, "wait": 0, "before": set()}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def find(w, name):
    return next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name), None)


def shots_now():
    return set(glob.glob(os.path.join(SHOT_DIR, "**", "ScreenShot*.png"), recursive=True))


def prepare(w, pc, name):
    """Deja la escena lista para cada captura."""
    clock, weather = find(w, "DayNightCycle"), find(w, "WeatherSystem")
    if name == "a_pie":
        clock.set_time(15, 15.5)
        weather.set_weather(unreal.WeatherKind.CLOUDY, True)
    elif name == "camion":
        truck = next(iter(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.TruckVehicle)), None)
        if truck:
            pc.possess(truck)
            truck.start_engine()
    elif name == "camion_noche":
        clock.set_time(15, 21.5)
        weather.set_weather(unreal.WeatherKind.RAIN, True)
    elif name == "desarrollo":
        unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.HudDev 1", pc)


SHOTS = ["a_pie", "camion", "camion_noche", "desarrollo"]


def tick(delta):
    try:
        if not st["started"]:
            st["started"] = True
            os.makedirs(OUT_DIR, exist_ok=True)
            unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
            level_editor.editor_request_begin_play()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        st["frames"] += 1
        if st["frames"] < 240:   # que cargue la partida y el mapa
            return
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        name = SHOTS[st["k"]]
        st["wait"] += 1
        if st["wait"] == 1:
            prepare(w, pc, name)
        elif st["wait"] == 150:
            st["before"] = shots_now()
            unreal.SystemLibrary.execute_console_command(w, "Shot showui", pc)
        elif st["wait"] > 170:
            new = sorted(shots_now() - st["before"], key=os.path.getmtime)
            if new or st["wait"] > 400:
                if new:
                    shutil.copy(new[-1], os.path.join(OUT_DIR, name + ".png"))
                    unreal.log(f"HUDCAP {name}: {new[-1]}")
                else:
                    unreal.log(f"HUDCAP {name}: NO se guardó la captura")
                st["k"] += 1
                st["wait"] = 0
                if st["k"] >= len(SHOTS):
                    done(f"HUDCAP_RESULT capturas en {OUT_DIR}")
    except Exception as e:  # noqa: BLE001
        done(f"HUDCAP_RESULT ERROR: {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
