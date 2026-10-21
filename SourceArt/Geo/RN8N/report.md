# Informe del corredor RN 8 Pergamino - límite con Santa Fe

Generado 2026-10-19 17:13 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 62.949 km. Donde el trazado coincide con los mojones (46 de 64): 46.819 km en el juego vs. 46.880 km medidos por Vialidad -> error -0.130 %; peor kilómetro -381 m (km 276). OK
  - Variante km 221-237: la ruta actual mide 15.61 km; el trazado viejo de los mojones, 15.94 km.
  - Variante km 284-286: la ruta actual mide 0.52 km; el trazado viejo de los mojones, 1.94 km.
  - Tramos del recorrido fuera de la relación de la RN8 en OSM: trunk RN8: 0.13 km
- **vuelta (km decreciente)**: recorrido de 62.948 km. Donde el trazado coincide con los mojones (46 de 64): 46.822 km en el juego vs. 46.880 km medidos por Vialidad -> error -0.124 %; peor kilómetro -376 m (km 276). OK
  - Variante km 221-237: la ruta actual mide 15.61 km; el trazado viejo de los mojones, 15.94 km.
  - Variante km 284-286: la ruta actual mide 0.52 km; el trazado viejo de los mojones, 1.94 km.
  - Tramos del recorrido fuera de la relación de la RN8 en OSM: trunk RN8: 0.58 km, trunk RN8;RP50: 0.01 km

## Conectividad

- Red conectada a la RN 8: 315.1 de 316.8 km (99.5 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 7 conectados agregando 25 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 0 pedazos, 0.0 km.
- Sueltos que quedan: 4.
  - 0.80 km: primary Ruta Provincial 32 Ministro Rodolfo Moreno cerca de (-50997, 338557)
  - 0.57 km: residential (sin nombre) cerca de (-99350, 343754)
  - 0.15 km: residential (sin nombre) cerca de (-99439, 344000)
  - 0.05 km: residential El Picaflor cerca de (-77235, 342247)

## Pueblos y ciudades

- Colón (town, 23206 hab. según OSM): a 1.4 km de la ruta, calles en 3.0 km a la redonda
- Mariano H. Alfonzo (village, 993 hab. según OSM): a 2.0 km de la ruta, calles en 1.2 km a la redonda
- Pinzón (village, 393 hab. según OSM): a 6.9 km de la ruta, calles en 1.2 km a la redonda
- El Arbolito (village, 200 hab. según OSM): a 2.1 km de la ruta, calles en 1.2 km a la redonda
- Villa Manuel Pomar (village, 50 hab. según OSM): a 1.8 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0064 %

## Contenido

- Tramos: 2107, nodos: 5207, corredor de 2000 m por lado.
- Km por clase: residential 174.3, secondary 55.8, trunk 54.0, motorway 12.8, tertiary 7.5, primary 6.4, motorway_link 5.1, trunk_link 0.7, unclassified 0.2, secondary_link 0.0
- Carriles: {'default': 1859, 'osm': 248} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 1062, 'default': 1045}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 36, (1, 'osm'): 4, (2, 'default'): 112, (2, 'osm'): 64}; superficie {'paved': 118, 'asphalt': 94, 'concrete': 4}.
- Puentes: 22 tramos, 0.87 km.
- Rotondas: 16 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 1939 x 628 puntos cada 40 m; de 45.9 a 104.3 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 131.
- Puentes: 2 tramos de viaducto (sobre otra ruta), 20 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 20.
- Calzada más alta sobre el campo: 7.1 m (tramo 5984).

## Ciudades (build_towns.py)

- Colón: 517 manzanas, 3400 edificios de OSM, 9498 casas generadas
- Mariano H. Alfonzo: 37 manzanas, 32 edificios de OSM, 893 casas generadas
- Pinzón: 31 manzanas, 0 edificios de OSM, 1052 casas generadas
- El Arbolito: 13 manzanas, 0 edificios de OSM, 298 casas generadas

## Agua (build_water.py)

- 8 lagunas, lagos y represas; 20 tramos de ríos, arroyos y canales (43 km).
- Más grandes: Lago Municipal (41 ha), sin nombre (3 ha), sin nombre (3 ha), sin nombre (1 ha), sin nombre (1 ha)

## Estaciones de servicio (build_fuel.py)

- En OpenStreetMap: 12 en la región (~2455 en la provincia).
- Puestas: 4 (BHELL_V3 1, CPF_V3 2, MAXION_V2 1).
- No entraron: 1 (lejos de una ruta armada).
- No entraron: 7 (pisa otra calle o ruta).

## Campo (build_fields.py)

- Alambrados: 211 tramos, 177.8 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).

## Tránsito (build_lanes.py)

- 2107 tramos, 4186 carriles (628 km de carril), 7677 conectores.
- Cruces: 1035; rotondas (puntos): 16; calles sin salida: 97; entradas/salidas en el borde: 25; continuaciones: 160.
- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): 3.
- Red principal (de cualquier carril se llega a cualquier otro): 96.2 % del largo; carriles sin salida: 30.
- Km de carril por categoría: motorway 31, rural 256, semi_motorway 14, urban_avenue 54, urban_street 274.
