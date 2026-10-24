"""La SEDE del jugador (D-070): el galpón abandonado con su playón, de ejemplo en el mapa de prueba 2 (L_Proto_Depot).

  1. Material M_Abandoned (calculado, sin texturas; de dos caras): color base + óxido y manchas con ruido, más oscuro
     abajo (barro), y las ONDAS de la chapa (por la UV del galpón: 1 = 1 m). Una instancia por cada parte, con los
     colores de las fotos del usuario: chapa galvanizada clara, estructura oscura, piso de hormigón, oficina roja.
  2. Mallas de Tools/Blender/make_galpon.py (SourceArt/Places/Galpon): galpón, camión destrozado, acoplado sin ruedas,
     tambor y cubierta, con su colisión (.mesh.json).
  3. En el mapa 2, al sur de la ruta y al oeste de los carteles: pasto, playón de tierra de 70 x 65 m con alambrado
     (entrada de 14 m hacia la ruta), el galpón con la abertura hacia la ruta, manchas de aceite, el 1114 destrozado,
     el acoplado sobre 6 tambores, cubiertas APILADAS a los costados de la entrada (sin tapar el paso, pedido del
     usuario), tambores sueltos, matas de pasto y un árbol seco.
Re-ejecutable (borra la carpeta "Galpon" del mapa y la rehace). Siempre igual (sorteos con semilla fija).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_galpon.py --gui
Salida: GALPON ... y GALPON_DONE.
"""
import json
import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blockout_tools import M, remove_folders  # noqa: E402

PROJECT = unreal.Paths.project_dir()
SRC = os.path.join(PROJECT, "SourceArt", "Places", "Galpon")
DEST = "/Game/ArgenTruck/World/Places/Galpon"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
FOLDER = "Galpon"
CUBE = "/Engine/BasicShapes/Cube.Cube"
FENCE_POST = "/Game/ArgenTruck/World/Field/Meshes/SM_FencePost"
FENCE_PANEL = "/Game/ArgenTruck/World/Field/Meshes/SM_FencePanel"
OIL = "/Game/ArgenTruck/World/Decals/M_Decal_Oil"
BUSHES = [f"/Game/STF/Pack03-LandscapePro/Environment/Foliage/GrassBush/SM_grass_bush0{i}_lod00" for i in (1, 2, 3, 4)]
DEAD_TREE = "/Game/STF/Pack03-LandscapePro/Environment/Foliage/BrokenTree/SM_tree_dead"

# Lugar (metros, Unreal): el galpón con su centro en G; el frente abierto mira al norte (+Y), hacia la ruta (y = 0).
G = (-1050.0, -85.0)
YARD = (-1085.0, -1015.0, -105.0, -40.0)        # x0, x1, y0, y1 del playón (alambrado en el borde)
GATE = (-1057.0, -1043.0)                        # entrada en el lado norte
OPEN_X = (G[0] - 11.0, G[0] + 11.0)              # la abertura del galpón (22 m)
FRONT_Y = G[1] + 12.0                            # la pared del frente

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rng = random.Random(1970)


def fail(msg):
    unreal.log_error("GALPON_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


# --- 1. Material ---------------------------------------------------------------------------------------
NOISE = """
struct NZ {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) {
    float3 i = floor(x); float3 f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1, 0, 0)), f.x), lerp(h(i + float3(0, 1, 0)), h(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(h(i + float3(0, 0, 1)), h(i + float3(1, 0, 1)), f.x), lerp(h(i + float3(0, 1, 1)), h(i + float3(1, 1, 1)), f.x), f.y), f.z);
  }
  float fbm(float3 p) { return 0.5 * n(p) + 0.25 * n(p * 2.03) + 0.125 * n(p * 4.01) + 0.0625 * n(p * 8.07); }
};
NZ k;
float3 P = lerp(L, W, UseWorld) / 100.0;
float3 q = P * Scale;
float m = k.fbm(q) + 0.35 * (k.n(float3(q.x * 6.0, q.y * 6.0, q.z * 0.4)) - 0.5);
float rust = smoothstep(1.0 - Amount, 1.0 - Amount + 0.12, m * 1.1);
"""
COLOR_CODE = NOISE + """
float g = lerp(1.0 - Grime, 1.0, saturate(L.z / 150.0));
float v = 0.85 + 0.3 * k.n(P * 3.0);
return lerp(Base, RustColor, rust) * g * v;
"""
ROUGH_CODE = NOISE + "return lerp(Rough, RustRough, rust);"
RIB_CODE = "if (Pitch <= 0.0) return float3(0, 0, 1);\nfloat d = cos(6.2831853 * UV.x / Pitch);\nreturn normalize(float3(-Depth * d, 0.0, 1.0));"


def custom(mat, code, out_type, inputs, x, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property("code", code)
    node.set_editor_property("output_type", out_type)
    ins = []
    for name in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        ins.append(ci)
    node.set_editor_property("inputs", ins)
    return node


def param(mat, name, value, x, y):
    if isinstance(value, tuple):
        p = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
        p.set_editor_property("default_value", unreal.LinearColor(*value, 1.0))
    else:
        p = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
        p.set_editor_property("default_value", value)
    p.set_editor_property("parameter_name", name)
    return p


def master():
    path = f"{DEST}/M_Abandoned"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)   # de cero
    mat = tools.create_asset("M_Abandoned", DEST, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_nanite", True)
    local = mel.create_material_expression(mat, unreal.MaterialExpressionLocalPosition, -1400, 0)
    world = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1400, 150)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1400, 600)
    p = {n: param(mat, n, v, -1100, 100 * i) for i, (n, v) in enumerate([
        ("Base", (0.5, 0.5, 0.5)), ("RustColor", (0.20, 0.09, 0.04)), ("Amount", 0.2), ("Scale", 0.5), ("Grime", 0.3),
        ("UseWorld", 0.0), ("Rough", 0.6), ("RustRough", 0.9), ("Metallic", 0.0), ("Pitch", 0.0), ("Depth", 0.4)])}
    common = {"L": local, "W": world, "UseWorld": p["UseWorld"], "Amount": p["Amount"], "Scale": p["Scale"]}
    col = custom(mat, COLOR_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                 list(common) + ["Base", "RustColor", "Grime"], -600, 0)
    rough = custom(mat, ROUGH_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT1, list(common) + ["Rough", "RustRough"], -600, 300)
    rib = custom(mat, RIB_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["UV", "Pitch", "Depth"], -600, 600)
    for node, names in ((col, ["Base", "RustColor", "Grime"]), (rough, ["Rough", "RustRough"])):
        for n, src in common.items():
            mel.connect_material_expressions(src if n in ("L", "W") else src, "", node, n)
        for n in names:
            mel.connect_material_expressions(p[n], "", node, n)
    mel.connect_material_expressions(uv, "", rib, "UV")
    mel.connect_material_expressions(p["Pitch"], "", rib, "Pitch")
    mel.connect_material_expressions(p["Depth"], "", rib, "Depth")
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(p["Metallic"], "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(rib, "", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


# Colores (lineales) de cada parte: los de las fotos (chapa galvanizada clara, oficina roja) y gastados.
LOOKS = {
    "Sheet": {"Base": (0.36, 0.38, 0.40), "RustColor": (0.22, 0.12, 0.06), "Amount": 0.16, "Scale": 0.35, "Grime": 0.45,
              "Rough": 0.38, "Metallic": 0.85, "Pitch": 0.076, "Depth": 0.45},   # gris metálico (no blanco)
    "Steel": {"Base": (0.10, 0.10, 0.11), "RustColor": (0.18, 0.08, 0.035), "Amount": 0.35, "Scale": 0.8, "Grime": 0.2,
              "Rough": 0.55, "Metallic": 0.7},
    "Concrete": {"Base": (0.33, 0.32, 0.30), "RustColor": (0.06, 0.055, 0.05), "Amount": 0.30, "Scale": 0.25, "Grime": 0.0,
                 "Rough": 0.85, "RustRough": 0.4, "UseWorld": 1.0},
    "OfficeRed": {"Base": (0.22, 0.025, 0.02), "RustColor": (0.10, 0.05, 0.03), "Amount": 0.18, "Scale": 0.7, "Grime": 0.35,
                  "Rough": 0.6},
    "OfficeWhite": {"Base": (0.65, 0.65, 0.62), "Amount": 0.12, "Grime": 0.3, "Rough": 0.6},
    "Glass": {"Base": (0.02, 0.025, 0.03), "Amount": 0.25, "RustColor": (0.10, 0.09, 0.07), "Rough": 0.15, "RustRough": 0.7},
    "WreckPaint": {"Base": (0.32, 0.06, 0.04), "RustColor": (0.20, 0.08, 0.03), "Amount": 0.55, "Scale": 0.9, "Grime": 0.4,
                   "Rough": 0.7},
    "WreckBox": {"Base": (0.40, 0.34, 0.22), "RustColor": (0.18, 0.09, 0.04), "Amount": 0.5, "Scale": 0.8, "Grime": 0.4},
    "WreckMetal": {"Base": (0.12, 0.08, 0.06), "RustColor": (0.22, 0.09, 0.03), "Amount": 0.75, "Scale": 1.2, "Grime": 0.2,
                   "Rough": 0.8, "Metallic": 0.3},
    "WreckInterior": {"Base": (0.06, 0.055, 0.05), "Amount": 0.3, "RustColor": (0.12, 0.10, 0.07), "Rough": 0.9},
    "TireOld": {"Base": (0.025, 0.025, 0.025), "RustColor": (0.22, 0.19, 0.14), "Amount": 0.30, "Scale": 1.5, "Grime": 0.0,
                "Rough": 0.9},
    "BarrelBlue": {"Base": (0.03, 0.10, 0.30), "RustColor": (0.22, 0.09, 0.03), "Amount": 0.45, "Scale": 1.5, "Grime": 0.3,
                   "Rough": 0.6, "Metallic": 0.4},
    "BarrelRed": {"Base": (0.30, 0.03, 0.02), "RustColor": (0.22, 0.09, 0.03), "Amount": 0.45, "Scale": 1.5, "Grime": 0.3,
                  "Rough": 0.6, "Metallic": 0.4},
    "AcopladoPaint": {"Base": (0.36, 0.035, 0.025), "RustColor": (0.20, 0.08, 0.03), "Amount": 0.5, "Scale": 0.9, "Grime": 0.4,
                      "Rough": 0.65},   # rojo de acoplado, gastado (pedido del usuario)
    "Yard": {"Base": (0.17, 0.135, 0.09), "RustColor": (0.08, 0.065, 0.045), "Amount": 0.45, "Scale": 0.12, "Grime": 0.0,
             "Rough": 0.95, "RustRough": 0.85, "UseWorld": 1.0},
    "Grass": {"Base": (0.07, 0.11, 0.03), "RustColor": (0.24, 0.20, 0.09), "Amount": 0.5, "Scale": 0.07, "Grime": 0.0,
              "Rough": 0.95, "RustRough": 0.95, "UseWorld": 1.0},
}


def instances(parent):
    out = {}
    for name, values in LOOKS.items():
        path = f"{DEST}/MI_Galpon_{name}"
        mi = eal.load_asset(path) or tools.create_asset(f"MI_Galpon_{name}", DEST, unreal.MaterialInstanceConstant,
                                                        unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, parent)
        for k, v in values.items():
            if isinstance(v, tuple):
                mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1.0))
            else:
                mel.set_material_instance_scalar_parameter_value(mi, k, v)
        eal.save_loaded_asset(mi, only_if_is_dirty=False)
        out[name] = mi
    return out


# --- 2. Mallas -----------------------------------------------------------------------------------------
SLOT_LOOK = {"M_GalponSheet": "Sheet", "M_GalponSteel": "Steel", "M_GalponConcrete": "Concrete", "M_OfficeRed": "OfficeRed",
             "M_OfficeWhite": "OfficeWhite", "M_GalponGlass": "Glass", "M_WreckPaint": "WreckPaint", "M_WreckBox": "WreckBox",
             "M_WreckMetal": "WreckMetal", "M_WreckInterior": "WreckInterior", "M_TireOld": "TireOld", "M_Barrel": "BarrelBlue"}


def import_mesh(name, nanite, looks):
    o = unreal.FbxImportUI()
    o.set_editor_property("import_as_skeletal", False)
    o.set_editor_property("import_mesh", True)
    o.set_editor_property("import_materials", False)
    o.set_editor_property("import_textures", False)
    o.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
    o.static_mesh_import_data.set_editor_property("combine_meshes", True)
    task = unreal.AssetImportTask()
    for k, v in (("filename", os.path.join(SRC, f"{name}.fbx")), ("destination_path", DEST), ("destination_name", name),
                 ("automated", True), ("replace_existing", True), ("save", False), ("options", o)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    mesh = eal.load_asset(f"{DEST}/{name}")
    if mesh is None:
        fail(f"no se importó {name}")
    slots = mesh.get_editor_property("static_materials")
    for i, slot in enumerate(slots):
        sname = str(slot.get_editor_property("material_slot_name"))
        key = next((v for k, v in SLOT_LOOK.items() if sname.startswith(k)), "Steel")
        slot.set_editor_property("material_interface", looks[key])
        slots[i] = slot
    mesh.set_editor_property("static_materials", slots)
    nan = mesh.get_editor_property("nanite_settings")
    nan.enabled = nanite
    mesh.set_editor_property("nanite_settings", nan)
    with open(os.path.join(SRC, f"{name}.mesh.json"), encoding="utf-8") as fh:
        boxes = json.load(fh)["boxes"]
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sub.remove_collisions(mesh)
    sub.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    body = mesh.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    elems = []
    for b in boxes:
        k = unreal.KBoxElem()
        k.set_editor_property("center", unreal.Vector(*b["center"]))
        k.set_editor_property("x", b["size"][0])
        k.set_editor_property("y", b["size"][1])
        k.set_editor_property("z", b["size"][2])
        elems.append(k)
    agg.set_editor_property("box_elems", elems)
    body.set_editor_property("agg_geom", agg)
    mesh.modify()
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    return mesh


# --- 3. El lugar ---------------------------------------------------------------------------------------
def put(mesh, x, y, z, yaw=0.0, label="", pitch=0.0, roll=0.0, scale=None, material=None):
    a = actors.spawn_actor_from_object(mesh, unreal.Vector(M(x), M(y), M(z)), unreal.Rotator(roll, pitch, yaw))
    if label:
        a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    if material:
        a.static_mesh_component.set_material(0, material)
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    return a


def slab(label, x0, x1, y0, y1, top, material):
    """Losa de cubo (20 cm de espesor) con la cara de arriba en `top` (m)."""
    cube = eal.load_asset(CUBE)
    return put(cube, (x0 + x1) / 2, (y0 + y1) / 2, top - 0.1, label=label, scale=((x1 - x0), (y1 - y0), 0.2), material=material)


def oil(x, y, size, yaw, material):
    d = actors.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(M(x), M(y), 20.0), unreal.Rotator(0.0, -90.0, yaw))
    d.set_folder_path(FOLDER)
    d.set_decal_material(material)
    comp = d.get_component_by_class(unreal.DecalComponent)
    comp.set_editor_property("decal_size", unreal.Vector(60.0, M(size) * 0.5, M(size) * 0.35))


def build_place(meshes, looks):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(MAP_PATH):
        fail("no se pudo abrir L_Proto_Depot")
    unreal.log(f"GALPON: {remove_folders([FOLDER])} actores viejos borrados")
    x0, x1, y0, y1 = YARD
    # Pasto alrededor, playón de tierra adentro del alambrado y el camino de la entrada hasta la banquina.
    slab("Galpon_Pasto", -1100.0, x1 + 20.0, y0 - 18.0, -14.0, 0.005, looks["Grass"])
    slab("Galpon_Playon", x0, x1, y0, y1, 0.015, looks["Yard"])
    slab("Galpon_Entrada", GATE[0], GATE[1], y1, -6.2, 0.015, looks["Yard"])
    gal = put(meshes["SM_Galpon"], G[0], G[1], 0.0, label="Galpon")
    unreal.log(f"GALPON: galpón en {G}, abertura de {OPEN_X[0]} a {OPEN_X[1]} mirando a la ruta")

    # Alambrado en el borde del playón (con la entrada libre). Se mide el paño para saber cuántos van.
    post, panel = eal.load_asset(FENCE_POST), eal.load_asset(FENCE_PANEL)
    if post and panel:
        ext = panel.get_bounding_box()
        along_x = (ext.max.x - ext.min.x) >= (ext.max.y - ext.min.y)
        plen = ((ext.max.x - ext.min.x) if along_x else (ext.max.y - ext.min.y)) / 100.0
        unreal.log(f"GALPON: paño de alambrado de {plen:.2f} m (a lo largo de {'X' if along_x else 'Y'})")
        sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (GATE[1], y1)), ((GATE[0], y1), (x0, y1)), ((x0, y1), (x0, y0))]
        n_panels = 0
        for (ax, ay), (bx, by) in sides:
            length = math.hypot(bx - ax, by - ay)
            yaw = math.degrees(math.atan2(by - ay, bx - ax)) - (0.0 if along_x else 90.0)
            count = max(1, round(length / plen))
            step = length / count
            for i in range(count + 1):
                t = i * step / length
                put(post, ax + (bx - ax) * t, ay + (by - ay) * t, 0.0, yaw=yaw)
            for i in range(count):
                t = (i + 0.5) * step / length
                put(panel, ax + (bx - ax) * t, ay + (by - ay) * t, 0.0, yaw=yaw, scale=((step / plen, 1, 1) if along_x else (1, step / plen, 1)))
                n_panels += 1
        unreal.log(f"GALPON: alambrado con {n_panels} paños")

    # Cubiertas APILADAS (acostadas) a los dos costados de la entrada, contra los tramos de pared del frente.
    tire = meshes["SM_TireOld"]
    stacks = [(OPEN_X[0] - 1.5, FRONT_Y + 0.9, 5), (OPEN_X[0] - 2.6, FRONT_Y + 0.9, 4), (OPEN_X[0] - 2.05, FRONT_Y + 1.95, 3),
              (OPEN_X[1] + 1.5, FRONT_Y + 0.9, 5), (OPEN_X[1] + 2.6, FRONT_Y + 0.9, 3), (OPEN_X[1] + 2.05, FRONT_Y + 1.95, 4)]
    n_tires = 0
    for sx, sy, count in stacks:
        for k in range(count):
            rot = unreal.Rotator(0.0, 90.0, rng.uniform(0, 360))          # acostada: el eje para arriba
            center = unreal.Vector(M(sx + rng.uniform(-0.05, 0.05)), M(sy + rng.uniform(-0.05, 0.05)), M(0.16 + 0.28 * k))
            offset = rot.quaternion().rotate_vector(unreal.Vector(0.0, 0.0, 50.9))     # del piso de la malla (origen) a su centro
            a = actors.spawn_actor_from_object(tire, center - offset, rot)
            a.set_folder_path(FOLDER)
            n_tires += 1
    # Unas pocas apoyadas contra la cabecera de afuera (lejos de la entrada).
    for i in range(3):
        put(tire, G[0] + 15.6, G[1] - 6.0 + i * 1.2, 0.0, yaw=90.0, roll=-12.0)
        n_tires += 1
    unreal.log(f"GALPON: {n_tires} cubiertas (pilas a los costados de la entrada y contra la cabecera)")

    # El 1114 destrozado en una esquina del playón y el acoplado sin ruedas sobre 6 tambores, del otro lado.
    put(meshes["SM_WreckTruck"], -1076.0, -52.0, 0.0, yaw=35.0, label="Galpon_CamionDestrozado")
    acx, acy, acyaw = -1024.0, -60.0, -80.0
    acoplado = put(meshes["SM_AcopladoAbandoned"], acx, acy, -0.14, yaw=acyaw, label="Galpon_AcopladoSobreTambores")
    acoplado.static_mesh_component.set_material_by_name("M_WreckPaint", looks["AcopladoPaint"])   # rojo gastado
    rad = math.radians(acyaw)
    for lx in (0.3, -3.6, -6.9):
        for ly in (0.85, -0.85):
            wx = acx + lx * math.cos(rad) - ly * math.sin(rad)
            wy = acy + lx * math.sin(rad) + ly * math.cos(rad)
            put(meshes["SM_Barrel"], wx, wy, 0.0, yaw=rng.uniform(0, 360),
                material=looks["BarrelRed" if rng.random() < 0.5 else "BarrelBlue"])
    # Tambores sueltos: al lado de la oficina (adentro) y contra el alambrado.
    for bx, by in ((G[0] - 7.6, G[1] + 9.0), (G[0] - 7.0, G[1] + 9.5), (G[0] - 7.5, G[1] + 10.2), (-1083.5, -100.0),
                   (-1082.8, -101.0), (-1017.0, -101.5)):
        put(meshes["SM_Barrel"], bx, by, 0.0, yaw=rng.uniform(0, 360), material=looks["BarrelRed" if rng.random() < 0.5 else "BarrelBlue"])
    # Uno volcado.
    put(meshes["SM_Barrel"], -1080.0, -98.0, 0.29, pitch=90.0, yaw=30.0, material=looks["BarrelBlue"])

    # Manchas de aceite: en el playón (más cerca de la entrada y de donde estacionan) y en el piso del galpón.
    mat = eal.load_asset(OIL)
    n_oil = 0
    if mat:
        for _ in range(16):
            oil(rng.uniform(OPEN_X[0], OPEN_X[1]), rng.uniform(FRONT_Y + 2, y1 - 3), rng.uniform(1.0, 3.2), rng.uniform(0, 360), mat)
            n_oil += 1
        for _ in range(10):
            oil(rng.uniform(G[0] - 13, G[0] + 13), rng.uniform(G[1] - 10, G[1] + 9), rng.uniform(0.8, 2.6), rng.uniform(0, 360), mat)
            n_oil += 1
        for _ in range(3):
            oil(-1076.0 + rng.uniform(-3, 3), -52.0 + rng.uniform(-2, 2), rng.uniform(1.5, 3.0), rng.uniform(0, 360), mat)
            n_oil += 1
    # Matas de pasto: afuera del alambrado (muchas), pegadas al alambrado por dentro y al pie de las paredes.
    bushes = [eal.load_asset(p) for p in BUSHES if eal.does_asset_exist(p)]
    n_bush = 0
    if bushes:
        for _ in range(260):
            side = rng.random()
            if side < 0.7:   # anillo de afuera
                while True:
                    bx, by = rng.uniform(-1099, x1 + 18), rng.uniform(y0 - 16, -16)
                    if not (x0 - 0.5 < bx < x1 + 0.5 and y0 - 0.5 < by < y1 + 0.5) and not (GATE[0] < bx < GATE[1] and by > y1):
                        break
            elif side < 0.88:  # contra el alambrado, por dentro
                t = rng.random()
                bx, by = rng.choice([(x0 + 0.6, y0 + t * (y1 - y0)), (x1 - 0.6, y0 + t * (y1 - y0)), (x0 + t * (x1 - x0), y0 + 0.6)])
            else:              # al pie de las paredes del galpón (afuera)
                bx, by = rng.choice([(G[0] + rng.uniform(-15, 15), G[1] - 12.4), (G[0] - 15.4, G[1] + rng.uniform(-12, 12)),
                                     (G[0] + 15.4, G[1] + rng.uniform(-12, 12))])
            s = rng.uniform(0.7, 1.4)
            put(rng.choice(bushes), bx, by, 0.0, yaw=rng.uniform(0, 360), scale=(s, s, s))
            n_bush += 1
        tree = eal.load_asset(DEAD_TREE)
        if tree:
            put(tree, -1092.0, -112.0, 0.0, yaw=40.0, label="Galpon_ArbolSeco")
            put(tree, -1006.0, -95.0, 0.0, yaw=200.0, scale=(0.8, 0.8, 0.8))
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log(f"GALPON: {n_oil} manchas de aceite, {n_bush} matas de pasto")


master_mat = master()
looks = instances(master_mat)
meshes = {name: import_mesh(name, nanite, looks) for name, nanite in (("SM_Galpon", True), ("SM_WreckTruck", True),
                                                                        ("SM_AcopladoAbandoned", True), ("SM_Barrel", False),
                                                                        ("SM_TireOld", False))}
unreal.log(f"GALPON: mallas {list(meshes)}")
build_place(meshes, looks)
unreal.log("GALPON_DONE")
unreal.SystemLibrary.quit_editor()
