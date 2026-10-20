"""build_fuel.py
Estaciones de servicio de una región (D-059): dónde están en la realidad (OpenStreetMap,
amenity=fuel) y cuál de las 9 estaciones del juego (D-056, CPF / Maxion / Bhell) va en cada lugar.
La marca real NO importa: solo la posición. El modelo se sortea por estación (siempre el mismo para
la misma estación de OSM) entre los que ENTRAN en el lugar, así quedan variadas.

Ejemplo:
  Tools/GeoPipeline/run.sh build_fuel.py --region rn7_lujan_junin
  -> SourceArt/Geo/RN7/fuel.json   estaciones: modelo, posición (m), altura, giro para Unreal y el lote
     y una sección "Estaciones de servicio" en report.md (cuántas hay en OSM, cuántas se pusieron y
     por qué no entraron las otras).
Se corre después de build_water.py y ANTES de build_fields.py (que saca alambrados y plantas de
adentro de los lotes). Unreal las coloca en la etapa "fuel" de setup_region.py.

Cómo se ubica cada una (como en la realidad: el frente del lote contra la ruta):
  1. El tramo de ruta más cercano (autopista a terciaria, a menos de MAX_ROAD_DIST_M del punto de OSM).
  2. El frente del lote va al borde de la calzada (más FRONT_GAP_M), del lado donde está la estación,
     alineado con la ruta. El lote se mete hacia adentro (los lotes miden de 90 x 66 a 140 x 80 m).
  3. Se prueban los 9 modelos en un orden sorteado (y cada uno corrido hasta 60 m a lo largo de la
     ruta: muchas estaciones están justo en un cruce con un camino) y queda el primero que:
     - no pisa otra calle o ruta, manzanas, edificios ni casas de los pueblos, ni agua, ni otro lote;
     - tiene el suelo por debajo del playón (que va a la altura de la ruta) y a no más de
       MAX_DROP_M (el faldón del playón tapa hasta 2,5 m: la ruta suele ir sobre un terraplén).
  Si ninguno entra (típico de las estaciones de esquina en las ciudades), esa estación no se pone.
"""
import argparse
import json
import math
import os
import random
import re
import time

import numpy as np
import osmium
from pyproj import Proj
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
import sys  # noqa: E402
sys.path.insert(0, HERE)
from build_fields import half_width, load_profiles, profile_of  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.environ.get("GEO_CACHE", os.path.expanduser("~/.cache/argentruck-geo"))
STATIONS_JSON = os.path.join(ROOT, "Tools", "Blender", "gas_stations.json")

FRONT_ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary"}   # rutas donde puede dar el frente
MAX_ROAD_DIST_M = 150.0   # el punto de OSM, a lo sumo a esto del eje de la ruta
FRONT_GAP_M = 2.0         # del borde de la calzada al frente del lote (banquina)
ROAD_CLEAR_M = 1.0        # las otras calles: su calzada más esto no puede entrar al lote
HOUSE_CLEAR_M = 3.0       # ni casas ni edificios a menos de esto del lote
MAX_RISE_M = 0.25         # el suelo puede asomar a lo sumo esto sobre el playón
MAX_DROP_M = 2.4          # y bajar a lo sumo esto (faldón de 2,5 m)
LOT_GAP_M = 20.0          # entre dos lotes
SLIDES_M = (0.0, 15.0, -15.0, 30.0, -30.0, 45.0, -45.0, 60.0, -60.0)   # corrimientos a lo largo de la ruta
GROUND_STEP_M = 8.0       # cada cuánto se mira el suelo dentro del lote
BA_BBOX = (-63.4, -41.1, -56.6, -33.2)   # provincia de Buenos Aires (para el informe)


def log(msg):
    print(msg, flush=True)


def read_fuel(pbf):
    """Todas las estaciones de servicio de OSM de la Argentina: [(id, lon, lat, nombre, marca)].
    Se leen una vez del .pbf y quedan en el caché (tarda ~1 min)."""
    cache = os.path.join(CACHE, os.path.basename(pbf).replace(".osm.pbf", "") + "-fuel.json")
    if os.path.isfile(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    out = []
    for obj in osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.TagFilter(("amenity", "fuel"))):
        tags = obj.tags
        try:
            if obj.is_node():
                lon, lat = obj.location.lon, obj.location.lat
                oid = f"n{obj.id}"
            elif obj.is_way():
                pts = [(n.lon, n.lat) for n in obj.nodes if n.location.valid()]
                if not pts:
                    continue
                lon, lat = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
                oid = f"w{obj.id}"
            else:
                continue
        except (osmium.InvalidLocationError, RuntimeError, ValueError):
            continue
        out.append([oid, lon, lat, tags.get("name", ""), tags.get("brand", tags.get("operator", ""))])
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(out, f)
    return out


def load_terrain(out_dir):
    """Alto del suelo (m) en (x, y), bilineal (el mismo relieve que las mallas del terreno)."""
    with open(os.path.join(out_dir, "terrain.json"), encoding="utf-8") as f:
        h = json.load(f)
    grid = h["base_m"] + np.fromfile(os.path.join(out_dir, h["file"]), dtype="<u2").reshape(h["ny"], h["nx"]).astype(np.float64) * h["scale_m"]

    def at(x, y):
        fx = np.clip((np.asarray(x, dtype=np.float64) - h["x0"]) / h["spacing_m"], 0, h["nx"] - 1.001)
        fy = np.clip((np.asarray(y, dtype=np.float64) - h["y0"]) / h["spacing_m"], 0, h["ny"] - 1.001)
        x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
        tx, ty = fx - x0, fy - y0
        a = grid[y0, x0] * (1 - tx) + grid[y0, x0 + 1] * tx
        b = grid[y0 + 1, x0] * (1 - tx) + grid[y0 + 1, x0 + 1] * tx
        return a * (1 - ty) + b * ty
    return h, at


def lot_polygon(origin, t, n, w, d):
    """Rectángulo del lote: frente de ancho w centrado en origin a lo largo de t, fondo d hacia n."""
    ox, oy = origin
    pts = []
    for u, v in ((-w / 2, 0.0), (w / 2, 0.0), (w / 2, d), (-w / 2, d)):
        pts.append((ox + t[0] * u + n[0] * v, oy + t[1] * u + n[1] * v))
    return Polygon(pts)


def nearest_on_edge(edge, p):
    """Punto más cercano de la polilínea del tramo a p: (distancia, punto, dirección, altura)."""
    xy = np.asarray(edge["xy"], dtype=np.float64)
    a, b = xy[:-1], xy[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-9)
    s = np.clip(((p - a) * ab).sum(1) / L2, 0.0, 1.0)
    q = a + ab * s[:, None]
    dist = np.hypot(*(q - p).T)
    i = int(np.argmin(dist))
    z = edge.get("z")
    zq = z[i] + (z[i + 1] - z[i]) * s[i] if z else None
    seg = ab[i] / math.sqrt(L2[i])
    return float(dist[i]), q[i], seg, zq


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="rn188_junin_lincoln")
    args = parser.parse_args()
    t0 = time.time()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", cfg["id"])
    load = lambda name: json.load(open(os.path.join(out_dir, name), encoding="utf-8"))
    region, roads, towns = load("region.json"), load("roads.json"), load("towns_geom.json")
    terrain, ground = load_terrain(out_dir)
    with open(STATIONS_JSON, encoding="utf-8") as f:
        variants = [(v["id"], v["lot"][0], v["lot"][1]) for v in json.load(f)["variants"]]
    p = region["projection"]
    proj = Proj(proj="tmerc", lat_0=p["lat_0"], lon_0=p["lon_0"], k=p.get("k", 1.0), ellps="WGS84")
    ox, oy = p["origin_easting_m"], p["origin_northing_m"]

    def to_xy(lon, lat):
        x, y = proj(lon, lat)
        return x - ox, y - oy

    # Estaciones de OSM: de toda la Argentina (caché) a las que caen en las celdas de ESTA región.
    pbf = os.path.join(CACHE, f"argentina-{cfg['osm_date']}.osm.pbf")
    fuel = read_fuel(pbf)
    in_ba = sum(1 for _, lon, lat, _, _ in fuel if BA_BBOX[0] < lon < BA_BBOX[2] and BA_BBOX[1] < lat < BA_BBOX[3])
    cell = terrain["detail_cell_m"]
    own = {(c[0], c[1]) for c in terrain["detail_cells"]}
    mine = []
    for oid, lon, lat, name, brand in fuel:
        x, y = to_xy(lon, lat)
        if (math.floor(x / cell), math.floor(y / cell)) in own:
            mine.append((oid, x, y, name, brand))
    log(f"OSM: {len(fuel)} estaciones en la Argentina, ~{in_ba} en la provincia, {len(mine)} en esta región")

    # Lo que un lote no puede pisar.
    profiles = load_profiles()
    edges = roads["edges"]
    road_lines, road_polys = [], []
    for e in edges:
        if len(e["xy"]) < 2:
            continue
        line = LineString(e["xy"])
        road_lines.append(line)
        road_polys.append(line.buffer(half_width(e, profile_of(e, profiles)) + ROAD_CLEAR_M))
    road_tree = STRtree(road_polys)
    obstacles = [Polygon([q[:2] for q in b["pts"][:b.get("ring", len(b["pts"]))]]).buffer(0) for b in towns["blocks"]]
    obstacles += [Polygon(b["pts"]).buffer(HOUSE_CLEAR_M) for b in towns["buildings"] if len(b["pts"]) >= 3]
    obstacles += [Point(hh[0], hh[1]).buffer(max(hh[4], hh[5]) / 2.0 + HOUSE_CLEAR_M, 6) for hh in towns["houses"]]
    if os.path.isfile(os.path.join(out_dir, "water.json")):
        wj = load("water.json")
        obstacles += [Polygon(l["pts"]).buffer(0) for l in wj["lakes"]]
        obstacles += [LineString(r["xy"]).buffer(r["width_m"] / 2.0 + 3.0) for r in wj["rivers"] if len(r["xy"]) > 1]
    obstacles = [o for o in obstacles if o.is_valid and not o.is_empty]
    obstacle_tree = STRtree(obstacles)
    front_ids = [i for i, e in enumerate(edges) if e["highway"].replace("_link", "") in FRONT_ROADS and not e["bridge"]
                 and not e["tunnel"] and len(e["xy"]) >= 2]
    front_tree = STRtree([LineString(edges[i]["xy"]) for i in front_ids])
    log(f"obstáculos: {len(road_polys)} calles y rutas, {len(obstacles)} manzanas, edificios, casas y agua")

    placed, lots, skipped = [], [], {}

    def skip(reason):
        skipped[reason] = skipped.get(reason, 0) + 1

    for oid, x, y, name, brand in sorted(mine):
        pt = np.array([x, y])
        near = front_tree.query(Point(x, y).buffer(MAX_ROAD_DIST_M))
        best = None
        for k in near:
            e = edges[front_ids[int(k)]]
            dist, q, seg, zq = nearest_on_edge(e, pt)
            if dist <= MAX_ROAD_DIST_M and (best is None or dist < best[0]):
                best = (dist, q, seg, zq, e)
        if best is None:
            skip("lejos de una ruta armada")
            continue
        dist, q, t, zq, e = best
        if zq is None:
            skip("ruta sin alturas")
            continue
        # Lado: hacia donde está la estación (si cae justo sobre la ruta, a la derecha del sentido).
        n = np.array([-t[1], t[0]])
        if np.dot(pt - q, n) < 0:
            n = -n
        hw = half_width(e, profile_of(e, profiles))
        center = q + n * (hw + FRONT_GAP_M)
        rng = random.Random(oid)
        order = variants[:]
        rng.shuffle(order)
        reason = None
        reasons = {}   # por qué no entró cada modelo (el informe usa el del lote más chico)
        tries = [(vid, w, d, slide) for vid, w, d in order for slide in SLIDES_M]
        for vid, w, d, slide in tries:
            origin = center + t * slide
            z_try = zq
            if slide:
                # Corrido: la altura de la ruta, la del nuevo lugar.
                z_try = nearest_on_edge(e, origin)[3]
                if z_try is None:
                    continue
            lot = lot_polygon(origin, t, n, w, d)
            inner = lot.buffer(-0.5)
            if any(road_polys[int(i)].intersects(inner) for i in road_tree.query(inner)):
                reason = reasons[w * d] = "pisa otra calle o ruta"
                continue
            if any(obstacles[int(i)].intersects(lot) for i in obstacle_tree.query(lot)):
                reason = reasons[w * d] = "pisa manzanas, casas o agua"
                continue
            if any(lot.distance(o) < LOT_GAP_M for o in lots):
                reason = reasons[w * d] = "pegada a otra estación"
                continue
            # Suelo: por debajo del playón (que va a la altura de la ruta) y no más de MAX_DROP_M.
            us = np.arange(-w / 2 + 2, w / 2 - 1, GROUND_STEP_M)
            vs = np.arange(2, d - 1, GROUND_STEP_M)
            uu, vv = np.meshgrid(us, vs)
            gx = origin[0] + t[0] * uu + n[0] * vv
            gy = origin[1] + t[1] * uu + n[1] * vv
            g = ground(gx.ravel(), gy.ravel())
            if g.max() > z_try + MAX_RISE_M:
                reason = reasons[w * d] = "el suelo queda más alto que la ruta"
                continue
            if g.min() < z_try - MAX_DROP_M:
                reason = reasons[w * d] = "el suelo baja demasiado (barranca, bajo)"
                continue
            # Giro en Unreal: el lote va hacia -Y local de la estación (D-056); en Unreal la Y es -norte.
            yaw = math.degrees(math.atan2(n[0], n[1]))
            placed.append({"osm_id": oid, "name": name, "osm_brand": brand, "variant": vid,
                           "x": round(float(origin[0]), 2), "y": round(float(origin[1]), 2), "z": round(float(z_try), 2),
                           "unreal_yaw": round(yaw, 2), "road": e.get("ref") or e.get("name") or e["highway"],
                           "lot": [[round(a, 2), round(b, 2)] for a, b in list(lot.exterior.coords)[:-1]],
                           "ground_drop_m": round(float(z_try - g.min()), 2), "slide_m": slide})
            lots.append(lot)
            reason = None
            break
        if reason:
            skip(reasons[min(reasons)])

    with open(os.path.join(out_dir, "fuel.json"), "w", encoding="utf-8") as f:
        json.dump({"_comment": "Estaciones de servicio (build_fuel.py, D-059). x/y/z en metros del marco; "
                               "unreal_yaw = giro del actor BP_GasStation_<variant>; lot = planta del lote.",
                   "source": "OpenStreetMap amenity=fuel (© colaboradores de OpenStreetMap, ODbL)",
                   "stations": placed, "skipped": skipped}, f, ensure_ascii=False, indent=1)
    by_variant = {}
    for s in placed:
        by_variant[s["variant"]] = by_variant.get(s["variant"], 0) + 1
    log(f"estaciones: {len(placed)} puestas de {len(mine)}; modelos {by_variant}; no entraron {skipped}")

    report = os.path.join(out_dir, "report.md")
    text = open(report, encoding="utf-8").read() if os.path.isfile(report) else ""
    text = re.sub(r"\n## Estaciones de servicio \(build_fuel\.py\).*?(?=\n## |\Z)", "", text, flags=re.S).rstrip("\n") + "\n"
    text += (f"\n## Estaciones de servicio (build_fuel.py)\n\n- En OpenStreetMap: {len(mine)} en la región "
             f"(~{in_ba} en la provincia).\n- Puestas: {len(placed)} ({', '.join(f'{k} {v}' for k, v in sorted(by_variant.items()))}).\n"
             + "".join(f"- No entraron: {v} ({k}).\n" for k, v in sorted(skipped.items())))
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)
    log(f"listo en {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
