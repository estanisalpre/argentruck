"""Arma la RN 188 Lincoln - límite con La Pampa (Fase 7.0.1, D-051) en L_BuenosAires con setup_region.py.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn188w.py --gui
"""
import os

import unreal

REGION_CFG_NAME = "rn188_lincoln_limite"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
