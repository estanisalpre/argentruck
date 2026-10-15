"""Prueba de la ESCALERA del tiempo (sin jugar): en Simulate in Editor acelera el reloj
(ArgenTruck.Escala 20000: ~5 días de juego por minuto real) durante 40 s y registra cada cambio
de tiempo. Después revisa el log: ningún cambio puede saltar más de un escalón
(Soleado <-> Nublado <-> Tapado <-> Lluvia <-> Tormenta).
Salida: LADDER_RESULT con la secuencia y si hubo saltos.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_weather_ladder.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
ORDER = {"SUNNY": 0, "CLOUDY": 1, "OVERCAST": 2, "RAIN": 3, "STORM": 4}
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"started": False, "t": 0.0, "handle": None, "seq": [], "last": None}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    if not st["started"]:
        st["started"] = True
        level_editor.editor_play_simulate()
        return
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        return
    st["t"] += delta
    weather = next(a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                   if a.get_class().get_name() == "WeatherSystem")
    if st["last"] is None:
        unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.ClimaInfo")
        unreal.SystemLibrary.execute_console_command(w, "ArgenTruck.Escala 20000")
    kind = str(weather.get_weather()).split(".")[-1].split(":")[0]
    if kind != st["last"]:
        st["seq"].append(kind)
        st["last"] = kind
    if st["t"] > 40.0:
        steps = [ORDER[k] for k in st["seq"]]
        jumps = sum(1 for a, b in zip(steps, steps[1:]) if abs(a - b) > 1)
        counts = {k: st["seq"].count(k) for k in ORDER}
        finish(f"LADDER_RESULT {len(st['seq'])} estados, saltos de más de un escalón: {jumps}, visitas {counts} | "
               f"secuencia: {' > '.join(st['seq'][:40])} -> {'OK' if jumps == 0 and len(st['seq']) > 5 else 'FALLA'}")


if not level_editor.load_level(MAP_PATH):
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
