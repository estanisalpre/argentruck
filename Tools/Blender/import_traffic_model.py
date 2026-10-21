"""import_traffic_model.py — prepara un vehículo DESCARGADO (STL, OBJ, FBX) para el tránsito (Fase 8, D-062).

Lee los datos del modelo en Tools/Blender/traffic_models.json y:
  1. Importa el archivo y lo separa en sus piezas sueltas (los logos y letras suelen venir sueltos).
  2. BORRA lo de la marca (regla 7): la parrilla, las letras y el logo del centro de las ruedas; las piezas
     con texto grabado (barreros) se cambian por una lisa.
  3. Pone una parrilla genérica (panel negro con barras horizontales) donde estaba la de la marca.
  4. Separa las RUEDAS (para que giren) y pinta cada pieza según su clase: pintura (gris; en el juego el
     color lo elige cada vehículo), plásticos negros, vidrios, faros, ópticas traseras, cubiertas y llantas.
  5. Lo gira y lo pone en metros: adelante = +X (en Unreal, adelante), el piso en Z = 0, centrado.
  6. Exporta a SourceArt/Traffic/<Id>/: SM_TV_<Id>.fbx (carrocería), SM_TV_<Id>_Wheel.fbx (una rueda
     izquierda, con el centro en el origen), SM_TV_<Id>.mesh.json (colisión, ruedas, tamaño) y renders.
Las ruedas derechas, en Unreal, son la misma malla espejada.
Ejemplo: Tools/Scripts/blender.sh Tools/Blender/import_traffic_model.py PICKUP_01 [--renders <carpeta>]
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CLASSES = ["paint", "trim", "glass", "light_front", "light_rear", "rubber", "metal", "grille", "slat"]
# Ranura de material en Unreal de cada clase (setup_traffic_models.py les pone M_TV_<Ranura>).
SLOT_OF = {"paint": "Paint", "trim": "Trim", "glass": "Glass", "light_front": "Lights", "light_rear": "Lights",
           "rubber": "Trim", "metal": "Metal", "grille": "Trim", "slat": "Metal"}


def log(msg):
    print(f"TRAFFICMODEL {msg}", flush=True)


def hex_rgb(h):
    """'#8A8D91' -> (r, g, b) lineales 0..1 (Blender guarda los colores de vértice en lineal)."""
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def bbox(obj):
    vs = [v.co for v in obj.data.vertices]
    return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
            Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))


def inside(a, b, box):
    lo, hi = Vector(box[0]), Vector(box[1])
    return all(a[i] >= lo[i] and b[i] <= hi[i] for i in range(3))


def import_source(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        raise SystemExit(f"formato no soportado: {ext} (usar STL, OBJ o FBX)")
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def box_mesh(name, lo, hi):
    """Caja (coordenadas del original) como objeto nuevo."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_grille(cfg):
    """Parrilla genérica: un panel oscuro hundido y N barras horizontales, sin emblema."""
    g = cfg["grille"]
    x0, x1 = g["x"]
    z0, z1 = g["z"]
    y0 = g["y_front"]
    parts = [("grille", box_mesh("grille_panel", (x0, y0 + g["depth"] * 0.6, z0), (x1, y0 + g["depth"], z1)))]
    n = g["slats"]
    step = (z1 - z0) / (n + 1)
    for k in range(n):
        zc = z0 + step * (k + 1)
        parts.append(("slat", box_mesh(f"grille_slat_{k}", (x0 + 0.6, y0, zc - step * 0.18), (x1 - 0.6, y0 + g["depth"] * 0.6, zc + step * 0.18))))
    return parts


def classify(cfg, parts):
    """Borra lo de la marca y devuelve [(clase, objeto)] y las ruedas {(eje, lado): [(clase, objeto)]}."""
    w = cfg["wheels"]
    logo = cfg["wheel_logo"]
    out, wheels, deleted = [], {}, {}
    for o in parts:
        a, b = bbox(o)
        size = b - a
        c = (a + b) / 2
        nf = len(o.data.polygons)
        # 1. Lo de la marca (y lo que se reemplaza por una pieza lisa).
        rule = next((r for r in cfg["delete"] + cfg.get("replace", []) if inside(a, b, r["box"]) and max(size) <= r.get("max_size", 1e9)), None)
        if rule is None:
            for cy in w["centers_y"]:
                if math.hypot(c.y - cy, c.z - w["center_z"]) < logo["radius"] and max(size) < logo["max_size"] and nf >= logo["min_faces"]:
                    rule = {"why": "logo del centro de las ruedas"}
        if rule:
            deleted[rule["why"]] = deleted.get(rule["why"], 0) + 1
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        # 2. Ruedas: lo que está alrededor del centro de cada rueda, del lado de afuera.
        wheel = None
        for axle, cy in enumerate(w["centers_y"]):
            if math.hypot(c.y - cy, c.z - w["center_z"]) < w["radius"] and max(size[1], size[2]) <= 2 * w["radius"] + 1:
                if b.x <= w["inner_x"][0] or a.x >= w["inner_x"][1]:
                    wheel = (axle, 0 if c.x < (w["inner_x"][0] + w["inner_x"][1]) / 2 else 1)
        if wheel is not None:
            cls = "rubber" if max(size[1], size[2]) >= w["tire_min_size"] else "metal"
            wheels.setdefault(wheel, []).append((cls, o))
            continue
        # 3. Clase por reglas (la primera que coincide); si no, pintura.
        cls = "paint"
        for r in cfg["classes"]:
            if "below_z" in r:
                ok = b.z <= r["below_z"]
            else:
                ok = inside(a, b, r["box"]) and max(size) <= r.get("max_size", 1e9) and nf >= r.get("min_faces", 0) \
                    and nf <= r.get("max_faces", 10 ** 9) and size.y >= r.get("min_dy", 0)
            if ok:
                cls = r["class"]
                break
        out.append((cls, o))
    for why, n in deleted.items():
        log(f"borrado: {why} ({n} piezas)")
    return out, wheels


def make_materials(colors):
    mats = {}
    for slot in sorted(set(SLOT_OF.values())):
        m = bpy.data.materials.new(slot)
        m.use_nodes = True
        mats[slot] = m
    return mats


def paint(objs_by_class, colors, mats, name):
    """Une las piezas en un objeto: ranura de material por clase y color de vértice por clase."""
    joined = []
    for cls, o in objs_by_class:
        me = o.data
        if not me.color_attributes:
            me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        attr = me.color_attributes[0]
        rgb = hex_rgb(colors[cls])
        for i in range(len(attr.data)):
            attr.data[i].color = (*rgb, 1.0)
        me.materials.clear()
        me.materials.append(mats[SLOT_OF[cls]])
        joined.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in joined:
        o.select_set(True)
    bpy.context.view_layer.objects.active = joined[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    # Suavizado por ángulo: los STL vienen sin normales suaves y se veía facetado (triángulos a la vista).
    # Hasta 35° entre caras = superficie curva; más = arista (los bordes de puertas siguen marcados).
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0))
    return obj


def to_game(obj, m):
    """Aplica la matriz (escala a metros, giro, origen) a la malla."""
    obj.data.transform(m)
    obj.data.update()


def export_fbx(path, obj):
    """FBX en centímetros (unidad 0,01 y escala aplicada), en triángulos y con las normales (suaves)."""
    scene = bpy.context.scene
    old = scene.unit_settings.scale_length
    data = obj.data.copy()
    data.transform(Matrix.Scale(100.0, 4))
    tmp = bpy.data.objects.new(obj.name, data)
    obj.name = obj.name + "__orig"
    scene.collection.objects.link(tmp)
    try:
        scene.unit_settings.scale_length = 0.01
        bpy.ops.object.select_all(action="DESELECT")
        tmp.select_set(True)
        bpy.context.view_layer.objects.active = tmp
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE",
                                 mesh_smooth_type="OFF", colors_type="SRGB", bake_anim=False, use_triangles=True)
    finally:
        scene.unit_settings.scale_length = old
        bpy.data.objects.remove(tmp, do_unlink=True)
        obj.name = obj.name.replace("__orig", "")


def render(folder, obj_list, size):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "VERTEX"
    scene.display.shading.light = "STUDIO"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 800
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    L = max(size)
    center = Vector((0.0, 0.0, size.z * 0.45))
    views = {"frente_3_4": (Vector((1.0, -0.8, 0.35)), 1.5, 40), "atras_3_4": (Vector((-1.0, 0.8, 0.4)), 1.5, 40),
             "costado": (Vector((0.0, -1.0, 0.12)), 1.45, 40), "parrilla": (Vector((1.0, 0.0, 0.05)), 0.55, 40),
             "compuerta": (Vector((-1.0, 0.0, 0.15)), 0.6, 40)}
    os.makedirs(folder, exist_ok=True)
    for name, (d, dist, lens) in views.items():
        target = center if name not in ("parrilla", "compuerta") else Vector(((1 if name == "parrilla" else -1) * size.x * 0.45, 0, size.z * 0.5))
        cam.location = target + d.normalized() * L * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = lens
        scene.render.filepath = os.path.join(folder, name + ".png")
        bpy.ops.render.render(write_still=True)
    log(f"renders en {folder}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    model_id = argv[0]
    renders = argv[argv.index("--renders") + 1] if "--renders" in argv else None
    cfg = json.load(open(os.path.join(HERE, "traffic_models.json"), encoding="utf-8"))["models"][model_id]
    out_dir = os.path.join(ROOT, "SourceArt", "Traffic", model_id)
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    parts = import_source(os.path.join(ROOT, cfg["source"]))
    log(f"{len(parts)} piezas sueltas")
    body_parts, wheels = classify(cfg, parts)
    body_parts += build_grille(cfg)
    for k, r in enumerate(cfg.get("replace", [])):
        body_parts.append((r["class"], box_mesh(f"replace_{k}", r["with"][0], r["with"][1])))
    log(f"ruedas encontradas: {sorted(wheels)} ({sum(len(v) for v in wheels.values())} piezas)")
    if len(wheels) != 4:
        raise SystemExit(f"se esperaban 4 ruedas y hay {len(wheels)}: revisar 'wheels' en traffic_models.json")
    counts = {}
    for cls, _ in body_parts:
        counts[cls] = counts.get(cls, 0) + 1
    log("clases: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))

    mats = make_materials(cfg["colors"])
    body = paint(body_parts, cfg["colors"], mats, f"SM_TV_{model_id}")
    wheel_objs = {k: paint(v, cfg["colors"], mats, f"wheel_{k[0]}_{k[1]}") for k, v in wheels.items()}

    # A metros y a los ejes del juego: adelante = +X, piso en Z = 0, centrado en X e Y.
    unit = cfg["unit_m"]
    rot = {"-Y": Matrix.Rotation(math.radians(90), 4, "Z"), "+Y": Matrix.Rotation(math.radians(-90), 4, "Z"),
           "+X": Matrix.Identity(4), "-X": Matrix.Rotation(math.radians(180), 4, "Z")}[cfg["front"]]
    m = rot @ Matrix.Scale(unit, 4)
    every = [body, *wheel_objs.values()]
    for o in every:
        to_game(o, m)
    lo = Vector((min(bbox(o)[0][i] for o in every) for i in range(3)))
    hi = Vector((max(bbox(o)[1][i] for o in every) for i in range(3)))
    shift = Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    for o in every:
        to_game(o, shift)
    size = hi - lo
    log(f"tamaño {size.x:.2f} x {size.y:.2f} x {size.z:.2f} m")

    # Ruedas: centro de cada una; se exporta la delantera IZQUIERDA (+Y en Blender = izquierda en Unreal)
    # con el centro en el origen. Unreal: X adelante, Y a la DERECHA (la Y de Blender se invierte).
    centers = {}
    for k, o in wheel_objs.items():
        a, b = bbox(o)
        centers[k] = (a + b) / 2
    front_left = max(wheel_objs, key=lambda k: (centers[k].x, centers[k].y))
    wl = wheel_objs[front_left]
    to_game(wl, Matrix.Translation(-centers[front_left]))
    a, b = bbox(wl)
    radius = max(b.y - a.y, b.z - a.z, b.x - a.x) / 2
    for k, o in wheel_objs.items():
        if o is not wl:
            bpy.data.objects.remove(o, do_unlink=True)

    export_fbx(os.path.join(out_dir, f"SM_TV_{model_id}.fbx"), body)
    wl.name = f"SM_TV_{model_id}_Wheel"
    export_fbx(os.path.join(out_dir, f"SM_TV_{model_id}_Wheel.fbx"), wl)

    def u(p):   # Blender (m) -> Unreal (cm): la Y se invierte
        return [round(p.x * 100, 2), round(-p.y * 100, 2), round(p.z * 100, 2)]
    clearance = min(c.z for c in centers.values()) * 0.6
    info = {
        "model": model_id, "kind": cfg["kind"], "size_m": [round(size.x, 3), round(size.y, 3), round(size.z, 3)],
        # Colisión: una caja de la carrocería, sin la parte de abajo (las ruedas no chocan aparte).
        "boxes": [{"center": [0.0, 0.0, round((clearance + size.z) / 2 * 100, 2)],
                   "size": [round(size.x * 100 * 0.98, 2), round(size.y * 100 * 0.92, 2), round((size.z - clearance) * 100, 2)],
                   "yaw": 0.0, "pitch": 0.0}],
        "sockets": [],
        "wheels": [u(c) for k, c in sorted(centers.items())],
        "wheel_radius_cm": round(radius * 100, 2),
        "triangles": sum(len(p.vertices) - 2 for p in body.data.polygons),
    }
    with open(os.path.join(out_dir, f"SM_TV_{model_id}.mesh.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=1)
    log(f"ruedas (cm, Unreal): {info['wheels']}, radio {info['wheel_radius_cm']} cm; {info['triangles']} triángulos")

    if renders:
        # Para las fotos: las 4 ruedas de nuevo (copias de la izquierda; las derechas espejadas).
        for k, c in centers.items():
            if k == front_left:
                continue
            t = bpy.data.objects.new(f"r{k}", wl.data)
            t.location = c
            if c.y < 0:
                t.scale = (1, -1, 1)
            bpy.context.scene.collection.objects.link(t)
        wl.location = centers[front_left]
        render(renders, every, size)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, f"{model_id}.blend"))
    log("listo")


if __name__ == "__main__":
    main()
