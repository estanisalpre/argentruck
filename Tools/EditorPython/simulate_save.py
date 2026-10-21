"""Prueba automática del GUARDADO (sin jugar): dos partidas seguidas con Play real (no Simulate,
porque sin jugador no se guarda).

  Partida 1: espera a que cargue, se suma $12.345 a la billetera, toma el contrato "Cemento",
             lleva el camión hasta su semi y lo engancha; para el Play -> debe guardarse al
             salir ("Partida guardada" en el log).
             Además mueve al jugador (a pie) 8 m, pone el reloj en el día 3 a las 21:00 y una tormenta.
  Partida 2: al empezar debe cargar: la misma plata, el camión donde quedó, el trabajo en
             viaje (InTransit) con el semi enganchado, el plazo casi igual y el jugador donde
             quedó a pie. Después lo sube al camión y para el Play.
  Partida 3: el jugador tiene que aparecer al volante.
Salida: SAVETEST ... y SAVETEST_RESULT OK / FALLA.

OJO: usa el archivo real Saved/SaveGames/Partida.sav. El script de shell que lo llama lo
respalda antes y lo restaura después (ver Tools/Scripts/test_save.sh).
Ejecutar con: Tools/Scripts/test_save.sh
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
EXTRA_MONEY = 12345
CONTRACT = "Cemento"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"phase": "start1", "t": 0.0, "handle": None, "money1": None, "truck1": None, "left1": None, "result": None}


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def wallet_of(w):
    return unreal.WalletSubsystem.get(w)


def truck(w):
    return next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn)
                 if a.get_class().get_name() == "BP_TruckMule_C"), None)


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step(delta)
    except Exception as e:  # sin esto, un error se repite cada cuadro y el editor queda abierto
        level_editor.editor_request_end_play()
        done(f"SAVETEST_RESULT ERROR: {e}")


def step(delta):
    st["t"] += delta
    w = world()
    p = st["phase"]
    if p == "start1":
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        st["phase"], st["t"] = "play1", 0.0
    elif p == "play1" and w is not None and st["t"] > 3.0:
        wallet = wallet_of(w)
        wallet.add_money(EXTRA_MONEY)
        # Trabajo: el semi más pesado de la playa es el de Cemento (26 t).
        trailers = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn)
                    if a.get_class().get_name() == "BP_TrailerMule_C"]
        trailer = max(trailers, key=lambda a: a.get_editor_property("mesh").get_mass())
        contract = unreal.CargoContract()
        contract.set_editor_property("time_limit_minutes", 25.0)
        contract.set_editor_property("destination_zone", "Acopio_Dock")
        unreal.JobSubsystem.get(w).accept_contract(CONTRACT, contract, trailer, unreal.GameplayStatics.get_time_seconds(w))
        tr = truck(w)
        fifth = tr.get_editor_property("fifth_wheel").get_world_location()
        kingpin = trailer.get_editor_property("kingpin_point").get_world_location()
        tr.set_actor_location(tr.get_actor_location() + unreal.Vector(kingpin.x - fifth.x + 10.0, kingpin.y - fifth.y, 0.0), False, True)
        st["coupled1"] = tr.couple_trailer(trailer)
        clock = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                     if a.get_class().get_name() == "DayNightCycle")
        clock.set_time(3, 21.0)
        next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
             if a.get_class().get_name() == "WeatherSystem").set_weather(unreal.WeatherKind.STORM, True)
        pawn = unreal.GameplayStatics.get_player_controller(w, 0).get_controlled_pawn()
        pawn.set_actor_location(pawn.get_actor_location() + unreal.Vector(800.0, 0.0, 0.0), False, True)
        st["money1"] = wallet.get_money()
        unreal.log(f"SAVETEST partida 1: plata {st['money1']}, enganchó {st['coupled1']}, etapa {unreal.JobSubsystem.get(w).get_stage()}")
        st["phase"], st["t"] = "settle1", 0.0
    elif p == "settle1" and st["t"] > 2.0:
        st["truck1"] = truck(w).get_actor_location()   # donde quedó al asentarse
        st["left1"] = unreal.JobSubsystem.get(w).get_seconds_left(unreal.GameplayStatics.get_time_seconds(w))
        st["player1"] = unreal.GameplayStatics.get_player_controller(w, 0).get_controlled_pawn().get_actor_location()
        level_editor.editor_request_end_play()
        st["phase"], st["t"] = "start2", 0.0
    elif p == "start2" and w is None and st["t"] > 2.0:
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        st["phase"], st["t"] = "play2", 0.0
    elif p == "play2" and w is not None and st["t"] > 3.0:
        money2 = wallet_of(w).get_money()
        tr = truck(w)
        loc2 = tr.get_actor_location()
        dist = ((loc2.x - st["truck1"].x) ** 2 + (loc2.y - st["truck1"].y) ** 2) ** 0.5
        jobs = unreal.JobSubsystem.get(w)
        stage = jobs.get_stage()
        coupled = tr.get_coupled_trailer() is not None
        left2 = jobs.get_seconds_left(unreal.GameplayStatics.get_time_seconds(w))
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        clock = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                     if a.get_class().get_name() == "DayNightCycle")
        weather = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                       if a.get_class().get_name() == "WeatherSystem").get_weather()
        clock_ok = clock.get_day() == 3 and 21.0 <= clock.get_hour() <= 21.1 and weather == unreal.WeatherKind.STORM
        p2 = pc.get_controlled_pawn().get_actor_location()
        player_dist = ((p2.x - st["player1"].x) ** 2 + (p2.y - st["player1"].y) ** 2) ** 0.5
        # El plazo sigue desde lo guardado: en la partida 2 pasaron ~3 s más.
        st["ok2"] = (money2 == st["money1"] and dist < 100.0 and stage == unreal.JobStage.IN_TRANSIT and coupled
                     and 0.0 <= st["left1"] - left2 <= 10.0 and player_dist < 100.0 and clock_ok)
        st["result"] = (f"plata {st['money1']} -> {money2}, camión a {dist:.0f} cm de donde quedó, "
                        f"etapa {stage}, semi enganchado {coupled}, plazo {st['left1']:.0f} -> {left2:.0f} s, "
                        f"jugador a pie a {player_dist:.0f} cm de donde quedó, reloj día {clock.get_day()} "
                        f"{clock.get_hour():.2f} h, clima {weather}")
        unreal.log("SAVETEST partida 2: " + st["result"])
        st["entered"] = pc.enter_vehicle(tr)
        st["phase"], st["t"] = "settle2", 0.0
    elif p == "settle2" and st["t"] > 1.0:
        level_editor.editor_request_end_play()
        st["phase"], st["t"] = "start3", 0.0
    elif p == "start3" and w is None and st["t"] > 2.0:
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        st["phase"], st["t"] = "play3", 0.0
    elif p == "play3" and w is not None and st["t"] > 3.0:
        pawn = unreal.GameplayStatics.get_player_controller(w, 0).get_controlled_pawn()
        in_truck = pawn is not None and pawn.get_class().get_name() == "BP_TruckMule_C"
        unreal.log(f"SAVETEST partida 3: subió en la partida 2 {st['entered']}, aparece al volante {in_truck}")
        ok = st["ok2"] and st["entered"] and in_truck
        st["result"] = f"SAVETEST_RESULT {st['result']}, aparece al volante {in_truck} -> {'OK' if ok else 'FALLA'}"
        level_editor.editor_request_end_play()
        st["phase"], st["t"] = "end", 0.0
    elif p == "end" and st["t"] > 2.0:
        done(st["result"])


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("SAVETEST_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
