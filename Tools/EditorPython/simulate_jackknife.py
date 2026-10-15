"""Prueba automática de la "TIJERA": engancha el semi y retrocede con el volante a fondo.

Espera que: (a) el semi choque contra el camión en vez de atravesarlo, o (b) supere el ángulo
límite (Spec->Coupling.JackknifeAngle) y se desenganche solo ("Tijera" en el log).
Salida: JACK t=... y JACK_RESULT.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_jackknife.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"trailer": None, "truck": None, "t": 0.0, "next": 0.0, "started": False, "done": False, "handle": None, "phase": "settle",
      "max_art": 0.0, "uncoupled_at": None, "art_at_uncouple": None}


def angle_delta(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    if st["done"]:
        return
    if not st["started"]:
        st["started"] = True
        level_editor.editor_play_simulate()
        return
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if world is None:
        return
    # Hay varios semis (uno por contrato): se elige UNO al principio y se sigue siempre ese.
    if st.get("trailer") is None:
        pawns = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn)
        st["truck"] = next((a for a in pawns if a.get_class().get_name() == "BP_TruckMule_C"), None)
        st["trailer"] = next((a for a in pawns if a.get_class().get_name() == "BP_TrailerMule_C"), None)
    truck, trailer = st["truck"], st["trailer"]
    if not truck or not trailer:
        st["done"] = True
        finish("JACK_RESULT ERROR: falta camión o semi")
        return
    move = truck.get_editor_property("vehicle_movement_component")
    st["t"] += delta
    t = st["t"]
    if st["phase"] == "settle" and t >= 1.0:
        fifth = truck.get_editor_property("fifth_wheel").get_world_location()
        kingpin = trailer.get_editor_property("kingpin_point").get_world_location()
        truck.set_actor_location(truck.get_actor_location() + unreal.Vector(kingpin.x - fifth.x + 10.0, kingpin.y - fifth.y, 0.0), False, True)
        move.set_requires_controller_for_inputs(False)
        move.set_parked(False)
        move.set_handbrake_input(False)
        truck.start_engine()
        st["phase"] = "couple"
    elif st["phase"] == "couple" and t >= 1.5:
        truck.couple_trailer(trailer)
        st["phase"] = "reverse"
    elif st["phase"] == "reverse":
        if t >= 3.0:
            if not st.get("reverse_set"):
                move.set_target_gear(-1, True)  # marcha atrás (UNA vez: repetirlo reinicia el cambio)
                st["reverse_set"] = True
            move.set_throttle_input(0.6)
            move.set_steering_input(1.0)    # volante a fondo
        art = abs(angle_delta(truck.get_actor_rotation().yaw, trailer.get_actor_rotation().yaw))
        coupled = truck.get_coupled_trailer() is not None
        if coupled:
            st["max_art"] = max(st["max_art"], art)
        elif st["uncoupled_at"] is None and t > 3.0:
            st["uncoupled_at"], st["art_at_uncouple"] = t, art
    if t >= st["next"]:
        st["next"] += 0.5
        art = angle_delta(truck.get_actor_rotation().yaw, trailer.get_actor_rotation().yaw)
        unreal.log(f"JACK t={t:.1f} vel {move.get_forward_speed() * 0.036:.1f} km/h, articulación {art:.1f}°, "
                   f"enganchado {truck.get_coupled_trailer() is not None}, roll semi {trailer.get_actor_rotation().roll:.1f}")
    if t >= 25.0:
        st["done"] = True
        when = f"se desenganchó a los {st['uncoupled_at']:.1f} s con {st['art_at_uncouple']:.0f}°" if st["uncoupled_at"] else "no se desenganchó"
        finish(f"JACK_RESULT articulación máx enganchado {st['max_art']:.1f}° | {when}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
