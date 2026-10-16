"""Prueba con capturas del MAPA REAL (L_Region_RN8) y del MAPA DE LA ARGENTINA (M), con Play real.
Correr con (después borrar Saved/SaveGames/Partida_L_Region_RN8.sav, que la prueba deja):
  Tools/Scripts/editor_python.sh Tools/EditorPython/capture_region.py --gui-tick

  1. a_pie          -> el jugador al lado del camión en el km 55 (autopista RN 8).
  2. manejo         -> arranca y acelera ~25 s por la autopista (sin nadie al volante, como las otras
                       pruebas): tiene que pasar los 40 km/h (con relieve y rampas) sin caerse del piso.
  3. lejos_km200    -> el camión se lleva a ~140 km del origen y vuelve a andar (física lejos).
  2b. vuelco        -> se tumba el camión y se reacomoda (ENTER): tiene que quedar parado.
  4. cabina         -> el jugador sube: foto desde la cabina.
  5. mapa           -> mapa de la Argentina (M) sin zoom.
  6. mapa_zoom      -> el mapa acercado: "Estás en: RN 8, km ...".
  También verifica que el origen del mapa (0, 0) dé la latitud/longitud del mojón de inicio.
Salida: Saved/Screenshots/WindowsEditor/ScreenShot*.png y REGIONCAP en el log.
"""
import json
import math
import os

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Regions/L_Region_RN8"
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "RN8")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "k": 0, "handle": None, "ready": False, "checks": [], "data": {}}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"REGIONCAP {name}: {detail} -> {'bien' if ok else 'MAL'}")


def tick(delta):
    try:
        step(delta)
    except Exception as e:
        done(f"REGIONCAP_RESULT ERROR: {e}")


def find(w, name):
    return next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == name)


def far_point():
    """Un punto del carril de ida cerca del km 200 (x, y en m) y su rumbo."""
    with open(os.path.join(GEO_DIR, "roads.json"), encoding="utf-8") as f:
        roads = json.load(f)
    for e in roads["edges"]:
        # Carril de ida (hacia Pergamino = hacia el oeste, x que baja), dibujado en su sentido.
        if e["main_path"] and e["oneway"] and not e["reversed"] and e["highway"] == "motorway":
            for a, b, z in zip(e["xy"], e["xy"][1:], e["z"]):
                if -141000 < a[0] < -139000 and b[0] < a[0]:
                    return a, b, z
    return None


def overpass_view():
    """Un viaducto de la RN 8 cerca del inicio: su punto medio y un lugar a 70 m de costado para mirarlo."""
    with open(os.path.join(GEO_DIR, "roads.json"), encoding="utf-8") as f:
        roads = json.load(f)
    best = None
    for e in roads["edges"]:
        if e.get("bridge_kind") == "overpass":
            i = len(e["xy"]) // 2
            mid = e["xy"][i]
            d = math.hypot(*mid)
            if best is None or d < best[0]:
                best = (d, e, i)
    _, e, i = best
    a, b = e["xy"][max(i - 1, 0)], e["xy"][min(i + 1, len(e["xy"]) - 1)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    side = (-dy / n * 70.0, dx / n * 70.0)
    mid = e["xy"][i]
    eye = (mid[0] + side[0] - dx / n * 40.0, mid[1] + side[1] - dy / n * 40.0, e["zg"][i] + 2.0)
    return {"mid": (mid[0], mid[1], e["z"][i]), "eye": eye, "ground": e["zg"][i]}


def street_near(town):
    """Un tramo de calle (residential) cerca del centro del pueblo y el índice de un punto."""
    with open(os.path.join(GEO_DIR, "towns.json"), encoding="utf-8") as f:
        center = next(t["xy"] for t in json.load(f) if t["name"] == town)
    with open(os.path.join(GEO_DIR, "roads.json"), encoding="utf-8") as f:
        roads = json.load(f)
    best = None
    for e in roads["edges"]:
        if e["highway"] == "residential" and len(e["xy"]) > 2:
            d = math.dist(e["xy"][1], center)
            if best is None or d < best[0]:
                best = (d, e)
    return best[1], 1


def step(delta):
    if not st["started"]:
        st["started"] = True
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    truck = find(w, "BP_TruckMule_C")
    move = truck.get_editor_property("vehicle_movement_component")
    d = st["data"]
    if not st["ready"]:
        if st["frames"] < 90:
            return
        find(w, "WeatherSystem").set_weather(unreal.WeatherKind.SUNNY, True)
        clock = find(w, "DayNightCycle")
        clock.set_time(clock.get_day(), 11.0)
        geo = find(w, "GeoReference")
        lonlat = geo.world_to_lon_lat(unreal.Vector(0, 0, 0))
        with open(os.path.join(GEO_DIR, "region.json"), encoding="utf-8") as f:
            proj = json.load(f)["projection"]
        err_m = math.hypot((lonlat.x - proj["origin_lon"]) * 92000, (lonlat.y - proj["origin_lat"]) * 111000)
        check("georreferencia", err_m < 1.0, f"origen -> lon {lonlat.x:.6f} lat {lonlat.y:.6f} (mojón: {proj['origin_lon']:.6f}, {proj['origin_lat']:.6f}), error {err_m:.3f} m")
        st["ready"], st["frames"] = True, 0
        return
    shots = ["a_pie", "manejo", "vuelco", "lejos_km200", "viaducto", "pergamino", "areco", "camara_libre", "traer_camion",
             "cabina", "mapa", "mapa_zoom"]
    if st["k"] >= len(shots):
        ok = all(st["checks"])
        done(f"REGIONCAP_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if ok else 'FALLA'}")
        return
    name = shots[st["k"]]
    f = st["frames"]
    settle = 60
    if name == "a_pie" and f == 1:
        pawn = pc.get_controlled_pawn()
        loc = pawn.get_actor_location()
        pc.set_control_rotation(unreal.Rotator(0, -5, unreal.MathLibrary.find_look_at_rotation(loc, truck.get_actor_location()).yaw))
    elif name == "manejo":
        # 25 s de JUEGO (no de cuadros: según la máquina la prueba va a 60 o a 240 cuadros por segundo).
        settle = d.get("manejo_end", 10 ** 9)
        if f == 1:
            # Sin nadie al volante (como las otras pruebas): si el jugador sube, el acelerador sale
            # del teclado. Se sube recién para la foto.
            move.set_requires_controller_for_inputs(False)
            move.set_use_automatic_gears(True)
            move.set_parked(False)
            move.set_handbrake_input(False)
            truck.start_engine()
            d["z0"] = truck.get_actor_location().z
            d["p0"] = truck.get_actor_location()
            d["t0"] = unreal.GameplayStatics.get_time_seconds(w)
        if f > 120:
            move.set_throttle_input(1.0)
        if "t0" in d and "manejo_end" not in d and unreal.GameplayStatics.get_time_seconds(w) - d["t0"] >= 25.0:
            d["manejo_end"] = f + 1
            speed = move.get_forward_speed() * 0.036
            z = truck.get_actor_location().z
            dist = (truck.get_actor_location() - d["p0"]).length() / 100.0
            # Apoyado: hay ruta o terreno a menos de 3 m debajo (con relieve la altura cambia).
            loc = truck.get_actor_location()
            hit = unreal.SystemLibrary.line_trace_single(w, loc + unreal.Vector(0, 0, 100), loc - unreal.Vector(0, 0, 400),
                                                         unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [truck], unreal.DrawDebugTrace.NONE, True)
            under = hit.to_tuple()[4] if hit else None
            gap = (loc.z - under.z) if under else 9999.0
            check("manejo", speed > 40.0 and gap < 300.0,
                  f"{speed:.0f} km/h, recorrió {dist:.0f} m en {unreal.GameplayStatics.get_time_seconds(w) - d['t0']:.1f} s de juego "
                  f"({f / max(unreal.GameplayStatics.get_time_seconds(w) - d['t0'], 0.01):.0f} cuadros/s), altura {d['z0']:.0f} -> {z:.0f} cm, "
                  f"apoyado a {gap:.0f} cm del piso")
    elif name == "vuelco":
        # Se tumba el camión de costado y se reacomoda (lo que hace ENTER): tiene que quedar
        # parado sobre las ruedas, en el mismo lugar.
        settle = 420
        if f == 1:
            move.set_throttle_input(0.0)
            move.set_brake_input(1.0)            # primero se frena (venía a ~75 km/h)
        if f == 240:
            move.set_brake_input(0.0)
            loc = truck.get_actor_location()
            d["before"] = loc
            truck.set_actor_location_and_rotation(loc + unreal.Vector(0, 0, 150.0),
                                                  unreal.Rotator(90.0, 0.0, truck.get_actor_rotation().yaw), False, True)
        if f == 330:
            d["tipped_up"] = truck.get_actor_up_vector().z
            truck.reset_upright()
        if f == settle - 1:
            up = truck.get_actor_up_vector().z
            moved = (truck.get_actor_location() - d["before"]).length() / 100.0
            check("reacomodar", d["tipped_up"] < 0.5 and up > 0.95 and moved < 50.0,
                  f"volcado (arriba = {d['tipped_up']:.2f}) -> reacomodado (arriba = {up:.2f}), a {moved:.0f} m de donde estaba")
    elif name == "lejos_km200":
        settle = 600
        if f == 1:
            a, b, z = far_point()
            yaw = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
            truck.set_actor_location_and_rotation(unreal.Vector(a[0] * 100.0, -a[1] * 100.0, z * 100.0 + 80.0), unreal.Rotator(0, 0, yaw), False, True)
            d["far_z"] = z * 100.0
            d["p_far"] = truck.get_actor_location()
        if f > 60:
            move.set_throttle_input(1.0)
        if f == settle - 1:
            speed = move.get_forward_speed() * 0.036
            loc = truck.get_actor_location()
            check("lejos", speed > 20.0 and loc.z > d["far_z"] - 100.0,
                  f"a {abs(loc.x) / 100000:.0f} km del origen: {speed:.0f} km/h, altura {loc.z:.0f} cm")
    elif name == "viaducto" and f == 1:
        # El jugador (a pie) parado en el campo a 70 m de un viaducto, mirándolo.
        e = overpass_view()
        pawn = pc.get_controlled_pawn()
        pawn.set_actor_location(unreal.Vector(e["eye"][0] * 100.0, -e["eye"][1] * 100.0, e["eye"][2] * 100.0), False, True)
        target = unreal.Vector(e["mid"][0] * 100.0, -e["mid"][1] * 100.0, e["mid"][2] * 100.0)
        rot = unreal.MathLibrary.find_look_at_rotation(pawn.get_actor_location(), target)
        pc.set_control_rotation(unreal.Rotator(0.0, rot.pitch, rot.yaw))
        unreal.log(f"REGIONCAP viaducto: tablero a {e['mid'][2] - e['ground']:.1f} m sobre el campo")
    elif name in ("pergamino", "areco") and f == 1:
        # El jugador a pie en una calle del centro, mirando a lo largo de la calle.
        town = "Pergamino" if name == "pergamino" else "San Antonio de Areco"
        e, i = street_near(town)
        pawn = pc.get_controlled_pawn()
        a, b = e["xy"][i], e["xy"][i + 1]
        pawn.set_actor_location(unreal.Vector(a[0] * 100.0, -a[1] * 100.0, e["z"][i] * 100.0 + 120.0), False, True)
        yaw = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
        pc.set_control_rotation(unreal.Rotator(0.0, -3.0, yaw))
        loc = pawn.get_actor_location()
        hit = unreal.SystemLibrary.line_trace_single(w, loc, loc - unreal.Vector(0, 0, 500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                     False, [pawn], unreal.DrawDebugTrace.NONE, True)
        check(f"calle {town}", bool(hit), f"piso bajo el jugador en {e['name'] or e['highway']}: {'sí' if hit else 'NO'}")
    elif name == "camara_libre":
        # Alt: cámara libre; se la lleva volando 60 m arriba de una calle de Areco (como si se
        # hubiera usado el teclado numérico).
        if f == 1:
            pc.toggle_free_camera()
        if f == 20:
            e, i = street_near("San Antonio de Areco")
            cam = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor))
            a = e["xy"][i]
            cam.set_actor_location(unreal.Vector(a[0] * 100.0, -a[1] * 100.0, e["z"][i] * 100.0 + 6000.0), False, True)
            d["free_target"] = a
            check("cámara libre", pc.is_free_camera(), f"cámara libre activa: {pc.is_free_camera()}")
    elif name == "traer_camion":
        # 9: el camión aparece en el piso debajo de la cámara, con el jugador al volante.
        settle = 150
        if f == 1:
            pc.bring_truck_here()
        if f == settle - 1:
            loc = truck.get_actor_location()
            a = d["free_target"]
            dist = math.hypot(loc.x / 100.0 - a[0], -loc.y / 100.0 - a[1])
            hit = unreal.SystemLibrary.line_trace_single(w, loc + unreal.Vector(0, 0, 100), loc - unreal.Vector(0, 0, 400),
                                                         unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [truck], unreal.DrawDebugTrace.NONE, True)
            driving = pc.get_controlled_pawn() == truck
            check("traer camión", dist < 10.0 and bool(hit) and driving and not pc.is_free_camera(),
                  f"camión a {dist:.1f} m del punto, apoyado {bool(hit)}, al volante {driving}, cámara libre {pc.is_free_camera()}")
    elif name == "cabina":
        # El jugador sube con el camión VOLCADO (como al cargar una partida así) y aprieta ENTER:
        # el camión y la CÁMARA tienen que quedar derechos.
        settle = 240
        if f == 1:
            move.set_throttle_input(0.0)
            move.set_brake_input(1.0)
        if f == 90:
            loc = truck.get_actor_location()
            truck.set_actor_location_and_rotation(loc + unreal.Vector(0, 0, 150.0),
                                                  unreal.Rotator(90.0, 0.0, truck.get_actor_rotation().yaw), False, True)
        if f == 150:
            pc.enter_vehicle(truck)
        if f == 160:
            pc.reset_truck()
        if f == settle - 1:
            cam = pc.player_camera_manager.get_camera_rotation()
            check("cámara", abs(cam.roll) < 2.0 and truck.get_actor_up_vector().z > 0.95,
                  f"cámara inclinada {cam.roll:.1f}°, camión arriba = {truck.get_actor_up_vector().z:.2f}")
    elif name == "mapa" and f == 1:
        move.set_throttle_input(0.0)
        move.set_brake_input(1.0)
        pc.toggle_map()
    elif name == "mapa_zoom" and f == 1:
        for _ in range(7):
            pc.zoom_step(1)
        settle = 90
    if name == "mapa_zoom":
        settle = 90
    if f == settle:
        unreal.SystemLibrary.execute_console_command(w, "shot showui")
        unreal.log(f"REGIONCAP foto {name}")
    elif f >= settle + 15:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
