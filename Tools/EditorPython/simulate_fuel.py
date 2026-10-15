"""Prueba automática del GASOIL (sin jugar), en Simulate in Editor.

  1. Ralentí 3 s        -> consumo ~2,5 L/h (Spec->Fuel.IdleLitersPerHour).
  2. Acelera (0,7) 8 s  -> consumo de decenas de L/h y litros gastados coherentes.
  3. Casi vacío         -> con 0,02 L el motor se apaga solo y no vuelve a arrancar.
  4. Surtidor           -> camión al lado de la isla 1, $1.000.000 en la billetera, 100 L: el
                           playero carga ~2,5 L/s y cobra litros x precio.
Salida: FUEL ... y FUEL_RESULT OK / FALLA.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_fuel.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"t": 0.0, "phase": "init", "phase_t": 0.0, "handle": None, "started": False, "done": False, "checks": [], "data": {}}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"FUEL {name}: {detail} -> {'bien' if ok else 'MAL'}")


def go(phase):
    st["phase"], st["phase_t"] = phase, 0.0


def tick(delta):
    if st["done"]:
        return
    if not st["started"]:
        st["started"] = True
        level_editor.editor_play_simulate()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    try:
        step(w, delta)
    except Exception as e:  # que un error no deje el editor abierto
        st["done"] = True
        finish(f"FUEL_RESULT ERROR: {e}")


def step(w, delta):
    st["t"] += delta
    st["phase_t"] += delta
    pawns = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Pawn)
    truck = next(a for a in pawns if a.get_class().get_name() == "BP_TruckMule_C")
    move = truck.get_editor_property("vehicle_movement_component")
    p, pt, d = st["phase"], st["phase_t"], st["data"]

    if p == "init" and pt > 1.0:
        move.set_requires_controller_for_inputs(False)
        move.set_use_automatic_gears(True)
        move.set_parked(False)
        move.set_handbrake_input(False)
        truck.set_fuel_liters(200.0)
        truck.start_engine()
        go("idle")
    elif p == "idle" and pt > 2.0 and "idle_flow" not in d:
        d["idle_flow"] = truck.get_fuel_flow_liters_per_hour()
        check("ralentí", 1.5 <= d["idle_flow"] <= 4.0, f"{d['idle_flow']:.2f} L/h")
        d["before_drive"] = truck.get_fuel_liters()
        go("drive")
    elif p == "drive":
        move.set_throttle_input(0.7)
        if pt > 4.0:
            d.setdefault("flows", []).append(truck.get_fuel_flow_liters_per_hour())
        if pt > 8.0:
            move.set_throttle_input(0.0)
            used = d["before_drive"] - truck.get_fuel_liters()
            avg = sum(d["flows"]) / len(d["flows"])
            check("acelerando", 15.0 <= avg <= 120.0 and used > 0.0,
                  f"consumo medio {avg:.1f} L/h, gastó {used * 1000:.1f} ml en 8 s, {move.get_forward_speed() * 0.036:.0f} km/h")
            truck.set_fuel_liters(0.02)
            move.set_throttle_input(0.7)
            go("empty")
    elif p == "empty" and pt > 3.0:
        move.set_throttle_input(0.0)
        move.set_brake_input(1.0)
        state = truck.get_engine_state()
        truck.start_engine()  # sin gasoil no tiene que arrancar
        check("sin gasoil", state == unreal.TruckEngineState.OFF and truck.get_engine_state() == unreal.TruckEngineState.OFF,
              f"motor {state}, después de intentar arrancar: {truck.get_engine_state()}, tanque {truck.get_fuel_liters():.3f} L")
        go("to_pump")
    elif p == "to_pump" and pt > 2.0:
        pump = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                    if a.get_class().get_name() == "BP_FuelPump_C" and a.get_actor_label() == "Station_Pump_1")
        loc = pump.get_actor_location()
        truck.set_actor_location_and_rotation(unreal.Vector(loc.x, loc.y - 600.0, 30.0), unreal.Rotator(0, 0, 0), False, True)
        move.set_parked(True)
        d["pump"] = pump
        go("settle_at_pump")
    elif p == "settle_at_pump" and pt > 2.0:   # que se asiente antes de cargar
        pump = d["pump"]
        truck.set_fuel_liters(100.0)
        wallet = unreal.WalletSubsystem.get(w)
        wallet.add_money(1000000 - wallet.get_money())
        result = pump.start_filling(truck)
        ok, reason = (result if isinstance(result, tuple) else (result, ""))
        d["money0"] = wallet.get_money()
        unreal.log(f"FUEL surtidor: empezó {ok} {reason}")
        go("filling")
    elif p == "filling" and pt > 4.0:
        wallet = unreal.WalletSubsystem.get(w)
        liters = truck.get_fuel_liters() - 100.0
        paid = d["money0"] - wallet.get_money()
        price = d["pump"].get_editor_property("price_per_liter")
        check("surtidor", 7.0 <= liters <= 13.0 and abs(paid - liters * price) <= price,
              f"cargó {liters:.1f} L en 4 s, cobró ${paid} (precio ${price}/L -> esperado ${liters * price:.0f})")
        st["done"] = True
        ok = all(st["checks"])
        finish(f"FUEL_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if ok else 'FALLA'}")


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("FUEL_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
