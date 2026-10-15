"""Capturas del ciclo día/noche (sin jugar), para revisar el cielo y la luz a distintas horas.

En Simulate in Editor pone el reloj (ADayNightCycle) en cada hora de HOURS, espera a que la
cámara se adapte y saca una foto con la misma vista (playa del depósito mirando al horizonte).
Salida: Saved/Screenshots/DayNight/hora_HHMM.png y DAYCAP ... en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_day_night.py --gui-tick
"""
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
HOURS = [5.5, 6.5, 9.0, 13.0, 18.5, 19.5, 20.5, 23.0]
SETTLE_FRAMES = 150   # cuadros para que la exposición se adapte
# Dos vistas desde la playa, apenas hacia arriba: hacia el este (sale el sol) y el oeste (se pone).
CAM_LOCATION = unreal.Vector(-4500.0, 1500.0, 500.0)
VIEWS = {"este": unreal.Rotator(0.0, 3.0, 0.0), "oeste": unreal.Rotator(0.0, 3.0, 180.0)}   # (roll, pitch, yaw)
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "DayNight")

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"started": False, "shots": [], "k": 0, "frames": 0, "handle": None}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step(delta)
    except Exception as e:
        finish(f"DAYCAP_RESULT ERROR: {e}")


def step(delta):
    if not st["started"]:
        st["started"] = True
        os.makedirs(OUT_DIR, exist_ok=True)
        st["shots"] = [(h, v) for h in HOURS for v in VIEWS]
        level_editor.editor_play_simulate()
        return
    w = editor.get_game_world()
    if w is None:
        return
    clock = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                  if a.get_class().get_name() == "DayNightCycle"), None)
    if clock is None:
        finish("DAYCAP_RESULT ERROR: no hay DayNightCycle en el mapa")
        return
    if st["k"] >= len(st["shots"]):
        finish(f"DAYCAP_RESULT {len(st['shots'])} capturas en {OUT_DIR}")
        return
    hour, view = st["shots"][st["k"]]
    editor.set_level_viewport_camera_info(CAM_LOCATION, VIEWS[view])
    clock.set_time(1, hour)  # quieto en esa hora mientras se adapta la cámara
    st["frames"] += 1
    if st["frames"] == SETTLE_FRAMES:
        name = os.path.join(OUT_DIR, f"hora_{int(hour):02d}{int(round((hour % 1) * 60)):02d}_{view}.png")
        unreal.AutomationLibrary.take_high_res_screenshot(960, 540, name)
        unreal.log(f"DAYCAP {hour:05.2f} h {view} -> {os.path.basename(name)} ({clock.get_phase()})")
    elif st["frames"] >= SETTLE_FRAMES + 20:   # la foto se saca unos cuadros después
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
