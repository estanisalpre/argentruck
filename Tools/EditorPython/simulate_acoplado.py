"""Prueba automática del 1114 con ACOPLADO (D-057), sin jugar (Simulate in Editor en L_Proto_Depot).

Secuencia (pedales directo a Chaos, caja automática solo para la prueba):
  0-1,5 s   el camión arranca enganchado a su acoplado propio (StartingTrailer) y se asienta
  1,5-10 s  acelera derecho                     -> la lanza no se separa del perno
  10-17 s   dobla a la izquierda                -> el tren delantero gira con la lanza, la caja lo sigue
  17-20 s   frena a fondo                       -> sin "tijera" ni vuelco
  20 s      desengancha (detenido) y avanza     -> el acoplado queda parado en sus 3 ejes
  24 s      CARGADO: va adelante del acoplado más pesado del tablero (18 t), lo engancha y repite
            acelerar y doblar                   -> el 130 CV lo arrastra, nada se dispara
Mide: separación perno-ojo (en planta y en altura), ángulo camión-lanza y lanza-caja, inclinación
de la caja, ángulo de la lanza (animación), velocidades.

Salida: ACOPLADO t=... y ACOPLADO_RESULT con los números (OK o PROBLEMA).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_acoplado.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"t": 0.0, "next": 0.0, "started": False, "done": False, "handle": None, "phase": "settle", "loaded": None,
      "coupled_start": False, "max_gap_xy": 0.0, "max_gap_z": 0.0, "max_art": 0.0, "max_turntable": 0.0, "max_roll": 0.0,
      "max_speed": 0.0, "max_speed_loaded": 0.0, "max_gap_loaded": 0.0, "max_turntable_loaded": 0.0, "uncoupled": False,
      "left_behind": 0.0, "drawbar_pitch": [], "body_z_rest": None, "nan": False, "trailer": None}


def angle_delta(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def pawns(world, cls):
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn) if a.get_class().get_name() == cls]


def drive(move, trailer, throttle=0.0, steer=0.0, brake=0.0):
    move.set_throttle_input(throttle)
    move.set_steering_input(steer)
    move.set_brake_input(brake)
    if trailer:   # sin conductor el camión no se lo pasa (con conductor sí)
        trailer.set_brakes(brake, False)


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
    trucks = pawns(world, "BP_Truck1114_C")
    if not trucks:
        st["done"] = True
        finish("ACOPLADO_RESULT ERROR: no hay BP_Truck1114 en el mapa (correr replace_truck_1114.py)")
        return
    truck = trucks[0]
    move = truck.get_editor_property("vehicle_movement_component")
    st["t"] += delta
    t = st["t"]
    trailer = truck.get_coupled_trailer() or st["trailer"]
    if trailer is None and t > 1.0 and st["phase"] == "settle":
        st["done"] = True
        finish("ACOPLADO_RESULT ERROR: el camión no arrancó enganchado a su acoplado")
        return
    if trailer is None:
        return
    st["trailer"] = trailer
    dolly = trailer.get_dolly()
    hitch = truck.get_editor_property("fifth_wheel").get_world_location()
    eye = trailer.get_coupling_point().get_world_location()
    gap_xy = ((hitch.x - eye.x) ** 2 + (hitch.y - eye.y) ** 2) ** 0.5
    gap_z = hitch.z - eye.z
    art = abs(angle_delta(truck.get_actor_rotation().yaw, trailer.get_coupling_yaw()))
    turntable = abs(angle_delta(trailer.get_coupling_yaw(), trailer.get_actor_rotation().yaw))
    if any(v != v for v in (eye.x, eye.y, eye.z)):
        st["nan"] = True

    if st["phase"] == "settle":
        if t >= 1.0:
            st["coupled_start"] = truck.get_coupled_trailer() is not None
            st["body_z_rest"] = trailer.get_actor_location().z
            move.set_requires_controller_for_inputs(False)
            move.set_use_automatic_gears(True)
            move.set_parked(False)
            move.set_handbrake_input(False)
            truck.start_engine()
            st["phase"] = "drive"
    elif st["phase"] == "drive":
        if t < 10.0:
            drive(move, trailer, throttle=0.9)
        elif t < 17.0:
            drive(move, trailer, throttle=0.5, steer=-0.7)
        elif t < 20.0:
            drive(move, trailer, brake=1.0)
        else:
            st["uncoupled"] = truck.uncouple_trailer()
            st["own_loc"] = trailer.get_actor_location()
            st["trailer"] = trailer
            st["phase"] = "leave"
        if t >= 2.5:
            st["max_gap_xy"] = max(st["max_gap_xy"], gap_xy)
            st["max_gap_z"] = max(st["max_gap_z"], abs(gap_z))
        st["max_art"] = max(st["max_art"], art)
        st["max_turntable"] = max(st["max_turntable"], turntable)
        st["max_roll"] = max(st["max_roll"], abs(trailer.get_actor_rotation().roll))
        st["max_speed"] = max(st["max_speed"], move.get_forward_speed() * 0.036)
        if dolly:
            st["drawbar_pitch"].append(dolly.get_drawbar_pitch())
    elif st["phase"] == "leave":
        drive(move, None, throttle=0.6 if t < 23.0 else 0.0, brake=0.0 if t < 23.0 else 1.0)
        st["left_behind"] = (st["trailer"].get_actor_location() - st["own_loc"]).length()
        if t >= 24.0:
            # El acoplado del trabajo más pesado (el tablero lo cargó).
            heavy = None
            for a in pawns(world, "BP_Acoplado_C"):
                if a != st["trailer"] and (heavy is None or a.get_editor_property("mesh").get_mass() > heavy.get_editor_property("mesh").get_mass()):
                    heavy = a
            if heavy is None:
                st["phase"] = "end"
                return
            # El camión va adelante del acoplado cargado (en su lugar del tablero), alineado y con el
            # perno justo en el ojo de la lanza. (Traer el acoplado hasta el camión lo encimaba con
            # el acoplado propio que acababa de dejar.)
            truck.set_actor_rotation(unreal.Rotator(0.0, 0.0, heavy.get_coupling_yaw()), True)
            hitch_now = truck.get_editor_property("fifth_wheel").get_world_location()
            eye_now = heavy.get_coupling_point().get_world_location()
            truck.set_actor_location(truck.get_actor_location() + (eye_now - hitch_now) + unreal.Vector(0, 0, 5.0), False, True)
            st["loaded"] = truck.couple_trailer(heavy)
            st["trailer"] = heavy
            st["loaded_mass"] = heavy.get_editor_property("mesh").get_mass()
            st["phase"] = "loaded"
    elif st["phase"] == "loaded":
        if t < 34.0:
            drive(move, trailer, throttle=1.0)
        elif t < 42.0:
            drive(move, trailer, throttle=0.6, steer=0.7)
        else:
            drive(move, trailer, brake=1.0)
        if t >= 25.5:
            st["max_gap_loaded"] = max(st["max_gap_loaded"], gap_xy)
        st["max_turntable_loaded"] = max(st["max_turntable_loaded"], turntable)
        st["max_speed_loaded"] = max(st["max_speed_loaded"], move.get_forward_speed() * 0.036)
        st["max_roll"] = max(st["max_roll"], abs(trailer.get_actor_rotation().roll))
        if t >= 45.0:
            st["phase"] = "end"

    if t >= st["next"]:
        st["next"] += 1.0
        unreal.log(f"ACOPLADO t={t:.1f} {st['phase']} vel {move.get_forward_speed() * 0.036:.1f} km/h marcha {move.get_current_gear()} "
                   f"rpm {move.get_engine_rotation_speed():.0f} | perno-ojo {gap_xy:.1f} cm (alto {gap_z:+.1f}) | camión-lanza "
                   f"{art:.1f}° lanza-caja {turntable:.1f}° | lanza {dolly.get_drawbar_pitch() if dolly else 0:.1f}° | "
                   f"caja z {trailer.get_actor_location().z:.0f} roll {trailer.get_actor_rotation().roll:.1f} "
                   f"pitch {trailer.get_actor_rotation().pitch:.1f} | masa {trailer.get_editor_property('mesh').get_mass():.0f} kg")
    if st["phase"] == "end" or t > 50.0:
        st["done"] = True
        ok = (st["coupled_start"] and st["max_gap_xy"] < 15.0 and st["max_turntable"] > 3.0 and st["max_roll"] < 8.0
              and st["uncoupled"] and st["left_behind"] < 50.0 and not st["nan"] and st["max_speed"] > 20.0
              and (st["loaded"] is None or (st["loaded"] and st["max_gap_loaded"] < 20.0 and st["max_speed_loaded"] > 8.0)))
        pitch = st["drawbar_pitch"]
        finish(f"ACOPLADO_RESULT {'OK' if ok else 'PROBLEMA'} | enganchado al empezar {st['coupled_start']} | "
               f"separación máx perno-ojo {st['max_gap_xy']:.1f} cm (alto {st['max_gap_z']:.1f}) | vel máx {st['max_speed']:.1f} km/h | "
               f"camión-lanza máx {st['max_art']:.1f}° | lanza-caja máx {st['max_turntable']:.1f}° | roll máx {st['max_roll']:.1f}° | "
               f"lanza {min(pitch) if pitch else 0:.1f}..{max(pitch) if pitch else 0:.1f}° | desenganchó {st['uncoupled']} "
               f"(se movió {st['left_behind']:.0f} cm suelto) | CARGADO: enganchó {st['loaded']} "
               f"masa {st.get('loaded_mass', 0):.0f} kg, vel máx {st['max_speed_loaded']:.1f} km/h, "
               f"separación máx {st['max_gap_loaded']:.1f} cm, lanza-caja máx {st['max_turntable_loaded']:.1f}° | NaN {st['nan']}")


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("ACOPLADO_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
