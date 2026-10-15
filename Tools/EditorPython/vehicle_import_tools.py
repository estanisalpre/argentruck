"""Importación y verificación de la malla esquelética de un vehículo (camión, semi, ...).

Lo usan import_truck_mule.py e import_trailer_mule.py (no se ejecuta solo). Hace:
  1. Importa el FBX en la carpeta destino.
  2. Renombra según CONVENTIONS.md: SKM_<Nombre>, SK_<Nombre>, MI_<Nombre>_<Ranura>.
  3. Repara referencias y borra redirectores (si no, la malla puede quedar sin esqueleto).
  4. Verifica escala (largo/alto esperados, apoyado en z = 0), huesos en su lugar, y que
     todos los huesos tengan escala 1 y rotación 0 (si no, Chaos ubica mal ruedas, centro de
     masa y colisión; ver D-015).
Si algo no coincide, lanza RuntimeError con el motivo.
"""
import os

import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def _assets_in(folder):
    result = {}
    for path in eal.list_assets(folder, recursive=False):
        asset = eal.load_asset(path)
        result.setdefault(asset.get_class().get_name(), []).append(asset)
    return result


def _rename(asset, folder, new_name):
    if asset.get_name() == new_name:
        return
    data = unreal.AssetRenameData(asset=asset, new_package_path=folder, new_name=new_name)
    if not tools.rename_assets([data]):
        raise RuntimeError(f"no se pudo renombrar {asset.get_name()} a {new_name}")


def import_vehicle(fbx_path, dest, name, expected_length, expected_height, expected_bones, log, tolerance=1.0,
                   expected_min_z=0.0):
    """Importa y verifica. Ejemplo:
    import_vehicle(".../SKM_TrailerMule.fbx", "/Game/.../Mule", "TrailerMule", 1354, 410,
                   {"root": (0, 0, 0), "wheel_1l": (-828, -91, 52.2), ...}, log=print)
    expected_bones: posición de cada hueso en el espacio del componente (cm). Lado izquierdo = -Y.
    """
    skm_path = f"{dest}/SKM_{name}"
    if eal.does_asset_exist(skm_path):
        raise RuntimeError(f"{skm_path} ya existe; borralo (reset) si querés reimportar")
    if not os.path.isfile(fbx_path):
        raise RuntimeError(f"no existe {fbx_path}: generalo con su script de Tools/Blender")

    # 1. Importar (Interchange en UE 5.8: crea malla, esqueleto e instancias de material).
    options = unreal.FbxImportUI()
    options.set_editor_property("import_as_skeletal", True)
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("import_animations", False)
    options.set_editor_property("create_physics_asset", False)  # se arma a medida en el setup
    options.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx_path)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", False)
    task.set_editor_property("options", options)
    tools.import_asset_tasks([task])

    imported = _assets_in(dest)
    log(f"importado -> { {k: [a.get_name() for a in v] for k, v in imported.items()} }")
    skm = (imported.get("SkeletalMesh") or [None])[0]
    skeleton = (imported.get("Skeleton") or [None])[0]
    if not skm or not skeleton:
        raise RuntimeError("no se creó la malla esquelética o el esqueleto")

    # 2. Nombres. Las instancias de material llegan con el nombre de la ranura (M_Body) y pasan a
    #    MI_<Nombre>_Body; el nombre de la RANURA en la malla no cambia.
    _rename(skm, dest, f"SKM_{name}")
    _rename(skeleton, dest, f"SK_{name}")
    for mi in imported.get("MaterialInstanceConstant", []):
        _rename(mi, dest, f"MI_{name}_" + mi.get_name().removeprefix("M_"))

    # 3. Referencias: sin redirectores y la malla apuntando a su esqueleto; guardar todo.
    redirectors = [eal.load_asset(p) for p in eal.list_assets(dest, recursive=False)
                   if eal.find_asset_data(p).asset_class_path.asset_name == "ObjectRedirector"]
    if redirectors:
        tools.fixup_referencers(redirectors)
    skm = eal.load_asset(skm_path)
    sk = eal.load_asset(f"{dest}/SK_{name}")
    if skm.skeleton != sk:
        log(f"la malla apuntaba a {skm.skeleton}; se reasigna SK_{name}")
        skm.set_editor_property("skeleton", sk)
    for path in eal.list_assets(dest, recursive=False):
        eal.save_asset(path, only_if_is_dirty=False)

    # 4. Verificaciones.
    skm = eal.load_asset(skm_path)
    bounds = skm.get_imported_bounds()
    origin, extent = bounds.origin, bounds.box_extent
    length, height, min_z = extent.x * 2, extent.z * 2, origin.z - extent.z
    log(f"largo {length:.1f} cm, ancho {extent.y * 2:.1f} cm, alto {height:.1f} cm, z mínima {min_z:.1f}")
    if abs(length - expected_length) > 2 or abs(height - expected_height) > 2 or abs(min_z - expected_min_z) > 2:
        raise RuntimeError("la escala o la altura no coinciden: revisar la exportación FBX")

    pose = unreal.AnimPoseExtensions.get_reference_pose(skm.skeleton)
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]
    for bone, want in expected_bones.items():
        if bone not in names:
            raise RuntimeError(f"falta el hueso {bone}")
        loc = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
        log(f"{bone} en ({loc.x:.1f}, {loc.y:.1f}, {loc.z:.1f})")
        if max(abs(loc.x - want[0]), abs(loc.y - want[1]), abs(loc.z - want[2])) > tolerance:
            raise RuntimeError(f"{bone} está en ({loc.x:.1f}, {loc.y:.1f}, {loc.z:.1f}); se esperaba {want}")
    if len(names) != len(expected_bones):
        raise RuntimeError(f"hay huesos de más: {names}")
    for bone in expected_bones:
        local = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL)
        scale, rot = local.scale3d, local.rotation.rotator()
        if max(abs(scale.x - 1), abs(scale.y - 1), abs(scale.z - 1)) > 0.001:
            raise RuntimeError(f"el hueso {bone} tiene escala {scale}; debe ser 1 (exportar en cm)")
        if max(abs(rot.pitch), abs(rot.yaw), abs(rot.roll)) > 0.01:
            raise RuntimeError(f"el hueso {bone} viene rotado {rot}; debe tener rotación 0")
    log("escala 1 y rotación 0 en todos los huesos")
    return skm


def reset_vehicle(dest, bp_class_name, map_path, log):
    """Borra todo lo generado en `dest` y las instancias de `bp_class_name` en el mapa, para
    regenerar desde cero. Antes comprueba que nada FUERA de `dest` (salvo el mapa) lo use.
    Ejemplo: reset_vehicle("/Game/ArgenTruck/Vehicles/Trailers/Mule", "BP_TrailerMule_C", MAP, print)."""
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    packages = [p.split(".")[0] for p in eal.list_assets(dest, recursive=False)]
    for pkg in packages:
        for ref in reg.get_referencers(pkg, unreal.AssetRegistryDependencyOptions()) or []:
            ref = str(ref)
            if not ref.startswith(dest) and ref != map_path:
                raise RuntimeError(f"{pkg} lo usa {ref}")
    if not level_editor.load_level(map_path):
        raise RuntimeError("no se pudo abrir el mapa")
    for actor in actors.get_all_level_actors():
        if actor.get_class().get_name() == bp_class_name:
            actors.destroy_actor(actor)
    level_editor.save_current_level()
    for pkg in packages:
        eal.delete_asset(pkg)
    left = eal.list_assets(dest, recursive=False)
    if left:
        raise RuntimeError(f"no se pudieron borrar: {left}")
    log(f"borrados {len(packages)} assets de {dest}")
