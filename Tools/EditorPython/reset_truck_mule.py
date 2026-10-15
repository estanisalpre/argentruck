"""Borra la mula del camión y todo lo generado a partir de ella, para regenerarla desde cero.
(Lógica común en vehicle_import_tools.reset_vehicle.) El Data Asset DA_Truck_Mule (en
Data/Vehicles) NO se borra: guarda los ajustes del usuario.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/reset_truck_mule.py --gui
(o todo junto con Tools/Scripts/rebuild_truck_mule.sh)
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import reset_vehicle  # noqa: E402

try:
    reset_vehicle("/Game/ArgenTruck/Vehicles/Trucks/Mule", "BP_TruckMule_C",
                  "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot", log=lambda m: unreal.log(f"RESETMULE: {m}"))
    unreal.log("RESETMULE_DONE")
except RuntimeError as error:
    unreal.log_error(f"RESETMULE_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
