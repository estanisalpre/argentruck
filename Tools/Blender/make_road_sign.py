"""make_road_sign.py
CARTEL DE DESTINOS de ruta (D-069), como el de la foto del usuario (Saved/Previews/screenshots/city_signs.png): chapa
verde con borde blanco y esquinas redondeadas, dorso galvanizado con dos refuerzos, sobre dos postes cuadrados
galvanizados. El texto (ciudad y km) y las flechas NO van en el modelo: los pone ARoadSign en Unreal (cambian en
cada cartel).

Salida en SourceArt/Signs/RoadSign/:
  SM_RoadSign_1..4.fbx  la chapa con postes para 1, 2, 3 y 4 renglones (misma ancho; crece hacia arriba)
  SM_RoadSignArrow.fbx  flecha blanca (apunta a la derecha del que lee)
  RoadSign_points.json  medidas para Unreal (cm, ejes de Unreal) + cajas de colisión de cada modelo

Ejes: el cartel MIRA a +X (el que maneja lo lee desde +X); para el que lo lee, su derecha es +Y en Blender y -Y en
Unreal (el FBX invierte Y; el modelo es simétrico salvo la flecha), Z arriba; el origen es el piso, en el medio de los dos postes. Medidas tomadas de la foto (proporción de la
chapa 1,7 : 1 con 3 renglones), no de un plano de Vialidad.

Ejecutar con: Tools/Scripts/blender.sh Tools/Blender/make_road_sign.py [--renders <carpeta>]
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mule_common import parse_args  # noqa: E402

# Medidas (metros)
PANEL_W = 2.60
ROW_H = 0.42                # alto de cada renglón
PAD = 0.14                  # margen arriba y abajo
PANEL_BOTTOM = 1.20         # borde de abajo de la chapa sobre el piso
PANEL_T = 0.025             # espesor (chapa + marco)
CORNER_R = 0.08             # radio de las esquinas
BORDER_IN = 0.035           # el borde blanco empieza a 3,5 cm del canto
BORDER_W = 0.03             # ancho del borde blanco
POST_Y = 0.65               # postes a ±0,65 m del centro
POST_W = 0.08               # tubo cuadrado de 8 cm
POST_BURY = 0.30            # enterrado
POST_X = -PANEL_T - POST_W / 2 - 0.01   # detrás de la chapa
ARROW_LEN, ARROW_H = 0.30, 0.22
MAX_ROWS = 4

COLORS = {"M_SignGreen": (0.004, 0.16, 0.08, 1.0),      # verde vial (lineal)
          "M_SignWhite": (0.85, 0.85, 0.85, 1.0),
          "M_SignMetal": (0.45, 0.46, 0.47, 1.0)}        # galvanizado


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def materials():
    out = {}
    for name, c in COLORS.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color = c
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = c
        out[name] = m
    return out


def rounded_rect(w, h, r, segs=8):
    """Contorno (y, z) de un rectángulo de w x h con esquinas de radio r, centrado. Antihorario visto desde +X."""
    pts = []
    corners = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for cy, cz, a0 in corners:
        for k in range(segs + 1):
            a = math.radians(a0 + 90 * k / segs)
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def plate(name, outline, x0, x1, zc, mat, holes=None):
    """Placa plana entre x0 (atrás) y x1 (adelante) con ese contorno (y, z relativo a zc). holes = contorno interior."""
    bm = bmesh.new()

    def ring(x, pts):
        return [bm.verts.new((x, y, zc + z)) for y, z in pts]

    if holes is None:
        front = ring(x1, outline)
        back = ring(x0, outline)
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([back[i], back[j], front[j], front[i]])
    else:
        # Aro (borde): contorno de afuera y de adentro con la misma cantidad de puntos.
        of, ob, inf, inb = ring(x1, outline), ring(x0, outline), ring(x1, holes), ring(x0, holes)
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([of[i], of[j], inf[j], inf[i]])      # cara de adelante
            bm.faces.new([ob[j], ob[i], inb[i], inb[j]])      # cara de atrás
            bm.faces.new([ob[i], ob[j], of[j], of[i]])        # canto de afuera
            bm.faces.new([inb[j], inb[i], inf[i], inf[j]])    # canto de adentro
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    return obj


def cube(name, x0, x1, y0, y1, z0, z1, mat):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=((x1 - x0), (y1 - y0), (z1 - z0)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(mat)
    return obj


def panel_height(rows):
    return rows * ROW_H + 2 * PAD


def build_sign(rows, m):
    """Chapa de `rows` renglones con borde, refuerzos y postes. Devuelve (objeto unido, cajas de colisión)."""
    h = panel_height(rows)
    zc = PANEL_BOTTOM + h / 2
    parts = []
    outline = rounded_rect(PANEL_W, h, CORNER_R)
    # Cara verde adelante (fina) y dorso galvanizado (el resto del espesor).
    parts.append(plate("Face", outline, -0.002, 0.0, zc, m["M_SignGreen"]))
    parts.append(plate("Back", outline, -PANEL_T, -0.002, zc, m["M_SignMetal"]))
    # Borde blanco, 1 mm adelante de la cara.
    outer = rounded_rect(PANEL_W - 2 * BORDER_IN, h - 2 * BORDER_IN, CORNER_R - BORDER_IN)
    inner = rounded_rect(PANEL_W - 2 * (BORDER_IN + BORDER_W), h - 2 * (BORDER_IN + BORDER_W),
                         max(0.01, CORNER_R - BORDER_IN - BORDER_W))
    parts.append(plate("Border", outer, 0.0, 0.001, zc, m["M_SignWhite"], holes=inner))
    # Dos refuerzos horizontales atrás (perfiles), a un cuarto del alto desde arriba y desde abajo.
    for k, z in enumerate((PANEL_BOTTOM + h * 0.22, PANEL_BOTTOM + h * 0.78)):
        parts.append(cube(f"Rail{k}", -PANEL_T - 0.03, -PANEL_T, -PANEL_W / 2 + 0.10, PANEL_W / 2 - 0.10, z - 0.03, z + 0.03,
                          m["M_SignMetal"]))
    # Postes: de bajo tierra hasta 5 cm debajo del borde de arriba; con tapa.
    top = PANEL_BOTTOM + h - 0.05
    for s in (1, -1):
        y = s * POST_Y
        parts.append(cube(f"Post{s}", POST_X - POST_W / 2, POST_X + POST_W / 2, y - POST_W / 2, y + POST_W / 2, -POST_BURY, top,
                          m["M_SignMetal"]))
        # Abrazaderas que toman la chapa al poste (sobre los refuerzos).
        for z in (PANEL_BOTTOM + h * 0.22, PANEL_BOTTOM + h * 0.78):
            parts.append(cube(f"Clamp{s}{z:.2f}", POST_X - POST_W / 2 - 0.01, -PANEL_T - 0.03, y - POST_W / 2 - 0.015,
                              y + POST_W / 2 + 0.015, z - 0.045, z + 0.045, m["M_SignMetal"]))
    obj = join(parts, f"SM_RoadSign_{rows}")
    boxes = [box_json((-PANEL_T / 2 - 0.015, 0.0, zc), (PANEL_T + 0.03, PANEL_W, h))]
    for s in (1, -1):
        boxes.append(box_json((POST_X, s * POST_Y, (top + 0.0) / 2), (POST_W, POST_W, top)))
    return obj, boxes


def build_arrow(m):
    """Flecha blanca en el plano del cartel (Y, Z), apuntando a la DERECHA del que lee: +Y de Blender (en Unreal,
    -Y: mirando el cartel desde +X, la derecha es -Y). Centrada en el origen; 4 mm de espesor hacia +X."""
    L, H = ARROW_LEN, ARROW_H
    head = L * 0.45
    shaft = H * 0.32
    # Contorno en (y, z) de Blender, punta hacia +Y (la derecha del que lee), antihorario visto desde +X.
    pts = [(L / 2, 0.0), (L / 2 - head, H / 2), (L / 2 - head, shaft / 2), (-L / 2, shaft / 2),
           (-L / 2, -shaft / 2), (L / 2 - head, -shaft / 2), (L / 2 - head, -H / 2)]
    bm = bmesh.new()
    front = [bm.verts.new((0.004, y, z)) for y, z in pts]
    back = [bm.verts.new((0.0, y, z)) for y, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new([back[i], back[j], front[j], front[i]])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("SM_RoadSignArrow")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("SM_RoadSignArrow", me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(m["M_SignWhite"])
    return obj


def join(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name
    return obj


def box_json(center, size):
    """Caja de colisión en cm y ejes de Unreal (y invertida)."""
    return {"center": [round(center[0] * 100, 1), round(-center[1] * 100, 1), round(center[2] * 100, 1)],
            "size": [round(s * 100, 1) for s in size], "yaw": 0.0, "pitch": 0.0}


def export(obj, path):
    """FBX en centímetros (unidad 0,01 y escala aplicada), en triángulos (como los modelos de la ciudad)."""
    scene = bpy.context.scene
    obj.data.transform(Matrix.Scale(100.0, 4))
    old = scene.unit_settings.scale_length
    try:
        scene.unit_settings.scale_length = 0.01
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_NONE",
                                 mesh_smooth_type="FACE", bake_anim=False, use_triangles=True)
    finally:
        scene.unit_settings.scale_length = old
        obj.data.transform(Matrix.Scale(0.01, 4))


def render(folder, rows, m):
    """Foto de control: el cartel de 3 renglones con renglones de texto simulados (cajas blancas) para ver proporciones."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x, scene.render.resolution_y = 1000, 1000
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, pos in {"frente": (6.0, 0.0, 1.9), "tres_cuartos": (4.5, 3.5, 2.2), "atras": (-4.5, -3.0, 2.0)}.items():
        cam.location = pos
        cam.rotation_euler = (Vector((0, 0, 1.6)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(folder, f"RoadSign_{rows}_{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    renders = parse_args()
    folder = os.path.join(os.getcwd(), "SourceArt", "Signs", "RoadSign")
    os.makedirs(folder, exist_ok=True)
    collisions = {}
    for rows in range(1, MAX_ROWS + 1):
        clear()
        m = materials()
        obj, boxes = build_sign(rows, m)
        collisions[f"SM_RoadSign_{rows}"] = boxes
        if renders and rows == 3:
            for i in range(3):   # renglones simulados: nombre a la izquierda y número a la derecha
                z = PANEL_BOTTOM + panel_height(3) - PAD - ROW_H / 2 - i * ROW_H
                cube(f"t{i}", 0.0, 0.004, -0.10, 0.82, z - 0.10, z + 0.10, m["M_SignWhite"])
                cube(f"k{i}", 0.0, 0.004, -0.80, -0.62, z - 0.10, z + 0.10, m["M_SignWhite"])
            render(renders, rows, m)
            for o in list(bpy.data.objects):
                if o.name.startswith(("t", "k", "cam")) and o != obj:
                    bpy.data.objects.remove(o, do_unlink=True)
        export(obj, os.path.join(folder, f"SM_RoadSign_{rows}.fbx"))
        print(f"ROADSIGN: SM_RoadSign_{rows}: chapa {PANEL_W:.2f} x {panel_height(rows):.2f} m, {len(obj.data.polygons)} caras")
    clear()
    arrow = build_arrow(materials())
    export(arrow, os.path.join(folder, "SM_RoadSignArrow.fbx"))
    for rows in range(1, MAX_ROWS + 1):
        with open(os.path.join(folder, f"SM_RoadSign_{rows}.mesh.json"), "w", encoding="utf-8") as fh:
            json.dump({"boxes": collisions[f"SM_RoadSign_{rows}"], "sockets": []}, fh, indent=1)
    # Medidas para ARoadSign (cm; valores positivos = a la DERECHA del que lee; el C++ los pasa a -Y de Unreal). Flechas a 15 cm del borde blanco; nombre después de la
    # flecha; número antes de la flecha de la derecha.
    half = PANEL_W / 2 * 100
    inner = half - (BORDER_IN + BORDER_W) * 100
    points = {
        "_comentario": "Generado por Tools/Blender/make_road_sign.py. cm; en las y, positivo = a la derecha del que lee el cartel (en Unreal es -Y: ARoadSign lo invierte).",
        "panel_width_cm": round(PANEL_W * 100, 1), "panel_bottom_z": round(PANEL_BOTTOM * 100, 1),
        "row_spacing": round(ROW_H * 100, 1), "panel_padding": round(PAD * 100, 1), "face_x": 0.1,
        "arrow_left_y": round(-inner + 6 + ARROW_LEN * 50, 1), "arrow_right_y": round(inner - 6 - ARROW_LEN * 50, 1),
        "name_left_y": round(-inner + 6 + ARROW_LEN * 100 + 9, 1), "name_left_no_arrow_y": round(-inner + 10, 1),
        "km_right_y": round(inner - 6 - ARROW_LEN * 100 - 9, 1), "km_right_no_arrow_y": round(inner - 10, 1),
        "letter_height": 20.0, "max_rows": MAX_ROWS,
    }
    with open(os.path.join(folder, "RoadSign_points.json"), "w", encoding="utf-8") as fh:
        json.dump(points, fh, ensure_ascii=False, indent=2)
    print("ROADSIGN_DONE")


if __name__ == "__main__":
    main()
