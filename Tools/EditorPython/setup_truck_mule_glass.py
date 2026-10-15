"""Vidrios translúcidos para la mula: crea M_ProtoGlass y lo asigna a la ranura "M_Glass".

El FBX trae el vidrio como un material opaco gris oscuro: desde la cabina se ve negro.
M_ProtoGlass es translúcido (deja ver ~75 %), apenas azulado y de dos caras (se ve igual
desde adentro y desde afuera).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_truck_mule_glass.py
Se puede correr más de una vez (si el material ya existe, solo lo reasigna).
"""
import unreal

MAT_DIR = "/Game/ArgenTruck/Materials"
MAT_PATH = f"{MAT_DIR}/M_ProtoGlass"
SKM_PATH = "/Game/ArgenTruck/Vehicles/Trucks/Mule/SKM_TruckMule"
SLOT = "M_Glass"
GLASS_COLOR = unreal.LinearColor(0.05, 0.08, 0.12, 1.0)
GLASS_OPACITY = 0.25   # 0 = invisible, 1 = opaco

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

mat = eal.load_asset(MAT_PATH)
if mat is not None and not mat.get_editor_property("used_with_skeletal_mesh"):
    # Sin este indicador el editor lo arregla en memoria y avisa en el Map Check.
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
if mat is None:
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_ProtoGlass", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)  # se usa en la malla esquelética del camión
    color = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    color.set_editor_property("constant", GLASS_COLOR)
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    opacity = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    opacity.set_editor_property("r", GLASS_OPACITY)
    mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 300)
    rough.set_editor_property("r", 0.05)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)

skm = eal.load_asset(SKM_PATH)
materials = skm.get_editor_property("materials")
found = False
# Ojo: recorrer la lista da COPIAS de cada ranura; la copia modificada hay que volver a
# escribirla en la lista (materials[i] = m), si no el cambio se pierde.
for i, m in enumerate(materials):
    if str(m.get_editor_property("material_slot_name")) == SLOT:
        m.set_editor_property("material_interface", mat)
        materials[i] = m
        found = True
if not found:
    unreal.log_error(f"GLASS_ABORT: la malla no tiene la ranura {SLOT}")
    raise SystemExit(1)
skm.modify()
skm.set_editor_property("materials", materials)
eal.save_loaded_asset(skm, only_if_is_dirty=False)

# Verificación (en esta sesión; check_truck_mule.py lo confirma desde disco).
for m in skm.get_editor_property("materials"):
    unreal.log(f"GLASS: ranura {m.get_editor_property('material_slot_name')} -> {m.get_editor_property('material_interface').get_name()}")
unreal.log("GLASS_DONE")
