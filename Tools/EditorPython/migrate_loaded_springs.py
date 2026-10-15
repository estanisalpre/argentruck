"""Migración Fase 4: resortes para llevar CARGA (semis de 25 a 33 t).

Con la carga, el tridem del semi (720 N/cm) y el eje trasero del tractor (2200 N/cm) hacían
tope: el piso del semi se apoyaba en el chasis del tractor y el camión no lo podía arrastrar.
Cuenta (semi de 33 t): ~20 t sobre el tridem -> ~33.000 N por rueda; ~13 t sobre la quinta
rueda -> ~81.000 N por rueda trasera del tractor. Con 2700 y 6000 N/cm se hunden ~12-14 cm,
dentro de los 20 cm de recorrido.

Cambia el eje del DA_Trailer_Mule y el eje trasero del DA_Truck_Mule y los copia a las ruedas.
Argumentos opcionales para probar otros valores: --trailer 2700 --rear 6000

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/migrate_loaded_springs.py
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_spec_tools import apply_spec_to_vehicle  # noqa: E402

eal = unreal.EditorAssetLibrary


def arg(name, default):
    """Ejemplo: arg("--rear", 6000.0) con "--rear 6500" en la línea de comandos -> 6500.0."""
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


TRAILER_SPRING = arg("--trailer", 2700.0)
REAR_SPRING = arg("--rear", 6000.0)

# (Data Asset, propiedad del eje, valor nuevo, Blueprint al que se le copian las ruedas)
CHANGES = [
    ("/Game/ArgenTruck/Data/Vehicles/DA_Trailer_Mule", "axle", TRAILER_SPRING,
     "/Game/ArgenTruck/Vehicles/Trailers/Mule/BP_TrailerMule"),
    ("/Game/ArgenTruck/Data/Vehicles/DA_Truck_Mule", "rear_axle", REAR_SPRING,
     "/Game/ArgenTruck/Vehicles/Trucks/Mule/BP_TruckMule"),
]

for spec_path, axle_prop, rate, bp_path in CHANGES:
    spec = eal.load_asset(spec_path)
    bp = eal.load_asset(bp_path)
    if spec is None or bp is None:
        unreal.log_error(f"SPRINGS_ABORT: falta {spec_path} o {bp_path}")
        raise SystemExit(1)
    axle = spec.get_editor_property(axle_prop)  # copia del struct: hay que volver a asignarla
    old = axle.get_editor_property("spring_rate")
    axle.set_editor_property("spring_rate", rate)
    spec.modify()
    spec.set_editor_property(axle_prop, axle)
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    unreal.log(f"SPRINGS: {spec.get_name()}.{axle_prop} resorte {old:.0f} -> {rate:.0f} N/cm")
    for line in apply_spec_to_vehicle(bp):
        unreal.log(f"SPRINGS: {bp.get_name()}: {line}")

unreal.log("SPRINGS_DONE")
