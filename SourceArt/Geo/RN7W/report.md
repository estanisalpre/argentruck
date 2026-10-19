# Informe del corredor RN 7 Junín - límite con Santa Fe/Córdoba

Generado 2026-10-16 19:00 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 122.648 km. Donde el trazado coincide con los mojones (120 de 121): 121.910 km en el juego vs. 121.730 km medidos por Vialidad -> error +0.148 %; peor kilómetro +2238 m (km 374). OK
  - Variante km 262-263: la ruta actual mide 0.71 km; el trazado viejo de los mojones, 0.98 km.
- **vuelta (km decreciente)**: recorrido de 122.649 km. Donde el trazado coincide con los mojones (120 de 121): 121.912 km en el juego vs. 121.730 km medidos por Vialidad -> error +0.149 %; peor kilómetro +2238 m (km 374). OK
  - Variante km 262-263: la ruta actual mide 0.71 km; el trazado viejo de los mojones, 0.98 km.

## Conectividad

- Red conectada a la RN 8: 598.1 de 602.5 km (99.3 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 4 conectados agregando 38 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 3 pedazos, 1.5 km.
- Sueltos que quedan: 3.
  - 2.60 km: unclassified (sin nombre) cerca de (-96628, 265285)
  - 1.60 km: unclassified (sin nombre) cerca de (-95570, 267887)
  - 0.21 km: unclassified (sin nombre) cerca de (-97276, 269117)

## Pueblos y ciudades

- Vedia (village, 8827 hab. según OSM): a 1.0 km de la ruta, calles en 1.2 km a la redonda
- Juan Bautista Alberdi (village, 3404 hab. según OSM): a 1.9 km de la ruta, calles en 1.2 km a la redonda
- Leandro N. Alem (village, 2468 hab. según OSM): a 1.5 km de la ruta, calles en 1.2 km a la redonda
- Diego de Alvear (village, 2051 hab. según OSM): a 2.8 km de la ruta, calles en 1.2 km a la redonda
- Iriarte (village, 811 hab. según OSM): a 1.8 km de la ruta, calles en 1.2 km a la redonda
- Alberdi Viejo (village, 318 hab. según OSM): a 1.1 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0187 %

## Contenido

- Tramos: 2216, nodos: 5718, corredor de 2000 m por lado.
- Km por clase: unclassified 208.8, residential 162.8, trunk 117.1, tertiary 83.4, secondary 24.5, primary 2.8, trunk_link 2.6, secondary_link 0.3, tertiary_link 0.2, primary_link 0.0
- Carriles: {'default': 2097, 'osm': 119} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 980, 'default': 1236}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 10, (1, 'osm'): 10, (2, 'default'): 73, (2, 'osm'): 162}; superficie {'asphalt': 184, 'paved': 71}.
- Puentes: 11 tramos, 0.41 km.
- Rotondas: 49 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 3474 x 1016 puntos cada 40 m; de 62.4 a 123.0 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 289.
- Puentes: 0 tramos de viaducto (sobre otra ruta), 11 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 0.
- Calzada más alta sobre el campo: 0.8 m (tramo 6749).

## Ciudades (build_towns.py)

- Vedia: 234 manzanas, 36 edificios de OSM, 5595 casas generadas
- Juan Bautista Alberdi: 97 manzanas, 2 edificios de OSM, 1890 casas generadas
- Leandro N. Alem: 96 manzanas, 0 edificios de OSM, 2381 casas generadas
- Diego de Alvear: 63 manzanas, 0 edificios de OSM, 1480 casas generadas
- Iriarte: 46 manzanas, 0 edificios de OSM, 1321 casas generadas
- Alberdi Viejo: 36 manzanas, 0 edificios de OSM, 0 casas generadas

## Agua (build_water.py)

- 200 lagunas, lagos y represas; 311 tramos de ríos, arroyos y canales (154 km).
- Más grandes: sin nombre (569 ha), sin nombre (255 ha), sin nombre (210 ha), sin nombre (177 ha), sin nombre (156 ha)

## Campo (build_fields.py)

- Alambrados: 856 tramos, 752.4 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).
