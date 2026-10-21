"""Prueba con capturas del CAMPO (D-050) en la RN 188, con Play real.
Correr con (antes respaldar Saved/SaveGames/Partida_L_BuenosAires.sav en Saved/SaveBackup/ y
devolverla después: la prueba la pisa al salir):
  Tools/Scripts/editor_python.sh Tools/EditorPython/capture_field.py --gui-tick

  1. banquina   -> a pie en la banquina de la RN 188 (km 160), mirando el campo: pasto cortado,
                   yuyos, alambrado y el lote.
  2. lote       -> adentro del lote más cercano, a la altura de los ojos, mirando las hileras.
  3. ruta       -> parado en la banquina mirando a lo largo de la ruta (línea amarilla al medio,
                   alambrados a los dos lados).
  3b. camino    -> en el camino de tierra más cercano, mirando a lo largo (lodo con pasto).
  4. arriba     -> cámara libre a 120 m: lotes de distintos cultivos y grupos de plantas.
Mide: plantas generadas, baldosas pendientes y cuadros por segundo.
Salida: Saved/Screenshots/WindowsEditor/ y FIELDCAP en el log.
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"   # mapa de la provincia; el km 160 es de la RN 188
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN188")
KM = 160
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "handle": None, "ready": False, "checks": [], "dt": []}
with open(os.path.join(GEO_DIR, "kmposts.json"), encoding="utf-8") as _f:
    POST = next(p for p in json.load(_f) if p["km"] == KM)
with open(os.path.join(GEO_DIR, "roads.json"), encoding="utf-8") as _f:
    # Camino de tierra más cercano al mojón (para ver el lodo): punto medio y rumbo de un tramo largo.
    _best = None
    for _e in json.load(_f)["edges"]:
        if _e["surface"] in ("unpaved", "dirt", "ground") and _e["highway"] in ("unclassified", "tertiary") and _e["length_m"] > 80:
            _a, _b = _e["xy"][0], _e["xy"][1]
            _d = math.hypot(_a[0] - POST["xy"][0], _a[1] - POST["xy"][1])
            if _best is None or _d < _best[0]:
                _best = (_d, _a, _b)
    DIRT = _best


def pcg(v):
    """Igual que FieldLots::Pcg (uint32)."""
    state = (v * 747796405 + 2891336453) & 0xFFFFFFFF
    word = (((state >> ((state >> 28) + 4)) ^ state) * 277803737) & 0xFFFFFFFF
    return ((word >> 22) ^ word) & 0xFFFFFFFF


def lot_kind(ix, iy, cum):
    """Igual que FieldLots::Hash + AFieldDressing::KindOfLot: índice del tipo de lote."""
    h = pcg((ix & 0xFFFFFFFF) ^ pcg(iy & 0xFFFFFFFF))
    roll = (h & 0xFFFF) / 65536.0
    return next((k for k, c in enumerate(cum) if roll < c), len(cum) - 1)


def maize_lot(spec, x, y):
    """Centro (cm) del lote de maíz más cercano a (x, y), buscando en 7 x 7 lotes."""
    kinds = list(spec.get_editor_property("kinds"))
    total = sum(k.get_editor_property("weight") for k in kinds)
    cum, acc = [], 0.0
    for k in kinds:
        acc += k.get_editor_property("weight")
        cum.append(acc / total)
    lot = spec.get_editor_property("lot_size_m") * 100.0
    cx, cy = math.floor(x / lot), math.floor(y / lot)
    best = None
    for iy in range(cy - 3, cy + 4):
        for ix in range(cx - 3, cx + 4):
            if kinds[lot_kind(ix, iy, cum)].get_editor_property("name") == "Maíz":
                c = ((ix + 0.5) * lot, (iy + 0.5) * lot)
                d = math.hypot(c[0] - x, c[1] - y)
                if best is None or d < best[0]:
                    best = (d, c)
    return best[1] if best else (x, y)


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"FIELDCAP {name}: {detail} -> {'bien' if ok else 'MAL'}")


def find(w, cls_name):
    return [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == cls_name]


def ground(w, x, y):
    top = unreal.Vector(x, y, 50000.0)
    hit = unreal.SystemLibrary.line_trace_single(w, top, top - unreal.Vector(0, 0, 100000.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 False, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else 7000.0


def tick(delta):
    try:
        step(delta)
    except Exception as e:
        done(f"FIELDCAP_RESULT ERROR: {e}")


def place(w, pc, x, y, yaw, pitch=-5.0, height=170.0):
    pawn = pc.get_controlled_pawn()
    pawn.set_actor_location(unreal.Vector(x, y, ground(w, x, y) + height), False, True)
    pc.set_control_rotation(unreal.Rotator(0, pitch, yaw))


def step(delta):
    if not st["started"]:
        st["started"] = True
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    f = st["frames"]
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    # En el mapa de la provincia hay un generador del campo por región (D-051): se suman todos.
    dressings = find(w, "FieldDressing")
    dressing = dressings[0] if dressings else None
    plants = sum(d.get_instance_count() for d in dressings)
    pending = sum(d.get_pending_tiles() for d in dressings)
    stats = "; ".join(f"{d.get_actor_label().replace('FieldDressing_', '')}: {d.get_layer_stats()}" for d in dressings if d.get_instance_count() > 0) or "sin plantas"
    # Banquina derecha del km 160 (Unreal: X = x*100, Y = -y*100) y el "afuera" (hacia el campo).
    h = math.radians(POST["heading_deg"])
    fwd = (math.cos(h), -math.sin(h))            # sentido de la ruta en Unreal
    out = (-fwd[1], fwd[0])                      # a la derecha del que circula
    px, py = POST["xy"][0] * 100.0, -POST["xy"][1] * 100.0
    road_yaw = math.degrees(math.atan2(fwd[1], fwd[0]))
    out_yaw = math.degrees(math.atan2(out[1], out[0]))
    if not st["ready"]:
        if f == 30:
            next(iter(find(w, "WeatherSystem"))).set_weather(unreal.WeatherKind.SUNNY, True)
            clock = find(w, "DayNightCycle")[0]
            clock.set_time(clock.get_day(), 11.0)
            place(w, pc, px + out[0] * 200.0, py + out[1] * 200.0, out_yaw)
        if f > 60 and dressings and pending == 0:
            check("generador", plants > 1000, f"{plants} plantas alrededor, 0 baldosas pendientes ({stats})")
            st["ready"], st["frames"] = True, 0
        elif f > 2000:
            check("generador", False, "no terminó de armar las baldosas" if dressing else "no hay FieldDressing en el mapa")
            st["ready"], st["frames"] = True, 0
        return
    shots = ["banquina", "lote", "ruta", "camino", "arriba"]
    if st["k"] >= len(shots):
        dts = sorted(st["dt"])
        fps = 1.0 / dts[len(dts) // 2] if dts else 0.0
        check("cuadros", fps > 20.0, f"{fps:.0f} cuadros/s (mediana mientras se generaba y se miraba)")
        done(f"FIELDCAP_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if all(st['checks']) else 'FALLA'}")
        return
    name = shots[st["k"]]
    settle = 90
    st["dt"].append(delta)
    if f == 1:
        if name == "banquina":
            place(w, pc, px + out[0] * 900.0, py + out[1] * 900.0, out_yaw, pitch=-8.0)
        elif name == "lote":
            mx, my = maize_lot(dressing.get_editor_property("spec"), px + out[0] * 9000.0, py + out[1] * 9000.0)
            unreal.log(f"FIELDCAP lote de maíz en ({mx / 100:.0f}, {my / 100:.0f}) m")
            place(w, pc, mx, my, out_yaw + 35.0, pitch=-12.0)
        elif name == "ruta":
            place(w, pc, px - out[0] * 120.0, py - out[1] * 120.0, road_yaw, pitch=-4.0)
        elif name == "camino" and DIRT:
            (_, a, b) = DIRT
            ax, ay, bx, by = a[0] * 100.0, -a[1] * 100.0, b[0] * 100.0, -b[1] * 100.0
            place(w, pc, ax, ay, math.degrees(math.atan2(by - ay, bx - ax)), pitch=-10.0)
        elif name == "arriba":
            pc.toggle_free_camera()
    if name == "arriba" and f == 10:
        cam = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor)[0]
        cam.set_actor_location_and_rotation(unreal.Vector(px + out[0] * 4000.0, py + out[1] * 4000.0, ground(w, px, py) + 12000.0),
                                            unreal.Rotator(0, -35.0, out_yaw + 20.0), False, True)
    if name == "arriba":
        settle = 200   # las baldosas nuevas alrededor de la cámara
    if f == settle:
        unreal.SystemLibrary.execute_console_command(w, "shot showui")
        unreal.log(f"FIELDCAP foto {name}: {stats}, {pending} baldosas pendientes")
    elif f >= settle + 15:
        if name == "arriba":
            pc.toggle_free_camera()
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
