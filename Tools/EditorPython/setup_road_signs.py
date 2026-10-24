"""CARTELES DE DESTINOS de ruta (D-069) en Unreal: letra, modelo, materiales, estilo, BP_RoadSign y una muestra.

  1. Letra: T_SignFont (de Tools/UI/make_sign_font.py) y F_RoadSign, fuente "offline" para el texto en el mundo
     (la arma unreal.SignFontLibrary: Python no puede tocar las texturas de una fuente).
  2. Modelo: SM_RoadSign_1..4 (chapa de 1 a 4 renglones con postes; colisión en chapa y postes desde su .mesh.json) y
     SM_RoadSignArrow (de Tools/Blender/make_road_sign.py). Sin Nanite: piezas chicas.
  3. Materiales: M_RoadSign_Green (cara), M_RoadSign_White (borde y flechas), M_RoadSign_Metal (dorso y postes).
  4. DA_RoadSignStyle (medidas de RoadSign_points.json y de la letra) y BP_RoadSign (ARoadSign con ese estilo).
  5. Muestra en L_Proto_Depot ("ArgenTruck.Mapa 2"), al costado de la ruta junto al playón de acoplados, mirando a la
     ruta: el de la foto del usuario (ALBERDI 1 ->, <- G.ALVEAR 17, <- OBERA 25), "próximas ciudades" por la ruta,
     antes de una rotonda y uno de 4 renglones (cruce).
Re-ejecutable (rehace todo lo suyo). Ejecutar con:
  Tools/Scripts/editor_python.sh Tools/EditorPython/setup_road_signs.py --gui
Salida: ROADSIGNS ... y ROADSIGNS_DONE.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blockout_tools import M, remove_folders  # noqa: E402

PROJECT = unreal.Paths.project_dir()
SRC = os.path.join(PROJECT, "SourceArt", "Signs", "RoadSign")
FONT_SRC = os.path.join(PROJECT, "SourceArt", "Fonts", "Barlow")
DEST = "/Game/ArgenTruck/World/Signs"
DATA = "/Game/ArgenTruck/Data/World"
MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
FOLDER = "RoadSigns"
MAX_ROWS = 4

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = unreal.RoadSignArrow


def fail(msg):
    unreal.log_error("ROADSIGNS_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


def import_file(path, dest, name, options=None):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    if options:
        task.set_editor_property("options", options)
    tools.import_asset_tasks([task])
    asset = eal.load_asset(f"{dest}/{name}")
    if asset is None:
        fail(f"no se importó {name}")
    return asset


# --- 1. Letra ------------------------------------------------------------------------------------------
tex = import_file(os.path.join(FONT_SRC, "T_SignFont.png"), DEST, "T_SignFont")
tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)   # con mips: se lee de lejos
tex.set_editor_property("never_stream", True)
tex.set_editor_property("srgb", True)
eal.save_loaded_asset(tex, only_if_is_dirty=False)
font = unreal.SignFontLibrary.build_offline_font(f"{DEST}/F_RoadSign", tex, os.path.join(FONT_SRC, "SignFont.json"))
if font is None:
    fail("no se pudo armar F_RoadSign (ver el log: SignFont)")
eal.save_loaded_asset(font, only_if_is_dirty=False)
with open(os.path.join(FONT_SRC, "SignFont.json"), encoding="utf-8") as fh:
    METRICS = json.load(fh)
unreal.log(f"ROADSIGNS: letra F_RoadSign (mayúscula = {METRICS['cap_ratio']} de la línea)")


# --- 2. Materiales -------------------------------------------------------------------------------------
def material(name, color, roughness, metallic):
    path = f"{DEST}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)   # de cero (borrar nodos deja restos)
    mat = tools.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for prop, value, y in ((unreal.MaterialProperty.MP_ROUGHNESS, roughness, 200), (unreal.MaterialProperty.MP_METALLIC, metallic, 300)):
        k = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, y)
        k.set_editor_property("r", value)
        mel.connect_material_property(k, "", prop)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


# Verde vial (lineal ~ sRGB #0B5B3F de la foto), blanco reflectivo y galvanizado.
MATS = {"M_SignGreen": material("M_RoadSign_Green", (0.004, 0.105, 0.05), 0.55, 0.0),
        "M_SignWhite": material("M_RoadSign_White", (0.80, 0.80, 0.78), 0.45, 0.0),
        "M_SignMetal": material("M_RoadSign_Metal", (0.55, 0.56, 0.57), 0.40, 0.85)}


# --- 3. Mallas -----------------------------------------------------------------------------------------
def static_options():
    o = unreal.FbxImportUI()
    o.set_editor_property("import_as_skeletal", False)
    o.set_editor_property("import_mesh", True)
    o.set_editor_property("import_materials", False)
    o.set_editor_property("import_textures", False)
    d = o.static_mesh_import_data
    d.set_editor_property("auto_generate_collision", False)
    d.set_editor_property("combine_meshes", True)
    return o


def set_slots(mesh):
    """Material de cada ranura por su nombre (el del material de Blender). Ejemplo: "M_SignGreen" -> M_RoadSign_Green.
    Hay que volver a poner cada elemento en la lista (slots[i] = slot): si no, no queda."""
    slots = mesh.get_editor_property("static_materials")
    for i, slot in enumerate(slots):
        name = str(slot.get_editor_property("material_slot_name"))
        mat = next((m for key, m in MATS.items() if name.startswith(key)), MATS["M_SignMetal"])
        slot.set_editor_property("material_interface", mat)
        slots[i] = slot
    mesh.set_editor_property("static_materials", slots)


def collision(mesh, path):
    """Cajas de colisión del .mesh.json (chapa y postes; el resto de la malla no choca)."""
    with open(path, encoding="utf-8") as fh:
        boxes = json.load(fh)["boxes"]
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sub.remove_collisions(mesh)
    sub.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    body = mesh.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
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


panels = []
for rows in range(1, MAX_ROWS + 1):
    name = f"SM_RoadSign_{rows}"
    mesh = import_file(os.path.join(SRC, f"{name}.fbx"), DEST, name, static_options())
    set_slots(mesh)
    collision(mesh, os.path.join(SRC, f"{name}.mesh.json"))
    mesh.modify()
    eal.save_loaded_asset(mesh, only_if_is_dirty=False)
    panels.append(mesh)
arrow = import_file(os.path.join(SRC, "SM_RoadSignArrow.fbx"), DEST, "SM_RoadSignArrow", static_options())
set_slots(arrow)
eal.save_loaded_asset(arrow, only_if_is_dirty=False)
unreal.log(f"ROADSIGNS: {len(panels)} chapas y la flecha importadas")

# --- 4. Estilo y Blueprint -----------------------------------------------------------------------------
with open(os.path.join(SRC, "RoadSign_points.json"), encoding="utf-8") as fh:
    P = json.load(fh)
style = eal.load_asset(f"{DATA}/DA_RoadSignStyle")
if style is None:
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.RoadSignStyle)
    style = tools.create_asset("DA_RoadSignStyle", DATA, unreal.RoadSignStyle, f)
for prop, value in {"panel_meshes": panels, "arrow_mesh": arrow, "font": font,
                    "text_color": unreal.LinearColor(0.85, 0.85, 0.83, 1.0),
                    "letter_height": P["letter_height"], "cap_ratio": METRICS["cap_ratio"], "cap_top_ratio": METRICS["cap_top_ratio"],
                    "panel_bottom_z": P["panel_bottom_z"], "row_spacing": P["row_spacing"], "panel_padding": P["panel_padding"],
                    "face_x": P["face_x"], "arrow_left_y": P["arrow_left_y"], "arrow_right_y": P["arrow_right_y"],
                    "name_left_y": P["name_left_y"], "name_left_no_arrow_y": P["name_left_no_arrow_y"],
                    "km_right_y": P["km_right_y"], "km_right_no_arrow_y": P["km_right_no_arrow_y"]}.items():
    style.set_editor_property(prop, value)
style.modify()
eal.save_loaded_asset(style, only_if_is_dirty=False)

bp_path = f"{DEST}/BP_RoadSign"
bp = eal.load_asset(bp_path)
if bp is None:
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.RoadSign)
    bp = tools.create_asset("BP_RoadSign", DEST, unreal.Blueprint, f)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("style", style)
bp.modify()
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp, only_if_is_dirty=False)


# --- 5. Muestra en el mapa 2 ---------------------------------------------------------------------------
def row(place, km, arrow_dir):
    r = unreal.RoadSignRow()
    r.set_editor_property("place", unreal.Text(place))
    r.set_editor_property("distance_km", km)
    r.set_editor_property("arrow", arrow_dir)
    return r


# Al sur de la ruta (banquina hasta y = -6,15 m), al oeste del playón de acoplados, mirando a la ruta (+Y = norte).
SAMPLES = [
    ("Cartel_Foto", (-965.0, -11.0), [row("Alberdi", 1, A.RIGHT), row("G.Alvear", 17, A.LEFT), row("Oberá", 25, A.LEFT)]),
    ("Cartel_ProximasCiudades", (-980.0, -11.0), [row("Junín", 45, A.NONE), row("Lincoln", 98, A.NONE),
                                                   row("General Villegas", 210, A.NONE)]),
    ("Cartel_Rotonda", (-995.0, -11.0), [row("Pergamino", 64, A.STRAIGHT), row("Salto", 52, A.STRAIGHT_LEFT),
                                         row("Rojas", 30, A.STRAIGHT_RIGHT)]),
    ("Cartel_Cruce", (-1010.0, -11.0), [row("Chacabuco", 22, A.STRAIGHT), row("Chivilcoy", 87, A.LEFT),
                                        row("Bragado", 64, A.LEFT), row("Arrecifes", 70, A.RIGHT)]),
]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not les.load_level(MAP_PATH):
    fail("no se pudo abrir L_Proto_Depot")
unreal.log(f"ROADSIGNS: {remove_folders([FOLDER])} carteles viejos borrados")
for label, (x, y), rows in SAMPLES:
    sign = actors.spawn_actor_from_object(bp, unreal.Vector(M(x), M(y), 0.0), unreal.Rotator(0.0, 0.0, 90.0))
    sign.set_actor_label(label)
    sign.set_folder_path(FOLDER)
    sign.set_rows(rows)
    unreal.log(f"ROADSIGNS: {label} en ({x}, {y}) m con {len(rows)} renglones")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("ROADSIGNS_DONE")
unreal.SystemLibrary.quit_editor()
