"""build_city.py — los PUEBLOS Y CIUDADES de una región con el sistema de manzanas nuevo (D-066, D-067): cordón, veredas
argentinas, casas y edificios de colores con luz en las ventanas, faroles y árboles (city_blocks.py, el de la manzana de
prueba, D-065). Sin --town: TODOS los pueblos de la región (towns.json: solo los suyos, cada pueblo lo arma una región).

Se corre DESPUÉS de build_fields.py (corrige lo que dejó el campo adentro de la ciudad). Para cada pueblo:
  1. MANZANAS: todas las caras que encierran las calles de OSM dentro del círculo del pueblo (towns.json), menos el medio
     ancho de cada calle (como build_towns.py). Las plazas y parques de OSM (cubren más de la mitad de una manzana) se arman
     como plaza; las manzanas muy angostas, solo vereda.
     AL LADO DE LAS RUTAS NO HAY NADA (D-067): ninguna manzana a menos de route_clear_m (city_style.json, 200 m = 2
     cuadras) del eje de una ruta (autopista, autovía o con número RN/RP; las de TODAS las regiones del marco). Así,
     andando por la ruta, no hay edificios pegados. Esa franja queda como pasto (sin cultivos: es parte del pueblo).
  2. Cada manzana con city_blocks.make_block, a la altura del suelo (terrain.u16) + 12 cm (la calle).
  3. CIUDAD = todas las manzanas juntas (con las calles y los huecos de adentro): ahí el campo NO planta ni pinta surcos:
     fieldzones.png -> zona 4 (pueblo), fieldmask.png -> 0, fences.json sin los alambrados de adentro.
  4. towns_geom_nocity.json: lo de build_towns.py SIN esta ciudad (las manzanas grises y las cajas de casas viejas); la
     etapa "towns" de Unreal lo usa si existe.
  5. UN GALPÓN EN CADA PUEBLO (build_garages.py, D-071): garages.json (lo arma la etapa "garages").
Salida: SourceArt/Geo/<región>/city.json (lo arma la etapa "city" de setup_region.py) + preview_city_<ciudad>.png.
Ejemplo: Tools/GeoPipeline/run.sh build_city.py --region rn188_junin_lincoln            (todos los pueblos de la región)
         Tools/GeoPipeline/run.sh build_city.py --region rn188_junin_lincoln --town Junín (solo Junín)
"""
import argparse
import json
import os
import random
import sys
import zlib

import numpy as np
import osmium
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None   # el mapa de zonas de la RN 9 tiene 213 millones de píxeles (es nuestro, no un ataque)
from pyproj import Proj
from shapely import STRtree
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import polygonize, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # run.sh corre con -I (sin la carpeta del script)
import build_garages as bg  # noqa: E402
import build_towns as bt  # noqa: E402
import city_blocks as cb  # noqa: E402

STREET_EMBANK_M = 0.12        # la calle está 12 cm sobre el campo (igual que build_towns.py y las mallas de ruta)
CITY_CLOSE_M = 60.0           # para juntar las manzanas en "la ciudad": se agrandan 60 m y se achican 40 m (con las calles)
CITY_SHRINK_M = 40.0
PARK_SHARE = 0.5              # una manzana es plaza si un parque de OSM cubre más de la mitad
NARROW_M = 4.0                # manzanas que no tienen 4 m de ancho adentro de la vereda: solo vereda
PARK_TAGS = {("leisure", "park"), ("leisure", "garden"), ("place", "square"), ("landuse", "recreation_ground"),
             ("leisure", "playground")}


def log(msg):
    print(msg, flush=True)


def read_parks(pbf, bbox, to_xy):
    """Plazas y parques de OSM (vías cerradas) dentro de la caja lon/lat. Ejemplo: Plaza 25 de Mayo de Junín."""
    west, south, east, north = bbox
    out = []
    keys = {k for k, _ in PARK_TAGS}
    proc = osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.KeyFilter(*keys))
    for obj in proc:
        if not obj.is_way() or len(obj.nodes) < 4 or obj.nodes[0].ref != obj.nodes[-1].ref:
            continue
        if not any((k, obj.tags.get(k)) in PARK_TAGS for k in keys):
            continue
        try:
            lonlat = [(n.lon, n.lat) for n in obj.nodes]
        except osmium.InvalidLocationError:
            continue
        if not any(west < lon < east and south < lat < north for lon, lat in lonlat):
            continue
        poly = Polygon([to_xy(*p) for p in lonlat])
        if poly.is_valid and poly.area > 200.0:
            out.append(poly)
    return out


def patch_fields(out_dir, city):
    """Adentro de la ciudad el campo no planta ni pinta surcos ni pone alambrados. Se puede correr varias veces."""
    meta_path = os.path.join(out_dir, "fieldmask.json")
    if not os.path.isfile(meta_path):
        log("sin fieldmask.json (correr build_fields.py antes): no se corrige el campo")
        return
    meta = json.load(open(meta_path, encoding="utf-8"))
    polys = list(city.geoms) if hasattr(city, "geoms") else [city]
    for key, value in (("zones", 4 * meta["zones"]["scale"]), ("mask", 0)):
        info = meta[key]
        path = os.path.join(out_dir, info["file"])
        img = Image.open(path)
        draw = ImageDraw.Draw(img)
        px = info["px_m"]
        for p in polys:
            ring = [((x - meta["x0"]) / px, (meta["y1"] - y) / px) for x, y in p.exterior.coords]
            draw.polygon(ring, fill=value)
        img.save(path)
        log(f"campo: {info['file']} = {value} adentro de la ciudad")
    fences_path = os.path.join(out_dir, "fences.json")
    if os.path.isfile(fences_path):
        data = json.load(open(fences_path, encoding="utf-8"))
        kept, cut = [], 0
        for line in data["lines"]:
            rest = LineString(line).difference(city) if len(line) >= 2 else None
            if rest is None or rest.is_empty:
                cut += 1
                continue
            parts = rest.geoms if isinstance(rest, MultiLineString) else [rest]
            for part in parts:
                if part.length > 1.0:
                    kept.append([[round(x, 2), round(y, 2)] for x, y in part.coords])
            if not rest.equals(LineString(line)):
                cut += 1
        data["lines"] = kept
        json.dump(data, open(fences_path, "w", encoding="utf-8"))
        log(f"campo: {cut} alambrados recortados o sacados de la ciudad")


def towns_without_city(out_dir, city):
    """towns_geom.json sin lo que cae adentro de la ciudad -> towns_geom_nocity.json (lo usa la etapa "towns")."""
    src = json.load(open(os.path.join(out_dir, "towns_geom.json"), encoding="utf-8"))
    inside = lambda x, y: city.contains(Point(x, y))
    blocks = [b for b in src["blocks"]
              if not inside(*np.mean([p[:2] for p in b["pts"][:b["ring"]]], axis=0))]
    buildings = [b for b in src["buildings"] if not inside(*np.mean([p[:2] for p in b["pts"]], axis=0))]
    houses = [h for h in src["houses"] if not inside(h[0], h[1])]
    log(f"pueblos sin la ciudad: {len(src['blocks']) - len(blocks)} manzanas, {len(src['buildings']) - len(buildings)} edificios "
        f"y {len(src['houses']) - len(houses)} casas viejas afuera")
    src.update({"blocks": blocks, "buildings": buildings, "houses": houses})
    json.dump(src, open(os.path.join(out_dir, "towns_geom_nocity.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def is_route(edge):
    """¿Es una RUTA? Autopista, autovía o primaria, o cualquier camino con número de ruta nacional o provincial, o que se
    llama "Ruta..." (en OSM la vieja RN 8 es "Ex-Ruta Nacional 8", primaria sin número).
    Ejemplo: trunk "RN188" -> sí; secondary "RP69" -> sí; primary "Ex-Ruta Nacional 8" -> sí; secondary sin número
    (una avenida de pueblo) -> no."""
    ref = (edge.get("ref") or "").upper()
    name = (edge.get("name") or "").lower()
    return (edge["highway"] in ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link")
            or ref.startswith(("RN", "RP")) or "ruta" in name)


def route_lines(frame):
    """Las rutas de TODAS las regiones del mismo marco (una ruta de otra región puede pasar al lado de un pueblo)."""
    lines = []
    for f in sorted(os.listdir(os.path.join(HERE, "regions"))):
        cfg = json.load(open(os.path.join(HERE, "regions", f), encoding="utf-8"))
        path = os.path.join(cb.ROOT, "SourceArt", "Geo", cfg["id"], "roads.json")
        if cfg.get("frame") != frame or not os.path.isfile(path):
            continue
        for e in json.load(open(path, encoding="utf-8"))["edges"]:
            if is_route(e) and len(e["xy"]) >= 2:
                lines.append(LineString(e["xy"]))
    return lines


def town_blocks(town, lines, halfw, tree, roads):
    """Las manzanas de un pueblo: caras de las calles dentro de su círculo, menos el medio ancho de cada calle."""
    circle = Point(town["xy"]).buffer(town["radius_m"])
    idx = tree.query(circle)
    streets_near = [i for i in idx if roads["edges"][i]["highway"] in bt.STREET_CLASSES]
    if not streets_near:
        return [], circle
    urban = unary_union([lines[i].buffer(bt.URBAN_STREET_M) for i in streets_near])
    out = []
    for face in polygonize(unary_union([lines[i] for i in idx])):
        if not (bt.BLOCK_MIN_M2 < face.area < bt.BLOCK_MAX_M2) or not circle.contains(face.centroid):
            continue
        if not urban.contains(face.representative_point()):
            continue
        near = tree.query(face.buffer(15.0))
        streets = unary_union([lines[i].buffer(halfw[i], cap_style=2) for i in near])
        block = face.difference(streets)
        if block.is_empty:
            continue
        block = max(getattr(block, "geoms", [block]), key=lambda g: g.area)
        if block.geom_type != "Polygon" or block.area < bt.BLOCK_MIN_M2 * 0.5:
            continue
        out.append(Polygon(block.simplify(0.3).exterior))
    return out, circle


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="rn188_junin_lincoln")
    ap.add_argument("--town", default="", help="un solo pueblo (sin esto: todos los de la región)")
    args = ap.parse_args()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(cb.ROOT, "SourceArt", "Geo", cfg["id"])
    load = lambda name: json.load(open(os.path.join(out_dir, name), encoding="utf-8"))
    region, roads, towns = load("region.json"), load("roads.json"), load("towns.json")
    if args.town:
        towns = [t for t in towns if t["name"] == args.town]
        if not towns:
            raise SystemExit(f"CITY_RESULT ERROR: {args.town} no está en towns.json de {cfg['id']}")
    profiles = bt.load_profiles()
    ground = bt.load_ground(out_dir)
    style, catalog = cb.load_style(), cb.load_catalog()
    p = region["projection"]
    proj = Proj(proj="tmerc", lat_0=p["lat_0"], lon_0=p["lon_0"], k=1.0, ellps="WGS84")
    to_xy = lambda lon, lat: tuple(np.subtract(proj(lon, lat), (p["origin_easting_m"], p["origin_northing_m"])))

    lines = [LineString(e["xy"]) for e in roads["edges"]]
    halfw = [bt.road_half_width(e, profiles) for e in roads["edges"]]
    tree = STRtree(lines)
    routes = route_lines(cfg.get("frame")) if cfg.get("frame") else [lines[i] for i, e in enumerate(roads["edges"]) if is_route(e)]
    rtree = STRtree(routes) if routes else None
    clear = style.get("route_clear_m", 200.0)
    log(f"{cfg['id']}: {len(towns)} pueblos; {len(routes)} tramos de ruta (nada a menos de {clear:.0f} m)")

    # Plazas y parques de OSM, una sola lectura para todos los pueblos de la región.
    union_circles = unary_union([Point(t["xy"]).buffer(t["radius_m"]) for t in towns])
    minx, miny, maxx, maxy = union_circles.bounds
    corners = [proj(x + p["origin_easting_m"], y + p["origin_northing_m"], inverse=True)
               for x, y in ((minx, miny), (maxx, maxy), (minx, maxy), (maxx, miny))]
    bbox = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
    parks = read_parks(os.path.join(bt.CACHE, f"argentina-{cfg['osm_date']}.osm.pbf"), bbox, to_xy)
    ptree = STRtree(parks) if parks else None
    log(f"{cfg['id']}: {len(parks)} plazas y parques en OSM")

    out = cb.new_output()
    out["towns"] = []
    all_blocks, city_parts, seen = [], [], set()
    totals = {"built": 0, "plaza": 0, "walk": 0, "ruta": 0}
    for town in sorted(towns, key=lambda t: -t["radius_m"]):
        blocks, circle = town_blocks(town, lines, halfw, tree, roads)
        blocks = [b for b in blocks if (round(b.centroid.x), round(b.centroid.y)) not in seen]   # círculos que se pisan
        seen.update((round(b.centroid.x), round(b.centroid.y)) for b in blocks)
        if not blocks:
            continue
        # El pueblo entero (con las manzanas que se sacan por la ruta) es "ciudad" para el campo.
        joined = unary_union([b.buffer(CITY_CLOSE_M) for b in blocks]).buffer(-CITY_SHRINK_M)
        city_parts += [Polygon(g.exterior) for g in getattr(joined, "geoms", [joined])]
        rng = random.Random(zlib.crc32(town["name"].encode("utf-8")))
        town_state, kinds, n0 = {}, {"built": 0, "plaza": 0, "walk": 0, "ruta": 0}, len(out["props"])
        for block in blocks:
            if rtree is not None and any(block.distance(routes[i]) < clear for i in rtree.query(block.buffer(clear))):
                kinds["ruta"] += 1
                continue
            kind = "built"
            if ptree is not None:
                share = sum(block.intersection(parks[i]).area for i in ptree.query(block)) / block.area
                if share > PARK_SHARE:
                    kind = "plaza"
            if block.buffer(-(style["sidewalk_m"]["plaza" if kind == "plaza" else "built"] + NARROW_M / 2)).is_empty:
                kind = "walk"
            c = block.centroid
            cb.make_block(out, block, kind, float(ground(c.x, c.y)) + STREET_EMBANK_M, rng, catalog, style, town_state)
            kinds[kind] += 1
            all_blocks.append(block)
        for k in totals:
            totals[k] += kinds[k]
        out["towns"].append({"name": town["name"], "blocks": kinds["built"] + kinds["plaza"] + kinds["walk"],
                             "props": len(out["props"]) - n0, "skipped_by_route": kinds["ruta"]})
        log(f"  {town['name']}: {kinds['built']} con casas, {kinds['plaza']} plazas, {kinds['walk']} solo vereda, "
            f"{kinds['ruta']} sacadas por la ruta; {len(out['props']) - n0} casas")
    city = unary_union(city_parts) if city_parts else Polygon()
    out["city_area"] = [[[round(x, 1), round(y, 1)] for x, y in g.exterior.coords] for g in getattr(city, "geoms", [city]) if not g.is_empty]
    # El contorno de cada manzana armada (build_roadside.py no pone banquina a menos de 5 m de un cordón; en el corredor
    # despejado junto a la ruta, que es "ciudad" para el campo, SÍ va banquina).
    out["blocks"] = [[[round(x, 1), round(y, 1)] for x, y in b.exterior.coords] for b in all_blocks]
    log(f"{cfg['id']}: {totals['built']} manzanas con casas, {totals['plaza']} plazas, {totals['walk']} solo vereda, "
        f"{totals['ruta']} sacadas por estar al lado de una ruta; {len(out['props'])} casas/edificios/muros, "
        f"{len(out['lamps'])} faroles, {len(out['trees'])} árboles; ciudad {city.area / 1e6:.1f} km²")
    if not city.is_empty:
        patch_fields(out_dir, city)
        towns_without_city(out_dir, city)
    with open(os.path.join(out_dir, "city.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    out["town"] = args.town or cfg["id"]
    preview(out, all_blocks, city, os.path.join(out_dir, f"preview_city_{args.town or 'region'}.png"))
    # 5. Un galpón en cada pueblo (D-071), con las manzanas recién armadas.
    bg.write_garages(cfg, out_dir, roads, towns, out, routes, ground, halfw, is_route, patch_fields)
    log(f"CITY_RESULT OK: {cfg['id']} {len(out['towns'])} pueblos, {len(all_blocks)} manzanas, {len(out['props'])} casas, "
        f"{len(out['lamps'])} faroles, {len(out['trees'])} árboles -> {out_dir}/city.json")


def preview(out, blocks, city, path):
    """Plano de control: la ciudad (gris), manzanas (con casas: ocre; plazas: verde), faroles y árboles."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(14, 14), dpi=110)
    for g in getattr(city, "geoms", [city]):
        ax.fill(*g.exterior.xy, color="#dddddd", linewidth=0)
    for b in blocks:
        ax.fill(*b.exterior.xy, color="#c9a46a", linewidth=0.2, edgecolor="#555")
    ax.plot([l["x"] for l in out["lamps"]], [l["y"] for l in out["lamps"]], ".", color="#f1c40f", ms=1)
    ax.plot([t["x"] for t in out["trees"]], [t["y"] for t in out["trees"]], ".", color="#1e7b34", ms=1)
    ax.set_aspect("equal")
    ax.set_title(f"{out['town']}: ciudad (gris), manzanas, faroles (amarillo) y árboles (verde)")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
