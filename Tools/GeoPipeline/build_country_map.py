"""build_country_map.py
Datos del MAPA DE LA ARGENTINA del juego (tecla M, D-041): contorno del país, provincias, rutas
nacionales y ciudades. Todo en latitud/longitud (el juego los proyecta al dibujar).

Ejemplo:
  Tools/GeoPipeline/run.sh build_country_map.py
  -> SourceArt/Geo/Argentina/country.json (+ preview.png)
  Después, en Unreal: Tools/EditorPython/setup_country_map.py lo convierte en DA_CountryMap.

Fuentes:
  - Contorno del país: Natural Earth 1:10M, versión "punto de vista argentino" (dominio
    público): incluye las Islas Malvinas (Ley 26.651, mapa bicontinental). Sin el sector
    antártico (queda fuera del mapa de rutas).
  - Provincias (24 jurisdicciones), rutas nacionales (relaciones network=AR:national) y ciudades
    (place=city/town): OpenStreetMap, © colaboradores de OpenStreetMap (ODbL).
Se simplifican las líneas (cientos de metros) porque es un mapa de país, no de navegación.
"""
import json
import os
import time

import mapbox_earcut
import numpy as np
import osmium
import shapefile
from shapely import wkb
from shapely.geometry import LineString, MultiLineString, Point, shape
from shapely.ops import linemerge, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.environ.get("GEO_CACHE", os.path.expanduser("~/.cache/argentruck-geo"))
OSM_DATE = "261014"
OUT = os.path.join(ROOT, "SourceArt", "Geo", "Argentina")

# Simplificación (grados; 0,01° ≈ 1 km). Ejemplo: el contorno pasa de ~100.000 a ~6.000 puntos.
SIMPLIFY_COUNTRY = 0.004
SIMPLIFY_PROVINCE = 0.004
SIMPLIFY_ROUTE = 0.002
MIN_ISLAND_KM2 = 15.0          # islas más chicas no se dibujan (salvo que sean de las Malvinas)
TOWN_MIN_POPULATION = 2000     # pueblos con menos habitantes (según OSM) no entran


def log(msg):
    print(msg, flush=True)


def rings_of(geom, tolerance, min_area_deg2=0.0):
    """Anillos exteriores simplificados de un (multi)polígono, como listas [[lon, lat], ...]."""
    polys = getattr(geom, "geoms", [geom])
    out = []
    for poly in polys:
        if poly.area < min_area_deg2:
            continue
        ring = poly.exterior.simplify(tolerance)
        out.append([[round(x, 4), round(y, 4)] for x, y in ring.coords])
    return out


def country_outline():
    """Argentina de Natural Earth (punto de vista argentino), sin la Antártida."""
    path = os.path.join(CACHE, "ne_10m_admin_0_countries_arg", "ne_10m_admin_0_countries_arg.shp")
    reader = shapefile.Reader(path)
    fields = [f[0] for f in reader.fields[1:]]
    for rec, shp in zip(reader.iterRecords(), reader.iterShapes()):
        if dict(zip(fields, rec)).get("ADM0_A3") == "ARG":
            geom = shape(shp.__geo_interface__)
            geom = unary_union([p for p in getattr(geom, "geoms", [geom]) if p.centroid.y > -60.0])
            km2_per_deg2 = 111.0 * 111.0 * 0.7
            return geom, rings_of(geom, SIMPLIFY_COUNTRY, MIN_ISLAND_KM2 / km2_per_deg2)
    raise SystemExit("No encontré la Argentina en Natural Earth")


def triangulate(rings):
    """Triángulos (de a 3 puntos [lon, lat]) que rellenan los anillos: el juego pinta la tierra con
    ellos. Ejemplo: un cuadrado -> 2 triángulos = 6 puntos."""
    out = []
    for ring in rings:
        pts = np.array(ring[:-1] if ring[0] == ring[-1] else ring, dtype=np.float64)
        if len(pts) < 3:
            continue
        idx = mapbox_earcut.triangulate_float64(pts, np.array([len(pts)], dtype=np.uint32))
        out.extend([[round(float(pts[i][0]), 4), round(float(pts[i][1]), 4)] for i in idx])
    return out


def provinces(pbf, country):
    """Provincias de OSM (admin_level 4, ISO3166-2 AR-*), con su nombre y un punto para el rótulo.
    Se recortan con el contorno del país: en OSM los límites provinciales entran al mar."""
    out = []
    wkbf = osmium.geom.WKBFactory()
    proc = osmium.FileProcessor(pbf).with_areas(osmium.filter.TagFilter(("boundary", "administrative")))
    for obj in proc:
        if not obj.is_area() or obj.tags.get("admin_level") != "4" or not obj.tags.get("ISO3166-2", "").startswith("AR-"):
            continue
        try:
            geom = wkb.loads(wkbf.create_multipolygon(obj), hex=True)
        except Exception as error:  # polígono roto en OSM: se informa y se sigue
            log(f"  Provincia {obj.tags.get('name')}: geometría inválida ({error})")
            continue
        geom = geom.intersection(country)
        if geom.is_empty:
            continue
        label = geom.representative_point()
        out.append({"name": obj.tags.get("name"), "iso": obj.tags["ISO3166-2"],
                    "label": [round(label.x, 3), round(label.y, 3)],
                    "rings": rings_of(geom, SIMPLIFY_PROVINCE, 0.002)})
    out.sort(key=lambda p: p["iso"])
    return out


def national_routes(pbf):
    """Rutas nacionales: caminos de las relaciones network=AR:national, unidos por número."""
    members = {}
    for obj in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.TagFilter(("network", "AR:national"))):
        if obj.tags.get("route") == "road" and obj.tags.get("ref"):
            ref = obj.tags["ref"].strip()
            for m in obj.members:
                if m.type == "w":
                    members.setdefault(m.ref, set()).add(ref)
    lines = {}
    proc = osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.IdFilter(members.keys()))
    for obj in proc:
        if obj.is_way() and obj.id in members:
            try:
                coords = [(n.lon, n.lat) for n in obj.nodes]
            except osmium.InvalidLocationError:
                continue
            for ref in members[obj.id]:
                lines.setdefault(ref, []).append(LineString(coords))
    out = []
    for ref, parts in lines.items():
        merged = linemerge(MultiLineString(parts))
        simple = merged.simplify(SIMPLIFY_ROUTE)
        polylines = [[[round(x, 4), round(y, 4)] for x, y in g.coords] for g in getattr(simple, "geoms", [simple]) if len(g.coords) > 1]
        out.append({"ref": f"RN {ref}", "polylines": polylines})
    out.sort(key=lambda r: int("".join(c for c in r["ref"] if c.isdigit()) or 0))
    return out


def cities(pbf, country):
    """Ciudades y pueblos de OSM dentro del país. Ejemplo: {"name": "Pergamino", "place": "city", ...}."""
    out = []
    proc = osmium.FileProcessor(pbf, osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("place"))
    prepared = country.buffer(0.02)
    for obj in proc:
        place = obj.tags.get("place")
        if place not in ("city", "town") or "name" not in obj.tags:
            continue
        try:
            population = int(obj.tags.get("population", "0").replace(".", "").replace(" ", ""))
        except ValueError:
            population = 0
        if place == "town" and population < TOWN_MIN_POPULATION:
            continue
        lon, lat = obj.location.lon, obj.location.lat
        if not prepared.contains(Point(lon, lat)):
            continue
        out.append({"name": obj.tags["name"], "place": place, "population": population,
                    "capital": obj.tags.get("capital") in ("yes", "2", "4"),
                    "lonlat": [round(lon, 4), round(lat, 4)]})
    out.sort(key=lambda c: -c["population"])
    return out


def write_preview(path, data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 14))
    for ring in data["country"]:
        xs, ys = zip(*ring)
        ax.fill(xs, ys, color="#efe9d8", zorder=0)
        ax.plot(xs, ys, color="#555", lw=0.6, zorder=1)
    for prov in data["provinces"]:
        for ring in prov["rings"]:
            xs, ys = zip(*ring)
            ax.plot(xs, ys, color="#999", lw=0.4, zorder=1)
    for route in data["routes"]:
        for line in route["polylines"]:
            xs, ys = zip(*line)
            ax.plot(xs, ys, color="#c0392b", lw=0.5, zorder=2)
    for city in data["cities"][:40]:
        ax.plot(*city["lonlat"], "ko", ms=2, zorder=3)
        ax.annotate(city["name"], city["lonlat"], fontsize=5, xytext=(2, 2), textcoords="offset points")
    ax.set_aspect(1.0 / 0.79)   # = cos(38°): como lo dibuja el juego
    ax.set_title("Mapa del juego: Argentina (provincias, rutas nacionales, ciudades)")
    fig.text(0.01, 0.005, "© colaboradores de OpenStreetMap (ODbL); contorno: Natural Earth", fontsize=6)
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    pbf = os.path.join(CACHE, f"argentina-{OSM_DATE}.osm.pbf")
    country, country_rings = country_outline()
    log(f"País: {len(country_rings)} polígonos, {sum(len(r) for r in country_rings)} puntos")
    provs = provinces(pbf, country)
    log(f"Provincias: {len(provs)} ({time.time() - t0:.0f} s)")
    routes = national_routes(pbf)
    log(f"Rutas nacionales: {len(routes)}, {sum(len(l) for r in routes for l in r['polylines'])} puntos ({time.time() - t0:.0f} s)")
    towns = cities(pbf, country)
    log(f"Ciudades y pueblos: {len(towns)}")
    data = {"source": f"OSM {OSM_DATE} (ODbL) + Natural Earth 10m ARG (dominio público)",
            "attribution": [f"Rutas y ciudades al {OSM_DATE[4:6]}/{OSM_DATE[2:4]}/20{OSM_DATE[0:2]}: © colaboradores de OpenStreetMap (ODbL)",
                            "contorno: Natural Earth 5.1.1"],
            "country": country_rings, "land_triangles": triangulate(country_rings), "provinces": provs, "routes": routes, "cities": towns,
            "labels": [{"name": "Islas Malvinas", "lonlat": [-59.5, -51.75]}]}
    with open(os.path.join(OUT, "country.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    write_preview(os.path.join(OUT, "preview.png"), data)
    size = os.path.getsize(os.path.join(OUT, "country.json")) / 1e6
    ok = len(provs) == 24 and len(routes) > 30 and len(towns) > 100
    log(f"COUNTRY_RESULT {'OK' if ok else 'FALLA'}: {size:.1f} MB ({time.time() - t0:.0f} s) -> {OUT}")


if __name__ == "__main__":
    main()
