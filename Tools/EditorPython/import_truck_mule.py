"""Importa la mula de física (SourceArt/.../SKM_TruckMule.fbx) y verifica que llegó bien.

Crea en /Game/ArgenTruck/Vehicles/Trucks/Mule/:
  SKM_TruckMule   malla esquelética
  SK_TruckMule    esqueleto (root + wheel_fl/fr/rl/rr)
  PHYS_TruckMule  Physics Asset (se ajusta para Chaos en la etapa 2.2)
  MI_TruckMule_*  instancias de material de las 6 ranuras (carrocería, vidrio, chasis,
                  cubierta, llanta, luces)

Verifica (y aborta con PHYSMULE_ABORT si algo no coincide):
  - escala: 6,07 m de largo y 3,90 m de alto, apoyada en el piso (z mínima = 0);
  - huesos en su lugar, con el lado del conductor en -Y (igual que BP_TruckProto).

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/import_truck_mule.py --gui
(--gui porque renombra assets). No sobrescribe: si SKM_TruckMule ya existe, aborta.
"""
import os

import unreal

DEST = "/Game/ArgenTruck/Vehicles/Trucks/Mule"
FBX = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Vehicles", "Trucks", "Mule", "SKM_TruckMule.fbx")

# Lo que debería medir (cm), según Tools/Blender/make_truck_mule.py.
EXPECTED_LENGTH = 607.0
EXPECTED_HEIGHT = 390.0
EXPECTED_BONES = {
    "root": (0.0, 0.0, 0.0),
    "wheel_fl": (185.0, -102.5, 52.2),   # delantera izquierda = lado conductor = -Y
    "wheel_fr": (185.0, 102.5, 52.2),
    "wheel_rl": (-185.0, -91.0, 52.2),
    "wheel_rr": (-185.0, 91.0, 52.2),
    "cab": (210.0, 0.0, 125.0),                 # pivote de la suspensión de cabina
    "steering_wheel": (288.0, -62.0, 242.0),    # volante, frente al conductor (-Y)
}
TOLERANCE = 1.0  # cm

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def finish():
    unreal.SystemLibrary.quit_editor()


def fail(msg):
    unreal.log_error("PHYSMULE_ABORT: " + msg)
    finish()
    raise SystemExit(1)


def assets_in(folder):
    """Assets de la carpeta como {clase: [asset, ...]}. Ejemplo: {"Skeleton": [SK_...]}."""
    result = {}
    for path in eal.list_assets(folder, recursive=False):
        asset = eal.load_asset(path)
        result.setdefault(asset.get_class().get_name(), []).append(asset)
    return result


def rename(asset, new_name):
    if asset.get_name() == new_name:
        return
    data = unreal.AssetRenameData(asset=asset, new_package_path=DEST, new_name=new_name)
    if not tools.rename_assets([data]):
        fail(f"no se pudo renombrar {asset.get_name()} a {new_name}")


# --- 1. Importar ---
if eal.does_asset_exist(f"{DEST}/SKM_TruckMule"):
    fail(f"{DEST}/SKM_TruckMule ya existe; borralo a mano si querés reimportar")
if not os.path.isfile(FBX):
    fail(f"no existe {FBX}: generalo con Tools/Blender/make_truck_mule.py")

options = unreal.FbxImportUI()
options.set_editor_property("import_as_skeletal", True)
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_materials", True)
options.set_editor_property("import_textures", False)
options.set_editor_property("import_animations", False)
options.set_editor_property("create_physics_asset", True)
options.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)

task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("automated", True)
task.set_editor_property("save", True)
task.set_editor_property("replace_existing", False)
task.set_editor_property("options", options)
tools.import_asset_tasks([task])

imported = assets_in(DEST)
unreal.log(f"PHYSMULE: importado -> { {k: [a.get_name() for a in v] for k, v in imported.items()} }")

skm = (imported.get("SkeletalMesh") or [None])[0]
skeleton = (imported.get("Skeleton") or [None])[0]
physics = (imported.get("PhysicsAsset") or [None])[0]
if not skm or not skeleton:
    fail("no se creó la malla esquelética o el esqueleto")

# --- 2. Nombres según CONVENTIONS.md ---
rename(skm, "SKM_TruckMule")
rename(skeleton, "SK_TruckMule")
# Los materiales llegan como instancias con el nombre de la ranura (M_Body): pasan a
# MI_TruckMule_Body. El nombre de la RANURA en la malla no cambia (sigue siendo M_Body).
for mi in imported.get("MaterialInstanceConstant", []):
    rename(mi, "MI_TruckMule_" + mi.get_name().removeprefix("M_"))
if physics:
    rename(physics, "PHYS_TruckMule")
else:
    unreal.log_warning("PHYSMULE: no se creó Physics Asset (se crea en la etapa 2.2)")

# Renombrar deja "redirectores" (SKM_TruckMule_Skeleton -> SK_TruckMule). Si la malla se
# guarda apuntando al redirector y el redirector no se guarda, la malla queda SIN esqueleto
# (pasó en el primer intento). Se reparan las referencias, se borran los redirectores y se
# guarda todo a la fuerza.
redirectors = [eal.load_asset(p) for p in eal.list_assets(DEST, recursive=False)
               if eal.find_asset_data(p).asset_class_path.asset_name == "ObjectRedirector"]
if redirectors:
    tools.fixup_referencers(redirectors)
skm = eal.load_asset(f"{DEST}/SKM_TruckMule")
sk = eal.load_asset(f"{DEST}/SK_TruckMule")
if skm.skeleton != sk:
    unreal.log_warning(f"PHYSMULE: la malla apuntaba a {skm.skeleton}; se reasigna SK_TruckMule")
    skm.set_editor_property("skeleton", sk)
for path in eal.list_assets(DEST, recursive=False):
    eal.save_asset(path, only_if_is_dirty=False)

# --- 3. Verificación de escala ---
skm = eal.load_asset(f"{DEST}/SKM_TruckMule")
bounds = skm.get_imported_bounds()
origin, extent = bounds.origin, bounds.box_extent
length, height, min_z = extent.x * 2, extent.z * 2, origin.z - extent.z
unreal.log(f"PHYSMULE: largo {length:.1f} cm, ancho {extent.y * 2:.1f} cm, alto {height:.1f} cm, z mínima {min_z:.1f}")
if abs(length - EXPECTED_LENGTH) > 2 or abs(height - EXPECTED_HEIGHT) > 2 or abs(min_z) > 2:
    fail("la escala o la altura no coinciden: revisar la exportación FBX")

# --- 4. Verificación de huesos (posición en el espacio del componente) ---
pose = unreal.AnimPoseExtensions.get_reference_pose(skm.skeleton)
names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]
unreal.log(f"PHYSMULE: huesos {names}")
for bone, want in EXPECTED_BONES.items():
    if bone not in names:
        fail(f"falta el hueso {bone}")
    loc = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
    unreal.log(f"PHYSMULE: {bone} en ({loc.x:.1f}, {loc.y:.1f}, {loc.z:.1f})")
    if max(abs(loc.x - want[0]), abs(loc.y - want[1]), abs(loc.z - want[2])) > TOLERANCE:
        fail(f"{bone} está en ({loc.x:.1f}, {loc.y:.1f}, {loc.z:.1f}); se esperaba {want}")
if len(names) != len(EXPECTED_BONES):
    fail(f"hay huesos de más: {names}")
# Escala de cada hueso: tiene que ser 1. Con escala 100 en "root" (FBX exportado en metros),
# Chaos calcula las ruedas 100 veces más cerca del centro y el camión sale disparado.
for bone in EXPECTED_BONES:
    scale = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL).scale3d
    if max(abs(scale.x - 1), abs(scale.y - 1), abs(scale.z - 1)) > 0.001:
        fail(f"el hueso {bone} tiene escala {scale}; debe ser 1 (revisar exportación en cm)")
unreal.log("PHYSMULE: escala de todos los huesos = 1")
# Rotación de cada hueso: tiene que ser 0. Chaos ubica el centro de masa y la caja del chasis
# relativos al hueso "root"; si viene rotado, quedan girados y el camión se tumba.
for bone in EXPECTED_BONES:
    rot = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL).rotation.rotator()
    if max(abs(rot.pitch), abs(rot.yaw), abs(rot.roll)) > 0.01:
        fail(f"el hueso {bone} viene rotado {rot}; debe tener rotación 0 (revisar huesos en Blender)")
unreal.log("PHYSMULE: rotación de todos los huesos = 0")

if physics:
    phys = eal.load_asset(f"{DEST}/PHYS_TruckMule")
    bodies = [str(b.get_editor_property("bone_name")) for b in phys.get_editor_property("skeletal_body_setups")]
    unreal.log(f"PHYSMULE: cuerpos de física {bodies}")

# Colores: cada instancia de material debería tener el color de Blender, no blanco.
for path in eal.list_assets(DEST, recursive=False):
    mi = eal.load_asset(path)
    if isinstance(mi, unreal.MaterialInstanceConstant):
        params = {str(n): unreal.MaterialEditingLibrary.get_material_instance_vector_parameter_value(mi, n)
                  for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(mi)}
        unreal.log(f"PHYSMULE: {mi.get_name()} {params}")

unreal.log("PHYSMULE_DONE (verificar en una sesión nueva con Tools/EditorPython/check_truck_mule.py)")
finish()
