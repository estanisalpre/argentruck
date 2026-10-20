"""Capturas del 1114 con su acoplado (D-057) en L_Proto_Depot, para revisar cómo se ven sin jugar.

Simulate a las 12 h; la cámara se ubica relativa al camión (cm, ejes del camión: X adelante, Y
derecha). Vistas: tres cuartos de frente, costado, atrás con el acoplado, la lanza de cerca, y la
cabina por dentro desde el asiento del chofer.
Salida: Saved/Screenshots/T1114/*.png y CAP1114 ... en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_1114.py --gui-tick
"""
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "T1114")
SETTLE_FRAMES = 90
# nombre: (cámara, punto al que mira), relativos al camión.
VIEWS = {
    "01_frente": ((900, -700, 300), (100, 0, 150)),
    "02_costado": ((-500, -1700, 250), (-500, 0, 150)),
    "03_atras": ((-2000, 900, 450), (-700, 0, 150)),
    "04_lanza": ((-450, -380, 160), (-420, 0, 70)),
    "05_cabina": ((195, -53, 222), (400, -20, 170)),
    "06_cabina_tablero": ((200, -53, 222), (262, -40, 165)),
}
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"started": False, "k": 0, "frames": 0, "handle": None, "t": 0.0}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step(delta)
    except Exception as e:  # noqa: BLE001
        finish(f"CAP1114_RESULT ERROR: {e}")


def step(delta):
    if not st["started"]:
        st["started"] = True
        os.makedirs(OUT_DIR, exist_ok=True)
        level_editor.editor_play_simulate()
        return
    w = editor.get_game_world()
    if w is None:
        return
    st["t"] += delta
    if st["t"] < 2.0:
        return
    actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
    truck = next((a for a in actors if a.get_class().get_name() == "BP_Truck1114_C"), None)
    clock = next((a for a in actors if a.get_class().get_name() == "DayNightCycle"), None)
    if truck is None:
        finish("CAP1114_RESULT ERROR: no hay BP_Truck1114")
        return
    if clock:
        clock.set_time(1, 12.0)
    names = list(VIEWS)
    if st["k"] >= len(names):
        finish(f"CAP1114_RESULT {len(names)} capturas en {OUT_DIR}")
        return
    name = names[st["k"]]
    cam, target = VIEWS[name]
    xf = truck.get_actor_transform()
    loc = xf.transform_location(unreal.Vector(*cam))
    aim = xf.transform_location(unreal.Vector(*target))
    editor.set_level_viewport_camera_info(loc, unreal.MathLibrary.find_look_at_rotation(loc, aim))
    st["frames"] += 1
    if st["frames"] == SETTLE_FRAMES:
        unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, name + ".png"))
        unreal.log(f"CAP1114 {name}")
    elif st["frames"] >= SETTLE_FRAMES + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
