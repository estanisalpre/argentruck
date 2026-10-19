"""Arma la RN 188 Junín - Lincoln (D-047) en L_BuenosAires con setup_region.py: la región de
arranque (crea el mapa si no existe y pone el camión en Junín la primera vez).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn188.py --gui
"""
import os

import unreal

REGION_CFG_NAME = "rn188_junin_lincoln"
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
