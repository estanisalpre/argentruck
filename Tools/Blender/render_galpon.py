"""render_galpon.py
FOTOS (render con luz de sol, EEVEE) de la sede del jugador (D-070) tal como queda en Unreal (setup_galpon.py): galpón
gris metálico de chapa acanalada, playón de tierra con granza y manchas de aceite, alambrado en todo el borde con la
entrada hacia la ruta, pasto y matas afuera, cubiertas apiladas a los costados de la entrada, el 1114 destrozado y el
acoplado rojo sobre tambores.
Usa las mallas ya exportadas por make_galpon.py (SourceArt/Places/Galpon/*.fbx) y las mismas posiciones que
setup_galpon.py (pasadas a Blender: y invertida). Solo para mirar: no exporta nada.

Ejecutar con: Tools/Scripts/blender.sh Tools/Blender/render_galpon.py <carpeta de salida>
  -> <carpeta>/Galpon_render_*.png
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = os.getcwd()
SRC = os.path.join(ROOT, "SourceArt", "Places", "Galpon")
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(ROOT, "Saved", "Screenshots", "Galpon")

# Igual que setup_galpon.py (metros de Unreal) y su paso a Blender (centro del galpón en el origen, y invertida).
G = (-1050.0, -85.0)
YARD = (-1085.0, -1015.0, -105.0, -40.0)
GATE = (-1057.0, -1043.0)
OPEN_X = (G[0] - 11.0, G[0] + 11.0)
FRONT_Y = G[1] + 12.0


def b(x, y):
    """Unreal (m) -> Blender. Ejemplo: b(-1050, -85) = (0, 0)."""
    return (x - G[0], -(y - G[1]))


rng = random.Random(1970)


# --- Materiales con nodos (para EEVEE) -------------------------------------------------------------------------------
def principled(name, color, metal=0.0, rough=0.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return m, bsdf


def noisy(name, c1, c2, scale, rough=0.8, metal=0.0, bump=0.0, wave=0.0):
    """Mezcla de dos colores con ruido (y opcional: ondas de chapa con la UV, u = ancho de las ondas)."""
    m, bsdf = principled(name, c1, metal, rough)
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1.0)
    ramp.color_ramp.elements[1].color = (*c2, 1.0)
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[1].position = 0.62
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if wave > 0:   # ondas de la chapa: bandas a lo largo de la u (1 = 1 m)
        uv = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 2 * math.pi / wave
        sin = nt.nodes.new("ShaderNodeMath")
        sin.operation = "SINE"
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.6
        bmp.inputs["Distance"].default_value = 0.01
        nt.links.new(uv.outputs["UV"], sep.inputs[0])
        nt.links.new(sep.outputs["X"], mul.inputs[0])
        nt.links.new(mul.outputs[0], sin.inputs[0])
        nt.links.new(sin.outputs[0], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    elif bump > 0:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        nt.links.new(tex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_materials():
    return {
        "M_GalponSheet": noisy("Sheet", (0.30, 0.31, 0.32), (0.22, 0.21, 0.20), 3.0, rough=0.5, metal=0.7, wave=0.076),
        "M_GalponSteel": noisy("Steel", (0.10, 0.10, 0.11), (0.16, 0.08, 0.04), 6.0, rough=0.55, metal=0.7),
        "M_GalponConcrete": noisy("Concrete", (0.16, 0.155, 0.145), (0.10, 0.095, 0.09), 1.5, rough=0.9, bump=0.15),
        "M_OfficeRed": noisy("OfficeRed", (0.22, 0.025, 0.02), (0.14, 0.03, 0.02), 4.0, rough=0.6),
        "M_OfficeWhite": principled("OfficeWhite", (0.65, 0.65, 0.62), 0.0, 0.6)[0],
        "M_GalponGlass": principled("Glass", (0.02, 0.025, 0.03), 0.0, 0.12)[0],
        "M_WreckPaint": noisy("WreckPaint", (0.30, 0.06, 0.04), (0.20, 0.08, 0.03), 5.0, rough=0.7),
        "M_WreckBox": noisy("WreckBox", (0.40, 0.34, 0.22), (0.18, 0.09, 0.04), 5.0, rough=0.75),
        "M_WreckMetal": noisy("WreckMetal", (0.12, 0.08, 0.06), (0.24, 0.10, 0.03), 6.0, rough=0.8, metal=0.3),
        "M_WreckInterior": principled("WreckInterior", (0.06, 0.055, 0.05), 0.0, 0.9)[0],
        "M_TireOld": noisy("TireOld", (0.025, 0.025, 0.025), (0.12, 0.10, 0.08), 8.0, rough=0.9),
        "AcopladoRed": noisy("AcopladoRed", (0.36, 0.035, 0.025), (0.20, 0.08, 0.03), 4.0, rough=0.6),
        "BarrelBlue": noisy("BarrelBlue", (0.03, 0.10, 0.30), (0.22, 0.09, 0.03), 7.0, rough=0.6, metal=0.4),
        "BarrelRed": noisy("BarrelRed", (0.30, 0.03, 0.02), (0.22, 0.09, 0.03), 7.0, rough=0.6, metal=0.4),
        "Yard": noisy("Yard", (0.17, 0.135, 0.09), (0.09, 0.075, 0.05), 0.35, rough=0.95, bump=0.4),
        "Grass": noisy("Grass", (0.07, 0.11, 0.03), (0.24, 0.20, 0.09), 0.25, rough=0.95, bump=0.3),
        "Tuft": noisy("Tuft", (0.08, 0.14, 0.03), (0.30, 0.26, 0.10), 2.0, rough=0.9),
        "Oil": principled("Oil", (0.010, 0.008, 0.006), 0.0, 0.5)[0],
        "Wood": noisy("Wood", (0.20, 0.14, 0.08), (0.12, 0.09, 0.06), 6.0, rough=0.85),
        "Wire": principled("Wire", (0.35, 0.35, 0.35), 0.9, 0.4)[0],
    }


# --- Escena ------------------------------------------------------------------------------------------------------------
def import_mesh(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, f"{name}.fbx"))
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    o = objs[0]
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    return o


def apply_mats(o, m, override=None):
    for slot in o.material_slots:
        name = slot.material.name.split(".")[0] if slot.material else ""
        if override and name in override:
            slot.material = m[override[name]]
        elif name in m:
            slot.material = m[name]


def place(src, x, y, z=0.0, yaw_unreal=0.0, rot=None, mats=None, m=None, override=None):
    """Copia de src en (x, y) de Unreal; yaw de Unreal (en Blender, al revés por la y invertida)."""
    o = bpy.data.objects.new(src.name + "_c", src.data if not override else src.data.copy())
    bpy.context.scene.collection.objects.link(o)
    bx, by = b(x, y)
    o.location = (bx, by, z)
    o.rotation_euler = rot if rot else (0, 0, math.radians(-yaw_unreal))
    if override:
        apply_mats(o, m, override)
    return o


def cube(name, x0, x1, y0, y1, z0, z1, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.active_object
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    o.name = name
    o.data.materials.append(mat)
    return o


def build(m):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    gal = import_mesh("SM_Galpon")
    apply_mats(gal, m)
    wreck = import_mesh("SM_WreckTruck")
    apply_mats(wreck, m)
    acop = import_mesh("SM_AcopladoAbandoned")
    apply_mats(acop, m, {"M_WreckPaint": "AcopladoRed"})
    barrel = import_mesh("SM_Barrel")
    tire = import_mesh("SM_TireOld")
    apply_mats(tire, m)
    for t in (barrel,):
        t.hide_render = True
    tire.hide_render = True
    acop.hide_render = True
    wreck.hide_render = True

    # Pasto, playón y entrada.
    x0, x1, y0, y1 = YARD
    (gx0, gy0), (gx1, gy1) = b(-1100.0, -14.0), b(x1 + 20.0, y0 - 18.0)
    cube("Pasto", gx0, gx1, gy0, gy1, -0.1, 0.005, m["Grass"])
    (px0, py0), (px1, py1) = b(x0, y1), b(x1, y0)
    cube("Playon", px0, px1, py0, py1, -0.1, 0.015, m["Yard"])
    (ex0, ey0), (ex1, ey1) = b(GATE[0], -6.2), b(GATE[1], y1)
    cube("Entrada", ex0, ex1, ey0, ey1, -0.1, 0.015, m["Yard"])

    # Alambrado en TODO el borde del terreno (salvo la entrada): postes de madera cada 3 m y 5 hilos.
    sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (GATE[1], y1)), ((GATE[0], y1), (x0, y1)), ((x0, y1), (x0, y0))]
    for (ax, ay), (bx_, by_) in sides:
        a, c = Vector((*b(ax, ay), 0)), Vector((*b(bx_, by_), 0))
        length = (c - a).length
        n = max(1, round(length / 3.0))
        for i in range(n + 1):
            p = a + (c - a) * (i / n)
            cube("Poste", p.x - 0.06, p.x + 0.06, p.y - 0.06, p.y + 0.06, 0.0, 1.45, m["Wood"])
        for k, z in enumerate((0.35, 0.6, 0.85, 1.1, 1.35)):
            d = (c - a).normalized()
            side = Vector((-d.y, d.x, 0)) * 0.006
            mid = (a + c) / 2
            o = cube("Hilo", mid.x - 0.003, mid.x + 0.003, mid.y - 0.003, mid.y + 0.003, z - 0.003, z + 0.003, m["Wire"])
            o.scale = (length if abs(d.x) > 0.5 else 0.006, length if abs(d.y) > 0.5 else 0.006, 0.006)

    # Galpón (origen = centro).
    # El 1114 destrozado y el acoplado rojo sobre 6 tambores.
    place(wreck, -1076.0, -52.0, 0.0, 35.0)
    acx, acy, acyaw = -1024.0, -60.0, -80.0
    place(acop, acx, acy, -0.14, acyaw)
    rad = math.radians(acyaw)
    for lx in (0.3, -3.6, -6.9):
        for ly in (0.85, -0.85):
            wx = acx + lx * math.cos(rad) - ly * math.sin(rad)
            wy = acy + lx * math.sin(rad) + ly * math.cos(rad)
            o = place(barrel, wx, wy, 0.0, rng.uniform(0, 360), override={"M_Barrel": "BarrelRed" if rng.random() < 0.5 else "BarrelBlue"}, m=m)
    for bx_, by_ in ((G[0] - 7.6, G[1] + 9.0), (G[0] - 7.0, G[1] + 9.5), (G[0] - 7.5, G[1] + 10.2), (-1083.5, -100.0),
                     (-1082.8, -101.0), (-1017.0, -101.5)):
        place(barrel, bx_, by_, 0.0, rng.uniform(0, 360), override={"M_Barrel": "BarrelRed" if rng.random() < 0.5 else "BarrelBlue"}, m=m)

    # Cubiertas apiladas a los costados de la entrada.
    for sx, sy, count in ((OPEN_X[0] - 1.5, FRONT_Y + 0.9, 5), (OPEN_X[0] - 2.6, FRONT_Y + 0.9, 4), (OPEN_X[0] - 2.05, FRONT_Y + 1.95, 3),
                          (OPEN_X[1] + 1.5, FRONT_Y + 0.9, 5), (OPEN_X[1] + 2.6, FRONT_Y + 0.9, 3), (OPEN_X[1] + 2.05, FRONT_Y + 1.95, 4)):
        for k in range(count):
            yaw = rng.uniform(0, 2 * math.pi)
            o = place(tire, sx, sy, 0.0, rot=(0, math.pi / 2, yaw))
            off = Matrix.Rotation(yaw, 3, "Z") @ Vector((0.509, 0, 0))
            o.location = Vector((*b(sx, sy), 0.16 + 0.28 * k)) - off

    # Manchas de aceite (discos irregulares oscuros y brillantes) en el playón y en el piso del galpón.
    def stain(x, y, size, z):
        bpy.ops.mesh.primitive_circle_add(vertices=14, radius=size / 2, fill_type="NGON", location=(*b(x, y), z))
        o = bpy.context.active_object
        for v in o.data.vertices:
            v.co.xy *= rng.uniform(0.6, 1.15)
        o.scale = (1.0, rng.uniform(0.5, 0.9), 1.0)
        o.rotation_euler = (0, 0, rng.uniform(0, math.pi))
        o.data.materials.append(m["Oil"])
    for _ in range(16):
        stain(rng.uniform(OPEN_X[0], OPEN_X[1]), rng.uniform(FRONT_Y + 2, y1 - 3), rng.uniform(1.0, 3.2), 0.02)
    for _ in range(10):
        stain(rng.uniform(G[0] - 13, G[0] + 13), rng.uniform(G[1] - 10, G[1] + 9), rng.uniform(0.8, 2.6), 0.025)
    for _ in range(3):
        stain(-1076.0 + rng.uniform(-3, 3), -52.0 + rng.uniform(-2, 2), rng.uniform(1.5, 3.0), 0.02)

    # Matas de pasto (conos chicos) afuera del alambrado, contra el alambrado por dentro y al pie del galpón.
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.35, depth=0.6, location=(0, 0, -50))
    tuft = bpy.context.active_object
    tuft.data.materials.append(m["Tuft"])
    for _ in range(420):
        r = rng.random()
        if r < 0.72:
            while True:
                tx, ty = rng.uniform(-1099, x1 + 18), rng.uniform(y0 - 16, -16)
                if not (x0 - 0.5 < tx < x1 + 0.5 and y0 - 0.5 < ty < y1 + 0.5) and not (GATE[0] < tx < GATE[1] and ty > y1):
                    break
        elif r < 0.9:
            t = rng.random()
            tx, ty = rng.choice([(x0 + 0.6, y0 + t * (y1 - y0)), (x1 - 0.6, y0 + t * (y1 - y0)), (x0 + t * (x1 - x0), y0 + 0.6)])
        else:
            tx, ty = rng.choice([(G[0] + rng.uniform(-15, 15), G[1] - 12.4), (G[0] - 15.4, G[1] + rng.uniform(-12, 12)),
                                 (G[0] + 15.4, G[1] + rng.uniform(-12, 12))])
        o = bpy.data.objects.new("tuft", tuft.data)
        bpy.context.scene.collection.objects.link(o)
        s = rng.uniform(0.6, 1.6)
        o.location = (*b(tx, ty), 0.25 * s)
        o.scale = (s, s, s * rng.uniform(0.7, 1.4))


def render(m):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    try:
        scene.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    world = bpy.data.worlds.new("Cielo")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.60, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 0.8
    sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(OUT, exist_ok=True)
    views = {"1_desde_la_entrada": ((14, -62, 7), (0, -12, 3), 24),
             "2_aerea": ((48, -78, 46), (0, -14, 0), 26),
             "3_acoplado_y_gomas": ((30, -33, 3.5), (14, -18, 1.5), 28),
             "4_camion_destrozado": ((-14, -44, 3.2), (-26, -32, 1.5), 30),
             "5_adentro": ((4, -14, 2.0), (-4, 8, 3.5), 18)}
    for name, (pos, target, lens) in views.items():
        cam.location = pos
        cam.data.lens = lens
        cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT, f"Galpon_render_{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"GALPONRENDER {name}")


m = make_materials()
build(m)
render(m)
print("GALPONRENDER_DONE")
