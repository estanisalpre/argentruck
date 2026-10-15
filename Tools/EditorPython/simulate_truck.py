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


def find_truck(world):
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Pawn):
        if actor.get_class().get_name() == "BP_TruckMule_C":
            return actor
    return None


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
    truck = find_truck(world)
    if truck is None:
        state["done"] = True
        finish("SIMTRUCK_RESULT ERROR: no hay BP_TruckMule en el mapa")
        return

    state["elapsed"] += delta
    loc = truck.get_actor_location()
    if state["start"] is None:
        state["start"] = loc
    if state["elapsed"] >= state["next_sample"]:
        state["next_sample"] += SAMPLE_EVERY
        vel = truck.get_velocity()
        unreal.log(f"SIMTRUCK t={state['elapsed']:.1f} pos ({loc.x:.0f}, {loc.y:.0f}, {loc.z:.1f}) "
                   f"vel ({vel.x:.0f}, {vel.y:.0f}, {vel.z:.0f}) rot {truck.get_actor_rotation()}")

    if state["elapsed"] >= DURATION:
        state["done"] = True
        start = state["start"]
        drift = ((loc.x - start.x) ** 2 + (loc.y - start.y) ** 2) ** 0.5
        speed = truck.get_velocity().length()
        verdict = "OK" if drift <= MAX_DRIFT_CM and speed <= MAX_FINAL_SPEED else "INESTABLE"
        finish(f"SIMTRUCK_RESULT desplazamiento horizontal {drift:.1f} cm, caída {start.z - loc.z:.1f} cm, "
               f"velocidad final {speed:.1f} cm/s -> {verdict}")


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("SIMTRUCK_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    state["handle"] = unreal.register_slate_post_tick_callback(tick)
