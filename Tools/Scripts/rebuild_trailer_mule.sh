#!/usr/bin/env bash
# Regenera la mula del SEMIRREMOLQUE en Unreal desde el FBX (SourceArt) en un solo paso, con verificación.
# Pasos: reset -> importar -> física/Blueprint -> vidrios -> verificaciones desde disco.
# Requiere el editor cerrado. Se detiene en el primer paso que falle.
# Uso: Tools/Scripts/rebuild_trailer_mule.sh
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

step reset_trailer_mule.py RESETTRAILER_DONE --gui
step import_trailer_mule.py TRAILERIMPORT_DONE --gui
step setup_trailer_mule.py TRAILERSETUP_DONE --gui
step verify_project.py VERIFY_OK
echo "REBUILD_OK"
