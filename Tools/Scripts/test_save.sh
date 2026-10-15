#!/usr/bin/env bash
# Corre una prueba con Play real (por defecto simulate_save.py) sin perder la partida real:
# respalda Saved/SaveGames/Partida.sav, corre la prueba (que empieza SIN partida) y la deja
# como estaba.
# Uso: Tools/Scripts/test_save.sh [Tools/EditorPython/simulate_xxx.py] [PATRÓN_DEL_LOG]
# Ejemplo: Tools/Scripts/test_save.sh Tools/EditorPython/simulate_needs.py NEEDS
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SCRIPT="${1:-$ROOT/Tools/EditorPython/simulate_save.py}"
PATTERN="${2:-SAVETEST|Partida (guardada|cargada)}"
SAVE="$ROOT/Saved/SaveGames/Partida.sav"
BACKUP="$ROOT/Saved/SaveGames/Partida.sav.respaldo-prueba"
[ -f "$SAVE" ] && mv "$SAVE" "$BACKUP"
"$ROOT/Tools/Scripts/editor_python.sh" "$SCRIPT" --gui-tick >/dev/null 2>&1
grep -E "$PATTERN" "$ROOT/Saved/Logs/ArgenTruck.log" | sed 's/.*\]Log/Log/'
rm -f "$SAVE"
[ -f "$BACKUP" ] && mv "$BACKUP" "$SAVE"
exit 0
