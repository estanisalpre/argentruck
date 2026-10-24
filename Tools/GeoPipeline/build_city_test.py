"""build_city_test.py — la MANZANA DE PRUEBA del mapa L_Proto_Depot (D-065), con city_blocks.py.

Dos manzanas en la zona libre del oeste del mapa de prueba (al norte de la ruta, pasando la estación de X = -500 m):
una con casas y edificios y, al lado, una plaza; calles de 10 m alrededor y una calle que sale a la ruta.
Las coordenadas son las del mapa de prueba: x = X de Unreal (m), y = -Y de Unreal (x este, y norte, como las regiones).
Salida: SourceArt/Geo/_CityTest/city.json (+ preview_city.png para revisar). Lo arma en Unreal setup_city.py.
--grid N: PRUEBA DE CARGA (D-065): N x N manzanas (una plaza cada ~12) al oeste del mapa (centro en X = -2200 m, Y = 0),
  para medir el rendimiento de una ciudad entera -> SourceArt/Geo/_CityLoad/city.json (mapa L_Proto_CityLoad).
Ejemplo: Tools/GeoPipeline/run.sh build_city_test.py [--seed 7]      Tools/GeoPipeline/run.sh build_city_test.py --grid 15
"""
import argparse
import json
import os
import random
import sys

import matplotlib
from shapely.geometry import box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # run.sh corre con -I (sin la carpeta del script)
import city_blocks as cb  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT_DIR = os.path.join(cb.ROOT, "SourceArt", "Geo", "_CityTest")
LOAD_DIR = os.path.join(cb.ROOT, "SourceArt", "Geo", "_CityLoad")
LOAD_CENTER = (-2200.0, 0.0)   # centro de la grilla de carga (m de Unreal), al oeste del piso del mapa de prueba
STREET_Z = 0.03          # el piso del mapa de prueba está en 0; la ruta, en 0,02
GRID_M = 100.0           # de eje a eje de calle (la cuadra argentina)
STREET_M = 10.0          # de cordón a cordón


def u2r(X, Y):
    """Metros de Unreal (X, Y) -> metros "región" (x este, y norte)."""
    return X, -Y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--grid", type=int, default=0)
    args = ap.parse_args()
    style, catalog = cb.load_style(), cb.load_catalog()
    rng = random.Random(args.seed)
    out = cb.new_output()
    town = {}
    if args.grid > 0:
        load_grid(out, args.grid, rng, catalog, style, town)
        write(out, LOAD_DIR)
        return
    # Ejes de las calles en Unreal: X = -1000, -900, -800; Y = 60 y 160. Manzanas entre ellas.
    blocks = []
    for k, kind in enumerate(("built", "plaza")):
        X0 = -1000.0 + k * GRID_M
        x0, y1 = u2r(X0 + STREET_M / 2, 60.0 + STREET_M / 2)
        x1, y0 = u2r(X0 + GRID_M - STREET_M / 2, 160.0 - STREET_M / 2)
        poly = box(x0, y0, x1, y1)
        blocks.append(poly)
        cb.make_block(out, poly, kind, STREET_Z, rng, catalog, style, town)
    # Calles: el rectángulo de la grilla menos las manzanas, y una calle hasta la ruta (por X = -900).
    gx0, gy1 = u2r(-1000.0 - STREET_M / 2, 60.0 - STREET_M / 2)
    gx1, gy0 = u2r(-800.0 + STREET_M / 2, 160.0 + STREET_M / 2)
    ax0, ay1 = u2r(-900.0 - STREET_M / 2, 6.0)
    ax1, ay0 = u2r(-900.0 + STREET_M / 2, 60.0)
    streets = unary_union([box(gx0, gy0, gx1, gy1), box(ax0, ay0, ax1, ay1)]).difference(unary_union(blocks))
    cb.add_surface(out, "street", streets, STREET_Z, 0.0)
    # Dónde aparece el jugador al llegar con ArgenTruck.Mapa 2: en la calle que sale de la ruta, mirando a las manzanas.
    out["start"] = {"x": -900.0, "y": -40.0, "z": STREET_Z + 1.0, "yaw": 90.0}
    write(out, OUT_DIR)


def load_grid(out, n, rng, catalog, style, town):
    """N x N manzanas de 90 m con calles de 10 m (cuadras de 100 m), una plaza cada ~12 manzanas.
    Ejemplo: n = 15 -> 225 manzanas en 1,5 km x 1,5 km, como el centro de una ciudad de la provincia."""
    cx, cy = LOAD_CENTER
    X0, Y0 = cx - n * GRID_M / 2, cy - n * GRID_M / 2
    blocks = []
    for i in range(n):
        for j in range(n):
            kind = "plaza" if rng.random() < 1 / 12 else "built"
            x0, y1 = u2r(X0 + i * GRID_M + STREET_M / 2, Y0 + j * GRID_M + STREET_M / 2)
            x1, y0 = u2r(X0 + (i + 1) * GRID_M - STREET_M / 2, Y0 + (j + 1) * GRID_M - STREET_M / 2)
            poly = box(x0, y0, x1, y1)
            blocks.append(poly)
            cb.make_block(out, poly, kind, STREET_Z, rng, catalog, style, town)
    gx0, gy1 = u2r(X0 - STREET_M / 2, Y0 - STREET_M / 2)
    gx1, gy0 = u2r(X0 + n * GRID_M + STREET_M / 2, Y0 + n * GRID_M + STREET_M / 2)
    cb.add_surface(out, "street", box(gx0, gy0, gx1, gy1).difference(unary_union(blocks)), STREET_Z, 0.0)
    # El jugador aparece en la calle del medio, del lado sur (Y de Unreal más chico), mirando hacia la ciudad (+Y).
    out["start"] = {"x": cx + GRID_M / 2, "y": -(Y0 - 2.0), "z": STREET_Z + 1.0, "yaw": 90.0}
    out["grid"] = {"n": n, "center": [cx, cy], "spacing_m": GRID_M}


def write(out, folder):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "city.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    if len(out["props"]) < 500:
        preview(out, os.path.join(folder, "preview_city.png"))
    kinds = {}
    for p in out["props"]:
        kinds[p["m"]] = kinds.get(p["m"], 0) + 1
    print(f"CITYTEST_RESULT OK: {len(out['surfaces'])} superficies, {len(out['props'])} casas/edificios/muros "
          f"({len(kinds)} modelos distintos), {len(out['lamps'])} faroles, {len(out['trees'])} árboles")
    print("CITYTEST modelos: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items(), key=lambda i: -i[1])))


def preview(out, path):
    """Plano de control: superficies por color, casas como flechas de su frente, faroles y árboles."""
    colors = {"street": "#444444", "curb": "#bbbbbb", "lot": "#c9b27a", "park": "#6aa84f", "pit": "#6b4f2a",
              "sidewalk_0": "#9a9893", "sidewalk_1": "#d8d4cb", "sidewalk_2": "#e2cf8e", "sidewalk_3": "#d9a8a0", "sidewalk_4": "#b7735f"}
    fig, ax = plt.subplots(figsize=(14, 8), dpi=110)
    for s in out["surfaces"]:
        pts = s["pts"]
        t = s["tris"]
        for i in range(0, len(t), 3):
            tri = [pts[t[i]], pts[t[i + 1]], pts[t[i + 2]]]
            ax.fill([p[0] for p in tri], [p[1] for p in tri], color=colors[s["group"]], linewidth=0)
    import math
    for p in out["props"]:
        yaw = math.radians(p["yaw"])
        fx, fy = -math.sin(yaw), -math.cos(yaw)      # +Y de Unreal girado, de vuelta a x este / y norte
        ax.plot(p["x"], p["y"], "s", color="#c0392b" if p["m"] != "BRICK_WALL" else "#7f3f1f", ms=4)
        ax.arrow(p["x"], p["y"], fx * 3, fy * 3, head_width=1.0, color="k", linewidth=0.5)
        ax.text(p["x"] - fx * 5, p["y"] - fy * 5, p["m"].replace("BUILDING", "B").replace("HOUSE", "H"), fontsize=4, ha="center")
    ax.plot([l["x"] for l in out["lamps"]], [l["y"] for l in out["lamps"]], "o", color="#f1c40f", ms=4, mec="k")
    ax.plot([t["x"] for t in out["trees"]], [t["y"] for t in out["trees"]], "^", color="#1e7b34", ms=4)
    ax.set_aspect("equal")
    ax.set_title("Manzana de prueba (x este, y norte): casas = cuadrados rojos con flecha al frente, faroles amarillos, árboles verdes")
    fig.savefig(path, bbox_inches="tight")


if __name__ == "__main__":
    main()
