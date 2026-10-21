"""night_sky_tools.py — cielo estrellado del reloj del día (D-061). No se ejecuta solo: lo usan
setup_night_sky.py (pone las estrellas en los mapas que ya existen), setup_day_night.py y
setup_region.py (etapa globals, al armar el cielo).

  ensure_material()   M_NightSky: estrellas calculadas, sin texturas. Tres capas (muchas tenues,
                      algunas medianas, pocas brillantes), colores apenas azulados o cálidos,
                      un parpadeo leve y una Vía Láctea suave con más estrellas adentro.
                      Se rehace si cambia MATERIAL_VERSION.
  apply(clock)        le pone al DayNightCycle la esfera (/Engine/BasicShapes/Sphere) y el material.
Cómo funciona: la esfera (50 km de radio) se lleva a la cámara en el material (World Position
Offset), así siempre queda "en el cielo". El reloj le pasa por Custom Primitive Data cuánto se
ven (0 de día, 1 de noche despejada), el giro del cielo según la hora y el eje del polo sur.
Ejemplo: night_sky_tools.apply(clock) -> a las 23:00 hay estrellas; a las 13:00, la esfera se apaga.
"""
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

MATERIAL_PATH = "/Game/ArgenTruck/World/Sky/M_NightSky"
SPHERE = "/Engine/BasicShapes/Sphere"
MATERIAL_VERSION = "2"

# Estrellas. Dir = dirección de la mirada; Axis/Angle = giro del cielo; Vis = cuánto se ven.
# Ejemplo: Dir apuntando arriba, Vis 1 -> estrellas del cielo de esa hora.
STARS_HLSL = """
float3 d = normalize(-Dir);
float horizon = smoothstep(-0.02, 0.16, d.z);
if (Vis <= 0.0 || horizon <= 0.0) return float3(0, 0, 0);
float3 k = normalize(Axis);
float c = cos(-Angle);
float s = sin(-Angle);
float3 r = d * c + cross(k, d) * s + k * dot(k, d) * (1.0 - c);

float3 gn = normalize(float3(0.45, 0.62, -0.64));
float band = exp(-pow(dot(r, gn) / 0.17, 2.0));
float3 q = r * 5.0;
float nz = 0.0;
float amp = 0.5;
for (int o = 0; o < 4; o++) {
    float3 ip = floor(q);
    float3 fp = frac(q);
    fp = fp * fp * (3.0 - 2.0 * fp);
    float n000 = frac(sin(dot(ip, float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n100 = frac(sin(dot(ip + float3(1, 0, 0), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n010 = frac(sin(dot(ip + float3(0, 1, 0), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n110 = frac(sin(dot(ip + float3(1, 1, 0), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n001 = frac(sin(dot(ip + float3(0, 0, 1), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n101 = frac(sin(dot(ip + float3(1, 0, 1), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n011 = frac(sin(dot(ip + float3(0, 1, 1), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float n111 = frac(sin(dot(ip + float3(1, 1, 1), float3(127.1, 311.7, 74.7))) * 43758.5453);
    float nx0 = lerp(lerp(n000, n100, fp.x), lerp(n010, n110, fp.x), fp.y);
    float nx1 = lerp(lerp(n001, n101, fp.x), lerp(n011, n111, fp.x), fp.y);
    nz += amp * lerp(nx0, nx1, fp.z);
    q *= 2.1;
    amp *= 0.5;
}
float3 col = float3(0.50, 0.56, 0.72) * band * saturate(nz * 1.6 - 0.35) * MilkyWay;

for (int L = 0; L < 3; L++) {
    float dens = L == 0 ? 90.0 : (L == 1 ? 45.0 : 20.0);
    float chance = L == 0 ? (0.033 + 0.07 * band) : (L == 1 ? 0.026 : 0.02);
    float radius = L == 0 ? 0.15 : (L == 1 ? 0.09 : 0.05);
    float3 p = r * dens;
    float3 cell = floor(p);
    float3 h = frac(sin(float3(dot(cell, float3(127.1, 311.7, 74.7)), dot(cell, float3(269.5, 183.3, 246.1)),
                               dot(cell, float3(113.5, 271.9, 124.6)))) * 43758.5453);
    if (h.x < chance) {
        float3 sp = cell + 0.35 + 0.3 * frac(h.zxy * 7.31 + 0.17);
        float dc = acos(saturate(dot(normalize(sp), r))) * dens;
        float glow = exp(-(dc * dc) / (radius * radius));
        float bright = L == 0 ? (0.12 + 0.35 * h.y * h.y) : (L == 1 ? (0.45 + 0.8 * h.y) : (1.2 + 2.8 * h.y * h.y));
        float tw = 1.0 + 0.18 * sin(Time * (2.0 + 4.0 * h.z) + h.y * 40.0);
        float3 tint = lerp(float3(0.78, 0.87, 1.0), float3(1.0, 0.86, 0.68), h.z);
        tint = lerp(tint, float3(1, 1, 1), 0.45);
        col += tint * bright * glow * tw;
    }
}
return col * Vis * horizon * Gain;
"""
GAIN = 1.0          # brillo general de las estrellas (con exposición mínima EV100 0)
MILKY_WAY = 1.0     # brillo de la Vía Láctea


def _cpd(mat, index, x, y, vector=False):
    """Parámetro que lee el Custom Primitive Data del componente. Ejemplo: índice 0 = visibilidad."""
    cls = unreal.MaterialExpressionVectorParameter if vector else unreal.MaterialExpressionScalarParameter
    node = mel.create_material_expression(mat, cls, x, y)
    node.set_editor_property("parameter_name", f"CPD{index}")
    node.set_editor_property("use_custom_primitive_data", True)
    node.set_editor_property("primitive_data_index", index)
    return node


def _set_if(mat, name, value):
    """Propiedad del material que puede no existir con ese nombre en esta versión (se avisa)."""
    try:
        mat.set_editor_property(name, value)
        return True
    except Exception:  # noqa: BLE001
        unreal.log_warning(f"NIGHTSKY propiedad {name} no existe en este Unreal")
        return False


def ensure_material():
    """M_NightSky (aditivo, sin luz, de dos caras, sin niebla) o el que ya existe."""
    if eal.does_asset_exist(MATERIAL_PATH):
        mat = eal.load_asset(MATERIAL_PATH)
        if eal.get_metadata_tag(mat, "NightSkyVersion") == MATERIAL_VERSION:
            return mat
        eal.delete_asset(MATERIAL_PATH)
    folder, name = MATERIAL_PATH.rsplit("/", 1)
    mat = tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    # Sin niebla: a 50 km la niebla las taparía del todo.
    _set_if(mat, "use_translucency_vertex_fog", False)
    _set_if(mat, "apply_cloud_fogging", False)

    code = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -500, 0)
    code.set_editor_property("code", STARS_HLSL)
    code.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    inputs = []
    for n in ("Dir", "Vis", "Angle", "Axis", "Time", "Gain", "MilkyWay"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        inputs.append(ci)
    code.set_editor_property("inputs", inputs)
    mel.connect_material_expressions(mel.create_material_expression(mat, unreal.MaterialExpressionCameraVectorWS, -900, -200), "", code, "Dir")
    mel.connect_material_expressions(_cpd(mat, 0, -900, -100), "", code, "Vis")
    mel.connect_material_expressions(_cpd(mat, 1, -900, 0), "", code, "Angle")
    mel.connect_material_expressions(_cpd(mat, 2, -900, 100, vector=True), "", code, "Axis")
    mel.connect_material_expressions(mel.create_material_expression(mat, unreal.MaterialExpressionTime, -900, 250), "", code, "Time")
    for n, v, y in (("Gain", GAIN, 350), ("MilkyWay", MILKY_WAY, 450)):
        k = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, y)
        k.set_editor_property("parameter_name", n)
        k.set_editor_property("default_value", v)
        mel.connect_material_expressions(k, "", code, n)
    mel.connect_material_property(code, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    # La esfera se lleva a la cámara: WPO = posición de la cámara - posición del objeto.
    cam = mel.create_material_expression(mat, unreal.MaterialExpressionCameraPositionWS, -500, 400)
    obj = mel.create_material_expression(mat, unreal.MaterialExpressionObjectPositionWS, -500, 500)
    sub = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -250, 450)
    mel.connect_material_expressions(cam, "", sub, "A")
    mel.connect_material_expressions(obj, "", sub, "B")
    mel.connect_material_property(sub, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(mat)
    eal.set_metadata_tag(mat, "NightSkyVersion", MATERIAL_VERSION)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def apply(clock):
    """Pone la esfera y el material de las estrellas en un DayNightCycle del mapa abierto."""
    comp = clock.get_editor_property("stars")
    comp.set_static_mesh(eal.load_asset(SPHERE))
    comp.set_material(0, ensure_material())
    clock.modify()
    clock.set_editor_property("star_brightness", clock.get_editor_property("star_brightness"))   # rehace la vista
    unreal.log(f"NIGHTSKY estrellas en {clock.get_actor_label()}")
