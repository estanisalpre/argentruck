"""Importa la mula de física (SourceArt/.../SKM_TruckMule.fbx) y verifica que llegó bien.

Crea en /Game/ArgenTruck/Vehicles/Trucks/Mule/:
  SKM_TruckMule   malla esquelética
  SK_TruckMule    esqueleto (root, wheel_fl/fr/rl/rr, cab, steering_wheel)
  MI_TruckMule_*  instancias de material de las 6 ranuras (carrocería, vidrio, chasis,
                  cubierta, llanta, luces)

Verifica (y aborta con PHYSMULE_ABORT si algo no coincide):
  - escala: 6,07 m de largo y 3,90 m de alto, apoyada en el piso (z mínima = 0);
  - huesos en su lugar (lado del conductor en -Y), con escala 1 y rotación 0.
La lógica está en vehicle_import_tools.py (común a todos los vehículos). El Physics Asset
lo arma setup_truck_mule.py.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/import_truck_mule.py --gui
(--gui porque renombra assets). No sobrescribe: si SKM_TruckMule ya existe, aborta.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicle_import_tools import import_vehicle  # noqa: E402

DEST = "/Game/ArgenTruck/Vehicles/Trucks/Mule"
FBX = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trucks", "Mule", "SKM_TruckMule.fbx")

# Lo que debería medir (cm), según Tools/Blender/make_truck_mule.py.
EXPECTED_LENGTH = 607.0
EXPECTED_HEIGHT = 390.0
EXPECTED_BONES = {
    "root": (0.0, 0.0, 0.0),
    "wheel_fl": (185.0, -102.5, 52.2),   # delantera izquierda = lado conductor = -Y
    "wheel_fr": (185.0, 102.5, 52.2),
    "wheel_rl": (-185.0, -91.0, 52.2),
    "wheel_rr": (-185.0, 91.0, 52.2),
    "cab": (210.0, 0.0, 125.0),                 # pivote de la suspensión de cabina
    "steering_wheel": (288.0, -62.0, 242.0),    # volante, frente al conductor (-Y)
}

try:
    import_vehicle(FBX, DEST, "TruckMule", EXPECTED_LENGTH, EXPECTED_HEIGHT, EXPECTED_BONES,
                   log=lambda m: unreal.log(f"PHYSMULE: {m}"))
    unreal.log("PHYSMULE_DONE (verificar en una sesión nueva con Tools/EditorPython/check_truck_mule.py)")
except RuntimeError as error:
    unreal.log_error(f"PHYSMULE_ABORT: {error}")
unreal.SystemLibrary.quit_editor()
