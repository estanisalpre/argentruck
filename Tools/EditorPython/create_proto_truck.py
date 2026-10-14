"""Crea BP_TruckProto (camión provisional de cajas) y lo estaciona en L_Proto_Depot.

Es un hijo de ATruckVehicle (C++). El script:
  1. Crea el Blueprint y le agrega las cajas visuales (cabina, chasis, ruedas, tanque...).
  2. Ubica los puntos funcionales heredados de C++: puerta, asiento, bajada y cámaras.
  3. Lo coloca en la playa de estacionamiento, con la puerta del conductor mirando al jugador.
  4. Verifica, leyendo la instancia colocada, que las posiciones quedaron guardadas.

Medidas de un tractor 4x2 típico (metros): largo 6,5 · ancho 2,5 · alto 3,9 · entre ejes 3,8 ·
ruedas de 1 m de diámetro. Volante a la izquierda: en Argentina se circula por la derecha.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/create_proto_truck.py --gui
No sobrescribe: si el Blueprint ya existe, aborta.

Ejes del camión: X = adelante, Y = derecha, Z = arriba. Origen = piso, centro del camión.
Unidades: los valores se escriben en metros y se convierten con M().
"""
import unreal

BP_DIR = "/Game/ArgenTruck/Vehicles/Trucks/Proto"
BP_NAME = "BP_TruckProto"
BP_PATH = f"{BP_DIR}/{BP_NAME}"
PARENT_CLASS = "/Script/ArgenTruck.TruckVehicle"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"

CUBE = "/Engine/BasicShapes/Cube.Cube"              # 1 m de lado, pivote centrado
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"  # 1 m de diámetro y alto, eje Z, centrado
MAT_BODY = "/Game/LevelPrototyping/Materials/MI_DefaultColorway.MI_DefaultColorway"
MAT_DARK = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark.MI_PrototypeGrid_TopDark"
MAT_GRAY = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray.MI_PrototypeGrid_Gray"

# Dónde se estaciona (metros). El jugador aparece en (-20, 35) mirando a +Y:
# con el camión mirando a +X, su lado izquierdo (puerta del conductor) queda de frente.
TRUCK_LOCATION = (-16.0, 43.0, 0.0)
TRUCK_YAW = 0.0


def M(meters):
    return meters * 100.0


def V(xyz_m):
    return unreal.Vector(M(xyz_m[0]), M(xyz_m[1]), M(xyz_m[2]))


# Cajas visuales: (nombre, malla, centro (m), tamaño (m), rotación (pitch, yaw, roll), material, colisiona)
# Para cilindros, tamaño = (diámetro, diámetro, largo) antes de rotar.
# Rueda: roll 90 acuesta el cilindro para que su eje quede a lo ancho (Y).
WHEEL_ROT = (0.0, 0.0, 90.0)
PARTS = [
    ("Cab",           CUBE,     (2.10,  0.00, 2.65), (2.30, 2.50, 2.50), (0, 0, 0), MAT_BODY, True),
    ("Bumper",        CUBE,     (3.15,  0.00, 0.85), (0.20, 2.50, 0.50), (0, 0, 0), MAT_DARK, True),
    ("Chassis",       CUBE,     (-0.20, 0.00, 0.95), (6.00, 0.90, 0.30), (0, 0, 0), MAT_DARK, True),
    ("FifthWheel",    CUBE,     (-1.95, 0.00, 1.17), (0.90, 0.90, 0.15), (0, 0, 0), MAT_GRAY, True),
    ("DoorStep",      CUBE,     (2.05, -1.15, 0.60), (0.60, 0.30, 0.10), (0, 0, 0), MAT_GRAY, True),
    # Tanque de combustible bajo la puerta, acostado a lo largo (pitch 90 lleva el eje a X).
    ("FuelTank",      CYLINDER, (0.40, -0.95, 0.80), (0.60, 0.60, 1.20), (90, 0, 0), MAT_GRAY, True),
    ("Wheel_FL",      CYLINDER, (1.85, -1.10, 0.50), (1.00, 1.00, 0.30), WHEEL_ROT, MAT_DARK, True),
    ("Wheel_FR",      CYLINDER, (1.85,  1.10, 0.50), (1.00, 1.00, 0.30), WHEEL_ROT, MAT_DARK, True),
    ("Wheel_RL",      CYLINDER, (-1.95, -0.95, 0.50), (1.00, 1.00, 0.60), WHEEL_ROT, MAT_DARK, True),
    ("Wheel_RR",      CYLINDER, (-1.95,  0.95, 0.50), (1.00, 1.00, 0.60), WHEEL_ROT, MAT_DARK, True),
    # Referencias dentro de la cabina, para ubicarse en la vista de cabina (sin colisión).
    ("Dashboard",     CUBE,     (3.00,  0.00, 2.25), (0.30, 2.40, 0.40), (0, 0, 0), MAT_DARK, False),
    ("SteeringWheel", CYLINDER, (2.65, -0.62, 2.45), (0.45, 0.45, 0.05), (-60, 0, 0), MAT_GRAY, False),
]

# Puntos funcionales (componentes creados en C++): ubicación relativa en metros.
DOOR_CENTER = (2.05, -1.32, 2.45)    # sobresale 7 cm del lateral de la cabina (y = -1,25)
DOOR_HALF_SIZE = (0.55, 0.10, 0.95)  # la puerta mide ~1,1 m de ancho y 1,9 m de alto
DRIVER_SEAT = (2.05, -0.62, 2.30)
CABIN_CAMERA = (0.10, 0.00, 0.55)    # relativa al asiento: ojos a ~2,85 m del piso
EXIT_POINT = (2.05, -2.00, 0.00)     # pies del personaje al bajar (a nivel del piso)
EXTERIOR_ARM = (0.0, 0.0, 3.0)
EXTERIOR_ARM_LENGTH = 14.0

eal = unreal.EditorAssetLibrary
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def finish():
    unreal.SystemLibrary.quit_editor()


def fail(msg):
    unreal.log_error("PROTOTRUCK_ABORT: " + msg)
    finish()
    raise SystemExit(1)


def find_handle(handles, name):
    """Busca un componente del Blueprint por nombre. Ejemplo: find_handle(h, "Root")."""
    for handle in handles:
        if str(lib.get_variable_name(lib.get_data(handle))) == name:
            return handle
    return None


# --- 1. Blueprint hijo de ATruckVehicle ---
if eal.does_asset_exist(BP_PATH):
    fail(f"{BP_PATH} ya existe; borralo a mano si querés regenerarlo")

parent = unreal.load_class(None, PARENT_CLASS)
if parent is None:
    fail(f"no existe {PARENT_CLASS}: ¿se compiló el C++?")

factory = unreal.BlueprintFactory()
factory.set_editor_property("parent_class", parent)
bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(BP_NAME, BP_DIR, unreal.Blueprint, factory)
if bp is None:
    fail("no se pudo crear el Blueprint")

# --- 2. Cajas visuales (componentes agregados en el Blueprint) ---
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
root_handle = find_handle(handles, "Root")
if root_handle is None:
    fail("no se encontró el componente Root heredado")

for name, mesh, center, size, rot, material, collides in PARTS:
    params = unreal.AddNewSubobjectParams(parent_handle=root_handle,
                                          new_class=unreal.StaticMeshComponent,
                                          blueprint_context=bp)
    handle, reason = subsystem.add_new_subobject(params)
    if not lib.is_handle_valid(handle):
        fail(f"no se pudo agregar {name}: {reason}")
    subsystem.rename_subobject(handle, unreal.Text(name))
    comp = lib.get_object(lib.get_data(handle))
    comp.set_editor_property("static_mesh", eal.load_asset(mesh))
    comp.set_editor_property("relative_location", V(center))
    comp.set_editor_property("relative_rotation", unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    comp.set_editor_property("relative_scale3d", unreal.Vector(*size))
    comp.set_material(0, eal.load_asset(material))
    if not collides:
        comp.set_collision_profile_name("NoCollision")

unreal.BlueprintEditorLibrary.compile_blueprint(bp)

# --- 3. Puntos funcionales heredados de C++ (se editan en el objeto por defecto) ---
cdo = unreal.get_default_object(bp.generated_class())
door = cdo.get_editor_property("door_interaction")
door.set_editor_property("relative_location", V(DOOR_CENTER))
door.set_editor_property("box_extent", V(DOOR_HALF_SIZE))
cdo.get_editor_property("driver_seat").set_editor_property("relative_location", V(DRIVER_SEAT))
cdo.get_editor_property("cabin_camera").set_editor_property("relative_location", V(CABIN_CAMERA))
cdo.get_editor_property("exit_point").set_editor_property("relative_location", V(EXIT_POINT))
arm = cdo.get_editor_property("exterior_spring_arm")
arm.set_editor_property("relative_location", V(EXTERIOR_ARM))
arm.set_editor_property("target_arm_length", M(EXTERIOR_ARM_LENGTH))

bp.modify()
if not eal.save_asset(BP_PATH, only_if_is_dirty=False):
    fail("no se pudo guardar el Blueprint")

# --- 4. Estacionarlo en el mapa de pruebas ---
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")

truck = actors.spawn_actor_from_class(bp.generated_class(), V(TRUCK_LOCATION),
                                      unreal.Rotator(pitch=0, yaw=TRUCK_YAW, roll=0))
truck.set_actor_label("Truck_Proto")
truck.set_folder_path("Gameplay/Vehicles")

# --- 5. Verificación: lo que tiene la instancia colocada es lo que quedó guardado ---
expected = {"DoorInteraction": DOOR_CENTER, "DriverSeat": DRIVER_SEAT, "ExitPoint": EXIT_POINT, "Cab": PARTS[0][2]}
for comp in truck.get_components_by_class(unreal.SceneComponent):
    name = comp.get_name()
    if name in expected:
        got = comp.get_editor_property("relative_location")
        want = V(expected[name])
        if max(abs(got.x - want.x), abs(got.y - want.y), abs(got.z - want.z)) > 1.0:
            fail(f"{name} quedó en {got}, se esperaba {want}")
        unreal.log(f"PROTOTRUCK: {name} OK en {got}")
        expected.pop(name)
if expected:
    fail(f"componentes no encontrados en la instancia: {list(expected)}")

if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")

unreal.log("PROTOTRUCK_DONE")
finish()
