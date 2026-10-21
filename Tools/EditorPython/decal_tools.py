"""decal_tools.py — manchas de aceite, frenadas y asfalto de las estaciones (D-060). No se ejecuta
solo: lo usan setup_gas_stations.py (materiales y estaciones) y setup_region.py (etapa "decals":
frenadas y manchas sobre las rutas).

  ensure_materials()       M_Decal_Oil, M_Decal_Skid (sin texturas: formas calculadas con ruido) y
                           M_GS_Asphalt (la textura de asfalto con granitos del pack CitySample, más
                           clara que la de la ruta). Se rehacen si cambia MATERIAL_VERSION.
  road_decals(...)         dónde van las frenadas y manchas de una región, a partir de roads.json:
                           pocas (una frenada cada ~3 km de ruta, manchas en algunos cruces).
Ejemplo: decal_tools.ensure_materials()["oil"] -> el material de las manchas de aceite.
"""
import math
import random

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

DECAL_DIR = "/Game/ArgenTruck/World/Decals"
GS_MAT_DIR = "/Game/ArgenTruck/World/GasStations/Materials"
ASPHALT_TEX = "/Game/UnrealDrive_CitySample/Textures/Asphalt_Road/8K_Albedo"
MATERIAL_VERSION = "2"
ASPHALT_BRIGHTNESS = 1.6     # más clarito que la ruta (pedido del usuario)

# Ruido de valores (4 octavas) en UV: la base de las dos formas. Ejemplo: N(UV * 5) -> 0..1.
NOISE = """
float2 q = UV * Scale;
float n = 0.0; float a = 0.5;
for (int i = 0; i < 4; i++) {
    float2 ip = floor(q); float2 fp = frac(q);
    float h00 = frac(sin(dot(ip, float2(127.1, 311.7))) * 43758.5453);
    float h10 = frac(sin(dot(ip + float2(1, 0), float2(127.1, 311.7))) * 43758.5453);
    float h01 = frac(sin(dot(ip + float2(0, 1), float2(127.1, 311.7))) * 43758.5453);
    float h11 = frac(sin(dot(ip + float2(1, 1), float2(127.1, 311.7))) * 43758.5453);
    float2 u = fp * fp * (3.0 - 2.0 * fp);
    n += a * lerp(lerp(h00, h10, u.x), lerp(h01, h11, u.x), u.y);
    q *= 2.03; a *= 0.5;
}
"""
# Mancha: una forma redonda con el borde irregular y el centro más cargado.
OIL_HLSL = NOISE + """
float r = length(UV - 0.5) * 2.0;
float shape = 1.0 - smoothstep(0.35, 0.95, r + (n - 0.5) * 0.7);
return saturate(shape * (0.45 + 0.55 * n) * 0.85);
"""
# Frenada: dos huellas paralelas a lo largo de U, cortadas por el ruido y que se desvanecen al final.
SKID_HLSL = NOISE + """
float y = UV.y;
float t1 = smoothstep(0.16, 0.22, y) * (1.0 - smoothstep(0.34, 0.40, y));
float t2 = smoothstep(0.60, 0.66, y) * (1.0 - smoothstep(0.78, 0.84, y));
float ends = smoothstep(0.0, 0.08, UV.x) * (1.0 - smoothstep(0.55, 1.0, UV.x));
return saturate((t1 + t2) * ends * (0.35 + 0.75 * n) * 0.8);
"""


def _fresh(path):
    """Material nuevo si no existe o si cambió la versión; si no, None (se usa el que hay)."""
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
        if eal.get_metadata_tag(mat, "DecalVersion") == MATERIAL_VERSION:
            return None
        eal.delete_asset(path)
    folder, name = path.rsplit("/", 1)
    return tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())


def _custom(mat, code, scale, x, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property("code", code)
    node.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    inputs = []
    for n in ("UV", "Scale"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        inputs.append(ci)
    node.set_editor_property("inputs", inputs)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, x - 300, y)
    mel.connect_material_expressions(uv, "", node, "UV")
    sc = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x - 300, y + 120)
    sc.set_editor_property("r", scale)
    mel.connect_material_expressions(sc, "", node, "Scale")
    return node


def _decal_material(path, code, scale, color, roughness):
    mat = _fresh(path)
    if mat is None:
        return eal.load_asset(path)
    # Primero el modo y después el tipo: al cambiar el tipo, Unreal compila y un decal opaco da error.
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    opacity = _custom(mat, code, scale, -400, 200)
    mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 100)
    r.set_editor_property("r", roughness)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "DecalVersion", MATERIAL_VERSION)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def _asphalt_material():
    """M_GS_Asphalt: la textura de asfalto con granitos (UV del playón: se repite cada 4 m), más clara
    y por el color de los vértices (blanco = tal cual)."""
    path = f"{GS_MAT_DIR}/M_GS_Asphalt"
    mat = _fresh(path)
    if mat is None:
        return eal.load_asset(path)
    tex = eal.load_asset(ASPHALT_TEX)
    sample = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -700, 0)
    sample.set_editor_property("texture", tex)
    if tex and tex.get_editor_property("virtual_texture_streaming"):
        sample.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_COLOR)
    bright = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 0)
    bright.set_editor_property("const_b", ASPHALT_BRIGHTNESS)
    mel.connect_material_expressions(sample, "RGB", bright, "A")
    vc = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -700, 250)
    tint = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 50)
    mel.connect_material_expressions(bright, "", tint, "A")
    mel.connect_material_expressions(vc, "", tint, "B")
    mel.connect_material_property(tint, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -200, 200)
    r.set_editor_property("r", 0.8)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "DecalVersion", MATERIAL_VERSION)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def ensure_materials():
    """Los tres materiales: {"oil": ..., "skid": ..., "asphalt": ...}."""
    return {
        "oil": _decal_material(f"{DECAL_DIR}/M_Decal_Oil", OIL_HLSL, 5.0, (0.012, 0.010, 0.008), 0.15),
        "skid": _decal_material(f"{DECAL_DIR}/M_Decal_Skid", SKID_HLSL, 7.0, (0.008, 0.008, 0.008), 0.6),
        "asphalt": _asphalt_material(),
    }


# --- Rutas -------------------------------------------------------------------------------------------
MAIN_ROADS = {"motorway", "trunk", "primary", "secondary"}
SKID_PER_KM = 0.35       # frenadas por km de ruta (una cada ~3 km)
OIL_PER_KM = 0.15        # manchas sueltas por km (en la banquina o el carril)
JUNCTION_OIL = 0.5       # probabilidad de una mancha en cada cruce de rutas


def _point_at(xy, z, s):
    """Punto, dirección y altura a la distancia s (m) de una polilínea."""
    acc = 0.0
    for i in range(len(xy) - 1):
        a, b = xy[i], xy[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + seg >= s and seg > 0:
            t = (s - acc) / seg
            d = ((b[0] - a[0]) / seg, (b[1] - a[1]) / seg)
            zz = z[i] + (z[i + 1] - z[i]) * t if z else 0.0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), d, zz
        acc += seg
    return None


def road_decals(roads, region_id, half_width):
    """Frenadas y manchas de una región: [(tipo, x, y, z, rumbo°, largo cm, ancho cm)] en metros del
    marco (rumbo en Unreal). Siempre las mismas (sorteo fijo por región). half_width(edge) = medio
    ancho de la calzada (m)."""
    rng = random.Random(f"decals-{region_id}")
    out = []
    degree = {}
    for e in roads["edges"]:
        for k in ("from", "to"):
            degree[e[k]] = degree.get(e[k], 0) + 1
    for e in roads["edges"]:
        if e["highway"].replace("_link", "") not in MAIN_ROADS or e.get("bridge") or len(e["xy"]) < 2 or not e.get("z"):
            continue
        length = e["length_m"]
        hw = half_width(e)
        for kind, per_km in (("skid", SKID_PER_KM), ("oil", OIL_PER_KM)):
            count = int(length / 1000.0 * per_km + rng.random())
            for _ in range(count):
                found = _point_at(e["xy"], e["z"], rng.uniform(20.0, max(21.0, length - 20.0)))
                if not found:
                    continue
                (x, y), d, z = found
                # De costado: en un carril (frenada) o cerca del borde (mancha).
                side = rng.choice((-1.0, 1.0)) if not e.get("oneway") else rng.uniform(-1.0, 1.0)
                lateral = side * hw * (0.5 if kind == "skid" else rng.uniform(0.3, 0.9))
                nx, ny = -d[1], d[0]
                px, py = x + nx * lateral, y + ny * lateral
                yaw = math.degrees(math.atan2(-d[1], d[0])) + (rng.uniform(-4.0, 4.0) if kind == "skid" else rng.uniform(0, 360))
                if kind == "skid":
                    out.append(("skid", px, py, z, yaw, rng.uniform(800.0, 2200.0), 190.0))
                else:
                    s = rng.uniform(70.0, 160.0)
                    out.append(("oil", px, py, z, yaw, s, s * rng.uniform(0.6, 1.0)))
        # Cruces de rutas: alguna mancha justo en el cruce (donde los camiones frenan y doblan).
        for k, i in (("from", 0), ("to", -1)):
            if degree.get(e[k], 0) >= 3 and rng.random() < JUNCTION_OIL / 2:
                x, y = e["xy"][i]
                s = rng.uniform(90.0, 200.0)
                out.append(("oil", x + rng.uniform(-3, 3), y + rng.uniform(-3, 3), e["z"][i], rng.uniform(0, 360), s, s * 0.8))
    return out
