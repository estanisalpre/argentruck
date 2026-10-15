"""Fase 4.3: destino "Acopio del Sur", lejos del depósito (~2,9 km por la ruta).

Arma en L_Proto_Depot:
  1. Extensión de la ruta y del terreno hacia +X (la ruta original llega a x = 1 km).
  2. El acopio, al sur de la ruta: camino de acceso, playa, galpón con 8 puertas numeradas
     (A1..A8, el número está en la pared, NO en el piso) y un cartel en la entrada.
  3. La garita con el de seguridad (BP_GateGuard): al hablarle asigna una puerta libre.
  4. 8 dársenas (BP_DeliveryBay), una frente a cada puerta. Las 1, 2, 4, 6 y 8 tienen un semi
     estacionado (decorado, no se engancha): las libres (3, 5, 7) quedan ENTRE dos semis.
  6. La caja (BP_PayDesk) con el cajero: con la carga entregada, ahí se cobra (4.4).
  5. Material M_BayGlow: rectángulo verde suave, con bordes difuminados, que aparece bajo el
     semi bien estacionado.

Re-ejecutable: borra lo que creó antes (carpetas "Acopio" y "Environment/RoadExt" del mapa) y
lo vuelve a armar. Los Blueprints se actualizan (no se duplican).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_destination.py --gui
"""
import unreal

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
JOBS_DIR = "/Game/ArgenTruck/Gameplay/Jobs"
MAT_DIR = "/Game/ArgenTruck/Materials"
CUBE = "/Engine/BasicShapes/Cube.Cube"
PLANE = "/Engine/BasicShapes/Plane.Plane"
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"
MAT_GROUND = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray.MI_PrototypeGrid_Gray"
MAT_DARK = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark.MI_PrototypeGrid_TopDark"
MAT_BUILDING = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray_02.MI_PrototypeGrid_Gray_02"
MAT_PERSON = "/Game/LevelPrototyping/Materials/MI_DefaultColorway.MI_DefaultColorway"
TRAILER_SKM = "/Game/ArgenTruck/Vehicles/Trailers/Mule/SKM_TrailerMule.SKM_TrailerMule"

ZONE_ID = "Acopio_Dock"           # = DestinationZone en DT_Contracts.csv
PLACE_NAME = "ACOPIO DEL SUR"

# --- Medidas (metros; Unreal usa cm: M()) ---------------------------------------------------
ROAD_WIDTH, SHOULDER_WIDTH = 7.3, 2.5     # igual que create_prototype_map.py
EXT_FROM, EXT_TO = 1000.0, 3100.0         # extensión de la ruta (x)
X0 = 2900.0                               # centro del acopio (x)
YARD = {"center": (X0, -60.0), "size": (100.0, 70.0)}            # playa: y de -25 a -95
BUILDING = {"center": (X0, -108.0), "size": (60.0, 25.0, 10.0)}  # galpón: frente en y = -95,5
WALL_Y = -95.5
BAY_COUNT, BAY_SPACING = 8, 5.0           # puertas cada 5 m: entre semis quedan 2,5 m libres
OCCUPIED = {1, 2, 4, 6, 8}                # con semi estacionado (decorado)
# Semi de culata contra el galpón: la cola queda 1 m antes de la pared. La mula mide 13,54 m
# desde el perno rey hacia atrás (12,54) y hacia adelante (1,0) -> perno rey en y = -82.
KINGPIN_Y = -82.0
BAY_CENTER_Y = KINGPIN_Y - 5.77           # centro de la planta del semi
BAY_EXTENT = (777.0, 190.0, 100.0)        # cm: semi 13,54 x 2,6 m + ~1 m de largo y ±0,65 m de costado
GATE = (X0 + 10.0, -22.0)                 # garita, a la derecha del acceso entrando
PAY_DESK = (X0 - 40.0, -32.0)             # caja, a la izquierda entrando a la playa


def M(meters):
    return meters * 100.0


eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("DESTSETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def box(label, folder, center_m, size_m, material, z_base=0.0, yaw=0.0):
    """Bloque de cubo. Ejemplo: box("Yard", "Acopio", (2900, -60), (100, 70, 1), MAT_DARK, -0.98)."""
    x, y = center_m
    sx, sy, sz = size_m
    actor = actors.spawn_actor_from_object(eal.load_asset(CUBE), unreal.Vector(M(x), M(y), M(z_base + sz / 2.0)),
                                           unreal.Rotator(0.0, 0.0, yaw))
    actor.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    smc = actor.static_mesh_component
    smc.set_material(0, eal.load_asset(material))
    smc.set_mobility(unreal.ComponentMobility.STATIC)
    return actor


def text(label, folder, words, location_m, size_cm, color, yaw=90.0):
    """Texto en el mundo (lee de frente quien mira hacia -Y con yaw 90)."""
    actor = actors.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*[M(v) for v in location_m]),
                                          unreal.Rotator(0.0, 0.0, yaw))
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    comp = actor.text_render
    comp.set_text(words)
    comp.set_world_size(size_cm)
    comp.set_text_render_color(color)
    comp.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    return actor


def get_or_create_bp(name, parent):
    bp = eal.load_asset(f"{JOBS_DIR}/{name}")
    if bp is None:
        f = unreal.BlueprintFactory()
        f.set_editor_property("parent_class", unreal.load_class(None, f"/Script/ArgenTruck.{parent}"))
        bp = tools.create_asset(name, JOBS_DIR, unreal.Blueprint, f)
    return bp


def set_mesh(comp, mesh, location, scale, material):
    comp.set_editor_property("static_mesh", eal.load_asset(mesh))
    comp.set_editor_property("relative_location", unreal.Vector(*location))
    comp.set_editor_property("relative_scale3d", unreal.Vector(*scale))
    comp.set_material(0, eal.load_asset(material))


# --- 5. Material del brillo -----------------------------------------------------------------
# Rectángulo verde suave con los bordes difuminados (se rehace en cada ejecución).
# Opacidad = borde(U) x borde(V), con borde(t) = saturate(min(t, 1 - t) x EDGE): 0 en el borde
# del plano y 1 desde 1/EDGE hacia adentro. Ejemplo: EDGE_U 10 en 15,5 m -> difumina 1,5 m.
GLOW_COLOR = unreal.LinearColor(0.15, 1.0, 0.3, 1.0)
GLOW_BRIGHTNESS = 1.0      # antes 3: brillaba demasiado
GLOW_MAX_OPACITY = 0.35    # en el centro (antes 0,7)
EDGE_U, EDGE_V = 10.0, 4.0  # U a lo largo del semi, V a lo ancho
glow_path = f"{MAT_DIR}/M_BayGlow"
glow = eal.load_asset(glow_path)
if glow is None:
    glow = tools.create_asset("M_BayGlow", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(glow)
glow.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
glow.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
color = mel.create_material_expression(glow, unreal.MaterialExpressionConstant3Vector, -400, -200)
color.set_editor_property("constant", GLOW_COLOR)
bright = mel.create_material_expression(glow, unreal.MaterialExpressionMultiply, -200, -200)
bright.set_editor_property("const_b", GLOW_BRIGHTNESS)
mel.connect_material_expressions(color, "", bright, "A")
mel.connect_material_property(bright, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
uv = mel.create_material_expression(glow, unreal.MaterialExpressionTextureCoordinate, -1200, 100)
inv = mel.create_material_expression(glow, unreal.MaterialExpressionOneMinus, -1050, 200)
mel.connect_material_expressions(uv, "", inv, "")
near_edge = mel.create_material_expression(glow, unreal.MaterialExpressionMin, -900, 100)
mel.connect_material_expressions(uv, "", near_edge, "A")
mel.connect_material_expressions(inv, "", near_edge, "B")
edge = mel.create_material_expression(glow, unreal.MaterialExpressionConstant2Vector, -900, 250)
edge.set_editor_property("r", EDGE_U)
edge.set_editor_property("g", EDGE_V)
scaled = mel.create_material_expression(glow, unreal.MaterialExpressionMultiply, -750, 100)
mel.connect_material_expressions(near_edge, "", scaled, "A")
mel.connect_material_expressions(edge, "", scaled, "B")
sat = mel.create_material_expression(glow, unreal.MaterialExpressionSaturate, -600, 100)
mel.connect_material_expressions(scaled, "", sat, "")
masks = []
for k, (r, g) in enumerate(((True, False), (False, True))):
    m = mel.create_material_expression(glow, unreal.MaterialExpressionComponentMask, -450, 50 + k * 120)
    m.set_editor_property("r", r)
    m.set_editor_property("g", g)
    mel.connect_material_expressions(sat, "", m, "")
    masks.append(m)
both = mel.create_material_expression(glow, unreal.MaterialExpressionMultiply, -300, 100)
mel.connect_material_expressions(masks[0], "", both, "A")
mel.connect_material_expressions(masks[1], "", both, "B")
opacity = mel.create_material_expression(glow, unreal.MaterialExpressionMultiply, -150, 100)
opacity.set_editor_property("const_b", GLOW_MAX_OPACITY)
mel.connect_material_expressions(both, "", opacity, "A")
mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
mel.recompile_material(glow)
eal.save_loaded_asset(glow, only_if_is_dirty=False)
unreal.log("DESTSETUP: M_BayGlow rectangular")

# --- Blueprints -------------------------------------------------------------------------------
bay_bp = get_or_create_bp("BP_DeliveryBay", "DeliveryBay")
cdo = unreal.get_default_object(bay_bp.generated_class())
area = cdo.get_editor_property("area")
area.set_editor_property("box_extent", unreal.Vector(*BAY_EXTENT))
glow_comp = cdo.get_editor_property("glow")
# Plano de 1 x 1 m -> tamaño del rectángulo; 3 cm sobre el piso.
set_mesh(glow_comp, PLANE, (0.0, 0.0, 3.0), (BAY_EXTENT[0] * 2 / 100.0, BAY_EXTENT[1] * 2 / 100.0, 1.0), glow_path)
cdo.set_editor_property("zone_id", ZONE_ID)
bay_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bay_bp)
eal.save_loaded_asset(bay_bp, only_if_is_dirty=False)

guard_bp = get_or_create_bp("BP_GateGuard", "GateGuard")
cdo = unreal.get_default_object(guard_bp.generated_class())
# Casilla de 3 x 3 x 2,8 m; el guardia (1,7 m) parado 2,2 m al costado, del lado del camino.
set_mesh(cdo.get_editor_property("booth"), CUBE, (0.0, 0.0, 140.0), (3.0, 3.0, 2.8), MAT_BUILDING)
set_mesh(cdo.get_editor_property("guard_body"), CYLINDER, (-220.0, 0.0, 75.0), (0.5, 0.5, 1.5), MAT_PERSON)
set_mesh(cdo.get_editor_property("guard_head"), SPHERE, (-220.0, 0.0, 165.0), (0.25, 0.25, 0.25), MAT_PERSON)
cdo.set_editor_property("zone_id", ZONE_ID)
guard_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(guard_bp)
eal.save_loaded_asset(guard_bp, only_if_is_dirty=False)

pay_bp = get_or_create_bp("BP_PayDesk", "PayDesk")
cdo = unreal.get_default_object(pay_bp.generated_class())
# Igual que la garita, con el cajero del lado de la playa (+X).
set_mesh(cdo.get_editor_property("booth"), CUBE, (0.0, 0.0, 140.0), (3.0, 3.0, 2.8), MAT_BUILDING)
set_mesh(cdo.get_editor_property("cashier_body"), CYLINDER, (220.0, 0.0, 75.0), (0.5, 0.5, 1.5), MAT_PERSON)
set_mesh(cdo.get_editor_property("cashier_head"), SPHERE, (220.0, 0.0, 165.0), (0.25, 0.25, 0.25), MAT_PERSON)
cdo.set_editor_property("zone_id", ZONE_ID)
pay_bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(pay_bp)
eal.save_loaded_asset(pay_bp, only_if_is_dirty=False)

# --- Mapa ------------------------------------------------------------------------------------
if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
removed = 0
for actor in actors.get_all_level_actors():
    folder = str(actor.get_folder_path())
    if folder.startswith("Acopio") or folder.startswith("Environment/RoadExt"):
        actors.destroy_actor(actor)
        removed += 1
unreal.log(f"DESTSETUP: borrados {removed} actores de una versión anterior")

# 1. Ruta y terreno hasta x = 3,1 km.
length = EXT_TO - EXT_FROM
mid = (EXT_FROM + EXT_TO) / 2.0
box("RoadExt_Ground", "Environment/RoadExt", (mid + 50.0, 0.0), (length + 100.0, 400.0, 1.0), MAT_GROUND, -1.0)
box("RoadExt_Main", "Environment/RoadExt", (mid, 0.0), (length, ROAD_WIDTH, 1.0), MAT_DARK, -0.98)
for side in (-1, 1):
    offset = side * (ROAD_WIDTH + SHOULDER_WIDTH) / 2.0
    box("RoadExt_Shoulder_" + ("S" if side < 0 else "N"), "Environment/RoadExt", (mid, offset), (length, SHOULDER_WIDTH, 1.0), MAT_GROUND, -0.99)

# 2. Acopio: acceso, playa, galpón, puertas y cartel.
access_len = -YARD["center"][1] - YARD["size"][1] / 2.0 - ROAD_WIDTH / 2.0
box("Acopio_Access", "Acopio", (X0, -(ROAD_WIDTH / 2.0 + access_len / 2.0)), (12.0, access_len, 1.0), MAT_DARK, -0.98)
box("Acopio_Yard", "Acopio", YARD["center"], (YARD["size"][0], YARD["size"][1], 1.0), MAT_DARK, -0.98)
box("Acopio_Building", "Acopio", BUILDING["center"], BUILDING["size"], MAT_BUILDING)
text("Acopio_Sign", "Acopio", PLACE_NAME, (X0 - 14.0, -24.0, 3.0), 150.0, unreal.Color(255, 220, 60, 255))
bay_xs = [X0 + (i - (BAY_COUNT + 1) / 2.0) * BAY_SPACING for i in range(1, BAY_COUNT + 1)]
for i, x in enumerate(bay_xs, start=1):
    # Puerta (portón oscuro de 3,5 x 4,2 m) y su número arriba: "A1".."A8".
    box(f"Acopio_Door_A{i}", "Acopio/Doors", (x, WALL_Y + 0.05), (3.5, 0.2, 4.2), MAT_DARK)
    text(f"Acopio_DoorLabel_A{i}", "Acopio/Doors", f"A{i}", (x, WALL_Y + 0.2, 4.6), 90.0, unreal.Color(255, 255, 255, 255))

# 3. Garita.
guard = actors.spawn_actor_from_class(guard_bp.generated_class(), unreal.Vector(M(GATE[0]), M(GATE[1]), 0.0))
guard.set_actor_label("Acopio_GateGuard")
guard.set_folder_path("Acopio")

# 6. Caja de pago, con su cartel.
pay = actors.spawn_actor_from_class(pay_bp.generated_class(), unreal.Vector(M(PAY_DESK[0]), M(PAY_DESK[1]), 0.0))
pay.set_actor_label("Acopio_PayDesk")
pay.set_folder_path("Acopio")
text("Acopio_PayDeskSign", "Acopio", "CAJA", (PAY_DESK[0], PAY_DESK[1] + 1.6, 3.0), 80.0, unreal.Color(255, 220, 60, 255))

# 4. Dársenas y semis estacionados.
skm = eal.load_asset(TRAILER_SKM)
if skm is None:
    fail("no existe SKM_TrailerMule")
for i, x in enumerate(bay_xs, start=1):
    bay = actors.spawn_actor_from_class(bay_bp.generated_class(), unreal.Vector(M(x), M(BAY_CENTER_Y), 0.0),
                                        unreal.Rotator(0.0, 0.0, 90.0))  # eje X del semi apuntando al norte (+Y)
    bay.set_actor_label(f"Acopio_Bay_A{i}")
    bay.set_folder_path("Acopio/Bays")
    bay.set_editor_property("bay_label", unreal.Text(f"Puerta A{i}"))
    bay.set_editor_property("occupied", i in OCCUPIED)
    if i in OCCUPIED:
        # Semi de decorado: la malla quieta, sólida, apoyada en sus patas (15 cm bajo el origen).
        parked = actors.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(M(x), M(KINGPIN_Y), 15.0),
                                               unreal.Rotator(0.0, 0.0, 90.0))
        parked.set_actor_label(f"Acopio_ParkedTrailer_A{i}")
        parked.set_folder_path("Acopio/ParkedTrailers")
        smc = parked.skeletal_mesh_component
        smc.set_skeletal_mesh_asset(skm)
        smc.set_collision_profile_name("BlockAll")

if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log(f"DESTSETUP_DONE puertas libres: {[f'A{i}' for i in range(1, BAY_COUNT + 1) if i not in OCCUPIED]}")
unreal.SystemLibrary.quit_editor()
