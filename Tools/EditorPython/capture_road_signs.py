"""Capturas de los CARTELES DE DESTINOS de muestra (D-069) en L_Proto_Depot, sin jugar (Simulate: no toca la partida).

Una foto de frente de cada cartel (como lo ve el que maneja), una de 3/4 de lejos (desde la ruta) y una del dorso.
Mediodía, soleado. Revisa además que cada cartel tenga su chapa y sus renglones.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_road_signs.py --gui-tick
Salida: Saved/Screenshots/RoadSigns/*.png y SIGNCAP ... en el log (SIGNCAP_RESULT al final).
"""
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "RoadSigns")
SETTLE_FRAMES = 90
SIGNS = {"Cartel_Foto": -965.0, "Cartel_ProximasCiudades": -980.0, "Cartel_Rotonda": -995.0, "Cartel_Cruce": -1010.0}
SIGN_Y = -11.0   # metros (igual que setup_road_signs.py); miran a +Y


def view(eye, target):
    dx, dy, dz = (target[i] - eye[i] for i in range(3))
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return unreal.Vector(*(v * 100.0 for v in eye)), unreal.Rotator(0.0, pitch, yaw)


VIEWS = {f"frente_{name}": view((x, SIGN_Y + 6.5, 2.2), (x, SIGN_Y, 2.2)) for name, x in SIGNS.items()}
VIEWS["desde_la_ruta"] = view((-955.0, 1.5, 2.3), (-990.0, SIGN_Y, 2.0))
VIEWS["dorso"] = view((-962.0, SIGN_Y - 5.0, 1.9), (-965.0, SIGN_Y, 1.9))

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"started": False, "k": 0, "frames": 0, "handle": None, "checked": False, "ok": True}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step()
    except Exception as e:  # noqa: BLE001
        finish(f"SIGNCAP_RESULT ERROR: {e}")


def step():
    if not st["started"]:
        st["started"] = True
        os.makedirs(OUT_DIR, exist_ok=True)
        level_editor.editor_play_simulate()
        return
    w = editor.get_game_world()
    if w is None:
        return
    if not st["checked"]:
        st["frames"] += 1
        if st["frames"] < 20:
            return
        clock = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                      if a.get_class().get_name() == "DayNightCycle"), None)
        if clock:
            clock.set_time(1, 12.0)
        signs = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                 if a.get_class().get_name() == "BP_RoadSign_C"]
        for s in signs:
            rows = s.get_editor_property("rows")
            panel = s.get_editor_property("panel").get_editor_property("static_mesh")
            ok = panel is not None and len(rows) > 0
            st["ok"] = st["ok"] and ok
            text = " / ".join(f"{r.get_editor_property('place')} {r.get_editor_property('distance_km')} "
                              f"{str(r.get_editor_property('arrow')).split('.')[-1]}" for r in rows)
            unreal.log(f"SIGNCAP {s.get_actor_label()}: {panel.get_name() if panel else 'SIN CHAPA'}: {text} -> {'bien' if ok else 'MAL'}")
        if len(signs) != len(SIGNS):
            st["ok"] = False
        st["checked"], st["frames"] = True, 0
        return
    names = list(VIEWS)
    if st["k"] >= len(names):
        finish(f"SIGNCAP_RESULT {'OK' if st['ok'] else 'FALLA'}: {len(names)} capturas en {OUT_DIR}")
        return
    name = names[st["k"]]
    editor.set_level_viewport_camera_info(*VIEWS[name])
    st["frames"] += 1
    if st["frames"] == SETTLE_FRAMES:
        unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, f"{name}.png"))
    elif st["frames"] >= SETTLE_FRAMES + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
