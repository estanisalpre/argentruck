"""Capturas del PLAYÓN DE ACOPLADOS (D-068) en L_Proto_Depot, sin jugar (Simulate: no toca la partida).

Vistas: el playón entero, 3/4 de los primeros, un costado (texto), atrás (texto y faros), las ruedas duales
del tándem y el tren delantero con la lanza. A las 12:00, soleado.
Además revisa cada acoplado: que tenga su tren delantero y su material de color en barandas y lona.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_trailer_showroom.py --gui-tick
Salida: Saved/Screenshots/Showroom/*.png y SHOWCAP ... en el log (SHOWCAP_RESULT al final).
"""
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Showroom")
SETTLE_FRAMES = 90
FIRST_X, ROW_Y, SPACING = -930.0, -30.0, 6.0   # igual que setup_trailer_showroom.py (metros)


def view(eye, target):
    """Cámara en eye mirando a target (metros). Ejemplo: view((0, 0, 2), (10, 0, 1))."""
    dx, dy, dz = (target[i] - eye[i] for i in range(3))
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return unreal.Vector(*(v * 100.0 for v in eye)), unreal.Rotator(0.0, pitch, yaw)


x1, x4 = FIRST_X, FIRST_X + 3 * SPACING
VIEWS = {
    "01_playon": view((-875.0, 8.0, 14.0), (-905.0, -34.0, 1.0)),
    "02_tres_cuartos": view((x1 - 9.0, ROW_Y + 8.0, 3.5), (x1 + 2.0, ROW_Y - 4.0, 1.6)),
    "03_costado_texto": view((x1 - 12.0, ROW_Y - 3.5, 2.6), (x1, ROW_Y - 3.5, 2.3)),
    "04_atras": view((x4, ROW_Y - 20.0, 2.6), (x4, ROW_Y - 7.7, 2.0)),
    "05_ruedas": view((x1 - 4.0, ROW_Y - 5.9, 0.9), (x1 - 1.0, ROW_Y - 5.9, 0.55)),
    "06_tren_delantero": view((x1 - 3.5, ROW_Y + 4.5, 1.6), (x1, ROW_Y + 0.5, 0.6)),
}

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
        step(delta)
    except Exception as e:  # noqa: BLE001
        finish(f"SHOWCAP_RESULT ERROR: {e}")


def check(w):
    trailers = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                if a.get_class().get_name() == "BP_AcopladoCerealero_C"]
    for t in sorted(trailers, key=lambda a: a.get_actor_location().x):
        dolly = t.get_dolly()
        mesh = t.get_editor_property("mesh")
        names = [str(n) for n in mesh.get_material_slot_names()]
        colors = {}
        for slot in ("M_Body", "M_Tarp"):
            mat = mesh.get_material(names.index(slot)) if slot in names else None
            if isinstance(mat, unreal.MaterialInstanceDynamic):
                c = mat.get_vector_parameter_value("PaintColor")
                colors[slot] = f"{c.r:.2f}, {c.g:.2f}, {c.b:.2f}"
        ok = dolly is not None and len(colors) == 2
        st["ok"] = st["ok"] and ok
        unreal.log(f"SHOWCAP {t.get_actor_label()}: tren delantero {'sí' if dolly else 'NO'}, barandas ({colors.get('M_Body')}), "
                   f"lona ({colors.get('M_Tarp')}) -> {'bien' if ok else 'MAL'}")
    if len(trailers) != 11:
        st["ok"] = False
    unreal.log(f"SHOWCAP {len(trailers)} acoplados en el playón")


def step(delta):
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
        if st["frames"] < 30:   # que aparezcan los trenes delanteros (BeginPlay) y se asienten
            return
        clock = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                      if a.get_class().get_name() == "DayNightCycle"), None)
        if clock:
            clock.set_time(1, 12.0)
        check(w)
        st["checked"], st["frames"] = True, 0
        return
    names = list(VIEWS)
    if st["k"] >= len(names):
        finish(f"SHOWCAP_RESULT {'OK' if st['ok'] else 'FALLA'}: {len(names)} capturas en {OUT_DIR}")
        return
    name = names[st["k"]]
    editor.set_level_viewport_camera_info(*VIEWS[name])
    st["frames"] += 1
    if st["frames"] == SETTLE_FRAMES:
        unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, f"{name}.png"))
        unreal.log(f"SHOWCAP foto {name}")
    elif st["frames"] >= SETTLE_FRAMES + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
