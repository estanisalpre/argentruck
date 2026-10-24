"""Prueba del VIAJE ENTRE MAPAS (D-065) con Play real y el menú de verdad, en L_Proto_Depot:
pantalla inicial -> menú -> "Ir a pasear" -> jugando -> ArgenTruck.Mapa 2 -> pantalla de carga -> mapa abierto de nuevo
con "?Inicio=Ciudad?SinPartida" -> jugando, con el jugador junto a la manzana de prueba (PlayerStart "Ciudad").
Escribe TRAVEL <paso> y al final TRAVEL_RESULT OK/FALLA. Lo lanza Tools/Scripts/test_map_travel.sh (respalda Partida.sav).
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "frames": 0, "step": 0, "wait": 0, "handle": None, "world": None, "states": []}


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        if not st["started"]:
            st["started"] = True
            unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 1")
            level_editor.editor_request_begin_play()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        st["frames"] += 1
        st["wait"] += 1
        if st["frames"] > 30000:
            done(f"TRAVEL_RESULT FALLA: se pasó el tiempo en el paso {st['step']} (pantallas {st['states'][-8:]})")
            return
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        fe = pc.get_editor_property("front_end") if pc else None
        if fe is None:
            return
        s = fe.get_state_index()
        if not st["states"] or st["states"][-1] != s:
            st["states"].append(s)
        if st["step"] == 0 and s == 1 and st["wait"] > 60:
            unreal.log("TRAVEL 1 menú -> Ir a pasear")
            fe.go_driving()
            st["step"], st["wait"] = 1, 0
        elif st["step"] == 1 and s == 3 and st["wait"] > 120:
            pawn = pc.get_controlled_pawn()
            unreal.log(f"TRAVEL 2 jugando en {pawn.get_actor_location() if pawn else None}; ArgenTruck.Mapa 2")
            st["world"] = w.get_path_name()
            unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.Mapa 2", pc)
            st["step"], st["wait"] = 2, 0
        elif st["step"] == 2 and len(st["states"]) >= 6 and st["states"][-2:] == [2, 3]:
            # Se vuelve a abrir el MISMO mapa (con otras opciones): el nombre del mundo no cambia; se ve en las pantallas
            # (jugando -> carga del viaje -> carga del mapa nuevo -> jugando).
            unreal.log(f"TRAVEL 3 mapa nuevo abierto y cargado, pantalla {s}")
            st["step"], st["wait"] = 3, 0
        elif st["step"] == 3 and s == 3 and st["wait"] > 120:
            pawn = pc.get_controlled_pawn()
            loc = pawn.get_actor_location() if pawn else unreal.Vector(0, 0, 0)
            near = abs(loc.x - (-90000)) < 1500 and abs(loc.y - 4000) < 1500
            unreal.log(f"TRAVEL 4 jugando de nuevo en {loc} (manzana de prueba: {'sí' if near else 'NO'})")
            seq = st["states"]
            done(f"TRAVEL_RESULT {'OK' if near else 'FALLA'}: pantallas {seq}")
    except Exception as e:  # noqa: BLE001
        done(f"TRAVEL_RESULT FALLA: {e}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
