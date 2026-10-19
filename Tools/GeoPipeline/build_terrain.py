"""build_terrain.py
Etapa 2 de la Fase 7 (D-043): RELIEVE de la región y ALTURA de cada ruta (terraplenes, puentes y
distribuidores a distinto nivel). Se corre DESPUÉS de build_roads.py (completa su roads.json).

Ejemplo:
  Tools/GeoPipeline/run.sh build_roads.py   --region rn8_pilar_pergamino
  Tools/GeoPipeline/run.sh build_terrain.py --region rn8_pilar_pergamino
  -> SourceArt/Geo/RN8/terrain.json + terrain.u16 (alturas) y roads.json con "z"/"zg" por punto

Qué hace:
  1. Baja (una vez) los pedazos de 1° x 1° de Copernicus DEM GLO-30 que tocan la región.
  2. Grilla de alturas cada 40 m en metros de la región. El DEM es "de superficie" (incluye
     árboles y techos): se le sacan los objetos de menos de ~200 m (apertura morfológica) y se
     suaviza (gaussiana de ~80 m). En la pampa el relieve real es suave: queda el terreno.
  3. Cada ruta se densifica (un punto cada 20 m) y se le da altura:
       piso (zg) = relieve en ese punto;
       calzada (z) = piso + terraplén de su clase (autopista 0,8 m ... camino rural 0,25 m)
                    + altura de PUENTE si corresponde.
     Puentes de OSM (bridge=yes, layer=1/2):
       - Sobre otra ruta (se cruzan en planta con una de capa más baja): VIADUCTO a 6,5 m por
         capa; las rampas de acceso bajan con 5 % de pendiente por el grafo (también las ramas
         de los distribuidores): "orejas" a distinto nivel.
       - Sobre agua u otra cosa: tablero recto entre sus dos puntas (cruza el bajo del arroyo).
  4. Escribe el relieve (enteros de 16 bits en cm) y completa roads.json.

Relieve: Copernicus DEM GLO-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,
provisto en el marco del programa Copernicus por la Unión Europea y la ESA. Ver D-043.
"""
import argparse
import heapq
import json
import math
import os
import time
import urllib.request
from collections import defaultdict

import numpy as np
import tifffile
from pyproj import Proj
from scipy import ndimage
from shapely import STRtree
from shapely.geometry import LineString

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.environ.get("GEO_CACHE", os.path.expanduser("~/.cache/argentruck-geo"))
DEM_DIR = os.path.join(CACHE, "copernicus_glo30")
DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"

GRID_M = 40.0             # separación de la grilla de relieve
MARGIN_M = 4000.0         # relieve hasta esto más allá de la última ruta
OPENING_M = 200.0         # objetos más chicos que esto (árboles, galpones) se sacan del DEM
SMOOTH_M = 80.0           # suavizado final
STEP_M = 20.0             # un punto de ruta cada 20 m
OVERPASS_M = 6.5          # altura de un viaducto por capa (gálibo ~5 m + tablero)
GRADE = 0.05              # pendiente de las rampas de acceso (5 %)
EMBANK_BLEND_M = 40.0     # en los cruces, el terraplén pasa de una clase a otra en esta distancia
# Terraplén (altura de la calzada sobre el campo) por clase, m.
EMBANKMENT = {"motorway": 0.8, "trunk": 0.8, "primary": 0.6, "secondary": 0.5, "tertiary": 0.4, "unclassified": 0.25,
              "residential": 0.12, "living_street": 0.1}   # calles de pueblo: casi a nivel (las manzanas las rodean)


def log(msg):
    print(msg, flush=True)


# --- 1. Relieve de Copernicus ------------------------------------------------------------------
def tile_name(lat_floor, lon_floor):
    """Ejemplo: (-35, -60) -> Copernicus_DSM_COG_10_S35_00_W060_00_DEM (cubre -35..-34, -60..-59)."""
    ns = f"{'S' if lat_floor < 0 else 'N'}{abs(lat_floor):02d}"
    ew = f"{'W' if lon_floor < 0 else 'E'}{abs(lon_floor):03d}"
    return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"


def load_dem(west, south, east, north):
    """Mosaico del DEM (cada 2 segundos de arco, ~60 m) y su georreferencia (lon/lat del píxel 0,0)."""
    os.makedirs(DEM_DIR, exist_ok=True)
    tiles = {}
    for lat in range(math.floor(south), math.ceil(north)):
        for lon in range(math.floor(west), math.ceil(east)):
            name = tile_name(lat, lon)
            path = os.path.join(DEM_DIR, name + ".tif")
            if not os.path.exists(path):
                log(f"  Bajando {name} ...")
                urllib.request.urlretrieve(DEM_URL.format(name), path + ".part")
                os.replace(path + ".part", path)
            with tifffile.TiffFile(path) as tif:
                page = tif.pages[0]
                tie = page.tags["ModelTiepointTag"].value      # (i, j, k, lon, lat, z)
                scale = page.tags["ModelPixelScaleTag"].value  # (dlon, dlat, dz)
                data = page.asarray()[::2, ::2].astype(np.float32)
            tiles[(lat, lon)] = (data, tie[3], tie[4], scale[0] * 2, scale[1] * 2)
    lats = sorted({k[0] for k in tiles})
    lons = sorted({k[1] for k in tiles})
    sample = next(iter(tiles.values()))
    rows, cols = sample[0].shape
    mosaic = np.zeros((rows * len(lats), cols * len(lons)), dtype=np.float32)
    for (lat, lon), (data, *_rest) in tiles.items():
        r = (lats[-1] - lat) * rows          # el norte arriba
        c = (lon - lons[0]) * cols
        mosaic[r:r + rows, c:c + cols] = data[:rows, :cols]
    top_left = tiles[(lats[-1], lons[0])]
    return mosaic, top_left[1], top_left[2], top_left[3], top_left[4]


def bilinear(grid, fx, fy):
    """Interpolación bilineal en una grilla (fx = columna, fy = fila, en flotante)."""
    h, w = grid.shape
    fx = np.clip(fx, 0, w - 1.001)
    fy = np.clip(fy, 0, h - 1.001)
    x0 = np.floor(fx).astype(np.int64)
    y0 = np.floor(fy).astype(np.int64)
    tx = fx - x0
    ty = fy - y0
    a = grid[y0, x0] * (1 - tx) + grid[y0, x0 + 1] * tx
    b = grid[y0 + 1, x0] * (1 - tx) + grid[y0 + 1, x0 + 1] * tx
    return a * (1 - ty) + b * ty


# --- 3. Alturas de las rutas ------------------------------------------------------------------
def densify(xy, step):
    out = [xy[0]]
    for a, b in zip(xy, xy[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def classify_bridges(edges):
    """Puentes que cruzan en planta otra ruta de capa más baja = viaductos. Devuelve {id: capas}."""
    lines = [LineString(e["xy"]) for e in edges]
    tree = STRtree(lines)
    over = {}
    for i, e in enumerate(edges):
        if not e["bridge"]:
            continue
        for j in tree.query(lines[i], predicate="crosses"):
            o = edges[j]
            if o["layer"] < e["layer"] and {o["from"], o["to"]}.isdisjoint({e["from"], e["to"]}):
                over[e["id"]] = max(over.get(e["id"], 0), e["layer"] - o["layer"])
    return over


def propagate_heights(edges, over):
    """Altura de cada nodo sobre su terraplén: los extremos de los viaductos a 6,5 m por capa y,
    desde ahí, bajando 5 % por el grafo (rampas). Ejemplo: a 60 m del puente -> 6,5 - 3 = 3,5 m."""
    graph = defaultdict(list)
    for e in edges:
        graph[e["from"]].append((e["to"], e["length_m"]))
        graph[e["to"]].append((e["from"], e["length_m"]))
    height = defaultdict(float)
    heap = []
    for e in edges:
        if e["id"] in over:
            h = OVERPASS_M * over[e["id"]]
            for n in (e["from"], e["to"]):
                if h > height[n]:
                    height[n] = h
                    heapq.heappush(heap, (-h, n))
    while heap:
        neg, n = heapq.heappop(heap)
        h = -neg
        if h < height[n] - 1e-6:
            continue
        for m, length in graph[n]:
            hm = h - GRADE * length
            if hm > height[m] + 1e-6:
                height[m] = hm
                heapq.heappush(heap, (-hm, m))
    return height


def write_preview(path, ground, x0, y0, edges):
    """Imagen de control: relieve sombreado (exagerado) con las rutas y los viaductos en rojo."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource
    step = 4
    g = ground[::step, ::step]
    extent = (x0, x0 + g.shape[1] * GRID_M * step, y0, y0 + g.shape[0] * GRID_M * step)
    shade = LightSource(azdeg=315, altdeg=35).shade(g, cmap=plt.cm.terrain, vert_exag=40, blend_mode="soft")
    fig, ax = plt.subplots(figsize=(18, 9))
    ax.imshow(shade, origin="lower", extent=extent)
    for e in edges:
        xs, ys = zip(*e["xy"])
        color, width = ("red", 2.5) if e["bridge_kind"] == "overpass" else ("#222", 0.4)
        ax.plot(xs, ys, color=color, lw=width)
    ax.set_title("Relieve (Copernicus DEM, x40 de exageración) con rutas; en rojo los viaductos")
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(path, dpi=100)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="rn8_pilar_pergamino")
    args = parser.parse_args()
    t0 = time.time()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        region_cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", region_cfg["id"])
    with open(os.path.join(out_dir, "region.json"), encoding="utf-8") as f:
        region = json.load(f)
    with open(os.path.join(out_dir, "roads.json"), encoding="utf-8") as f:
        roads = json.load(f)
    if roads["edges"] and "z" in roads["edges"][0]:
        raise SystemExit("roads.json ya tiene alturas: correr antes build_roads.py (lo regenera limpio)")
    p = region["projection"]
    proj = Proj(proj="tmerc", lat_0=p["lat_0"], lon_0=p["lon_0"], k=1.0, ellps="WGS84")
    ox, oy = p["origin_easting_m"], p["origin_northing_m"]

    # --- 2. Grilla de relieve ---
    xs = [q[0] for q in roads["nodes"].values()]
    ys = [q[1] for q in roads["nodes"].values()]
    x0 = math.floor((min(xs) - MARGIN_M) / GRID_M) * GRID_M
    y0 = math.floor((min(ys) - MARGIN_M) / GRID_M) * GRID_M
    nx = int((max(xs) + MARGIN_M - x0) / GRID_M) + 1
    ny = int((max(ys) + MARGIN_M - y0) / GRID_M) + 1
    gx, gy = np.meshgrid(x0 + np.arange(nx) * GRID_M, y0 + np.arange(ny) * GRID_M)
    lon, lat = proj(gx.ravel() + ox, gy.ravel() + oy, inverse=True)
    lon = np.asarray(lon)
    lat = np.asarray(lat)
    dem, lon_tl, lat_tl, dlon, dlat = load_dem(lon.min() - 0.01, lat.min() - 0.01, lon.max() + 0.01, lat.max() + 0.01)
    log(f"DEM: mosaico {dem.shape} ({time.time() - t0:.0f} s)")
    raw = bilinear(dem, (lon - lon_tl) / dlon - 0.5, (lat_tl - lat) / dlat - 0.5).reshape(ny, nx)
    size = max(3, int(OPENING_M / GRID_M) | 1)
    ground = ndimage.grey_opening(raw, size=(size, size))
    ground = ndimage.gaussian_filter(ground, SMOOTH_M / GRID_M)
    log(f"Relieve: {nx} x {ny} puntos cada {GRID_M:.0f} m, de {ground.min():.1f} a {ground.max():.1f} m "
        f"(DEM crudo hasta {raw.max():.1f} m: árboles y techos sacados)")

    def ground_at(x, y):
        return bilinear(ground, (np.asarray(x) - x0) / GRID_M, (np.asarray(y) - y0) / GRID_M)

    # --- 3. Rutas ---
    edges = roads["edges"]
    over = classify_bridges(edges)
    height = propagate_heights(edges, over)
    node_embank = defaultdict(float)
    for e in edges:
        base = EMBANKMENT.get(e["highway"].replace("_link", ""), 0.25)
        for n in (e["from"], e["to"]):
            node_embank[n] = max(node_embank[n], base)
    bridge_kinds = defaultdict(int)
    for e in edges:
        xy = densify(e["xy"], STEP_M)
        s = np.concatenate([[0.0], np.cumsum([math.dist(a, b) for a, b in zip(xy, xy[1:])])])
        length = s[-1]
        zg = ground_at([q[0] for q in xy], [q[1] for q in xy])
        base = EMBANKMENT.get(e["highway"].replace("_link", ""), 0.25)
        # Terraplén: el de la clase, salvo cerca de los cruces (empalma con el de la otra ruta).
        ea, eb = node_embank[e["from"]], node_embank[e["to"]]
        embank = np.full_like(s, base)
        near_a = s < EMBANK_BLEND_M
        embank[near_a] = ea + (base - ea) * (s[near_a] / EMBANK_BLEND_M)
        near_b = (length - s) < EMBANK_BLEND_M
        embank[near_b] = eb + (base - eb) * ((length - s[near_b]) / EMBANK_BLEND_M)
        if e["id"] in over:
            # Viaducto: tablero a la altura de sus extremos (recto).
            kind = "overpass"
            ha, hb = height[e["from"]], height[e["to"]]
            lift = ha + (hb - ha) * (s / max(length, 1e-6))
            z = zg + embank + lift
        elif e["bridge"]:
            # Puente sobre agua u otra cosa: recto entre las alturas de sus puntas (cruza el bajo).
            kind = "water"
            za = zg[0] + embank[0] + height[e["from"]]
            zb = zg[-1] + embank[-1] + height[e["to"]]
            z = np.maximum(za + (zb - za) * (s / max(length, 1e-6)), zg + 0.6)
        else:
            kind = ""
            # Rampa: lo que queda de la altura de cada punta, bajando 5 %.
            lift = np.maximum(0.0, np.maximum(height[e["from"]] - GRADE * s, height[e["to"]] - GRADE * (length - s)))
            z = zg + embank + lift
        bridge_kinds[kind or "ruta"] += 1
        e["xy"] = [(round(q[0], 2), round(q[1], 2)) for q in xy]
        e["z"] = [round(float(v), 2) for v in z]
        e["zg"] = [round(float(v), 2) for v in zg]
        e["bridge_kind"] = kind

    # --- 4. Salida ---
    base_m = float(np.floor(ground.min()) - 5.0)
    cm = np.clip(np.round((ground - base_m) * 100.0), 0, 65535).astype("<u2")
    cm.tofile(os.path.join(out_dir, "terrain.u16"))
    # Relieve nuevo: la copia "seca" de build_water.py (sin lagunas hundidas) ya no vale.
    if os.path.isfile(os.path.join(out_dir, "terrain_dry.u16")):
        os.remove(os.path.join(out_dir, "terrain_dry.u16"))
    # Celdas de 2 km con detalle: las que tienen alguna ruta a menos de 3 km.
    cell = 2000.0
    detail = set()
    for e in edges:
        for q in e["xy"][::10]:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    detail.add((math.floor(q[0] / cell) + dx, math.floor(q[1] / cell) + dy))
    # Marco común (provincia, D-051): cada celda la arma UNA región (registro de celdas con dueño
    # en SourceArt/Geo/<marco>/cells.json). Así dos regiones del mismo mapa no se pisan: la que
    # llega después no rehace las celdas de otra. Ejemplo: RN 8 y RN 188 cerca de Pergamino.
    horizon = None
    frame = p.get("frame")
    if frame:
        hcell = 10000.0
        reg_path = os.path.join(ROOT, "SourceArt", "Geo", f"_{frame}", "cells.json")
        os.makedirs(os.path.dirname(reg_path), exist_ok=True)
        reg = json.load(open(reg_path, encoding="utf-8")) if os.path.isfile(reg_path) else {"detail": {}, "horizon": {}}
        me = region_cfg["id"]
        for kind in ("detail", "horizon"):
            reg[kind] = {k: v for k, v in reg[kind].items() if v != me}   # se vuelve a reclamar lo propio
        mine = set()
        for c in detail:
            key = f"{c[0]},{c[1]}"
            if key not in reg["detail"]:
                reg["detail"][key] = me
                mine.add(c)
        dropped = len(detail) - len(mine)
        detail = mine
        # Horizonte: grilla global de 10 km dentro del rectángulo de esta región.
        horizon = []
        for hy in range(math.floor(y0 / hcell), math.floor((y0 + (ny - 1) * GRID_M) / hcell)):
            for hx in range(math.floor(x0 / hcell), math.floor((x0 + (nx - 1) * GRID_M) / hcell)):
                key = f"{hx},{hy}"
                if key not in reg["horizon"]:
                    reg["horizon"][key] = me
                    horizon.append([hx, hy])
        with open(reg_path, "w", encoding="utf-8") as f:
            json.dump(reg, f)
        log(f"Marco {frame}: {len(detail)} celdas de detalle propias ({dropped} ya eran de otra región), "
            f"{len(horizon)} de horizonte")
    header = {"x0": x0, "y0": y0, "spacing_m": GRID_M, "nx": nx, "ny": ny, "base_m": base_m, "scale_m": 0.01,
              "file": "terrain.u16", "format": "uint16 little-endian, fila por fila (y creciente), alto = base_m + valor * scale_m",
              "detail_cell_m": cell, "detail_cells": sorted([list(c) for c in detail]),
              **({"horizon_cell_m": 10000.0, "horizon_cells": sorted(horizon)} if horizon is not None else {}),
              "source": "Copernicus DEM GLO-30 (apertura 200 m + gaussiana 80 m)",
              "attribution": "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, "
                             "provisto en el marco del programa Copernicus por la Unión Europea y la ESA"}
    with open(os.path.join(out_dir, "terrain.json"), "w", encoding="utf-8") as f:
        json.dump(header, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out_dir, "roads.json"), "w", encoding="utf-8") as f:
        json.dump(roads, f, ensure_ascii=False, separators=(",", ":"))
    region.setdefault("attribution", [])
    if not any("Copernicus" in a for a in region["attribution"]):
        region["attribution"].append(header["attribution"])
        with open(os.path.join(out_dir, "region.json"), "w", encoding="utf-8") as f:
            json.dump(region, f, ensure_ascii=False, indent=1)

    write_preview(os.path.join(out_dir, "preview_terrain.png"), ground, x0, y0, edges)

    # Informe.
    tallest = max((max(e["z"][i] - e["zg"][i] for i in range(len(e["z"]))), e["id"]) for e in edges)
    lines = ["", "## Relieve y puentes (build_terrain.py)", "",
             f"- Relieve: {nx} x {ny} puntos cada {GRID_M:.0f} m; de {ground.min():.1f} a {ground.max():.1f} m sobre el nivel del mar.",
             f"- Celdas de 2 km con detalle: {len(detail)}.",
             f"- Puentes: {sum(1 for e in edges if e['bridge_kind'] == 'overpass')} tramos de viaducto (sobre otra ruta), "
             f"{sum(1 for e in edges if e['bridge_kind'] == 'water')} sobre agua u otra cosa.",
             f"- Tramos con rampa (a más de 0,5 m sobre el terraplén): "
             f"{sum(1 for e in edges if e['bridge_kind'] == '' and max(np.array(e['z']) - np.array(e['zg'])) > EMBANKMENT['motorway'] + 0.5)}.",
             f"- Calzada más alta sobre el campo: {tallest[0]:.1f} m (tramo {tallest[1]}).", ""]
    with open(os.path.join(out_dir, "report.md"), "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log("\n".join(lines))
    log(f"TERRAIN_RESULT OK ({time.time() - t0:.0f} s) -> {out_dir}")


if __name__ == "__main__":
    main()
