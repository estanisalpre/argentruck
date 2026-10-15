"""Capturas de los 5 estados del tiempo (sin jugar) y chequeos de sol y temperatura.

En Simulate in Editor:
  1. ArgenTruck.ClimaInfo (sol y probabilidades por mes, al log).
  2. 15 de enero y 15 de julio: temperatura a las 6:00 y a las 15:00 con tiempo soleado.
  3. 15 de enero 13:00: cada estado (soleado, nublado, tapado, lluvia, tormenta) -> captura
     mirando al oeste. Y tormenta de noche (22:00), sin y con un relámpago a 1 km.
Salida: Saved/Screenshots/Weather/*.png y WEATHERCAP ... en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_weather.py --gui-tick
"""
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Weather")
CAM_LOCATION = unreal.Vector(-4500.0, 1500.0, 500.0)
CAM_ROTATION = unreal.Rotator(0.0, 6.0, 150.0)   # (roll, pitch, yaw): hacia el oeste-norte, algo arriba
SETTLE_FRAMES = 150
K = unreal.WeatherKind
SHOTS = [("soleado", K.SUNNY, 13.0), ("nublado", K.CLOUDY, 13.0), ("tapado", K.OVERCAST, 13.0),
         ("lluvia", K.RAIN, 13.0), ("tormenta", K.STORM, 13.0), ("tormenta_noche", K.STORM, 22.0),
         ("tormenta_noche_rayo", K.STORM, 22.0)]

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"started": False, "phase": "info", "k": 0, "frames": 0, "handle": None, "temps": []}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step()
    except Exception as e:
        finish(f"WEATHERCAP_RESULT ERROR: {e}")


def find(w, name):
    return next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name)


def step():
    if not st["started"]:
        st["started"] = True
        os.makedirs(OUT_DIR, exist_ok=True)
        level_editor.editor_play_simulate()
        return
    w = editor.get_game_world()
    if w is None:
        return
    clock, weather = find(w, "DayNightCycle"), find(w, "WeatherSystem")
    st["frames"] += 1
    if st["phase"] == "info" and st["frames"] == 10:
        unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.ClimaInfo")
        st["temps"] = [(15, 1, 6.0), (15, 1, 15.0), (15, 7, 6.0), (15, 7, 15.0)]
        st["phase"], st["frames"] = "temps", 0
        return
    if st["phase"] == "temps":
        day, month, hour = st["temps"][0]
        if st["frames"] == 1:
            clock.set_date(day, month)
            clock.set_time(clock.get_day(), hour)
            weather.set_weather(K.SUNNY, True)
        elif st["frames"] == 5:   # la temperatura se calcula en el tick del clima
            clock.set_time(clock.get_day(), hour)
        elif st["frames"] == 8:
            unreal.log(f"WEATHERCAP {day}/{month} {hour:.0f}:00 soleado: {weather.get_temperature():.1f} °C "
                       f"(sol {clock.get_sunrise_hour():.2f}-{clock.get_sunset_hour():.2f} h, incluye la variación del día)")
            st["temps"].pop(0)
            st["frames"] = 0
            if not st["temps"]:
                clock.set_date(15, 1)
                st["phase"] = "shots"
        return
    if st["phase"] != "shots":
        return
    if st["k"] >= len(SHOTS):
        finish(f"WEATHERCAP_RESULT {len(SHOTS)} capturas en {OUT_DIR}")
        return
    name, kind, hour = SHOTS[st["k"]]
    editor.set_level_viewport_camera_info(CAM_LOCATION, CAM_ROTATION)
    clock.set_time(clock.get_day(), hour)
    if st["frames"] == 1:
        weather.set_weather(kind, True)
    if name.endswith("_rayo") and st["frames"] == SETTLE_FRAMES - 2:
        weather.force_lightning(1.0)   # destello justo antes de la foto
    if st["frames"] == SETTLE_FRAMES:
        unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(OUT_DIR, f"{name}.png"))
        unreal.log(f"WEATHERCAP {name}: {weather.get_temperature():.1f} °C, lluvia {weather.get_rain_intensity():.2f}, "
                   f"viento {weather.get_wind_kmh():.0f} km/h")
    elif st["frames"] >= SETTLE_FRAMES + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
