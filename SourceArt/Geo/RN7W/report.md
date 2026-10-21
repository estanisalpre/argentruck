# Informe del corredor RN 7 Junín - límite con Santa Fe/Córdoba

Generado 2026-10-19 16:58 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 122.648 km. Donde el trazado coincide con los mojones (120 de 121): 121.910 km en el juego vs. 121.730 km medidos por Vialidad -> error +0.148 %; peor kilómetro +2238 m (km 374). OK
  - Variante km 262-263: la ruta actual mide 0.71 km; el trazado viejo de los mojones, 0.98 km.
- **vuelta (km decreciente)**: recorrido de 122.649 km. Donde el trazado coincide con los mojones (120 de 121): 121.912 km en el juego vs. 121.730 km medidos por Vialidad -> error +0.149 %; peor kilómetro +2238 m (km 374). OK
  - Variante km 262-263: la ruta actual mide 0.71 km; el trazado viejo de los mojones, 0.98 km.

## Conectividad

- Red conectada a la RN 8: 315.5 de 322.3 km (97.9 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 4 conectados agregando 38 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 3 pedazos, 1.5 km.
- Sueltos que quedan: 5.
  - 5.07 km: residential (sin nombre) cerca de (-166192, 282944)
  - 1.03 km: residential (sin nombre) cerca de (-142395, 274867)
  - 0.49 km: residential (sin nombre) cerca de (-152721, 280010)
  - 0.11 km: residential (sin nombre) cerca de (-177021, 285148)
  - 0.06 km: unclassified (sin nombre) cerca de (-132672, 273381)

## Pueblos y ciudades

- Vedia (village, 8827 hab. según OSM): a 1.0 km de la ruta, calles en 1.2 km a la redonda
- Juan Bautista Alberdi (village, 3404 hab. según OSM): a 1.9 km de la ruta, calles en 1.2 km a la redonda
- Leandro N. Alem (village, 2468 hab. según OSM): a 1.5 km de la ruta, calles en 1.2 km a la redonda
- Diego de Alvear (village, 2051 hab. según OSM): a 2.8 km de la ruta, calles en 1.2 km a la redonda
- Iriarte (village, 811 hab. según OSM): a 1.8 km de la ruta, calles en 1.2 km a la redonda
- Alberdi Viejo (village, 318 hab. según OSM): a 1.1 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0187 %

## Contenido

- Tramos: 1789, nodos: 5718, corredor de 2000 m por lado.
- Km por clase: residential 162.8, trunk 117.1, secondary 24.5, tertiary 11.9, primary 2.8, trunk_link 2.6, secondary_link 0.3, tertiary_link 0.2, unclassified 0.1, primary_link 0.0
- Carriles: {'default': 1712, 'osm': 77} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 563, 'default': 1226}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 10, (1, 'osm'): 10, (2, 'default'): 73, (2, 'osm'): 162}; superficie {'asphalt': 184, 'paved': 71}.
- Puentes: 9 tramos, 0.40 km.
- Rotondas: 49 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 3474 x 1016 puntos cada 40 m; de 62.4 a 123.0 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 230.
- Puentes: 0 tramos de viaducto (sobre otra ruta), 9 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 0.
- Calzada más alta sobre el campo: 0.8 m (tramo 6749).

## Ciudades (build_towns.py)

- Vedia: 232 manzanas, 36 edificios de OSM, 5543 casas generadas
- Leandro N. Alem: 79 manzanas, 0 edificios de OSM, 2146 casas generadas
- Juan Bautista Alberdi: 75 manzanas, 2 edificios de OSM, 1554 casas generadas
- Diego de Alvear: 60 manzanas, 0 edificios de OSM, 1471 casas generadas
- Iriarte: 45 manzanas, 0 edificios de OSM, 1333 casas generadas
- Alberdi Viejo: 15 manzanas, 0 edificios de OSM, 0 casas generadas

## Agua (build_water.py)

- 184 lagunas, lagos y represas; 62 tramos de ríos, arroyos y canales (58 km).
- Más grandes: sin nombre (500 ha), sin nombre (261 ha), sin nombre (230 ha), sin nombre (193 ha), sin nombre (170 ha)

## Estaciones de servicio (build_fuel.py)

- En OpenStreetMap: 14 en la región (~2455 en la provincia).
- Puestas: 8 (BHELL_V3 2, CPF_V1 1, CPF_V2 1, MAXION_V1 1, MAXION_V2 2, MAXION_V3 1).
- No entraron: 2 (lejos de una ruta armada).
- No entraron: 4 (pisa otra calle o ruta).

## Campo (build_fields.py)

- Alambrados: 180 tramos, 246.7 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).

## Tránsito (build_lanes.py)

- 1789 tramos, 3553 carriles (642 km de carril), 7283 conectores.
- Cruces: 836; rotondas (puntos): 49; calles sin salida: 104; entradas/salidas en el borde: 11; continuaciones: 178.
- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): 6.
- Red principal (de cualquier carril se llega a cualquier otro): 88.2 % del largo; carriles sin salida: 36.
- Km de carril por categoría: rural 352, semi_motorway 15, urban_avenue 22, urban_street 253.
