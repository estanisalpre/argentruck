"""Funciones comunes para generar "mulas" (vehículos de prueba con medidas reales) en Blender.

Las usan make_truck_mule.py (tractor) y make_trailer_mule.py (semirremolque), y cualquier
vehículo futuro. No se ejecuta sola.

Convenciones (ver D-015):
  - Se construye en METROS: X = adelante, +Y = IZQUIERDA (lado del conductor), Z = arriba.
    En Unreal el lado del conductor queda en -Y.
  - Cada pieza va pegada 100 % a UN hueso (grupo de vértices con el nombre del hueso).
  - Todos los huesos apuntan a +Y con giro 0 (llegan a Unreal sin rotación) y la exportación
    se hace en CENTÍMETROS (sin escala en el hueso raíz). Si no, Chaos ubica mal las ruedas,
    el centro de masa y la colisión (D-015).
  - Color exportado = "Base Color" del Principled BSDF (diffuse_color es solo para la vista).
"""
import math
import os
import sys

import bpy
from mathutils import Vector


def parse_args():
    """Lee los argumentos que vienen después de "--". Ejemplo: -- --renders C:\\tmp\\r"""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    renders = None
    if "--renders" in argv:
        renders = argv[argv.index("--renders") + 1]
    return renders


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def make_materials(colors):
    """Crea un material por nombre. Ejemplo: make_materials({"M_Body": (0.1, 0.25, 0.55, 1)})."""
    mats = {}
    for name, color in colors.items():
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = color  # solo vista y renders de control
        mat.use_nodes = True
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            raise RuntimeError(f"{name}: no se encontró el nodo Principled BSDF")
        bsdf.inputs["Base Color"].default_value = color  # el que se EXPORTA al FBX
        mats[name] = mat
    return mats


def finish_part(obj, name, mat, group, bevel=0.0, smooth=False):
    """Aplica escala/rotación, biselado opcional, material y grupo de vértices (hueso)."""
    obj.name = name
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = "ANGLE"
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        except (AttributeError, RuntimeError):
            bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    vg = obj.vertex_groups.new(name=group)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    obj.select_set(False)
    return obj


def box(name, x0, x1, y0, y1, z0, z1, mat, group="root", bevel=0.0):
    """Caja definida por sus límites. Ejemplo: box("Cab", 0.95, 3.25, -1.24, 1.24, 1.25, 3.55, ...)."""
    center = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.active_object
    obj.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    return finish_part(obj, name, mat, group, bevel)


def cylinder(name, center, radius, depth, axis, mat, group="root", bevel=0.0, verts=32):
    """Cilindro con eje en "X", "Y" o "Z". Ejemplo: una rueda tiene eje "Y"."""
    rotation = {"X": (0.0, math.pi / 2, 0.0), "Y": (math.pi / 2, 0.0, 0.0), "Z": (0.0, 0.0, 0.0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=center, rotation=rotation)
    return finish_part(bpy.context.active_object, name, mat, group, bevel, smooth=True)


def wheel(bone, x, y, radius, tire_width, rim_radius, mats, dual, dual_spacing=0.34):
    """Cubierta (bordes redondeados) + llanta + maza, todo en el hueso de la rueda.
    dual=True arma dos cubiertas separadas dual_spacing alrededor de y.
    Usa los materiales "M_Tire", "M_Rim" y "M_Chassis"."""
    offsets = (-dual_spacing / 2, dual_spacing / 2) if dual else (0.0,)
    side = 1.0 if y > 0 else -1.0
    for i, off in enumerate(offsets):
        cy = y + off
        cylinder(f"{bone}_tire{i}", (x, cy, radius), radius, tire_width, "Y", mats["M_Tire"], bone, bevel=0.07, verts=48)
        cylinder(f"{bone}_rim{i}", (x, cy, radius), rim_radius, tire_width + 0.01, "Y", mats["M_Rim"], bone, verts=32)
    # Maza hacia afuera: deja ver el giro de la rueda.
    outer = y + side * ((dual_spacing / 2 if dual else 0.0) + tire_width / 2)
    cylinder(f"{bone}_hub", (x, outer + side * 0.03, radius), 0.12, 0.06, "Y", mats["M_Chassis"], bone, verts=16)


def build_armature(bones):
    """Crea la armadura "Armature" con hueso "root" en el origen y los huesos pedidos.

    bones: lista de (nombre, cabeza (x, y, z), padre). Ejemplo: [("wheel_fl", (1.85, 1.025, 0.52), "root")].
    Todos apuntan a +Y con giro 0 (sin rotación en Unreal).
    """
    bpy.ops.object.armature_add(location=(0.0, 0.0, 0.0))
    arm_obj = bpy.context.active_object
    # Unreal descarta el objeto armadura como hueso extra solo si se llama "Armature".
    arm_obj.name = "Armature"
    arm_obj.data.name = "Armature"
    bpy.ops.object.mode_set(mode="EDIT")
    edit = arm_obj.data.edit_bones
    root = edit[0]
    root.name = "root"
    root.head = (0.0, 0.0, 0.0)
    root.tail = (0.0, 0.5, 0.0)
    root.roll = 0.0
    for name, head, parent in bones:
        b = edit.new(name)
        b.head = head
        b.tail = (head[0], head[1] + 0.3, head[2])
        b.roll = 0.0
        b.parent = edit[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def join_and_skin(arm_obj, mesh_name):
    """Une todas las piezas en una sola malla (origen en el origen del mundo) y la ata al esqueleto."""
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    mesh = bpy.context.active_object
    mesh.name = mesh_name
    mesh.data.name = mesh_name
    # El origen de la malla unida queda donde estaba la primera pieza: se lleva al origen.
    bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    mod = mesh.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mesh.parent = arm_obj
    return mesh


def convert_to_centimeters(arm_obj, mesh):
    """Pasa el modelo a centímetros ANTES de exportar (receta estándar Blender -> Unreal).
    Exportado en metros, el hueso "root" llega con escala 100 y Chaos ubica mal las ruedas."""
    mesh.parent = None  # la armadura está en el origen sin transformar: la malla no se mueve
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (arm_obj, mesh):
        obj.scale = (100.0, 100.0, 100.0)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mesh.parent = arm_obj
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01


def export_fbx(path, arm_obj, mesh):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_NONE",  # la escena ya está en cm (convert_to_centimeters)
        add_leaf_bones=False,
        use_armature_deform_only=True,
        bake_anim=False,
        mesh_smooth_type="FACE",
    )


def render_previews(folder, target, views, person_location, ground_size=40.0):
    """Renders rápidos (Workbench) con piso y una persona de 1,75 m para comparar tamaños.
    views: {"nombre": (x, y, z) de la cámara}; target: punto al que miran (metros)."""
    os.makedirs(folder, exist_ok=True)
    m = bpy.data.materials.new("Ref")
    m.diffuse_color = (0.85, 0.45, 0.10, 1.0)
    bpy.ops.mesh.primitive_plane_add(size=ground_size, location=(0, 0, 0))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("Ground")
    gm.diffuse_color = (0.55, 0.55, 0.50, 1.0)
    ground.data.materials.append(gm)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=1.75,
                                        location=(person_location[0], person_location[1], 0.875))
    bpy.context.active_object.data.materials.append(m)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    cam.data.clip_end = 500.0
    scene.camera = cam
    target = Vector(target)
    for name, pos in views.items():
        pos = Vector(pos)
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(folder, name + ".png")
        bpy.ops.render.render(write_still=True)


def report(mesh, arm_obj):
    """Imprime medidas totales, grupos y posición de cada hueso (para el log)."""
    xs = [v.co.x for v in mesh.data.vertices]
    ys = [v.co.y for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    print(f"MULE: largo {max(xs) - min(xs):.2f} m (x {min(xs):.2f}..{max(xs):.2f}), "
          f"ancho {max(ys) - min(ys):.2f} m, alto {max(zs) - min(zs):.2f} m (z {min(zs):.2f}..{max(zs):.2f})")
    print(f"MULE: vértices {len(xs)}, grupos {[g.name for g in mesh.vertex_groups]}")
    for bone in arm_obj.data.bones:
        h = bone.head_local
        print(f"MULE: hueso {bone.name} en x={h.x:.3f} y={h.y:.3f} z={h.z:.3f}")
