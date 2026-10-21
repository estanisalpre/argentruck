#!/usr/bin/env bash
# Capturas del menú con Play real (capture_menu.py, D-064), con la partida del usuario: la respalda antes y la
# devuelve después (al terminar Play el juego guarda). Uso: Tools/Scripts/capture_menu.sh   (editor cerrado)
# Resultado: Saved/Screenshots/Menu/*.png y líneas MENUCAP.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
SAVE="Saved/SaveGames/Partida_L_BuenosAires.sav"
BACKUP="Saved/SaveBackup/Partida_L_BuenosAires_menu.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_menu.py --gui-tick >/dev/null 2>&1
[ -f "$BACKUP" ] && cp "$BACKUP" "$SAVE"
grep -E "MENUCAP" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -10
