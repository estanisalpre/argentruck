#!/usr/bin/env bash
# Prueba del guardado (simulate_save.py) sin perder la partida real: respalda
# Saved/SaveGames/Partida.sav, corre la prueba y lo deja como estaba.
# Uso: Tools/Scripts/test_save.sh
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SAVE="$ROOT/Saved/SaveGames/Partida.sav"
BACKUP="$ROOT/Saved/SaveGames/Partida.sav.respaldo-prueba"
[ -f "$SAVE" ] && mv "$SAVE" "$BACKUP"
"$ROOT/Tools/Scripts/editor_python.sh" "$ROOT/Tools/EditorPython/simulate_save.py" --gui-tick >/dev/null 2>&1
grep -E "SAVETEST|Partida (guardada|cargada)" "$ROOT/Saved/Logs/ArgenTruck.log" | sed 's/.*\]Log/Log/'
rm -f "$SAVE"
[ -f "$BACKUP" ] && mv "$BACKUP" "$SAVE"
exit 0
