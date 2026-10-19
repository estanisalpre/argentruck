# Informe del corredor RN 8 Pergamino - límite con Santa Fe

Generado 2026-10-16 19:05 con OSM del 261014 y mojones de Vialidad (2018/2019).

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

- Red conectada a la RN 8: 485.2 de 486.3 km (99.8 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 7 conectados agregando 25 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 0 pedazos, 0.0 km.
- Sueltos que quedan: 3.
  - 0.80 km: primary Ruta Provincial 32 Ministro Rodolfo Moreno cerca de (-50997, 338557)
  - 0.28 km: motorway_link (sin nombre) cerca de (-59363, 339269)
  - 0.08 km: unclassified (sin nombre) cerca de (-58212, 338892)

## Pueblos y ciudades

- Colón (town, 23206 hab. según OSM): a 1.4 km de la ruta, calles en 3.0 km a la redonda
- Mariano H. Alfonzo (village, 993 hab. según OSM): a 2.0 km de la ruta, calles en 1.2 km a la redonda
- Pinzón (village, 393 hab. según OSM): a 6.9 km de la ruta, calles en 1.2 km a la redonda
- El Arbolito (village, 200 hab. según OSM): a 2.1 km de la ruta, calles en 1.2 km a la redonda
- Villa Manuel Pomar (village, 50 hab. según OSM): a 1.8 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0064 %

## Contenido

- Tramos: 2398, nodos: 5207, corredor de 2000 m por lado.
- Km por clase: residential 174.3, unclassified 142.0, secondary 56.7, trunk 54.0, tertiary 38.9, motorway 8.5, primary 6.4, motorway_link 4.9, trunk_link 0.7, secondary_link 0.0
- Carriles: {'default': 2146, 'osm': 252} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 1346, 'default': 1052}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 36, (1, 'osm'): 4, (2, 'default'): 112, (2, 'osm'): 64}; superficie {'paved': 118, 'asphalt': 94, 'concrete': 4}.
- Puentes: 21 tramos, 0.81 km.
- Rotondas: 16 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 1939 x 628 puntos cada 40 m; de 45.9 a 104.3 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 154.
- Puentes: 3 tramos de viaducto (sobre otra ruta), 18 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 21.
- Calzada más alta sobre el campo: 7.3 m (tramo 5802).

## Ciudades (build_towns.py)

- Colón: 535 manzanas, 3400 edificios de OSM, 9963 casas generadas
- Mariano H. Alfonzo: 44 manzanas, 37 edificios de OSM, 1008 casas generadas
- Pinzón: 37 manzanas, 0 edificios de OSM, 1175 casas generadas
- El Arbolito: 16 manzanas, 0 edificios de OSM, 367 casas generadas

## Agua (build_water.py)

- 8 lagunas, lagos y represas; 628 tramos de ríos, arroyos y canales (238 km).
- Más grandes: Laguna de Pescado (33 ha), Lago Municipal (32 ha), sin nombre (2 ha), sin nombre (2 ha), sin nombre (0 ha)

## Campo (build_fields.py)

- Alambrados: 721 tramos, 468.3 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).
