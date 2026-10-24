"""Vuelve a cargar la BANQUINA (roadside.json, build_roadside.py) en el mapa de zonas de cada región (D-067), sin rearmar
nada más. Sirve después de cambiar build_roadside.py: el generador del campo la toma al empezar a jugar.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/reimport_roadside.py
"""
import os

import unreal

ROOT = unreal.Paths.project_dir()
eal = unreal.EditorAssetLibrary
done = 0
for region in sorted(os.listdir(os.path.join(ROOT, "SourceArt", "Geo"))):
    path = os.path.join(ROOT, "SourceArt", "Geo", region, "roadside.json")
    zones = eal.load_asset(f"/Game/ArgenTruck/World/Regions/{region}/Field/DA_FieldZones")
    if not os.path.isfile(path) or zones is None:
        continue
    n = unreal.GeoImportLibrary.import_roadside(path, zones)
    eal.save_loaded_asset(zones, only_if_is_dirty=False)
    unreal.log(f"ROADSIDE {region}: {n} tramos")
    done += 1
unreal.log(f"ROADSIDE_DONE {done} regiones")
