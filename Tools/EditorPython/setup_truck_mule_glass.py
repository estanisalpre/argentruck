"""Vidrios translúcidos para la mula: crea M_ProtoGlass y lo asigna a la ranura "M_Glass".

El FBX trae el vidrio como un material opaco gris oscuro: desde la cabina se ve negro.
M_ProtoGlass es translúcido (deja ver ~75 %), apenas azulado y de dos caras (se ve igual
desde adentro y desde afuera). Con lluvia (parámetro "Rain" de MPC_Weather, que pone el clima)
aparecen gotas en el vidrio: aparecen, se quedan un rato y se secan; más cuanto más llueve.
Las gotas usan la posición LOCAL del vidrio, así viajan con el camión.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_truck_mule_glass.py
Se puede correr más de una vez (el material se rehace). Requiere MPC_Weather (setup_weather.py).
"""
import unreal

MAT_DIR = "/Game/ArgenTruck/Materials"
MAT_PATH = f"{MAT_DIR}/M_ProtoGlass"
SKM_PATH = "/Game/ArgenTruck/Vehicles/Trucks/Mule/SKM_TruckMule"
SLOT = "M_Glass"
GLASS_COLOR = unreal.LinearColor(0.05, 0.08, 0.12, 1.0)
GLASS_OPACITY = 0.25   # 0 = invisible, 1 = opaco
MPC_PATH = "/Game/ArgenTruck/Materials/MPC_Weather"
# Gotas en el vidrio: grilla de celdas de 1,5 cm en el plano del vidrio (posición local, cm);
# en cada celda puede haber una gota redonda que aparece, se queda y se seca. Rain (0..1) decide
# cuántas celdas tienen gota. Devuelve la forma de la gota (0..1).
GLASS_DROPS_HLSL = """
float2 uv = float2(P.y + P.x, P.z) / 1.5;
float2 id = floor(uv);
float2 f = frac(uv) - 0.5;
float h = frac(sin(dot(id, float2(127.1, 311.7))) * 43758.5453);
float h2 = frac(sin(dot(id, float2(269.5, 183.3))) * 24634.6345);
float life = frac(T * (0.08 + 0.1 * h2) + h);
float fade = smoothstep(0.0, 0.05, life) * (1.0 - smoothstep(0.5, 1.0, life));
float active = step(h2, Rain * 0.45);
float2 c = (float2(h, h2) - 0.5) * 0.5;
float r = 0.1 + 0.22 * h * h;
float d = length(f - c) / r;
// Parabrisas (adelante, x > 310 cm): la escobilla borra las gotas al pasar (WipeTime) y se
// vuelven a formar en ~4 s con llovizna o ~1,2 s con tormenta. Las ventanillas no se limpian.
float wiped = (P.x > 310.0) ? saturate((T - Wipe) / lerp(4.0, 1.2, Rain)) : 1.0;
return (d < 1.0) ? smoothstep(1.0, 0.6, d) * fade * active * wiped : 0.0;
"""

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

mat = eal.load_asset(MAT_PATH)
if mat is not None and not mat.get_editor_property("used_with_skeletal_mesh"):
    # Sin este indicador el editor lo arregla en memoria y avisa en el Map Check.
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
# Se rehace de cero (delete_all_material_expressions deja nodos sueltos).
if mat is not None:
    eal.delete_asset(MAT_PATH)
mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    "M_ProtoGlass", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
mpc = eal.load_asset(MPC_PATH)
if mpc is None:
    unreal.log_error("GLASS_ABORT: falta MPC_Weather (correr antes setup_weather.py)")
    raise SystemExit(1)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
mat.set_editor_property("two_sided", True)
mat.set_editor_property("used_with_skeletal_mesh", True)  # se usa en la malla esquelética del camión
# Gotas.
drops = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -500, 300)
drops.set_editor_property("code", GLASS_DROPS_HLSL)
drops.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
inputs = []
for name in ("P", "T", "Rain", "Wipe"):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", name)
    inputs.append(ci)
drops.set_editor_property("inputs", inputs)
mel.connect_material_expressions(mel.create_material_expression(mat, unreal.MaterialExpressionLocalPosition, -800, 250), "", drops, "P")
mel.connect_material_expressions(mel.create_material_expression(mat, unreal.MaterialExpressionTime, -800, 330), "", drops, "T")
rain = mel.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -800, 410)
rain.set_editor_property("collection", mpc)
rain.set_editor_property("parameter_name", "Rain")
mel.connect_material_expressions(rain, "", drops, "Rain")
wipe = mel.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -800, 490)
wipe.set_editor_property("collection", mpc)
wipe.set_editor_property("parameter_name", "WipeTime")
mel.connect_material_expressions(wipe, "", drops, "Wipe")
# Color: el del vidrio, más claro donde hay gota.
color = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -500, 0)
color.set_editor_property("constant", GLASS_COLOR)
drop_color = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -500, 100)
drop_color.set_editor_property("constant", unreal.LinearColor(0.8, 0.85, 0.9, 1.0))
base = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -200, 50)
mel.connect_material_expressions(color, "", base, "A")
mel.connect_material_expressions(drop_color, "", base, "B")
mel.connect_material_expressions(drops, "", base, "Alpha")
mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
# Opacidad: la del vidrio + las gotas (se notan sin tapar).
drop_opacity = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 250)
drop_opacity.set_editor_property("const_b", 0.18)
mel.connect_material_expressions(drops, "", drop_opacity, "A")
opacity = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -50, 250)
opacity.set_editor_property("const_a", GLASS_OPACITY)
mel.connect_material_expressions(drop_opacity, "", opacity, "B")
mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -200, 400)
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
