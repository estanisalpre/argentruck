"""Prueba automática de DORMIR y del límite del café (sin jugar), con Play real. Correr con:
  Tools/Scripts/test_save.sh Tools/EditorPython/simulate_sleep.py SLEEP

  1. DA_DriverNeeds: cansancio 3,33 %/h (x1,5 manejando = 100 % en 2 h reales).
  2. Minimercado: se compran 4 cafés seguidos -> solo se venden 3.
  3. Cucheta (al volante): con 50 % de cansancio no deja; con 90/40/40 duerme y despierta con
     40/56/64; el plazo del trabajo baja ~2880 s (8 h de juego); el contador de cafés vuelve a 0.
  4. Hotel: con 85/50/50 cobra la noche y deja 0/0/0.
Salida: SLEEP ... y SLEEP_RESULT OK / FALLA.
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"phase": "start", "t": 0.0, "handle": None, "checks": [], "d": {}}


def check(name, ok, detail):
    st["checks"].append(bool(ok))
    unreal.log(f"SLEEP {name}: {detail} -> {'bien' if ok else 'MAL'}")


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step(delta)
    except Exception as e:
        done(f"SLEEP_RESULT ERROR: {e}")


def go(p):
    st["phase"], st["t"] = p, 0.0


def find(w, cls_name):
    return next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name() == cls_name)


def near(a, b, tol=1.0):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def step(delta):
    st["t"] += delta
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    p, t, d = st["phase"], st["t"], st["d"]
    if p == "start":
        unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "ArgenTruck.Menu 0")  # sin menú ni pantalla inicial (D-064)
        level_editor.editor_request_begin_play()
        go("init")
        return
    if w is None:
        return
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    driver = d.get("driver")
    if p == "init" and t > 2.0:
        driver = d["driver"] = pc.get_controlled_pawn()
        needs = driver.get_editor_property("needs")
        rate = needs.get_editor_property("spec").get_editor_property("fatigue_per_hour")
        check("ritmo", abs(rate - 3.333) < 0.01, f"cansancio {rate:.3f} %/h")
        # Minimercado: 4 cafés (el 5º producto).
        counter = find(w, "BP_ShopCounter_C")
        driver.set_actor_location(counter.get_actor_location() + unreal.Vector(0.0, -200.0, 100.0), False, True)
        wallet = unreal.WalletSubsystem.get(w)
        wallet.add_money(500000 - wallet.get_money())
        pc.open_shop(counter)
        bought = [pc.buy_shop_item(5) for _ in range(4)]
        check("3 cafés", bought == [True, True, True, False] and wallet.get_money() == 500000 - 3 * 2500,
              f"compras {bought}, plata {wallet.get_money()}, cafés {needs.get_consumed_since_rest('Cafe')}")
        go("bunk")
    elif p == "bunk" and t > 0.5:
        needs = driver.get_editor_property("needs")
        truck = find(w, "BP_TruckMule_C")
        pc.enter_vehicle(truck)
        needs.set_needs(50.0, 40.0, 40.0)
        refused = not pc.sleep_in_bunk()
        jobs = unreal.JobSubsystem.get(w)
        trailer = find(w, "BP_TrailerMule_C")
        contract = unreal.CargoContract()
        contract.set_editor_property("time_limit_minutes", 300.0)
        jobs.accept_contract("Cemento", contract, trailer, unreal.GameplayStatics.get_time_seconds(w))
        d["left0"] = jobs.get_seconds_left(unreal.GameplayStatics.get_time_seconds(w))
        needs.set_needs(90.0, 40.0, 40.0)
        slept = pc.sleep_in_bunk()
        check("cucheta acepta/rechaza", refused and slept, f"con 50 % rechazó {refused}, con 90 % durmió {slept}")
        go("bunk_wake")
    elif p == "bunk_wake" and t > 5.0:
        needs = driver.get_editor_property("needs")
        vals = (needs.get_fatigue(), needs.get_hunger(), needs.get_thirst())
        jobs = unreal.JobSubsystem.get(w)
        lost = d["left0"] - jobs.get_seconds_left(unreal.GameplayStatics.get_time_seconds(w))
        check("al despertar (cucheta)", near(vals, (40, 56, 64)) and 2880 <= lost <= 2895 and not pc.is_sleeping()
              and needs.get_consumed_since_rest("Cafe") == 0,
              f"necesidades {tuple(round(v, 1) for v in vals)} (esperado 40/56/64), plazo -{lost:.0f} s, "
              f"cafés {needs.get_consumed_since_rest('Cafe')}")
        # Hotel.
        needs.set_needs(85.0, 50.0, 50.0)
        wallet = unreal.WalletSubsystem.get(w)
        d["money_before_hotel"] = wallet.get_money()
        d["checked_in"] = find(w, "BP_HotelDesk_C").check_in(pc)
        go("hotel_wake")
    elif p == "hotel_wake" and t > 5.0:
        needs = driver.get_editor_property("needs")
        vals = (needs.get_fatigue(), needs.get_hunger(), needs.get_thirst())
        paid = d["money_before_hotel"] - unreal.WalletSubsystem.get(w).get_money()
        check("hotel", d["checked_in"] and near(vals, (0, 0, 0), 0.5) and paid == 45000,
              f"entró {d['checked_in']}, necesidades {tuple(round(v, 1) for v in vals)}, pagó ${paid}")
        ok = all(st["checks"])
        done(f"SLEEP_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if ok else 'FALLA'}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
