"""Aplica el Data Asset (UTruckSpec / UTrailerSpec) de CADA camión y semi del proyecto a sus
clases de rueda.

Correrlo después de editar FrontAxle / RearAxle de un DA_Truck_* en el editor (los valores de
chasis, motor, caja y volante se aplican solos al dar Play; los de los ejes, no).
Si se olvida, el camión avisa en el Output Log al empezar ("Rueda ... no coincide ...").

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/apply_truck_spec.py
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_truck  # noqa: E402

eal = unreal.EditorAssetLibrary
vehicle_classes = [unreal.load_class(None, "/Script/ArgenTruck.TruckVehicle"),
                   unreal.load_class(None, "/Script/ArgenTruck.TrailerVehicle")]
count = 0
for path in eal.list_assets("/Game/ArgenTruck/Vehicles", recursive=True):
    asset = eal.load_asset(path)
    if isinstance(asset, unreal.Blueprint) and any(
            unreal.MathLibrary.class_is_child_of(asset.generated_class(), c) for c in vehicle_classes):
        # Los camiones "base" (p. ej. BP_TruckBase, que solo trae los controles) no tienen Spec.
        if unreal.get_default_object(asset.generated_class()).get_editor_property("spec") is None:
            unreal.log(f"APPLYSPEC: {asset.get_name()}: sin Spec (camión base), se saltea")
            continue
        for line in apply_spec_to_truck(asset):
            unreal.log(f"APPLYSPEC: {asset.get_name()}: {line}")
        count += 1
unreal.log(f"APPLYSPEC_DONE vehículos: {count}")
