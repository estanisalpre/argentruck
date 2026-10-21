"""Capturas de la TABLA con la CARTA DE PORTE (TAB), sin jugar, con Play real (el HUD necesita jugador).
Correr con Tools/Scripts/test_save.sh (respalda la partida real y empieza sin partida):
  Tools/Scripts/test_save.sh Tools/EditorPython/capture_waybill.py WAYBILL

Recorre un trabajo entero y saca una foto de la tabla en cada momento:
  1. tabla_vacia  -> sin trabajo: la tabla sola.
  2. emitida      -> acepta "Cemento": carta firmada solo por el remitente.
  3. en_viaje     -> semi enganchado y dársena asignada: + firma del transportista y "Dársena: Puerta A5".
  4. entregada    -> semi soltado bien estacionado: + firma del destinatario y sello rojo.
  5. entregada_zoom -> rueda a fondo: la hoja acercada (x1,8).
  6. cobrada      -> cobrado en la caja: la tabla vuelve a quedar sola.
  7. entrando     -> se guarda y se vuelve a sacar: foto a mitad de la animación (desde la izquierda).
  8. mundo_zoom   -> tabla guardada, rueda a fondo: zoom de la cámara (el FOV tiene que achicarse).
Salida: Saved/Screenshots/WindowsEditor/ (ScreenShot*.png, en orden) y WAYBILL en el log.
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
CONTRACT = "Cemento"
BAY_LABEL = "Puerta A5"
KINGPIN_Y = -8200.0     # = setup_destination.py (cm)
SETTLE = 120            # cuadros de espera antes de cada foto
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"phase": "start", "frames": 0, "k": 0, "handle": None, "ready": False, "checks": []}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step()
    except Exception as e:
        done(f"WAYBILL_RESULT ERROR: {e}")


def actors(w, cls=unreal.Actor):
    return unreal.GameplayStatics.get_all_actors_of_class(w, cls)


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"WAYBILL {name}: {detail} -> {'bien' if ok else 'MAL'}")


def prepare(w, name):
    """Deja el trabajo en el momento de cada foto."""
    jobs = unreal.JobSubsystem.get(w)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    truck = next(a for a in actors(w, unreal.Pawn) if a.get_class().get_name() == "BP_TruckMule_C")
    if name == "emitida":
        # Como el tablero: el contrato y SU semi (el que espera cargado en la playa).
        board = next(a for a in actors(w) if a.get_class().get_name() == "BP_JobBoard_C")
        ids, offers = board.get_offers()
        index = list(map(str, ids)).index(CONTRACT)
        trailer = board.get_offer_trailer(index)
        jobs.accept_contract(CONTRACT, offers[index], trailer, unreal.GameplayStatics.get_time_seconds(w))
        st["trailer"] = trailer
    elif name == "en_viaje":
        # Semi ya en su dársena (como si hubiera retrocedido) y el camión enganchado adelante.
        bay = next(a for a in actors(w) if a.get_class().get_name() == "BP_DeliveryBay_C"
                   and str(a.get_editor_property("bay_label")) == BAY_LABEL)
        trailer = st["trailer"]
        trailer.set_actor_location_and_rotation(unreal.Vector(bay.get_actor_location().x, KINGPIN_Y, 20.0),
                                                unreal.Rotator(0.0, 0.0, 90.0), False, True)
        truck.set_actor_location_and_rotation(truck.get_actor_location(), unreal.Rotator(0.0, 0.0, 90.0), False, True)
        fifth = truck.get_editor_property("fifth_wheel").get_world_location()
        kingpin = trailer.get_editor_property("kingpin_point").get_world_location()
        truck.set_actor_location(truck.get_actor_location() + unreal.Vector(kingpin.x - fifth.x, kingpin.y - fifth.y + 10.0,
                                                                            kingpin.z - fifth.z + 5.0), False, True)
        st["coupled"] = truck.couple_trailer(trailer)
        jobs.assign_bay(bay)
        st["bay"] = bay
    elif name == "entregada":
        truck.uncouple_trailer(True)
    elif name == "entregada_zoom":
        pc.zoom_step(4)
    elif name == "cobrada":
        pc.zoom_step(-4)
        st["paid"] = jobs.complete_job()
    elif name == "entrando":
        pc.toggle_clipboard()                  # se guarda; se vuelve a sacar en step()
    elif name == "mundo_zoom":
        pc.toggle_clipboard()                  # guardada
        st["fov0"] = pc.player_camera_manager.get_fov_angle()
        pc.zoom_step(4)


def step():
    if st["phase"] == "start":
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        st["phase"] = "play"
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["frames"] += 1
    if not st["ready"]:
        if st["frames"] < 90:
            return
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        pc.toggle_clipboard()
        unreal.SystemLibrary.execute_console_command(w, "r.SetRes 1600x900w")
        st["ready"], st["frames"] = True, 0
        return
    shots = ["tabla_vacia", "emitida", "en_viaje", "entregada", "entregada_zoom", "cobrada", "entrando", "mundo_zoom"]
    if st["k"] >= len(shots):
        ok = all(st["checks"])
        done(f"WAYBILL_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if ok else 'FALLA'}")
        return
    name = shots[st["k"]]
    jobs = unreal.JobSubsystem.get(w)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    settle = SETTLE + 6 if name == "entrando" else SETTLE
    if st["frames"] == 1:
        prepare(w, name)
    if name == "entrando" and st["frames"] == SETTLE:
        pc.toggle_clipboard()                  # sale de nuevo: la foto es 6 cuadros después
    if st["frames"] == settle:
        job = jobs.get_active_job()
        bill = job.get_editor_property("waybill")
        stage = jobs.get_stage()
        detail = (f"etapa {stage}, carta N° {bill.get_editor_property('number')}, emitida {bill.get_editor_property('issued')}, "
                  f"hasta {bill.get_editor_property('deadline')}, recibida '{bill.get_editor_property('received')}'")
        expected = {"tabla_vacia": unreal.JobStage.NONE, "emitida": unreal.JobStage.PICK_UP, "en_viaje": unreal.JobStage.IN_TRANSIT,
                    "entregada": unreal.JobStage.DELIVERED, "entregada_zoom": unreal.JobStage.DELIVERED,
                    "cobrada": unreal.JobStage.NONE, "entrando": unreal.JobStage.NONE, "mundo_zoom": unreal.JobStage.NONE}[name]
        ok = stage == expected
        if name == "emitida":
            ok = ok and bill.get_editor_property("number") == 1 and bill.get_editor_property("issued") != ""
        if name == "entregada":
            ok = ok and BAY_LABEL in str(bill.get_editor_property("received"))
        if name == "cobrada":
            detail += f", cobró {st['paid']}"
        if name == "mundo_zoom":
            fov = pc.player_camera_manager.get_fov_angle()
            ok = ok and fov < st["fov0"] * 0.8 and not pc.is_clipboard_open()
            detail += f", FOV {st['fov0']:.1f} -> {fov:.1f}"
        if name == "entrando":
            ok = ok and pc.is_clipboard_open()
        check(name, ok, detail)
        unreal.SystemLibrary.execute_console_command(w, "shot showui")
    elif st["frames"] >= settle + 20:
        st["k"] += 1
        st["frames"] = 0


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
