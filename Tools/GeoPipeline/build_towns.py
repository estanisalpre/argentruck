"""build_towns.py
Ciudades y pueblos de una región (D-045): MANZANAS (con vereda y cordón) y EDIFICIOS en gris.
Se corre después de build_roads.py y build_terrain.py.

Ejemplo:
  Tools/GeoPipeline/run.sh build_towns.py --region rn8_pilar_pergamino
  -> SourceArt/Geo/RN8/towns_geom.json (manzanas y edificios ya triangulados) + preview_towns.png

Cómo se arma cada pueblo (los de towns.json, con sus círculos):
  1. Manzanas: las "caras" que encierran las calles (polygonize del grafo), menos el ancho de
     cada calle (mismo perfil que las mallas: road_profiles.json). Se descartan las caras muy
     grandes (campo) o muy chicas (restos de cruces).
  2. Vereda: toda la manzana, 15 cm sobre la calle (cordón). Los edificios van 2,5 m adentro.
  3. Edificios: los de OpenStreetMap (con building:levels -> 3 m por piso + 1 m; sin dato, 6 m).
     Si una manzana casi no tiene edificios en OSM, se la llena con CASAS generadas a la manera
     argentina: lotes de 8 a 12 m de frente y 15 a 20 m de fondo sobre la línea municipal, de 1
     piso (70 %), 2 pisos (25 %) o 3-4 pisos (5 %, solo ciudades). Siempre iguales (semilla fija).
Edificios: © colaboradores de OpenStreetMap (ODbL).
"""
import argparse
import json
import math
import os
import random
import time
import zlib
from collections import defaultdict

import mapbox_earcut
import numpy as np
import osmium
from pyproj import Proj
from shapely import STRtree, wkb
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import polygonize, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.environ.get("GEO_CACHE", os.path.expanduser("~/.cache/argentruck-geo"))

SIDEWALK_M = 2.5            # ancho de la vereda (los edificios van detrás)
CURB_M = 0.15               # alto del cordón sobre la calle
BLOCK_MIN_M2 = 400.0        # caras más chicas: restos de cruces
BLOCK_MAX_M2 = 60000.0      # más grandes: campo, no manzana
OSM_COVER_MIN = 0.15        # si OSM cubre menos de esto de la manzana, se generan casas
URBAN_STREET_M = 80.0       # zona urbana = hasta esto de una calle de pueblo (residential, living_street)
HOUSES_MAX_BLOCK_M2 = 20000.0   # manzanas más grandes que 2 ha no son "manzana de pueblo": sin casas generadas
ROUTE_CLEAR_M = 150.0       # sin manzanas ni casas a menos de esto de autopistas y autovías (D-046)
ROUTE_CLASSES = ("motorway", "motorway_link", "trunk", "trunk_link")
STREET_CLASSES = ("residential", "living_street")
FLOOR_M = 3.0


def log(msg):
    print(msg, flush=True)


def load_profiles():
    with open(os.path.join(HERE, "road_profiles.json"), encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def road_half_width(edge, profiles):
    """Medio ancho de la calzada (m), igual que las mallas. Ejemplo: calle de 2 carriles -> 3,5 m."""
    p = profiles.get(edge["highway"].replace("_link", ""), profiles["default"])
    return (max(1, edge["lanes"]) * p["lane_width_m"] + p["extra_width_m"]) / 2.0


def load_ground(out_dir):
    """Alto del campo (m) en (x, y) desde terrain.u16 (bilineal)."""
    with open(os.path.join(out_dir, "terrain.json"), encoding="utf-8") as f:
        h = json.load(f)
    grid = np.fromfile(os.path.join(out_dir, h["file"]), dtype="<u2").reshape(h["ny"], h["nx"]).astype(np.float64)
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
    return at


def read_buildings(pbf, bbox, to_xy, areas):
    """Edificios de OSM (cerrados) dentro de los pueblos: (polígono, alto en m)."""
    west, south, east, north = bbox
    out = []
    proc = osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.KeyFilter("building"))
    for obj in proc:
        if not obj.is_way() or len(obj.nodes) < 4 or obj.nodes[0].ref != obj.nodes[-1].ref:
            continue
        try:
            lonlat = [(n.lon, n.lat) for n in obj.nodes]
        except osmium.InvalidLocationError:
            continue
        lon, lat = lonlat[0]
        if not (west < lon < east and south < lat < north):
            continue
        poly = Polygon([to_xy(*p) for p in lonlat])
        if not poly.is_valid or poly.area < 8.0 or not areas.contains(poly.centroid):
            continue
        height = None
        try:
            if "height" in obj.tags:
                height = float(obj.tags["height"].replace("m", "").strip())
            elif "building:levels" in obj.tags:
                height = float(obj.tags["building:levels"]) * FLOOR_M + 1.0
        except ValueError:
            height = None
        out.append((poly, height or 6.0))
    return out


def houses_for(zone, rng, is_city):
    """Casas generadas sobre la línea municipal de una manzana (zona sin la vereda).
    Ejemplo: manzana de 100 x 100 m -> ~35 lotes de 10 m de frente alrededor."""
    houses = []
    taken = []
    for ring in [zone.exterior] if zone.geom_type == "Polygon" else [p.exterior for p in zone.geoms]:
        coords = list(ring.coords)
        # Sentido: el interior de la manzana a la izquierda de cada lado.
        sign = 1.0 if LinearRingArea(coords) > 0 else -1.0
        for a, b in zip(coords, coords[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            side = math.hypot(dx, dy)
            if side < 6.0:
                continue
            ux, uy = dx / side, dy / side
            nx, ny = -uy * sign, ux * sign       # hacia adentro
            s = 1.0
            while s < side - 6.0:
                front = rng.uniform(8.0, 12.0)
                if s + front > side - 1.0:
                    break
                depth = rng.uniform(15.0, 20.0)
                p0 = (a[0] + ux * s, a[1] + uy * s)
                p1 = (a[0] + ux * (s + front), a[1] + uy * (s + front))
                lot = Polygon([p0, p1, (p1[0] + nx * depth, p1[1] + ny * depth), (p0[0] + nx * depth, p0[1] + ny * depth)])
                lot = lot.intersection(zone)
                s += front
                if lot.is_empty or lot.area < 40.0 or lot.geom_type != "Polygon":
                    continue
                if any(lot.intersection(t).area > 2.0 for t in taken[-40:]):
                    continue
                taken.append(lot)
                r = rng.random()
                floors = 1 if r < 0.70 else 2 if (r < 0.95 or not is_city) else rng.choice([3, 4])
                houses.append((lot, floors * FLOOR_M + rng.uniform(0.3, 1.2)))
    return houses


def LinearRingArea(coords):
    """Área con signo (positiva = antihoraria, con x este / y norte)."""
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(coords, coords[1:]))


def triangulate(poly):
    """Triángulos (índices) de un polígono con agujeros, con sus puntos. Para el techo y la vereda."""
    rings = [list(poly.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in poly.interiors]
    pts = np.array([p for r in rings for p in r], dtype=np.float64)
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    idx = mapbox_earcut.triangulate_float64(pts, ends)
    return pts, idx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="rn8_pilar_pergamino")
    args = parser.parse_args()
    t0 = time.time()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", cfg["id"])
    load = lambda name: json.load(open(os.path.join(out_dir, name), encoding="utf-8"))
    region, roads, towns = load("region.json"), load("roads.json"), load("towns.json")
    profiles = load_profiles()
    ground = load_ground(out_dir)
    p = region["projection"]
    proj = Proj(proj="tmerc", lat_0=p["lat_0"], lon_0=p["lon_0"], k=1.0, ellps="WGS84")
    to_xy = lambda lon, lat: tuple(np.subtract(proj(lon, lat), (p["origin_easting_m"], p["origin_northing_m"])))

    areas = unary_union([Point(t["xy"]).buffer(t["radius_m"]) for t in towns])
    lines = [LineString(e["xy"]) for e in roads["edges"]]
    # Dónde SÍ hay pueblo: cerca de calles de pueblo. Dónde NO: al lado de autopistas y autovías
    # (los pueblos tienen su acceso; no son una fila de casas pegada a la autopista).
    urban = unary_union([lines[i].buffer(URBAN_STREET_M) for i, e in enumerate(roads["edges"]) if e["highway"] in STREET_CLASSES])
    route_strip = unary_union([lines[i].buffer(ROUTE_CLEAR_M) for i, e in enumerate(roads["edges"]) if e["highway"] in ROUTE_CLASSES])
    urban = urban.difference(route_strip)
    log(f"Zona urbana: {urban.area / 1e6:.1f} km² (sin la franja de {ROUTE_CLEAR_M:.0f} m de autopistas y autovías)")
    halfw = [road_half_width(e, profiles) for e in roads["edges"]]
    tree = STRtree(lines)

    # Caja lon/lat de los pueblos para leer edificios.
    minx, miny, maxx, maxy = areas.bounds
    corners = [proj(x + p["origin_easting_m"], y + p["origin_northing_m"], inverse=True) for x, y in
               ((minx, miny), (maxx, maxy), (minx, maxy), (maxx, miny))]
    bbox = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
    pbf = os.path.join(CACHE, f"argentina-{cfg['osm_date']}.osm.pbf")
    osm_buildings = read_buildings(pbf, bbox, to_xy, areas)
    log(f"Edificios de OSM en los pueblos: {len(osm_buildings)} ({time.time() - t0:.0f} s)")
    btree = STRtree([b[0] for b in osm_buildings])

    blocks_out, buildings_out, houses_out = [], [], []
    seen = set()   # manzanas ya hechas (los círculos de pueblos vecinos se pisan, p. ej. alrededor de Pilar)
    stats = defaultdict(lambda: {"manzanas": 0, "osm": 0, "generados": 0})
    for town in towns:
        circle = Point(town["xy"]).buffer(town["radius_m"])
        idx = tree.query(circle)
        faces = polygonize(unary_union([lines[i] for i in idx]))
        rng = random.Random(zlib.crc32(town["name"].encode("utf-8")))   # siempre las mismas casas
        is_city = town["place"] == "city"
        for face in faces:
            if not (BLOCK_MIN_M2 < face.area < BLOCK_MAX_M2) or not circle.contains(face.centroid):
                continue
            key = (round(face.centroid.x), round(face.centroid.y))
            if key in seen or not urban.contains(face.representative_point()) or face.intersects(route_strip.buffer(-1.0)):
                continue
            seen.add(key)
            # Manzana = cara menos el medio ancho de cada calle que la rodea.
            near = tree.query(face.buffer(15.0))
            streets = unary_union([lines[i].buffer(halfw[i], cap_style=2) for i in near])
            block = face.difference(streets)
            if block.is_empty:
                continue
            block = max(getattr(block, "geoms", [block]), key=lambda g: g.area)
            if block.area < BLOCK_MIN_M2 * 0.5 or block.geom_type != "Polygon":
                continue
            block = block.simplify(0.3)
            stats[town["name"]]["manzanas"] += 1
            blocks_out.append(block)
            zone = block.buffer(-SIDEWALK_M, join_style=2)
            if zone.is_empty:
                continue
            inside = [osm_buildings[i] for i in btree.query(zone) if zone.contains(osm_buildings[i][0].centroid)]
            cover = sum(b[0].area for b in inside) / max(zone.area, 1.0)
            if cover >= OSM_COVER_MIN:
                for poly, h in inside:
                    buildings_out.append((poly, h))
                stats[town["name"]]["osm"] += len(inside)
            elif face.area <= HOUSES_MAX_BLOCK_M2:
                houses = houses_for(zone, rng, is_city)
                houses_out.extend(houses)
                stats[town["name"]]["generados"] += len(houses)
    log(f"Manzanas: {len(blocks_out)}, edificios de OSM: {len(buildings_out)}, casas generadas: {len(houses_out)} ({time.time() - t0:.0f} s)")

    # --- Salida: polígonos triangulados con su altura (m sobre el nivel del mar) ---
    street_embank = 0.12
    out_blocks = []
    for block in blocks_out:
        pts, idx = triangulate(block)
        z = ground(pts[:, 0], pts[:, 1]) + street_embank + CURB_M
        out_blocks.append({"pts": [[round(float(x), 2), round(float(y), 2), round(float(zz), 2)] for (x, y), zz in zip(pts, z)],
                           "tris": [int(i) for i in idx], "ring": len(block.exterior.coords) - 1})
    out_buildings = []
    for poly, height in buildings_out:
        poly = poly.simplify(0.2)
        if poly.is_empty or poly.geom_type != "Polygon" or len(poly.exterior.coords) < 4:
            continue
        pts, idx = triangulate(Polygon(poly.exterior))
        base = float(np.min(ground(pts[:, 0], pts[:, 1]))) + street_embank + CURB_M
        out_buildings.append({"pts": [[round(float(x), 2), round(float(y), 2)] for x, y in pts], "tris": [int(i) for i in idx],
                              "z": round(base, 2), "h": round(float(height), 2)})
    # Casas generadas: como cajas (rectángulo mínimo del lote): centro, giro, frente, fondo, alto.
    # En Unreal son instancias de un cubo (una sola malla repetida: liviano).
    out_houses = []
    for lot, height in houses_out:
        rect = lot.minimum_rotated_rectangle
        c = list(rect.exterior.coords)
        e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
        e2 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
        w, d = math.hypot(*e1), math.hypot(*e2)
        if w < 3.0 or d < 3.0:
            continue
        cx, cy = rect.centroid.x, rect.centroid.y
        base = float(ground(cx, cy)) + street_embank + CURB_M
        out_houses.append([round(cx, 2), round(cy, 2), round(base, 2), round(math.degrees(math.atan2(e1[1], e1[0])), 2),
                           round(w, 2), round(d, 2), round(float(height), 2)])
    with open(os.path.join(out_dir, "towns_geom.json"), "w", encoding="utf-8") as f:
        json.dump({"curb_m": CURB_M, "blocks": out_blocks, "buildings": out_buildings,
                   "houses_format": "[x, y, z_base, giro_grados (x este, y norte, antihorario), frente_m, fondo_m, alto_m]",
                   "houses": out_houses,
                   "attribution": "Edificios: © colaboradores de OpenStreetMap (ODbL); casas generadas donde OSM no tiene"},
                  f, ensure_ascii=False, separators=(",", ":"))

    # Imágenes de control: el pueblo más grande y San Antonio de Areco (con la autopista).
    # (una región sin pueblos, como la RN 12 por las islas del Delta, no tiene imagen de pueblo)
    for big in ([towns[0]] if towns else []) + [t for t in towns if t["name"] == "San Antonio de Areco"]:
        draw_town(big, tree, lines, halfw, blocks_out, buildings_out + houses_out, roads, out_dir)

    lines_r = ["", "## Ciudades (build_towns.py)", ""] + [
        f"- {name}: {s['manzanas']} manzanas, {s['osm']} edificios de OSM, {s['generados']} casas generadas"
        for name, s in sorted(stats.items(), key=lambda i: -i[1]["manzanas"]) if s["manzanas"]]
    with open(os.path.join(out_dir, "report.md"), "a", encoding="utf-8") as f:
        f.write("\n".join(lines_r) + "\n")
    log("\n".join(lines_r))
    size = os.path.getsize(os.path.join(out_dir, "towns_geom.json")) / 1e6
    log(f"TOWNS_RESULT OK: {len(out_blocks)} manzanas, {len(out_buildings)} edificios de OSM, {len(out_houses)} casas, "
        f"{size:.1f} MB ({time.time() - t0:.0f} s)")



def draw_town(big, tree, lines, halfw, blocks_out, all_buildings, roads, out_dir):
    """Imagen de control de un pueblo: calles (las rutas más gruesas), manzanas y edificios."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 12))
    cx, cy = big["xy"]
    half = 3000 if big["place"] != "city" else 1200   # pueblos: vista amplia (se ve la autopista)
    view = box(cx - half, cy - half, cx + half, cy + half)
    for i in tree.query(view):
        route = roads["edges"][i]["highway"] in ROUTE_CLASSES
        ax.plot(*lines[i].xy, color="#c0392b" if route else "#555", lw=halfw[i] * (0.6 if route else 0.4))
    for b in blocks_out:
        if b.intersects(view):
            ax.fill(*b.exterior.xy, color="#cfcfcf")
    for poly, h in all_buildings:
        if poly.intersects(view) and poly.geom_type == "Polygon":
            ax.fill(*poly.exterior.xy, color=plt.cm.viridis(min(h / 20.0, 1.0)))
    ax.set_xlim(cx - half, cx + half)
    ax.set_ylim(cy - half, cy + half)
    ax.set_aspect("equal")
    ax.set_title(f"{big['name']}: calles (rojo: autopista/autovía), manzanas (gris) y edificios (color = alto)")
    fig.savefig(os.path.join(out_dir, f"preview_town_{big['name'].replace(' ', '_')}.png"), dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
