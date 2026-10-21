"""Arma la RN 9 Escobar - San Nicolás (límite con Santa Fe) (Fase 7.0.2, D-055) en L_BuenosAires con setup_region.py.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn9.py --gui
(mejor con el armador: Tools/Scripts/build_queue.sh Tools/BuildQueue/702_parana.json)
"""
import os

import unreal

REGION_CFG_NAME = "rn9_escobar_san_nicolas"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
