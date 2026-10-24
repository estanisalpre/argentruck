#!/usr/bin/env bash
# Mide el rendimiento de la ciudad de prueba de carga (bench_city.py, D-065) en L_Proto_CityLoad, de día y de noche.
# Uso: Tools/Scripts/bench_city.sh "etiqueta"   (editor cerrado). El mapa de carga no guarda partida, pero por las dudas
# se respalda Partida.sav (lo usa el mapa de prueba común). Resultado: líneas BENCHCITY y Saved/Bench/city.csv.
# Ejemplo: Tools/Scripts/bench_city.sh base ; (cambios) ; Tools/Scripts/bench_city.sh arboles_lod
# Con fotos de cada vista: SHOTS=true Tools/Scripts/bench_city.sh fotos -> Saved/Screenshots/CityLoad/
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
LABEL="${1:-sin_etiqueta}"
printf '{"label": "%s", "shots": %s}' "$LABEL" "${SHOTS:-false}" > Saved/bench_city_args.json
SAVE="Saved/SaveGames/Partida.sav"
BACKUP="Saved/SaveBackup/Partida_benchcity.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/bench_city.py --gui-tick >/dev/null 2>&1
if [ -f "$BACKUP" ]; then cp "$BACKUP" "$SAVE"; fi
rm -f Saved/bench_city_args.json
grep -E "BENCHCITY" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -10
