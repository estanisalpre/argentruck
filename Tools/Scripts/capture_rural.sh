#!/usr/bin/env bash
# Fotos y cuadros/s del CAMPO NUEVO (D-067) en L_BuenosAires: una ruta de la región en pleno campo (banquina de pasto,
# lotes), la vista desde 30 m sobre los lotes, la entrada a la ciudad por la ruta (sin edificios pegados a la ruta) y,
# si hay, una autovía desde arriba (sin pasto sobre el asfalto).
# Usa bench_city.py; respalda la partida de la provincia y la devuelve. Uso: Tools/Scripts/capture_rural.sh [región] [etiqueta]
# Ejemplo: Tools/Scripts/capture_rural.sh RN188 rural   -> Saved/Screenshots/CityLoad/rural_*.png
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
REGION="${1:-RN188}"
LABEL="${2:-rural}"
~/.local/bin/uv run -q --with numpy python - "$REGION" "$LABEL" <<'PY'
import json, math, sys
import numpy as np
region, label = sys.argv[1], sys.argv[2]
base = f"SourceArt/Geo/{region}"
segs = json.load(open(f"{base}/roadside.json", encoding="utf-8"))["segments"]
city = json.load(open(f"{base}/city.json", encoding="utf-8"))
towns = {t["name"]: t for t in json.load(open(f"{base}/towns.json", encoding="utf-8"))}
big = max(city["towns"], key=lambda t: t["props"])
cx, cy = towns[big["name"]]["xy"]
def far_enough(s, d0, d1):
    d = math.hypot((s[0] + s[2]) / 2 - cx, (s[1] + s[3]) / 2 - cy)
    return d0 < d < d1 and math.hypot(s[2] - s[0], s[3] - s[1]) > 20
rural = next(s for s in segs if far_enough(s, 9000, 14000))
entry = min((s for s in segs if far_enough(s, 1500, 4000)), key=lambda s: abs(math.hypot((s[0]+s[2])/2-cx, (s[1]+s[3])/2-cy) - 2500))
def view(s, back, height, side_look=False):
    x0, y0, x1, y1 = s[:4]
    L = math.hypot(x1 - x0, y1 - y0); dx, dy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -dy, dx
    ex, ey = x0 - nx * back, y0 - ny * back                 # back > 0: hacia la calzada
    if side_look:
        tx, ty = ex + nx * 200, ey + ny * 200
    else:
        tx, ty = ex + dx * 250, ey + dy * 250
    z = ground(ex, ey) + 0.12
    return [ex, -ey, z + height], [tx, -ty, z + max(height - 8, 0.5)]
TER = json.load(open(f"{base}/terrain.json", encoding="utf-8"))
grid = np.fromfile(f"{base}/{TER['file']}", dtype="<u2").reshape(TER["ny"], TER["nx"]).astype(float) * TER["scale_m"] + TER["base_m"]
def ground(x, y):
    """Alto del suelo (m) en (x, y) de la región (el más cercano de terrain.u16)."""
    c = int(min(max((x - TER["x0"]) / TER["spacing_m"], 0), TER["nx"] - 1))
    r = int(min(max((y - TER["y0"]) / TER["spacing_m"], 0), TER["ny"] - 1))
    return float(grid[r, c])
views = []
for name, s, back, h, side in (("ruta", rural, 4.0, 2.0, False), ("banquina", rural, 0.0, 1.1, False),
                               ("campo", rural, -5.0, 30.0, True), ("entrada", entry, 4.0, 2.5, False)):
    eye, tgt = view(s, back, h, side)
    views.append([name, 15.0, eye, tgt, 0.0])
# Autovía (dos manos separadas, D-067): desde 18 m sobre una mano, mirando hacia adelante y abajo (que no haya pasto
# sobre el asfalto, como en evidence_grass1).
roads = json.load(open(f"{base}/roads.json", encoding="utf-8"))["edges"]
dual = [e for e in roads if e["highway"] in ("trunk", "motorway") and e["oneway"] and len(e["xy"]) >= 2
        and math.hypot(e["xy"][0][0] - cx, e["xy"][0][1] - cy) > 6000]
if dual:
    e = max(dual, key=lambda e: math.hypot(e["xy"][-1][0] - e["xy"][0][0], e["xy"][-1][1] - e["xy"][0][1]))
    (x0, y0), (x1, y1) = e["xy"][0], e["xy"][-1]
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    z = ground(x0, y0) + 0.12
    views.append(["autovia", 15.0, [x0, -y0, z + 18.0], [x0 + (x1 - x0) / L * 60, -(y0 + (y1 - y0) / L * 60), z], 0.0])
json.dump({"label": label, "shots": True, "map": "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires", "views": views,
           "stream_s": 30.0, "settle_s": 12.0}, open("Saved/bench_city_args.json", "w", encoding="utf-8"))
print(f"vistas: ruta a {math.hypot((rural[0]+rural[2])/2-cx,(rural[1]+rural[3])/2-cy)/1000:.1f} km de {big['name']}, entrada a "
      f"{math.hypot((entry[0]+entry[2])/2-cx,(entry[1]+entry[3])/2-cy)/1000:.1f} km")
PY
SAVE="Saved/SaveGames/Partida_L_BuenosAires.sav"
BACKUP="Saved/SaveBackup/Partida_L_BuenosAires_rural.sav"
mkdir -p Saved/SaveBackup
[ -f "$SAVE" ] && cp "$SAVE" "$BACKUP"
Tools/Scripts/editor_python.sh Tools/EditorPython/bench_city.py --gui-tick >/dev/null 2>&1
[ -f "$BACKUP" ] && cp "$BACKUP" "$SAVE"
rm -f Saved/bench_city_args.json
grep -E "BENCHCITY" "Saved/Logs/$PROJECT_NAME.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | tail -6
