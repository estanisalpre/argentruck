"""Prueba automática de MANEJO del camión (sin jugar): acelera, frena y dobla solo, y mide.

Secuencia (Simulate in Editor, sin conductor; los pedales se mandan directo a Chaos; para la
prueba se usa caja automática aunque el Spec diga secuencial):
  0-2 s    arranca el motor (E) y se asienta
  2-7 s    acelerador a fondo         -> velocidad, cabina hacia atrás (pitch > 0)
  7-10 s   freno a fondo              -> cabina y chasis hacia adelante (pitch < 0)
  10-15 s  acelerador 60 % + doblar a la izquierda -> cabina y chasis hacia afuera (roll)
  15-19 s  dirección suelta, acelerador 30 % -> cuánto tarda el chasis en volver (retorno)

Mide también que la ANIMACIÓN funcione: giro de wheel_rl (rueda que rueda) y dirección de
wheel_fl (rueda que dobla), leyendo la rotación de sus huesos.

Salida: DRIVE t=... (cada 0,5 s) y DRIVE_RESULT con los máximos.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_truck_drive.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"t": 0.0, "next": 0.0, "started": False, "done": False, "handle": None, "prepared": False,
      "max_speed": 0.0, "pitch_accel": 0.0, "pitch_brake": 0.0, "roll_turn": 0.0,
      "spin_seen": set(), "steer_max": 0.0, "chassis_pitch_brake": 0.0, "chassis_roll_turn": 0.0,
      "roll_at_release": None, "return_time": None}


def find_truck(world):
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn):
        if actor.get_class().get_name() == "BP_TruckMule_C":
            return actor
    return None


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
    truck = find_truck(world)
    if truck is None:
        st["done"] = True
        finish("DRIVE_RESULT ERROR: no hay BP_TruckMule")
        return
    move = truck.get_editor_property("vehicle_movement_component")
    mesh = truck.get_editor_property("mesh")
    if not st["prepared"]:
        st["prepared"] = True
        move.set_requires_controller_for_inputs(False)  # solo para la prueba
        move.set_use_automatic_gears(True)               # solo para la prueba
        move.set_parked(False)
        move.set_handbrake_input(False)
        truck.start_engine()

    st["t"] += delta
    t = st["t"]
    throttle, brake, steer = 0.0, 0.0, 0.0
    if 2.0 <= t < 7.0:
        throttle = 1.0
    elif 7.0 <= t < 10.0:
        brake = 1.0
    elif 10.0 <= t < 15.0:
        throttle, steer = 0.6, -1.0
    elif 15.0 <= t < 19.0:
        throttle = 0.3
    move.set_throttle_input(throttle)
    move.set_brake_input(brake)
    move.set_steering_input(steer)

    speed = move.get_forward_speed() * 0.036
    cab = truck.get_cab_rotation()
    st["max_speed"] = max(st["max_speed"], speed)
    body = truck.get_actor_rotation()
    if 2.0 <= t < 7.0:
        st["pitch_accel"] = max(st["pitch_accel"], cab.pitch)
    elif 7.0 <= t < 10.0:
        st["pitch_brake"] = min(st["pitch_brake"], cab.pitch)
        st["chassis_pitch_brake"] = min(st["chassis_pitch_brake"], body.pitch)
    elif 10.0 <= t < 15.0:
        st["roll_turn"] = max(st["roll_turn"], abs(cab.roll))
        st["chassis_roll_turn"] = max(st["chassis_roll_turn"], abs(body.roll))
    elif t >= 15.0:
        # Retorno: tiempo hasta que la inclinación del chasis baja a la cuarta parte.
        if st["roll_at_release"] is None:
            st["roll_at_release"] = abs(body.roll)
        elif st["return_time"] is None and abs(body.roll) <= st["roll_at_release"] * 0.25:
            st["return_time"] = t - 15.0
        # Dirección visible: yaw de wheel_fl relativo al camión.
        steer_yaw = mesh.get_socket_rotation("wheel_fl").yaw - truck.get_actor_rotation().yaw
        steer_yaw = (steer_yaw + 180.0) % 360.0 - 180.0
        st["steer_max"] = max(st["steer_max"], abs(steer_yaw))
    # Giro visible de una rueda trasera: su pitch debe cambiar con el tiempo.
    st["spin_seen"].add(round(mesh.get_socket_rotation("wheel_rl").pitch, 0))

    if t >= st["next"]:
        st["next"] += 0.5
        unreal.log(f"DRIVE t={t:.1f} vel {speed:.1f} km/h, marcha {move.get_current_gear()}, motor {truck.get_engine_state()}, "
                   f"cabina pitch {cab.pitch:.2f} roll {cab.roll:.2f}, chasis pitch {body.pitch:.2f} roll {body.roll:.2f}")
    if t >= 19.0:
        st["done"] = True
        ret = f"{st['return_time']:.2f} s" if st["return_time"] is not None else "no volvió en 4 s"
        finish(f"DRIVE_RESULT vel máx {st['max_speed']:.1f} km/h | cabina: atrás al acelerar {st['pitch_accel']:.2f}°, "
               f"adelante al frenar {st['pitch_brake']:.2f}°, costado en curva {st['roll_turn']:.2f}° | "
               f"chasis: cabeceo al frenar {st['chassis_pitch_brake']:.2f}°, inclinación en curva {st['chassis_roll_turn']:.2f}°, "
               f"retorno al 25 % {ret} | ruedas: giros distintos {len(st['spin_seen'])}")


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("DRIVE_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
