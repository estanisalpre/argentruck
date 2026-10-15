"""Verifica la mula ya importada, leyendo DESDE EL DISCO (correr en una sesión nueva).

Comprueba que SKM_TruckMule apunte a SK_TruckMule, que estén los assets de la importación (sin
nombres de importación sin renombrar) y muestra el color de cada instancia de material.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/check_truck_mule.py
"""
import unreal

DEST = "/Game/ArgenTruck/Vehicles/Trucks/Mule"
EXPECTED = {"SKM_TruckMule", "SK_TruckMule", "MI_TruckMule_Body", "MI_TruckMule_Chassis",
            "MI_TruckMule_Glass", "MI_TruckMule_Light", "MI_TruckMule_Rim", "MI_TruckMule_Tire"}
eal = unreal.EditorAssetLibrary
errors = []

names = {eal.find_asset_data(p).asset_name for p in eal.list_assets(DEST, recursive=False)}
names = {str(n) for n in names}
# La carpeta crece en etapas posteriores (física, ruedas, BP_TruckMule): se exige que estén
# los de la importación, no que sean los únicos.
if not EXPECTED <= names:
    errors.append(f"faltan: {sorted(EXPECTED - names)}")
if any("Skeleton" in n or "PhysicsAsset" in n for n in names):
    errors.append(f"quedaron assets con nombre de importación sin renombrar: {sorted(names)}")

skm = eal.load_asset(f"{DEST}/SKM_TruckMule")
sk = skm.skeleton if skm else None
unreal.log(f"CHECKMULE: esqueleto de la malla = {sk.get_path_name() if sk else None}")
if not sk or sk.get_name() != "SK_TruckMule":
    errors.append("SKM_TruckMule no apunta a SK_TruckMule")

for n in sorted(names):
    if n.startswith("MI_"):
        mi = eal.load_asset(f"{DEST}/{n}")
        params = {str(p): unreal.MaterialEditingLibrary.get_material_instance_vector_parameter_value(mi, p)
                  for p in unreal.MaterialEditingLibrary.get_vector_parameter_names(mi)}
        unreal.log(f"CHECKMULE: {n} {params}")

if errors:
    unreal.log_error("CHECKMULE_FAIL: " + "; ".join(errors))
else:
    unreal.log("CHECKMULE_OK")
