"""Arma la RN 12 Zárate - Brazo Largo (límite con Entre Ríos) (Fase 7.0.2, D-055) en L_BuenosAires con setup_region.py.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn12.py --gui
(mejor con el armador: Tools/Scripts/build_queue.sh Tools/BuildQueue/702_parana.json)
"""
import os

import unreal

REGION_CFG_NAME = "rn12_zarate_brazo_largo"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
