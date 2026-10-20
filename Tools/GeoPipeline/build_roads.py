"""build_roads.py
Etapa 1 de la Fase 7 (D-039): arma el GRAFO DE RUTAS de una región desde OpenStreetMap y lo
valida contra los mojones oficiales de Vialidad Nacional. No usa Unreal.

Ejemplo:
  Tools/GeoPipeline/download.sh                       (una vez: baja OSM y los mojones)
  Tools/GeoPipeline/run.sh build_roads.py --region rn8_pilar_pergamino
  -> SourceArt/Geo/RN8/ con region.json, roads.json, kmposts.json, report.md y preview.png

Qué hace, paso a paso:
  1. Lee la región (regions/<nombre>.json): ruta, mojones de inicio y fin, ancho del corredor.
  2. Mojones de esa ruta entre esos km (datos de Vialidad) -> centro de la región.
  3. Proyección LOCAL de la región (Transversal de Mercator centrada en ella): error de escala
     de ~0,01 % (una sola proyección para todo el país daría hasta 2,2 %; ver D-040).
     Coordenadas en metros: x = este, y = norte, con el (0, 0) en el mojón de inicio.
  4. Lee de OSM las calles de las clases elegidas cerca del corredor, las corta en los cruces
     (nodos compartidos) y se queda con lo que cae dentro del corredor (2 km por lado).
  5. A cada tramo le pone sus datos: clase, carriles, mano única, superficie, puente, velocidad,
     número de ruta. Si OSM no trae un dato, usa el de la clase y lo marca como "default".
  6. Valida: recorre la ruta de punta a punta (por cada mano) y compara su largo con los
     mojones oficiales, mojón por mojón. Mide también el error de la proyección.
  7. Escribe el formato propio (JSON) + informe + imagen de control.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Dirección Nacional de Vialidad /
Observatorio Nacional de Transporte (datos.gob.ar). Ver D-039.
"""
import argparse
import heapq
import json
import math
import os
import time
from collections import Counter, defaultdict

import osmium
from pyproj import Geod, Proj
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.environ.get("GEO_CACHE", os.path.expanduser("~/.cache/argentruck-geo"))
GEOD = Geod(ellps="WGS84")

# Datos de OSM que se copian a cada tramo (el resto se descarta).
# Superficies "de tierra" (OSM). Ejemplo: surface=ground -> camino de tierra.
UNPAVED = {"unpaved", "dirt", "ground", "gravel", "compacted", "fine_gravel", "earth", "mud", "sand", "grass", "pebblestone"}
KEEP_TAGS = ("highway", "ref", "name", "oneway", "lanes", "surface", "maxspeed", "bridge",
             "tunnel", "layer", "junction", "lanes:forward", "lanes:backward", "overtaking")


def log(msg):
    print(msg, flush=True)


# --- 1 y 2. Región y mojones ------------------------------------------------------------------
def load_region(name):
    with open(os.path.join(HERE, "regions", f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def load_kmposts(region):
    """Mojones de la ruta entre km_from y km_to, ordenados. Ejemplo: RN 8, km 54..224."""
    route = region["route"]
    with open(os.path.join(CACHE, "postes_km_2018.geojson"), encoding="utf-8") as f:
        data = json.load(f)
    posts = []
    for feat in data["features"]:
        p = feat["properties"]
        if p["cod_ruta"] == route["cod_ruta"] and route["km_from"] <= p["progresiva"] <= route["km_to"]:
            posts.append({"km": int(p["progresiva"]), "lat": p["latitud"], "lon": p["longitud"],
                          "measured_km": p["distancia"], "district": p["distrito"]})
    posts.sort(key=lambda p: p["km"])
    return posts


# --- 3. Proyección local ----------------------------------------------------------------------
def load_frame(region):
    """Marco común (frames/<nombre>.json) si la región lo pide, o None. D-051."""
    if not region.get("frame"):
        return None
    with open(os.path.join(HERE, "frames", f"{region['frame']}.json"), encoding="utf-8") as f:
        return json.load(f)


def make_projection(posts, frame=None):
    """Transversal de Mercator centrada en la región; (0, 0) en el primer mojón. Con un marco
    común (provincia, D-051), la proyección y el origen del marco: todas sus regiones comparten
    coordenadas. Ejemplo: Junín en el marco de Buenos Aires -> (-87 km, +267 km)."""
    if frame:
        fp = frame["projection"]
        proj = Proj(proj="tmerc", lat_0=fp["lat_0"], lon_0=fp["lon_0"], k=fp["k"], ellps="WGS84")
        ox, oy = proj(fp["origin_lon"], fp["origin_lat"])
        params = dict(fp, origin_easting_m=ox, origin_northing_m=oy, frame=frame["id"])

        def to_xy_frame(lon, lat):
            x, y = proj(lon, lat)
            return (x - ox, y - oy)
        return proj, to_xy_frame, params
    lat0 = round(sum(p["lat"] for p in posts) / len(posts), 3)
    lon0 = round(sum(p["lon"] for p in posts) / len(posts), 3)
    proj = Proj(proj="tmerc", lat_0=lat0, lon_0=lon0, k=1.0, ellps="WGS84")
    ox, oy = proj(posts[0]["lon"], posts[0]["lat"])
    params = {"proj": "tmerc", "lat_0": lat0, "lon_0": lon0, "k": 1.0, "ellps": "WGS84",
              "origin_lat": posts[0]["lat"], "origin_lon": posts[0]["lon"],
              "origin_easting_m": ox, "origin_northing_m": oy}

    def to_xy(lon, lat):
        x, y = proj(lon, lat)
        return (x - ox, y - oy)
    return proj, to_xy, params


# --- 4. Lectura de OSM -------------------------------------------------------------------------
def read_route_relation(pbf, relation_id):
    """Ids de los caminos que forman la ruta (relación de OSM). Ejemplo: RN 8 = relación 172947."""
    ways = set()
    for obj in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.IdFilter([relation_id])):
        if obj.id == relation_id:
            ways = {m.ref for m in obj.members if m.type == "w"}
    return ways


def read_ways(pbf, highways, bbox):
    """Caminos de las clases pedidas con algún nodo dentro de la caja (lon/lat)."""
    west, south, east, north = bbox
    ways = []
    proc = osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.KeyFilter("highway"))
    for obj in proc:
        if not obj.is_way() or obj.tags.get("highway") not in highways:
            continue
        try:
            coords = [(n.lon, n.lat) for n in obj.nodes]
        except osmium.InvalidLocationError:
            continue
        if not any(west < lon < east and south < lat < north for lon, lat in coords):
            continue
        ways.append({"id": obj.id, "nodes": [n.ref for n in obj.nodes], "coords": coords,
                     "tags": {k: obj.tags[k] for k in KEEP_TAGS if k in obj.tags}})
    return ways


def read_places(pbf, bbox):
    """Ciudades, pueblos y villas (nodos place=...) en la caja. Ejemplo: {"name": "Arrecifes", "place": "town"}."""
    west, south, east, north = bbox
    out = []
    for obj in osmium.FileProcessor(pbf, osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("place")):
        place = obj.tags.get("place")
        if place in ("city", "town", "village") and "name" in obj.tags:
            lon, lat = obj.location.lon, obj.location.lat
            if west < lon < east and south < lat < north:
                try:
                    population = int(obj.tags.get("population", "0").replace(".", "").replace(" ", ""))
                except ValueError:
                    population = 0
                out.append({"name": obj.tags["name"], "place": place, "population": population, "lonlat": (lon, lat)})
    return out


def components(edges):
    """Grupos de tramos conectados entre sí (sin importar la mano). Devuelve listas de tramos,
    la más grande primero. Ejemplo: [red principal, calle suelta de 200 m, ...]."""
    parent = {}

    def find(n):
        while parent.setdefault(n, n) != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    for e in edges:
        parent[find(e["from"])] = find(e["to"])
    groups = defaultdict(list)
    for e in edges:
        groups[find(e["from"])].append(e)
    return sorted(groups.values(), key=lambda g: -sum(e["length_m"] for e in g))


# Costo por metro al buscar cómo conectar un pedazo suelto: se prefieren las rutas importantes.
CONNECT_COST = {"motorway": 1.0, "trunk": 1.0, "primary": 1.2, "secondary": 1.5, "tertiary": 2.0,
                "unclassified": 3.0, "residential": 3.0, "living_street": 4.0}


def connection_pieces(pieces, edges, max_m=15000.0):
    """Para cada pedazo de red SUELTO (no conectado a la red principal), busca en OSM el camino
    real más corto hasta la red (aunque salga del corredor) y devuelve esos pedazos de OSM para
    agregarlos. Ejemplo: Villa Rosa, a 5 km de la ruta -> se agrega su acceso hasta la RN 8.
    Devuelve (índices de pedazos a agregar, cantidad conectada, cantidad sin camino)."""
    groups = components(edges)
    reached = {n for e in groups[0] for n in (e["from"], e["to"]) if not n.startswith("b")}
    graph = defaultdict(list)
    for i, p in enumerate(pieces):
        if len(p["xy"]) < 2:
            continue
        a, b = str(p["nodes"][0]), str(p["nodes"][-1])
        length = LineString(p["xy"]).length
        cost = length * CONNECT_COST.get(p["way"]["tags"].get("highway", "").replace("_link", ""), 3.0)
        graph[a].append((b, cost, length, i))
        graph[b].append((a, cost, length, i))
    extra, linked, unreachable = set(), 0, 0
    for g in groups[1:]:
        starts = {n for e in g for n in (e["from"], e["to"]) if not n.startswith("b")}
        if not starts or sum(e["length_m"] for e in g) < 50.0:
            continue
        best = {n: (0.0, 0.0) for n in starts}
        prev = {}
        heap = [(0.0, 0.0, n) for n in starts]
        heapq.heapify(heap)
        goal = None
        while heap:
            cost, dist, n = heapq.heappop(heap)
            if cost > best.get(n, (math.inf,))[0]:
                continue
            if n in reached:
                goal = n
                break
            for m, c, length, i in graph[n]:
                nc, nd = cost + c, dist + length
                if nd <= max_m and nc < best.get(m, (math.inf,))[0]:
                    best[m] = (nc, nd)
                    prev[m] = (n, i)
                    heapq.heappush(heap, (nc, nd, m))
        if goal is None:
            unreachable += 1
            continue
        n = goal
        while n in prev:
            n, i = prev[n]
            extra.add(i)
        reached |= starts   # ya conectado: los siguientes pueden llegar a través de este
        linked += 1
    return extra, linked, unreachable


def split_at_junctions(ways):
    """Corta cada camino en los nodos que comparte con otro (cruces) -> tramos de nodo a nodo."""
    uses = Counter()
    for w in ways:
        for n in set(w["nodes"]):
            uses[n] += 1
        uses[w["nodes"][0]] += 1   # los extremos siempre son nodos del grafo
        uses[w["nodes"][-1]] += 1
    pieces = []
    for w in ways:
        start = 0
        for i in range(1, len(w["nodes"])):
            if uses[w["nodes"][i]] > 1 or i == len(w["nodes"]) - 1:
                pieces.append({"way": w, "nodes": w["nodes"][start:i + 1], "coords": w["coords"][start:i + 1]})
                start = i
    return pieces


# --- 5. Atributos de cada tramo ---------------------------------------------------------------
def to_int(value):
    try:
        return int(str(value).split(";")[0].split(" ")[0])
    except ValueError:
        return None


def attributes(tags, region, route_way):
    """Datos de un tramo. Ejemplo: autopista RN 8 -> clase motorway, 3 carriles (osm), mano única."""
    hw = tags["highway"]
    oneway = tags.get("oneway", "yes" if hw in ("motorway", "motorway_link") or tags.get("junction") == "roundabout" else "no")
    lanes = to_int(tags.get("lanes"))
    lanes_src = "osm"
    if lanes is None:
        lanes = region["default_lanes"].get(hw, 2)
        lanes_src = "default"
    surface = tags.get("surface")
    surface_src = "osm"
    if surface is None:
        surface = region.get("default_surface", {}).get(hw, "paved")
        surface_src = "default"
    return {
        "highway": hw,
        "ref": tags.get("ref", ""),
        "name": tags.get("name", ""),
        "oneway": oneway in ("yes", "1", "true", "-1"),
        "reversed": oneway == "-1",                    # mano única al revés del dibujo
        "lanes": lanes, "lanes_source": lanes_src,
        "surface": surface, "surface_source": surface_src,
        "maxspeed_kmh": to_int(tags.get("maxspeed")),
        "bridge": tags.get("bridge", "no") not in ("no",),
        "tunnel": tags.get("tunnel", "no") not in ("no",),
        "layer": to_int(tags.get("layer")) or 0,
        "roundabout": tags.get("junction") == "roundabout",
        "is_route": route_way,
    }


# --- 6. Validación de la ruta -----------------------------------------------------------------
# Costo por metro al buscar el recorrido de la ruta: se prefiere la ruta (relación de OSM) y,
# donde a la relación le faltan tramos (obras, tramos sin cargar), se sigue por la calle más
# importante. Ejemplo: 1 km por la autopista cuesta 1.000; 1 km por una terciaria, 6.000.
PATH_COST = {"route": 1.0, "motorway": 1.5, "trunk": 1.5, "primary": 2.0, "secondary": 4.0, "tertiary": 6.0}


def shortest_path(edges, start_nodes, goal_nodes, forward):
    """Dijkstra respetando la mano y prefiriendo la ruta. Devuelve la lista de (tramo, al revés)."""
    graph = defaultdict(list)
    for e in edges:
        a, b = e["from"], e["to"]
        if not e["oneway"] or not e["reversed"]:
            graph[a].append((b, e, False))
        if not e["oneway"] or e["reversed"]:
            graph[b].append((a, e, True))
    if not forward:  # el otro sentido: se busca del final al principio
        start_nodes, goal_nodes = goal_nodes, start_nodes
    dist = {n: 0.0 for n in start_nodes}
    prev = {}
    queue = [(0.0, n) for n in start_nodes]
    heapq.heapify(queue)
    goals = set(goal_nodes)
    while queue:
        d, n = heapq.heappop(queue)
        if d > dist.get(n, math.inf):
            continue
        if n in goals:
            path = []
            while n in prev:
                n0, e, rev = prev[n]
                path.append((e, rev))
                n = n0
            return list(reversed(path))
        for m, e, rev in graph[n]:
            base = e["highway"].replace("_link", "")
            nd = d + e["length_m"] * (PATH_COST["route"] if e["is_route"] else PATH_COST.get(base, 10.0))
            if nd < dist.get(m, math.inf):
                dist[m] = nd
                prev[m] = (n, e, rev)
                heapq.heappush(queue, (nd, m))
    return None


def path_line(path):
    pts = []
    for e, rev in path:
        g = e["xy"][::-1] if rev else e["xy"]
        pts.extend(g if not pts else g[1:])
    return LineString(pts)


# Un mojón "coincide" con el trazado si está a menos de esto de la línea del recorrido.
MATCH_M = 80.0


def find_main_paths(edges, posts, to_xy):
    """Recorrido de la ruta de punta a punta, por cada mano. Devuelve {mano: (tramos, línea)}
    con la línea siempre orientada del km de inicio al de fin."""
    nodes_xy = {}
    for e in edges:
        if e["is_route"]:
            nodes_xy[e["from"]] = e["xy"][0]
            nodes_xy[e["to"]] = e["xy"][-1]

    def near(post, count=6):
        p = to_xy(post["lon"], post["lat"])
        return sorted(nodes_xy, key=lambda n: math.dist(nodes_xy[n], p))[:count]

    out = {}
    for label, forward in (("ida (km creciente)", True), ("vuelta (km decreciente)", False)):
        path = shortest_path(edges, near(posts[0]), near(posts[-1]), forward)
        if not path:
            out[label] = None
            continue
        line = path_line(path)
        if not forward:
            line = LineString(list(line.coords)[::-1])
        out[label] = (path, line)
    return out


def compare_with_posts(path, line, posts, to_xy):
    """Compara el recorrido con los mojones donde el trazado coincide (mojón a menos de MATCH_M).
    Donde no coincide hay una VARIANTE (la autopista nueva rodea un pueblo y los mojones de 2018
    siguen el trazado viejo): se informa su largo nuevo vs. el viejo, sin contarla como error.
    Ejemplo: km 54 a 108 coincide -> 53.96 km medidos vs. 54.00 oficiales = -0,07 %."""
    chain = []
    for p in posts:
        pt = Point(to_xy(p["lon"], p["lat"]))
        chain.append((p, line.project(pt), line.distance(pt)))
    game = official = 0.0
    worst = (None, 0.0)
    variants = []
    last_ok = None
    for i, (p, c, d) in enumerate(chain):
        if d > MATCH_M:
            continue
        if last_ok is not None:
            p0, c0, _ = chain[last_ok]
            gap = p["km"] - p0["km"]
            new_m = c - c0
            old_m = (p["measured_km"] - p0["measured_km"]) * 1000.0
            if i - last_ok == 1 and gap <= 3:
                game += new_m
                official += old_m
                per_km = (new_m - old_m) / gap
                if abs(per_km) > abs(worst[1]):
                    worst = (p0["km"], per_km)
            else:
                variants.append({"km_desde": p0["km"], "km_hasta": p["km"], "nuevo_m": round(new_m), "viejo_m": round(old_m)})
        last_ok = i
    # Variantes en las puntas (sin mojón coincidente antes o después). Ejemplo: la autopista
    # nueva entra a Pergamino por otro lado que la ruta vieja -> variante km 171-224.
    ok_idx = [i for i, (_, _, d) in enumerate(chain) if d <= MATCH_M]
    if ok_idx and ok_idx[-1] < len(chain) - 1:
        p0, c0, _ = chain[ok_idx[-1]]
        variants.append({"km_desde": p0["km"], "km_hasta": posts[-1]["km"], "nuevo_m": round(line.length - c0),
                         "viejo_m": round((posts[-1]["measured_km"] - p0["measured_km"]) * 1000.0)})
    if ok_idx and ok_idx[0] > 0:
        p1, c1, _ = chain[ok_idx[0]]
        variants.insert(0, {"km_desde": posts[0]["km"], "km_hasta": p1["km"], "nuevo_m": round(c1),
                            "viejo_m": round((p1["measured_km"] - posts[0]["measured_km"]) * 1000.0)})
    matched_km = len(ok_idx)
    detours = defaultdict(float)
    for e, _ in path:
        if not e["is_route"]:
            detours[f"{e['highway']} {e['ref'] or e['name'] or '(sin nombre)'}"] += e["length_m"]
    return {"largo_total_m": round(line.length, 1), "coinciden_mojones": matched_km, "mojones": len(posts),
            "coincidente_juego_m": round(game, 1), "coincidente_oficial_m": round(official, 1),
            "error_pct": round((game - official) / official * 100, 3) if official else None,
            "peor_km": {"km": worst[0], "m_por_km": round(worst[1], 1)},
            "variantes": variants,
            "fuera_de_la_relacion_m": {k: round(v) for k, v in sorted(detours.items(), key=lambda i: -i[1])}}


# --- 7. Salida ---------------------------------------------------------------------------------
def game_kmposts(path, line, posts, to_xy, route_ref):
    """MOJONES DEL JUEGO (D-047): uno cada 1 km EXACTO sobre el recorrido de ida, desde el mojón
    oficial de inicio, en la banquina derecha (sentido de km creciente), a 1,5 m del borde.
    Ejemplo: RN 188 desde el km 150 -> km 150, 151, 152... a 1000 m uno del otro sobre la ruta real.
    (Los mojones oficiales de 2018 siguen el trazado viejo en las variantes: solo se usan para
    anclar el primero.)"""
    with open(os.path.join(HERE, "road_profiles.json"), encoding="utf-8") as f:
        profiles = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    spans, acc = [], 0.0
    for e, _ in path:
        spans.append((acc, acc + e["length_m"], e))
        acc += e["length_m"]
    c = line.project(Point(to_xy(posts[0]["lon"], posts[0]["lat"])))
    km = posts[0]["km"]
    out = []
    while c <= line.length - 1.0:
        p = line.interpolate(c)
        a = line.interpolate(max(c - 3.0, 0.0))
        b = line.interpolate(min(c + 3.0, line.length))
        dx, dy = b.x - a.x, b.y - a.y
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        edge = next((sp[2] for sp in spans if sp[0] <= c <= sp[1]), path[-1][0])
        prof = profiles.get(edge["highway"].replace("_link", ""), profiles["default"])
        offset = (max(1, edge["lanes"]) * prof["lane_width_m"] + prof["extra_width_m"]) / 2.0 + 1.5
        out.append({"route": route_ref, "km": km, "xy": [round(p.x + dy * offset, 2), round(p.y - dx * offset, 2)],
                    "heading_deg": round(math.degrees(math.atan2(dy, dx)), 2)})
        km += 1
        c += 1000.0
    return out


def write_preview(path_png, edges, posts_xy, corridor, route_lines, label="RN 8"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"motorway": "#d62728", "trunk": "#ff7f0e", "primary": "#e6b400", "secondary": "#2ca02c",
              "tertiary": "#1f77b4", "unclassified": "#8c8c8c"}
    fig, axes = plt.subplots(1, 2, figsize=(18, 9), gridspec_kw={"width_ratios": [2, 1]})
    for ax, zoom in ((axes[0], None), (axes[1], posts_xy[0][1])):
        for poly in getattr(corridor, "geoms", [corridor]):
            cx, cy = poly.exterior.xy
            ax.fill(cx, cy, color="#f2efe6", zorder=0)
        for e in edges:
            xs, ys = zip(*e["xy"])
            base = e["highway"].replace("_link", "")
            ax.plot(xs, ys, color=colors.get(base, "#999"), lw=1.6 if e["is_route"] else 0.6, zorder=2)
        for line in route_lines:   # el recorrido manejable, en negro
            ax.plot(*line.xy, color="black", lw=0.7, zorder=3)
        for km, (x, y) in posts_xy:
            if km % 10 == 0:
                ax.plot(x, y, "k^", ms=4, zorder=4)
                ax.annotate(f"km {km}", (x, y), fontsize=7, xytext=(3, 3), textcoords="offset points")
        if zoom:
            ax.set_xlim(zoom[0] - 2500, zoom[0] + 2500)
            ax.set_ylim(zoom[1] - 2500, zoom[1] + 2500)
            ax.set_title(f"Detalle: inicio de la {label}, 5 x 5 km")
        else:
            ax.set_title(f"Corredor {label} (rojo autopista, naranja troncal, amarillo primaria, verde secundaria, azul terciaria, gris rural)")
        ax.set_aspect("equal")
        ax.set_xlabel("x este (m)")
        ax.set_ylabel("y norte (m)")
    fig.text(0.01, 0.01, "Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar)", fontsize=8)
    fig.tight_layout()
    fig.savefig(path_png, dpi=110)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="rn8_pilar_pergamino")
    args = parser.parse_args()
    t0 = time.time()
    region = load_region(args.region)
    pbf = os.path.join(CACHE, f"argentina-{region['osm_date']}.osm.pbf")
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", region["id"])
    os.makedirs(out_dir, exist_ok=True)

    posts = load_kmposts(region)
    log(f"Mojones {region['route']['ref']}: {len(posts)} (km {posts[0]['km']} a {posts[-1]['km']})")
    proj, to_xy, proj_params = make_projection(posts, load_frame(region))
    posts_xy = [(p["km"], to_xy(p["lon"], p["lat"])) for p in posts]

    # Primero se busca el recorrido en una franja ANCHA (6 km por lado de los mojones: la
    # autopista nueva puede ir lejos del trazado viejo); después el corredor final son 2 km a
    # cada lado del recorrido real.
    spine = LineString([xy for _, xy in posts_xy])
    search = spine.buffer(6000.0, quad_segs=8)
    pad = 0.08  # ~8 km en grados
    lons = [p["lon"] for p in posts]
    lats = [p["lat"] for p in posts]
    bbox = (min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad)

    route_ways = read_route_relation(pbf, region["route"]["osm_relation"])
    log(f"Relación de la ruta: {len(route_ways)} caminos en todo el país")
    ways = read_ways(pbf, set(region["highways"]) | set(region.get("towns", {}).get("streets", [])), bbox)
    places = read_places(pbf, bbox)
    log(f"Caminos de OSM cerca del corredor: {len(ways)} ({time.time() - t0:.0f} s)")
    pieces = split_at_junctions(ways)
    for piece in pieces:
        piece["xy"] = [to_xy(lon, lat) for lon, lat in piece["coords"]]

    streets = set(region.get("towns", {}).get("streets", []))

    def build_edges(area, town_area=None, extra=()):
        """Tramos de cruce a cruce recortados al área. Las calles (residential...) solo dentro de
        los pueblos (town_area). Los pedazos "extra" (conexiones) entran enteros. Devuelve
        (tramos, nodos)."""
        edges, node_ids = [], {}
        for index, piece in enumerate(pieces):
            xy = piece["xy"]
            if len(xy) < 2:
                continue
            line = LineString(xy)
            forced = index in extra
            is_street = piece["way"]["tags"].get("highway") in streets
            if not forced and is_street and (town_area is None or not line.intersects(town_area)):
                continue
            if not forced and not line.intersects(area):
                continue
            clipped = line if (forced or area.contains(line)) else line.intersection(area)
            parts = [clipped] if clipped.geom_type == "LineString" else [g for g in getattr(clipped, "geoms", []) if g.geom_type == "LineString"]
            for k, part in enumerate(parts):
                if part.length < 0.5:
                    continue
                coords = list(part.coords)
                # Extremos: el nodo de OSM si quedó igual; si se cortó en el borde, un nodo "de borde".
                a = piece["nodes"][0] if math.dist(coords[0], xy[0]) < 0.01 else f"b{piece['way']['id']}_{k}a"
                b = piece["nodes"][-1] if math.dist(coords[-1], xy[-1]) < 0.01 else f"b{piece['way']['id']}_{k}b"
                for n, p in ((a, coords[0]), (b, coords[-1])):
                    node_ids.setdefault(str(n), p)
                # Largo geodésico (sobre el elipsoide) para medir el error de la proyección.
                lonlat = [proj(x + proj_params["origin_easting_m"], y + proj_params["origin_northing_m"], inverse=True) for x, y in coords]
                geo_len = GEOD.line_length([q[0] for q in lonlat], [q[1] for q in lonlat])
                attrs = attributes(piece["way"]["tags"], region, piece["way"]["id"] in route_ways)
                edges.append({"id": len(edges), "osm_way": piece["way"]["id"], "from": str(a), "to": str(b),
                              "length_m": round(part.length, 2), "geodesic_m": round(geo_len, 2), **attrs,
                              "main_path": False, "xy": [(round(x, 2), round(y, 2)) for x, y in coords]})
        return edges, node_ids

    edges, node_ids = build_edges(search)
    paths = find_main_paths(edges, posts, to_xy)
    found = [v[1] for v in paths.values() if v]
    corridor = unary_union([l.buffer(region["corridor_m"], quad_segs=16) for l in found]) if found else spine.buffer(region["corridor_m"])
    # Pueblos y ciudades cerca del recorrido: sus calles entran enteras (círculo según el tipo).
    # Ejemplo: Pergamino (ciudad) a 3 km de la autopista -> círculo de 4 km con todas sus calles.
    tcfg = region.get("towns", {})
    route_union = unary_union(found) if found else spine
    towns = []
    for pl in places:
        xy = to_xy(*pl["lonlat"])
        dist = route_union.distance(Point(xy))
        # "include": pueblos que entran aunque estén más lejos (p. ej. San Pedro, a 10 km de la RN 9,
        # sobre el río). Ejemplo: "include": ["San Pedro", "Ramallo"].
        if dist <= tcfg.get("max_distance_m", 0) or (pl["name"] in tcfg.get("include", []) and dist <= 20000):
            radius = tcfg["radius_m"][pl["place"]]
            towns.append({**pl, "xy": [round(xy[0], 1), round(xy[1], 1)], "radius_m": radius, "distance_m": round(dist)})
    town_area = unary_union([Point(t["xy"]).buffer(t["radius_m"], quad_segs=16) for t in towns]) if towns else None
    if town_area is not None:
        corridor = unary_union([corridor, town_area])
    edges, node_ids = build_edges(corridor, town_area)
    # "Todo conectado": a los pedazos sueltos se les agrega su camino real hasta la red (aunque
    # salga del corredor); lo que no tiene camino en 15 km se descarta (no se podría llegar).
    extra, linked, unreachable = connection_pieces(pieces, edges)
    edges, node_ids = build_edges(corridor, town_area, extra)
    groups = components(edges)
    dropped = groups[1:]
    dropped_km = sum(e["length_m"] for g in dropped for e in g) / 1000.0
    keep = {id(e) for e in groups[0]}
    edges = [e for e in edges if id(e) in keep]
    for i, e in enumerate(edges):
        e["id"] = i
    used = {n for e in edges for n in (e["from"], e["to"])}
    node_ids = {n: p for n, p in node_ids.items() if n in used}
    connect_info = {"linked": linked, "unreachable": unreachable, "extra_pieces": len(extra),
                    "dropped_groups": len(dropped), "dropped_km": dropped_km}
    log(f"Conexión: {linked} pedazos sueltos conectados con {len(extra)} tramos de OSM; "
        f"descartados {len(dropped)} sin camino ({dropped_km:.1f} km)")
    log(f"Pueblos y ciudades: {len(towns)} ({', '.join(t['name'] for t in sorted(towns, key=lambda t: -t['population'])[:12])}...)")
    log(f"Tramos en el corredor: {len(edges)}, nodos: {len(node_ids)}")
    paths = find_main_paths(edges, posts, to_xy)
    validation = {}
    route_lines = []
    for label, found_path in paths.items():
        if not found_path:
            validation[label] = None
            continue
        path, line = found_path
        for e, _ in path:
            e["main_path"] = True   # el recorrido manejable del piloto
        validation[label] = compare_with_posts(path, line, posts, to_xy)
        route_lines.append(line)
    route_edges = [e for e in edges if e["is_route"]]

    # Error de la proyección: largo proyectado vs. largo geodésico real (sobre todo el grafo).
    total_proj = sum(e["length_m"] for e in edges)
    total_geo = sum(e["geodesic_m"] for e in edges)
    proj_err = (total_proj - total_geo) / total_geo * 100

    # --- MVP (marco de la provincia, "skip_unpaved_roads", D-054): sin caminos de tierra rurales ---
    # Se sacan DESPUÉS de encontrar el recorrido de la ruta: lo que es parte del recorrido se queda
    # siempre (en OSM hay tramos de la RN 188 cerca de Lincoln sin superficie cargada, que valen
    # "de tierra": sacarlos antes cortaba la ruta). Las calles de los pueblos quedan aunque sean
    # de tierra (sin ellas no hay manzanas). Ejemplo: un "unclassified" de tierra entre dos campos -> afuera.
    frame_cfg = load_frame(region)
    if frame_cfg and frame_cfg.get("skip_unpaved_roads"):
        before = len(edges)
        edges = [e for e in edges if e.get("main_path") or e["highway"] in streets or e["surface"] not in UNPAVED]
        log(f"Sin caminos de tierra (MVP): {before - len(edges)} de {before} tramos afuera (el recorrido de la ruta queda entero)")

    # --- Marco común (provincia, D-051): cada camino de OSM y cada pueblo los arma UNA región ---
    # Registro en SourceArt/Geo/_<marco>/owners.json. Ejemplo: Pergamino lo tiene la RN 8; el
    # corredor de la RN 188 norte, que también pasa por ahí, no repite sus calles ni sus casas.
    if proj_params.get("frame"):
        reg_path = os.path.join(ROOT, "SourceArt", "Geo", f"_{proj_params['frame']}", "owners.json")
        os.makedirs(os.path.dirname(reg_path), exist_ok=True)
        reg = json.load(open(reg_path, encoding="utf-8")) if os.path.isfile(reg_path) else {"ways": {}, "towns": {}}
        me = region["id"]
        for kind in ("ways", "towns"):
            reg[kind] = {k: v for k, v in reg[kind].items() if v != me}
        before_e, before_t = len(edges), len(towns)
        edges = [e for e in edges if str(e["osm_way"]) not in reg["ways"]]
        towns = [t for t in towns if t["name"] not in reg["towns"]]
        for e in edges:
            reg["ways"][str(e["osm_way"])] = me
        for t in towns:
            reg["towns"][t["name"]] = me
        with open(reg_path, "w", encoding="utf-8") as f:
            json.dump(reg, f)
        log(f"Marco {proj_params['frame']}: {before_e - len(edges)} tramos y {before_t - len(towns)} pueblos ya eran de otra región")

    # --- Archivos ---
    region_out = {"id": region["id"], "name": region["name"], "osm_date": region["osm_date"],
                  "route": region["route"], "corridor_m": region["corridor_m"], "projection": proj_params,
                  "axes": "x = este (m), y = norte (m), origen en el mojón de inicio; Unreal: X = x*100, Y = -y*100 (cm)",
                  "attribution": ["© colaboradores de OpenStreetMap (ODbL)",
                                  "Mojones: Dirección Nacional de Vialidad / Observatorio Nacional de Transporte (datos.gob.ar)"],
                  "generated": time.strftime("%Y-%m-%d %H:%M")}
    with open(os.path.join(out_dir, "region.json"), "w", encoding="utf-8") as f:
        json.dump(region_out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "roads.json"), "w", encoding="utf-8") as f:
        json.dump({"nodes": {n: [round(p[0], 2), round(p[1], 2)] for n, p in node_ids.items()},
                   "edges": edges}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out_dir, "towns.json"), "w", encoding="utf-8") as f:
        json.dump(sorted(towns, key=lambda t: -t["population"]), f, ensure_ascii=False, indent=1)
    # Mojones del juego (cada 1 km exacto sobre la ruta real) y los oficiales aparte.
    ida = paths.get("ida (km creciente)")
    route_label = "RN " + region["route"]["ref"].replace("RN", "").strip()
    game_posts = game_kmposts(ida[0], ida[1], posts, to_xy, route_label) if ida else []
    with open(os.path.join(out_dir, "kmposts.json"), "w", encoding="utf-8") as f:
        json.dump(game_posts, f, ensure_ascii=False, indent=0)
    with open(os.path.join(out_dir, "kmposts_official.json"), "w", encoding="utf-8") as f:
        json.dump([{"route": region["route"]["ref"], "km": km, "xy": [round(x, 2), round(y, 2)]} for km, (x, y) in posts_xy],
                  f, ensure_ascii=False, indent=0)
    log(f"Mojones del juego: {len(game_posts)} (km {game_posts[0]['km'] if game_posts else '-'} a {game_posts[-1]['km'] if game_posts else '-'})")
    write_preview(os.path.join(out_dir, "preview.png"), edges, posts_xy, corridor, route_lines, route_label)

    # --- Informe ---
    by_class = defaultdict(float)
    for e in edges:
        by_class[e["highway"]] += e["length_m"] / 1000.0
    lanes_src = Counter(e["lanes_source"] for e in edges)
    surf_src = Counter(e["surface_source"] for e in edges)
    route_lanes = Counter((e["lanes"], e["lanes_source"]) for e in route_edges)
    bridges = [e for e in edges if e["bridge"]]
    route_surface = Counter(e["surface"] for e in route_edges)
    lines = [f"# Informe del corredor {region['name']}", "",
             f"Generado {region_out['generated']} con OSM del {region['osm_date']} y mojones de Vialidad (2018/2019).", "",
             "## Validación del largo (mojones oficiales)", ""]
    ok_all = True
    for label, v in validation.items():
        if not v:
            ok_all = False
            lines.append(f"- **{label}**: FALLA — no hay camino continuo de punta a punta")
            continue
        within = v["error_pct"] is not None and abs(v["error_pct"]) < 1.0
        ok_all = ok_all and within
        lines.append(f"- **{label}**: recorrido de {v['largo_total_m'] / 1000:.3f} km. Donde el trazado coincide con los mojones "
                     f"({v['coinciden_mojones']} de {v['mojones']}): {v['coincidente_juego_m'] / 1000:.3f} km en el juego vs. "
                     f"{v['coincidente_oficial_m'] / 1000:.3f} km medidos por Vialidad -> error {v['error_pct']:+.3f} %; "
                     f"peor kilómetro {v['peor_km']['m_por_km']:+.0f} m (km {v['peor_km']['km']}). {'OK' if within else 'FUERA DE TOLERANCIA'}")
        for var in v["variantes"]:
            lines.append(f"  - Variante km {var['km_desde']}-{var['km_hasta']}: la ruta actual mide {var['nuevo_m'] / 1000:.2f} km; "
                         f"el trazado viejo de los mojones, {var['viejo_m'] / 1000:.2f} km.")
        if v["fuera_de_la_relacion_m"]:
            lines.append(f"  - Tramos del recorrido fuera de la relación de la {region['route']['ref']} en OSM: "
                         + ", ".join(f"{k}: {m / 1000:.2f} km" for k, m in v["fuera_de_la_relacion_m"].items()))
    # Conectividad: ¿se puede llegar a todas las calles desde la ruta? Lo que no está conectado a
    # la red principal se informa (calles cortadas en el borde del círculo del pueblo, etc.).
    groups = components(edges)
    total_km = sum(e["length_m"] for e in edges) / 1000.0
    main_km = sum(e["length_m"] for e in groups[0]) / 1000.0
    loose = [g for g in groups[1:] if sum(e["length_m"] for e in g) > 50.0]
    lines += ["", "## Conectividad", "",
              f"- Red conectada a la {route_label}: {main_km:.1f} de {total_km:.1f} km ({main_km / total_km * 100:.1f} %).",
              f"- Pedazos que estaban sueltos (sus accesos salen del corredor): {connect_info['linked']} conectados agregando "
              f"{connect_info['extra_pieces']} tramos reales de OSM.",
              f"- Descartados por no tener camino a la red en 15 km: {connect_info['dropped_groups']} pedazos, "
              f"{connect_info['dropped_km']:.1f} km.",
              f"- Sueltos que quedan: {len(loose)}."]
    for g in loose[:8]:
        e = max(g, key=lambda x: x["length_m"])
        lines.append(f"  - {sum(x['length_m'] for x in g) / 1000:.2f} km: {e['highway']} {e['name'] or e['ref'] or '(sin nombre)'} cerca de "
                     f"({e['xy'][0][0]:.0f}, {e['xy'][0][1]:.0f})")
    lines += ["", "## Pueblos y ciudades", ""] + [
        f"- {t['name']} ({t['place']}, {t['population']} hab. según OSM): a {t['distance_m'] / 1000:.1f} km de la ruta, calles en {t['radius_m'] / 1000:.1f} km a la redonda"
        for t in sorted(towns, key=lambda t: -t["population"])]
    lines += ["", f"Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): {proj_err:+.4f} %", "",
              "## Contenido", "",
              f"- Tramos: {len(edges)}, nodos: {len(node_ids)}, corredor de {region['corridor_m']} m por lado.",
              "- Km por clase: " + ", ".join(f"{k} {v:.1f}" for k, v in sorted(by_class.items(), key=lambda i: -i[1])),
              f"- Carriles: {dict(lanes_src)} (default = OSM no lo dice, se usa el de la clase).",
              f"- Superficie: {dict(surf_src)}.",
              f"- {route_label} (tramos de la ruta): carriles {dict(sorted(route_lanes.items()))}; superficie {dict(route_surface)}.",
              f"- Puentes: {len(bridges)} tramos, {sum(e['length_m'] for e in bridges) / 1000:.2f} km.",
              f"- Rotondas: {sum(1 for e in edges if e['roundabout'])} tramos.",
              "", "Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).", ""]
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log("\n".join(lines))
    log(f"ROADS_RESULT {'OK' if ok_all else 'FALLA'} ({time.time() - t0:.0f} s) -> {out_dir}")


if __name__ == "__main__":
    main()
