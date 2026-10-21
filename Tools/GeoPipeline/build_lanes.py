"""build_lanes.py — carriles del TRÁNSITO de una región (Fase 8, etapa T0; D-062, docs/TRAFFIC.md).

Lee roads.json (con alturas: DESPUÉS de build_terrain.py) y towns_geom.json, y escribe:
  -> SourceArt/Geo/<región>/lanes.json   la red por donde anda el tránsito:
     segments   un tramo de calle o ruta: eje con alturas de la calzada, categoría legal (para la
                velocidad del art. 51 de la Ley 24.449), velocidad de OSM si la hay, dónde NO se puede
                adelantar (curvas, puentes, cerca de cruces) y cuánto se recorta en cada punta para el cruce.
     lanes      un carril = un tramo + sentido + desplazamiento lateral desde el eje. Así pesa poco y
                cambiar de carril es solo cambiar el desplazamiento.
                Ejemplo: RN 188 de doble mano -> dos carriles, a +1,75 m y -1,75 m del eje.
     connectors de qué carril a qué carril se puede seguir en cada punta (giro: recto, derecha,
                izquierda, vuelta). La curva la calcula el juego desde las puntas de los dos carriles.
     junctions  los cruces: tipo, control ("priority" hoy; "signal" cuando haya semáforos: el campo ya
                está), si conviene semáforo (cruces de rutas), y sus BRAZOS de entrada con la prioridad
                de cada uno (lo que un semáforo necesita para armar sus fases).
  y una sección "Tránsito (build_lanes.py)" en report.md (km de carril, cruces, conectividad).
Mano: en Argentina se circula por la DERECHA. Carril 0 = el de la derecha (banquina).
Coordenadas: metros del marco de la región (x este, y norte), como roads.json.

Ejecutar con: Tools/GeoPipeline/run.sh build_lanes.py --region rn188_junin_lincoln
"""
import argparse
import json
import math
import os
import re
import sys
import time
from collections import defaultdict

from shapely import STRtree
from shapely.geometry import Point, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_fields import half_width, load_profiles, profile_of  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

# Importancia de cada clase de calle (para la prioridad en los cruces). Ejemplo: una terciaria que
# llega a la RN 188 (trunk) cede el paso.
RANK = {"motorway": 7, "trunk": 6, "primary": 5, "secondary": 4, "tertiary": 3, "unclassified": 2,
        "residential": 1, "living_street": 0, "service": 0}
URBAN_BUFFER_M = 25.0        # a esto de una manzana, el tramo es "urbano"
NO_PASS_RADIUS_M = 450.0     # curvas más cerradas que esto: no se adelanta (igual que la doble amarilla)
NO_PASS_EXTEND_M = 100.0     # ...y 100 m antes y después
NO_PASS_JUNCTION_M = 60.0    # art. 42: no adelantar cerca de una encrucijada
TURN_STRAIGHT_DEG = 30.0     # giro menor que esto = sigue derecho
TURN_U_DEG = 150.0           # giro mayor = vuelta en U (solo en calles sin salida)
TRIM_MAX_M = 20.0            # recorte máximo de un carril en un cruce
GROUP_M = 35.0               # nodos de cruce más cerca que esto = el MISMO cruce físico (autovías: 4 nodos)
BOUNDARY_M = 300.0           # punta suelta a menos de esto del borde de la región = entrada/salida del mapa
TURN_CODE = {"S": 0, "R": 1, "L": 2, "U": 3}


def log(msg):
    print(f"[build_lanes] {msg}", flush=True)


def category(e, urban):
    """Categoría para la velocidad máxima (art. 51). Ejemplo: la RN 188 dentro de Junín -> route_urban (60)."""
    hw = e["highway"].replace("_link", "")
    if hw == "motorway":
        return "motorway"
    if urban:
        if e["is_route"] or hw in ("trunk", "primary"):
            return "route_urban"
        if hw in ("secondary",):
            return "urban_avenue"
        return "urban_street"
    if hw == "trunk" and e["oneway"]:
        return "semi_motorway"   # autovía: calzadas separadas
    return "rural"


def polyline_dist(pts):
    d = [0.0]
    for a, b in zip(pts, pts[1:]):
        d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return d


def merge(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def no_pass_intervals(e, pts, dist, deg):
    """Dónde NO se puede adelantar en un tramo de doble mano: puentes, curvas cerradas y cerca de cruces."""
    length = dist[-1]
    if e["oneway"]:
        return []
    if e["bridge"]:
        return [[0.0, round(length, 1)]]
    out = []
    for i in range(1, len(pts) - 1):
        ax, ay = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        bx, by = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        if la < 1e-6 or lb < 1e-6:
            continue
        ang = math.acos(max(-1.0, min(1.0, (ax * bx + ay * by) / (la * lb))))
        if ang > 1e-4 and (la + lb) * 0.5 / ang < NO_PASS_RADIUS_M:
            out.append([dist[i] - NO_PASS_EXTEND_M, dist[i] + NO_PASS_EXTEND_M])
    if deg.get(e["from"], 0) >= 3:
        out.append([0.0, NO_PASS_JUNCTION_M])
    if deg.get(e["to"], 0) >= 3:
        out.append([length - NO_PASS_JUNCTION_M, length])
    return [[round(max(0.0, a), 1), round(min(length, b), 1)] for a, b in merge(out) if min(length, b) > max(0.0, a)]


def heading_at(pts, start):
    """Rumbo (grados, 0 = este, antihorario) del tramo en su punta inicial o final, según el dibujo."""
    if start:
        a, b = pts[0], pts[min(1, len(pts) - 1)]
    else:
        a, b = pts[max(0, len(pts) - 2)], pts[-1]
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def norm180(a):
    return (a + 180.0) % 360.0 - 180.0


def strongly_connected(n, succ):
    """Componentes fuertemente conexas (Kosaraju, sin recursión). Devuelve la componente de cada nodo."""
    order, seen = [], [False] * n
    for s in range(n):
        if seen[s]:
            continue
        stack = [(s, 0)]
        seen[s] = True
        while stack:
            v, i = stack[-1]
            if i < len(succ[v]):
                stack[-1] = (v, i + 1)
                w = succ[v][i]
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))
            else:
                order.append(v)
                stack.pop()
    pred = [[] for _ in range(n)]
    for v in range(n):
        for w in succ[v]:
            pred[w].append(v)
    comp = [-1] * n
    c = 0
    for s in reversed(order):
        if comp[s] >= 0:
            continue
        stack = [s]
        comp[s] = c
        while stack:
            v = stack.pop()
            for w in pred[v]:
                if comp[w] < 0:
                    comp[w] = c
                    stack.append(w)
        c += 1
    return comp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", required=True)
    args = ap.parse_args()
    t0 = time.time()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", cfg["id"])
    load = lambda name: json.load(open(os.path.join(out_dir, name), encoding="utf-8"))  # noqa: E731
    roads = load("roads.json")
    terrain = load("terrain.json")
    profiles = load_profiles()
    edges = [e for e in roads["edges"] if len(e["xy"]) >= 2 and e.get("z")]
    if len(edges) < len(roads["edges"]):
        log(f"sin alturas o sin puntos: {len(roads['edges']) - len(edges)} tramos (¿falta build_terrain.py?)")

    # Zona urbana: cerca de las manzanas de los pueblos (build_towns.py).
    blocks = []
    if os.path.isfile(os.path.join(out_dir, "towns_geom.json")):
        for b in load("towns_geom.json")["blocks"]:
            if len(b["pts"]) >= 3:
                blocks.append(Polygon([(p[0], p[1]) for p in b["pts"]]).buffer(URBAN_BUFFER_M))
    tree = STRtree(blocks) if blocks else None

    deg = defaultdict(int)
    for e in edges:
        deg[e["from"]] += 1
        deg[e["to"]] += 1
    roundabout_nodes = {n for e in edges if e["roundabout"] for n in (e["from"], e["to"])}

    # Borde de la región (para marcar las entradas y salidas del mapa).
    bx0, by0 = terrain["x0"], terrain["y0"]
    bx1, by1 = bx0 + terrain["nx"] * terrain["spacing_m"], by0 + terrain["ny"] * terrain["spacing_m"]
    nodes_xy = {k: v for k, v in roads["nodes"].items()}

    # Recorte de cada cruce: el medio ancho de la calle más ancha que llega + 1,5 m.
    trim_at = defaultdict(float)
    for e in edges:
        hw_e = half_width(e, profile_of(e, profiles))
        for n in (e["from"], e["to"]):
            if deg[n] >= 3:
                trim_at[n] = min(TRIM_MAX_M, max(trim_at[n], hw_e + 1.5))

    # 1. Tramos y carriles.
    segments, lanes = [], []
    lane_ends = defaultdict(list)     # nodo -> carriles que TERMINAN ahí (llegan)
    lane_starts = defaultdict(list)   # nodo -> carriles que EMPIEZAN ahí (salen)
    seg_lanes = []                    # por tramo: {dir: [ids de carril, 0 = derecha]}
    for e in edges:
        prof = profile_of(e, profiles)
        lift = prof.get("height_m", 0.0)
        pts = [[round(x, 2), round(y, 2), round(z + lift, 2)] for (x, y), z in zip(e["xy"], e["z"])]
        dist = polyline_dist(pts)
        length = dist[-1]
        if length < 0.5:
            continue
        mid = pts[len(pts) // 2]
        urban = bool(tree is not None and len(tree.query(Point(mid[0], mid[1]), predicate="intersects")))
        n = max(1, e["lanes"])
        lane_w = prof["lane_width_m"]
        if e["oneway"]:
            counts = {(-1 if e["reversed"] else 1): n}
        else:
            fwd = max(1, n // 2)
            counts = {1: fwd, -1: max(1, n - fwd)}
            if n == 1:
                lane_w = (prof["lane_width_m"] + prof["extra_width_m"]) / 2.0   # calle angosta de doble mano
        sid = len(segments)
        segments.append({
            "id": sid, "osm_way": e["osm_way"], "class": e["highway"], "ref": e["ref"], "name": e["name"],
            "category": category(e, urban), "maxspeed_kmh": e["maxspeed_kmh"] or 0, "oneway": e["oneway"],
            "bridge": e["bridge"], "roundabout": e["roundabout"], "lane_width_m": round(lane_w, 2),
            "half_width_m": round(half_width(e, prof), 2), "length_m": round(length, 1),
            "trim_start_m": round(min(trim_at[e["from"]], length * 0.4), 2),
            "trim_end_m": round(min(trim_at[e["to"]], length * 0.4), 2),
            "no_pass": no_pass_intervals(e, pts, dist, deg), "pts": pts,
            "from": e["from"], "to": e["to"],
        })
        by_dir = {}
        for d, count in counts.items():
            ids = []
            for idx in range(count):
                # Distancia a la derecha del sentido de marcha: doble mano, desde el eje; mano única, centrado.
                right = (count - idx - 0.5) * lane_w if not e["oneway"] else ((count - 1) / 2.0 - idx) * lane_w
                lid = len(lanes)
                lanes.append([sid, d, idx, round(right if d == 1 else -right, 3)])
                ids.append(lid)
                (lane_starts[e["from"]] if d == 1 else lane_starts[e["to"]]).append(lid)
                (lane_ends[e["to"]] if d == 1 else lane_ends[e["from"]]).append(lid)
            by_dir[d] = ids
        seg_lanes.append(by_dir)

    def lane_heading(lid, at_end):
        """Rumbo de marcha del carril al llegar (at_end) o al salir."""
        sid, d = lanes[lid][0], lanes[lid][1]
        pts = segments[sid]["pts"]
        h = heading_at(pts, start=(d == 1) != at_end)
        return h if d == 1 else norm180(h + 180.0)

    # 2. Cruces y conectores.
    connectors, junctions = [], []
    junction_of = {}
    stats = defaultdict(int)
    all_nodes = set(lane_ends) | set(lane_starts)
    for node in sorted(all_nodes):
        ins, outs = lane_ends.get(node, []), lane_starts.get(node, [])
        # Agrupar por brazo: (tramo, sentido) -> carriles ordenados de derecha a izquierda.
        approaches, exits = defaultdict(list), defaultdict(list)
        for lid in ins:
            approaches[(lanes[lid][0], lanes[lid][1])].append(lid)
        for lid in outs:
            exits[(lanes[lid][0], lanes[lid][1])].append(lid)
        for group in list(approaches.values()) + list(exits.values()):
            group.sort(key=lambda lid: lanes[lid][2])
        segs_here = {k[0] for k in approaches} | {k[0] for k in exits}
        x, y = nodes_xy.get(node, (0.0, 0.0))
        near_border = min(x - bx0, bx1 - x, y - by0, by1 - y) < BOUNDARY_M
        if deg[node] <= 1 or len(segs_here) <= 1:
            # Punta suelta: si es de una calle importante (terciaria o más) o está en el borde, la región
            # se cortó ahí (el tránsito entra y sale del mapa); si no, es una calle sin salida.
            top_rank = max(RANK.get(segments[sid]["class"].replace("_link", ""), 1) for sid in segs_here)
            kind = "boundary" if (near_border or top_rank >= RANK["tertiary"]) else "end"
        elif node in roundabout_nodes:
            kind = "roundabout"
        elif len(segs_here) == 2:
            kind = "link"
        else:
            kind = "cross"
        stats[kind] += 1
        jid = -1
        if kind != "link":
            jid = len(junctions)
            junction_of[node] = jid
            z = None
            for (sid, d), group in list(approaches.items()) + list(exits.items()):
                p = segments[sid]["pts"]
                z = p[-1][2] if (segments[sid]["to"] == node) else p[0][2]
                break
            # Prioridad de cada brazo: los de la calle más importante (si son 2 o más, la que "sigue")
            # tienen paso; los demás ceden. Si todos son iguales: el de la derecha (art. 41).
            ranks = {k: RANK.get(segments[k[0]]["class"].replace("_link", ""), 1) - (1 if "_link" in segments[k[0]]["class"] else 0)
                     for k in approaches}
            top = max(ranks.values()) if ranks else 0
            n_top = sum(1 for r in ranks.values() if r == top)
            appr = []
            for k, group in sorted(approaches.items()):
                if kind == "roundabout":
                    prio = "major" if segments[k[0]]["roundabout"] else "minor"
                elif len(set(ranks.values())) == 1:
                    prio = "right"
                elif ranks[k] == top and n_top >= 2:
                    prio = "major"
                elif ranks[k] == top and n_top == 1:
                    prio = "major"
                else:
                    prio = "minor"
                appr.append({"segment": k[0], "dir": k[1], "heading_deg": round(lane_heading(group[0], True), 1),
                             "rank": ranks[k], "priority": prio, "lanes": group})
            # Semáforo a futuro: cruce a nivel de dos rutas con número distinto. Ejemplo: RN 188 y RN 7 en Junín.
            refs = {r for a in appr for r in segments[a["segment"]]["ref"].split(";") if r.strip()}
            signal_candidate = kind == "cross" and top < RANK["motorway"] and len(refs) >= 2
            if signal_candidate:
                stats["signal_candidate"] += 1
            junctions.append({"id": jid, "node": node, "x": round(x, 2), "y": round(y, 2), "z": z, "kind": kind,
                              "control": "none" if kind in ("end", "boundary") else "priority",
                              "signal_candidate": signal_candidate, "approaches": appr, "connectors": []})

        # Conectores: de cada brazo de llegada a cada brazo de salida (no al mismo tramo, salvo en
        # una calle sin salida: vuelta en U).
        for (sa, da), ain in approaches.items():
            h_in = lane_heading(ain[0], True)
            for (sb, db), bout in exits.items():
                if sa == sb and kind != "end":
                    continue
                turn = norm180(lane_heading(bout[0], False) - h_in)
                if sa == sb:
                    code = "U"
                elif abs(turn) > TURN_U_DEG:
                    continue   # vuelta en U en un cruce: no
                elif abs(turn) < TURN_STRAIGHT_DEG:
                    code = "S"
                else:
                    code = "L" if turn > 0 else "R"
                if code == "R":
                    pairs = [(ain[0], bout[0])]
                elif code in ("L", "U"):
                    pairs = [(ain[-1], bout[-1])]
                else:
                    # Recto: carril a carril; si cambia la cantidad, los de afuera se juntan o se abren.
                    pairs = {(ain[min(i, len(ain) - 1)], bout[i]) for i in range(len(bout))}
                    pairs |= {(ain[i], bout[min(i, len(bout) - 1)]) for i in range(len(ain))}
                    pairs = sorted(pairs)
                for a, b in pairs:
                    cid = len(connectors)
                    connectors.append([a, b, jid, TURN_CODE[code]])
                    if jid >= 0:
                        junctions[jid]["connectors"].append(cid)

    # 2b. Cruce físico: une los nodos de cruce cercanos (una autovía que cruza otra son 2 a 4 nodos de
    # OSM). Un semáforo futuro maneja el GRUPO entero. Ejemplo: RN 7 x 054-01 en Junín -> 4 nodos, 1 grupo.
    parent = list(range(len(junctions)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    crossing = [j for j in junctions if j["kind"] in ("cross", "roundabout")]
    cell = defaultdict(list)
    for j in crossing:
        cell[(int(j["x"] // GROUP_M), int(j["y"] // GROUP_M))].append(j["id"])
    for j in crossing:
        cx, cy = int(j["x"] // GROUP_M), int(j["y"] // GROUP_M)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k in cell.get((cx + dx, cy + dy), []):
                    o = junctions[k]
                    if k != j["id"] and math.hypot(o["x"] - j["x"], o["y"] - j["y"]) < GROUP_M:
                        parent[find(k)] = find(j["id"])
    groups = {}
    for j in junctions:
        j["group"] = groups.setdefault(find(j["id"]), len(groups))
    signal_groups = {j["group"] for j in junctions if j["signal_candidate"]}
    for j in junctions:
        if j["group"] in signal_groups and j["kind"] == "cross":
            j["signal_candidate"] = True
    stats["signal_candidate"] = len(signal_groups)

    # 3. Conectividad: ¿se puede ir de cualquier carril a cualquier otro? (si no, el tránsito se traba).
    succ = [[] for _ in lanes]
    for a, b, _, _ in connectors:
        succ[a].append(b)
    # En el borde de la región el tránsito sale del mapa y vuelve a entrar: para medir, se cuenta como
    # conectado (lo que llega al borde sigue por lo que sale de ahí).
    for node, jid in junction_of.items():
        if junctions[jid]["kind"] == "boundary":
            for a in lane_ends.get(node, []):
                succ[a].extend(lane_starts.get(node, []))
    comp = strongly_connected(len(lanes), succ)
    lane_len = [segments[l[0]]["length_m"] for l in lanes]
    comp_len = defaultdict(float)
    for i, c in enumerate(comp):
        comp_len[c] += lane_len[i]
    total_len = sum(lane_len) or 1.0
    main_comp = max(comp_len, key=comp_len.get) if comp_len else -1
    main_share = comp_len.get(main_comp, 0.0) / total_len
    dead = sum(1 for i in range(len(lanes)) if not succ[i])   # sin salida (y sin borde)
    for i, c in enumerate(comp):
        if c != main_comp:
            lanes[i].append(0)   # 5.º valor: 1 = en la red principal (el tránsito aparece solo ahí)
        else:
            lanes[i].append(1)

    out = {
        "format": {
            "segments": "pts [x, y, z] en m (x este, y norte, z = calzada); category = art. 51 Ley 24.449; "
                        "no_pass = [desde, hasta] en m del dibujo; trim_* = recorte para el cruce",
            "lanes": "[tramo, sentido (1 = como el dibujo, -1 = al revés), índice (0 = derecha), "
                     "desplazamiento m (+ = a la derecha del dibujo), en la red principal (1/0)]",
            "connectors": "[carril que llega, carril que sale, cruce (-1 = solo continuación), giro (0 recto, 1 derecha, 2 izquierda, 3 vuelta)]",
            "junctions": "kind: cross | roundabout | end | boundary; control: priority | signal (futuro) | none; "
                         "approaches = brazos de llegada con su prioridad (major | minor | right); "
                         "group = cruce físico (varios nodos juntos: el semáforo futuro maneja el grupo)",
        },
        "region": cfg["id"], "frame": cfg.get("frame", ""),
        "segments": segments, "lanes": lanes, "connectors": connectors, "junctions": junctions,
    }
    with open(os.path.join(out_dir, "lanes.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    lane_km = total_len / 1000.0
    cats = defaultdict(float)
    for l in lanes:
        cats[segments[l[0]]["category"]] += segments[l[0]]["length_m"] / 1000.0
    log(f"{len(segments)} tramos, {len(lanes)} carriles ({lane_km:.0f} km), {len(connectors)} conectores, "
        f"cruces {stats['cross']}, rotondas {stats['roundabout']}, sin salida {stats['end']}, bordes {stats['boundary']}, "
        f"para semáforo {stats['signal_candidate']}; red principal {main_share * 100:.1f} %, carriles sin salida {dead}")

    report = os.path.join(out_dir, "report.md")
    text = open(report, encoding="utf-8").read() if os.path.isfile(report) else ""
    text = re.sub(r"\n## Tránsito \(build_lanes\.py\).*?(?=\n## |\Z)", "", text, flags=re.S).rstrip("\n") + "\n"
    text += (f"\n## Tránsito (build_lanes.py)\n\n"
             f"- {len(segments)} tramos, {len(lanes)} carriles ({lane_km:.0f} km de carril), {len(connectors)} conectores.\n"
             f"- Cruces: {stats['cross']}; rotondas (puntos): {stats['roundabout']}; calles sin salida: {stats['end']}; "
             f"entradas/salidas en el borde: {stats['boundary']}; continuaciones: {stats['link']}.\n"
             f"- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): {stats['signal_candidate']}.\n"
             f"- Red principal (de cualquier carril se llega a cualquier otro): {main_share * 100:.1f} % del largo; "
             f"carriles sin salida: {dead}.\n"
             f"- Km de carril por categoría: " + ", ".join(f"{k} {v:.0f}" for k, v in sorted(cats.items())) + ".\n")
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)
    log(f"listo en {time.time() - t0:.0f} s -> {os.path.join(out_dir, 'lanes.json')}")


if __name__ == "__main__":
    main()
