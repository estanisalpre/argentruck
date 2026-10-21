"""Capturas de la LLUVIA con Play real (el telón de lluvia sigue a la cámara del jugador, que
en Simulate no existe). Correr con Tools/Scripts/test_save.sh (respalda la partida real):
  Tools/Scripts/test_save.sh Tools/EditorPython/capture_rain.py RAINCAP

Toma: tapado (llovizna), lluvia y tormenta de día, y tormenta de noche con relámpago, con el
jugador a pie mirando la ruta (gotas en la pantalla); y la tormenta desde la cabina (gotas en
los vidrios). Salida: Saved/Screenshots/Weather/play_*.png y RAINCAP en el log.
"""
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Weather")
K = unreal.WeatherKind
SHOTS = [("play_tormenta_singotas", K.STORM, 13.0), ("play_tapado", K.OVERCAST, 13.0), ("play_lluvia", K.RAIN, 13.0), ("play_tormenta", K.STORM, 13.0), ("play_tormenta_b", K.STORM, 13.0),
         ("play_tormenta_noche_rayo", K.STORM, 22.0), ("play_cabina_tormenta", K.STORM, 13.0)]
SETTLE_FRAMES = 200   # que se moje la pantalla (o el vidrio)
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"phase": "start", "frames": 0, "k": 0, "handle": None}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step()
    except Exception as e:
        done(f"RAINCAP_RESULT ERROR: {e}")


def step():
    if st["phase"] == "start":
        os.makedirs(OUT_DIR, exist_ok=True)
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        st["phase"] = "play"
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    if st["frames"] < 60 and st["k"] == 0 and "ready" not in st:
        return
    st["ready"] = True
    if st["k"] >= len(SHOTS):
        done(f"RAINCAP_RESULT {len(SHOTS)} capturas en {OUT_DIR}")
        return
    name, kind, hour = SHOTS[st["k"]]
    actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
    clock = next(a for a in actors if a.get_class().get_name() == "DayNightCycle")
    weather = next(a for a in actors if a.get_class().get_name() == "WeatherSystem")
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    if st["frames"] == 2:   # prueba: con y sin gotas en la pantalla
        unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.GotasPantalla " + ("0" if "singotas" in name else "1"))
    if name.startswith("play_cabina") and st["frames"] == 2:
        truck = next(a for a in actors if a.get_class().get_name() == "BP_TruckMule_C")
        pc.enter_vehicle(truck)
    if not name.startswith("play_cabina"):
        pc.set_control_rotation(unreal.Rotator(0.0, 3.0, 150.0))   # (roll, pitch, yaw): hacia el oeste, el horizonte
    clock.set_time(clock.get_day(), hour)
    if st["frames"] % 1000 == 0 or st.get("set") != st["k"]:
        weather.set_weather(kind, True)
        st["set"] = st["k"]
        st["frames"] = 1
    if name.endswith("_rayo") and st["frames"] == SETTLE_FRAMES - 2:
        weather.force_lightning(1.0)
    if st["frames"] == SETTLE_FRAMES:
        unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(OUT_DIR, f"{name}.png"))
        curtain = weather.get_editor_property("rain_curtain")
        unreal.log(f"RAINCAP {name}: telón visible {curtain.is_visible()}, lluvia {weather.get_rain_intensity():.2f}, "
                   f"viento {weather.get_wind_kmh():.0f} km/h, relámpago {weather.get_lightning_lux():.1f} lux")
    elif st["frames"] >= SETTLE_FRAMES + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
