"""Una ETAPA del armado de una región (D-053), para el armador desatendido (build_queue.ps1).
Lee la tarea de Saved/BuildQueue/job.json ({"region": "rn8_pilar_pergamino", "stage": "roads"}),
fija REGION_CFG_NAME y STAGE y ejecuta setup_region.py. Al terminar bien, el log dice
"STAGE_DONE <id> <etapa>" (así el armador sabe que salió bien).
A mano: escribir job.json y correr
  Tools/Scripts/editor_python.sh Tools/EditorPython/build_stage.py --gui
"""
import json
import os

import unreal

with open(os.path.join(unreal.Paths.project_saved_dir(), "BuildQueue", "job.json"), encoding="utf-8-sig") as _f:   # PowerShell 5 la escribe con BOM
    _job = json.load(_f)
REGION_CFG_NAME = _job["region"]
STAGE = _job["stage"]
unreal.log(f"BUILDSTAGE {REGION_CFG_NAME} {STAGE}")
with open(os.path.join(unreal.Paths.project_dir(), "Tools", "EditorPython", "setup_region.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "setup_region.py", "exec"))
