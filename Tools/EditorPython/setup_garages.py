"""Galpones (D-071): la disposición común de TODOS los galpones del mapa y el catálogo.

  1. DA_GarageLayout: se copia del galpón de ejemplo de setup_galpon.py (L_Proto_Depot, carpeta "Galpon"): cada malla
     con su lugar relativo al galpón (alambrado, cubiertas, tambores, camión destrozado, acoplado sobre tambores, matas,
     árboles secos) y las manchas de aceite. Los pisos se rehacen parejos (pasto alrededor y playón de tierra) y la
     entrada la arma cada galpón hasta su calle. Más el cartel de venta y dónde va cada cosa al empezar una partida:
     el camión en el playón, el acoplado ADENTRO del galpón y el chofer parado al lado del camión.
  2. DA_Garages (catálogo, vacío la primera vez): lo llena la etapa "garages" de setup_region.py, región por región.
Medidas en metros, en el marco del galpón: +Y = el frente (hacia la calle), X = a lo ancho; (0, 0) = centro del galpón.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_garages.py --gui   (después de setup_galpon.py)
Salida: GARAGESETUP ... y GARAGESETUP_DONE.
"""
import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
GALPON_DIR = "/Game/ArgenTruck/World/Places/Galpon"
DATA_DIR = "/Game/ArgenTruck/Data/World"
CUBE = "/Engine/BasicShapes/Cube.Cube"
OIL = "/Game/ArgenTruck/World/Decals/M_Decal_Oil"
SKIP = ("Galpon_Pasto", "Galpon_Playon", "Galpon_Entrada")   # pisos del ejemplo: se rehacen parejos

# Pisos (m): pasto alrededor y playón de tierra (como el ejemplo, pero parejos a los dos lados). 2 m de espesor: tapan
# el desnivel del terreno debajo (build_garages.py no acepta más de 1,5 m). Coinciden con garage_style.json.
APRON = (-50.0, 50.0, -38.0, 50.0, 0.005)        # x0, x1, y0, y1, alto de arriba
YARD = (-35.0, 35.0, -20.0, 45.0, 0.015)
SLAB_THICK = 2.0
GATE_Y, GATE_HALF = 45.0, 7.0                    # portón de 14 m al frente del playón
# Cartel de venta: afuera del alambrado, a la derecha del portón (mirando desde la calle), de frente a la calle.
SIGN_AT = (12.0, 48.5)
# Partida nueva: camión en el playón (paralelo al frente del galpón), acoplado adentro con la lanza hacia la abertura,
# chofer parado entre los dos mirando al camión. (x, y, giro en grados; giro 90 = mirando a la calle.)
TRUCK_SPOT = (-4.0, 26.0, 0.0)
TRAILER_SPOT = (4.0, -2.0, 90.0)
PLAYER_SPOT = (6.0, 31.0, 200.0)
# Hasta dónde se dibujan las cosas chicas (m).
CULL = {"SM_Barrel": 400.0, "SM_TireOld": 400.0, "SM_grass_bush": 300.0, "SM_FencePost": 600.0, "SM_FencePanel": 600.0}


def fail(msg):
    unreal.log_error("GARAGESETUP_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def cm(x, y, z=0.0):
    return unreal.Vector(x * 100.0, y * 100.0, z * 100.0)


def xform(x, y, z=0.0, yaw=0.0, scale=(1.0, 1.0, 1.0)):
    return unreal.Transform(cm(x, y, z), unreal.Rotator(0.0, 0.0, yaw), unreal.Vector(*scale))


def slab(x0, x1, y0, y1, top):
    """Cubo de 1 m escalado: la cara de arriba en `top` (m)."""
    return xform((x0 + x1) / 2, (y0 + y1) / 2, top - SLAB_THICK / 2, 0.0, (x1 - x0, y1 - y0, SLAB_THICK))


def data_asset(name, cls):
    path = f"{DATA_DIR}/{name}"
    asset = eal.load_asset(path)
    if asset is None:
        f = unreal.DataAssetFactory()
        f.set_editor_property("data_asset_class", cls)
        asset = tools.create_asset(name, DATA_DIR, cls, f)
    if asset is None:
        fail(f"no se pudo crear {name} (¿compilado?)")
    asset.modify()
    return asset


les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not les.load_level(MAP_PATH):
    fail("no se pudo abrir L_Proto_Depot")
example = [a for a in actors.get_all_level_actors() if str(a.get_folder_path()) == "Galpon"]
galpon = next((a for a in example if a.get_actor_label() == "Galpon"), None)
if galpon is None:
    fail("no está el galpón de ejemplo (correr setup_galpon.py)")
origin = galpon.get_actor_transform()

# 1. Mallas del ejemplo, agrupadas por malla y materiales, relativas al galpón.
groups, decals = {}, []
for a in example:
    if a.get_actor_label().startswith(SKIP):
        continue
    rel = unreal.MathLibrary.make_relative_transform(a.get_actor_transform(), origin)
    if isinstance(a, unreal.DecalActor):
        comp = a.get_component_by_class(unreal.DecalComponent)
        d = unreal.GarageDecal()
        d.set_editor_property("location", rel.translation)
        d.set_editor_property("yaw", rel.rotation.rotator().yaw)
        d.set_editor_property("size_m", comp.get_editor_property("decal_size").y / 50.0)
        decals.append(d)
        continue
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    comp = a.static_mesh_component
    mesh = comp.static_mesh
    if mesh is None:
        continue
    overrides = list(comp.get_editor_property("override_materials") or [])
    key = (mesh.get_path_name(), tuple(m.get_path_name() if m else "" for m in overrides))
    groups.setdefault(key, {"mesh": mesh, "materials": overrides, "xf": []})["xf"].append(rel)

parts = []
for (mesh_path, _), g in sorted(groups.items()):
    p = unreal.GaragePart()
    p.set_editor_property("mesh", g["mesh"])
    p.set_editor_property("materials", g["materials"])
    p.set_editor_property("transforms", g["xf"])
    name = g["mesh"].get_name()
    p.set_editor_property("collision", not name.startswith("SM_grass_bush"))
    p.set_editor_property("cull_distance_m", next((v for k, v in CULL.items() if name.startswith(k)), 0.0))
    parts.append(p)
    unreal.log(f"GARAGESETUP {name}: {len(g['xf'])} copias")

# 2. Pisos parejos (pasto y playón).
cube = eal.load_asset(CUBE)
grass, yard = eal.load_asset(f"{GALPON_DIR}/MI_Galpon_Grass"), eal.load_asset(f"{GALPON_DIR}/MI_Galpon_Yard")
if not (cube and grass and yard):
    fail("faltan el cubo o MI_Galpon_Grass / MI_Galpon_Yard (correr setup_galpon.py)")
for (x0, x1, y0, y1, top), mat in ((APRON, grass), (YARD, yard)):
    p = unreal.GaragePart()
    p.set_editor_property("mesh", cube)
    p.set_editor_property("materials", [mat])
    p.set_editor_property("transforms", [slab(x0, x1, y0, y1, top)])
    parts.append(p)

# 3. La disposición.
layout = data_asset("DA_GarageLayout", unreal.GarageLayout)
layout.set_editor_property("parts", parts)
layout.set_editor_property("oil_decal", eal.load_asset(OIL))
layout.set_editor_property("decals", decals)
layout.set_editor_property("driveway_mesh", cube)
layout.set_editor_property("driveway_material", yard)
layout.set_editor_property("gate_half_width", GATE_HALF * 100.0)
layout.set_editor_property("gate_y", GATE_Y * 100.0)
layout.set_editor_property("sign_mesh", cube)
layout.set_editor_property("sign_board_material", eal.load_asset(f"{GALPON_DIR}/MI_Galpon_OfficeWhite"))
layout.set_editor_property("sign_post_material", eal.load_asset(f"{GALPON_DIR}/MI_Galpon_Steel"))
layout.set_editor_property("sign_transform", xform(*SIGN_AT))
layout.set_editor_property("truck_spot", xform(TRUCK_SPOT[0], TRUCK_SPOT[1], 0.0, TRUCK_SPOT[2]))
layout.set_editor_property("trailer_spot", xform(TRAILER_SPOT[0], TRAILER_SPOT[1], 0.0, TRAILER_SPOT[2]))
layout.set_editor_property("player_spot", xform(PLAYER_SPOT[0], PLAYER_SPOT[1], 0.0, PLAYER_SPOT[2]))
eal.save_loaded_asset(layout, only_if_is_dirty=False)

# 4. El catálogo (los lugares los pone la etapa "garages"; acá solo se asegura que exista y use esta disposición).
catalog = data_asset("DA_Garages", unreal.GarageCatalog)
catalog.set_editor_property("layout", layout)
eal.save_loaded_asset(catalog, only_if_is_dirty=False)
unreal.log(f"GARAGESETUP_DONE {len(parts)} partes, {len(decals)} manchas; DA_Garages con {len(catalog.get_editor_property('sites'))} galpones")
unreal.SystemLibrary.quit_editor()
