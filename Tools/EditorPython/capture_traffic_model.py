"""Capturas de un modelo del tránsito ANDANDO (Fase 8; D-062), en Simulate en L_BuenosAires, sin jugar.

Pone un vehículo del tipo pedido (por defecto la camioneta PICKUP_01) en la RN 188 rural y lo sigue con la
cámara: de adelante, de costado y de atrás (ruedas girando, colores, que no haya marcas).
Tipo: Saved/traffic_model_args.json = {"type": "PICKUP_01"} (se lee y se borra).
Salida: Saved/Screenshots/TrafficModel/<tipo>_*.png y TRAFFICMODELCAP_RESULT en el log.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/capture_traffic_model.py --gui-tick
"""
import json
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
GEO = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "TrafficModel")
# (nombre, adelante m, costado m, alto m): dónde va la cámara respecto del vehículo; mira a su centro.
SHOTS = [("frente", 9.0, -4.0, 1.8), ("costado", 0.5, -7.5, 1.3), ("atras", -9.0, 3.5, 2.2), ("rueda", 2.6, -2.6, 0.7)]
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
st = {"frames": 0, "phase": "start", "handle": None, "k": 0, "type": "PICKUP_01"}
_args = os.path.join(unreal.Paths.project_saved_dir(), "traffic_model_args.json")
if os.path.isfile(_args):
    st["type"] = json.load(open(_args, encoding="utf-8")).get("type", st["type"])
    os.remove(_args)


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        st["frames"] += 1
        if st["phase"] == "start":
            os.makedirs(OUT_DIR, exist_ok=True)
            level_editor.editor_play_simulate()
            st["phase"], st["frames"] = "wait", 0
            return
        world = editor.get_game_world()
        if world is None:
            return
        traffic = unreal.TrafficSubsystem.get(world)
        if st["phase"] == "wait" and st["frames"] == 60:
            unreal.SystemLibrary.execute_console_command(world, "ArgenTruck.Transito 0")   # solo el que se prueba
            segs = json.load(open(os.path.join(GEO, "lanes.json"), encoding="utf-8"))["segments"]
            s = max([g for g in segs if g["category"] == "rural" and g["class"] == "trunk"], key=lambda g: g["length_m"] - 2000 * len(g["no_pass"]))
            a, b = s["pts"][1], s["pts"][2]
            loc = unreal.Vector(a[0] * 100, -a[1] * 100, a[2] * 100)
            fwd = unreal.Vector((b[0] - a[0]) * 100, -(b[1] - a[1]) * 100, 0)
            editor.set_level_viewport_camera_info(loc + unreal.Vector(0, 0, 2000), unreal.Rotator(0, -60, 0))
            n = traffic.spawn_ahead(loc, fwd, 1, 50.0, st["type"])
            if n != 1:
                finish(f"TRAFFICMODELCAP_RESULT ERROR: no apareció un {st['type']}")
            st["phase"], st["frames"] = "follow", 0
            return
        if st["phase"] == "follow":
            cars = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TrafficVehicle)
            car = next((c for c in cars if not c.get_editor_property("hidden")), None)
            if car is None:
                finish("TRAFFICMODELCAP_RESULT ERROR: no hay vehículo")
                return
            name, fwd_m, side_m, up_m = SHOTS[st["k"]]
            loc, rot = car.get_actor_location(), car.get_actor_rotation()
            f, r = rot.get_forward_vector(), rot.get_right_vector()
            eye = loc + f * (fwd_m * 100) + r * (side_m * 100) + unreal.Vector(0, 0, up_m * 100)
            target = loc + unreal.Vector(0, 0, 90 if name != "rueda" else 40)
            editor.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, target))
            if st["frames"] == 90:
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, os.path.join(OUT_DIR, f"{st['type']}_{name}.png"))
            if st["frames"] >= 110:
                st["k"] += 1
                st["frames"] = 0
                if st["k"] >= len(SHOTS):
                    finish(f"TRAFFICMODELCAP_RESULT {len(SHOTS)} capturas de {st['type']} en {OUT_DIR}; {traffic.get_report()}")
    except Exception as e:  # noqa: BLE001
        finish(f"TRAFFICMODELCAP_RESULT ERROR: {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
