"""Rendimiento del campo (D-060): cultivos livianos con tarjeta de lejos y calidad gráfica.

  1. Reimporta los cultivos de SourceArt/Field (make_field_props.py: la mitad de las hojas, de una
     cara, base más oscura) con su TARJETA como segundo nivel de detalle (desde ~60 m).
  2. DA_FieldDressing: baldosas de 100 m, cálculo en otros hilos y los 4 niveles de calidad
     (Bajo / Medio / Alto / Épico: hasta dónde hay cultivos, cuántos yuyos, hasta dónde hay sombras).
Para comparar con Tools/Scripts/bench_field.sh: Saved/field_perf_args.json = {"nanite": true} pone los
cultivos CON Nanite (se lee y se borra; editor_python.sh no pasa argumentos). Por defecto, sin.

Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_field_perf.py --gui
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_tools  # noqa: E402

# (nombre, cultivos hasta m, yuyos hasta m, densidad de yuyos, grupos hasta m, sombras hasta m)
QUALITIES = [("Bajo", 90.0, 70.0, 0.4, 1200.0, 0.0),
             ("Medio", 120.0, 100.0, 0.7, 1600.0, 25.0),
             ("Alto", 150.0, 120.0, 1.0, 2000.0, 40.0),
             ("Épico", 180.0, 160.0, 1.0, 2500.0, 60.0)]

_args = os.path.join(unreal.Paths.project_saved_dir(), "field_perf_args.json")
field_tools.CROP_NANITE = False
if os.path.isfile(_args):
    import json
    field_tools.CROP_NANITE = bool(json.load(open(_args, encoding="utf-8")).get("nanite", False))
    os.remove(_args)
spec = field_tools.ensure_shared_assets()
spec.modify()
spec.set_editor_property("tile_size_m", 100.0)
spec.set_editor_property("tiles_per_frame", 2)
spec.set_editor_property("max_jobs", 6)
spec.set_editor_property("crop_radius_m", 150.0)   # el material del suelo dibuja las hileras desde acá
levels = []
for name, crop, weed, density, cluster, shadow in QUALITIES:
    q = unreal.FieldQuality()
    q.set_editor_property("name", name)
    q.set_editor_property("crop_radius_m", crop)
    q.set_editor_property("weed_radius_m", weed)
    q.set_editor_property("weed_density", density)
    q.set_editor_property("cluster_radius_m", cluster)
    q.set_editor_property("shadow_radius_m", shadow)
    levels.append(q)
spec.set_editor_property("qualities", levels)
unreal.EditorAssetLibrary.save_loaded_asset(spec, only_if_is_dirty=False)
unreal.log(f"FIELDPERF_DONE cultivos {'con' if field_tools.CROP_NANITE else 'sin'} Nanite, {len(levels)} niveles de calidad")
unreal.SystemLibrary.quit_editor()
