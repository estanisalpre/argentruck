"""Prueba automática de las NECESIDADES del chofer (sin jugar), con Play real (el personaje
solo existe con jugador). Correr con Tools/Scripts/test_save.sh (respalda la partida real):
  Tools/Scripts/test_save.sh Tools/EditorPython/simulate_needs.py NEEDS

  1. El personaje tiene DA_DriverNeeds y arranca con los valores de partida nueva.
  2. En 10 s reales (= 100 s de juego) la sed sube ~0,56 puntos (20 %/h).
  3. Con el cansancio en 96 % llega un microsueño (ojos cerrados) en menos de 35 s.
  4. El mostrador del minimercado tiene sus productos.
Salida: NEEDS ... y NEEDS_RESULT OK / FALLA.
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"phase": "start", "t": 0.0, "handle": None, "checks": [], "d": {}}


def check(name, ok, detail):
    st["checks"].append(ok)
    unreal.log(f"NEEDS {name}: {detail} -> {'bien' if ok else 'MAL'}")


def done(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    try:
        step(delta)
    except Exception as e:
        done(f"NEEDS_RESULT ERROR: {e}")


def go(p):
    st["phase"], st["t"] = p, 0.0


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
    pawn = unreal.GameplayStatics.get_player_controller(w, 0).get_controlled_pawn()
    needs = pawn.get_editor_property("needs")
    if p == "init" and t > 2.0:
        spec = needs.get_editor_property("spec")
        check("spec", spec is not None, f"spec {spec.get_name() if spec else None}, cansancio {needs.get_fatigue():.1f}, "
              f"hambre {needs.get_hunger():.1f}, sed {needs.get_thirst():.1f}")
        d["thirst0"] = needs.get_thirst()
        go("rate")
    elif p == "rate" and t > 10.0:
        rise = needs.get_thirst() - d["thirst0"]
        check("ritmo", 0.4 <= rise <= 0.75, f"la sed subió {rise:.2f} puntos en {t:.1f} s (esperado ~0,56)")
        needs.set_needs(96.0, 30.0, 30.0)
        go("sleepy")
    elif p == "sleepy":
        d["max_eyes"] = max(d.get("max_eyes", 0.0), needs.get_eyes_closed())
        if needs.is_microsleeping():
            d["micro_at"] = d.get("micro_at", t)
        if t > 35.0 or ("micro_at" in d and t > d["micro_at"] + 3.0):
            check("microsueño", "micro_at" in d and d["max_eyes"] > 0.95,
                  f"microsueño a los {d.get('micro_at', -1):.1f} s, ojos cerrados máx {d['max_eyes']:.2f}")
            counter = next((a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                            if a.get_class().get_name() == "BP_ShopCounter_C"), None)
            items = counter.get_editor_property("items") if counter else None
            rows = unreal.DataTableFunctionLibrary.get_data_table_row_names(items) if items else []
            check("minimercado", len(rows) == 5, f"mostrador {counter is not None}, productos {[str(r) for r in rows]}")
            ok = all(st["checks"])
            done(f"NEEDS_RESULT {sum(st['checks'])}/{len(st['checks'])} -> {'OK' if ok else 'FALLA'}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
