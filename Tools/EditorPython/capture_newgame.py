"""Prueba de NUEVA PARTIDA con Play real (D-069), con la partida del usuario respaldada (capture_newgame.sh).

Recorre: pantalla inicial -> menú -> "Nueva partida" (formulario) -> se escribe la empresa y se confirma Junín ->
cinemática (texto 10 s) -> se abre L_BuenosAires con la partida nueva -> pantalla de carga -> jugando -> ESC (menú con
la empresa abajo a la derecha). En cada paso: NEWGAMECAP <paso> <pantalla> y una captura en Saved/Screenshots/NewGame/.
Al final revisa: plata = la de DA_NewGame, camión con ~650.000 km y la empresa en el log del guardado.
Pantalla: 0 inicial, 1 menú, 2 carga, 3 jugando, 4 nueva partida, 5 cinemática.
"""
import glob
import os
import shutil

import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"
COMPANY = "Transportes Prueba"
GARAGE = "Garage_Junín"
OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "NewGame")
SHOT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "Screenshots")
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "step": 0, "wait": 0, "handle": None, "before": set(), "result": ""}


def check_new_game(fe, w):
    """Después de llegar: plata, km, y dónde quedaron el chofer, el camión y el acoplado respecto del galpón."""
    money = unreal.WalletSubsystem.get(w).get_money()
    garage = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Garage) if str(a.get_editor_property("garage_id")) == GARAGE), None)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    pawn = unreal.GameplayStatics.get_player_pawn(w, 0)
    gl = garage.get_actor_location() if garage else unreal.Vector(0, 0, 0)
    owned = list(unreal.GarageSubsystem.get(w).get_owned_garages())
    trucks = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.TruckVehicle)
    out = [f"plata {money}", f"galpones propios {[str(o) for o in owned]}", f"chofer a {(pawn.get_actor_location() - gl).length() / 100:.1f} m del galpón"]
    for t in trucks:
        trailer = t.get_starting_trailer()
        out.append(f"camión {t.get_odometer_km():.0f} km a {(t.get_actor_location() - gl).length() / 100:.1f} m, "
                   f"acoplado a {(trailer.get_actor_location() - gl).length() / 100 if trailer else -1:.1f} m, enganchado {t.get_coupled_trailer() is not None}")
    st["result"] = "; ".join(out)
    unreal.log(f"NEWGAMECAP revisión: {st['result']}")
    fe.toggle_menu_from_script()


def goto_sign(fe, w):
    """Se para frente al cartel de venta del galpón de Lincoln (a 4 m, mirándolo)."""
    import math
    catalog = unreal.load_asset("/Game/ArgenTruck/Data/World/DA_Garages")
    site = next(x for x in catalog.get_editor_property("sites") if str(x.get_editor_property("id")) == "Garage_Lincoln")
    t = site.get_editor_property("transform")
    yaw = t.rotation.rotator().yaw
    r = math.radians(yaw)
    # Local (x, y) -> mundo: (x cos - y sin, x sin + y cos). El cartel está en (12, 48,5); el chofer, 4 m delante.
    lx, ly = 12.0, 58.0
    loc = t.translation + unreal.Vector((lx * math.cos(r) - ly * math.sin(r)) * 100, (lx * math.sin(r) + ly * math.cos(r)) * 100, 450)
    pawn = unreal.GameplayStatics.get_player_pawn(w, 0)
    pawn.set_actor_location_and_rotation(loc, unreal.Rotator(0, 0, yaw - 90), False, True)
    pawn.get_editor_property('character_movement').set_movement_mode(unreal.MovementMode.MOVE_FLYING)   # en el aire: solo para la foto
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(0, -14, yaw - 90))


def buy_check(fe, w):
    """Sin plata no compra; con plata sí, y el galpón queda como propio."""
    g = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Garage) if str(a.get_editor_property("garage_id")) == "Garage_Lincoln"), None)
    if g is None:
        unreal.log("NEWGAMECAP compra: el galpón de Lincoln no cargó")
        return
    wallet = unreal.WalletSubsystem.get(w)
    pawn = unreal.GameplayStatics.get_player_pawn(w, 0)
    for c in g.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith("Sign") or c.get_name() == "Driveway":
            unreal.log(f"NEWGAMECAP comp {c.get_name()} rel {(c.get_world_location() - g.get_actor_location()) / 100} malla {c.static_mesh.get_name() if c.static_mesh else None} mat {c.get_material(0).get_name() if c.get_material(0) else None} visible {c.is_visible()} escala {c.get_world_scale()}")
    unreal.log(f"NEWGAMECAP garage yaw {g.get_actor_rotation().yaw:.1f} loc {g.get_actor_location() / 100}")
    rel = pawn.get_actor_location() - g.get_actor_location()
    ground = unreal.SystemLibrary.line_trace_single(w, pawn.get_actor_location() + unreal.Vector(0, 0, 3000), pawn.get_actor_location() - unreal.Vector(0, 0, 3000),
                                                    unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    unreal.log(f"NEWGAMECAP chofer relativo al galpón: dx {rel.x / 100:.1f} dy {rel.y / 100:.1f} dz {rel.z / 100:.2f} m; suelo: {ground}")
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    before = wallet.get_money()
    poor = g.try_buy(pc)
    wallet.add_money(30000000)
    rich = g.try_buy(pc)
    owned = [str(x) for x in unreal.GarageSubsystem.get(w).get_owned_garages()]
    unreal.log(f"NEWGAMECAP compra: sin plata {poor}; con plata {rich}; plata {before} -> {wallet.get_money()}; propios {owned}; del jugador {g.is_owned_by_player()}")


# (nombre, condición para sacar la foto, acción después de la foto)
STEPS = [
    ("01_menu", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 150, lambda fe, w: fe.open_new_game()),
    ("02_nueva_partida", lambda fe, w: fe.get_state_index() == 4 and st["wait"] > 60,
     lambda fe, w: unreal.log("NEWGAMECAP confirmar: %s" % fe.confirm_new_game(COMPANY, GARAGE))),
    ("03_cinematica", lambda fe, w: fe.get_state_index() == 5 and st["wait"] > 120, None),
    ("04_carga", lambda fe, w: fe.get_state_index() == 2 and st["wait"] > 150, None),
    ("05_jugando", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 240, check_new_game),
    ("06_menu_empresa", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 90, lambda fe, w: fe.open_section(1)),
    ("06b_garages", lambda fe, w: fe.get_state_index() == 1 and st["wait"] > 30, lambda fe, w: (fe.open_section(-1), fe.go_driving())),
    ("07_a_lincoln", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 30, goto_sign),
    ("08_cartel", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 500, buy_check),
    ("09_comprado", lambda fe, w: fe.get_state_index() == 3 and st["wait"] > 60, None),
]


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def shots_now():
    return set(glob.glob(os.path.join(SHOT_DIR, "**", "ScreenShot*.png"), recursive=True))


def tick(delta):
    try:
        if not st["started"]:
            st["started"] = True
            os.makedirs(OUT_DIR, exist_ok=True)
            unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 1")
            level_editor.editor_request_begin_play()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        st["frames"] += 1
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        fe = pc.get_editor_property("front_end") if pc else None
        if fe is None:
            return   # también mientras se abre el mapa nuevo
        # La espera se cuenta desde que se llegó a la pantalla actual (si no, la foto sale en medio del fundido).
        key = fe.get_state_index()
        if key != st.get("state"):
            st["state"] = key
            st["wait"] = 0
        st["wait"] += 1
        if st["frames"] > 30000:
            done("NEWGAMECAP_RESULT ERROR: se pasó el tiempo (paso %s, pantalla %d)" % (STEPS[st["step"]][0], fe.get_state_index()))
            return
        name, ready, after = STEPS[st["step"]]
        if "shot_at" not in st and ready(fe, w):
            st["before"] = shots_now()
            unreal.SystemLibrary.execute_console_command(w, "Shot showui", pc)
            st["shot_at"] = st["frames"]
            unreal.log(f"NEWGAMECAP {name} pantalla {fe.get_state_index()} (cuadro {st['frames']})")
        elif "shot_at" in st and st["frames"] - st["shot_at"] > 25:
            new = sorted(shots_now() - st["before"], key=os.path.getmtime)
            if new:
                shutil.copy(new[-1], os.path.join(OUT_DIR, name + ".png"))
            del st["shot_at"]
            if after:
                after(fe, w)
            st["step"] += 1
            st["wait"] = 0
            if st["step"] >= len(STEPS):
                done(f"NEWGAMECAP_RESULT OK {len(STEPS)} capturas; {st['result']}")
    except Exception as e:  # noqa: BLE001
        done(f"NEWGAMECAP_RESULT ERROR: {type(e).__name__} {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
