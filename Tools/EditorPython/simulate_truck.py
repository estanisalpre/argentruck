"""Prueba automática de física del camión: corre "Simulate in Editor" unos segundos sin nadie
al volante y registra cómo se mueve BP_TruckMule.

Para qué: ajustar suspensión/neumáticos sin tener que jugar a mano en cada intento. Si el
camión está bien configurado, cae unos centímetros, se asienta y queda QUIETO (velocidad ~0).

Salida en el log:
  SIMTRUCK t=... pos ... vel ... rot ...   (cada 0,5 s)
  SIMTRUCK_RESULT desplazamiento horizontal X cm, velocidad final Y cm/s -> OK / INESTABLE
Además, ATruckVehicle escribe su propio diagnóstico (ruedas, resortes) los primeros 5 s.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_truck.py --gui-tick
(--gui-tick: con --gui el editor se cerraría apenas vuelve el script, antes de simular)
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
DURATION = 6.0          # segundos de simulación
SAMPLE_EVERY = 0.5
MAX_DRIFT_CM = 20.0     # más que esto sin conductor = inestable
MAX_FINAL_SPEED = 5.0   # cm/s

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state = {"elapsed": 0.0, "next_sample": 0.0, "start": None, "handle": None, "started": False, "done": False}


# Vehículos a vigilar (clase del Blueprint). Ejemplo: el camión y los semis de los contratos
# (cargados). Cada uno se identifica por clase + nombre del actor: puede haber varios semis.
WATCHED = ["BP_TruckMule_C", "BP_TrailerMule_C"]


def find_vehicles(world):
    found = {}
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn):
        name = actor.get_class().get_name()
        if name in WATCHED:
            found["BP_TruckMule_C" if name == "BP_TruckMule_C" else actor.get_name()] = actor
    return found


def finish(result):
    unreal.log(result)
    unreal.unregister_slate_post_tick_callback(state["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    if state["done"]:
        return
    if not state["started"]:
        state["started"] = True
        level_editor.editor_play_simulate()
        return
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if world is None:
        return  # la simulación todavía no arrancó
    vehicles = find_vehicles(world)
    if "BP_TruckMule_C" not in vehicles:
        state["done"] = True
        finish("SIMTRUCK_RESULT ERROR: no hay BP_TruckMule en el mapa")
        return

    state["elapsed"] += delta
    if state["start"] is None:
        state["start"] = {n: v.get_actor_location() for n, v in vehicles.items()}
    if state["elapsed"] >= state["next_sample"]:
        state["next_sample"] += SAMPLE_EVERY
        for n, v in vehicles.items():
            loc, vel, rot = v.get_actor_location(), v.get_velocity(), v.get_actor_rotation()
            unreal.log(f"SIMTRUCK t={state['elapsed']:.1f} {n} pos ({loc.x:.0f}, {loc.y:.0f}, {loc.z:.1f}) "
                       f"vel ({vel.x:.0f}, {vel.y:.0f}, {vel.z:.0f}) pitch {rot.pitch:.2f} roll {rot.roll:.2f}")

    if state["elapsed"] >= DURATION:
        state["done"] = True
        parts, ok = [], True
        for n, v in vehicles.items():
            start, loc = state["start"][n], v.get_actor_location()
            drift = ((loc.x - start.x) ** 2 + (loc.y - start.y) ** 2) ** 0.5
            speed = v.get_velocity().length()
            rot = v.get_actor_rotation()
            ok = ok and drift <= MAX_DRIFT_CM and speed <= MAX_FINAL_SPEED
            mesh = v.get_editor_property("mesh")
            unreal.log(f"SIMTRUCK_MASS {n}: masa del cuerpo {mesh.get_mass():.0f} kg, "
                       f"centro de masa z {mesh.get_center_of_mass().z - loc.z:.0f} cm sobre el origen")
            parts.append(f"{n}: desplazamiento {drift:.1f} cm, caída {start.z - loc.z:.1f} cm, "
                         f"velocidad {speed:.1f} cm/s, pitch {rot.pitch:.2f} roll {rot.roll:.2f}")
        finish("SIMTRUCK_RESULT " + " | ".join(parts) + (" -> OK" if ok else " -> INESTABLE"))


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("SIMTRUCK_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    state["handle"] = unreal.register_slate_post_tick_callback(tick)
