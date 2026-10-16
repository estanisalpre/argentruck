#!/usr/bin/env bash
# run.sh
# Corre un script del pipeline geográfico con su entorno de Python (uv crea e instala lo que
# falte la primera vez). El entorno vive en ~/.cache/argentruck-geo/venv (disco de WSL).
# Ejemplo: Tools/GeoPipeline/run.sh build_roads.py --region RN8
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
UV="${UV:-$HOME/.local/bin/uv}"
export UV_PROJECT_ENVIRONMENT="${GEO_CACHE:-$HOME/.cache/argentruck-geo}/venv"
SCRIPT="$1"; shift
exec "$UV" run -q --project "$HERE" python -I "$HERE/$SCRIPT" "$@"
