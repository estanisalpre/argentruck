"""Importa el acoplado cerealero de 4 ejes (D-068): la caja con el tándem y el tren delantero con la lanza.

Crea en /Game/ArgenTruck/Vehicles/Trailers/AcopladoCerealero/: SKM_AcopladoCerealero / SK_AcopladoCerealero /
MI_AcopladoCerealero_* y en .../AcopladoCerealero/Dolly/: SKM_AcopladoCerealeroDolly y lo suyo (carpeta aparte:
la importación toma "la" malla nueva de la carpeta). Medidas y huesos esperados: AcopladoCerealero_points.json
(lo escribe Tools/Blender/make_acoplado_cerealero.py).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/import_acoplado_cerealero.py --gui
No sobrescribe: si las mallas ya existen, aborta (ACCEREALIMPORT_ABORT). Para rehacer: reset_acoplado_cerealero.py.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import import_vehicle  # noqa: E402

NAME = "AcopladoCerealero"
DEST = f"/Game/ArgenTruck/Vehicles/Trailers/{NAME}"
FOLDER = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trailers", NAME)

try:
    with open(os.path.join(FOLDER, f"{NAME}_points.json"), encoding="utf-8") as fh:
        points = json.load(fh)
    for name, key, dest in ((NAME, "body", DEST), (f"{NAME}Dolly", "dolly", DEST + "/Dolly")):
        info = points[key]
        bones = {b: tuple(p) for b, p in info["bones"].items()}
        import_vehicle(os.path.join(FOLDER, f"SKM_{name}.fbx"), dest, name, info["length_cm"], info["height_cm"], bones,
                       log=lambda m, n=name: unreal.log(f"ACCEREALIMPORT: {n}: {m}"), expected_min_z=info["min_z_cm"])
    unreal.log("ACCEREALIMPORT_DONE")
except (RuntimeError, OSError, KeyError) as error:
    unreal.log_error(f"ACCEREALIMPORT_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
