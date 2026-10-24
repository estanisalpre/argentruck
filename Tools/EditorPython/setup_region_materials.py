"""Materiales de las regiones con el pack "MetaRoad: CitySample" (UnrealDrive_CitySample, D-049).

Crea instancias propias (MI_Region_*) sobre los materiales del pack y las pone en lugar de los
provisorios (M_Region_*) en las mallas de rutas y pueblos ya generadas, sin regenerar.
setup_region.py después usa las MI_Region_* si existen.

  asfalto de rutas  -> MI_Asphalt_Raw (8K: granito, grietas, parches, huellas)
  calles de pueblo  -> M_Asphalt_Master_Inst (asfalto urbano)
  veredas y cordón  -> M_Sidewalk_Master_Inst_2 (baldosas con piedritas)
  hormigón (puentes)-> MI_FreewayConcrete_Side
  pintura blanca y amarilla -> M_Region_LinePaint (propio): color de pintura vial con la textura
     y el relieve del asfalto del pack (gastada, siguiendo el granito). Las líneas siguen siendo
     las nuestras (reglas del Manual de la DNV); las del pack son "calcos" de su herramienta.
Re-ejecutable: reusa las MI_Region_* y les vuelve a poner base y color. Ejecutar con:
  Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_materials.py --gui
Salida: REGIONMAT ... y REGIONMAT_DONE.
"""
import time

import unreal

PACK = "/Game/UnrealDrive_CitySample"
MAT_DIR = "/Game/ArgenTruck/World/Materials"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

# Instancia propia -> (material del pack de base, provisorio al que reemplaza).
INSTANCES = {
    "MI_Region_Asphalt": (f"{PACK}/Materials/MI_Asphalt/MI_Asphalt_Raw", "M_Region_Asphalt"),
    # Calles de pueblos y ciudades: el MISMO asfalto que las rutas (pedido del usuario, D-067; el de calles del pack se veía mojado).
    "MI_Region_Street": (f"{PACK}/Materials/MI_Asphalt/MI_Asphalt_Raw", "M_Region_Street"),
    "MI_Region_Sidewalk": (f"{PACK}/Materials/MI_Sidewalks/M_Sidewalk_Master_Inst_2", "M_Region_Sidewalk"),
    "MI_Region_Concrete": (f"{PACK}/Materials/MI_Concrete/MI_FreewayConcrete_Side", "M_Region_Concrete"),
    # Banquinas y taludes: pasto del Grass Material Pack, variante 3 (el provisorio era un patrón
    # por posición del mundo, que a 300 km del centro de la provincia se ve con ruido; D-051).
    "MI_Region_Grass": ("/Game/GrassMat/Materials/IM_GrassMat_Inst3", "M_Region_Grass"),
    # Caminos de tierra: lodo con pasto (Grass Material Pack, variante 4; D-050).
    "MI_Region_Dirt": ("/Game/GrassMat/Materials/IM_GrassMat_Inst4", "M_Region_Dirt"),
}
# Pintura vial: color (lineal) de cada una. Amarillo vial argentino, blanco apenas cálido.
PAINTS = {"MI_Region_PaintWhite": ((0.78, 0.78, 0.74), "M_Region_PaintWhite"),
          "MI_Region_PaintYellow": ((0.85, 0.47, 0.02), "M_Region_PaintYellow")}


def fresh(name, cls, factory):
    """El asset si ya existe (las mallas ya lo usan: borrarlo las dejaría sin material); si no, uno nuevo."""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    return tools.create_asset(name, MAT_DIR, cls, factory)


def make_instance(name, parent_path):
    mi = fresh(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, eal.load_asset(parent_path))
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def line_paint_master():
    """Pintura vial: Color (parámetro) x variación de la textura del asfalto (gastada), con el
    relieve del asfalto encima (así la línea sigue el granito). Coordenadas de la MALLA de la ruta
    (1 = 4 m, relativas a su celda): precisas también a cientos de km del centro (D-051)."""
    path = f"{MAT_DIR}/M_Region_LinePaint"
    if eal.does_asset_exist(path):   # para rehacerlo: borrarlo a mano y volver a correr este script
        return eal.load_asset(path)
    mat = tools.create_asset("M_Region_LinePaint", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    world = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1200, 0)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -950, 0)
    uv.set_editor_property("code", "return W.xy;")   # un ciclo de textura cada 4 m (la UV de la malla)
    uv.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    inp = unreal.CustomInput()
    inp.set_editor_property("input_name", "W")
    uv.set_editor_property("inputs", [inp])
    mel.connect_material_expressions(world, "", uv, "W")
    albedo = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -650, -150)
    albedo_tex = eal.load_asset(f"{PACK}/Textures/Asphalt_Road/8K_Albedo")
    albedo.set_editor_property("texture", albedo_tex)
    # Las texturas 8K/4K del pack son "virtuales": el muestreador tiene que decirlo (si no, no compila).
    if albedo_tex.get_editor_property("virtual_texture_streaming"):
        albedo.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_COLOR)
    mel.connect_material_expressions(uv, "", albedo, "UVs")
    normal = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -650, 200)
    normal_tex = eal.load_asset(f"{PACK}/Textures/Asphalt_Road/4K_Normal")
    normal.set_editor_property("texture", normal_tex)
    normal.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_NORMAL
                               if normal_tex.get_editor_property("virtual_texture_streaming") else unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(uv, "", normal, "UVs")
    color = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -650, -400)
    color.set_editor_property("parameter_name", "PaintColor")
    color.set_editor_property("default_value", unreal.LinearColor(0.78, 0.78, 0.74, 1.0))
    # Desgaste: el color de la pintura x (0,7 + 0,6 x brillo del asfalto) -> manchas donde se gastó.
    wear = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -350, -250)
    wear.set_editor_property("code", "float g = dot(A.rgb, float3(0.33, 0.33, 0.33)); return C.rgb * saturate(0.7 + 0.6 * g);")
    wear.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ia, ic = unreal.CustomInput(), unreal.CustomInput()
    ia.set_editor_property("input_name", "A")
    ic.set_editor_property("input_name", "C")
    wear.set_editor_property("inputs", [ia, ic])
    mel.connect_material_expressions(albedo, "RGB", wear, "A")
    mel.connect_material_expressions(color, "", wear, "C")
    mel.connect_material_property(wear, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -350, 350)
    rough.set_editor_property("r", 0.5)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def region_meshes():
    """Mallas de rutas y pueblos de todas las regiones (el terreno no usa estos materiales)."""
    paths = []
    for folder in eal.list_assets("/Game/ArgenTruck/World/Regions", recursive=False, include_folder=True):
        # Roads, Towns y las carpetas por armado (Roads_20261019_101500, D-053).
        for sub in eal.list_assets(folder.rstrip("/"), recursive=False, include_folder=True):
            name = sub.rstrip("/").rsplit("/", 1)[-1]
            if sub.endswith("/") and name.split("_")[0] in ("Roads", "Towns"):
                paths += [a for a in eal.list_assets(sub.rstrip("/"), recursive=False) if "/SM_" in a]
    return [eal.load_asset(p.split(".")[0]) for p in paths]


# Cambio de materiales en las mallas ya generadas (no se puede "consolidar": un Material y una
# instancia son de clases distintas). Ejemplo: en SM_Road_-10_-1 la ranura "Paved" pasa de
# M_Region_Asphalt a MI_Region_Asphalt. Los M_Region_* quedan (los usa REBUILD_MATERIALS).
REPLACE = {}


def replace_everywhere(new_asset, old_name):
    old_path = f"{MAT_DIR}/{old_name}"
    if eal.does_asset_exist(old_path):
        REPLACE[eal.load_asset(old_path).get_path_name()] = new_asset


for name, (parent, old) in INSTANCES.items():
    if not eal.does_asset_exist(parent):
        unreal.log_error(f"REGIONMAT falta {parent} (¿está el pack UnrealDrive_CitySample?)")
        continue
    mi = make_instance(name, parent)
    replace_everywhere(mi, old)

master = line_paint_master()
for name, (color, old) in PAINTS.items():
    mi = fresh(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    mel.set_material_instance_vector_parameter_value(mi, "PaintColor", unreal.LinearColor(*color, 1.0))
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    replace_everywhere(mi, old)

start = time.time()
changed = 0
for mesh in region_meshes():
    slots = mesh.get_editor_property("static_materials")
    touched = False
    for i, slot in enumerate(slots):
        cur = slot.get_editor_property("material_interface")
        if cur and cur.get_path_name() in REPLACE:
            mesh.set_material(i, REPLACE[cur.get_path_name()])
            touched = True
    if touched:
        changed += 1
        eal.save_loaded_asset(mesh, only_if_is_dirty=False)
unreal.log(f"REGIONMAT {changed} mallas con materiales nuevos en {time.time() - start:.0f} s")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("REGIONMAT_DONE")
unreal.SystemLibrary.quit_editor()
