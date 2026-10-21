"""Prueba (D-044): cargar una partida con el camión BAJO TIERRA (grabada antes de que el mapa tuviera
relieve) tiene que dejarlo sobre la superficie, sin caer. Usa la partida que haya en
Saved/SaveGames/Partida_L_BuenosAires.sav: RESPALDARLA ANTES en Saved/SaveBackup/ y devolverla
después (la prueba la pisa al salir; es la partida del usuario).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/check_underground_load.py --gui-tick
Salida: UNDERGROUND ... y UNDERGROUND_RESULT OK / FALLA.
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires"   # el mapa de la provincia (D-051)
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "t": 0.0, "handle": None}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    if not st["started"]:
        st["started"] = True
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["t"] += delta
    if st["t"] < 6.0:
        return
    try:
        truck = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn) if a.get_class().get_name() == "BP_TruckMule_C")
        loc = truck.get_actor_location()
        vz = truck.get_velocity().z
        hit = unreal.SystemLibrary.line_trace_single(w, loc + unreal.Vector(0, 0, 100), loc - unreal.Vector(0, 0, 400),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [truck], unreal.DrawDebugTrace.NONE, True)
        under = hit.to_tuple()[4] if hit else None
        gap = (loc.z - under.z) if under else 9999.0
        ok = gap < 300.0 and abs(vz) < 200.0
        done(f"UNDERGROUND_RESULT camión en Z {loc.z / 100:.1f} m, velocidad vertical {vz:.0f} cm/s, a {gap:.0f} cm del piso -> {'OK' if ok else 'FALLA'}")
    except Exception as e:
        done(f"UNDERGROUND_RESULT ERROR: {e}")


if level_editor.load_level(MAP_PATH):
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
else:
    unreal.SystemLibrary.quit_editor()
