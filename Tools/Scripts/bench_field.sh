#!/usr/bin/env bash
# Mide el rendimiento del campo (bench_field.py, D-060) con Play real, respaldando y devolviendo
# la partida del usuario. Uso: Tools/Scripts/bench_field.sh "etiqueta" ["comando de consola" ...]
# Ejemplo: Tools/Scripts/bench_field.sh "sin campo" "ArgenTruck.Campo 0"
# Requiere el editor cerrado. Resultado: líneas BENCH en la salida.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
SAVE="Saved/SaveGames/Partida_L_BuenosAires.sav"
BACKUP="Saved/SaveBackup/Partida_L_BuenosAires_bench.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP" && rm "$SAVE"   # partida nueva: el chofer a pie
LABEL="${1:-sin etiqueta}"; shift || true
python3 -c 'import json,os,sys; json.dump({"label": sys.argv[1], "commands": sys.argv[2:], "csv": os.environ.get("BENCH_CSV") == "1"}, open("Saved/bench_args.json", "w"))' "$LABEL" "$@"
Tools/Scripts/editor_python.sh Tools/EditorPython/bench_field.py --gui-tick >/dev/null 2>&1
rm -f "$SAVE"
[ -f "$BACKUP" ] && cp "$BACKUP" "$SAVE"
grep -E "BENCH" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | grep -v "Display:" | tail -4
