"""field_tools.py — el CAMPO de las regiones (D-050). No se ejecuta solo: lo usan setup_region.py
(al armar una región) y setup_field_dressing.py (para rehacer solo el campo de un mapa ya armado).

  ensure_shared_assets()  modelos de Blender (SourceArt/Field: cultivos y alambrado) importados,
                          sus materiales (color de los vértices), los niveles de detalle de los
                          cultivos (D-060: planta liviana de cerca, TARJETA de 60 a 150 m), el Data Asset
                          DA_FieldDressing (qué se siembra; si ya existe NO se pisa: se puede
                          retocar a mano) y el lodo de los caminos de tierra (MI_Region_Dirt).
  prepare_region(...)     de una región: la máscara del suelo (fieldmask.png -> textura), las
                          zonas (fieldzones.png -> DA_FieldZones) y el material del suelo
                          MI_Region_Farmland_<id> (base del Grass Material Pack; lotes con su
                          cultivo, iguales a los de las plantas: FieldLots.h).
  place_region(...)       en el mapa abierto: alambrados (fences.json) y el actor FieldDressing
                          que genera cultivos, yuyos y grupos de plantas al jugar.
Ejemplo: setup_region.py hace  farm = field_tools.prepare_region("RN188", geo_dir)  antes del
terreno (lo usa de material) y  field_tools.place_region(world, "RN188", geo_dir)  al final.
"""
import json
import os

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

ROOT = unreal.Paths.project_dir()
FIELD_DIR = "/Game/ArgenTruck/World/Field"
MESH_DIR = f"{FIELD_DIR}/Meshes"
MAT_DIR = "/Game/ArgenTruck/World/Materials"
SPEC_PATH = "/Game/ArgenTruck/Data/World/DA_FieldDressing"
STF = "/Game/STF/Pack03-LandscapePro/Environment/Foliage"
GRASS = "/Game/GrassMat/Texture"
STF_GROUND = "/Game/STF/Pack03-LandscapePro/Environment/Landscape/Landscape"
# Lodo de los caminos de tierra: Grass Material Pack, variante 4 (barro con pasto seco). El
# MIC_Riverbank_Pond del pack de agua quedaba casi blanco en nuestras mallas.
MUD_PARENT = "/Game/GrassMat/Materials/IM_GrassMat_Inst4"
# Agua (D-051): material PROPIO (los del pack WaterMaterials animan olas con la posición del mundo:
# a cientos de km del centro de la provincia "se movían para todos lados" y eran transparentes,
# se veía el campo abajo). Opaco, casi espejado, con ondas suaves de una textura normal del pack.
WATER_NORMAL = "/Game/WaterMaterials/Textures/T_Water_Normal_Large"
WATER_VERSION = 1
# Color del agua (lineal): lagunas verdosas y ríos de llanura algo marrones.
LAKE_COLOR = (0.018, 0.034, 0.030)
RIVER_COLOR = (0.030, 0.028, 0.018)
# Cultivos (D-067): maíz, trigo, recién sembrado y arado salen de los modelos del usuario (make_field_crops.py); soja,
# girasol y colza (make_field_props.py) quedan importados pero ya no se siembran.
PROPS = ["SM_Crop_Maize", "SM_Crop_Sunflower", "SM_Crop_Soy", "SM_Crop_Wheat", "SM_Crop_Colza", "SM_Crop_Sprouts", "SM_Crop_Plowed",
         "SM_FencePanel", "SM_FencePost"]
CROPS = [p for p in PROPS if p.startswith("SM_Crop_")]
# Pasto de la banquina (D-067, make_field_crops.py): sin Nanite (material de dos caras), con niveles de detalle.
ROADSIDE = ["SM_Road_GrassLow", "SM_Road_GrassTall"]
# Cultivos (D-060): SIN Nanite y con niveles de detalle clásicos (planta liviana -> tarjeta), medido con
# Tools/Scripts/bench_field.sh contra Nanite. CROP_LOD_DISTANCE_M = dónde pasan a tarjeta.
CROP_NANITE = False
CROP_LOD_DISTANCE_M = 60.0
FENCE_PANEL_M = 12.0       # largo de SM_FencePanel (make_field_props.py)
FENCE_CULL_M = 1200.0      # el alambrado se deja de dibujar a esta distancia
CELL_M = 2000.0

# Tipos de lote: nombre, malla, peso, ancho del tramo (cm), hileras por tramo, color de lejos, suelo
# (0 = sembrado con plantas, 1 = potrero, 2 = rastrojo, 3 = barbecho: tierra arada sin plantas).
# D-067 (pedido del usuario): los cultivos de sus modelos, fáciles de ver (maíz verde alto, trigo dorado, recién
# sembrado, arado), y lotes VACÍOS con su color (potrero verde, rastrojo amarillo, barbecho marrón: ya trabajados).
# El ancho del tramo es el de la malla (make_field_crops.py: CROPINFO); los surcos del suelo van a ancho / hileras.
KINDS = [
    ("Maíz", "SM_Crop_Maize", 3.0, 279.0, 4, (0.05, 0.13, 0.03), 0),
    ("Trigo", "SM_Crop_Wheat", 2.5, 61.0, 3, (0.42, 0.32, 0.09), 0),
    ("Recién sembrado", "SM_Crop_Sprouts", 1.5, 118.0, 4, (0.12, 0.08, 0.04), 0),
    ("Arado", "SM_Crop_Plowed", 1.0, 200.0, 10, (0.08, 0.05, 0.03), 3),
    ("Potrero", None, 1.5, 70.0, 1, (0.08, 0.15, 0.04), 1),
    ("Rastrojo", None, 1.2, 70.0, 1, (0.28, 0.22, 0.09), 2),
    ("Barbecho", None, 0.8, 52.0, 1, (0.06, 0.04, 0.025), 3),
]
# Yuyos (Landscape Pro 2.0): malla, peso, escala mínima y máxima.
WEEDS = [("Grass/SM_GrassGroup03", 3.0, 1.0, 1.7), ("Grass/SM_GrassGroup01", 2.0, 1.6, 2.6),
         ("Grass/SM_WeathGroup01", 2.0, 0.8, 1.3), ("Grass/SM_WeathGroup02", 2.0, 0.8, 1.3),
         ("GrassBush/SM_grass_bush01_lod00", 1.5, 0.7, 1.1), ("GrassBush/SM_grass_bush03_lod00", 1.5, 0.7, 1.1),
         ("Nettel/SM_NettleGroup01", 0.7, 0.8, 1.2), ("Grass/SM_FlowerGroup01", 1.0, 1.0, 1.5)]
# Grupos de plantas (D-067): montes con los ÁRBOLES DE LA CIUDAD (los mismos de las veredas), más densos y más grandes,
# con algunos arbustos. (malla, peso, escala mínima y máxima); las de /Game/ArgenTruck van con su ruta entera.
CITY_TREES = "/Game/ArgenTruck/World/City/Trees"
CLUSTER_TREES = ([(f"{CITY_TREES}/SM_City_TREE_CITY", 3.0, 0.8, 1.3), (f"{CITY_TREES}/SM_City_TREE_POPLAR", 1.5, 0.8, 1.2)]
                 + [(f"{CITY_TREES}/SM_City_TREE_NORMAL_{i}", 1.0, 0.8, 1.3) for i in range(1, 6)]
                 + [(f"{CITY_TREES}/SM_City_TREE_PINE_{i}", 0.8, 0.8, 1.3) for i in range(1, 4)]
                 + [(f"{CITY_TREES}/SM_City_TREE_DEAD_{i}", 0.25, 0.9, 1.2) for i in range(1, 6)]
                 + [(f"{CITY_TREES}/SM_City_TREE_GROUP", 0.4, 0.8, 1.1), ("Bush/SM_bush01", 1.5, 1.0, 2.0)])
CLUSTERS_PER_KM2 = 10.0
CLUSTER_MIN, CLUSTER_MAX, CLUSTER_SPREAD_M = 12, 30, 30.0
# Banquina (D-067): pasto corto parejo cada 80 cm (3 a lo ancho: alfombra) y ~40 grupos de pasto alto por km.
SHOULDER_SPACING_M, SHOULDER_ACROSS = 0.8, 3
SHOULDER_GRASS = [("SM_Road_GrassLow", 1.0, 0.8, 1.3)]
SHOULDER_TALL = [("SM_Road_GrassTall", 1.0, 0.8, 1.4)]
# Grupos de plantas de antes (ya no se usan: quedan como referencia).
CLUSTER = [("GreenTrees/tree01/SM_green-tree01", 2.0, 0.8, 1.25), ("GreenTrees/tree02/SM_green-tree02", 2.0, 0.8, 1.25),
           ("Bush/SM_bush01", 3.0, 1.0, 2.0), ("GrassBush/SM_grass_bush01_lod00", 2.0, 1.0, 1.6),
           ("Grass/SM_WeathGroup01", 1.5, 1.0, 1.6)]


def log(msg):
    unreal.log(f"FIELD {msg}")


def sampler_for(tex, normal=False):
    """Muestreador que pide la textura (si no coincide, el material no compila y queda gris)."""
    vt = tex.get_editor_property("virtual_texture_streaming")
    if normal:
        return unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_NORMAL if vt else unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    comp = tex.get_editor_property("compression_settings")
    if comp == unreal.TextureCompressionSettings.TC_GRAYSCALE:
        return unreal.MaterialSamplerType.SAMPLERTYPE_GRAYSCALE if tex.get_editor_property("srgb") else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
    if comp == unreal.TextureCompressionSettings.TC_MASKS:
        return unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_MASKS if vt else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    if tex.get_editor_property("srgb"):
        return unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_COLOR if vt else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    return unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_LINEAR_COLOR if vt else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR


def custom(mat, code, inputs, out_type, x, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property("code", code)
    node.set_editor_property("output_type", out_type)
    ins = []
    for name in inputs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", name)
        ins.append(i)
    node.set_editor_property("inputs", ins)
    return node


def new_material(path):
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    folder, name = path.rsplit("/", 1)
    return tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())


MATERIAL_VERSION = 2   # subir para rehacer M_Field_Foliage/M_Field_Solid (se anota en el asset)


def vertex_color_material(path, foliage):
    """Color de los vértices (Blender) con una variación por planta. foliage = hojas finas de dos caras."""
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "FieldVersion") == str(MATERIAL_VERSION):
        return eal.load_asset(path)
    mat = new_material(path)
    if foliage:
        # Dos caras con el sombreado común: con "Two Sided Foliage" + Nanite los cultivos salían grises.
        mat.set_editor_property("two_sided", True)
    vc = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -700, 0)
    rnd = mel.create_material_expression(mat, unreal.MaterialExpressionPerInstanceRandom, -700, 200)
    tint = custom(mat, "return C.rgb * (0.85 + 0.3 * R);", ["C", "R"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 0)
    mel.connect_material_expressions(vc, "", tint, "C")
    mel.connect_material_expressions(rnd, "", tint, "R")
    mel.connect_material_property(tint, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property("r", 0.8 if foliage else 0.85)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "FieldVersion", str(MATERIAL_VERSION))
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def import_prop(name, material, nanite=True, keep_normals=False):
    """Importa SourceArt/Field/<name>.fbx (si no está o si el FBX es más nuevo), sin colisión, con
    su material y Nanite (o no). keep_normals: las normales del archivo (el pasto: todas hacia arriba)."""
    path = f"{MESH_DIR}/{name}"
    fbx = os.path.join(ROOT, "SourceArt", "Field", name + ".fbx")
    asset_file = os.path.join(ROOT, "Content", "ArgenTruck", "World", "Field", "Meshes", name + ".uasset")
    # FBX más nuevo que la malla (se rehízo en Blender): se reimporta encima.
    stale = os.path.isfile(asset_file) and os.path.isfile(fbx) and os.path.getmtime(fbx) > os.path.getmtime(asset_file)
    if not eal.does_asset_exist(path) or stale:
        if not os.path.isfile(fbx):
            raise RuntimeError(f"falta {fbx}: correr Tools/Blender/make_field_props.py")
        options = unreal.FbxImportUI()
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
        options.static_mesh_import_data.set_editor_property("generate_lightmap_u_vs", False)
        options.static_mesh_import_data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        if keep_normals:
            options.static_mesh_import_data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", fbx)
        task.set_editor_property("destination_path", MESH_DIR)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("options", options)
        task.set_editor_property("replace_existing", True)
        tools.import_asset_tasks([task])
        log(f"malla {name}: importada de {os.path.basename(fbx)}")
    mesh = eal.load_asset(path)
    if mesh is None:
        raise RuntimeError(f"no se importó {name}")
    mesh.set_material(0, material)
    settings = mesh.get_editor_property("nanite_settings")
    if settings.enabled != nanite:
        settings.enabled = nanite
        mesh.set_editor_property("nanite_settings", settings)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    box = mesh.get_bounding_box()
    log(f"malla {name}: {(box.max - box.min).x:.0f} x {(box.max - box.min).y:.0f} x {(box.max - box.min).z:.0f} cm")
    return mesh


def water_master():
    """M_Region_Water: opaco, casi espejado, dos capas de ondas (normal del pack) que se deslizan
    despacio en direcciones distintas, en coordenadas de la malla (1 = 10 m). Ejemplo: una laguna
    pampeana quieta, con el cielo reflejado."""
    path = f"{MAT_DIR}/M_Region_Water"
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "WaterVersion") == str(WATER_VERSION):
        return eal.load_asset(path)
    mat = new_material(path)
    F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
    F2 = unreal.CustomMaterialOutputType.CMOT_FLOAT2
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1400, 0)
    time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1400, 150)
    tex = eal.load_asset(WATER_NORMAL)
    layers = []
    # Dos capas: ondas de ~6 m a 2 cm/s y de ~2,5 m a 3 cm/s, cruzadas (casi quieta, pero viva).
    for k, (scale, speed) in enumerate(((0.6, (0.0020, 0.0012)), (0.25, (-0.0011, 0.0030)))):
        pan = custom(mat, f"return UV / {scale} + T * float2({speed[0]}, {speed[1]}) / {scale};", ["UV", "T"], F2, -1100, k * 250)
        mel.connect_material_expressions(uv, "", pan, "UV")
        mel.connect_material_expressions(time, "", pan, "T")
        n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -800, k * 250)
        n.set_editor_property("texture", tex)
        n.set_editor_property("sampler_type", sampler_for(tex, normal=True))
        mel.connect_material_expressions(pan, "", n, "UVs")
        layers.append(n)
    blend = custom(mat, "float3 n = normalize(float3(A.xy + B.xy, A.z * B.z)); return normalize(lerp(float3(0, 0, 1), n, 0.35));",
                   ["A", "B"], F3, -500, 100)
    mel.connect_material_expressions(layers[0], "RGB", blend, "A")
    mel.connect_material_expressions(layers[1], "RGB", blend, "B")
    mel.connect_material_property(blend, "", unreal.MaterialProperty.MP_NORMAL)
    color = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -500, -200)
    color.set_editor_property("parameter_name", "WaterColor")
    color.set_editor_property("default_value", unreal.LinearColor(*LAKE_COLOR, 1.0))
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for prop, value, y in ((unreal.MaterialProperty.MP_ROUGHNESS, 0.06, 350), (unreal.MaterialProperty.MP_SPECULAR, 0.5, 450)):
        c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -500, y)
        c.set_editor_property("r", value)
        mel.connect_material_property(c, "", prop)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "WaterVersion", str(WATER_VERSION))
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    log("M_Region_Water creado")
    return mat


def card_material():
    """M_Field_Card: la foto de la hilera (tarjeta de lejos, D-060): textura con transparencia
    recortada (enmascarada), de dos caras, con el mismo matiz por planta que las de cerca."""
    path = f"{FIELD_DIR}/Materials/M_Field_Card"
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "FieldVersion") == str(MATERIAL_VERSION):
        return eal.load_asset(path)
    mat = new_material(path)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    tex = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -800, 0)
    tex.set_editor_property("parameter_name", "Card")
    rnd = mel.create_material_expression(mat, unreal.MaterialExpressionPerInstanceRandom, -800, 250)
    tint = custom(mat, "return C.rgb * (0.85 + 0.3 * R);", ["C", "R"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 0)
    mel.connect_material_expressions(tex, "RGB", tint, "C")
    mel.connect_material_expressions(rnd, "", tint, "R")
    mel.connect_material_property(tint, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property("r", 0.85)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "FieldVersion", str(MATERIAL_VERSION))
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def import_card_texture(name):
    """T_<cultivo>_Card (la foto de la hilera que saca make_field_props.py), si falta o cambió."""
    tex_name = f"T_{name}_Card"
    png = os.path.join(ROOT, "SourceArt", "Field", tex_name + ".png")
    path = f"{FIELD_DIR}/Textures/{tex_name}"
    asset_file = os.path.join(ROOT, "Content", "ArgenTruck", "World", "Field", "Textures", tex_name + ".uasset")
    stale = os.path.isfile(asset_file) and os.path.getmtime(png) > os.path.getmtime(asset_file)
    if not eal.does_asset_exist(path) or stale:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", png)
        task.set_editor_property("destination_path", f"{FIELD_DIR}/Textures")
        task.set_editor_property("destination_name", tex_name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("replace_existing", True)
        tools.import_asset_tasks([task])
    tex = eal.load_asset(path)
    if tex is None:
        raise RuntimeError(f"no se importó {png}")
    return tex


def import_crop(name, foliage_mat, card_master):
    """Un cultivo con sus dos niveles de detalle (D-060): LOD0 = la planta liviana (hojas de una
    cara, material de dos caras); LOD1 = la tarjeta (SM_<cultivo>_Card con su foto), desde
    CROP_LOD_DISTANCE_M. Ejemplo: maíz a 60 m pasa de ~2000 triángulos a 6."""
    mesh = import_prop(name, foliage_mat, CROP_NANITE)
    mi_path = f"{FIELD_DIR}/Materials/MI_{name}_Card"
    mi = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else tools.create_asset(
        f"MI_{name}_Card", f"{FIELD_DIR}/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, card_master)
    mel.set_material_instance_texture_parameter_value(mi, "Card", import_card_texture(name))
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    card = import_prop(f"{name}_Card", mi, False)
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    # LOD1 = la tarjeta (se rehace siempre: reimportar la planta borra sus niveles).
    if sub.get_lod_count(mesh) > 1:
        sub.remove_lods(mesh)
    # Solo la ranura de la planta: cada tarjeta nueva agregaba otra ranura (el maíz llegó a tener 50).
    slots = list(mesh.get_editor_property("static_materials"))
    if len(slots) > 1:
        mesh.set_editor_property("static_materials", slots[:1])
    if sub.set_lod_from_static_mesh(mesh, 1, card, 0, False) < 0:
        raise RuntimeError(f"{name}: no se pudo poner la tarjeta como LOD1")
    # Tamaño en pantalla del cambio: radio de la malla / distancia (con 90° de campo visual).
    radius_m = mesh.get_bounds().sphere_radius / 100.0
    unreal.VehicleSetupLibrary.set_static_mesh_lod_screen_sizes(mesh, [1.0, radius_m / CROP_LOD_DISTANCE_M])
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    log(f"cultivo {name}: {'Nanite' if CROP_NANITE else 'sin Nanite'}, tarjeta desde {CROP_LOD_DISTANCE_M:.0f} m "
        f"(pantalla {radius_m / CROP_LOD_DISTANCE_M:.3f})")
    return mesh


def plant(path, weight, smin, smax, mesh=None):
    """Una planta del Data Asset. path relativo al pack STF, o ruta entera (/Game/...)."""
    p = unreal.FieldPlant()
    p.set_editor_property("mesh", mesh or eal.load_asset(path if path.startswith("/Game/") else f"{STF}/{path}"))
    p.set_editor_property("weight", weight)
    p.set_editor_property("scale_min", smin)
    p.set_editor_property("scale_max", smax)
    return p


def import_roadside_grass(name, foliage):
    """Pasto de la banquina (D-067): sin Nanite (material de dos caras) y 3 niveles de detalle (100 / 30 / 10 %)."""
    mesh = import_prop(name, foliage, False, keep_normals=True)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    opts_cls = getattr(unreal, "StaticMeshReductionOptions", None) or getattr(unreal, "EditorScriptingMeshReductionOptions")
    set_cls = getattr(unreal, "StaticMeshReductionSettings", None) or getattr(unreal, "EditorScriptingMeshReductionSettings")
    opts = opts_cls()
    opts.set_editor_property("auto_compute_lod_screen_size", False)
    settings = []
    for pct, size in ((1.0, 1.0), (0.3, 0.12), (0.1, 0.04)):
        st = set_cls()
        st.set_editor_property("percent_triangles", pct)
        st.set_editor_property("screen_size", size)
        settings.append(st)
    opts.set_editor_property("reduction_settings", settings)
    sme.set_lods(mesh, opts)
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    return mesh


def apply_design(spec, meshes):
    """El campo de D-067 en DA_FieldDressing (cada vez: el diseño vive acá, no en el asset): tipos de lote, montes con
    los árboles de la ciudad y el pasto de la banquina. Ejemplo: después, el generador planta maíz de los modelos nuevos."""
    spec.modify()
    kinds = []
    for kname, mesh, weight, spacing, rows, color, ground in KINDS:
        k = unreal.FieldKind()
        k.set_editor_property("name", kname)
        k.set_editor_property("mesh", meshes[mesh] if mesh else None)
        k.set_editor_property("weight", weight)
        k.set_editor_property("row_spacing_cm", spacing)
        k.set_editor_property("rows_per_mesh", rows)
        k.set_editor_property("strip_length_cm", 400.0)
        k.set_editor_property("far_color", unreal.LinearColor(*color, 1.0))
        k.set_editor_property("ground", ground)
        kinds.append(k)
    spec.set_editor_property("kinds", kinds)
    trees = [plant(*c) for c in CLUSTER_TREES]
    missing = [c[0] for c, t in zip(CLUSTER_TREES, trees) if t.get_editor_property("mesh") is None]
    if missing:
        raise RuntimeError(f"faltan árboles para los montes: {missing} (correr setup_city.py)")
    spec.set_editor_property("cluster_plants", trees)
    spec.set_editor_property("clusters_per_km2", CLUSTERS_PER_KM2)
    spec.set_editor_property("cluster_min", CLUSTER_MIN)
    spec.set_editor_property("cluster_max", CLUSTER_MAX)
    spec.set_editor_property("cluster_spread_m", CLUSTER_SPREAD_M)
    spec.set_editor_property("shoulder_grass", [plant(n, w, a, b, meshes[n]) for n, w, a, b in SHOULDER_GRASS])
    spec.set_editor_property("shoulder_spacing_m", SHOULDER_SPACING_M)
    spec.set_editor_property("shoulder_across", SHOULDER_ACROSS)
    spec.set_editor_property("shoulder_tall", [plant(n, w, a, b, meshes[n]) for n, w, a, b in SHOULDER_TALL])
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    log(f"DA_FieldDressing: {len(kinds)} tipos de lote, {len(trees)} plantas de monte ({CLUSTERS_PER_KM2:g}/km²), banquina")


def ensure_instanced(mat):
    """Marca el material para instancias (el generador del campo dibuja todo con instancias). Sin esto guardado, jugando
    se ve el material gris por defecto (D-065, D-067: el pasto de la banquina y el arado salían grises)."""
    if not mat.get_editor_property("used_with_instanced_static_meshes"):
        mat.set_editor_property("used_with_instanced_static_meshes", True)
        mel.recompile_material(mat)
        eal.save_loaded_asset(mat, only_if_is_dirty=False)
        log(f"{mat.get_name()}: marcado para instancias")
    return mat


def ensure_shared_assets():
    """Modelos, materiales, Data Asset del campo y lodo. Devuelve el Data Asset."""
    foliage = ensure_instanced(vertex_color_material(f"{FIELD_DIR}/Materials/M_Field_Foliage", True))
    solid = ensure_instanced(vertex_color_material(f"{FIELD_DIR}/Materials/M_Field_Solid", False))
    # Alambrados: color común, con Nanite. Cultivos: hojas de una cara con material de dos caras,
    # y la tarjeta como segundo nivel de detalle (D-060).
    meshes = {name: import_prop(name, solid, True) for name in PROPS if name not in CROPS}
    card_master = card_material()
    for name in CROPS:
        meshes[name] = import_crop(name, foliage, card_master)
    for name in ROADSIDE:
        meshes[name] = import_roadside_grass(name, foliage)

    spec = eal.load_asset(SPEC_PATH)
    if spec is None:
        folder, name = SPEC_PATH.rsplit("/", 1)
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.FieldDressingSpec)
        spec = tools.create_asset(name, folder, unreal.FieldDressingSpec, factory)
        kinds = []
        for kname, mesh, weight, spacing, rows, color, ground in KINDS:
            k = unreal.FieldKind()
            k.set_editor_property("name", kname)
            k.set_editor_property("mesh", meshes[mesh] if mesh else None)
            k.set_editor_property("weight", weight)
            k.set_editor_property("row_spacing_cm", spacing)
            k.set_editor_property("rows_per_mesh", rows)
            k.set_editor_property("far_color", unreal.LinearColor(*color, 1.0))
            k.set_editor_property("ground", ground)
            kinds.append(k)
        spec.set_editor_property("kinds", kinds)
        spec.set_editor_property("weeds", [plant(*w) for w in WEEDS])
        spec.set_editor_property("cluster_plants", [plant(*c) for c in CLUSTER])
        eal.save_loaded_asset(spec, only_if_is_dirty=False)
        log("DA_FieldDressing creado")
    else:
        log("DA_FieldDressing ya existe")
    apply_design(spec, meshes)

    # Agua (D-051): lagunas y ríos con el material propio (ver WATER_NORMAL).
    water = water_master()
    for name, color in (("MI_Region_Lake", LAKE_COLOR), ("MI_Region_River", RIVER_COLOR)):
        mi = eal.load_asset(f"{MAT_DIR}/{name}") or tools.create_asset(
            name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, water)
        mel.set_material_instance_vector_parameter_value(mi, "WaterColor", unreal.LinearColor(*color, 1.0))
        eal.save_loaded_asset(mi, only_if_is_dirty=False)

    # Lodo de los caminos de tierra (pack WaterMaterials: barro con algo de pasto).
    if eal.does_asset_exist(MUD_PARENT):
        mi = eal.load_asset(f"{MAT_DIR}/MI_Region_Dirt") or tools.create_asset(
            "MI_Region_Dirt", MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, eal.load_asset(MUD_PARENT))
        eal.save_loaded_asset(mi, only_if_is_dirty=False)
    return spec


# --- Material del suelo ----------------------------------------------------------------------
# La cuenta de los lotes es LA MISMA que Source/ArgenTruck/World/FieldLots.h (hash PCG de 32 bits,
# primer tipo cuyo peso acumulado supera el sorteo, bit 16 = dirección de los surcos).
LOT_HLSL = """
float LotCm = Lot;
// W y Cam llegan RELATIVOS al origen de la región (OriginCm, múltiplo de los lotes y de los
// surcos): así no se pierde precisión a 300 km del centro de la provincia (D-051).
int ix = (int)floor(W.x / LotCm) + (int)OL.x;
int iy = (int)floor(W.y / LotCm) + (int)OL.y;
uint s = asuint(iy) * 747796405u + 2891336453u;
uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
uint hy = (w >> 22u) ^ w;
s = (asuint(ix) ^ hy) * 747796405u + 2891336453u;
w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
uint h = (w >> 22u) ^ w;
float roll = (float)(h & 0xFFFFu) / 65536.0;
float cum[8] = {Cum0.x, Cum0.y, Cum0.z, Cum0.w, Cum1.x, Cum1.y, Cum1.z, Cum1.w};
float fur[8] = {Fur0.x, Fur0.y, Fur0.z, Fur0.w, Fur1.x, Fur1.y, Fur1.z, Fur1.w};
float gnd[8] = {Gr0.x, Gr0.y, Gr0.z, Gr0.w, Gr1.x, Gr1.y, Gr1.z, Gr1.w};
int k = 7;
for (int i = 7; i >= 0; --i) { if (roll < cum[i]) k = i; }
bool alongX = ((h >> 16) & 1u) == 0u;
float2 local = W.xy - float2(ix - (int)OL.x, iy - (int)OL.y) * LotCm;
float inLot = step(Head, local.x) * step(local.x, LotCm - Head) * step(Head, local.y) * step(local.y, LotCm - Head);
float ground = gnd[k];
float f = fur[k];
float across = alongX ? W.y : W.x;
float phase = frac(across / f);
float ridge = 1.0 - abs(phase - 0.5) * 2.0;
float aa = saturate(1.0 - fwidth(across / f) * 1.5);
float rows = lerp(0.85, lerp(0.55, 1.15, smoothstep(0.15, 0.85, ridge)), aa);
float far = saturate((length(W - Cam) - Radius * 0.75) / (Radius * 0.35));
float fieldAmt = saturate((Mask.r * 255.0 - 0.5) / 2.0);   // metros por fuera del alambrado (0 en pueblos)
"""
COLOR_HLSL = LOT_HLSL + """
float3 col[8] = {C0, C1, C2, C3, C4, C5, C6, C7};
float3 cut = pow(Cut, 2.2);
float3 past = pow(Past, 2.2);
float3 stub = pow(Stub, 2.2) * float3(1.05, 0.95, 0.8);
float3 soil = Soil * rows;
float3 lotc;
if (ground < 0.5)      lotc = lerp(soil, col[k] * rows * 1.6, far);   // sembrado: tierra cerca, cultivo de lejos
else if (ground < 1.5) lotc = past;                                  // potrero
else if (ground < 2.5) lotc = stub * lerp(1.0, rows, 0.5);           // rastrojo (con las líneas de la cosecha)
else                   lotc = soil;                                  // barbecho
lotc = lerp(past, lotc, inLot);                                      // cabecera del lote: pasto
float3 c = lerp(cut, lotc, fieldAmt);
float macro = dot(Macro, float3(0.33, 0.33, 0.33));
return c * lerp(0.8, 1.2, saturate(macro * 2.0));
"""
NORMAL_HLSL = LOT_HLSL + """
float soilW = fieldAmt * inLot * ((ground < 0.5 || ground > 2.5) ? 1.0 : 0.0) * (1.0 - far);
return normalize(lerp(NG, NS, soilW));
"""
LOT_INPUTS = ["W", "Cam", "Mask", "Cum0", "Cum1", "Fur0", "Fur1", "Gr0", "Gr1", "Lot", "Head", "Radius", "OL"]
# Origen de cada región: múltiplo de 36,4 km = mínimo común múltiplo de los lotes (400 m) y de
# los surcos (20, 35, 52, 70 cm). Así floor/frac relativos al origen dan lo mismo que en el mundo.
ORIGIN_STEP_CM = 3640000.0


def farmland_master(default_mask, rebuild=False):
    """M_Region_Farmland: se crea una vez (rebuild=True lo rehace: setup_field_dressing.py)."""
    path = f"{MAT_DIR}/M_Region_Farmland"
    if eal.does_asset_exist(path) and not rebuild:
        return eal.load_asset(path)
    mat = new_material(path)
    F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
    F2 = unreal.CustomMaterialOutputType.CMOT_FLOAT2
    world_abs = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -2700, 0)
    cam_abs = mel.create_material_expression(mat, unreal.MaterialExpressionCameraPositionWS, -2700, 150)
    origin_p = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -2700, 300)
    origin_p.set_editor_property("parameter_name", "OriginCm")
    origin_p.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0))
    # Resta con precisión de mundo grande (LWC) antes de pasar a los nodos HLSL (que trabajan en float).
    world = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -2400, 0)
    mel.connect_material_expressions(world_abs, "", world, "A")
    mel.connect_material_expressions(origin_p, "", world, "B")
    cam = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -2400, 150)
    mel.connect_material_expressions(cam_abs, "", cam, "A")
    mel.connect_material_expressions(origin_p, "", cam, "B")
    texcoord = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -2700, 450)

    def param_vec(name, default, y):
        n = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1500, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", unreal.LinearColor(*default))
        return n

    def param_scalar(name, default, y):
        n = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1500, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", default)
        return n

    def sample(tex_path, scale_cm, y, normal=False):
        # Coordenadas de la MALLA (1 = 4 m, relativas a su celda de 2 km): precisas en toda la
        # provincia. Escalas que dividen 2 km, para que no haya costura entre celdas.
        uv = custom(mat, f"return UV * (400.0 / {scale_cm:.1f});", ["UV"], F2, -2100, y)
        mel.connect_material_expressions(texcoord, "", uv, "UV")
        n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -1800, y)
        tex = eal.load_asset(tex_path)
        n.set_editor_property("texture", tex)
        n.set_editor_property("sampler_type", sampler_for(tex, normal))
        mel.connect_material_expressions(uv, "", n, "UVs")
        return n

    # Máscara de la región (zona de camino y pueblos): parámetro, cada región pone la suya.
    origin = param_vec("MaskOrigin", (0, 0, 0, 0), -600)
    size = param_vec("MaskSize", (1, 1, 0, 0), -450)
    muv = custom(mat, "return float2((W.x / 100.0 - O.x) / S.x, (W.y / 100.0 + O.y) / S.y);", ["W", "O", "S"], F2, -1800, -600)
    mel.connect_material_expressions(world, "", muv, "W")
    mel.connect_material_expressions(origin, "", muv, "O")
    mel.connect_material_expressions(size, "", muv, "S")
    mask = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1500, -600)
    mask.set_editor_property("parameter_name", "FieldMask")
    mask.set_editor_property("texture", default_mask)
    mask.set_editor_property("sampler_type", sampler_for(default_mask))
    mel.connect_material_expressions(muv, "", mask, "UVs")

    cut = sample(f"{GRASS}/T_GrassMat3_basecolor", 400.0, 0)
    past = sample(f"{GRASS}/T_GrassMat2_basecolor", 400.0, 250)
    stub = sample(f"{GRASS}/T_GrassMat4_basecolor", 400.0, 500)
    soil = sample(f"{STF_GROUND}/T_ground_dirt_01_diffuse", 400.0, 750)
    macro = sample(f"{GRASS}/T_GrassMat2_basecolor", 5000.0, 1000)
    ngrass = sample(f"{GRASS}/T_GrassMat3_normal", 400.0, 1250, normal=True)
    nsoil = sample(f"{STF_GROUND}/T_ground_dirt_01_normal", 400.0, 1500, normal=True)

    params = {"Cum0": param_vec("KindCum0", (1, 1, 1, 1), 1800), "Cum1": param_vec("KindCum1", (1, 1, 1, 1), 1950),
              "Fur0": param_vec("KindFurrow0", (70, 70, 70, 70), 2100), "Fur1": param_vec("KindFurrow1", (70, 70, 70, 70), 2250),
              "Gr0": param_vec("KindGround0", (0, 0, 0, 0), 2400), "Gr1": param_vec("KindGround1", (0, 0, 0, 0), 2550),
              "Lot": param_scalar("LotSizeCm", 40000.0, 2700), "Head": param_scalar("HeadlandCm", 400.0, 2850),
              "Radius": param_scalar("CropRadiusCm", 22000.0, 3000),
              "OL": param_vec("OriginLots", (0, 0, 0, 0), 4500)}
    colors = {f"C{i}": param_vec(f"KindColor{i}", (0.08, 0.15, 0.04, 1), 3150 + i * 150) for i in range(8)}

    color = custom(mat, COLOR_HLSL, LOT_INPUTS + ["Cut", "Past", "Stub", "Soil", "Macro"] + list(colors), F3, -600, 0)
    normal = custom(mat, NORMAL_HLSL, LOT_INPUTS + ["NG", "NS"], F3, -600, 900)
    for node in (color, normal):
        mel.connect_material_expressions(world, "", node, "W")
        mel.connect_material_expressions(cam, "", node, "Cam")
        mel.connect_material_expressions(mask, "", node, "Mask")
        for key, p in params.items():
            # Los vectores por su salida RGBA (la salida "" es RGB y el código lee .w).
            mel.connect_material_expressions(p, "RGBA" if isinstance(p, unreal.MaterialExpressionVectorParameter) else "", node, key)
    for key, n in {"Cut": cut, "Past": past, "Stub": stub, "Soil": soil, "Macro": macro}.items():
        mel.connect_material_expressions(n, "RGB", color, key)
    for key, p in colors.items():
        mel.connect_material_expressions(p, "", color, key)
    mel.connect_material_expressions(ngrass, "RGB", normal, "NG")
    mel.connect_material_expressions(nsoil, "RGB", normal, "NS")
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(normal, "", unreal.MaterialProperty.MP_NORMAL)
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -600, 1300)
    rough.set_editor_property("r", 0.92)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    log("M_Region_Farmland creado")
    return mat


def import_mask(png, folder, name):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", png)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    tex = eal.load_asset(f"{folder}/{name}")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)   # sin comprimir
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("never_stream", True)
    eal.save_loaded_asset(tex, only_if_is_dirty=False)
    return tex


def prepare_region(region_id, geo_dir, rebuild_material=False):
    """Máscara, zonas y material del suelo de una región. Devuelve el material (o None si la
    región no tiene datos de campo: correr build_fields.py)."""
    meta_path = os.path.join(geo_dir, "fieldmask.json")
    if not os.path.isfile(meta_path):
        log(f"{region_id}: sin fieldmask.json (correr build_fields.py): campo provisorio")
        return None
    spec = ensure_shared_assets()
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    folder = f"/Game/ArgenTruck/World/Regions/{region_id}/Field"
    mask = import_mask(os.path.join(geo_dir, meta["mask"]["file"]), folder, f"T_FieldMask_{region_id}")

    zones = eal.load_asset(f"{folder}/DA_FieldZones")
    if zones is None:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.FieldZoneMap)
        zones = tools.create_asset("DA_FieldZones", folder, unreal.FieldZoneMap, factory)
    if not unreal.GeoImportLibrary.import_field_zones(os.path.join(geo_dir, meta["zones"]["file"]), meta_path, zones):
        raise RuntimeError("no se pudieron importar las zonas del campo")
    roadside = os.path.join(geo_dir, "roadside.json")
    if os.path.isfile(roadside):
        log(f"{region_id}: {unreal.GeoImportLibrary.import_roadside(roadside, zones)} tramos de banquina")
        eal.save_loaded_asset(zones, only_if_is_dirty=False)   # (antes se guardaba ANTES de las banquinas: no quedaban)
    eal.save_loaded_asset(zones, only_if_is_dirty=False)

    master = farmland_master(mask, rebuild_material)
    path = f"{folder}/MI_Region_Farmland_{region_id}"
    mi = eal.load_asset(path) or tools.create_asset(path.rsplit("/", 1)[1], folder, unreal.MaterialInstanceConstant,
                                                    unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    mel.set_material_instance_texture_parameter_value(mi, "FieldMask", mask)
    # Origen de la región (cm de Unreal), en la grilla de 36,4 km, cerca del centro de la máscara.
    cx_cm = (meta["x0"] + meta["width_m"] / 2.0) * 100.0
    cy_cm = -(meta["y1"] - meta["height_m"] / 2.0) * 100.0
    ox, oy = round(cx_cm / ORIGIN_STEP_CM) * ORIGIN_STEP_CM, round(cy_cm / ORIGIN_STEP_CM) * ORIGIN_STEP_CM
    lot_cm = spec.get_editor_property("lot_size_m") * 100.0
    mel.set_material_instance_vector_parameter_value(mi, "OriginCm", unreal.LinearColor(ox, oy, 0, 0))
    mel.set_material_instance_vector_parameter_value(mi, "OriginLots", unreal.LinearColor(round(ox / lot_cm), round(oy / lot_cm), 0, 0))
    # Máscara relativa al origen: u = (Wx/100 - O.x) / ancho, v = (Wy/100 + O.y) / alto (W relativo).
    mel.set_material_instance_vector_parameter_value(mi, "MaskOrigin", unreal.LinearColor(meta["x0"] - ox / 100.0, meta["y1"] + oy / 100.0, 0, 0))
    mel.set_material_instance_vector_parameter_value(mi, "MaskSize", unreal.LinearColor(meta["width_m"], meta["height_m"], 0, 0))
    # Tipos de lote del Data Asset -> parámetros (los mismos pesos que usan las plantas).
    kinds = list(spec.get_editor_property("kinds"))[:8]
    total = sum(max(0.0, k.get_editor_property("weight")) for k in kinds) or 1.0
    cum, acc, fur, gnd = [], 0.0, [], []
    for k in kinds:
        acc += max(0.0, k.get_editor_property("weight"))
        cum.append(acc / total)
        fur.append(k.get_editor_property("row_spacing_cm") / max(1, k.get_editor_property("rows_per_mesh")))
        gnd.append(float(k.get_editor_property("ground")))
    cum += [1.0] * (8 - len(cum))
    fur += [70.0] * (8 - len(fur))
    gnd += [1.0] * (8 - len(gnd))
    for i in range(2):
        mel.set_material_instance_vector_parameter_value(mi, f"KindCum{i}", unreal.LinearColor(*cum[i * 4:i * 4 + 4]))
        mel.set_material_instance_vector_parameter_value(mi, f"KindFurrow{i}", unreal.LinearColor(*fur[i * 4:i * 4 + 4]))
        mel.set_material_instance_vector_parameter_value(mi, f"KindGround{i}", unreal.LinearColor(*gnd[i * 4:i * 4 + 4]))
    for i, k in enumerate(kinds):
        mel.set_material_instance_vector_parameter_value(mi, f"KindColor{i}", k.get_editor_property("far_color"))
    mel.set_material_instance_scalar_parameter_value(mi, "LotSizeCm", spec.get_editor_property("lot_size_m") * 100.0)
    mel.set_material_instance_scalar_parameter_value(mi, "HeadlandCm", spec.get_editor_property("headland_m") * 100.0)
    mel.set_material_instance_scalar_parameter_value(mi, "CropRadiusCm", spec.get_editor_property("crop_radius_m") * 100.0)
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    log(f"{region_id}: máscara, zonas y material del suelo listos")
    return mi


def place_region(world, region_id, geo_dir, actors_subsystem, gen_folder="Region", partitioned=False):
    """Alambrados y generador del campo en el mapa abierto (carpeta <gen_folder>/Field).
    partitioned = mapa con World Partition (D-051): el generador queda siempre cargado; los
    alambrados, por celdas."""
    folder = f"/Game/ArgenTruck/World/Regions/{region_id}/Field"
    zones = eal.load_asset(f"{folder}/DA_FieldZones")
    if zones is None:
        return 0
    for a in actors_subsystem.get_all_level_actors():
        if str(a.get_folder_path()).startswith(f"{gen_folder}/Field"):
            actors_subsystem.destroy_actor(a)
    panels = unreal.GeoImportLibrary.spawn_fence_instances(world, os.path.join(geo_dir, "fences.json"),
                                                           eal.load_asset(f"{MESH_DIR}/SM_FencePanel"),
                                                           eal.load_asset(f"{MESH_DIR}/SM_FencePost"),
                                                           FENCE_PANEL_M, CELL_M, FENCE_CULL_M, f"{gen_folder}/Field/Fences")
    if partitioned:
        # Mapa de la provincia (D-060): UN solo generador para todas las regiones, siempre cargado;
        # cada región le suma su mapa de zonas. (Antes había uno por región: 9 generadores.)
        dressing = next((a for a in actors_subsystem.get_all_level_actors()
                         if a.get_class().get_name() == "FieldDressing" and a.get_actor_label() == "FieldDressing_Province"), None)
        if dressing is None:
            dressing = actors_subsystem.spawn_actor_from_class(unreal.FieldDressing, unreal.Vector(0, 0, 0))
            dressing.set_actor_label("FieldDressing_Province")
            dressing.set_folder_path("Province/Field")
            dressing.set_editor_property("is_spatially_loaded", False)
        dressing.set_editor_property("spec", eal.load_asset(SPEC_PATH))
        maps = [m for m in dressing.get_editor_property("zone_maps") if m is not None and m != zones]
        maps.append(zones)
        dressing.set_editor_property("zone_maps", maps)
        dressing.set_editor_property("zones", None)
        log(f"{region_id}: {panels} paños de alambrado; generador de la provincia con {len(maps)} regiones")
        return panels
    dressing = actors_subsystem.spawn_actor_from_class(unreal.FieldDressing, unreal.Vector(0, 0, 0))
    dressing.set_actor_label(f"FieldDressing_{region_id}")
    dressing.set_folder_path(f"{gen_folder}/Field")
    dressing.set_editor_property("spec", eal.load_asset(SPEC_PATH))
    dressing.set_editor_property("zones", zones)
    log(f"{region_id}: {panels} paños de alambrado y el generador del campo")
    return panels
