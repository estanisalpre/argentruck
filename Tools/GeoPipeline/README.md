# Pipeline geográfico (Fase 7, D-039 y D-040)

Convierte datos abiertos en el **formato propio** del juego (`SourceArt/Geo/<región>/`), que
después importa Unreal. Corre en WSL, fuera de Unreal, con `uv` (entorno en
`~/.cache/argentruck-geo/venv`; datos crudos en `~/.cache/argentruck-geo`, no se versionan).

```bash
Tools/GeoPipeline/download.sh                                  # OSM Argentina (foto fija) + mojones de Vialidad
Tools/GeoPipeline/run.sh build_roads.py --region rn8_pilar_pergamino   # -> SourceArt/Geo/RN8/
Tools/GeoPipeline/run.sh build_terrain.py --region rn8_pilar_pergamino # relieve + alturas (después de build_roads)
Tools/GeoPipeline/run.sh build_towns.py --region rn8_pilar_pergamino   # manzanas y edificios (después de build_terrain)
Tools/GeoPipeline/run.sh build_fields.py --region rn8_pilar_pergamino  # alambrados y zonas del campo (después de build_towns; D-050)
Tools/GeoPipeline/run.sh build_country_map.py                          # mapa de la Argentina (M)
```

Cada región se define en `regions/<nombre>.json` (ruta, relación de OSM, mojones de inicio y fin,
ancho del corredor, carriles y superficie por defecto de cada clase).

## Formato de salida

- `region.json`: proyección (Transversal de Mercator local: `lat_0`, `lon_0`), origen (el mojón
  de inicio), ejes, atribuciones, fecha. **Ejes**: x = este, y = norte, en metros. En Unreal:
  `X = x * 100`, `Y = -y * 100` (cm; Unreal tiene la Y para el otro lado).
- `roads.json`: grafo de rutas.
  - `nodes`: `{id: [x, y]}`. Id = nodo de OSM (cruce o punta) o `b...` si el tramo se cortó en el
    borde del corredor.
  - `edges`: tramos de nodo a nodo con `from`, `to`, `xy` (polilínea), `length_m`, `geodesic_m`,
    `highway` (clase de OSM), `ref` (RN8, RP41...), `name`, `oneway`, `reversed`, `lanes` +
    `lanes_source` (`osm` o `default`), `surface` + `surface_source`, `maxspeed_kmh`, `bridge`,
    `tunnel`, `layer`, `roundabout`, `is_route` (parte de la ruta en OSM), `main_path` (el
    recorrido manejable de punta a punta), `osm_way`.
  - Autopistas: cada mano es un tramo aparte con `oneway: true` (dos calzadas).
  - Con `build_terrain.py`: `z` (altura de la calzada, m) y `zg` (altura del campo) por punto, y
    `bridge_kind` (`overpass` = viaducto sobre otra ruta, `water` = sobre agua u otra cosa, `""`).
- `terrain.json` + `terrain.u16`: relieve cada 40 m (enteros de 16 bits en cm sobre `base_m`,
  fila por fila con y creciente) y las celdas de 2 km con detalle. Copernicus DEM GLO-30.
- `towns.json`: pueblos y ciudades de la región (nombre, tipo, habitantes, centro, radio).
- `towns_geom.json`: manzanas (`pts` x/y/z + triángulos + cuántos puntos son el anillo de afuera),
  edificios de OSM (polígono triangulado, `z` base, `h` alto) y `houses` (casas generadas:
  `[x, y, z, giro, frente, fondo, alto]`).
- `road_profiles.json` (en esta carpeta): ancho de calzada por clase, compartido con Unreal.
- `kmposts.json`: mojones oficiales `{route, km, xy}` (para ubicarlos y validar).
- `report.md` + `preview.png`: validación contra los mojones e imagen de control.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Dirección Nacional de Vialidad /
Observatorio Nacional de Transporte (datos.gob.ar).
