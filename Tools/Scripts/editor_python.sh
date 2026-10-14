#!/usr/bin/env bash
# Ejecuta un script de Tools/EditorPython en el editor sin interfaz (commandlet).
# Uso: Tools/Scripts/editor_python.sh <script.py> [--gui]
#   --gui  abre el editor completo (necesario para algunas operaciones de niveles)
#          y lo cierra al terminar el script.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

SCRIPT="${1:?Falta el script .py}"
MODE="${2:-}"
SCRIPT_WIN="$(wslpath -w "$(realpath "$SCRIPT")")"

if editor_running; then
	echo "Unreal Editor está abierto: cerralo antes de ejecutar scripts de mantenimiento." >&2
	exit 1
fi

set +e
if [[ "$MODE" == "--gui" ]]; then
	"$EDITOR_EXE" "$UPROJECT_WIN" "-ExecutePythonScript=$SCRIPT_WIN" -unattended -nosplash -nop4 -NoSound >/dev/null 2>&1
else
	"$EDITOR_CMD_EXE" "$UPROJECT_WIN" -run=pythonscript "-script=$SCRIPT_WIN" -unattended -nosplash -nop4 -NoSound -nullrhi >/dev/null 2>&1
fi
STATUS=$?
set -e

# La salida estándar omite los logs informativos: se muestra lo que escribió el script.
LOG="$PROJECT_ROOT/Saved/Logs/$PROJECT_NAME.log"
grep -E "LogPython: (Warning: |Error: )?[^ ]" "$LOG" | grep -v "LogPython: Display:" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' || true
echo "Log completo: $LOG (código de salida $STATUS)"
exit $STATUS
