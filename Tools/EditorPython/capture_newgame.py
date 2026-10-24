"""Prueba de NUEVA PARTIDA con Play real (D-069), con la partida del usuario respaldada (capture_newgame.sh).

Recorre: pantalla inicial -> menú -> "Nueva partida" (formulario) -> se escribe la empresa y se confirma Junín ->
cinemática (texto 10 s) -> se abre L_BuenosAires con la partida nueva -> pantalla de carga -> jugando -> ESC (menú con
la empresa abajo a la derecha). En cada paso: NEWGAMECAP <paso> <pantalla> y una captura en Saved/Screenshots/NewGame/.
Al final revisa: plata = la de DA_NewGame, camión con ~650.000 km y la empresa en el log del guardado.
Pantalla: 0 inicial, 1 menú, 2 carga, 3 jugando, 4 nueva partida, 5 cinemática.
"""
import glob
import os
import shutil

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
COMPANY = "Transportes Prueba"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "NewGame")
SHOT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "step": 0, "wait": 0, "handle": None, "before": set(), "result": ""}


def check_new_game(fe, w):
    """Después de llegar: plata, km del camión. Devuelve el texto del resultado."""
    money = unreal.WalletSubsystem.get(w).get_money()
    km = [t.get_odometer_km() for t in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.TruckVehicle)]
    st["result"] = f"plata {money}, camiones km {['%.1f' % k for k in km]}"
    unreal.log(f"NEWGAMECAP revisión: {st['result']}")
    fe.toggle_menu_from_script()


# (nombre, condición para sacar la foto, acción después de la foto)
STEPS = [
    ("01_menu", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 150, lambda fe, w: fe.open_new_game()),
    ("02_nueva_partida", lambda fe, w: fe.get_state_index() == 4 and st["wait"] > 60,
     lambda fe, w: unreal.log("NEWGAMECAP confirmar: %s" % fe.confirm_new_game(COMPANY, 0))),
    ("03_cinematica", lambda fe, w: fe.get_state_index() == 5 and st["wait"] > 120, None),
    ("04_carga", lambda fe, w: fe.get_state_index() == 2 and st["wait"] > 150, None),
    ("05_jugando", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 120, check_new_game),
    ("06_menu_empresa", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 90, None),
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
            return   # también mientras se abre el mapa nuevo
        # La espera se cuenta desde que se llegó a la pantalla actual (si no, la foto sale en medio del fundido).
        key = fe.get_state_index()
        if key != st.get("state"):
            st["state"] = key
            st["wait"] = 0
        st["wait"] += 1
        if st["frames"] > 30000:
            done("NEWGAMECAP_RESULT ERROR: se pasó el tiempo (paso %s, pantalla %d)" % (STEPS[st["step"]][0], fe.get_state_index()))
            return
        name, ready, after = STEPS[st["step"]]
        if "shot_at" not in st and ready(fe, w):
            st["before"] = shots_now()
            unreal.SystemLibrary.execute_console_command(w, "Shot showui", pc)
            st["shot_at"] = st["frames"]
            unreal.log(f"NEWGAMECAP {name} pantalla {fe.get_state_index()} (cuadro {st['frames']})")
        elif "shot_at" in st and st["frames"] - st["shot_at"] > 25:
            new = sorted(shots_now() - st["before"], key=os.path.getmtime)
            if new:
                shutil.copy(new[-1], os.path.join(OUT_DIR, name + ".png"))
            del st["shot_at"]
            if after:
                after(fe, w)
            st["step"] += 1
            st["wait"] = 0
            if st["step"] >= len(STEPS):
                done(f"NEWGAMECAP_RESULT OK {len(STEPS)} capturas; {st['result']}")
    except Exception as e:  # noqa: BLE001
        done(f"NEWGAMECAP_RESULT ERROR: {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
