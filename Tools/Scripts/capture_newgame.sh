#!/usr/bin/env bash
# Prueba de "Nueva partida" con Play real (capture_newgame.py, D-069). La prueba EMPIEZA UNA PARTIDA NUEVA: antes se
# respalda la del usuario y al final se la devuelve (y se borran los respaldos que creó la prueba).
# Uso: Tools/Scripts/capture_newgame.sh   (editor cerrado)
# Resultado: Saved/Screenshots/NewGame/*.png y líneas NEWGAMECAP / "Partida nueva" del log.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
SAVE="Saved/SaveGames/Partida_L_BuenosAires.sav"
BACKUP="Saved/SaveBackup/Partida_L_BuenosAires_newgame.sav"
MARK="Saved/SaveBackup/.newgame_mark"
mkdir -p Saved/SaveBackup
touch "$MARK"
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_newgame.py --gui-tick >/dev/null 2>&1
[ -f "$BACKUP" ] && cp "$BACKUP" "$SAVE"
# Los respaldos que hizo la prueba (copias de la partida del usuario, que ya se devolvió): fuera.
[ -d Saved/SaveGames/Respaldos ] && find Saved/SaveGames/Respaldos -name "*.sav" -newer "$MARK" -print -delete
rm -f "$MARK"
grep -E "NEWGAMECAP|Nueva partida|Partida nueva|Partida guardada" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -14
