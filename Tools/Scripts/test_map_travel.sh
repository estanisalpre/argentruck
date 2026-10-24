#!/usr/bin/env bash
# Prueba de ArgenTruck.Mapa con Play real y el menú (test_map_travel.py, D-065). Respalda Partida.sav (el mapa de prueba la
# guarda al viajar) y la devuelve. Uso: Tools/Scripts/test_map_travel.sh (editor cerrado). Resultado: líneas TRAVEL.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
SAVE="Saved/SaveGames/Partida.sav"
BACKUP="Saved/SaveBackup/Partida_travel.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/test_map_travel.py --gui-tick >/dev/null 2>&1
if [ -f "$BACKUP" ]; then cp "$BACKUP" "$SAVE"; else rm -f "$SAVE"; fi
grep -E "TRAVEL|Viajando" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -10
