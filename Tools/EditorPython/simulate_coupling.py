"""Prueba automática del ENGANCHE camión + semirremolque (sin jugar).

Secuencia (Simulate in Editor; pedales directo a Chaos, caja automática solo para la prueba):
  0-1 s    se asientan; mide altura de quinta rueda y perno rey (el perno debe quedar arriba)
  1 s      acerca el camión: quinta rueda 15 cm delante del perno rey, y engancha (J)
  2-8 s    arranca y acelera                    -> el semi sigue; el perno rey no se separa
  8-12 s   dobla a la izquierda                 -> ángulo entre camión y semi
  12-15 s  frena a fondo                        -> sin "tijera" ni vuelco
  15-16 s  desengancha (detenido)
  16-19 s  avanza                               -> el semi queda atrás, en sus patas

Salida: COUPLE t=... y COUPLE_RESULT con los números.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_coupling.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"t": 0.0, "next": 0.0, "started": False, "done": False, "handle": None, "phase": "settle",
      "heights": None, "coupled": False, "max_gap": 0.0, "max_articulation": 0.0, "max_trailer_roll": 0.0,
      "max_speed": 0.0, "uncoupled": False, "gap_after": 0.0, "pitch_samples": []}


def find(world):
    """El camión y, de los semis, el MÁS PESADO (el peor caso: hoy, Cemento con 26 t de carga)."""
    truck, trailer = None, None
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn):
        name = actor.get_class().get_name()
        if name == "BP_TruckMule_C":
            truck = actor
        elif name == "BP_TrailerMule_C":
            if trailer is None or actor.get_editor_property("mesh").get_mass() > trailer.get_editor_property("mesh").get_mass():
                trailer = actor
    return truck, trailer


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def angle_delta(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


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
    truck, trailer = find(world)
    if truck is None or trailer is None:
        st["done"] = True
        finish("COUPLE_RESULT ERROR: falta el camión o el semi en el mapa")
        return
    move = truck.get_editor_property("vehicle_movement_component")
    fifth = truck.get_editor_property("fifth_wheel").get_world_location()
    kingpin = trailer.get_editor_property("kingpin_point").get_world_location()
    st["t"] += delta
    t = st["t"]

    if st["phase"] == "settle" and t >= 1.0:
        st["heights"] = (fifth.z, kingpin.z)
        # Acercar el camión: quinta rueda 15 cm delante del perno rey (en planta).
        offset = unreal.Vector(kingpin.x - fifth.x + 15.0, kingpin.y - fifth.y, 0.0)
        truck.set_actor_location(truck.get_actor_location() + offset, False, True)
        move.set_requires_controller_for_inputs(False)
        move.set_use_automatic_gears(True)
        move.set_parked(False)
        move.set_handbrake_input(False)
        truck.start_engine()
        st["phase"] = "couple"
    elif st["phase"] == "couple" and t >= 1.5:
        st["coupled"] = truck.couple_trailer(trailer)
        st["phase"] = "drive"
    elif st["phase"] == "drive":
        throttle, steer, brake = 0.0, 0.0, 0.0
        if 2.5 <= t < 8.0:
            throttle = 0.7
        elif 8.0 <= t < 12.0:
            throttle, steer = 0.4, -0.7
        elif 12.0 <= t < 15.0:
            brake = 1.0
        move.set_throttle_input(throttle)
        move.set_steering_input(steer)
        move.set_brake_input(brake)
        tmove = trailer.get_editor_property("vehicle_movement_component")
        tmove.set_brake_input(brake)  # sin conductor, el camión no se lo pasa (lo hace con conductor)
        if t >= 3.0:  # tras asentarse el enganche
            st["max_gap"] = max(st["max_gap"], (kingpin - fifth).length())
        if (6.0 <= t < 6.0 + delta * 1.5) or (15.0 <= t < 15.0 + delta * 1.5):  # andando y en reposo, enganchado
            tmesh = trailer.get_editor_property("mesh")
            unreal.log(f"COUPLE_HEIGHTS perno rey z {kingpin.z:.1f}, quinta rueda z {fifth.z:.1f}, "
                       f"rueda delantera del tridem (wheel_1l) z {tmesh.get_socket_location('wheel_1l').z:.1f}, "
                       f"trasera (wheel_3l) z {tmesh.get_socket_location('wheel_3l').z:.1f} "
                       f"(radio 52,2), origen semi z {trailer.get_actor_location().z:.1f}, pitch semi {trailer.get_actor_rotation().pitch:.2f}, "
                       f"pitch camión {truck.get_actor_rotation().pitch:.2f}")
        if 5.0 <= t < 5.0 + delta * 1.5:  # diagnóstico: estado de las ruedas del semi y del camión
            for who, m in (("semi", tmove), ("camión", move)):
                for i in range(m.get_num_wheels()):
                    w = m.get_wheel_state(i)
                    unreal.log(f"COUPLE_WHEEL {who} {i}: {w.export_text()}")
            unreal.log(f"COUPLE_WHEEL semi: freno de mano {tmove.get_handbrake_input()} freno {tmove.get_brake_input()}, "
                       f"camión freno {move.get_brake_input()} acel {move.get_throttle_input()} mano {move.get_handbrake_input()}")
        if 4.0 <= t < 8.0:  # andando derecho: inclinación del semi respecto del camión (+ = nariz arriba)
            st["pitch_samples"].append(trailer.get_actor_rotation().pitch - truck.get_actor_rotation().pitch)
        art = abs(angle_delta(truck.get_actor_rotation().yaw, trailer.get_actor_rotation().yaw))
        st["max_articulation"] = max(st["max_articulation"], art)
        st["max_trailer_roll"] = max(st["max_trailer_roll"], abs(trailer.get_actor_rotation().roll))
        st["max_speed"] = max(st["max_speed"], move.get_forward_speed() * 0.036)
        if t >= 15.5:
            st["uncoupled"] = truck.uncouple_trailer()
            st["phase"] = "leave"
    elif st["phase"] == "leave":
        move.set_brake_input(0.0)
        move.set_throttle_input(0.6 if t < 19.0 else 0.0)
        st["gap_after"] = (kingpin - fifth).length()

    if t >= st["next"]:
        st["next"] += 0.5
        art = angle_delta(truck.get_actor_rotation().yaw, trailer.get_actor_rotation().yaw)
        unreal.log(f"COUPLE t={t:.1f} fase {st['phase']} vel {move.get_forward_speed() * 0.036:.1f} km/h, "
                   f"distancia perno-quinta {(kingpin - fifth).length():.1f} cm, articulación {art:.1f}°, "
                   f"semi z {trailer.get_actor_location().z:.1f} roll {trailer.get_actor_rotation().roll:.2f}, "
                   f"brazo cámara {truck.get_editor_property('exterior_spring_arm').get_editor_property('target_arm_length'):.0f} cm, "
                   f"rpm {move.get_engine_rotation_speed():.0f} marcha {move.get_current_gear()}, "
                   f"masa semi {trailer.get_editor_property('mesh').get_mass():.0f} kg")
    if t >= 19.5:
        st["done"] = True
        h = st["heights"]
        finish(f"COUPLE_RESULT alturas en reposo: quinta rueda {h[0]:.1f} cm, perno rey {h[1]:.1f} cm "
               f"(perno {h[1] - h[0]:+.1f}) | enganchó {st['coupled']} | separación máx. perno-quinta {st['max_gap']:.1f} cm | "
               f"vel máx {st['max_speed']:.1f} km/h | articulación máx {st['max_articulation']:.1f}° | "
               f"roll máx semi {st['max_trailer_roll']:.2f}° | desenganchó {st['uncoupled']} | "
               f"distancia al final {st['gap_after']:.0f} cm | cabeceo semi enganchado "
               f"{(sum(st['pitch_samples']) / max(len(st['pitch_samples']), 1)):+.2f}° (+ = nariz arriba)")


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("COUPLE_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
