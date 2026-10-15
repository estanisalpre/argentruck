"""Borra la mula del semirremolque y lo generado a partir de ella, para regenerarla desde cero.
DA_Trailer_Mule (en Data/Vehicles) NO se borra: guarda los ajustes del usuario.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/reset_trailer_mule.py --gui
(o todo junto con Tools/Scripts/rebuild_trailer_mule.sh)
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import reset_vehicle  # noqa: E402

try:
    reset_vehicle("/Game/ArgenTruck/Vehicles/Trailers/Mule", "BP_TrailerMule_C",
                  "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot", log=lambda m: unreal.log(f"RESETTRAILER: {m}"))
    unreal.log("RESETTRAILER_DONE")
except RuntimeError as error:
    unreal.log_error(f"RESETTRAILER_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
