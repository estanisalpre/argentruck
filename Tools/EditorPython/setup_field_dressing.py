"""Rehace SOLO el campo (D-050) de una región de la provincia, sin regenerar rutas ni terreno:
rehace el material del suelo (M_Region_Farmland) y corre la etapa "field" de setup_region.py
(máscara, zonas, alambrados y el generador). Sirve para retocar el campo rápido.
Qué región: REGION_CFG_NAME (por defecto la RN 188 Junín - Lincoln). Ejecutar con:
  Tools/Scripts/editor_python.sh Tools/EditorPython/setup_field_dressing.py --gui
Para varias regiones, mejor el armador con la etapa "field" (Tools/Scripts/build_queue.sh, D-053).
Salida: REGION ... y STAGE_DONE <id> field.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython"))
import field_tools  # noqa: E402

REGION_CFG_NAME = globals().get("REGION_CFG_NAME", "rn188_junin_lincoln")
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "GeoPipeline", "regions", f"{REGION_CFG_NAME}.json"), encoding="utf-8") as _f:
    _id = json.load(_f)["id"]
# Material del suelo rehecho (toma los cambios de field_tools.py); después, la etapa del campo.
field_tools.prepare_region(_id, os.path.join(unreal.Paths.project_dir(), "SourceArt", "Geo", _id), rebuild_material=True)
STAGE = "field"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
