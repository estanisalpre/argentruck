#!/usr/bin/env bash
# Lanza el armador desatendido (build_queue.ps1, D-053) APARTE, del lado de Windows, creado por WMI
# (build_queue_launch.ps1): sigue aunque se cierre o se recargue VS Code o se caiga WSL. Uso: Tools/Scripts/build_queue.sh Tools/BuildQueue/<cola>.json
# Para ver cómo va: tail -f Saved/BuildQueue/<nombre>.log ; al final: Saved/BuildQueue/<nombre>.report.md
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
QUEUE="${1:?Falta la cola .json}"
LAUNCH_WIN="$(wslpath -w "$PROJECT_ROOT/Tools/Scripts/build_queue_launch.ps1")"
QUEUE_WIN="$(wslpath -w "$(realpath "$QUEUE")")"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$LAUNCH_WIN" -Queue "$QUEUE_WIN"
echo "Armador lanzado. Log: $PROJECT_ROOT/Saved/BuildQueue/$(basename "$QUEUE" .json).log"
