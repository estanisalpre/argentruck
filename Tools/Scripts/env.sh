#!/usr/bin/env bash
# Rutas compartidas por los scripts de Tools/. Se pueden sobrescribir con variables de entorno.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
PROJECT_NAME="ArgenTruck"
UE_ROOT="${UE_ROOT:-/mnt/c/Program Files/Epic Games/UE_5.8}"

UPROJECT_WIN="$(wslpath -w "$PROJECT_ROOT/$PROJECT_NAME.uproject")"
UBT_EXE="$UE_ROOT/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe"
EDITOR_CMD_EXE="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
EDITOR_EXE="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor.exe"
BLENDER_EXE="${BLENDER_EXE:-/mnt/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"

editor_running() {
	tasklist.exe 2>/dev/null | grep -qi '^UnrealEditor'
}
