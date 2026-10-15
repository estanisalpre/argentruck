#!/usr/bin/env bash
# Regenera la mula en Unreal desde el FBX (SourceArt) en un solo paso, con verificación.
# Pasos: reset -> importar -> física/Blueprint -> vidrios -> verificaciones desde disco.
# Requiere el editor cerrado. Se detiene en el primer paso que falle.
# Uso: Tools/Scripts/rebuild_truck_mule.sh
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
LOG="$PROJECT_ROOT/Saved/Logs/$PROJECT_NAME.log"

# Corre un script y exige que el log contenga la marca de éxito ($2).
step() {
	echo "== $1"
	Tools/Scripts/editor_python.sh "Tools/EditorPython/$1" ${3:-} >/dev/null 2>&1 || true
	if ! grep -q "$2" "$LOG"; then
		echo "FALLÓ $1:" >&2
		grep -E "LogPython: (Error|Warning)|_ABORT|_FAIL" "$LOG" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | head -20 >&2
		exit 1
	fi
	grep -E "LogPython: [A-Z]+:" "$LOG" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-200 | tail -12 || true
}

step reset_truck_mule.py RESETMULE_DONE --gui
step import_truck_mule.py PHYSMULE_DONE --gui
step setup_truck_mule.py TRUCKSETUP_DONE --gui
step setup_truck_mule_glass.py GLASS_DONE
step check_truck_mule.py CHECKMULE_OK
step check_truck_mule_physics.py CHECKPHYS_OK
step verify_project.py VERIFY_OK
echo "REBUILD_OK"
