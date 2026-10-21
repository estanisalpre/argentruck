#!/usr/bin/env bash
# Capturas del HUD con Play real (capture_hud.py, D-063), respaldando y devolviendo la partida del usuario
# (la prueba arranca una partida nueva). Uso: Tools/Scripts/capture_hud.sh   (editor cerrado)
# Resultado: Saved/Screenshots/HUD/*.png y líneas HUDCAP en la salida.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
SAVE="Saved/SaveGames/Partida_L_BuenosAires.sav"
BACKUP="Saved/SaveBackup/Partida_L_BuenosAires_hud.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP" && rm "$SAVE"
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_hud.py --gui-tick >/dev/null 2>&1
rm -f "$SAVE"
[ -f "$BACKUP" ] && cp "$BACKUP" "$SAVE"
grep -E "HUDCAP" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -6
