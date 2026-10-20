"""build_water.py
El AGUA de una región (D-051): lagunas, lagos y represas (áreas de OSM) y ríos, arroyos y canales
(líneas de OSM con un ancho según el tipo), con la altura del agua sacada del relieve.
Se corre después de build_terrain.py (usa terrain.json para las alturas y las celdas propias).

Ejemplo:
  Tools/GeoPipeline/run.sh build_water.py --region rn188_junin_lincoln
  -> SourceArt/Geo/RN188/water.json
     {"lakes":  [{"name", "kind", "z", "pts": [[x, y]...], "tris": [i...]}],
      "rivers": [{"name", "kind", "width_m", "xy": [[x, y]...], "z": [...]}]}
Ejemplo de laguna: la de Gómez (Junín) -> un polígono triangulado a la altura del agua (la del
relieve en sus orillas, que el modelo de Copernicus da plana sobre el agua).

Qué entra:
  - Áreas: natural=water (laguna, lago, estanque), landuse=reservoir, waterway=riverbank.
    Más chicas que MIN_LAKE_M2: no (charcos de OSM).
  - Líneas: waterway=river (30 m de ancho si OSM no lo dice), canal (10 m), stream (4 m),
    drain/ditch (2 m). Un río que ya está dibujado como área (riverbank) no se duplica.
  - Solo dentro de las celdas de detalle de la región (como el campo): lo lejano lo da el horizonte.
Agua de OSM: © colaboradores de OpenStreetMap (ODbL).
"""
import argparse
import json
import os
import re
import time

import mapbox_earcut
import numpy as np
import osmium
from pyproj import Proj
from shapely import wkb
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.environ.get("GEO_CACHE", os.path.expanduser("~/.cache/argentruck-geo"))

MIN_LAKE_M2 = 400.0          # áreas de agua más chicas: no
LAKE_SIMPLIFY_M = 2.0        # orilla simplificada (menos triángulos, no se nota)
RIVER_STEP_M = 25.0          # un punto del río cada esto (para seguir el relieve)
RIVER_ABOVE_M = 0.05         # los ríos, apenas arriba del suelo (si van más alto se ven "flotando")
LAKE_BELOW_SHORE_M = 0.05    # la laguna, a la altura de su orilla MÁS BAJA menos esto: el borde toca el piso
LAKE_DEPTH_M = 3.0           # el suelo se hunde esto debajo del agua (no se ve el campo bajo el agua)
LAKE_SPILL_M = 20.0          # el agua se dibuja 20 m más grande que la laguna: su borde queda ESCONDIDO bajo
                             # el suelo de la orilla (más alto que el agua), así nunca se ve "flotando" y las
                             # lagunas angostas no quedan tapadas por el pasto (D-054). El suelo se hunde
                             # solo ADENTRO de la laguna (todos sus puntos), nunca afuera.
# MVP (D-054): solo ríos y canales; arroyos, desagües y zanjas (2-4 m) casi no se ven y eran la
# mayoría de los tramos.
WIDTH_M = {"river": 30.0, "canal": 10.0}


def log(msg):
    print(msg, flush=True)


def load_ground(out_dir):
    """Alto del suelo (m) en (x, y), bilineal sobre el relieve ORIGINAL (sin las lagunas hundidas:
    terrain_dry.u16, la copia que guarda la primera corrida). Devuelve (cabecera, función, grilla cruda)."""
    with open(os.path.join(out_dir, "terrain.json"), encoding="utf-8") as f:
        h = json.load(f)
    dry = os.path.join(out_dir, "terrain_dry.u16")
    src = dry if os.path.isfile(dry) else os.path.join(out_dir, h["file"])
    raw = np.fromfile(src, dtype="<u2").reshape(h["ny"], h["nx"])
    if not os.path.isfile(dry):
        raw.tofile(dry)   # copia del relieve seco: así correr esto dos veces no hunde dos veces
    grid = raw.astype(np.float64)
    grid = h["base_m"] + grid * h["scale_m"]

    def at(x, y):
        fx = np.clip((np.asarray(x, dtype=np.float64) - h["x0"]) / h["spacing_m"], 0, h["nx"] - 1.001)
        fy = np.clip((np.asarray(y, dtype=np.float64) - h["y0"]) / h["spacing_m"], 0, h["ny"] - 1.001)
        x0 = np.floor(fx).astype(int)
        y0 = np.floor(fy).astype(int)
        tx, ty = fx - x0, fy - y0
        a = grid[y0, x0] * (1 - tx) + grid[y0, x0 + 1] * tx
        b = grid[y0 + 1, x0] * (1 - tx) + grid[y0 + 1, x0 + 1] * tx
        return a * (1 - ty) + b * ty
    return h, at, raw


def read_water(pbf, bbox, to_xy):
    """Áreas y líneas de agua de OSM dentro de bbox (grados). Devuelve (áreas, líneas)."""
    west, south, east, north = bbox
    areas, lines = [], []
    factory = osmium.geom.WKBFactory()
    keys = osmium.filter.KeyFilter("natural", "waterway", "landuse", "water")
    for obj in osmium.FileProcessor(pbf).with_areas(keys).with_filter(keys):
        tags = obj.tags
        is_area_tag = tags.get("natural") == "water" or tags.get("landuse") == "reservoir" or tags.get("waterway") == "riverbank"
        try:
            if obj.is_area() and is_area_tag:
                geom = wkb.loads(factory.create_multipolygon(obj), hex=True)
                lon, lat = geom.representative_point().coords[0]
                if not (west < lon < east and south < lat < north):
                    continue
                for poly in getattr(geom, "geoms", [geom]):
                    p = Polygon([to_xy(*c) for c in poly.exterior.coords], [[to_xy(*c) for c in r.coords] for r in poly.interiors])
                    if p.is_valid and p.area >= MIN_LAKE_M2:
                        areas.append((p, tags.get("name", ""), tags.get("water", tags.get("natural", "water"))))
            elif obj.is_way() and tags.get("waterway") in WIDTH_M:
                coords = [(n.lon, n.lat) for n in obj.nodes]
                if not any(west < lo < east and south < la < north for lo, la in coords):
                    continue
                width = WIDTH_M[tags["waterway"]]
                try:
                    width = float(tags.get("width", "").replace("m", "").strip() or width)
                except ValueError:
                    pass
                lines.append((LineString([to_xy(*c) for c in coords]), tags.get("name", ""), tags["waterway"], width))
        except (osmium.InvalidLocationError, RuntimeError, ValueError):
            continue
    return areas, lines


def densify(line, step):
    n = max(2, int(line.length / step) + 1)
    return [line.interpolate(i / (n - 1), normalized=True).coords[0] for i in range(n)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="rn8_pilar_pergamino")
    args = parser.parse_args()
    t0 = time.time()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", cfg["id"])
    with open(os.path.join(out_dir, "region.json"), encoding="utf-8") as f:
        region = json.load(f)
    terrain, ground, raw = load_ground(out_dir)
    p = region["projection"]
    proj = Proj(proj="tmerc", lat_0=p["lat_0"], lon_0=p["lon_0"], k=p.get("k", 1.0), ellps="WGS84")
    ox, oy = p["origin_easting_m"], p["origin_northing_m"]

    def to_xy(lon, lat):
        x, y = proj(lon, lat)
        return (x - ox, y - oy)

    # Zona de trabajo: las celdas de detalle de la región (unidas) y su caja en grados.
    cell = terrain["detail_cell_m"]
    own = unary_union([box(cx * cell, cy * cell, (cx + 1) * cell, (cy + 1) * cell) for cx, cy in terrain["detail_cells"]])
    minx, miny, maxx, maxy = own.bounds
    corners = [proj(x + ox, y + oy, inverse=True) for x, y in ((minx, miny), (maxx, maxy), (minx, maxy), (maxx, miny))]
    bbox = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
    pbf = os.path.join(CACHE, f"argentina-{cfg['osm_date']}.osm.pbf")
    areas, lines = read_water(pbf, bbox, to_xy)
    log(f"OSM: {len(areas)} áreas de agua y {len(lines)} cursos en la caja de la región ({time.time() - t0:.0f} s)")

    lakes = []
    water_union = []
    carve_polys = []   # lagunas tal cual (para hundir el suelo); las mallas van 20 m más grandes
    for poly, name, kind in areas:
        clipped = poly.intersection(own).simplify(LAKE_SIMPLIFY_M)
        for part in getattr(clipped, "geoms", [clipped]):
            if part.geom_type != "Polygon" or part.area < MIN_LAKE_M2:
                continue
            water_union.append(part)
            ring = np.asarray(part.exterior.coords)
            carve_polys.append(part)
            shown = part.buffer(LAKE_SPILL_M).intersection(own).simplify(LAKE_SIMPLIFY_M)
            shown = max(getattr(shown, "geoms", [shown]), key=lambda g: g.area) if not shown.is_empty else part
            if shown.geom_type != "Polygon":
                shown = part
            # Altura del agua: la orilla más baja (percentil 2, por si hay un punto raro) menos 5 cm.
            # Así el agua nunca queda por encima del suelo de alrededor (no "flota").
            z = float(np.percentile(ground(ring[:, 0], ring[:, 1]), 2)) - LAKE_BELOW_SHORE_M
            rings = [list(shown.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in shown.interiors]
            pts = np.array([q for r in rings for q in r], dtype=np.float64)
            ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
            tris = mapbox_earcut.triangulate_float64(pts, ends)
            lakes.append({"name": name, "kind": kind, "z": round(z, 2),
                          "pts": [[round(a, 2), round(b, 2)] for a, b in pts], "tris": [int(i) for i in tris]})
    drawn = unary_union(water_union) if water_union else None

    # Suelo hundido bajo las lagunas: cada punto del relieve ADENTRO de una laguna baja a la altura
    # del agua menos LAKE_DEPTH_M. Afuera no se toca: el agua (dibujada 20 m más grande) termina
    # escondida bajo el suelo de la orilla. Ejemplo: laguna de Gómez a 74,0 m -> su fondo a 71,0 m.
    carved = raw.copy()
    from matplotlib.path import Path
    sp, x0, y0 = terrain["spacing_m"], terrain["x0"], terrain["y0"]
    n_carved = 0
    for lake, poly in zip(lakes, carve_polys):
        grown = poly
        minx, miny, maxx, maxy = grown.bounds
        c0, c1 = max(0, int((minx - x0) / sp)), min(terrain["nx"] - 1, int((maxx - x0) / sp) + 1)
        r0, r1 = max(0, int((miny - y0) / sp)), min(terrain["ny"] - 1, int((maxy - y0) / sp) + 1)
        if c1 < c0 or r1 < r0:
            continue
        cc, rr = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
        pts = np.column_stack([x0 + cc.ravel() * sp, y0 + rr.ravel() * sp])
        rings = [grown] if grown.geom_type == "Polygon" else list(grown.geoms)
        inside = np.zeros(len(pts), dtype=bool)
        for ring in rings:
            inside |= Path(np.asarray(ring.exterior.coords)).contains_points(pts)
        bottom = int(round((lake["z"] - LAKE_DEPTH_M - terrain["base_m"]) / terrain["scale_m"]))
        rows, cols = rr.ravel()[inside], cc.ravel()[inside]
        carved[rows, cols] = np.minimum(carved[rows, cols], max(0, bottom))
        n_carved += int(inside.sum())
    carved.tofile(os.path.join(out_dir, terrain["file"]))
    log(f"relieve: {n_carved} puntos hundidos bajo las lagunas")

    rivers = []
    for line, name, kind, width in lines:
        clipped = line.intersection(own)
        if drawn is not None:
            clipped = clipped.difference(drawn.buffer(1.0))   # ya está como área (riverbank / laguna)
        for part in getattr(clipped, "geoms", [clipped]):
            if part.geom_type != "LineString" or part.length < width * 2:
                continue
            xy = densify(part, RIVER_STEP_M)
            arr = np.asarray(xy)
            z = ground(arr[:, 0], arr[:, 1]) + RIVER_ABOVE_M
            rivers.append({"name": name, "kind": kind, "width_m": width,
                           "xy": [[round(a, 2), round(b, 2)] for a, b in xy], "z": [round(float(v), 2) for v in z]})

    with open(os.path.join(out_dir, "water.json"), "w", encoding="utf-8") as f:
        json.dump({"lakes": lakes, "rivers": rivers, "attribution": "Agua: © colaboradores de OpenStreetMap (ODbL)"}, f)
    km = sum(LineString(r["xy"]).length for r in rivers) / 1000.0
    big = sorted(((Polygon(l["pts"]).area, l["name"]) for l in lakes), reverse=True)[:5]
    log(f"agua: {len(lakes)} lagunas/lagos, {len(rivers)} tramos de ríos y arroyos ({km:.0f} km); "
        f"más grandes: {[(n or 's/n', round(a / 10000)) for a, n in big]} ha")
    report = os.path.join(out_dir, "report.md")
    text = open(report, encoding="utf-8").read() if os.path.isfile(report) else ""
    text = re.sub(r"\n## Agua \(build_water\.py\).*?(?=\n## |\Z)", "", text, flags=re.S).rstrip("\n") + "\n"
    text += (f"\n## Agua (build_water.py)\n\n- {len(lakes)} lagunas, lagos y represas; {len(rivers)} tramos de ríos, "
             f"arroyos y canales ({km:.0f} km).\n- Más grandes: " + ", ".join(f"{n or 'sin nombre'} ({a / 10000:.0f} ha)" for a, n in big) + "\n")
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)
    log(f"listo en {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
