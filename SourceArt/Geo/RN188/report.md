# Informe del corredor RN 188 Junín - Lincoln

Generado 2026-10-19 16:13 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 77.188 km. Donde el trazado coincide con los mojones (76 de 80): 76.100 km en el juego vs. 76.220 km medidos por Vialidad -> error -0.158 %; peor kilómetro +117 m (km 222). OK
  - Variante km 150-152: la ruta actual mide 0.81 km; el trazado viejo de los mojones, 2.01 km.
  - Variante km 228-230: la ruta actual mide 0.27 km; el trazado viejo de los mojones, 2.06 km.
  - Tramos del recorrido fuera de la relación de la RN188 en OSM: trunk RN188: 0.05 km, trunk RN188;054-01: 0.02 km
- **vuelta (km decreciente)**: recorrido de 77.200 km. Donde el trazado coincide con los mojones (76 de 80): 76.112 km en el juego vs. 76.220 km medidos por Vialidad -> error -0.142 %; peor kilómetro +117 m (km 222). OK
  - Variante km 150-152: la ruta actual mide 0.81 km; el trazado viejo de los mojones, 2.01 km.
  - Variante km 228-230: la ruta actual mide 0.27 km; el trazado viejo de los mojones, 2.06 km.
  - Tramos del recorrido fuera de la relación de la RN188 en OSM: trunk RN188: 0.05 km

## Conectividad

- Red conectada a la RN 8: 885.4 de 920.8 km (96.2 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 4 conectados agregando 14 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 2 pedazos, 0.2 km.
- Sueltos que quedan: 17.
  - 15.90 km: residential (sin nombre) cerca de (-92294, 259699)
  - 14.18 km: residential 22 de Noviembre cerca de (-118102, 236281)
  - 1.62 km: residential (sin nombre) cerca de (-87177, 270789)
  - 0.59 km: residential (sin nombre) cerca de (-86758, 270418)
  - 0.52 km: residential (sin nombre) cerca de (-87318, 269978)
  - 0.40 km: residential (sin nombre) cerca de (-85155, 264697)
  - 0.32 km: residential (sin nombre) cerca de (-83725, 269352)
  - 0.28 km: tertiary (sin nombre) cerca de (-96780, 260524)

## Pueblos y ciudades

- Junín (city, 101500 hab. según OSM): a 2.9 km de la ruta, calles en 5.0 km a la redonda
- Lincoln (town, 28051 hab. según OSM): a 3.2 km de la ruta, calles en 3.0 km a la redonda
- Agustín Roca (village, 995 hab. según OSM): a 3.4 km de la ruta, calles en 1.2 km a la redonda
- Bayauca (village, 516 hab. según OSM): a 8.0 km de la ruta, calles en 1.2 km a la redonda
- Saforcada (village, 431 hab. según OSM): a 6.1 km de la ruta, calles en 1.2 km a la redonda
- Balneario Laguna de Gómez (village, 230 hab. según OSM): a 4.3 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0146 %

## Contenido

- Tramos: 8354, nodos: 6276, corredor de 2000 m por lado.
- Km por clase: residential 662.5, trunk 115.4, secondary 85.4, tertiary 39.5, motorway 6.2, primary 4.0, trunk_link 4.0, living_street 3.4, secondary_link 0.2, unclassified 0.0
- Carriles: {'default': 8012, 'osm': 342} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'default': 6323, 'osm': 2031}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 4, (1, 'osm'): 8, (2, 'default'): 157, (2, 'osm'): 80, (3, 'osm'): 1}; superficie {'asphalt': 126, 'paved': 124}.
- Puentes: 19 tramos, 0.83 km.
- Rotondas: 129 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 1959 x 1321 puntos cada 40 m; de 64.1 a 105.4 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 239.
- Puentes: 2 tramos de viaducto (sobre otra ruta), 17 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 6.
- Calzada más alta sobre el campo: 7.3 m (tramo 9387).

## Ciudades (build_towns.py)

- Junín: 1763 manzanas, 17 edificios de OSM, 38450 casas generadas
- Lincoln: 495 manzanas, 132 edificios de OSM, 13984 casas generadas
- Saforcada: 56 manzanas, 0 edificios de OSM, 1477 casas generadas
- Bayauca: 41 manzanas, 5 edificios de OSM, 1057 casas generadas
- Balneario Laguna de Gómez: 40 manzanas, 0 edificios de OSM, 522 casas generadas
- Agustín Roca: 10 manzanas, 0 edificios de OSM, 228 casas generadas

## Agua (build_water.py)

- 99 lagunas, lagos y represas; 62 tramos de ríos, arroyos y canales (38 km).
- Más grandes: Laguna de Gómez (1771 ha), sin nombre (439 ha), Laguna de Gómez (435 ha), Laguna El Carpincho (330 ha), Laguna de Gómez (268 ha)

## Estaciones de servicio (build_fuel.py)

- En OpenStreetMap: 24 en la región (~2455 en la provincia).
- Puestas: 5 (CPF_V3 1, MAXION_V2 2, MAXION_V3 2).
- No entraron: 1 (pisa manzanas, casas o agua).
- No entraron: 18 (pisa otra calle o ruta).

## Campo (build_fields.py)

- Alambrados: 489 tramos, 257.0 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).

## Tránsito (build_lanes.py)

- 8354 tramos, 16644 carriles (1836 km de carril), 31024 conectores.
- Cruces: 4216; rotondas (puntos): 129; calles sin salida: 396; entradas/salidas en el borde: 25; continuaciones: 493.
- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): 5.
- Red principal (de cualquier carril se llega a cualquier otro): 90.9 % del largo; carriles sin salida: 182.
- Km de carril por categoría: motorway 12, route_urban 0, rural 581, semi_motorway 46, urban_avenue 132, urban_street 1064.
