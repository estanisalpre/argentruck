"""Prueba automática de la DÁRSENA de descarga (sin jugar).

En Simulate in Editor toma el semi más pesado de la playa y lo "teletransporta" a la Puerta
A5 del acopio en varias posiciones; en cada una espera a que se asiente y pregunta a la
dársena si está bien estacionado (ADeliveryBay::IsTrailerParked):
  bien      -> perno rey en su lugar, derecho          -> se espera True
  corrido   -> 40 cm al costado (dentro del margen)    -> se espera True
  afuera    -> 1 m al costado (pisa la dársena vecina) -> se espera False
  torcido   -> girado 8°                               -> se espera False
  corto     -> 2 m hacia afuera (la cola no entra)     -> se espera False

Salida: DELIVERY ... y DELIVERY_RESULT OK / FALLA.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_delivery.py --gui-tick
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
BAY_LABEL = "Puerta A5"
KINGPIN_Y = -8200.0     # = setup_destination.py (cm)
# (nombre, corrimiento en x cm, corrimiento en y cm, giro °, resultado esperado)
CASES = [("bien", 0, 0, 0, True), ("corrido", 40, 0, 0, True), ("afuera", 100, 0, 0, False),
         ("torcido", 0, 0, 8, False), ("corto", 0, 200, 0, False)]
SETTLE = 2.5            # segundos para asentarse en cada posición

level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"t": 0.0, "started": False, "done": False, "handle": None, "case": -1, "case_t": 0.0,
      "bay": None, "trailer": None, "results": []}


def finish(text):
    unreal.log(text)
    unreal.unregister_slate_post_tick_callback(st["handle"])
    level_editor.editor_request_end_play()
    unreal.SystemLibrary.quit_editor()


def place(case):
    name, dx, dy, yaw, _ = case
    bay = st["bay"]
    x = bay.get_actor_location().x + dx
    st["trailer"].set_actor_location_and_rotation(unreal.Vector(x, KINGPIN_Y + dy, 20.0),
                                                  unreal.Rotator(0.0, 0.0, 90.0 + yaw), False, True)


def tick(delta):
    if st["done"]:
        return
    if not st["started"]:
        st["started"] = True
        level_editor.editor_play_simulate()
        return
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if world is None:
        return
    st["t"] += delta
    if st["bay"] is None:
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            cls = a.get_class().get_name()
            if cls == "BP_DeliveryBay_C" and str(a.get_editor_property("bay_label")) == BAY_LABEL:
                st["bay"] = a
            elif cls == "BP_TrailerMule_C":
                if st["trailer"] is None or a.get_editor_property("mesh").get_mass() > st["trailer"].get_editor_property("mesh").get_mass():
                    st["trailer"] = a
        if st["bay"] is None or st["trailer"] is None:
            st["done"] = True
            finish("DELIVERY_RESULT ERROR: falta la dársena o un semi (¿corriste setup_destination.py?)")
            return
    if st["t"] < 1.0:
        return
    if st["case"] < 0 or st["t"] - st["case_t"] >= SETTLE:
        if st["case"] >= 0:
            case = CASES[st["case"]]
            got = st["bay"].is_trailer_parked(st["trailer"])
            loc = st["trailer"].get_actor_location()
            st["results"].append(got == case[4])
            unreal.log(f"DELIVERY {case[0]}: estacionado {got} (esperado {case[4]}), "
                       f"semi en ({loc.x:.0f}, {loc.y:.0f}, {loc.z:.0f}) yaw {st['trailer'].get_actor_rotation().yaw:.1f}")
        st["case"] += 1
        st["case_t"] = st["t"]
        if st["case"] >= len(CASES):
            st["done"] = True
            ok = all(st["results"])
            finish(f"DELIVERY_RESULT {sum(st['results'])}/{len(CASES)} casos como se esperaba -> {'OK' if ok else 'FALLA'}")
            return
        place(CASES[st["case"]])


if not level_editor.load_level(MAP_PATH):
    unreal.log_error("DELIVERY_RESULT ERROR: no se pudo abrir el mapa")
    unreal.SystemLibrary.quit_editor()
else:
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
