"""Arma la RN 7 Junín - límite con Santa Fe/Córdoba (Fase 7.0.1, D-051) en L_BuenosAires con setup_region.py.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn7w.py --gui
"""
import os

import unreal

REGION_CFG_NAME = "rn7_junin_limite"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
