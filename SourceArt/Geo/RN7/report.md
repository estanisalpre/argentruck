# Informe del corredor RN 7 Luján - Junín

Generado 2026-10-19 16:46 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 200.654 km. Donde el trazado coincide con los mojones (192 de 203): 190.339 km en el juego vs. 188.930 km medidos por Vialidad -> error +0.746 %; peor kilómetro -1802 m (km 144). OK
  - Variante km 60-61: la ruta actual mide 0.77 km; el trazado viejo de los mojones, 1.14 km.
  - Variante km 98-108: la ruta actual mide 8.62 km; el trazado viejo de los mojones, 10.17 km.
  - Variante km 261-262: la ruta actual mide 0.93 km; el trazado viejo de los mojones, 1.08 km.
  - Tramos del recorrido fuera de la relación de la RN7 en OSM: trunk RN7: 0.46 km, motorway RN7: 0.10 km
- **vuelta (km decreciente)**: recorrido de 200.648 km. Donde el trazado coincide con los mojones (192 de 203): 190.329 km en el juego vs. 188.930 km medidos por Vialidad -> error +0.740 %; peor kilómetro -1802 m (km 144). OK
  - Variante km 60-61: la ruta actual mide 0.80 km; el trazado viejo de los mojones, 1.14 km.
  - Variante km 98-108: la ruta actual mide 8.61 km; el trazado viejo de los mojones, 10.17 km.
  - Variante km 261-262: la ruta actual mide 0.90 km; el trazado viejo de los mojones, 1.08 km.
  - Tramos del recorrido fuera de la relación de la RN7 en OSM: trunk RN7: 0.02 km

## Conectividad

- Red conectada a la RN 8: 1592.9 de 1607.8 km (99.1 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 25 conectados agregando 101 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 7 pedazos, 2.6 km.
- Sueltos que quedan: 26.
  - 3.14 km: secondary Camino al Parque Natural Laguna de Gómez cerca de (-90940, 261768)
  - 1.93 km: living_street (sin nombre) cerca de (78897, 268102)
  - 1.48 km: residential (sin nombre) cerca de (59484, 282590)
  - 1.46 km: primary Ruta Provincial 191 cerca de (-43717, 267950)
  - 1.01 km: residential (sin nombre) cerca de (-63726, 267997)
  - 0.90 km: tertiary Colectora Sur cerca de (81335, 266697)
  - 0.70 km: residential (sin nombre) cerca de (-37047, 263323)
  - 0.65 km: tertiary Colectora Sur cerca de (-77383, 259625)

## Pueblos y ciudades

- Luján (town, 86653 hab. según OSM): a 1.7 km de la ruta, calles en 3.0 km a la redonda
- Chacabuco (town, 38418 hab. según OSM): a 3.9 km de la ruta, calles en 3.0 km a la redonda
- San Andrés de Giles (town, 16243 hab. según OSM): a 2.6 km de la ruta, calles en 3.0 km a la redonda
- Carmen de Areco (town, 12775 hab. según OSM): a 3.0 km de la ruta, calles en 3.0 km a la redonda
- Open Door (village, 7041 hab. según OSM): a 7.4 km de la ruta, calles en 1.2 km a la redonda
- Jáuregui (village, 2490 hab. según OSM): a 5.7 km de la ruta, calles en 1.2 km a la redonda
- Pueblo Nuevo (village, 2000 hab. según OSM): a 3.1 km de la ruta, calles en 1.2 km a la redonda
- Lezica y Torrezuri (village, 1800 hab. según OSM): a 1.8 km de la ruta, calles en 1.2 km a la redonda
- Cortínez (village, 1462 hab. según OSM): a 1.1 km de la ruta, calles en 1.2 km a la redonda
- O’Higgins (village, 1206 hab. según OSM): a 6.7 km de la ruta, calles en 1.2 km a la redonda
- Carlos Keen (village, 995 hab. según OSM): a 6.5 km de la ruta, calles en 1.2 km a la redonda
- Cucullú (village, 551 hab. según OSM): a 3.7 km de la ruta, calles en 1.2 km a la redonda
- Tres Sargentos (village, 391 hab. según OSM): a 0.3 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0055 %

## Contenido

- Tramos: 12100, nodos: 13459, corredor de 2000 m por lado.
- Km por clase: residential 936.9, trunk 202.6, tertiary 150.3, motorway 97.4, secondary 81.3, primary 60.0, motorway_link 25.7, living_street 25.1, trunk_link 14.4, unclassified 12.1, primary_link 0.8, tertiary_link 0.6, secondary_link 0.6
- Carriles: {'osm': 1507, 'default': 10593} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 7171, 'default': 4929}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 21, (1, 'osm'): 110, (2, 'default'): 15, (2, 'osm'): 485, (3, 'osm'): 4}; superficie {'asphalt': 578, 'paved': 9, 'concrete': 48}.
- Puentes: 110 tramos, 4.92 km.
- Rotondas: 191 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 4823 x 1131 puntos cada 40 m; de 7.0 a 100.7 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 461.
- Puentes: 43 tramos de viaducto (sobre otra ruta), 67 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 152.
- Calzada más alta sobre el campo: 7.3 m (tramo 19533).

## Ciudades (build_towns.py)

- Luján: 1058 manzanas, 1912 edificios de OSM, 23039 casas generadas
- Chacabuco: 801 manzanas, 4 edificios de OSM, 22550 casas generadas
- San Andrés de Giles: 498 manzanas, 3 edificios de OSM, 10737 casas generadas
- Carmen de Areco: 460 manzanas, 1 edificios de OSM, 10006 casas generadas
- Open Door: 132 manzanas, 17 edificios de OSM, 3790 casas generadas
- Lezica y Torrezuri: 64 manzanas, 35 edificios de OSM, 932 casas generadas
- Pueblo Nuevo: 61 manzanas, 0 edificios de OSM, 1427 casas generadas
- Jáuregui: 48 manzanas, 3 edificios de OSM, 944 casas generadas
- O’Higgins: 35 manzanas, 0 edificios de OSM, 898 casas generadas
- Cortínez: 26 manzanas, 1 edificios de OSM, 588 casas generadas
- Carlos Keen: 24 manzanas, 0 edificios de OSM, 568 casas generadas
- Tres Sargentos: 20 manzanas, 0 edificios de OSM, 572 casas generadas
- Cucullú: 11 manzanas, 0 edificios de OSM, 302 casas generadas

## Agua (build_water.py)

- 143 lagunas, lagos y represas; 54 tramos de ríos, arroyos y canales (112 km).
- Más grandes: sin nombre (141 ha), sin nombre (101 ha), sin nombre (95 ha), sin nombre (31 ha), sin nombre (27 ha)

## Estaciones de servicio (build_fuel.py)

- En OpenStreetMap: 50 en la región (~2455 en la provincia).
- Puestas: 19 (BHELL_V1 1, BHELL_V2 2, CPF_V1 1, CPF_V2 3, CPF_V3 1, MAXION_V1 4, MAXION_V2 2, MAXION_V3 5).
- No entraron: 3 (lejos de una ruta armada).
- No entraron: 2 (pisa manzanas, casas o agua).
- No entraron: 26 (pisa otra calle o ruta).

## Campo (build_fields.py)

- Alambrados: 1062 tramos, 600.2 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).

## Tránsito (build_lanes.py)

- 12100 tramos, 23880 carriles (3175 km de carril), 44274 conectores.
- Cruces: 5852; rotondas (puntos): 191; calles sin salida: 687; entradas/salidas en el borde: 120; continuaciones: 1169.
- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): 7.
- Red principal (de cualquier carril se llega a cualquier otro): 92.3 % del largo; carriles sin salida: 237.
- Km de carril por categoría: motorway 221, route_urban 32, rural 904, semi_motorway 261, urban_avenue 96, urban_street 1661.
