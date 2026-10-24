"""build_roadside.py — la BANQUINA de las rutas de una región (D-067): una franja de pasto de 3 m a cada lado del asfalto,
donde el generador del campo planta pasto corto parejo y grupos de pasto alto (Saved/Previews/Grounds: grass_low, grass_tall).

Para cada camino que no es calle de pueblo (rutas, caminos asfaltados entre pueblos; no puentes ni túneles), la línea del
medio de la franja a cada lado: a medio ancho de la calzada (road_profiles.json, el mismo de las mallas) + 1,5 m. Afuera
de las MANZANAS de los pueblos (city.json de build_city.py: a menos de 5 m de un cordón hay vereda, no banquina; en el
corredor despejado de 200 m junto a la ruta sí hay banquina).
NUNCA SOBRE EL ASFALTO (pedido del usuario, evidence_grass1/2): se saca todo tramo de banquina que tenga calzada a menos de
1,5 m de su línea del medio, de CUALQUIER camino (la otra mano de una autovía, el cantero central angosto, los cruces y
las uniones). Ejemplo: autovía de dos manos -> cada mano tiene banquina solo de su lado de afuera.
ALTURA (las rutas en terraplén): cada tramo lleva el alto de la calzada (z) y del campo (zg) de su camino en las dos
puntas, y hacia qué lado está el campo; el generador pone cada mata sobre el talud (1:3) según su distancia al borde.
Salida: SourceArt/Geo/<región>/roadside.json {"width_m": 3, "segments": [[x0, y0, x1, y1, z0, z1, zg0, zg1, afuera], ...]}
(m, x este / y norte; afuera = +1 si el campo está a la izquierda del tramo, -1 a la derecha).
La importa field_tools.prepare_region (UGeoImportLibrary.import_roadside) en el mapa de zonas de la región.
Se corre después de build_city.py. Ejemplo: Tools/GeoPipeline/run.sh build_roadside.py --region rn188_junin_lincoln
"""
import argparse
import json
import os
import sys

import numpy as np
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # run.sh corre con -I
import build_towns as bt  # noqa: E402

WIDTH_M = 3.0
SKIP = {"residential", "living_street", "service", "track", "path", "footway", "cycleway", "pedestrian", "steps"}


def log(msg):
    print(msg, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="rn188_junin_lincoln")
    args = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8"))
    out_dir = os.path.join(bt.ROOT, "SourceArt", "Geo", cfg["id"])
    roads = json.load(open(os.path.join(out_dir, "roads.json"), encoding="utf-8"))
    profiles = bt.load_profiles()
    city = None
    city_path = os.path.join(out_dir, "city.json")
    if os.path.isfile(city_path):
        parts = [Polygon(r).buffer(0) for r in json.load(open(city_path, encoding="utf-8")).get("blocks", []) if len(r) >= 4]   # buffer(0): repara contornos que se cruzan
        city = unary_union(parts).buffer(5.0) if parts else None
    # Toda la calzada (cada camino con su medio ancho): la banquina no puede tener asfalto a menos de su medio ancho.
    from shapely import STRtree
    edges = [e for e in roads["edges"] if len(e["xy"]) >= 2]
    lines = [LineString(e["xy"]) for e in edges]
    halfw = [bt.road_half_width(e, profiles) for e in edges]
    tree = STRtree(lines)
    clear = WIDTH_M / 2 - 0.05     # 1,45 m: la propia calzada queda justo afuera (la banquina está a 1,5 m)
    removed_km = 0.0
    segs, km = [], 0.0
    for e in roads["edges"]:
        if e["highway"] in SKIP or e.get("bridge") or e.get("tunnel") or len(e["xy"]) < 2:
            continue
        line = LineString(e["xy"])
        off = bt.road_half_width(e, profiles) + WIDTH_M / 2
        # Alto de la calzada y del campo a lo largo del camino (por distancia desde la punta).
        along = [0.0]
        for a, b in zip(e["xy"], e["xy"][1:]):
            along.append(along[-1] + ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5)
        zs = e.get("z") or [0.0] * len(e["xy"])
        zgs = e.get("zg") or zs

        def heights(pt):
            d = line.project(Point(pt))
            return float(np.interp(d, along, zs)), float(np.interp(d, along, zgs))
        for side in (off, -off):
            shoulder = line.offset_curve(side, quad_segs=2, join_style=2)
            if shoulder.is_empty:
                continue
            if city is not None:
                shoulder = shoulder.difference(city)
            if not shoulder.is_empty:
                near = tree.query(shoulder.buffer(30.0))
                asphalt = unary_union([lines[i].buffer(halfw[i] + clear, cap_style=2) for i in near])
                before = shoulder.length
                shoulder = shoulder.difference(asphalt)
                removed_km += (before - shoulder.length) / 1000.0
            for part in getattr(shoulder, "geoms", [shoulder]):
                if part.geom_type != "LineString" or part.length < 2.0:
                    continue
                c = list(part.coords)
                km += part.length / 1000.0
                for a, b in zip(c, c[1:]):
                    L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
                    if L < 0.05:
                        continue
                    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                    nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L          # a la izquierda del tramo
                    out = 1 if line.distance(Point(mx + nx, my + ny)) > line.distance(Point(mx - nx, my - ny)) else -1
                    za, zga = heights(a)
                    zb, zgb = heights(b)
                    segs.append([round(a[0], 2), round(a[1], 2), round(b[0], 2), round(b[1], 2),
                                 round(za, 2), round(zb, 2), round(zga, 2), round(zgb, 2), out])
    with open(os.path.join(out_dir, "roadside.json"), "w", encoding="utf-8") as f:
        json.dump({"width_m": WIDTH_M, "slope_ratio": 3.0,
                   "format": "tramos [x0, y0, x1, y1, z0, z1, zg0, zg1, afuera] (m, x este / y norte; z calzada, zg campo; "
                             "afuera = +1 campo a la izquierda): línea del medio de la banquina",
                   "segments": segs}, f, separators=(",", ":"))
    log(f"ROADSIDE_RESULT OK: {cfg['id']} {len(segs)} tramos, {km:.0f} km de banquina (de {WIDTH_M:.0f} m; {removed_km:.0f} km sacados por "
        f"tener asfalto cerca: otra mano, canteros, cruces) -> roadside.json")


if __name__ == "__main__":
    main()
