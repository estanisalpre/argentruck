#!/usr/bin/env bash
# Mide el rendimiento de JUNÍN (ciudad nueva, D-066) en L_BuenosAires con Play real: calle del centro, 35 m, aérea y
# manejando, de día y de noche (bench_city.py con las vistas de Junín). Respalda la partida de la provincia y la devuelve.
# Uso: Tools/Scripts/bench_junin.sh "etiqueta"  (editor cerrado). SHOTS=true para fotos (Saved/Screenshots/CityLoad/).
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
LABEL="${1:-junin}"
~/.local/bin/uv run -q python - "$LABEL" "${SHOTS:-false}" <<'PY'
import json, math, sys
label, shots = sys.argv[1], sys.argv[2] == "true"
city = json.load(open("SourceArt/Geo/RN188/city.json", encoding="utf-8"))
town = next(t for t in json.load(open("SourceArt/Geo/RN188/towns.json", encoding="utf-8")) if t["name"] == city["town"])
cx, cy = town["xy"]
lamp = min(city["lamps"], key=lambda l: (l["x"] - cx) ** 2 + (l["y"] - cy) ** 2)
yaw = math.radians(lamp["yaw"])
X, Y, Z = lamp["x"], -lamp["y"], lamp["z"]          # m de Unreal
fx, fy = -math.sin(yaw), math.cos(yaw)              # hacia la calle
dx, dy = math.cos(yaw), math.sin(yaw)               # a lo largo de la calle
eye = [X + fx * 4.0, Y + fy * 4.0, Z + 1.7]
far = [eye[0] + dx * 400, eye[1] + dy * 400, Z + 1.7]
C = [cx, -cy, Z]
views = []
for h in (15.0, 22.0):
    views += [["calle", h, eye, far, 0.0],
              ["alta", h, [C[0] - 260, C[1] - 260, Z + 35], C, 0.0],
              ["aerea", h, [C[0], C[1] - 1300, Z + 300], C, 0.0],
              ["manejando", h, eye, far, 50 / 3.6]]
json.dump({"label": label, "shots": shots, "map": "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires", "views": views, "stream_s": 25.0},
          open("Saved/bench_city_args.json", "w", encoding="utf-8"))
print(f"vistas de {city['town']}: calle junto al farol en ({X:.0f}, {Y:.0f}) m")
PY
SAVE="Saved/SaveGames/Partida_L_BuenosAires.sav"
BACKUP="Saved/SaveBackup/Partida_L_BuenosAires_benchjunin.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/bench_city.py --gui-tick >/dev/null 2>&1
[ -f "$BACKUP" ] && cp "$BACKUP" "$SAVE"
rm -f Saved/bench_city_args.json
grep -E "BENCHCITY" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -10
