"""Arma L_Region_RN188 (RN 188 Junín - Lincoln, D-047) con setup_region.py.
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn188.py --gui
"""
import os

import unreal

REGION_CFG_NAME = "rn188_junin_lincoln"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
