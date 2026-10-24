"""make_field_crops.py — los CULTIVOS NUEVOS del campo (D-067) desde los modelos descargados por el usuario
(Saved/Previews/Fields: corn, wheat, soil, field_full), en el formato de siempre de los cultivos (make_field_props.py, D-050):
un tramo de 4 m a lo largo de X, centrado, apoyado en Z = 0, con colores de vértice y su TARJETA de lejos (D-060).

Cada modelo es una parcela: se gira para que lo largo quede en X, se lleva a su alto real, se repite a lo largo hasta
completar 4 m y se pinta por altura (no traen colores):
  SM_Crop_Maize    maíz (corn): 2,4 m, verde, la panoja más amarilla        (reemplaza al maíz hecho por código)
  SM_Crop_Wheat    trigo (wheat): 1,0 m, dorado con la base verde           (reemplaza al trigo hecho por código)
  SM_Crop_Sprouts  recién sembrado (soil): tierra con brotes verdes
  SM_Crop_Plowed   arado (field_full): surcos de tierra marrón
Y el PASTO DE LA BANQUINA (Saved/Previews/Grounds, D-067), matas centradas en el origen (sin tarjeta):
  SM_Road_GrassLow   pasto corto (grass_low): 0,3 m, simplificado a ~1.200 triángulos (va de a miles)
  SM_Road_GrassTall  pasto alto (grass_tall): 1,1 m
Si un tramo pasa de MAX_TRI_PER_M2 triángulos por m² se simplifica (para costar como los cultivos de antes).
Ejemplo: Tools/Scripts/blender.sh Tools/Blender/make_field_crops.py [--renders <carpeta>]
Salida: SourceArt/Field/SM_Crop_*.fbx (+ _Card.fbx y T_*_Card.png) y "CROPINFO <nombre> ancho_cm" para field_tools.py.
"""
import importlib.util
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "Saved", "Previews", "Fields")
_spec = importlib.util.spec_from_file_location("make_field_props", os.path.join(HERE, "make_field_props.py"))
fp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fp)          # funciones export / make_card / render (sin correr su main)

MAX_TRI_PER_M2 = 1200.0

# nombre, archivo, alto (m), unidad de largo si no se escala por alto (None = escala por alto), colores (lineal):
# (abajo, arriba, punta) y desde qué fracción del alto va la punta.
CROPS = [
    ("SM_Crop_Maize", "corn.obj", 2.4, None, ((0.035, 0.09, 0.02), (0.07, 0.20, 0.04), (0.45, 0.38, 0.10)), 0.85),
    ("SM_Crop_Wheat", "wheat.obj", 1.0, None, ((0.10, 0.16, 0.04), (0.55, 0.42, 0.14), (0.70, 0.55, 0.20)), 0.75),
    ("SM_Crop_Sprouts", "soil.obj", None, 1.0, ((0.20, 0.13, 0.07), (0.27, 0.18, 0.09), (0.14, 0.38, 0.06)), 0.80),
    ("SM_Crop_Plowed", "field_full.obj", None, 0.01, ((0.20, 0.11, 0.045), (0.36, 0.21, 0.09), (0.44, 0.27, 0.12)), 0.85),
]


def log(msg):
    print(f"CROPS {msg}", flush=True)


def load(path):
    """Importa y junta en una malla SOLO lo recién importado (transformaciones aplicadas)."""
    before = set(bpy.context.scene.objects)
    bpy.ops.wm.obj_import(filepath=path)
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objs) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def bounds(me):
    vs = [v.co for v in me.vertices]
    return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
            Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))


def strip(obj, height, unit):
    """Gira (lo largo en X), escala (por alto o por unidad), centra y repite a lo largo hasta 4 m (estirando un poco el
    último ajuste). Devuelve el ancho (m) del tramo."""
    me = obj.data
    lo, hi = bounds(me)
    if hi.y - lo.y > hi.x - lo.x:
        me.transform(Matrix.Rotation(math.radians(90), 4, "Z"))
        lo, hi = bounds(me)
    s = height / (hi.z - lo.z) if height else unit
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))))
    lo, hi = bounds(me)
    length = hi.x - lo.x
    copies = max(1, round(fp.STRIP_M / length))
    if copies > 1:
        base = obj.data.copy()
        bm_obj = [obj]
        for k in range(1, copies):
            o = bpy.data.objects.new(f"{obj.name}_{k}", base.copy())
            o.data.transform(Matrix.Translation(Vector((k * length, 0, 0))))
            bpy.context.scene.collection.objects.link(o)
            bm_obj.append(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in bm_obj:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.join()
        me = obj.data
        lo, hi = bounds(me)
        me.transform(Matrix.Translation(Vector((-(lo.x + hi.x) / 2, 0, 0))))
    lo, hi = bounds(me)
    me.transform(Matrix.Scale(fp.STRIP_M / (hi.x - lo.x), 4, Vector((1, 0, 0))))   # justo 4 m
    me.update()
    lo, hi = bounds(me)
    return hi.y - lo.y, hi.z - lo.z


def simplify(obj, width):
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    limit = MAX_TRI_PER_M2 * fp.STRIP_M * max(width, 0.3)
    if tris > limit:
        mod = obj.modifiers.new("dec", "DECIMATE")
        mod.ratio = limit / tris
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier="dec")
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def paint(obj, colors, tip_from):
    """Colores de vértice por altura: abajo -> arriba, y la punta (desde tip_from del alto) de otro color."""
    me = obj.data
    h = max(v.co.z for v in me.vertices) or 1.0
    attr = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    lo, hi, tip = colors
    # Un solo canal de color, el nuestro (si el modelo traía otro, Unreal tomaba el primero: el pasto alto salía gris).
    for a in [a for a in me.color_attributes if a.name != "Col"]:
        me.color_attributes.remove(a)
    attr = me.color_attributes["Col"]
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = me.color_attributes.active_color_index
    for poly in me.polygons:
        t = min(1.0, max(0.0, poly.center.z / h))
        col = [lo[i] + (hi[i] - lo[i]) * t for i in range(3)] if t < tip_from else list(tip)
        for li in poly.loop_indices:
            attr.data[li].color = (col[0], col[1], col[2], 1.0)
    for m in list(me.materials):
        me.materials.pop()
    me.materials.append(bpy.data.materials.get("M_Field_Foliage") or bpy.data.materials.new("M_Field_Foliage"))


# Pasto de la banquina: nombre, archivo (Saved/Previews/Grounds), alto (m), triángulos como mucho, colores.
ROADSIDE = [
    ("SM_Road_GrassLow", "grass_low.obj", 0.30, 1200, ((0.22, 0.42, 0.06), (0.34, 0.58, 0.09), (0.45, 0.62, 0.14)), 0.85),
    ("SM_Road_GrassTall", "grass_tall.fbx", 1.10, 1200, ((0.20, 0.30, 0.07), (0.40, 0.48, 0.12), (0.62, 0.55, 0.24)), 0.80),
]


def export_up(obj, path):
    """Como make_field_props.export, pero guardando las normales propias (todas hacia arriba)."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.scale = (100.0, 100.0, 100.0)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE",
                             mesh_smooth_type="OFF", colors_type="SRGB", bake_anim=False)
    obj.scale = (0.01, 0.01, 0.01)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def tuft(name, file, height, max_tris, colors, tip):
    """Una mata de pasto: centrada en el origen, apoyada en Z = 0, a su alto real, simplificada y pintada."""
    path = os.path.join(ROOT, "Saved", "Previews", "Grounds", file)
    if file.lower().endswith(".fbx"):
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in before]
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
    else:
        obj = load(path)
    obj.name = name
    me = obj.data
    lo, hi = bounds(me)
    s = height / (hi.z - lo.z)
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))))
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris > max_tris:
        mod = obj.modifiers.new("dec", "DECIMATE")
        mod.ratio = max_tris / tris
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier="dec")
    paint(obj, colors, tip)
    # Normales hacia ARRIBA (como el suelo): las briznas verticales, con sus normales de costado, salían negras.
    me = obj.data
    me.normals_split_custom_set([(0.0, 0.0, 1.0)] * len(me.loops))
    export_up(obj, os.path.join(fp.OUT, name + ".fbx"))
    lo, hi = bounds(obj.data)
    log(f"{name}: {hi.x - lo.x:.2f} x {hi.y - lo.y:.2f} x {hi.z - lo.z:.2f} m, "
        f"{sum(len(p.vertices) - 2 for p in obj.data.polygons)} triángulos")
    return obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    renders = argv[argv.index("--renders") + 1] if "--renders" in argv else None
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    os.makedirs(fp.OUT, exist_ok=True)
    done = []
    for name, file, height, unit, colors, tip in CROPS:
        before = set(bpy.data.objects)
        obj = load(os.path.join(SRC, file))
        obj.name = name
        width, h = strip(obj, height, unit)
        tris = simplify(obj, width)
        paint(obj, colors, tip)
        fp.export(obj, os.path.join(fp.OUT, name + ".fbx"))
        fp.make_card(name, obj)
        log(f"{name}: tramo 4 m x {width:.2f} m, alto {h:.2f} m, {tris} triángulos")
        print(f"CROPINFO {name} {width * 100:.0f}", flush=True)
        if renders:
            done.append(obj)
        else:
            bpy.data.objects.remove(obj, do_unlink=True)
        for o in set(bpy.data.objects) - before - set(done):
            bpy.data.objects.remove(o, do_unlink=True)
    for args in ROADSIDE:
        obj = tuft(*args)
        if renders:
            done.append(obj)
        else:
            bpy.data.objects.remove(obj, do_unlink=True)
    if renders:
        fp.render(renders, done)
    log("LISTO")


if __name__ == "__main__":
    main()
