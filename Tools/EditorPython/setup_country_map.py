"""Mapa de la Argentina (tecla M, D-041): crea/actualiza DA_CountryMap desde
SourceArt/Geo/Argentina/country.json (lo arma Tools/GeoPipeline/build_country_map.py).
El juego lo encuentra por DefaultGame.ini ([/Script/ArgenTruck.GeoSettings] CountryMap=...).
Salida: COUNTRYMAP ... y COUNTRYMAP_DONE.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_country_map.py
"""
import os

import unreal

DATA_DIR = "/Game/ArgenTruck/Data/Geo"
ASSET = "DA_CountryMap"
JSON = os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", "Argentina", "country.json")
eal = unreal.EditorAssetLibrary

path = f"{DATA_DIR}/{ASSET}"
if eal.does_asset_exist(path):
    data = eal.load_asset(path)
else:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.CountryMapData)
    data = unreal.AssetToolsHelpers.get_asset_tools().create_asset(ASSET, DATA_DIR, unreal.CountryMapData, factory)
ok = unreal.GeoImportLibrary.import_country_map(JSON, data)
eal.save_loaded_asset(data, only_if_is_dirty=False)
unreal.log(f"COUNTRYMAP provincias {len(data.get_editor_property('provinces'))}, rutas {len(data.get_editor_property('routes'))}, "
           f"ciudades {len(data.get_editor_property('cities'))}, importado {ok}")
unreal.log("COUNTRYMAP_DONE" if ok else "COUNTRYMAP_FAIL")
