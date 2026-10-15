#!/usr/bin/env bash
# Ejecuta un script de Tools/Blender en Blender sin interfaz (modo fondo).
# Uso: Tools/Scripts/blender.sh <script.py> [argumentos del script...]
# Ejemplo: Tools/Scripts/blender.sh Tools/Blender/make_truck_mule.py --renders /tmp/renders
# Las rutas que se pasan como argumentos se convierten a formato Windows automáticamente
# si existen en el disco (o si su carpeta existe).
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

SCRIPT="${1:?Falta el script .py}"
shift
SCRIPT_WIN="$(wslpath -w "$(realpath "$SCRIPT")")"

ARGS=()
for arg in "$@"; do
	if [[ "$arg" == /* && ( -e "$arg" || -d "$(dirname "$arg")" ) ]]; then
		ARGS+=("$(wslpath -w "$arg")")
	else
		ARGS+=("$arg")
	fi
done

cd "$PROJECT_ROOT"
"$BLENDER_EXE" --background --factory-startup --python-exit-code 1 --python "$SCRIPT_WIN" -- "${ARGS[@]}"
