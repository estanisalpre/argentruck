#!/usr/bin/env bash
# Capturas de la manzana de prueba con Play real (capture_city.py, D-065) en L_Proto_Depot. Respalda la partida de ese mapa
# (Partida.sav) antes y la devuelve después (al terminar Play el juego guarda). Uso: Tools/Scripts/capture_city.sh (editor cerrado)
# Resultado: Saved/Screenshots/City/*.png y líneas CITYCAP (faroles y luces en cada captura).
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
SAVE="Saved/SaveGames/Partida.sav"
BACKUP="Saved/SaveBackup/Partida_city.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_city.py --gui-tick >/dev/null 2>&1
if [ -f "$BACKUP" ]; then cp "$BACKUP" "$SAVE"; else rm -f "$SAVE"; fi
grep -E "CITYCAP|Failed to compile" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -16
