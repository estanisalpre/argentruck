"""Rehace SOLO el campo (D-050) de una región ya armada, sin regenerar rutas ni terreno:
máscara, zonas, material del suelo (M_Region_Farmland se rehace), alambrados y el generador.
Sirve para retocar el campo rápido (unos 2 minutos en vez de 4 a 10).
Qué región: REGION_CFG_NAME (por defecto la RN 188). Ejecutar con:
  Tools/Scripts/editor_python.sh Tools/EditorPython/setup_field_dressing.py --gui
Salida: FIELD ... y FIELD_DONE.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython"))
import field_tools  # noqa: E402

REGION_CFG_NAME = globals().get("REGION_CFG_NAME", "rn188_junin_lincoln")
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "GeoPipeline", "regions", f"{REGION_CFG_NAME}.json"), encoding="utf-8") as _f:
    REGION = json.load(_f)["id"]
GEO_DIR = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", REGION)
MAP_PATH = f"/Game/ArgenTruck/Maps/Regions/L_Region_{REGION}"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

farm = field_tools.prepare_region(REGION, GEO_DIR, rebuild_material=True)
# Migración (2026-10-16): los grupos de plantas eran muy pocos con 0,8 por km².
spec = unreal.EditorAssetLibrary.load_asset(field_tools.SPEC_PATH)
if spec and abs(spec.get_editor_property("clusters_per_km2") - 0.8) < 1e-3:
    spec.set_editor_property("clusters_per_km2", 4.0)
    unreal.EditorAssetLibrary.save_loaded_asset(spec, only_if_is_dirty=False)
    unreal.log("FIELD grupos de plantas: 0,8 -> 4 por km²")
if farm and level_editor.load_level(MAP_PATH):
    field_tools.place_region(unreal.EditorLevelLibrary.get_editor_world(), REGION, GEO_DIR, actors)
    level_editor.save_current_level()
    unreal.log(f"FIELD_DONE {MAP_PATH}")
else:
    unreal.log_error("FIELD_ABORT: sin datos de campo o sin mapa")
unreal.SystemLibrary.quit_editor()
