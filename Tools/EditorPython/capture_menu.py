"""Capturas del MENÚ con Play real (D-064), con la partida del usuario (la respalda capture_menu.sh).

Recorre: pantalla inicial -> menú (camión de fondo) -> una sección abierta -> "Ir a pasear" -> pantalla de carga
-> manejando (HUD) -> ESC -> menú (en pausa) -> "Ir a pasear" (sin carga). En cada paso: MENUCAP <paso> <pantalla>
y una captura con la interfaz ("Shot showui") en Saved/Screenshots/Menu/<paso>.png.
Pantalla: 0 inicial, 1 menú, 2 carga, 3 jugando.
"""
import glob
import os
import shutil

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Menu")
SHOT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "step": 0, "wait": 0, "handle": None, "before": set(), "log": []}

# (nombre, condición para sacar la foto, acción después de la foto)
STEPS = [
    ("01_inicio", lambda fe, w: fe.get_state_index() == 0 and st["wait"] > 90, None),
    ("02_menu", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 200, lambda fe: fe.open_section(6)),
    ("03_seccion", lambda fe, w: st["wait"] > 40, lambda fe: (fe.open_section(-1), fe.go_driving())),
    ("04_carga", lambda fe, w: fe.get_state_index() == 2 and st["wait"] > 150, None),
    ("05_manejando", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 120, lambda fe: fe.toggle_menu_from_script()),
    ("06_pausa", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 90, lambda fe: fe.go_driving()),
    ("07_vuelta", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 60, None),
]


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def shots_now():
    return set(glob.glob(os.path.join(SHOT_DIR, "**", "ScreenShot*.png"), recursive=True))


def tick(delta):
    try:
        if not st["started"]:
            st["started"] = True
            os.makedirs(OUT_DIR, exist_ok=True)
            unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 1")
            level_editor.editor_request_begin_play()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        st["frames"] += 1
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        fe = pc.get_editor_property("front_end") if pc else None
        if fe is None:
            if st["frames"] > 600:
                done("MENUCAP_RESULT ERROR: no hay menú en el controlador")
            return
        # La espera se cuenta desde que se llegó a la pantalla actual (si no, la foto sale en medio del fundido).
        if fe.get_state_index() != st.get("state"):
            st["state"] = fe.get_state_index()
            st["wait"] = 0
        st["wait"] += 1
        if st["frames"] > 20000:
            done("MENUCAP_RESULT ERROR: se pasó el tiempo (pantalla %d)" % fe.get_state_index())
            return
        name, ready, after = STEPS[st["step"]]
        if "shot_at" not in st and ready(fe, w):
            st["before"] = shots_now()
            unreal.SystemLibrary.execute_console_command(w, "Shot showui", pc)
            st["shot_at"] = st["frames"]
            unreal.log(f"MENUCAP {name} pantalla {fe.get_state_index()} (cuadro {st['frames']})")
        elif "shot_at" in st and st["frames"] - st["shot_at"] > 25:
            new = sorted(shots_now() - st["before"], key=os.path.getmtime)
            if new:
                shutil.copy(new[-1], os.path.join(OUT_DIR, name + ".png"))
            del st["shot_at"]
            if after:
                after(fe)
            st["step"] += 1
            st["wait"] = 0
            if st["step"] >= len(STEPS):
                done(f"MENUCAP_RESULT {len(STEPS)} capturas en {OUT_DIR}")
    except Exception as e:  # noqa: BLE001
        done(f"MENUCAP_RESULT ERROR: {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
