"""Capturas de la NOCHE en L_BuenosAires (sin jugar), para revisar cuán oscura es y las estrellas.

Pone el reloj (DayNightCycle) en cada hora de HOURS (en el editor el reloj muestra su hora de inicio),
espera a que la cámara se adapte y saca dos fotos desde al lado del camión: al horizonte y al cielo.
Al final deja la hora de inicio como estaba (el mapa no se guarda).
Etiqueta de las fotos (para comparar antes/después): Saved/night_args.json = {"tag": "antes"} (se borra).
Salida: Saved/Screenshots/Night/<tag>_<hora>_<vista>.png y NIGHTCAP ... en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_night.py --gui-tick
"""
import json
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
HOURS = [19.5, 20.5, 23.0, 3.0]
SETTLE = 240      # cuadros para que la exposición se adapte (de noche tarda)
# (nombre, rotación): al horizonte hacia el sur y al cielo (35° arriba). Ejemplo: "cielo" = estrellas.
VIEWS = [("horizonte", unreal.Rotator(0.0, 4.0, -90.0)), ("cielo", unreal.Rotator(0.0, 35.0, 200.0))]
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Night")
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
st = {"handle": None, "shots": [], "k": 0, "frames": 0, "clock": None, "start": None, "tag": "captura"}

_args = os.path.join(unreal.Paths.project_saved_dir(), "night_args.json")
if os.path.isfile(_args):
    st["tag"] = json.load(open(_args, encoding="utf-8")).get("tag", "captura")
    os.remove(_args)


def finish(text):
    if st["clock"] is not None and st["start"] is not None:
        st["clock"].set_editor_property("start_hour", st["start"])
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    unreal.SystemLibrary.quit_editor()


def prepare():
    """Busca el reloj y el camión, carga los actores alrededor y arma la lista de fotos."""
    all_actors = actors_sub.get_all_level_actors()
    st["clock"] = next((a for a in all_actors if a.get_class().get_name() == "DayNightCycle"), None)
    truck = next((a for a in all_actors if "Truck" in a.get_class().get_name() and "Trailer" not in a.get_class().get_name()), None)
    if st["clock"] is None or truck is None:
        return False
    st["start"] = st["clock"].get_editor_property("start_hour")
    c = truck.get_actor_location()
    box = unreal.Box(c - unreal.Vector(300000, 300000, 100000), c + unreal.Vector(300000, 300000, 100000))
    descs = unreal.WorldPartitionBlueprintLibrary.get_intersecting_actor_descs(box) or []
    unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
    eye = c + unreal.Vector(0.0, 0.0, 350.0)
    for h in HOURS:
        for name, rot in VIEWS:
            st["shots"].append((h, name, eye, rot))
    unreal.log(f"NIGHTCAP camión en {c}, {len(st['shots'])} fotos, etiqueta {st['tag']}")
    return True


def tick(delta):
    try:
        if st["frames"] == 0 and st["k"] == 0 and not st["shots"]:
            os.makedirs(OUT_DIR, exist_ok=True)
            st["frames"] = 1
            if not prepare():
                finish("NIGHTCAP_RESULT ERROR: falta el reloj o el camión en el mapa")
            return
        if st["k"] >= len(st["shots"]):
            finish(f"NIGHTCAP_RESULT {len(st['shots'])} capturas en {OUT_DIR}")
            return
        h, name, eye, rot = st["shots"][st["k"]]
        if st["frames"] == 1:
            st["clock"].set_editor_property("start_hour", h)
        editor.set_level_viewport_camera_info(eye, rot)
        st["frames"] += 1
        if st["frames"] == SETTLE:
            hhmm = f"{int(h):02d}{int(round((h % 1) * 60)):02d}"
            unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, f"{st['tag']}_{hhmm}_{name}.png"))
        elif st["frames"] >= SETTLE + 30:
            st["k"] += 1
            st["frames"] = 1
    except Exception as e:  # noqa: BLE001
        finish(f"NIGHTCAP_RESULT ERROR: {e}")


if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
