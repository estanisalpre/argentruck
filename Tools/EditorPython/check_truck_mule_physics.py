"""Verifica la etapa 2.2 leyendo DESDE EL DISCO (correr en una sesión nueva, sin --gui).

Comprueba: Physics Asset con un único cuerpo (caja en "root") asignado a la malla; ruedas;
BP_TruckMule con malla, masa, motor, caja y 4 ruedas; controles en IMC_Vehicle (incluido el
Negate de la A); el camión colocado en el mapa y el de cajas retirado.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/check_truck_mule_physics.py
"""
import unreal

MULE = "/Game/ArgenTruck/Vehicles/Trucks/Mule"
eal = unreal.EditorAssetLibrary
errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


skm = eal.load_asset(f"{MULE}/SKM_TruckMule")
phys = skm.get_editor_property("physics_asset")
check(phys is not None and phys.get_name() == "PHYS_TruckMule", f"physics_asset de la malla = {phys}")
if phys:
    names = [str(n) for n in unreal.VehicleSetupLibrary.get_body_bone_names(phys)]
    root = unreal.VehicleSetupLibrary.find_body_setup(phys, "root")
    boxes = len(root.get_editor_property("agg_geom").get_editor_property("box_elems")) if root else 0
    unreal.log(f"CHECKPHYS: cuerpos {names}, cajas en root {boxes}")
    check(names == ["root"] and boxes == 2, "el Physics Asset debería tener solo 'root' con dos cajas (cabina y chasis bajo)")

cdo = unreal.get_default_object(eal.load_asset(f"{MULE}/BP_TruckMule").generated_class())
mesh = cdo.get_editor_property("mesh").get_editor_property("skeletal_mesh_asset")
check(mesh is not None and mesh.get_name() == "SKM_TruckMule", f"malla del camión = {mesh}")
move = cdo.get_editor_property("vehicle_movement_component")
check(move.get_class().get_name() == "TruckMovementComponent", f"el movimiento es {move.get_class().get_name()}, no TruckMovementComponent")
setups = move.get_editor_property("wheel_setups")
spec = cdo.get_editor_property("spec")
check(spec is not None and spec.get_name() == "DA_Truck_Mule", f"Spec del camión = {spec}")
unreal.log(f"CHECKPHYS: Spec {spec.get_name() if spec else None}, ruedas "
           f"{[(str(s.get_editor_property('bone_name')), s.get_editor_property('wheel_class').get_name()) for s in setups]}")
check(len(setups) == 4, "deberían ser 4 ruedas")
if spec:
    check(abs(spec.get_editor_property("mass_kg") - 8500.0) < 1, "masa del Spec distinta de 8500 kg")
    torque = spec.get_editor_property("torque_curve")
    samples = [(rpm, round(torque.get_float_value(rpm), 2)) for rpm in (0, 600, 1000, 1400, 1800, 2200)] if torque else []
    unreal.log(f"CHECKPHYS: masa {spec.get_editor_property('mass_kg')} kg, motor {spec.get_editor_property('max_torque')} Nm, "
               f"curva {torque.get_name() if torque else None} {samples}, caja {list(spec.get_editor_property('forward_gear_ratios'))}")
    check(torque is not None and samples[2][1] == 1.0, "la curva de par no está asignada o no tiene el máximo en 1000 rpm")
    # Las clases de rueda tienen que coincidir con los ejes del Spec.
    for s in setups:
        wheel = unreal.get_default_object(s.get_editor_property("wheel_class"))
        axle = spec.get_editor_property("front_axle" if wheel.get_editor_property("affected_by_steering") else "rear_axle")
        check(abs(wheel.get_editor_property("spring_rate") - axle.get_editor_property("spring_rate")) < 0.5,
              f"{s.get_editor_property('bone_name')}: resorte de la rueda distinto del Spec")
for prop in ("throttle_action", "brake_action", "steering_action", "handbrake_action", "exit_action", "toggle_camera_action"):
    check(cdo.get_editor_property(prop) is not None, f"BP_TruckMule.{prop} vacío")

imc = eal.load_asset("/Game/ArgenTruck/Input/Contexts/IMC_Vehicle")
maps = []
for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
    a = m.get_editor_property("action")
    mods = [mod.get_class().get_name() for mod in m.get_editor_property("modifiers")]
    maps.append((a.get_name() if a else None, str(m.get_editor_property("key").get_editor_property("key_name")), mods))
unreal.log(f"CHECKPHYS: IMC_Vehicle {maps}")
check(("IA_Steering", "A", ["InputModifierNegate"]) in maps, "falta A -> IA_Steering con Negate")
check(any(x[:2] == ("IA_Throttle", "W") for x in maps), "falta W -> IA_Throttle")

reg = unreal.AssetRegistryHelpers.get_asset_registry()
deps = [str(d) for d in reg.get_dependencies("/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot", unreal.AssetRegistryDependencyOptions()) or []]
check(f"{MULE}/BP_TruckMule" in deps, "el mapa no contiene BP_TruckMule")
check(not eal.does_asset_exist("/Game/ArgenTruck/Vehicles/Trucks/Proto/BP_TruckProto"), "BP_TruckProto sigue existiendo")

if errors:
    unreal.log_error("CHECKPHYS_FAIL: " + "; ".join(errors))
else:
    unreal.log("CHECKPHYS_OK")
