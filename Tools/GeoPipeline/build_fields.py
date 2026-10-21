"""build_fields.py
El CAMPO de una región (D-050): dónde van los alambrados y qué hay en cada lugar del suelo
(banquina cortada, yuyos dentro de la zona de camino, lote cultivado, pueblo).
Se corre después de build_towns.py (usa las manzanas para saber dónde hay pueblo) y de
build_fuel.py (D-059: dentro de los lotes de las estaciones de servicio no hay alambrado ni plantas).

Ejemplo:
  Tools/GeoPipeline/run.sh build_fields.py --region rn188_junin_lincoln
  -> SourceArt/Geo/RN188/fences.json      alambrados (polilíneas en metros locales)
     SourceArt/Geo/RN188/fieldmask.png    para el MATERIAL del suelo (gris, 20 m por píxel):
          metros por FUERA del alambrado (0 = zona de camino o pueblo; hasta 255)
     SourceArt/Geo/RN188/fieldzones.png   para las PLANTAS que se generan al jugar (gris, 10 m por píxel):
          0 = calzada o banquina cortada, 1 = yuyos (zona de camino), 2 = orilla del lote
          (sin cultivo, junto al alambrado), 3 = lote, 4 = pueblo
     SourceArt/Geo/RN188/fieldmask.json   dónde cae cada imagen en el mapa
Las dos imágenes van con la fila 0 al NORTE (y máximo) y la columna 0 al OESTE (x mínimo).

Alambrado: a cada lado de rutas y caminos (no en calles de pueblo), a fence_offset_m del eje
(road_profiles.json). Se abre donde entra otro camino (su zona de camino lo corta: la "tranquera")
y no entra a los pueblos. Ejemplo: camino de tierra que sale de la RN 188 -> el alambrado de la
ruta se corta ~20 m y el del camino sigue a 10 m de su eje, hasta el próximo cruce.
"""
import argparse
import json
import math
import os
import re
import time

import numpy as np
from scipy.ndimage import distance_transform_edt
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import linemerge, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

ZONE_PX_M = 10.0          # resolución de fieldzones.png (plantas)
MASK_PX_M = 20.0          # resolución de fieldmask.png (material)
WEED_START_M = 12.0       # pasto cortado hasta acá desde el borde de la calzada; después, yuyos
FIELD_MARGIN_M = 3.0      # orilla sin cultivo del lado de adentro del alambrado
URBAN_BUFFER_M = 50.0     # el pueblo empieza a esto de la última manzana
MIN_FENCE_M = 24.0        # alambrados más cortos que esto no se ponen (restos entre cruces)
GATE_MARGIN_M = 0.5       # el alambrado de un camino se corta apenas dentro de la zona de camino del otro
URBAN_FADE_M = 20.0       # en la máscara del suelo, el campo empieza a esto de la orilla del pueblo
ZONE_SCALE = 50           # en fieldzones.png cada zona va multiplicada (para verla): 0, 50, ..., 250


def log(msg):
    print(msg, flush=True)


def load_profiles():
    with open(os.path.join(HERE, "road_profiles.json"), encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def profile_of(edge, profiles):
    return profiles.get(edge["highway"].replace("_link", ""), profiles["default"])


def half_width(edge, prof):
    """Medio ancho de la calzada (m), igual que las mallas. Ejemplo: RN 188 de 2 carriles -> 5,15 m."""
    return (max(1, edge["lanes"]) * prof["lane_width_m"] + prof["extra_width_m"]) / 2.0


def rasterize_lines(edges, x0, y1, px, nx, ny):
    """Marca los píxeles por donde pasa el eje de cada tramo (muestras cada medio píxel)."""
    grid = np.zeros((ny, nx), dtype=bool)
    for e in edges:
        pts = np.asarray(e["xy"], dtype=np.float64)
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(2, int(math.hypot(*(b - a)) / (px * 0.5)) + 1)
            t = np.linspace(0.0, 1.0, n)[:, None]
            s = a + (b - a) * t
            cols = ((s[:, 0] - x0) / px).astype(int)
            rows = ((y1 - s[:, 1]) / px).astype(int)
            ok = (cols >= 0) & (cols < nx) & (rows >= 0) & (rows < ny)
            grid[rows[ok], cols[ok]] = True
    return grid


def distance_m(mask, px):
    """Distancia (m) de cada píxel al píxel marcado más cercano."""
    if not mask.any():
        return np.full(mask.shape, 1e6, dtype=np.float32)
    return (distance_transform_edt(~mask) * px).astype(np.float32)


TILE_PX = 2048             # el raster se calcula por bloques (la RN 8 a 10 m son 139 millones de píxeles)


def make_groups(edges, profiles):
    """Tramos agrupados por (medio ancho, alambrado), con la caja de cada uno para filtrar rápido."""
    groups = {}
    for e in edges:
        prof = profile_of(e, profiles)
        key = (round(half_width(e, prof), 2), float(prof.get("fence_offset_m", 0.0)))
        groups.setdefault(key, []).append(e)
    out = []
    for key, group in sorted(groups.items()):
        boxes = np.array([[min(p[0] for p in e["xy"]), min(p[1] for p in e["xy"]),
                           max(p[0] for p in e["xy"]), max(p[1] for p in e["xy"])] for e in group])
        out.append((key, group, boxes))
        log(f"  grupo ancho {2 * key[0]:.1f} m, alambrado a {key[1]:.0f} m: {len(group)} tramos")
    return out


def rasterize_polys(polys, wx0, wy1, px, nx, ny):
    """Píxeles (centro) dentro de alguno de los polígonos."""
    from matplotlib.path import Path
    mask = np.zeros((ny, nx), dtype=bool)
    wx1, wy0 = wx0 + nx * px, wy1 - ny * px
    for poly in polys:
        minx, miny, maxx, maxy = poly.bounds
        if maxx < wx0 or minx > wx1 or maxy < wy0 or miny > wy1:
            continue
        a0, a1 = max(0, int((minx - wx0) / px)), min(nx, int((maxx - wx0) / px) + 1)
        b0, b1 = max(0, int((wy1 - maxy) / px)), min(ny, int((wy1 - miny) / px) + 1)
        if a1 <= a0 or b1 <= b0:
            continue
        cc, rr = np.meshgrid(np.arange(a0, a1), np.arange(b0, b1))
        pts = np.column_stack([wx0 + (cc.ravel() + 0.5) * px, wy1 - (rr.ravel() + 0.5) * px])
        inside = Path(np.asarray(poly.exterior.coords)).contains_points(pts).reshape(cc.shape)
        for hole in poly.interiors:
            inside &= ~Path(np.asarray(hole.coords)).contains_points(pts).reshape(cc.shape)
        mask[b0:b1, a0:a1] |= inside
    return mask


def fields_window(groups, urban_polys, x0, y1, px, r0, r1, c0, c1, margin):
    """Distancias (m) en un bloque de filas r0..r1 y columnas c0..c1, calculadas con `margin`
    píxeles de más alrededor (así un camino justo afuera del bloque igual cuenta).
    Devuelve borde de calzada, por fuera del alambrado, pueblo y dónde empiezan los yuyos."""
    R0, C0 = r0 - margin, c0 - margin
    ny, nx = (r1 - r0) + 2 * margin, (c1 - c0) + 2 * margin
    wx0, wy1 = x0 + C0 * px, y1 - R0 * px
    wx1, wy0 = wx0 + nx * px, wy1 - ny * px
    edge_d = np.full((ny, nx), 1e6, dtype=np.float32)
    row_d = np.full((ny, nx), 1e6, dtype=np.float32)
    ws = np.zeros((ny, nx), dtype=np.float32)
    for (hw, fence), group, boxes in groups:
        sel = (boxes[:, 2] >= wx0) & (boxes[:, 0] <= wx1) & (boxes[:, 3] >= wy0) & (boxes[:, 1] <= wy1)
        if not sel.any():
            continue
        d = distance_m(rasterize_lines([group[i] for i in np.nonzero(sel)[0]], wx0, wy1, px, nx, ny), px)
        de = d - hw
        closer = de < edge_d
        edge_d = np.where(closer, de, edge_d)
        # Sin alambrado (calles de pueblo): la zona de camino es solo la calzada.
        reach = max(fence, hw)
        np.minimum(row_d, d - reach, out=row_d)
        # Caminos angostos: los yuyos empiezan antes (no hay 12 m entre la calzada y el alambrado).
        start = min(WEED_START_M, max(2.0, (reach - hw) * 0.4))
        ws = np.where(closer, np.float32(start), ws)
        del d, de, closer
    urban_mask = rasterize_polys(urban_polys, wx0, wy1, px, nx, ny)
    urban_d = distance_m(urban_mask, px)
    crop = (slice(margin, margin + r1 - r0), slice(margin, margin + c1 - c0))
    return edge_d[crop], np.maximum(row_d[crop], 0.0), urban_d[crop], ws[crop]


def fence_lines(edges, profiles, urban, water=None):
    """Alambrados: el eje de cada camino corrido a fence_offset_m a cada lado, menos la zona de
    camino de los demás (cruces y entradas) y menos los pueblos."""
    fenced, cuts = {}, []
    for e in edges:
        prof = profile_of(e, profiles)
        line = LineString(e["xy"])
        fence = float(prof.get("fence_offset_m", 0.0))
        if fence <= 0.0:
            cuts.append(line.buffer(half_width(e, prof) + 2.0))
            continue
        cuts.append(line.buffer(fence - GATE_MARGIN_M))
        if not e.get("bridge"):
            fenced.setdefault(fence, []).append(line)
    blocked = unary_union(cuts + ([urban] if urban is not None else []) + ([water.buffer(3.0)] if water is not None else []))
    pieces = []
    for fence, lines in fenced.items():
        merged = linemerge(lines)
        for line in (merged.geoms if hasattr(merged, "geoms") else [merged]):
            for side in (fence, -fence):
                off = line.offset_curve(side, join_style="mitre", mitre_limit=3.0)
                pieces.extend(off.geoms if hasattr(off, "geoms") else [off])
    fences = MultiLineString([p for p in pieces if not p.is_empty]).difference(blocked)
    fences = linemerge(fences) if not fences.is_empty else fences
    out = []
    for g in (fences.geoms if hasattr(fences, "geoms") else [fences]):
        if g.geom_type == "LineString" and g.length >= MIN_FENCE_M:
            g = g.simplify(0.5)
            out.append([[round(x, 2), round(y, 2)] for x, y in g.coords])
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="rn8_pilar_pergamino")
    args = parser.parse_args()
    t0 = time.time()
    with open(os.path.join(HERE, "regions", f"{args.region}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = os.path.join(ROOT, "SourceArt", "Geo", cfg["id"])
    load = lambda name: json.load(open(os.path.join(out_dir, name), encoding="utf-8"))
    roads, terrain, towns = load("roads.json"), load("terrain.json"), load("towns_geom.json")
    detail_m = terrain["detail_cell_m"]
    own_keys = np.array([c[1] * 1000003 + c[0] for c in terrain["detail_cells"]], dtype=np.int64)   # celdas (x, y) -> clave
    profiles = load_profiles()
    edges = roads["edges"]

    # Pueblo = manzanas (y un margen).
    blocks = [Polygon([p[:2] for p in b["pts"]]) for b in towns["blocks"]]
    urban = unary_union([b.buffer(URBAN_BUFFER_M) for b in blocks if b.is_valid]) if blocks else None
    log(f"pueblos: {len(blocks)} manzanas")

    # Agua (build_water.py, D-051): ni plantas ni alambrado dentro de lagunas y ríos.
    water, water_polys = None, []
    if os.path.isfile(os.path.join(out_dir, "water.json")):
        wj = load("water.json")
        lakes = [Polygon(l["pts"]).buffer(0) for l in wj["lakes"]]
        rivers = [LineString(r["xy"]).buffer(r["width_m"] / 2.0 + 2.0) for r in wj["rivers"] if len(r["xy"]) > 1]
        water = unary_union(lakes + rivers)
        water_polys = list(water.geoms) if hasattr(water, "geoms") else [water]
        log(f"agua: {len(lakes)} lagunas y {len(rivers)} cursos (sin plantas ni alambrado)")

    # Estaciones de servicio (build_fuel.py, D-059): su lote, como el agua, sin alambrado ni plantas.
    if os.path.isfile(os.path.join(out_dir, "fuel.json")):
        lots = [Polygon(s["lot"]).buffer(3.0) for s in load("fuel.json")["stations"]]
        if lots:
            water = unary_union(([water] if water is not None else []) + lots)
            water_polys = list(water.geoms) if hasattr(water, "geoms") else [water]
            log(f"estaciones de servicio: {len(lots)} lotes (sin plantas ni alambrado)")

    # Alambrados.
    fences = fence_lines(edges, profiles, urban, water)
    km = sum(LineString(f).length for f in fences) / 1000.0
    with open(os.path.join(out_dir, "fences.json"), "w", encoding="utf-8") as f:
        json.dump({"format": "polilíneas [x, y] en metros locales (x este, y norte)", "lines": fences}, f)
    log(f"alambrados: {len(fences)} tramos, {km:.1f} km")

    # Mapa de zonas, con el mismo rectángulo que el relieve.
    x0, y0 = terrain["x0"], terrain["y0"]
    w_m, h_m = terrain["nx"] * terrain["spacing_m"], terrain["ny"] * terrain["spacing_m"]
    y1 = y0 + h_m
    meta = {"x0": x0, "y1": y1, "width_m": w_m, "height_m": h_m, "axes": "fila 0 = norte (y1), columna 0 = oeste (x0)"}
    from PIL import Image
    groups = make_groups(edges, profiles)
    urban_polys = list(urban.geoms) if urban is not None and hasattr(urban, "geoms") else ([urban] if urban is not None else [])
    for px, name in ((ZONE_PX_M, "zones"), (MASK_PX_M, "mask")):
        nx, ny = int(math.ceil(w_m / px)), int(math.ceil(h_m / px))
        log(f"raster {name}: {nx} x {ny} píxeles de {px:.0f} m, en bloques de {TILE_PX}")
        # Margen: lo más lejos que se mira (255 m para la zona de camino; 1 km para el pueblo en la máscara).
        margin = int(math.ceil(275.0 / px)) + 2
        out = np.zeros((ny, nx), dtype=np.uint8)
        counts = np.zeros(5)
        for r0 in range(0, ny, TILE_PX):
            for c0 in range(0, nx, TILE_PX):
                r1, c1 = min(ny, r0 + TILE_PX), min(nx, c0 + TILE_PX)
                edge_d, row_d, urban_d, ws = fields_window(groups, urban_polys, x0, y1, px, r0, r1, c0, c1, margin)
                if name == "mask":
                    # Un solo valor: metros por fuera del alambrado, y 0 en los pueblos (con 20 m de
                    # transición). Sin comprimir: así el borde del pasto cortado no sale escalonado.
                    out[r0:r1, c0:c1] = np.clip(np.minimum(row_d, np.maximum(urban_d - URBAN_FADE_M, 0.0)), 0, 255).astype(np.uint8)
                else:
                    zone = np.full(edge_d.shape, 3, dtype=np.uint8)
                    zone[row_d < FIELD_MARGIN_M] = 2
                    inside = row_d <= 0.0
                    zone[inside & (edge_d >= ws)] = 1
                    zone[inside & (edge_d < ws)] = 0
                    zone[urban_d <= 0.0] = 4
                    if water_polys:
                        zone[rasterize_polys(water_polys, x0 + c0 * px, y1 - r0 * px, px, c1 - c0, r1 - r0)] = 0   # agua: nada
                    # Afuera de las celdas de detalle de ESTA región (horizonte, u otra región del
                    # mismo marco: D-051): sin plantas.
                    rows_y = y1 - (np.arange(r0, r1) + 0.5) * px
                    cols_x = x0 + (np.arange(c0, c1) + 0.5) * px
                    cy = np.floor(rows_y / detail_m).astype(np.int64)
                    cx = np.floor(cols_x / detail_m).astype(np.int64)
                    own = np.isin(cy[:, None] * 1000003 + cx[None, :], own_keys)
                    zone[~own] = 5
                    counts += np.bincount(zone.ravel(), minlength=6)[:5]
                    out[r0:r1, c0:c1] = zone * ZONE_SCALE
                del edge_d, row_d, urban_d, ws
        if name == "mask":
            Image.fromarray(out, "L").save(os.path.join(out_dir, "fieldmask.png"))
            meta["mask"] = {"file": "fieldmask.png", "px_m": px, "nx": nx, "ny": ny}
        else:
            Image.fromarray(out, "L").save(os.path.join(out_dir, "fieldzones.png"))
            meta["zones"] = {"file": "fieldzones.png", "px_m": px, "nx": nx, "ny": ny, "codes": f"valor / {ZONE_SCALE}: 0 banquina, 1 yuyos, 2 orilla, 3 lote, 4 pueblo, 5 afuera (horizonte u otra región)", "scale": ZONE_SCALE}
            log("zonas (% del área): " + ", ".join(f"{k}: {v / counts.sum() * 100:.1f}" for k, v in enumerate(counts)))
        del out
    with open(os.path.join(out_dir, "fieldmask.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)

    # Informe: la sección del campo se reemplaza (no se repite al volver a correr).
    report = os.path.join(out_dir, "report.md")
    text = open(report, encoding="utf-8").read() if os.path.isfile(report) else ""
    text = re.sub(r"\n## Campo \(build_fields\.py\).*?(?=\n## |\Z)", "", text, flags=re.S).rstrip("\n") + "\n"
    text += (f"\n## Campo (build_fields.py)\n\n- Alambrados: {len(fences)} tramos, {km:.1f} km.\n"
             f"- Zonas cada {ZONE_PX_M:.0f} m (fieldzones.png) y máscara del suelo cada {MASK_PX_M:.0f} m (fieldmask.png).\n")
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)
    log(f"listo en {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
