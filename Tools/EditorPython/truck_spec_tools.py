"""Funciones compartidas para aplicar un UTruckSpec (DA_Truck_*) a las ruedas de un camión.

Chaos lee suspensión, neumáticos y frenos de la CLASE de rueda (BP_*_Wheel*), no del Data
Asset. Este módulo copia los valores de FrontAxle / RearAxle del Spec a esas clases.
Rueda delantera = la que dobla (affected_by_steering); el resto, eje trasero.

Lo usan setup_truck_mule.py y apply_truck_spec.py (no se ejecuta solo).
"""
import unreal

eal = unreal.EditorAssetLibrary

# Propiedad del eje en UTruckSpec -> propiedad de la rueda de Chaos.
AXLE_TO_WHEEL = {
    "spring_rate": "spring_rate",
    "spring_preload": "spring_preload",
    "damping_ratio": "suspension_damping_ratio",
    "max_raise": "suspension_max_raise",
    "max_drop": "suspension_max_drop",
    "rollbar_scaling": "rollbar_scaling",
    "cornering_stiffness": "cornering_stiffness",
    "friction_multiplier": "friction_force_multiplier",
    "max_brake_torque": "max_brake_torque",
    "max_handbrake_torque": "max_hand_brake_torque",
    "max_steer_angle": "max_steer_angle",
}


def apply_spec_to_truck(truck_bp):
    """Copia los ejes del Spec de truck_bp a sus clases de rueda y las guarda.
    Devuelve una lista de textos con lo aplicado. Ejemplo: ["BP_TruckMule_WheelFront <- FrontAxle"]."""
    cdo = unreal.get_default_object(truck_bp.generated_class())
    spec = cdo.get_editor_property("spec")
    if spec is None:
        raise RuntimeError(f"{truck_bp.get_name()} no tiene Spec asignado")
    done = []
    seen = set()
    for setup in cdo.get_editor_property("vehicle_movement_component").get_editor_property("wheel_setups"):
        wheel_class = setup.get_editor_property("wheel_class")
        if wheel_class is None or wheel_class.get_path_name() in seen:
            continue
        seen.add(wheel_class.get_path_name())
        wheel = unreal.get_default_object(wheel_class)
        is_front = wheel.get_editor_property("affected_by_steering")
        axle = spec.get_editor_property("front_axle" if is_front else "rear_axle")
        for axle_prop, wheel_prop in AXLE_TO_WHEEL.items():
            wheel.set_editor_property(wheel_prop, axle.get_editor_property(axle_prop))
        wheel.set_editor_property("affected_by_handbrake", axle.get_editor_property("max_handbrake_torque") > 0)
        # Guardar el Blueprint de la rueda (la clase generada vive en el paquete del BP).
        wheel_bp_path = wheel_class.get_path_name().rsplit(".", 1)[0]
        wheel_bp = eal.load_asset(wheel_bp_path)
        wheel_bp.modify()
        eal.save_loaded_asset(wheel_bp, only_if_is_dirty=False)
        done.append(f"{wheel_bp.get_name()} <- {'FrontAxle' if is_front else 'RearAxle'}")
    return done
