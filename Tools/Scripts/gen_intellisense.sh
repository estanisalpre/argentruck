#!/usr/bin/env bash
# Regenera la configuración de IntelliSense de VS Code (.vscode/c_cpp_properties.json).
# Correr después de agregar módulos, plugins o dependencias en Build.cs.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

# GenerateClangDatabase reescribe los .rsp del módulo con los include paths actuales.
OUT_DIR="$PROJECT_ROOT/Intermediate/ClangDb"
mkdir -p "$OUT_DIR"
"$UBT_EXE" -mode=GenerateClangDatabase "-Project=$UPROJECT_WIN" "${PROJECT_NAME}Editor" Win64 Development \
	"-OutputDir=$(wslpath -w "$OUT_DIR")" >/dev/null

python3 "$PROJECT_ROOT/Tools/Scripts/gen_intellisense.py" "$UE_ROOT"
