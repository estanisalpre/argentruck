"""Ciudad (D-065): modelos, materiales y la MANZANA DE PRUEBA en L_Proto_Depot.

  1. Texturas: vereda (SourceArt/City/Sidewalk, de Tools/Textures/make_sidewalk.py) y árboles (SourceArt/City/Trees).
  2. MPC_City (la hora para las lámparas) y materiales:
       M_CityBuilding   colores de vértice; las paredes (alfa 1) toman el color de cada casa (datos de la instancia 0..4);
                        de noche, las ventanas (alfa 0,5) de las casas con luz (dato 5) brillan hasta su hora (dato 6)
       M_CityLamp       el farol; la lámpara (alfa 1) se prende entre OnHour y OffHour con el retraso de cada farol
       M_CitySidewalk   baldosas de 64 panes; MI_CitySidewalk_0..4 = gris, blanca, amarilla, rosada, terracota
       M_CityTreeBark / M_CityTreeLeaves (hojas recortadas, de dos caras) + una instancia por juego de texturas
  3. Mallas: SourceArt/City/<Id>/SM_City_<Id>.fbx (casas, edificios, muros, farol: Nanite; colisión de caja, el farol su
     forma) y SourceArt/City/Trees/<Id>/ (árboles: sin Nanite, por las hojas recortadas; 3 LOD; colisión en los troncos).
  4. DA_CityCatalog (de SourceArt/City/catalog.json) y DA_CityLights (horario 19:30 a 6:30, luz amarillenta y tenue).
  5. L_Proto_Depot: borra la ciudad anterior y arma la de SourceArt/Geo/_CityTest/city.json (build_city_test.py): piso
     (UGeoImportLibrary.build_city_meshes), casas/faroles/árboles (spawn_city_props) y el PlayerStart "Ciudad"
     (ArgenTruck.Mapa 2 aparece ahí).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_city.py --gui
PRUEBA DE CARGA (D-065): con Saved/city_args.json = {"target": "load"} (y "tree_lods": false para medir sin los LOD de los árboles) arma la grilla de SourceArt/Geo/_CityLoad/city.json
(build_city_test.py --grid 15) en L_Proto_CityLoad, una copia del mapa de prueba (la crea si no está), con piso de pasto
alrededor. El archivo de argumentos se borra al leerlo (la próxima corrida vuelve a la manzana de prueba).
"""
import json
import os

import unreal

ROOT = unreal.Paths.project_dir()
SRC = os.path.join(ROOT, "SourceArt", "City")
CITY_JSON = os.path.join(ROOT, "SourceArt", "Geo", "_CityTest", "city.json")
BASE = "/Game/ArgenTruck/World/City"
MESH_DIR, TREE_DIR, TEX_DIR, MAT_DIR = f"{BASE}/Meshes", f"{BASE}/Trees", f"{BASE}/Textures", f"{BASE}/Materials"
TEST_DIR = f"{BASE}/Test"                        # piso de la manzana de prueba (se rehace cada vez)
DATA_DIR = "/Game/ArgenTruck/Data/City"
MAP = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
ARGS_FILE = os.path.join(ROOT, "Saved", "city_args.json")
LOAD = {"json": os.path.join(ROOT, "SourceArt", "Geo", "_CityLoad", "city.json"), "map": "/Game/ArgenTruck/Maps/Prototype/L_Proto_CityLoad",
        "dir": f"{BASE}/Load"}
REGION_MATS = "/Game/ArgenTruck/World/Materials"
MAT_VERSION = "5"
CELL_M = 400.0
# Las 5 veredas: tinte sobre la textura gris (lineal). Ver city_style.json (mismo orden).
SIDEWALK_TINTS = [("Gris", (0.80, 0.79, 0.77)), ("Blanca", (1.08, 1.07, 1.04)), ("Amarilla", (1.05, 0.92, 0.62)),
                  ("Rosada", (1.0, 0.78, 0.74)), ("Terracota", (0.86, 0.55, 0.43))]
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("CITYSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def log(msg):
    unreal.log("CITYSETUP " + msg)


# --- 1. Texturas ---------------------------------------------------------------------------------------------------

def import_texture(png, kind):
    """kind: color (sRGB), normal o mask (lineal). Ejemplo: T_CitySidewalk_N.png -> normal."""
    name = os.path.splitext(os.path.basename(png))[0]
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", png)
    task.set_editor_property("destination_path", TEX_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    tex = eal.load_asset(f"{TEX_DIR}/{name}")
    if tex is None:
        fail(f"no se importó {name}")
    if kind == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind == "mask":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex, only_if_is_dirty=False)
    return tex


# --- 2. Materiales ---------------------------------------------------------------------------------------------------

def new_material(name):
    """Material nuevo (o None si ya existe con esta versión)."""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
        if eal.get_metadata_tag(mat, "CityMatVersion") == MAT_VERSION:
            return None
        eal.delete_asset(path)
    return tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())


def finish(mat, instanced=False):
    """Compila y guarda. instanced: se usa en instancias y con Nanite (casas, faroles, árboles). Hay que marcarlo ANTES de
    guardar: si no, el editor lo marca recién al usarlo, no se guarda, y jugando se ve el material gris por defecto."""
    if instanced:
        mat.set_editor_property("used_with_instanced_static_meshes", True)
        mat.set_editor_property("used_with_nanite", True)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "CityMatVersion", MAT_VERSION)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)


def const(mat, value, x, y):
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    c.set_editor_property("r", value)
    return c


def custom(mat, code, inputs, out_type, x, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property("code", code)
    node.set_editor_property("output_type", out_type)
    ins = []
    for n in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    node.set_editor_property("inputs", ins)
    return node


def instance_data(mat, index, x, y):
    """Número propio de cada instancia (Per Instance Custom Data). Ejemplo: 0 = rojo del color de la pared."""
    node = mel.create_material_expression(mat, unreal.MaterialExpressionPerInstanceCustomData, x, y)
    node.set_editor_property("data_index", index)
    return node


def texture_param(mat, name, tex, sampler, x, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("texture", tex)
    node.set_editor_property("sampler_type", sampler)
    return node


def ensure_mpc():
    path = f"{DATA_DIR}/MPC_City"
    mpc = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        "MPC_City", DATA_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    # Solo se AGREGAN los que faltan: cada parámetro tiene un identificador propio y los materiales lo guardan; si se
    # rehacen, los materiales ya hechos quedan apuntando a uno que no existe ("invalid parameter None") y se ven grises.
    params = list(mpc.get_editor_property("scalar_parameters"))
    have = {str(p.get_editor_property("parameter_name")) for p in params}
    for n, v in (("Hour", 12.0), ("OnHour", 19.5), ("OffHour", 6.5), ("Daylight", 1.0)):
        if n not in have:
            p = unreal.CollectionScalarParameter()
            p.set_editor_property("parameter_name", n)
            p.set_editor_property("default_value", v)
            params.append(p)
    if len(params) != len(have):
        mpc.set_editor_property("scalar_parameters", params)
        eal.save_loaded_asset(mpc, only_if_is_dirty=False)
    return mpc


# Alfa del color de vértice: 1 = pared para pintar, 0,5 = ventana, 0 = lo demás.
BUILDING_HLSL = """
float wall = saturate((Mask - 0.75) * 4.0);
float l = dot(VC, float3(0.2126, 0.7152, 0.0722));
float k = clamp(l / max(WallLum, 0.02), 0.3, 1.5);
float3 painted = float3(R, G, B) * k;
return lerp(VC, painted, wall * saturate(Amount));
"""

# Ventanas de noche: si la casa tiene luz (On) y todavía no es su hora de apagar (Off: 22,5 a 26 = 2 de la mañana).
# Ejemplo: Off 23,5 -> a las 21 prendida, a la 0:30 apagada; de día (Daylight alto) nunca.
WINDOW_HLSL = """
float win = saturate(1.0 - abs(Mask - 0.5) * 4.0);
bool evening = Hour >= 12.0 ? (Hour < Off) : (Hour + 24.0 < Off);
float dark = saturate((0.45 - Daylight) / 0.25);
return (On > 0.5 && evening) ? float3(1.0, 0.72, 0.42) * Glow * win * dark : float3(0, 0, 0);
"""

LAMP_HLSL = """
float d = Delay / 60.0;
float on1 = fmod(OnHour + d, 24.0);
float off1 = fmod(OffHour + d, 24.0);
bool lit = on1 <= off1 ? (Hour >= on1 && Hour < off1) : (Hour >= on1 || Hour < off1);
float day = lerp(1.0, 0.35, saturate(Daylight));
return lit ? float3(1.0, 0.70, 0.36) * Glow * Mask * day : float3(0, 0, 0);
"""


def ensure_materials(mpc, sidewalk_tex, tree_tex):
    """Los materiales de la ciudad. tree_tex: texturas por defecto de los de árboles (un parámetro sin textura no compila)."""
    m = new_material("M_CityBuilding")
    if m:
        vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -900, 0)
        code = custom(m, BUILDING_HLSL, ["VC", "Mask", "R", "G", "B", "Amount", "WallLum"],
                      unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 0)
        mel.connect_material_expressions(vc, "", code, "VC")
        mel.connect_material_expressions(vc, "A", code, "Mask")
        for i, n in enumerate(("R", "G", "B", "Amount", "WallLum")):
            mel.connect_material_expressions(instance_data(m, i, -900, 150 + i * 90), "", code, n)
        mel.connect_material_property(code, "", unreal.MaterialProperty.MP_BASE_COLOR)
        lights = custom(m, WINDOW_HLSL, ["Mask", "On", "Off", "Hour", "Daylight", "Glow"],
                        unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 700)
        mel.connect_material_expressions(vc, "A", lights, "Mask")
        mel.connect_material_expressions(instance_data(m, 5, -900, 650), "", lights, "On")
        mel.connect_material_expressions(instance_data(m, 6, -900, 740), "", lights, "Off")
        for i, n in enumerate(("Hour", "Daylight")):
            cp = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -900, 830 + i * 80)
            cp.set_editor_property("collection", mpc)
            cp.set_editor_property("parameter_name", n)
            mel.connect_material_expressions(cp, "", lights, n)
        wg = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 1000)
        wg.set_editor_property("parameter_name", "WindowGlow")
        wg.set_editor_property("default_value", 6.0)
        mel.connect_material_expressions(wg, "", lights, "Glow")
        mel.connect_material_property(lights, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.connect_material_property(const(m, 0.85, -400, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
        finish(m, instanced=True)
    m = new_material("M_CityLamp")
    if m:
        vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -900, 0)
        mel.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)
        code = custom(m, LAMP_HLSL, ["Mask", "Delay", "Hour", "OnHour", "OffHour", "Daylight", "Glow"],
                      unreal.CustomMaterialOutputType.CMOT_FLOAT3, -400, 200)
        mel.connect_material_expressions(vc, "A", code, "Mask")
        mel.connect_material_expressions(instance_data(m, 0, -900, 200), "", code, "Delay")
        for i, n in enumerate(("Hour", "OnHour", "OffHour", "Daylight")):
            p = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -900, 300 + i * 80)
            p.set_editor_property("collection", mpc)
            p.set_editor_property("parameter_name", n)
            mel.connect_material_expressions(p, "", code, n)
        g = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 650)
        g.set_editor_property("parameter_name", "Glow")
        g.set_editor_property("default_value", 150.0)      # la lámpara se tiene que ver prendida desde lejos
        mel.connect_material_expressions(g, "", code, "Glow")
        mel.connect_material_property(code, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.connect_material_property(const(m, 0.5, -400, 50), "", unreal.MaterialProperty.MP_ROUGHNESS)
        finish(m, instanced=True)
    m = new_material("M_CitySidewalk")
    if m:
        uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1200, 0)
        tiling = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -1200, 120)
        tiling.set_editor_property("parameter_name", "Tiling")
        tiling.set_editor_property("default_value", 1.0 / 1.6)          # la textura cubre 1,6 m
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -1000, 50)
        mel.connect_material_expressions(uv, "", mul, "A")
        mel.connect_material_expressions(tiling, "", mul, "B")
        bc = texture_param(m, "BaseColor", sidewalk_tex["BC"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -800, -200)
        nm = texture_param(m, "Normal", sidewalk_tex["N"], unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -800, 100)
        rm = texture_param(m, "Rough", sidewalk_tex["R"], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -800, 400)
        for t in (bc, nm, rm):
            mel.connect_material_expressions(mul, "", t, "UVs")
        tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -800, -400)
        tint.set_editor_property("parameter_name", "Tint")
        tint.set_editor_property("default_value", unreal.LinearColor(0.8, 0.79, 0.77, 1.0))
        cm = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, -250)
        mel.connect_material_expressions(bc, "RGB", cm, "A")
        mel.connect_material_expressions(tint, "", cm, "B")
        mel.connect_material_property(cm, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)
        mel.connect_material_property(rm, "R", unreal.MaterialProperty.MP_ROUGHNESS)
        finish(m)
    m = new_material("M_CityTreeBark")
    if m:
        t = texture_param(m, "BaseTex", tree_tex["T_TREE_CITY_Bark.png"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -600, 0)
        mel.connect_material_property(t, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(const(m, 0.9, -300, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
        finish(m, instanced=True)
    m = new_material("M_CityTreeLeaves")
    if m:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property("two_sided", True)
        t = texture_param(m, "BaseTex", tree_tex["T_TREE_CITY_Leaves.png"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -600, 0)
        mel.connect_material_property(t, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(t, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
        mel.connect_material_property(const(m, 0.8, -300, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
        finish(m, instanced=True)
    mats = {n: eal.load_asset(f"{MAT_DIR}/{n}") for n in ("M_CityBuilding", "M_CityLamp", "M_CitySidewalk", "M_CityTreeBark", "M_CityTreeLeaves")}
    # Las 5 veredas.
    sidewalks = []
    for i, (name, tint) in enumerate(SIDEWALK_TINTS):
        sidewalks.append(material_instance(f"MI_CitySidewalk_{i}", mats["M_CitySidewalk"],
                                           vectors={"Tint": unreal.LinearColor(*tint, 1.0)}))
    return mats, sidewalks


def material_instance(name, parent, vectors=None, textures=None):
    path = f"{MAT_DIR}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for k, v in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, k, v)
    for k, v in (textures or {}).items():
        mel.set_material_instance_texture_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


# --- 3. Mallas ---------------------------------------------------------------------------------------------------------

def import_mesh(fbx, dest, name, nanite):
    path = f"{dest}/{name}"
    options = unreal.FbxImportUI()
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    data = options.static_mesh_import_data
    data.set_editor_property("auto_generate_collision", False)
    data.set_editor_property("generate_lightmap_u_vs", False)
    data.set_editor_property("combine_meshes", True)
    data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("options", options)
    tools.import_asset_tasks([task])
    mesh = eal.load_asset(path)
    if mesh is None:
        fail(f"no se importó {name}")
    nan = mesh.get_editor_property("nanite_settings")
    nan.enabled = nanite
    mesh.set_editor_property("nanite_settings", nan)
    return mesh


def set_slots(mesh, materials):
    """Pone los materiales por orden de ranura. Ejemplo: árbol -> [corteza, hojas]."""
    slots = mesh.get_editor_property("static_materials")
    for i, slot in enumerate(slots):
        slot.set_editor_property("material_interface", materials[min(i, len(materials) - 1)])
        slots[i] = slot
    mesh.set_editor_property("static_materials", slots)


def trunk_collision(mesh, boxes):
    """Cajas de colisión en los troncos (de catalog.json, cm): se choca con el tronco, no con el follaje.
    Ejemplo: árbol común -> una caja de 40 x 40 x 300 cm en el pie."""
    if not boxes:
        return
    if mesh.get_editor_property("body_setup") is None:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    body = mesh.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    for elems in ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems"):
        agg.set_editor_property(elems, [])
    out = []
    for b in boxes:
        k = unreal.KBoxElem()
        k.set_editor_property("center", unreal.Vector(*b["center"]))
        k.set_editor_property("x", b["size"][0])
        k.set_editor_property("y", b["size"][1])
        k.set_editor_property("z", b["size"][2])
        out.append(k)
    agg.set_editor_property("box_elems", out)
    body.set_editor_property("agg_geom", agg)
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)


# Versiones simplificadas de los árboles (sin Nanite): (porcentaje de triángulos, tamaño en pantalla desde el que se usa).
# Ejemplo: a ~120 m un árbol ocupa menos del 25 % del alto de la pantalla -> 35 % de los triángulos.
TREE_LODS = [(1.0, 1.0), (0.35, 0.25), (0.12, 0.08)]


def tree_lods(mesh, enabled=True):
    """Arma los LOD de un árbol. Devuelve cuántos quedaron. enabled = False: un solo LOD (para medir sin ellos)."""
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    opts_cls = getattr(unreal, "StaticMeshReductionOptions", None) or getattr(unreal, "EditorScriptingMeshReductionOptions")
    set_cls = getattr(unreal, "StaticMeshReductionSettings", None) or getattr(unreal, "EditorScriptingMeshReductionSettings")
    opts = opts_cls()
    opts.set_editor_property("auto_compute_lod_screen_size", False)
    settings = []
    for pct, size in (TREE_LODS if enabled else TREE_LODS[:1]):
        st = set_cls()
        st.set_editor_property("percent_triangles", pct)
        st.set_editor_property("screen_size", size)
        settings.append(st)
    opts.set_editor_property("reduction_settings", settings)
    return sme.set_lods(mesh, opts)


def box_collision(mesh):
    """Una caja (el tamaño de la casa) en vez de la forma exacta: mucho más liviano para la física con miles de casas.
    Ejemplo: city_house -> una caja de 8,7 x 7,4 x 7 m."""
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sme.remove_collisions(mesh)
    sme.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    body = mesh.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)


def complex_collision(mesh):
    body = mesh.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)


# --- Todo ----------------------------------------------------------------------------------------------------------------

def main():
    args = json.load(open(ARGS_FILE, encoding="utf-8")) if os.path.exists(ARGS_FILE) else {}
    if os.path.exists(ARGS_FILE):
        os.remove(ARGS_FILE)
    catalog_json = json.load(open(os.path.join(SRC, "catalog.json"), encoding="utf-8"))["models"]
    sidewalk_tex = {k: import_texture(os.path.join(SRC, "Sidewalk", f"T_CitySidewalk_{k}.png"), kind)
                    for k, kind in (("BC", "color"), ("N", "normal"), ("R", "mask"))}
    tree_tex = {}
    for f in sorted(os.listdir(os.path.join(SRC, "Trees"))):
        if f.lower().endswith(".png"):
            tree_tex[f] = import_texture(os.path.join(SRC, "Trees", f), "color")
    mpc = ensure_mpc()
    mats, sidewalks = ensure_materials(mpc, sidewalk_tex, tree_tex)
    log(f"materiales listos ({len(sidewalks)} veredas, {len(tree_tex)} texturas de árboles)")

    catalog = {}
    for m in catalog_json:
        is_tree = m["kind"] == "tree"
        src = os.path.join(SRC, "Trees", m["id"]) if is_tree else os.path.join(SRC, m["id"])
        fbx = os.path.join(src, f"SM_City_{m['id']}.fbx")
        if not os.path.exists(fbx):
            fail(f"falta {fbx} (correr make_city_models.py)")
        mesh = import_mesh(fbx, TREE_DIR if is_tree else MESH_DIR, f"SM_City_{m['id']}", nanite=not is_tree)
        if is_tree and m.get("textures"):
            tx = m["textures"]
            bark = material_instance(f"MI_City_{tx['Bark'][2:-9]}_Bark", mats["M_CityTreeBark"],
                                     textures={"BaseTex": tree_tex[tx["Bark"]]})
            leaves = material_instance(f"MI_City_{tx['Leaves'][2:-11]}_Leaves", mats["M_CityTreeLeaves"],
                                       textures={"BaseTex": tree_tex[tx["Leaves"]]}) if "Leaves" in tx else bark
            set_slots(mesh, [bark, leaves])
        elif m["kind"] == "lamp":
            set_slots(mesh, [mats["M_CityLamp"]])
        else:
            set_slots(mesh, [mats["M_CityBuilding"]])
        if m["kind"] == "lamp":
            complex_collision(mesh)          # el farol: su forma (una caja taparía el aire bajo el brazo)
        elif not is_tree:
            box_collision(mesh)
        else:
            trunk_collision(mesh, m.get("collision", []))
            lods = tree_lods(mesh, args.get("tree_lods", True))
            if args.get("tree_lods", True) and lods < len(TREE_LODS):
                log(f"{m['id']}: solo {lods} LOD")
        eal.save_loaded_asset(mesh, only_if_is_dirty=False)
        light = m.get("light", [0, 0, 0])
        entry = unreal.CityModel()
        entry.set_editor_property("mesh", mesh)
        entry.set_editor_property("kind", m["kind"])
        entry.set_editor_property("wall_lum", float(m.get("wall_lum", 1.0)))
        entry.set_editor_property("light_offset", unreal.Vector(*light))
        catalog[m["id"]] = entry
    log(f"{len(catalog)} modelos importados")

    def data_asset(name, cls):
        path = f"{DATA_DIR}/{name}"
        if eal.does_asset_exist(path):
            return eal.load_asset(path)
        f = unreal.DataAssetFactory()
        f.set_editor_property("data_asset_class", cls)
        return tools.create_asset(name, DATA_DIR, cls, f)

    cat = data_asset("DA_CityCatalog", unreal.CityCatalog)
    cat.modify()
    cat.set_editor_property("models", catalog)
    eal.save_loaded_asset(cat, only_if_is_dirty=False)
    lights = data_asset("DA_CityLights", unreal.CityLightsSpec)
    lights.modify()
    lights.set_editor_property("params", mpc)
    lights.set_editor_property("on_hour", 19.5)        # pedido del usuario: 19:30 (D-065)
    eal.save_loaded_asset(lights, only_if_is_dirty=False)

    # --- 5. La manzana de prueba en L_Proto_Depot (o la grilla de carga en L_Proto_CityLoad) ---
    target = args.get("target")
    city_json, map_path, test_dir = CITY_JSON, MAP, TEST_DIR
    if target == "load":
        city_json, map_path, test_dir = LOAD["json"], LOAD["map"], LOAD["dir"]
        if not eal.does_asset_exist(map_path):
            # Copia del mapa de prueba con "Guardar como" (duplicate_asset de un mapa y abrirlo enseguida tira el editor:
            # la copia queda tomada en memoria). Después del guardado, el mapa abierto ES la copia.
            if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP):
                fail("no se pudo abrir L_Proto_Depot")
            if not unreal.EditorLoadingAndSavingUtils.save_map(unreal.EditorLevelLibrary.get_editor_world(), map_path):
                fail("no se pudo guardar la copia L_Proto_CityLoad")
    if str(unreal.EditorLevelLibrary.get_editor_world().get_path_name()).split(".")[0] != map_path and \
            not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(map_path):
        fail(f"no se pudo abrir {map_path}")
    old = [a for a in actors.get_all_level_actors() if str(a.get_folder_path()).startswith("City")]
    for a in old:
        actors.destroy_actor(a)
    if eal.does_directory_exist(test_dir):
        eal.delete_directory(test_dir)
    # Calle: el asfalto de las rutas (el de calles del pack, M_Asphalt_Master, sale con charcos en estas mallas).
    groups_mats = {"street": eal.load_asset(f"{REGION_MATS}/MI_Region_Asphalt"),
                   "curb": eal.load_asset(f"{REGION_MATS}/MI_Region_Concrete"),
                   "lot": eal.load_asset(f"{REGION_MATS}/MI_Region_Grass"),
                   "park": eal.load_asset(f"{REGION_MATS}/MI_Region_Grass"),
                   "pit": eal.load_asset(f"{REGION_MATS}/MI_Region_Dirt")}
    for i, s in enumerate(sidewalks):
        groups_mats[f"sidewalk_{i}"] = s
    city = json.load(open(city_json, encoding="utf-8"))
    missing = [g for g in city["groups"] if groups_mats.get(g) is None]
    if missing:
        fail(f"faltan materiales para {missing}")
    world = unreal.EditorLevelLibrary.get_editor_world()
    meshes, locations = unreal.GeoImportLibrary.build_city_meshes(city_json, test_dir, [groups_mats[g] for g in city["groups"]], CELL_M)
    for mesh, loc in zip(meshes, locations):
        a = actors.spawn_actor_from_object(mesh, loc)
        a.set_actor_label(mesh.get_name())
        a.set_folder_path("City")
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        a.static_mesh_component.set_editor_property("visible_in_ray_tracing", False)
    count = unreal.GeoImportLibrary.spawn_city_props(world, city_json, cat, lights, CELL_M, "City/Props")
    if "grid" in city:
        # Piso de pasto alrededor de la grilla (el piso del mapa de prueba no llega hasta acá). Un cubo de 1 m escalado.
        g = city["grid"]
        half = g["n"] * g["spacing_m"] / 2 + 300.0
        ground = actors.spawn_actor_from_object(eal.load_asset("/Engine/BasicShapes/Cube"),
                                                unreal.Vector(g["center"][0] * 100, g["center"][1] * 100, -51.0))
        ground.set_actor_scale3d(unreal.Vector(half * 2, half * 2, 1.0))
        ground.static_mesh_component.set_material(0, groups_mats["park"])
        ground.set_actor_label("City_Ground")
        ground.set_folder_path("City")
    st = city["start"]
    start = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(st["x"] * 100, -st["y"] * 100, st["z"] * 100 + 90),
                                          unreal.Rotator(0, 0, st["yaw"]))
    start.set_actor_label("PlayerStart_Ciudad")
    start.set_editor_property("player_start_tag", "Ciudad")
    start.set_folder_path("City")
    eal.save_directory(test_dir, only_if_is_dirty=False)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log(f"CITYSETUP_DONE {len(meshes)} mallas de piso, {count} instancias (casas, faroles, árboles), {len(old)} actores viejos borrados")
    unreal.SystemLibrary.quit_editor()


main()
