#!/usr/bin/env bash
# Abre el editor de Unreal con el proyecto, en segundo plano (no bloquea la terminal).
# Uso: Tools/Scripts/editor_open.sh
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

if editor_running; then
	echo "El editor ya está abierto."
	exit 0
fi

# Se lanza separado de WSL con Start-Process (vuelve enseguida; "cmd /c start" dejaba la
# terminal esperando). Cerrar la terminal no cierra el editor.
powershell.exe -NoProfile -Command "Start-Process -FilePath '$(wslpath -w "$EDITOR_EXE")' -ArgumentList '\"$UPROJECT_WIN\"'" >/dev/null 2>&1
echo "Abriendo el editor (puede tardar un minuto)."
