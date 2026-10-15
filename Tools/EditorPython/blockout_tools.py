"""Funciones comunes para armar lugares del mapa con formas simples (blockout).

Lo usan setup_destination.py (acopio) y setup_service_station.py (estación); no se ejecuta solo.
Unidades: las medidas se escriben en METROS y se pasan a cm con M().
"""
import unreal

CUBE = "/Engine/BasicShapes/Cube.Cube"            # 1 m, pivote centrado
PLANE = "/Engine/BasicShapes/Plane.Plane"
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"
MAT_GROUND = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray.MI_PrototypeGrid_Gray"
MAT_DARK = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_TopDark.MI_PrototypeGrid_TopDark"
MAT_BUILDING = "/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray_02.MI_PrototypeGrid_Gray_02"
MAT_PERSON = "/Game/LevelPrototyping/Materials/MI_DefaultColorway.MI_DefaultColorway"
ROAD_WIDTH, SHOULDER_WIDTH = 7.3, 2.5            # igual que create_prototype_map.py

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def M(meters):
    """Metros -> centímetros. Ejemplo: M(2.5) = 250."""
    return meters * 100.0


def box(label, folder, center_m, size_m, material, z_base=0.0, yaw=0.0):
    """Bloque de cubo con la base en z_base (m). Ejemplo: box("Yard", "Acopio", (2900, -60), (100, 70, 1), MAT_DARK, -0.98)."""
    x, y = center_m
    sx, sy, sz = size_m
    actor = actors.spawn_actor_from_object(eal.load_asset(CUBE), unreal.Vector(M(x), M(y), M(z_base + sz / 2.0)),
                                           unreal.Rotator(0.0, 0.0, yaw))
    actor.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    smc = actor.static_mesh_component
    smc.set_material(0, eal.load_asset(material))
    smc.set_mobility(unreal.ComponentMobility.STATIC)
    return actor


def text(label, folder, words, location_m, size_cm, color, yaw=90.0):
    """Texto en el mundo. Con yaw 90 se lee desde +Y (mirando hacia -Y); con -90, desde -Y."""
    actor = actors.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*[M(v) for v in location_m]),
                                          unreal.Rotator(0.0, 0.0, yaw))
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    comp = actor.text_render
    comp.set_text(words)
    comp.set_world_size(size_cm)
    comp.set_text_render_color(color)
    comp.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    return actor


def get_or_create_bp(folder, name, parent):
    """Blueprint hijo de una clase C++. Ejemplo: get_or_create_bp("/Game/.../Jobs", "BP_PayDesk", "PayDesk")."""
    bp = eal.load_asset(f"{folder}/{name}")
    if bp is None:
        f = unreal.BlueprintFactory()
        f.set_editor_property("parent_class", unreal.load_class(None, f"/Script/ArgenTruck.{parent}"))
        bp = tools.create_asset(name, folder, unreal.Blueprint, f)
    return bp


def save_bp(bp):
    """Compila y guarda un Blueprint después de tocar su objeto por defecto."""
    bp.modify()
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, only_if_is_dirty=False)


def set_mesh(comp, mesh, location, scale, material):
    """Forma de un componente: malla, posición relativa (cm), escala y material."""
    comp.set_editor_property("static_mesh", eal.load_asset(mesh))
    comp.set_editor_property("relative_location", unreal.Vector(*location))
    comp.set_editor_property("relative_scale3d", unreal.Vector(*scale))
    comp.set_material(0, eal.load_asset(material))


def remove_folders(prefixes):
    """Borra del mapa abierto los actores cuyas carpetas empiezan con esos prefijos (para rehacer)."""
    removed = 0
    for actor in actors.get_all_level_actors():
        folder = str(actor.get_folder_path())
        if any(folder.startswith(p) for p in prefixes):
            actors.destroy_actor(actor)
            removed += 1
    return removed
