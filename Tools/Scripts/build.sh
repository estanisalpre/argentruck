#!/usr/bin/env bash
# Compila el proyecto desde WSL.
# Uso: Tools/Scripts/build.sh [Target] [Configuration]
#   Target:        ArgenTruckEditor (por defecto) | ArgenTruck
#   Configuration: Development (por defecto) | DebugGame | Shipping
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

TARGET="${1:-${PROJECT_NAME}Editor}"
CONFIG="${2:-Development}"

if [[ "$TARGET" == *Editor ]] && editor_running; then
	echo "Unreal Editor está abierto: cerralo o usá Live Coding (Ctrl+Alt+F11)." >&2
	exit 1
fi

"$UBT_EXE" "$TARGET" Win64 "$CONFIG" "-Project=$UPROJECT_WIN" -WaitMutex -NoHotReloadFromIDE
