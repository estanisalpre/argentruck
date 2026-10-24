"""city_blocks.py — arma UNA MANZANA de ciudad o pueblo a la manera argentina (D-065). Es una biblioteca: la usan
build_city_test.py (la manzana de prueba) y, más adelante, build_towns.py (las manzanas reales de OSM).

Entra el contorno de la manzana (el borde del cordón, en metros, x este / y norte) y sale todo lo que va arriba:
  1. CORDÓN: 15 cm de alto y de ancho, con las esquinas redondeadas (radio de 4 m).
  2. VEREDA: de 3 m (manzana con casas) o 4 m (plaza), de baldosas; cada casa tiene SU vereda (cada dueño la hizo
     de un color: gris, blanca, amarilla, rosada o terracota; ver city_style.json).
  3. CASAS Y EDIFICIOS sobre la línea municipal, pegados uno al lado del otro (entre medianeras), elegidos al azar
     entre los modelos que entran en lo que queda de frente; si no entra ninguno, un muro (terreno baldío).
     Cada uno con un color de pared de la paleta. Ejemplo: lado de 84 m -> casa 8,7 m + edificio 12,7 m + ...
  4. FAROLES: 3 por cuadra de cada lado, a 0,5 m del cordón, con el brazo hacia la calle.
  5. ÁRBOLES en cazuelas de 0,9 m, cada 7 a 11 m, lejos de los faroles y de las esquinas.
     Y de noche, LUZ EN LAS VENTANAS de la mitad de las casas (cada una la apaga a una hora distinta).
  6. PLAZA (kind = "plaza"): pasto, caminos en diagonal de esquina a esquina, una rueda en el medio y árboles sueltos.
Todo sale igual cada vez para la misma semilla (rng).

Salida (lo lee UGeoImportLibrary::BuildCityMeshes y SpawnCityProps en Unreal):
  surfaces: [{"group": "curb", "z": 0.17, "pts": [[x, y], ...], "tris": [0, 1, 2, ...], "uv_angle": 0.0}]
  walls:    [{"group": "curb", "ring": [[x, y], ...], "z0": -0.28, "z1": 0.17, "facing": "out"}]
  props:    [{"m": "CITY_HOUSE", "x": .., "y": .., "z": .., "yaw": 90.0, "sx": 1.0, "c": [r, g, b], "a": 1.0, "w": 1.0, "off": 23.5}]
            (c = color de la pared, a = cuánto se repinta, w = 1 si de noche tiene luz en las ventanas, off = hora en que la apaga)
  lamps:    [{"x": .., "y": .., "z": .., "yaw": ..}]       trees: [{"m": "TREE_CITY", "x": .., "y": .., "z": .., "yaw": .., "s": 1.0}]
  "yaw" ya está en grados de Unreal: el modelo (que mira a +Y de Unreal) queda mirando hacia la calle.
"""
import json
import math
import os

import mapbox_earcut
import numpy as np
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

GROUPS = ["street", "curb", "sidewalk_0", "sidewalk_1", "sidewalk_2", "sidewalk_3", "sidewalk_4", "lot", "park", "pit"]


def load_style():
    with open(os.path.join(HERE, "city_style.json"), encoding="utf-8") as f:
        return json.load(f)


def load_catalog():
    with open(os.path.join(ROOT, "SourceArt", "City", "catalog.json"), encoding="utf-8") as f:
        return {m["id"]: m for m in json.load(f)["models"]}


def srgb_linear(h):
    """'#F3DFA2' -> [r, g, b] lineal (los colores de vértice de los modelos están en lineal)."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [round(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4, 4) for v in c]


def ue_yaw(fx, fy):
    """Giro de Unreal (grados) para que un modelo que mira a +Y de Unreal mire hacia (fx, fy) (x este, y norte).
    Ejemplo: mirar al norte (0, 1) -> en Unreal es -Y -> 180°."""
    FX, FY = fx, -fy
    return round(math.degrees(math.atan2(-FX, FY)), 2)


def weighted(rng, items, weight):
    """Uno al azar según su peso. Ejemplo: weighted(rng, modelos, lambda m: m["weight"])."""
    total = sum(weight(i) for i in items)
    if total <= 0:
        return None
    r = rng.uniform(0, total)
    for i in items:
        r -= weight(i)
        if r <= 0:
            return i
    return items[-1]


def polygons(geom):
    """Lista de polígonos (una geometría puede ser polígono, multipolígono o colección)."""
    if geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    return [g for g in getattr(geom, "geoms", []) if g.geom_type == "Polygon" and g.area > 0.01]


def add_surface(out, group, geom, z, uv_angle):
    """Triangula una superficie plana (con agujeros) y la agrega. Ejemplo: la vereda de una casa, a 0,17 m."""
    for poly in polygons(geom):
        poly = poly.buffer(0)
        for p in polygons(poly):
            rings = [list(p.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in p.interiors]
            pts = np.array([q for r in rings for q in r], dtype=np.float64)
            if len(pts) < 3:
                continue
            ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
            idx = mapbox_earcut.triangulate_float64(pts, ends)
            if len(idx) == 0:
                continue
            out["surfaces"].append({"group": group, "z": round(z, 3), "pts": [[round(x, 3), round(y, 3)] for x, y in pts],
                                    "tris": [int(i) for i in idx], "uv_angle": round(uv_angle, 2)})


def add_wall(out, group, ring_geom, z0, z1, facing):
    """Pared vertical a lo largo de un anillo (cordón: mirando afuera; borde de una cazuela: mirando adentro)."""
    for poly in polygons(ring_geom):
        out["walls"].append({"group": group, "ring": [[round(x, 3), round(y, 3)] for x, y in list(poly.exterior.coords)[:-1]],
                             "z0": round(z0, 3), "z1": round(z1, 3), "facing": facing})


def largest(geom):
    """El polígono más grande (una manzana de forma rara, al achicarla, puede quedar en dos pedazos)."""
    ps = polygons(geom)
    return max(ps, key=lambda g: g.area) if ps else Polygon()


def ccw(poly):
    poly = largest(poly) if poly.geom_type != "Polygon" else poly
    if poly.is_empty:
        return poly
    return poly if poly.exterior.is_ccw else Polygon(list(poly.exterior.coords)[::-1])


def sides(poly, min_len=12.0):
    """Los lados de la manzana (de esquina a esquina), sin los vértices de más. Ejemplo: un cuadrado -> 4 lados.
    Cada lado: (A, B, largo, dirección unitaria, normal hacia la calle). El anillo va antihorario: la calle a la derecha."""
    simple = ccw(poly.simplify(1.5))
    if simple.is_empty:
        return []
    pts = list(simple.exterior.coords)[:-1]
    out = []
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        d = np.subtract(b, a)
        L = float(np.hypot(*d))
        if L < min_len:
            continue
        u = d / L
        out.append((np.array(a), np.array(b), L, u, np.array((u[1], -u[0]))))
    return out


def uv_angle_of(poly):
    """Ángulo del lado más largo del rectángulo mínimo: las baldosas van paralelas al cordón."""
    rect = list(poly.minimum_rotated_rectangle.exterior.coords)
    e = max(((rect[i], rect[i + 1]) for i in range(4)), key=lambda ab: math.dist(*ab))
    return math.degrees(math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0]))


# --- Casas y edificios sobre la línea municipal -----------------------------------------------------------------

def pick_building(rng, catalog, style, room, max_depth, town):
    """Un modelo que entre en 'room' m de frente y 'max_depth' de fondo, al azar por tipo y por peso."""
    kinds = dict(style["kind_weights"])
    if town.get("special", 0) >= style.get("special_max_per_town", 1):
        kinds.pop("special", None)
    fits = [m for m in catalog.values() if m["kind"] in kinds and m["width_m"] <= room and m["depth_m"] <= max_depth]
    if not fits:
        return None
    by_kind = {}
    for m in fits:
        by_kind.setdefault(m["kind"], []).append(m)
    kind = weighted(rng, list(by_kind), lambda k: kinds[k])
    return weighted(rng, by_kind[kind], lambda m: m.get("weight", 1))


def place_lots(out, inner, z, rng, catalog, style, town):
    """Pone casas y edificios a lo largo de cada lado de la línea municipal (inner). Devuelve los frentes de cada lote
    [(A, B, normal)] para cortar la vereda de cada casa.
    En las esquinas, el lado siguiente empieza donde termina el fondo de la última casa del lado anterior."""
    lots = []
    sds = sides(inner, min_len=4.0)
    if not sds:
        return lots
    rect = inner.minimum_rotated_rectangle
    r = list(rect.exterior.coords)
    short = min(math.dist(r[0], r[1]), math.dist(r[1], r[2]))
    max_depth = max(6.0, min(32.0, short / 2.0 - 0.5))
    carry, first_depth = 0.0, 0.0
    colors = [srgb_linear(c) for c in style["wall_colors"]]
    wall = catalog.get("BRICK_WALL")
    for k, (A, B, L, u, n) in enumerate(sds):
        s = carry
        end = L - (first_depth if k == len(sds) - 1 else 0.0)
        last_depth = 0.0
        while end - s > 0.5:
            room = end - s
            m = None if rng.random() < style.get("vacant_chance", 0.0) else pick_building(rng, catalog, style, room, max_depth, town)
            if m is None:
                # Terreno baldío: un muro de ladrillo del ancho que quede (o de un lote, 8,66 m).
                w = room if room < 12.0 else min(room, 8.66)
                if wall and w >= style.get("vacant_min_m", 2.0):
                    p = A + u * (s + w / 2)
                    out["props"].append({"m": "BRICK_WALL", "x": round(float(p[0]), 3), "y": round(float(p[1]), 3), "z": round(z, 3),
                                         "yaw": ue_yaw(*n), "sx": round(w / wall["width_m"], 4), "c": [1, 1, 1], "a": 0.0})
                    lots.append((A + u * s, A + u * (s + w), n))
                s += w
                last_depth = 0.0
                continue
            if m["kind"] == "special":
                town["special"] = town.get("special", 0) + 1
            w = m["width_m"]
            p = A + u * (s + w / 2)
            a = 0.0
            if m.get("tint", True):
                # Los modelos que llegaron sin colores (todo gris) se pintan SIEMPRE: si no, quedan grises.
                chance = {"auto": 1.0, "colored": style["tint_chance_colored"]}.get(m.get("paint"), style["tint_chance"])
                a = 1.0 if rng.random() < chance else 0.0
            lit = 1.0 if m.get("windows", 0) > 0 and rng.random() < style["window_light_chance"] else 0.0
            out["props"].append({"m": m["id"], "x": round(float(p[0]), 3), "y": round(float(p[1]), 3), "z": round(z, 3),
                                 "yaw": ue_yaw(*n), "sx": 1.0, "c": rng.choice(colors), "a": a,
                                 "w": lit, "off": round(rng.uniform(*style["window_off_hours"]), 2)})
            lots.append((A + u * s, A + u * (s + w), n))
            if k == 0 and s == carry:
                first_depth = m["depth_m"]
            s += w
            last_depth = m["depth_m"]
        carry = last_depth if end >= L - 0.5 else 0.0
    return lots


# --- Faroles y árboles de la vereda -----------------------------------------------------------------------------

def place_lamps(out, curb_sides, z, style):
    """3 faroles por lado (en 1/6, 3/6 y 5/6 del lado), a 0,5 m del cordón. Devuelve sus posiciones por lado."""
    n_per = style["lamps_per_side"]
    off = style["lamp_curb_offset_m"]
    per_side = []
    for A, B, L, u, n in curb_sides:
        here = []
        for k in range(n_per):
            t = (2 * k + 1) / (2 * n_per) * L
            p = A + u * t - n * off
            out["lamps"].append({"x": round(float(p[0]), 3), "y": round(float(p[1]), 3), "z": round(z, 3), "yaw": ue_yaw(*n)})
            here.append(t)
        per_side.append(here)
    return per_side


def place_trees(out, curb_sides, lamps_at, z, rng, catalog, style):
    """Árboles en cazuelas a lo largo de cada lado. Devuelve los cuadrados de las cazuelas (se recortan de la vereda)."""
    pits = []
    trees = [m for m in catalog.values() if m["kind"] == "tree" and m.get("use") == "sidewalk"]
    if not trees or rng.random() > style["trees_block_chance"]:
        return pits
    off, half = style["tree_curb_offset_m"], style["tree_pit_m"] / 2
    lo, hi = style["tree_spacing_m"]
    clear = style["tree_corner_clear_m"]
    for (A, B, L, u, n), lamps in zip(curb_sides, lamps_at):
        t = clear + rng.uniform(0, lo)
        while t < L - clear:
            if all(abs(t - lt) > style["tree_lamp_clear_m"] for lt in lamps) and rng.random() > style["tree_skip_chance"]:
                p = A + u * t - n * off
                m = weighted(rng, trees, lambda m: m.get("weight", 1))
                s = rng.uniform(*style["tree_scale"])
                out["trees"].append({"m": m["id"], "x": round(float(p[0]), 3), "y": round(float(p[1]), 3), "z": round(z - 0.06, 3),
                                     "yaw": round(rng.uniform(0, 360), 1), "s": round(s, 3)})
                corners = [p + u * a * half + n * b * half for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                pits.append(Polygon(corners))
            t += rng.uniform(lo, hi)
    return pits


# --- Plaza -----------------------------------------------------------------------------------------------------

def plaza(out, inner, z, rng, catalog, style, uv):
    """Pasto, caminos en diagonal (baldosas) de esquina a esquina y una rueda en el medio; árboles en el pasto."""
    c = inner.centroid
    corners = list(ccw(inner.simplify(1.5)).exterior.coords)[:-1]
    paths = [LineString([q, (c.x, c.y)]).buffer(style["plaza_path_m"] / 2, cap_style=2) for q in corners]
    paths.append(Point(c.x, c.y).buffer(style["plaza_center_radius_m"]))
    paths = unary_union(paths).intersection(inner)
    grass = inner.difference(paths)
    add_surface(out, "sidewalk_0", paths, z, uv)
    add_surface(out, "park", grass, z, uv)
    pool = [m for m in catalog.values() if m["kind"] == "tree"]
    count = int(grass.area / 1000.0 * style["plaza_trees_per_1000m2"])
    minx, miny, maxx, maxy = grass.bounds
    placed = []
    tries = 0
    while len(placed) < count and tries < count * 40:
        tries += 1
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if not grass.buffer(-2.5).contains(p) or any(p.distance(q) < 7.0 for q in placed):
            continue
        placed.append(p)
        m = weighted(rng, pool, lambda m: m.get("weight", 1))
        out["trees"].append({"m": m["id"], "x": round(p.x, 3), "y": round(p.y, 3), "z": round(z, 3),
                             "yaw": round(rng.uniform(0, 360), 1), "s": round(rng.uniform(*style["tree_scale"]), 3)})


# --- La manzana --------------------------------------------------------------------------------------------------

def make_block(out, poly, kind, z_street, rng, catalog, style, town):
    """Agrega a 'out' una manzana completa. poly = borde del cordón (Polygon, m); kind = "built", "plaza" o "walk" (manzana
    angosta: toda de vereda, sin casas; también si adentro de la vereda no queda lugar);
    z_street = altura de la calle (m). Ejemplo: make_block(out, box(0, 0, 90, 90), "built", 0.03, rng, cat, style, {})."""
    ch, cw, r = style["curb_height_m"], style["curb_width_m"], style["corner_radius_m"]
    W = style["sidewalk_m"]["plaza" if kind == "plaza" else "built"]
    poly = ccw(poly)
    uv = uv_angle_of(poly)
    z = z_street + ch
    rounded = poly.buffer(-r, join_style=1, quad_segs=6).buffer(r, join_style=1, quad_segs=6)   # esquinas redondeadas
    curb_in = rounded.buffer(-cw, join_style=1, quad_segs=6)
    inner = largest(poly.buffer(-W, join_style=2))                                              # línea municipal
    if inner.is_empty or inner.area < 30.0:
        kind = "walk"
    # Cordón: arriba y la cara que da a la calle (hasta 30 cm bajo la calle, para que no quede luz).
    add_surface(out, "curb", rounded.difference(curb_in), z, uv)
    add_wall(out, "curb", rounded, z_street - 0.3, z, "out")
    curb_sides = sides(curb_in)
    lamps_at = place_lamps(out, curb_sides, z, style)
    if kind == "walk":
        add_surface(out, "sidewalk_0", curb_in, z, uv)
        return
    pits = place_trees(out, curb_sides, lamps_at, z, rng, catalog, style) if kind == "built" else []
    walk = curb_in.difference(inner)
    if pits:
        holes = unary_union(pits)
        walk = walk.difference(holes)
        add_surface(out, "pit", holes, z - 0.06, uv)
        add_wall(out, "curb", holes, z - 0.06, z, "in")
    styles = style["sidewalk_styles"]
    pick_style = lambda: styles.index(weighted(rng, styles, lambda s: s["weight"]))
    block_style = pick_style()
    if kind == "plaza":
        add_surface(out, f"sidewalk_{block_style}", walk, z, uv)
        plaza(out, inner, z, rng, catalog, style, uv)
        return
    lots = place_lots(out, inner, z, rng, catalog, style, town)
    add_surface(out, "lot", inner, z - 0.01, uv)
    if style.get("sidewalk_style_per_lot"):
        # La vereda de cada casa: el rectángulo desde su frente hasta el cordón (y un poco más).
        taken = []
        for a, b, n in lots:
            quad = Polygon([a, b, b + n * (W + 1.0), a + n * (W + 1.0)]).buffer(0)
            piece = walk.intersection(quad).difference(unary_union(taken)) if taken else walk.intersection(quad)
            if piece.is_empty:
                continue
            taken.append(piece)
            add_surface(out, f"sidewalk_{pick_style()}", piece, z, uv)
        rest = walk.difference(unary_union(taken)) if taken else walk
        add_surface(out, f"sidewalk_{block_style}", rest, z, uv)
    else:
        add_surface(out, f"sidewalk_{block_style}", walk, z, uv)


def new_output():
    return {"format": "city-1", "groups": GROUPS, "surfaces": [], "walls": [], "props": [], "lamps": [], "trees": []}
