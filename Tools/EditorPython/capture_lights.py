"""Capturas de las LUCES del camión y del semi (sin jugar), con Play real y de noche.
Correr con Tools/Scripts/test_save.sh (respalda la partida real):
  Tools/Scripts/test_save.sh Tools/EditorPython/capture_lights.py LIGHTCAP

Engancha el semi más cercano y saca fotos con el jugador a pie mirando:
  frente con bajas, frente con altas, cola del semi frenando con guiño izquierdo, costado del semi
  (laterales), y desde la cabina con lluvia y el limpiaparabrisas rápido.
Salida: Saved/Screenshots/Lights/*.png y LIGHTCAP en el log.
"""
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Lights")
SETTLE = 90
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"phase": "start", "frames": 0, "k": 0, "handle": None, "ready": False}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step()
    except Exception as e:
        done(f"LIGHTCAP_RESULT ERROR: {e}")


def find(w, name):
    return next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name)


def setup(w):
    """De noche, despejado; engancha el semi más cercano al camión."""
    clock, weather = find(w, "DayNightCycle"), find(w, "WeatherSystem")
    clock.set_time(clock.get_day(), 22.0)
    weather.set_weather(unreal.WeatherKind.SUNNY, True)
    truck = find(w, "BP_TruckMule_C")
    trailers = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn) if a.get_class().get_name() == "BP_TrailerMule_C"]
    trailer = trailers[0]
    fifth = truck.get_editor_property("fifth_wheel").get_world_location()
    kingpin = trailer.get_editor_property("kingpin_point").get_world_location()
    # El camión va al semi (no al revés): queda donde está el semi, alineado.
    truck.set_actor_location_and_rotation(truck.get_actor_location() + unreal.Vector(kingpin.x - fifth.x + 10.0, kingpin.y - fifth.y, 0.0),
                                          truck.get_actor_rotation(), False, True)
    st["coupled"] = truck.couple_trailer(trailer)
    st["truck"], st["trailer"] = truck, trailer


def look(pc, pawn, location, yaw, pitch=-2.0):
    pawn.set_actor_location(location, False, True)
    pc.set_control_rotation(unreal.Rotator(0.0, pitch, yaw))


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
    if not st["ready"]:
        if st["frames"] < 60:
            return
        setup(w)
        st["ready"], st["frames"] = True, 0
        return
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    truck, trailer = st["truck"], st["trailer"]
    lights = truck.get_editor_property("lights")
    tloc, trot = truck.get_actor_location(), truck.get_actor_rotation()
    fwd = unreal.MathLibrary.get_forward_vector(trot)
    right = unreal.MathLibrary.get_right_vector(trot)
    shots = ["frente_bajas", "frente_altas", "cola_freno_guino", "costado_semi", "cabina_lluvia_limpia",
             "cabina_tapado_bajas", "cabina_noche_altas"]
    if st["k"] >= len(shots):
        done(f"LIGHTCAP_RESULT {len(shots)} capturas en {OUT_DIR}, enganchó {st['coupled']}")
        return
    name = shots[st["k"]]
    pawn = pc.get_controlled_pawn()
    move = truck.get_editor_property("vehicle_movement_component")
    if st["frames"] == 1:
        if name == "frente_bajas":
            lights.set_headlight_mode(unreal.HeadlightMode.LOW)
        elif name == "frente_altas":
            lights.set_headlight_mode(unreal.HeadlightMode.HIGH)
        elif name == "cola_freno_guino":
            lights.set_headlight_mode(unreal.HeadlightMode.LOW)
            move.set_brake_input(1.0)
        elif name == "costado_semi":
            move.set_brake_input(0.0)
        elif name == "cabina_lluvia_limpia":
            find(w, "WeatherSystem").set_weather(unreal.WeatherKind.RAIN, True)
            find(w, "DayNightCycle").set_time(1, 14.0)
            pc.enter_vehicle(truck)
            for _ in range(3):
                lights.cycle_wipers()          # apagado -> intermitente -> lento -> rápido
        elif name == "cabina_tapado_bajas":    # como la captura del usuario: tapado de día, bajas
            find(w, "WeatherSystem").set_weather(unreal.WeatherKind.OVERCAST, True)
            find(w, "DayNightCycle").set_time(1, 15.0)
            lights.set_headlight_mode(unreal.HeadlightMode.LOW)
            lights.cycle_wipers()              # rápido -> apagado
        elif name == "cabina_noche_altas":
            find(w, "WeatherSystem").set_weather(unreal.WeatherKind.SUNNY, True)
            find(w, "DayNightCycle").set_time(1, 22.0)
            lights.set_headlight_mode(unreal.HeadlightMode.HIGH)
    if not name.startswith("cabina") and pawn is not None and pawn.get_class().get_name() != "BP_TruckMule_C":
        if name.startswith("frente"):
            look(pc, pawn, tloc + fwd * 1500.0 + right * 250.0 + unreal.Vector(0, 0, 100), trot.yaw + 170.0)
        elif name == "cola_freno_guino":
            rear = trailer.get_actor_location() - fwd * 2600.0 - right * 200.0 + unreal.Vector(0, 0, 100)
            look(pc, pawn, rear, trot.yaw + 5.0)
        elif name == "costado_semi":
            side = trailer.get_actor_location() - fwd * 600.0 - right * 1600.0 + unreal.Vector(0, 0, 100)
            look(pc, pawn, side, trot.yaw + 90.0)
    if name == "cola_freno_guino" and st["frames"] == SETTLE - 3:
        lights.toggle_indicator(unreal.IndicatorState.LEFT)   # primer destello, ya
    if st["frames"] == SETTLE:
        unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(OUT_DIR, f"{name}.png"))
        unreal.log(f"LIGHTCAP {name}: luces {lights.get_headlight_mode()}, altas {lights.is_high_beam_on()}, "
                   f"guiño {lights.get_indicator()} prendido {lights.is_blink_on()}, limpia {lights.get_wiper_mode()}")
    elif st["frames"] >= SETTLE + 15:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
