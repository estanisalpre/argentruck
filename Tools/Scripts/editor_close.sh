#!/usr/bin/env bash
# Cierra SOLO el editor de Unreal de este proyecto (y su LiveCodingConsole), como si se tocara
# la X: cierre "amable", nunca forzado. No toca otros programas ni editores de otros proyectos.
# Si hay cambios sin guardar, el editor muestra su diálogo de guardado y este script espera:
# NO mata el proceso, para no perder trabajo.
# Uso: Tools/Scripts/editor_close.sh [segundos_de_espera]   (por defecto 60)
# Sale con 0 si quedó cerrado, 1 si sigue abierto (p. ej. esperando "¿Guardar cambios?").
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

WAIT="${1:-60}"

# PIDs de procesos cuyo nombre es $1 y cuya línea de comandos menciona este proyecto.
# Ejemplo: project_pids UnrealEditor.exe -> "12345"
project_pids() {
	powershell.exe -NoProfile -Command \
		"Get-CimInstance Win32_Process -Filter \"Name='$1'\" | Where-Object { \$_.CommandLine -like '*${PROJECT_NAME}*' } | ForEach-Object { \$_.ProcessId }" \
		2>/dev/null | tr -d '\r'
}

EDITOR_PIDS="$(project_pids UnrealEditor.exe)"
if [[ -z "$EDITOR_PIDS" ]]; then
	echo "El editor de ${PROJECT_NAME} ya estaba cerrado."
	exit 0
fi

# Sin /F: Windows le envía el pedido de cierre normal (WM_CLOSE), solo a esos PIDs.
for pid in $EDITOR_PIDS; do
	taskkill.exe /PID "$pid" >/dev/null 2>&1 || true
done

for ((i = 0; i < WAIT; i++)); do
	if [[ -z "$(project_pids UnrealEditor.exe)" ]]; then
		for pid in $(project_pids LiveCodingConsole.exe); do
			taskkill.exe /PID "$pid" >/dev/null 2>&1 || true
		done
		echo "Editor de ${PROJECT_NAME} cerrado."
		exit 0
	fi
	sleep 1
done

echo "El editor sigue abierto después de ${WAIT} s: probablemente está preguntando si guardar cambios." >&2
exit 1
