"""make_city_models.py — prepara los modelos DESCARGADOS de la ciudad (casas, edificios, farol, muros y árboles) (D-065).

Lee Tools/Blender/city_models.json y, por cada modelo:
  1. Lo importa, junta sus piezas y le aplica la escala y el giro con que vino.
  2. Lo pone en su tamaño REAL (escala pareja hasta "height_m") y lo gira para que la fachada mire a -Y de Blender
     (en Unreal queda mirando a +Y). El origen queda en el piso, en el medio del frente.
     Ejemplo: city_house (2,9 unidades de alto en el archivo) -> 7 m de alto y 8,7 m de frente.
  3. Pasa el color de cada cara (del material o de la textura) a COLORES DE VÉRTICE y en el canal alfa marca qué
     es PARED PARA PINTAR (1) y qué no (0: techos, ventanas, puertas, marcos). En Unreal un solo material
     (M_CityBuilding) pinta las paredes del color que le toca a cada casa.
       "paint": "auto"    -> paredes = caras verticales claras y grises (modelos sin colores)
       "paint": "colored" -> paredes = caras verticales ya pintadas de un color (se repintan con otro)
       "paint": [nombres] -> las caras de esos materiales
     VENTANAS (alfa 0,5): "windows": [nombres de materiales], "none", o (sin nada) vidrio oscuro o celeste en caras chicas
     de la fachada. De noche M_CityBuilding las prende en la mitad de las casas.
     A los modelos sin colores (todo gris) se les oscurecen los techos inclinados (tejas) y se aclaran las losas.
  4. Exporta a SourceArt/City/<Id>/SM_City_<Id>.fbx (centímetros) y anota en SourceArt/City/catalog.json el frente,
     el fondo, el alto, el peso y "wall_lum" (lo claro que es la pared: Unreal lo usa para que el color nuevo conserve
     las sombras de la textura). Ejemplo: {"id": "CITY_HOUSE", "kind": "house", "width_m": 8.7, "depth_m": 7.4, ...}
  FAROL: el origen va en la base del poste y "light" = dónde está la lámpara (cm, ejes de Unreal, el brazo hacia +Y).
  ÁRBOLES ("trees"): el origen en la base del tronco; los que traen textura (hojas recortadas) se exportan con dos
  materiales (Bark y Leaves) y sus texturas en SourceArt/City/Trees/; los que no, con colores de vértice.
  --views <carpeta>: además saca 4 vistas de cada uno (la última muestra en ROJO lo que se pinta) para revisar.
  --only <Id>: solo ese modelo (o ese árbol).
Ejemplo: Tools/Scripts/blender.sh Tools/Blender/make_city_models.py --views Saved/Previews/Buildings/_work/views
"""
import json
import math
import os
import statistics
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "SourceArt", "City")
# Giro (grados, alrededor de Z) que lleva la fachada a -Y. Ejemplo: fachada en +x -> girar -90°.
FRONT_YAW = {"-y": 0.0, "+x": -90.0, "+y": 180.0, "-x": 90.0}
ROOF_TILE = (0.075, 0.06, 0.055)     # tejas de los modelos grises (lineal)
ROOF_SLAB = (0.35, 0.34, 0.32)       # losas (azoteas)


def log(msg):
    print(f"CITYMODEL {msg}", flush=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_linear(h):
    """'#4E7A2C' -> color lineal (r, g, b)."""
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


# --- 1. Importar -------------------------------------------------------------------------------------------

def import_meshes(path):
    """Importa el archivo y devuelve sus mallas con las transformaciones (y las de los padres) aplicadas."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return meshes


def join(meshes):
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


# --- 2. Colores de vértice ------------------------------------------------------------------------------------

def tex_node(mat, socket="Base Color"):
    """El nodo de textura conectado al color base del material (o None)."""
    if not mat or not mat.use_nodes:
        return None
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs[socket].links:
        return None
    node = bsdf.inputs[socket].links[0].from_node
    return node if node.type == "TEX_IMAGE" and node.image is not None and node.image.size[0] > 0 else None


def base_color(mat):
    if mat is None:
        return (0.8, 0.8, 0.8)
    if mat.use_nodes:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            return tuple(bsdf.inputs["Base Color"].default_value[:3])
    return tuple(mat.diffuse_color[:3])


def face_colors(obj, cfg, height):
    """Pinta los vértices de cada cara con su color (lineal) y alfa = 1 si es pared para pintar.
    Se corre con el modelo YA en metros (height = alto). Devuelve lo claras que son las paredes (mediana), o None.
    Ejemplo: city_house -> paredes "White" con alfa 1; techo "Grey" con alfa 0; devuelve 0.5.
    En "colored" son pared los colores que cubren al menos el 8 % de las caras verticales entre 0,4 m y el 88 % del
    alto (así no se pintan los vidrios, el tanque de agua de arriba ni la base)."""
    me = obj.data
    slots = list(obj.material_slots)
    pixels = {}
    for i, s in enumerate(slots):
        node = tex_node(s.material)
        if node:
            pixels[i] = (node.image.size[0], node.image.size[1], list(node.image.pixels))
    colors = [base_color(s.material) for s in slots] or [(0.8, 0.8, 0.8)]
    names = [(s.material.name if s.material else "") for s in slots] or [""]
    untextured_gray = not pixels and all(max(c) - min(c) < 0.02 for c in colors)
    paint = cfg.get("paint", "auto")
    uv = me.uv_layers.active.data if me.uv_layers else None
    attr = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    wall_lums = []
    face_col = []
    for poly in me.polygons:
        mi = min(poly.material_index, len(colors) - 1)
        col = colors[mi]
        if mi in pixels and uv:
            w, h, px = pixels[mi]
            u = sum(uv[li].uv.x for li in poly.loop_indices) / poly.loop_total
            v = sum(uv[li].uv.y for li in poly.loop_indices) / poly.loop_total
            x, y = int((u % 1.0) * w) % w, int((v % 1.0) * h) % h
            k = (y * w + x) * 4
            col = tuple(px[k:k + 3])   # Blender ya da los píxeles en lineal
        face_col.append(col)
    key = lambda c: tuple(round(v * 6) for v in c)   # colores "parecidos" (de a 0,17: las sombras de la textura juntas)
    in_band = lambda poly: abs(poly.normal.z) < 0.35 and 0.4 < poly.center.z < height * 0.88
    wall_keys = set()
    if paint == "colored":
        area = {}
        for poly, col in zip(me.polygons, face_col):
            if in_band(poly) and 0.02 < lum(col) < 0.75:
                area[key(col)] = area.get(key(col), 0.0) + poly.area
        total = sum(area.values()) or 1.0
        wall_keys = {k for k, a in area.items() if a / total >= 0.08}
    win_names = cfg.get("windows")
    windows = 0
    for poly, col in zip(me.polygons, face_col):
        mi = min(poly.material_index, len(colors) - 1)
        L, sat = lum(col), max(col) - min(col)
        nz = poly.normal.z
        vertical = abs(nz) < 0.35
        if paint == "auto":
            wall = vertical and L > 0.3 and sat < 0.12
        elif paint == "colored":
            wall = in_band(poly) and key(col) in wall_keys
        else:
            wall = names[mi] in paint
        # Ventana (alfa 0,5: de noche se prende en la mitad de las casas): por nombre de material, o vidrio oscuro o
        # celeste en una cara vertical chica de la fachada. Los modelos todo grises no tienen cómo saberlo: sin ventanas.
        window = False
        in_facade = vertical and 0.5 < poly.center.z < height * 0.92
        if not wall and isinstance(win_names, list):
            window = in_facade and names[mi] in win_names
        elif not wall and win_names != "none" and not untextured_gray:
            if paint == "colored":
                # Vidrio gris celeste de la paleta (0,47 0,50 0,52), en caras chicas; las cornisas son más claras y grandes.
                glass = col[2] >= col[0] + 0.02 and sat < 0.1 and 0.3 < L < 0.56 and poly.area < 1.5
            else:
                glass = L < 0.05                                                     # vidrio oscuro
            window = in_facade and glass and poly.area < 6.0
        if window:
            windows += 1
        if untextured_gray and not wall:
            if 0.35 <= nz < 0.97:
                col = ROOF_TILE
            elif nz >= 0.97:
                col = ROOF_SLAB
        if wall:
            wall_lums.append(lum(col))
        for li in poly.loop_indices:
            attr.data[li].color = (col[0], col[1], col[2], 1.0 if wall else (0.5 if window else 0.0))
    obj["windows"] = windows
    return statistics.median(wall_lums) if wall_lums else None


def tree_colors(obj, cfg, height):
    """Árboles SIN textura: tronco (abajo y cerca del eje) marrón; el resto, hojas. Alfa 0 (no se pinta)."""
    me = obj.data
    leaf, trunk = hex_linear(cfg.get("leaf", "#4E7A2C")), hex_linear(cfg.get("trunk", "#5A4632"))
    axis = Vector((0.0, 0.0))   # el pie del tronco ya está en el origen (make_tree)
    attr = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for poly in me.polygons:
        c = poly.center
        is_trunk = c.z < height * 0.35 and (Vector((c.x, c.y)) - axis).length < height * 0.04
        col = trunk if is_trunk else leaf
        for li in poly.loop_indices:
            attr.data[li].color = (col[0], col[1], col[2], 0.0)


# --- 3. Tamaño real y origen ------------------------------------------------------------------------------------

def bounds(me):
    vs = [v.co for v in me.vertices]
    return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
            Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))


def normalize(obj, cfg):
    """Gira la fachada a -Y, escala al alto real y pone el origen en el piso, en el medio del frente."""
    me = obj.data
    me.transform(Matrix.Rotation(math.radians(FRONT_YAW[cfg.get("front", "-y")]), 4, "Z"))
    lo, hi = bounds(me)
    s = cfg["height_m"] / max(hi.z - lo.z, 1e-6)
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -lo.y, -lo.z))))
    me.update()
    return (hi - lo) * s, s


def base_center(me, below):
    """Centro (x, y) de los vértices de abajo (hasta 'below' m del piso). Ejemplo: el pie del poste del farol."""
    pts = [v.co for v in me.vertices if v.co.z < below]
    return Vector((sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts), 0.0))


def trunk_boxes(me, height):
    """Cajas de colisión de los TRONCOS (no del follaje): los vértices del primer metro, juntados por cercanía (un
    grupo de árboles = una caja por tronco). Cada caja va del piso a 3 m (o la mitad del árbol). En cm, ejes de Unreal.
    Ejemplo: árbol común -> [{"center": [0, 0, 150], "size": [40, 40, 300]}]."""
    pts = [v.co for v in me.vertices if v.co.z < 1.0]
    groups = []
    for p in pts:
        for g in groups:
            if (Vector((p.x, p.y)) - g["c"]).length < 0.8:
                g["pts"].append(p)
                n = len(g["pts"])
                g["c"] = g["c"] * ((n - 1) / n) + Vector((p.x, p.y)) / n
                break
        else:
            groups.append({"c": Vector((p.x, p.y)), "pts": [p]})
    top = min(3.0, height * 0.5)
    boxes = []
    for g in groups:
        xs, ys = [p.x for p in g["pts"]], [p.y for p in g["pts"]]
        w, d = max(max(xs) - min(xs), 0.15), max(max(ys) - min(ys), 0.15)
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        boxes.append({"center": [round(cx * 100, 1), round(-cy * 100, 1), round(top * 50, 1)],
                      "size": [round(min(w, 1.2) * 100, 1), round(min(d, 1.2) * 100, 1), round(top * 100, 1)]})
    return boxes


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


# --- 4. Exportar ------------------------------------------------------------------------------------------------

def export_fbx(path, obj, slot_names=None):
    """FBX en CENTÍMETROS (unidad 0,01 y escala aplicada), en triángulos, con colores de vértice en sRGB (Unreal los guarda
    así y el material los vuelve a lineal; en "lineal" se verían más oscuros).
    slot_names: nombres de los materiales que quedan (los árboles con textura: ["Bark", "Leaves"]); sin eso,
    uno solo (M_CityBuilding)."""
    scene = bpy.context.scene
    data = obj.data.copy()
    data.transform(Matrix.Scale(100.0, 4))
    if slot_names is None:
        data.materials.clear()
        data.materials.append(bpy.data.materials.get("M_CityBuilding") or bpy.data.materials.new("M_CityBuilding"))
        for p in data.polygons:
            p.material_index = 0
    else:
        for i, n in enumerate(slot_names):
            data.materials[i] = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    tmp = bpy.data.objects.new(os.path.splitext(os.path.basename(path))[0], data)
    old_name = obj.name
    obj.name = old_name + "__orig"
    scene.collection.objects.link(tmp)
    old = scene.unit_settings.scale_length
    try:
        scene.unit_settings.scale_length = 0.01
        bpy.ops.object.select_all(action="DESELECT")
        tmp.select_set(True)
        bpy.context.view_layer.objects.active = tmp
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE",
                                 mesh_smooth_type="FACE", colors_type="SRGB", bake_anim=False, use_triangles=True)
    finally:
        scene.unit_settings.scale_length = old
        bpy.data.objects.remove(tmp, do_unlink=True)
        obj.name = old_name


def render_views(folder, model_id, obj, size):
    """4 vistas: frente (desde -Y), derecha, atrás y la última con lo que se PINTA en rojo y las ventanas en amarillo."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "VERTEX"
    scene.render.resolution_x, scene.render.resolution_y = 400, 300
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.lens = 35
    cam_data.clip_end = 5000
    center = Vector((0, size.y / 2, size.z / 2))
    dist = max(size) * 1.6
    for name, d in (("1_frente", (0.35, -1, 0.3)), ("2_derecha", (1, 0.2, 0.3)), ("3_atras", (-0.35, 1, 0.3)),
                    ("4_pintura", (0.6, -1, 0.4))):
        attr = obj.data.color_attributes.get("Col")
        saved = None
        if name == "4_pintura" and attr:
            # Rojo = pared que se pinta; amarillo = ventana que se prende de noche.
            saved = [tuple(d.color) for d in attr.data]
            for dd in attr.data:
                c = dd.color
                dd.color = ((1.0, 0.05, 0.05, 1.0) if c[3] > 0.75 else (1.0, 0.85, 0.1, 0.5) if c[3] > 0.25
                            else (c[0] * 0.4, c[1] * 0.4, c[2] * 0.4, c[3]))
        cam.location = center + Vector(d).normalized() * dist
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(folder, f"{model_id}_{name}.png")
        bpy.ops.render.render(write_still=True)
        if saved:
            for dd, c in zip(attr.data, saved):
                dd.color = c
    bpy.data.objects.remove(cam, do_unlink=True)


# --- Modelos ----------------------------------------------------------------------------------------------------

def make_model(cfg, src, views):
    reset()
    obj = join(import_meshes(os.path.join(src, cfg["file"])))
    size, scale = normalize(obj, cfg)
    wall_lum = face_colors(obj, cfg, size.z)
    entry = {"id": cfg["id"], "kind": cfg["kind"], "weight": cfg.get("weight", 1),
             "tint": bool(cfg.get("tint", True) and wall_lum), "wall_lum": round(wall_lum or 1.0, 4),
             "paint": cfg.get("paint") if isinstance(cfg.get("paint"), str) else "named",
             "windows": int(obj.get("windows", 0))}
    if cfg["kind"] == "lamp":
        # El farol: origen en el pie del poste; el brazo hacia -Y de Blender (+Y en Unreal = hacia la calle).
        foot = base_center(obj.data, 0.4)
        obj.data.transform(Matrix.Translation(-foot))
        lo, hi = bounds(obj.data)
        arm = Vector((lo.x, 0, 0)) if abs(lo.x) > abs(hi.x) else Vector((hi.x, 0, 0))
        yaw = math.atan2(-1.0, 0.0) - math.atan2(arm.y, arm.x)   # brazo -> -Y
        obj.data.transform(Matrix.Rotation(yaw, 4, "Z"))
        lo, hi = bounds(obj.data)
        tip = [v.co for v in obj.data.vertices if v.co.y < lo.y + 0.35]
        head = Vector((sum(p.x for p in tip) / len(tip), sum(p.y for p in tip) / len(tip), min(p.z for p in tip)))
        entry["light"] = [round(head.x * 100, 1), round(-head.y * 100, 1), round(head.z * 100 - 5, 1)]
        # La cara de abajo de la lámpara se prende de noche (alfa 1: M_CityLamp la hace brillar).
        attr = obj.data.color_attributes.get("Col")
        lit = 0
        for poly in obj.data.polygons:
            if poly.normal.z < -0.3 and (poly.center - head).length < 0.7:
                lit += 1
                for li in poly.loop_indices:
                    c = attr.data[li].color
                    attr.data[li].color = (c[0], c[1], c[2], 1.0)
        log(f"{cfg['id']}: {lit} caras de la lámpara")
        size = hi - lo
    folder = os.path.join(OUT, cfg["id"])
    os.makedirs(folder, exist_ok=True)
    export_fbx(os.path.join(folder, f"SM_City_{cfg['id']}.fbx"), obj)
    entry.update({"width_m": round(size.x, 2), "depth_m": round(size.y, 2), "height_m": round(size.z, 2),
                  "triangles": triangles(obj), "mesh": f"SM_City_{cfg['id']}"})
    log(f"{cfg['id']}: {size.x:.1f} x {size.y:.1f} x {size.z:.1f} m (escala {scale:.4f}), {triangles(obj)} triángulos, "
        f"pared {entry['wall_lum']}")
    if views:
        render_views(views, cfg["id"], obj, size)
    return [entry]


def save_texture(node, path):
    """Guarda la imagen de un nodo de textura como PNG (las texturas del FBX vienen adentro del archivo)."""
    img = node.image
    copy = img.copy()
    copy.filepath_raw = path
    copy.file_format = "PNG"
    copy.save()
    return os.path.basename(path)


def make_tree(cfg, src, views):
    """Uno o varios árboles de un archivo (split = cada objeto, un árbol). Escala pareja: el más alto = height_m."""
    reset()
    meshes = import_meshes(os.path.join(src, cfg["file"]))
    trees = meshes if cfg.get("split") else [join(meshes)]
    top = max(bounds(o.data)[1].z - bounds(o.data)[0].z for o in trees)
    scale = cfg["height_m"] / max(top, 1e-6)
    tex_dir = os.path.join(OUT, "Trees")
    os.makedirs(tex_dir, exist_ok=True)
    out = []
    for k, obj in enumerate(sorted(trees, key=lambda o: bounds(o.data)[0].x)):
        tid = f"{cfg['id']}_{k + 1}" if len(trees) > 1 else cfg["id"]
        me = obj.data
        me.transform(Matrix.Scale(scale, 4))
        lo, hi = bounds(me)
        me.transform(Matrix.Translation(Vector((0, 0, -lo.z))))
        foot = base_center(me, 0.6)
        me.transform(Matrix.Translation(-foot))
        me.update()
        lo, hi = bounds(me)
        textured = [s for s in obj.material_slots if tex_node(s.material)]
        entry = {"id": tid, "kind": "tree", "use": cfg.get("use", "sidewalk"), "weight": cfg.get("weight", 1) / len(trees),
                 "collision": trunk_boxes(me, hi.z - lo.z),
                 "width_m": round(hi.x - lo.x, 2), "depth_m": round(hi.y - lo.y, 2), "height_m": round(hi.z - lo.z, 2),
                 "triangles": triangles(obj), "mesh": f"SM_City_{tid}"}
        folder = os.path.join(OUT, "Trees", tid)
        os.makedirs(folder, exist_ok=True)
        if textured:
            # Dos materiales: Bark (corteza) y Leaves (hojas recortadas). Ejemplo: T_TREE_CITY_Leaves.png.
            slots, mats = [], {}
            for s in obj.material_slots:
                is_leaf = "leaf" in s.material.name.lower() or "leaves" in s.material.name.lower()
                role = "Leaves" if is_leaf else "Bark"
                slots.append(role)
                node = tex_node(s.material)
                if node and role not in mats:
                    mats[role] = save_texture(node, os.path.join(tex_dir, f"T_{cfg['id']}_{role}.png"))
            # Dejar solo dos ranuras (en orden Bark, Leaves).
            roles = ["Bark", "Leaves"]
            remap = [roles.index(r) for r in slots]
            for p in me.polygons:
                p.material_index = remap[p.material_index]
            while len(me.materials) > 2:
                me.materials.pop()
            while len(me.materials) < 2:
                me.materials.append(None)
            entry["textures"] = mats
            export_fbx(os.path.join(folder, f"SM_City_{tid}.fbx"), obj, slot_names=["M_Tree_Bark", "M_Tree_Leaves"])
        elif "leaf" in cfg:
            tree_colors(obj, cfg, hi.z - lo.z)
            export_fbx(os.path.join(folder, f"SM_City_{tid}.fbx"), obj)
        else:
            face_colors(obj, {"paint": []}, hi.z - lo.z)   # con los colores de sus materiales (p. ej. el grupo de árboles)
            export_fbx(os.path.join(folder, f"SM_City_{tid}.fbx"), obj)
        log(f"{tid}: {entry['width_m']} x {entry['depth_m']} x {entry['height_m']} m, {entry['triangles']} triángulos, "
            f"{'con textura' if textured else 'colores de vértice'}")
        if views:
            render_views(views, tid, obj, Vector((hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)))
        out.append(entry)
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    views = argv[argv.index("--views") + 1] if "--views" in argv else None
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    if views:
        os.makedirs(views, exist_ok=True)
    with open(os.path.join(HERE, "city_models.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    src = os.path.join(ROOT, data["source_dir"])
    catalog_path = os.path.join(OUT, "catalog.json")
    catalog = {}
    if os.path.exists(catalog_path) and only:
        catalog = {m["id"]: m for m in json.load(open(catalog_path, encoding="utf-8"))["models"]}
    for cfg in data["models"]:
        if not only or cfg["id"] == only:
            for e in make_model(cfg, src, views):
                catalog[e["id"]] = e
    for cfg in data.get("trees", []):
        if not only or cfg["id"] == only:
            for e in make_tree(cfg, src, views):
                catalog[e["id"]] = e
    os.makedirs(OUT, exist_ok=True)
    with open(catalog_path, "w", encoding="utf-8") as fh:
        json.dump({"_doc": "Lo escribe make_city_models.py (D-065). Tamaño real de cada modelo: width_m = frente (X), depth_m = "
                           "fondo; en Unreal la fachada mira a +Y y el origen está en el piso, en el medio del frente (farol y "
                           "árboles: en el pie). wall_lum = lo clara que es la pared original; light = lámpara del farol (cm).",
                   "models": sorted(catalog.values(), key=lambda m: m["id"])}, fh, ensure_ascii=False, indent=1)
    log(f"LISTO {len(catalog)} modelos -> {catalog_path}")


if __name__ == "__main__":
    main()
