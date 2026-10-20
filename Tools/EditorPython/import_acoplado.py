"""Importa el acoplado de 3 ejes (D-057): la caja con el tándem y el tren delantero con la lanza.

Crea en /Game/ArgenTruck/Vehicles/Trailers/Acoplado/: SKM_Acoplado / SK_Acoplado / MI_Acoplado_*
y en .../Acoplado/Dolly/: SKM_AcopladoDolly / SK_AcopladoDolly / MI_AcopladoDolly_* (carpeta aparte:
la importación toma "la" malla nueva de la carpeta). Las medidas y huesos esperados salen de
SourceArt/Vehicles/Trailers/Acoplado/Acoplado_points.json (lo escribe Tools/Blender/make_acoplado.py).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/import_acoplado.py --gui
No sobrescribe: si las mallas ya existen, aborta (ACOPLADOIMPORT_ABORT).
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import import_vehicle  # noqa: E402

DEST = "/Game/ArgenTruck/Vehicles/Trailers/Acoplado"
FOLDER = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trailers", "Acoplado")

try:
    with open(os.path.join(FOLDER, "Acoplado_points.json"), encoding="utf-8") as fh:
        points = json.load(fh)
    for name, key, dest in (("Acoplado", "body", DEST), ("AcopladoDolly", "dolly", DEST + "/Dolly")):
        info = points[key]
        bones = {b: tuple(p) for b, p in info["bones"].items()}
        import_vehicle(os.path.join(FOLDER, f"SKM_{name}.fbx"), dest, name, info["length_cm"], info["height_cm"], bones,
                       log=lambda m, n=name: unreal.log(f"ACOPLADOIMPORT: {n}: {m}"), expected_min_z=info["min_z_cm"])
    unreal.log("ACOPLADOIMPORT_DONE")
except (RuntimeError, OSError, KeyError) as error:
    unreal.log_error(f"ACOPLADOIMPORT_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
