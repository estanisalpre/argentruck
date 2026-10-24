"""build_garages.py — un GALPÓN en cada pueblo o ciudad de la región (D-071), conectado a una calle.

El galpón (con su playón de tierra, alambrado y portón) es donde arranca el jugador (el de la ciudad que eligió en
"Nueva partida") o uno que se puede comprar (los demás: cartel de venta afuera). Para cada pueblo de city.json:
  1. Se recorren las calles (no las rutas) del pueblo y de sus alrededores cada 15 m, de los dos lados.
  2. En cada punto se prueba el lugar con el frente mirando a la calle (portón a 6 m del borde de la calzada) y se
     descarta si pisa la ciudad (va en las afueras, como los galpones de camiones), una manzana, una calzada, agua, una estación de servicio u otro galpón, si queda a menos de
     200 m de una ruta (D-067: al lado de la ruta no se construye) o si el suelo no es parejo.
  3. De los lugares más cerca del centro se sortea uno (semilla = nombre del pueblo: siempre sale el mismo).
  4. Precio según los habitantes; provincia según el mapa del país (la lista de "Nueva partida" muestra las de Buenos
     Aires).
  5. El campo no planta ni pone alambrados en el lugar (fieldzones/fieldmask/fences.json, como la ciudad).
Medidas y precios en garage_style.json. Salida: SourceArt/Geo/<región>/garages.json (lo arma la etapa "garages" de
setup_region.py) + preview_garages.png.
Lo llama build_city.py al final (cada vez que se rehacen las ciudades). Solo los galpones, sin rehacer la ciudad:
  Tools/GeoPipeline/run.sh build_garages.py --region rn188_junin_lincoln
"""
import argparse
import json
import math
import os
import random
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # run.sh corre con -I (sin la carpeta del script)

from shapely import STRtree  # noqa: E402
from shapely.geometry import LineString, Point, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def log(msg):
    print(msg, flush=True)


def load_style():
    with open(os.path.join(HERE, "garage_style.json"), encoding="utf-8") as f:
        return json.load(f)


def load_provinces():
    """Provincias del mapa del país (lon/lat). Ejemplo: [("Buenos Aires", Polygon(...)), ...]."""
    with open(os.path.join(ROOT, "SourceArt", "Geo", "Argentina", "country.json"), encoding="utf-8") as f:
        country = json.load(f)
    out = []
    for p in country["provinces"]:
        rings = [Polygon(r) for r in p["rings"] if len(r) >= 4]
        if rings:
            out.append((p["name"], unary_union([r.buffer(0) for r in rings])))
    return out


def province_of(lonlat, provinces):
    """Provincia de un punto lon/lat (la más cercana si cae justo en el borde). Ejemplo: Junín -> "Buenos Aires"."""
    pt = Point(lonlat)
    return min(provinces, key=lambda p: p[1].distance(pt))[0] if provinces else ""


def price_for(population, style):
    """Precio según los habitantes. Ejemplo: Lincoln (28.051) -> 25.000.000."""
    pop = population or 0
    return next(p["price"] for p in style["prices"] if pop <= p["max_population"])


def frame(center, front):
    """Del marco del galpón (x a lo ancho, y hacia el frente) al de la región. front = vector unitario hacia la calle.
    El eje x es el que queda a la derecha mirando desde la calle hacia el galpón en Unreal (Y invertido): (-fy, fx)."""
    fx, fy = front
    rx, ry = -fy, fx
    return lambda lx, ly: (center[0] + lx * rx + ly * fx, center[1] + lx * ry + ly * fy)


def footprint(center, front, style):
    fp = style["footprint"]
    to = frame(center, front)
    return Polygon([to(fp["x_min"], fp["y_min"]), to(fp["x_max"], fp["y_min"]), to(fp["x_max"], fp["y_max"]), to(fp["x_min"], fp["y_max"])])


def edge_z_at(edge, d):
    """Alto de la calzada a d metros del comienzo del tramo (de los z de roads.json)."""
    pts, zs = edge["xy"], edge.get("z") or [0.0] * len(edge["xy"])
    acc = 0.0
    for (a, b), za, zb in zip(zip(pts, pts[1:]), zs, zs[1:]):
        seg = math.dist(a, b)
        if acc + seg >= d:
            t = (d - acc) / seg if seg > 0 else 0.0
            return za + (zb - za) * t
        acc += seg
    return zs[-1]


def place_garages(cfg, out_dir, roads, towns, city, routes, ground, halfw, is_route, style=None, provinces=None):
    """Elige el lugar del galpón de cada pueblo de city.json. Devuelve (garages, huellas, pueblos sin lugar)."""
    style = style or load_style()
    provinces = provinces if provinces is not None else load_provinces()
    edges = roads["edges"]
    lines = [LineString(e["xy"]) for e in edges]
    road_tree = STRtree(lines)
    route_tree = STRtree(routes) if routes else None
    blocks = [Polygon(b) for b in city.get("blocks", []) if len(b) >= 4]
    block_tree = STRtree(blocks) if blocks else None
    # El tejido de la ciudad (manzanas juntas con sus calles, D-067): el galpón va en las afueras, no en un hueco del
    # centro (en Lincoln salía en un baldío frente a la plaza).
    urban = [Polygon(r).buffer(0) for r in city.get("city_area", []) if len(r) >= 4]
    urban_tree = STRtree(urban) if urban else None

    # Agua y estaciones de servicio (lo que no se puede pisar).
    obstacles = []
    water_path = os.path.join(out_dir, "water.json")
    if os.path.isfile(water_path):
        water = json.load(open(water_path, encoding="utf-8"))
        obstacles += [Polygon(l["pts"]).buffer(style["water_clear_m"]) for l in water.get("lakes", []) if len(l["pts"]) >= 4]
        obstacles += [LineString(r["xy"]).buffer(r.get("width_m", 10.0) / 2 + style["water_clear_m"])
                      for r in water.get("rivers", []) if len(r["xy"]) >= 2]
    fuel_path = os.path.join(out_dir, "fuel.json")
    if os.path.isfile(fuel_path):
        fuel = json.load(open(fuel_path, encoding="utf-8"))
        obstacles += [Polygon(s["lot"]).buffer(style["fuel_clear_m"]) for s in fuel.get("stations", []) if len(s.get("lot", [])) >= 4]
    obstacles = [o.buffer(0) for o in obstacles if not o.is_empty]
    obstacle_tree = STRtree(obstacles) if obstacles else None

    by_name = {t["name"]: t for t in towns}
    classes = set(style["street_classes"])
    fp_style = style["footprint"]
    garages, prints, missing = [], [], []
    for town_info in city.get("towns", []):
        town = by_name.get(town_info["name"])
        if town is None:
            continue
        reach = Point(town["xy"]).buffer(town["radius_m"] + style["search_extra_m"])
        candidates = []
        for i in road_tree.query(reach):
            e = edges[i]
            if e["highway"] not in classes or e.get("bridge") or is_route(e) or len(e["xy"]) < 2:
                continue
            line = lines[i]
            steps = int(line.length // style["sample_step_m"])
            for k in range(1, steps):
                d = k * style["sample_step_m"]
                p = line.interpolate(d)
                if not reach.contains(p):
                    continue
                q = line.interpolate(min(d + 1.0, line.length))
                o = line.interpolate(max(d - 1.0, 0.0))
                tx, ty = q.x - o.x, q.y - o.y
                n = math.hypot(tx, ty)
                if n < 1e-6:
                    continue
                tx, ty = tx / n, ty / n
                for side in (1.0, -1.0):
                    nx, ny = -ty * side, tx * side                   # hacia el lado del galpón
                    off = halfw[i] + style["street_gap_m"] + style["gate_y"]
                    center = (p.x + nx * off, p.y + ny * off)
                    candidates.append((math.dist(center, town["xy"]), center, (-nx, -ny), i, d))
        candidates.sort(key=lambda c: c[0])

        placed = unary_union(prints) if prints else None
        good, why = [], {}
        # Dos pasadas: primero afuera de la ciudad; si en un pueblo chico no queda lugar, también la orilla (sin manzanas).
        for outside_only in (True, False):
            if good:
                break
            why = {"galpón": 0, "ciudad": 0, "calle": 0, "manzana": 0, "ruta": 0, "agua/estación": 0, "desnivel": 0}   # por qué se descartó
            for dist, center, front, i, d in candidates:
                fp = footprint(center, front, style)
                if placed is not None and fp.intersects(placed):
                    why["galpón"] += 1
                    continue
                if outside_only and urban_tree is not None and len(urban_tree.query(fp, predicate="intersects")):
                    why["ciudad"] += 1
                    continue
                if any(fp.distance(lines[j]) < halfw[j] + style["road_clear_m"] for j in road_tree.query(fp.buffer(30.0))):
                    why["calle"] += 1
                    continue
                if block_tree is not None and any(fp.distance(blocks[j]) < style["block_clear_m"] for j in block_tree.query(fp.buffer(style["block_clear_m"]))):
                    why["manzana"] += 1
                    continue
                if route_tree is not None and len(route_tree.query(fp.buffer(style["route_clear_m"]), predicate="intersects")):
                    why["ruta"] += 1
                    continue
                if obstacle_tree is not None and len(obstacle_tree.query(fp, predicate="intersects")):
                    why["agua/estación"] += 1
                    continue
                # Suelo parejo: alturas cada 10 m adentro del lugar.
                to = frame(center, front)
                zs = [float(ground(*to(lx, ly))) for lx in range(int(fp_style["x_min"]), int(fp_style["x_max"]) + 1, 10)
                      for ly in range(int(fp_style["y_min"]), int(fp_style["y_max"]) + 1, 10)]
                if max(zs) - min(zs) > style["max_ground_range_m"]:
                    why["desnivel"] += 1
                    continue
                good.append((center, front, i, d, max(zs), min(zs)))
                if len(good) >= style["pick_among"]:
                    break
        if not good:
            missing.append(town["name"])
            log(f"  {town['name']}: SIN LUGAR para el galpón ({len(candidates)} lugares probados; descartados por: "
                + ", ".join(f"{k} {v}" for k, v in why.items() if v) + ")")
            continue
        rng = random.Random(zlib.crc32(("galpon:" + town["name"]).encode("utf-8")))
        center, front, i, d, zmax, zmin = rng.choice(good)
        fp = footprint(center, front, style)
        prints.append(fp)
        # Yaw de Unreal: el eje Y local (el frente) tiene que apuntar a la calle. Unreal = (x, -y) de la región.
        ux, uy = front[0], -front[1]
        yaw = math.degrees(math.atan2(-ux, uy))
        street_z = edge_z_at(edges[i], d)
        lonlat = town.get("lonlat") or [0.0, 0.0]
        gid = "Garage_" + "".join(ch for ch in town["name"].title() if ch.isalnum())
        garages.append({
            "id": gid, "town": town["name"], "province": province_of(lonlat, provinces), "population": town.get("population") or 0,
            "x": round(center[0], 2), "y": round(center[1], 2), "z": round(zmax, 2), "ground_min_z": round(zmin, 2),
            "unreal_yaw": round(yaw, 2), "street": edges[i].get("name") or edges[i]["highway"],
            "driveway_m": round(style["street_gap_m"] + 0.5, 2), "driveway_drop_m": round(street_z - zmax, 2),
            "price": price_for(town.get("population"), style), "slots": style["slots"],
            "distance_to_center_m": round(math.dist(center, town["xy"]), 1),
        })
        log(f"  {town['name']}: galpón a {math.dist(center, town['xy']):.0f} m del centro, sobre {garages[-1]['street']}, "
            f"${garages[-1]['price']:,} ({garages[-1]['province']})".replace(",", "."))
    return garages, prints, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="rn188_junin_lincoln")
    args = ap.parse_args()
    import build_city as bc   # noqa: E402  (acá: build_city.py importa este archivo)
    import build_towns as bt  # noqa: E402
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", cfg["id"])
    load = lambda name: json.load(open(os.path.join(out_dir, name), encoding="utf-8"))
    city_path = os.path.join(out_dir, "city.json")
    if not os.path.isfile(city_path):
        raise SystemExit(f"GARAGES_RESULT ERROR: {cfg['id']} sin city.json (correr build_city.py)")
    roads, towns, city = load("roads.json"), load("towns.json"), load("city.json")
    profiles = bt.load_profiles()
    halfw = [bt.road_half_width(e, profiles) for e in roads["edges"]]
    routes = bc.route_lines(cfg.get("frame")) if cfg.get("frame") else [LineString(e["xy"]) for e in roads["edges"] if bc.is_route(e)]
    write_garages(cfg, out_dir, roads, towns, city, routes, bt.load_ground(out_dir), halfw, bc.is_route, bc.patch_fields)


def write_garages(cfg, out_dir, roads, towns, city, routes, ground, halfw, is_route, patch_fields):
    """Elige, escribe garages.json, corrige el campo y dibuja preview_garages.png. Lo usan main() y build_city.py."""
    garages, prints, missing = place_garages(cfg, out_dir, roads, towns, city, routes, ground, halfw, is_route)
    with open(os.path.join(out_dir, "garages.json"), "w", encoding="utf-8") as f:
        json.dump({"_doc": "Galpones de la región (build_garages.py, D-071). x, y, z en metros de la región; unreal_yaw = giro del "
                           "actor (su +Y local mira a la calle).", "garages": garages}, f, ensure_ascii=False, indent=1)
    if prints:
        patch_fields(out_dir, unary_union(prints))
    preview(garages, prints, roads, city, os.path.join(out_dir, "preview_garages.png"))
    status = "OK" if not missing else "INCOMPLETO"
    log(f"GARAGES_RESULT {status}: {cfg['id']} {len(garages)} galpones" + (f"; sin lugar: {', '.join(missing)}" if missing else ""))
    return garages


def preview(garages, prints, roads, city, path):
    """Dibujo de control: calles (gris), manzanas (beige) y galpones (rojo), uno por pueblo en su recuadro."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not garages:
        return
    cols = min(6, len(garages))
    rows = math.ceil(len(garages) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.2, rows * 3.2), squeeze=False)
    blocks = [Polygon(b) for b in city.get("blocks", []) if len(b) >= 4]
    for ax, g, fp in zip(axes.flat, garages, prints):
        cx, cy, r = g["x"], g["y"], 400.0
        for e in roads["edges"]:
            xs, ys = zip(*e["xy"])
            if min(xs) < cx + r and max(xs) > cx - r and min(ys) < cy + r and max(ys) > cy - r:
                ax.plot(xs, ys, color="#888" if not e.get("is_route") else "#d35400", lw=0.6)
        for b in blocks:
            bx, by = b.centroid.x, b.centroid.y
            if abs(bx - cx) < r and abs(by - cy) < r:
                ax.fill(*b.exterior.xy, color="#e8dcc0", lw=0)
        ax.fill(*fp.exterior.xy, color="#c0392b", alpha=0.8)
        ax.set_xlim(cx - r, cx + r)
        ax.set_ylim(cy - r, cy + r)
        ax.set_aspect("equal")
        ax.set_title(g["town"], fontsize=8)
        ax.axis("off")
    for ax in list(axes.flat)[len(garages):]:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
