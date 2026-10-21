"""Capturas de la LINTERNA (E) sin jugar, con Play real. Correr con:
  Tools/Scripts/test_save.sh Tools/EditorPython/capture_flashlight.py FLASHCAP
De noche: apagada y prendida mirando el depósito; de día: prendida (tenue); al subir al camión
tiene que apagarse sola. Salida: Saved/Screenshots/WindowsEditor/ y FLASHCAP en el log.
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
SETTLE = 90
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "handle": None, "ready": False, "checks": []}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def find(w, name):
    return next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name)


def tick(delta):
    try:
        step()
    except Exception as e:
        done(f"FLASHCAP_RESULT ERROR: {e}")


def step():
    if not st["started"]:
        st["started"] = True
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    if not st["ready"]:
        if st["frames"] < 60:
            return
        find(w, "WeatherSystem").set_weather(unreal.WeatherKind.SUNNY, True)
        st["driver"] = pc.get_controlled_pawn()
        st["ready"], st["frames"] = True, 0
        return
    driver = st["driver"]
    shots = ["noche_apagada", "noche_prendida", "dia_prendida", "subir_camion"]
    if st["k"] >= len(shots):
        ok = all(st["checks"])
        done(f"FLASHCAP_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if ok else 'FALLA'}")
        return
    name = shots[st["k"]]
    clock = find(w, "DayNightCycle")
    if st["frames"] == 1:
        pc.set_control_rotation(unreal.Rotator(0.0, -12.0, driver.get_actor_rotation().yaw))
        if name == "noche_apagada":
            clock.set_time(clock.get_day(), 22.0)
            driver.set_flashlight_on(False)
        elif name == "noche_prendida":
            driver.set_flashlight_on(True)
        elif name == "dia_prendida":
            clock.set_time(clock.get_day(), 13.0)
        elif name == "subir_camion":
            clock.set_time(clock.get_day(), 22.0)
            driver.set_flashlight_on(True)
            pc.enter_vehicle(find(w, "BP_TruckMule_C"))
    if st["frames"] == SETTLE:
        light = driver.get_editor_property("flashlight")
        on = driver.is_flashlight_on()
        expected = name in ("noche_prendida", "dia_prendida")
        ok = on == expected and light.is_visible() == expected
        st["checks"].append(ok)
        unreal.log(f"FLASHCAP {name}: prendida {on}, visible {light.is_visible()}, intensidad {light.intensity:.0f} cd -> {'bien' if ok else 'MAL'}")
        unreal.SystemLibrary.execute_console_command(w, "shot showui")
    elif st["frames"] >= SETTLE + 15:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
