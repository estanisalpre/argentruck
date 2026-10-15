#!/usr/bin/env bash
# Ejecuta un script de Tools/EditorPython en el editor sin interfaz (commandlet).
# Uso: Tools/Scripts/editor_python.sh <script.py> [--gui | --gui-tick]
#   --gui       abre el editor completo (necesario para algunas operaciones de niveles)
#               y lo cierra al terminar el script.
#   --gui-tick  editor completo para scripts que siguen trabajando cuadro a cuadro (p. ej.
#               simulate_truck.py): el editor NO se cierra al volver el script; el script
#               mismo debe llamar a unreal.SystemLibrary.quit_editor() cuando termina.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

SCRIPT="${1:?Falta el script .py}"
MODE="${2:-}"
SCRIPT_WIN="$(wslpath -w "$(realpath "$SCRIPT")")"
# Barras "/" en lugar de "\": Unreal interpreta secuencias como "\r" dentro de la ruta
# (p. ej. ...\EditorPython\reset_truck_mule.py se rompía). Windows acepta "/" igual.
SCRIPT_WIN="${SCRIPT_WIN//\\//}"

if editor_running; then
	echo "Unreal Editor está abierto: cerralo antes de ejecutar scripts de mantenimiento." >&2
	exit 1
fi

set +e
if [[ "$MODE" == "--gui-tick" ]]; then
	# -ExecCmds no admite comillas anidadas: con espacios en la ruta ("Unreal Projects") el
	# editor recibía solo "py". Se copia el script a una carpeta temporal SIN espacios.
	TICK_DIR="/mnt/c/Users/$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')/AppData/Local/Temp/argentruck"
	mkdir -p "$TICK_DIR"
	cp "$SCRIPT" "$TICK_DIR/"
	TICK_WIN="$(wslpath -w "$TICK_DIR/$(basename "$SCRIPT")")"
	"$EDITOR_EXE" "$UPROJECT_WIN" "-ExecCmds=py ${TICK_WIN//\\//}" -unattended -nosplash -nop4 -NoSound >/dev/null 2>&1
elif [[ "$MODE" == "--gui" ]]; then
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
