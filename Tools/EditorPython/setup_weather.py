"""Fase 6: clima. Prepara datos y coloca el sistema de clima (AWeatherSystem) en L_Proto_Depot.

  1. DA_Weather (Data/Climate, UWeatherSpec): cómo es cada estado. Si ya existe NO se pisa.
  2. Importa SourceArt/Data/Climate/DT_Climate_Pampa.csv como DT_Climate_Pampa (filas
     FClimateMonth, normales del SMN 1991-2020). Si ya existe, lo REIMPORTA.
  3. Material de lluvia M_Rain (Materials): gotas que caen, en un nodo HLSL (se rehace siempre).
     MPC_Weather (lluvia global para los vidrios) y M_ScreenRainDrops (gotas en la pantalla).
  4. Pone el actor "WeatherSystem" (carpeta Lighting) conectado a las nubes y a la niebla, con
     los tres telones de lluvia (5, 15 y 40 m de radio) y las gotas de pantalla.

Re-ejecutable. Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_weather.py --gui
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
DATA_DIR = "/Game/ArgenTruck/Data/Climate"
CSV = "SourceArt/Data/Climate/DT_Climate_Pampa.csv"
MAT_DIR = "/Game/ArgenTruck/Materials"
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
# Telones (el cilindro del motor mide 1 x 1 x 1 m): cerca 5 m de radio, medio 15, lejos 40.
CURTAINS = {"rain_curtain": (10.0, 10.0, 14.0), "rain_curtain_mid": (30.0, 30.0, 30.0), "rain_curtain_far": (80.0, 80.0, 50.0)}
MPC_PATH = f"{MAT_DIR}/MPC_Weather"
# Gotas en la pantalla (como lluvia sobre un vidrio). Dos clases, todo en coordenadas del VISOR
# (y crece hacia abajo) y medido en "altos de pantalla":
#  1. Gotas que se DESLIZAN hacia abajo a los tirones, con un leve zigzag, dejando un rastro de
#     gotitas que se borra. Cada una vive 2-4 s; al terminar, la siguiente de esa columna nace en
#     otro lugar al azar (el sorteo usa el número de ciclo), o no nace.
#  2. Gotitas quietas que aparecen, duran unos segundos y se secan, cada vez en otro lugar.
# Cada gota es una "lente" suave: corre apenas la imagen (xy, sin efecto "ojo de pez") y tiene
# forma (z: un brillo leve, casi sin borde oscuro). Las que se deslizan tienen forma de lágrima
# (redonda abajo, cola fina arriba); las quietas, contorno irregular. Wetness (0..1) decide
# cuántas hay: pocas con llovizna, bastantes con tormenta.
SCREEN_DROPS_HLSL = """
float aspect = VS.x / max(VS.y, 1.0);
float2 p = float2(UV.x * aspect, UV.y);
float w = saturate(Wet);
float2 offs = float2(0.0, 0.0);
float shape = 0.0;

// --- 1. Gotas que se deslizan, con rastro ---
{
    float cellW = 0.12;
    float cellH = 0.55;
    float2 g = float2(p.x / cellW, p.y / cellH);
    float2 id = floor(g);
    float2 f = frac(g);
    float h0 = frac(sin(dot(id, float2(127.1, 311.7))) * 43758.5453);
    float speed = 0.25 + 0.25 * h0;
    float tt = T * speed + h0 * 7.0;
    float cyc = floor(tt);
    float prog = frac(tt);
    float2 cid = id + cyc * float2(7.31, 3.17);
    float h1 = frac(sin(dot(cid, float2(269.5, 183.3))) * 24634.6345);
    float h2 = frac(sin(dot(cid, float2(419.2, 371.9))) * 18732.3711);
    float h3 = frac(h1 * 13.7 + h2 * 7.3);
    float active = step(h1, w * 0.75);
    float life = smoothstep(0.0, 0.08, prog) * (1.0 - smoothstep(0.7, 1.0, prog));
    // Baja a los tirones: avance base + "frenadas" (seno), sin volver para arriba.
    float slide = saturate(pow(prog, 1.3) + 0.025 * sin(prog * (25.0 + 20.0 * h2)));
    float yPos = 0.05 + 0.9 * slide;
    // Zigzag: dos ondas mezcladas (no es un vaivén regular).
    float xPos = 0.25 + 0.5 * h2 + 0.09 * sin(yPos * 7.0 + h3 * 6.0) + 0.04 * sin(yPos * 19.0 + h1 * 4.0);
    float2 q = float2((f.x - xPos) * cellW, (f.y - yPos) * cellH);
    float R = 0.016 * (0.7 + 0.6 * h3);
    // La gota en forma de lágrima: abajo media esfera; arriba se estira y se afina (la cola).
    // Ejemplo: a media altura de la cola mide la mitad de ancho.
    float tail = saturate(-q.y / (R * 2.2));
    float2 d = float2(q.x / (R * max(1.0 - tail, 0.15)), q.y / (q.y < 0.0 ? R * 2.2 : R));
    float len2 = dot(d, d);
    if (active > 0.0 && len2 < 1.0)
    {
        float k = sqrt(1.0 - len2);
        float mask = smoothstep(1.0, 0.5, len2) * life;
        // Lente suave: corre poco la imagen y más hacia el centro que en el borde (sin "ojo de pez").
        offs += -d * k * k * 0.012 * mask;
        shape += mask * 0.12 * k - smoothstep(0.7, 1.0, len2) * 0.05 * life;
    }
    // El rastro: gotitas en fila por donde pasó (arriba de la gota), que se borran de a poco.
    float startY = -(yPos - 0.05) * cellH;
    if (active > 0.0 && q.y < 0.0 && q.y > startY && abs(q.x) < R)
    {
        float step2 = R * 1.6;
        float tid = floor(q.y / step2);
        float th = frac(sin(tid * 91.7 + h1 * 47.0) * 43758.5453);
        float2 tq = float2(q.x - (th - 0.5) * R * 0.5, (frac(q.y / step2) - 0.5) * step2);
        float rr = R * (0.2 + 0.25 * th);
        float tl2 = dot(tq, tq) / (rr * rr);
        float trailFade = smoothstep(startY, 0.0, q.y) * life * step(0.25, th);
        if (tl2 < 1.0)
        {
            float tk = sqrt(1.0 - tl2);
            float tmask = smoothstep(1.0, 0.6, tl2) * trailFade;
            offs += -(tq / rr) * tk * tk * 0.012 * tmask;
            shape += tmask * 0.12 * tk - smoothstep(0.7, 1.0, tl2) * 0.04 * trailFade;
        }
    }
}

// --- 2. Gotitas quietas, cada ciclo en otro lugar ---
{
    float cells = 14.0;
    float2 g = p * cells;
    float2 id = floor(g);
    float2 f = frac(g) - 0.5;
    float h0 = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453);
    float tt = T * (0.2 + 0.3 * h0) + h0 * 5.0;
    float cyc = floor(tt);
    float prog = frac(tt);
    float2 cid = id + cyc * float2(5.71, 9.13);
    float h1 = frac(sin(dot(cid, float2(127.1, 311.7))) * 43758.5453);
    float h2 = frac(sin(dot(cid, float2(269.5, 183.3))) * 24634.6345);
    float active = step(h1, pow(w, 1.5) * 0.18);
    float life = smoothstep(0.0, 0.05, prog) * (1.0 - smoothstep(0.5, 1.0, prog));
    float2 c = (float2(h2, frac(h1 * 7.7 + h2)) - 0.5) * 0.6;
    float r = 0.08 + 0.12 * h2;
    // Contorno irregular: el radio cambia un poco con el ángulo (no son círculos perfectos).
    float2 v = f - c;
    float ang = atan2(v.y, v.x);
    float wobble = 1.0 + 0.14 * sin(3.0 * ang + h1 * 6.28) + 0.07 * sin(5.0 * ang + h2 * 6.28);
    float2 d = v / (r * wobble);
    d.y *= 0.9;
    float len2 = dot(d, d);
    if (active > 0.0 && len2 < 1.0)
    {
        float k = sqrt(1.0 - len2);
        float mask = smoothstep(1.0, 0.5, len2) * life;
        offs += -d * k * k * (0.006 * r / 0.2) * mask;
        shape += mask * 0.1 * k - smoothstep(0.7, 1.0, len2) * 0.04 * life;
    }
}

// Dónde leer la imagen, en coordenadas del VISOR: el nodo SceneTexture las convierte solo.
return float3(UV + offs, shape);
"""

# H = alto del telón en m (cada telón tiene el suyo), LO = opacidad de la capa (las lejanas,
# más tenues). Gotas: trazos finos que caen. En el cilindro, V va de 0 (arriba) a 1 (abajo): restar el
# tiempo hace que bajen. Dos capas (la segunda, más fina y tenue, da profundidad). Más lluvia =
# más columnas, más gotas por columna ("rep"), más largas y más visibles (la llovizna del tapado
# es poca, corta y tenue); la velocidad se mantiene en 7,5-11 m/s (lluvia
# real ~9 m/s) y cada gota mide 35-60 cm de trazo (como la ve el ojo al caer). Las tapas del
# cilindro no se ven.
RAIN_HLSL = """
float total = 0.0;
for (int L = 0; L < 2; L++)
{
    float seed = L * 17.31;
    float cols = lerp(70.0, 220.0, Amount) * (1.0 + L * 0.7);
    float2 p = UV;
    p.x += p.y * Slant * 0.15 + seed * 0.013;
    float col = floor(p.x * cols);
    float h1 = frac(sin(col * 12.9898 + seed) * 43758.5453);
    float h2 = frac(sin(col * 78.233 + seed) * 24634.6345);
    float x = frac(p.x * cols) - 0.5;
    float streak = saturate(1.0 - abs(x) / 0.08);
    float rep = lerp(3.0, 8.0, Amount);
    float speed = (7.5 + 3.5 * h2) * rep / H;
    float y = frac(p.y * rep - T * speed + h1);
    float dropLen = (0.35 + 0.25 * h2) * lerp(0.4, 1.0, Amount) * rep / H;
    float dash = smoothstep(0.0, 0.02, y) * (1.0 - smoothstep(dropLen, dropLen + 0.02, y));
    float present = step(h1, saturate(0.05 + 0.95 * Amount));
    total += streak * dash * present * (L == 0 ? 1.0 : 0.6);
}
float side = saturate(1.0 - abs(N.z) * 4.0);
return saturate(total) * side * (0.12 + 0.7 * Amount) * LO;
"""

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("WEATHERSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# 1. Data Asset.
spec = eal.load_asset(f"{DATA_DIR}/DA_Weather")
if spec is None:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.WeatherSpec)
    spec = tools.create_asset("DA_Weather", DATA_DIR, unreal.WeatherSpec, factory)
    eal.save_loaded_asset(spec, only_if_is_dirty=False)
    unreal.log("WEATHERSETUP: creado DA_Weather")

# 2. Tabla del clima.
factory = unreal.CSVImportFactory()
settings = factory.get_editor_property("automated_import_settings")
settings.set_editor_property("import_type", unreal.CSVImportType.ECSV_DATA_TABLE)
settings.set_editor_property("import_row_struct", unreal.ClimateMonth.static_struct())
factory.set_editor_property("automated_import_settings", settings)
task = unreal.AssetImportTask()
task.set_editor_property("filename", unreal.Paths.project_dir() + CSV)
task.set_editor_property("destination_path", DATA_DIR)
task.set_editor_property("destination_name", "DT_Climate_Pampa")
task.set_editor_property("automated", True)
task.set_editor_property("replace_existing", True)
task.set_editor_property("save", True)
task.set_editor_property("factory", factory)
tools.import_asset_tasks([task])
table = eal.load_asset(f"{DATA_DIR}/DT_Climate_Pampa")
rows = unreal.DataTableFunctionLibrary.get_data_table_row_names(table) if table else []
if len(rows) != 12:
    fail(f"DT_Climate_Pampa tiene {len(rows)} filas (se esperaban 12)")

# 3. Material de lluvia.
mel = unreal.MaterialEditingLibrary
rain_path = f"{MAT_DIR}/M_Rain"
rain = eal.load_asset(rain_path)
if rain is None:
    rain = tools.create_asset("M_Rain", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(rain)
rain.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
rain.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
rain.set_editor_property("two_sided", True)
custom = mel.create_material_expression(rain, unreal.MaterialExpressionCustom, -400, 100)
custom.set_editor_property("code", RAIN_HLSL)
custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
inputs = []
for name in ("UV", "T", "Amount", "Slant", "N", "H", "LO"):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", name)
    inputs.append(ci)
custom.set_editor_property("inputs", inputs)
sources = {
    "UV": mel.create_material_expression(rain, unreal.MaterialExpressionTextureCoordinate, -800, 0),
    "T": mel.create_material_expression(rain, unreal.MaterialExpressionTime, -800, 80),
    "N": mel.create_material_expression(rain, unreal.MaterialExpressionVertexNormalWS, -800, 320),
}
# Entrada del nodo HLSL -> nombre del parámetro que manda AWeatherSystem (deben coincidir con el C++).
PARAM_NAMES = {"Amount": "RainAmount", "Slant": "Slant", "H": "CurtainHeight", "LO": "LayerOpacity"}
for name, default, y in (("Amount", 0.5, 160), ("Slant", 0.0, 240), ("H", 14.0, 400), ("LO", 1.0, 480)):
    param = mel.create_material_expression(rain, unreal.MaterialExpressionScalarParameter, -800, y)
    param.set_editor_property("parameter_name", PARAM_NAMES[name])
    param.set_editor_property("default_value", default)
    sources[name] = param
for name, expr in sources.items():
    mel.connect_material_expressions(expr, "", custom, name)
# Al llegar al piso (o a cualquier cosa) las gotas se desvanecen en 1,5 m, en vez de cortarse en
# un borde (el "círculo" que se veía).
depth_fade = mel.create_material_expression(rain, unreal.MaterialExpressionDepthFade, -150, 100)
depth_fade.set_editor_property("fade_distance_default", 150.0)
mel.connect_material_expressions(custom, "", depth_fade, "Opacity")
mel.connect_material_property(depth_fade, "", unreal.MaterialProperty.MP_OPACITY)
# Color: gris claro, por el brillo del momento (de noche casi no se ven; con relámpago, sí).
color = mel.create_material_expression(rain, unreal.MaterialExpressionConstant3Vector, -400, -150)
color.set_editor_property("constant", unreal.LinearColor(0.75, 0.8, 0.85, 1.0))
bright = mel.create_material_expression(rain, unreal.MaterialExpressionScalarParameter, -400, -60)
bright.set_editor_property("parameter_name", "Brightness")
bright.set_editor_property("default_value", 0.7)
emissive = mel.create_material_expression(rain, unreal.MaterialExpressionMultiply, -150, -100)
mel.connect_material_expressions(color, "", emissive, "A")
mel.connect_material_expressions(bright, "", emissive, "B")
mel.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(rain)
eal.save_loaded_asset(rain, only_if_is_dirty=False)

# 3b. Parámetros globales del clima (los usan los vidrios del camión).
mpc = eal.load_asset(MPC_PATH)
if mpc is None:
    mpc = tools.create_asset("MPC_Weather", MAT_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
scalars = mpc.get_editor_property("scalar_parameters")
if not any(str(p.get_editor_property("parameter_name")) == "Rain" for p in scalars):
    param = unreal.CollectionScalarParameter()
    param.set_editor_property("parameter_name", "Rain")
    param.set_editor_property("default_value", 0.0)
    scalars.append(param)
    mpc.set_editor_property("scalar_parameters", scalars)
eal.save_loaded_asset(mpc, only_if_is_dirty=False)

# 3c. Gotas en la pantalla (post-proceso, después del tonemapper).
drops_path = f"{MAT_DIR}/M_ScreenRainDrops"
# Se crea de cero cada vez: delete_all_material_expressions deja nodos viejos sueltos.
if eal.does_asset_exist(drops_path):
    eal.delete_asset(drops_path)
drops = tools.create_asset("M_ScreenRainDrops", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
drops.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
# Después del tonemapper (imagen final, sin cambiar colores). Nota: al principio se veía un marco
# de piedra; era el material por defecto porque este no compilaba (no por la ubicación).
drops.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
dcustom = mel.create_material_expression(drops, unreal.MaterialExpressionCustom, -500, 0)
dcustom.set_editor_property("code", SCREEN_DROPS_HLSL)
dcustom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
dinputs = []
for name in ("UV", "T", "Wet", "VS"):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", name)
    dinputs.append(ci)
dcustom.set_editor_property("inputs", dinputs)
duv = mel.create_material_expression(drops, unreal.MaterialExpressionScreenPosition, -900, -100)
mel.connect_material_expressions(duv, "ViewportUV", dcustom, "UV")
mel.connect_material_expressions(mel.create_material_expression(drops, unreal.MaterialExpressionTime, -900, 0), "", dcustom, "T")
wet = mel.create_material_expression(drops, unreal.MaterialExpressionScalarParameter, -900, 80)
wet.set_editor_property("parameter_name", "Wetness")
wet.set_editor_property("default_value", 0.0)
mel.connect_material_expressions(wet, "", dcustom, "Wet")
mel.connect_material_expressions(mel.create_material_expression(drops, unreal.MaterialExpressionViewSize, -900, 160), "", dcustom, "VS")
offset = mel.create_material_expression(drops, unreal.MaterialExpressionComponentMask, -300, 0)
offset.set_editor_property("r", True)
offset.set_editor_property("g", True)
mel.connect_material_expressions(dcustom, "", offset, "")
# Multiplicador de la imagen = 1 + forma de la gota (canal z). Con un nodo HLSL chico: una
# máscara de canal quedaba con R, G y B activos y metía las coordenadas en el color.
shine = mel.create_material_expression(drops, unreal.MaterialExpressionCustom, -300, 120)
shine.set_editor_property("code", "return 1.0 + V.z;")
shine.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
shine_in = unreal.CustomInput()
shine_in.set_editor_property("input_name", "V")
shine.set_editor_property("inputs", [shine_in])
mel.connect_material_expressions(dcustom, "", shine, "V")
scene = mel.create_material_expression(drops, unreal.MaterialExpressionSceneTexture, 0, -60)
scene.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
mel.connect_material_expressions(offset, "", scene, "UVs")
# La imagen se multiplica por (1 + forma): más clara en el centro de la gota, más oscura en el
# borde; funciona igual de día y de noche.
scene_rgb = mel.create_material_expression(drops, unreal.MaterialExpressionComponentMask, 150, -60)
for channel in ("r", "g", "b"):
    scene_rgb.set_editor_property(channel, True)   # el color de la escena trae 4 canales (RGBA)
mel.connect_material_expressions(scene, "Color", scene_rgb, "")
final = mel.create_material_expression(drops, unreal.MaterialExpressionMultiply, 300, 0)
mel.connect_material_expressions(scene_rgb, "", final, "A")
mel.connect_material_expressions(shine, "", final, "B")
mel.connect_material_property(final, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(drops)
eal.save_loaded_asset(drops, only_if_is_dirty=False)
# Si un material no compila, Unreal usa el material por defecto SIN avisar en pantalla (eso
# pintaba un marco de piedra): se revisa el log después de correr este script.

# 4. Actor en el mapa.
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
clouds, fog = by_label.get("VolumetricCloud"), by_label.get("HeightFog")
if clouds is None or fog is None:
    fail("faltan las nubes (VolumetricCloud) o la niebla (HeightFog)")
for a in actors.get_all_level_actors():
    if a.get_class().get_name() == "WeatherSystem":
        actors.destroy_actor(a)
weather = actors.spawn_actor_from_class(unreal.WeatherSystem, unreal.Vector(0.0, 0.0, 5200.0))
weather.set_actor_label("WeatherSystem")
weather.set_folder_path("Lighting")
weather.set_editor_property("spec", spec)
weather.set_editor_property("climate", table)
weather.set_editor_property("clouds", clouds)
weather.set_editor_property("fog", fog)
for prop, scale in CURTAINS.items():
    curtain = weather.get_editor_property(prop)
    curtain.set_static_mesh(eal.load_asset(CYLINDER))
    curtain.set_material(0, rain)
    curtain.set_editor_property("relative_scale3d", unreal.Vector(*scale))
weather.set_editor_property("screen_drops_material", drops)
weather.set_editor_property("weather_params", mpc)
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log(f"WEATHERSETUP_DONE meses {[str(r) for r in rows]}")
unreal.SystemLibrary.quit_editor()
