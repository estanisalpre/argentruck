"""Importa la mula del semirremolque (SourceArt/.../SKM_TrailerMule.fbx) y verifica.

Crea en /Game/ArgenTruck/Vehicles/Trailers/Mule/: SKM_TrailerMule, SK_TrailerMule y
MI_TrailerMule_*. Verifica medidas (13,54 m x 4,10 m, apoyado en z = 0) y los 7 huesos
(root en el perno rey, ruedas del tridem; lado izquierdo = -Y), con escala 1 y rotación 0.
Lógica común: vehicle_import_tools.py.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/import_trailer_mule.py --gui
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import import_vehicle  # noqa: E402

DEST = "/Game/ArgenTruck/Vehicles/Trailers/Mule"
FBX = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trailers", "Mule", "SKM_TrailerMule.fbx")
EXPECTED_BONES = {"root": (0.0, 0.0, 0.0)}
for i, x in enumerate((-828.0, -959.0, -1090.0), start=1):
    EXPECTED_BONES[f"wheel_{i}l"] = (x, -91.0, 52.2)   # izquierda = -Y en Unreal
    EXPECTED_BONES[f"wheel_{i}r"] = (x, 91.0, 52.2)
EXPECTED_BONES["legs"] = (-220.0, 0.0, 120.0)   # patas de apoyo

try:
    # Alto 425: de -15 cm (pie de las patas, bajo el piso con el semi nivelado) a 410.
    import_vehicle(FBX, DEST, "TrailerMule", 1354.0, 425.0, EXPECTED_BONES,
                   log=lambda m: unreal.log(f"TRAILERIMPORT: {m}"), expected_min_z=-15.0)
    unreal.log("TRAILERIMPORT_DONE")
except RuntimeError as error:
    unreal.log_error(f"TRAILERIMPORT_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
