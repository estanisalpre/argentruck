"""PLAYÓN DE ACOPLADOS en el mapa de prueba 2 (L_Proto_Depot, "ArgenTruck.Mapa 2"; D-068), para mirarlos jugando.

Un playón de hormigón de 80 x 105 m al sur de la ruta, enfrente de la manzana de la ciudad (el inicio "Ciudad"
está al norte, a ~70 m), con un BP_AcopladoCerealero por cada combinación de DT_TrailerPaints, uno al lado del
otro, mirando a la ruta (la lanza hacia el norte), sueltos y frenados. Delante de cada uno, un cartel con su
número y sus colores. Ejemplo: "3 - Amarillo con lona verde".
Todos con el nombre de prueba "TRANSPORTE ARGENTRUCK" (el que pondrá el jugador, a futuro).

Re-ejecutable: borra lo que armó antes (carpeta "Showroom" del mapa) y lo rehace.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_trailer_showroom.py --gui
Salida: SHOWROOM ... y SHOWROOM_DONE.
"""
import csv
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blockout_tools import M, box, remove_folders, text  # noqa: E402

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
BP_PATH = "/Game/ArgenTruck/Vehicles/Trailers/AcopladoCerealero/BP_AcopladoCerealero"
PAINTS = "/Game/ArgenTruck/Data/Vehicles/DT_TrailerPaints"
FOLDER = "Showroom"
CONCRETE = "/Game/ArgenTruck/World/Materials/MI_Region_Concrete"   # pack CitySample (si no está: grilla gris)
GRID = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray.MI_PrototypeGrid_Gray"
OWNER_TEXT = "TRANSPORTE ARGENTRUCK"

# Playón (metros): centro y tamaño; la ruta del mapa va por y = 0 (banquina hasta y = -6,15).
LOT_CENTER = (-900.0, -60.0)
LOT_SIZE = (80.0, 105.0)
ROW_Y = -30.0          # el plato de cada acoplado (la caja va 7,7 m hacia el sur, la lanza 2,85 m al norte)
SPACING = 6.0          # entre acoplados (2,6 m de ancho: quedan 3,4 m para caminar entre ellos)

eal = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def fail(msg):
    unreal.log_error("SHOWROOM_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir L_Proto_Depot")
bp = eal.load_asset(BP_PATH)
table = eal.load_asset(PAINTS)
if bp is None or table is None:
    fail("faltan BP_AcopladoCerealero o DT_TrailerPaints: correr setup_acoplado_cerealero.py")
removed = remove_folders([FOLDER])
unreal.log(f"SHOWROOM: {removed} actores viejos borrados")

# Playón: losa de 20 cm (la cara de arriba a 2 cm sobre el piso del mapa, que está en z = 0).
material = CONCRETE if eal.does_asset_exist(CONCRETE) else GRID
box("Showroom_Lot", FOLDER, LOT_CENTER, (LOT_SIZE[0], LOT_SIZE[1], 0.2), material, z_base=-0.18)
text("Showroom_Title", FOLDER, "PLAYÓN DE ACOPLADOS", (LOT_CENTER[0], LOT_CENTER[1] + LOT_SIZE[1] / 2 - 4.0, 0.05),
     120.0, unreal.Color(r=255, g=255, b=255, a=255), yaw=90.0)

rows = [str(r) for r in unreal.DataTableFunctionLibrary.get_data_table_row_names(table)]
# Nombres para los carteles, del CSV (la tabla los devuelve como NSLOCTEXT(...)). Ejemplo: "Rojo con lona azul".
with open(os.path.join(unreal.Paths.project_dir(), "SourceArt", "Data", "Vehicles", "DT_TrailerPaints.csv"), encoding="utf-8") as fh:
    display_by_row = {r["---"]: r["DisplayName"] for r in csv.DictReader(fh)}
names = [display_by_row.get(r, r) for r in rows]
first_x = LOT_CENTER[0] - SPACING * (len(rows) - 1) / 2
for i, (row, display) in enumerate(zip(rows, names)):
    x = first_x + i * SPACING
    # Mirando al norte (+Y): giro de 90°. Origen = el piso bajo el plato, 5 cm arriba del playón.
    trailer = actors.spawn_actor_from_object(bp, unreal.Vector(M(x), M(ROW_Y), 7.0), unreal.Rotator(0.0, 0.0, 90.0))
    if trailer is None:
        fail(f"no se pudo poner el acoplado {row}")
    trailer.set_actor_label(f"Acoplado_{i + 1:02d}_{row}")
    trailer.set_folder_path(FOLDER)
    # Colores y nombre: quedan guardados en el mapa (y se vuelven a aplicar al empezar).
    trailer.set_look(row, unreal.Text(OWNER_TEXT))
    # Cartel delante de la lanza, a la altura de la vista, para leerlo llegando desde la ruta (mira al norte).
    text(f"Showroom_Label_{i + 1:02d}", FOLDER, f"{i + 1} - {display}", (x, ROW_Y + 4.5, 1.2), 25.0,
         unreal.Color(r=255, g=230, b=120, a=255), yaw=90.0)
    unreal.log(f"SHOWROOM: {i + 1:2d} {row:22s} en x = {x:.1f} m")

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log(f"SHOWROOM_DONE {len(rows)} acoplados en el playón de L_Proto_Depot")
unreal.SystemLibrary.quit_editor()
