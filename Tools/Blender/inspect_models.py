"""inspect_models.py — revisa modelos DESCARGADOS (OBJ, FBX, STL) antes de usarlos en el juego.

Para cada archivo de una carpeta (con subcarpetas) abre una escena vacía, lo importa y anota en un JSON:
tamaño (en metros, tal como llega), cantidad de objetos y triángulos, materiales (color base y texturas, y si la
textura existe en el disco) y la escala/rotación con la que vino. Además saca una foto de 3/4 de cada uno.
Sirve para decidir cómo tratar cada modelo (escala, frente, colores) sin abrir Blender a mano.
Ejemplo: Tools/Scripts/blender.sh Tools/Blender/inspect_models.py <carpeta> <salida>
  -> <salida>/inspect.json y <salida>/<nombre>.png
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

EXTS = (".obj", ".fbx", ".stl")


def log(msg):
    print(f"INSPECT {msg}", flush=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.wm.stl_import(filepath=path)


def material_info(mat):
    """Color base y texturas de un material. Ejemplo: {"name": "Wall", "color": [0.8, 0.7, 0.6], "textures": [...]}"""
    info = {"name": mat.name, "color": None, "textures": []}
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                info["color"] = [round(c, 3) for c in node.inputs["Base Color"].default_value[:3]]
            elif node.type == "TEX_IMAGE" and node.image:
                p = bpy.path.abspath(node.image.filepath)
                info["textures"].append({"file": node.image.filepath, "exists": os.path.exists(p) or node.image.packed_file is not None})
    else:
        info["color"] = [round(c, 3) for c in mat.diffuse_color[:3]]
    return info


def bounds(objs):
    lo = Vector((1e18, 1e18, 1e18))
    hi = -lo
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def render(path, lo, hi):
    """Foto de 3/4 desde -Y (en Blender, el frente que exportan casi todos) con luz de estudio."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    center = (lo + hi) * 0.5
    size = max((hi - lo).length, 0.01)
    cam.location = center + Vector((0.8, -1.0, 0.55)).normalized() * size * 1.25
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 40
    cam_data.clip_end = size * 10
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    folder, out = argv[0], argv[1]
    os.makedirs(out, exist_ok=True)
    report = []
    for dirpath, _, files in os.walk(folder):
        for f in sorted(files):
            if not f.lower().endswith(EXTS) or "_work" in dirpath:
                continue
            path = os.path.join(dirpath, f)
            rel = os.path.relpath(path, folder).replace("\\", "/")
            reset()
            try:
                import_file(path)
            except Exception as e:  # noqa: BLE001
                report.append({"file": rel, "error": str(e)})
                log(f"{rel}: ERROR {e}")
                continue
            meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
            if not meshes:
                report.append({"file": rel, "error": "sin mallas"})
                continue
            lo, hi = bounds(meshes)
            tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
            mats = {}
            for o in meshes:
                for s in o.material_slots:
                    if s.material and s.material.name not in mats:
                        mats[s.material.name] = material_info(s.material)
            roots = [o for o in bpy.context.scene.objects if o.parent is None]
            entry = {
                "file": rel,
                "objects": len(meshes),
                "triangles": tris,
                "size_m": [round(v, 3) for v in (hi - lo)],
                "min": [round(v, 3) for v in lo],
                "max": [round(v, 3) for v in hi],
                "root_scale": [round(v, 4) for v in roots[0].scale] if roots else None,
                "root_rot_deg": [round(math.degrees(v), 1) for v in roots[0].rotation_euler] if roots else None,
                "vertex_colors": any(o.data.color_attributes for o in meshes),
                "uvs": all(o.data.uv_layers for o in meshes),
                "materials": list(mats.values()),
                "mesh_names": sorted({o.name for o in meshes})[:40],
            }
            report.append(entry)
            name = os.path.splitext(rel)[0].replace("/", "__")
            render(os.path.join(out, name + ".png"), lo, hi)
            log(f"{rel}: {entry['size_m']} m, {tris} tri, {len(mats)} materiales")
    with open(os.path.join(out, "inspect.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    log(f"LISTO {len(report)} modelos -> {out}")


main()
