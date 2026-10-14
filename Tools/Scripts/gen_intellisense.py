#!/usr/bin/env python3
"""Genera .vscode/c_cpp_properties.json para el IntelliSense de VS Code (extensión C/C++) en WSL.

Lee los archivos de respuesta (.rsp) que UnrealBuildTool produce para el módulo ArgenTruck y
convierte sus include paths y defines (rutas de Windows) a rutas de WSL (/mnt/c/...).
No se llama directamente: usar Tools/Scripts/gen_intellisense.sh, que antes regenera los .rsp.
"""
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UE_ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/mnt/c/Program Files/Epic Games/UE_5.8")
# Los .rsp usan rutas relativas al directorio de trabajo de UBT: Engine/Source.
UBT_WORKDIR = UE_ROOT / "Engine" / "Source"
BUILD_DIR = PROJECT_ROOT / "Intermediate/Build/Win64/x64/UnrealEditor/Development/ArgenTruck"


def to_wsl(path: str) -> str:
    path = path.strip().strip('"').replace("\\", "/")
    match = re.match(r"^([A-Za-z]):/(.*)$", path)
    if match:
        return f"/mnt/{match.group(1).lower()}/{match.group(2)}"
    return str((UBT_WORKDIR / path).resolve())


def main() -> int:
    shared_rsp = BUILD_DIR / "ArgenTruck.Shared.rsp"
    definitions = BUILD_DIR / "Definitions.h"
    if not shared_rsp.exists() or not definitions.exists():
        print(f"No se encontraron {shared_rsp.name} / {definitions.name}: ejecutá gen_intellisense.sh", file=sys.stderr)
        return 1

    include_paths, defines = [], []
    for line in shared_rsp.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith(("/I ", "/imsvc ")):
            path = to_wsl(line.split(" ", 1)[1])
            # UBT declara carpetas de código generado que pueden no existir; se omiten.
            if path not in include_paths and Path(path).is_dir():
                include_paths.append(path)
        elif line.startswith("/D"):
            defines.append(line[2:].strip('"'))

    # La raíz del módulo, por si UBT no la emite explícitamente (includes "Core/...").
    module_root = str(PROJECT_ROOT / "Source" / "ArgenTruck")
    if module_root not in include_paths:
        include_paths.insert(0, module_root)

    # Sin compilador consultable desde Linux: se declaran a mano las macros que MSVC
    # predefine y de las que dependen los headers del motor.
    defines += [
        "_WIN32", "_WIN64", "_M_X64=100", "_M_AMD64=100",
        "_MSC_VER=1944", "_MSC_FULL_VER=194435207", "_MSVC_LANG=202002L",
        "__INTELLISENSE__",
    ]

    config = {
        "configurations": [{
            "name": "ArgenTruck Win64 (WSL)",
            "includePath": include_paths,
            "defines": defines,
            "forcedInclude": [str(definitions)],
            "compilerPath": "",
            "cStandard": "c17",
            "cppStandard": "c++20",
            "intelliSenseMode": "windows-msvc-x64",
            "browse": {
                "path": [module_root],
                "limitSymbolsToIncludedHeaders": True,
            },
        }],
        "version": 4,
    }

    out = PROJECT_ROOT / ".vscode" / "c_cpp_properties.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(config, indent=4) + "\n", encoding="utf-8")
    print(f"{out} generado: {len(include_paths)} include paths, {len(defines)} defines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
