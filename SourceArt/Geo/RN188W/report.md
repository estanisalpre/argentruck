# Informe del corredor RN 188 Lincoln - límite con La Pampa

Generado 2026-10-16 19:02 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 167.291 km. Donde el trazado coincide con los mojones (162 de 164): 166.846 km en el juego vs. 166.790 km medidos por Vialidad -> error +0.034 %; peor kilómetro +133 m (km 272). OK
  - Variante km 230-231: la ruta actual mide 0.26 km; el trazado viejo de los mojones, 1.10 km.
  - Variante km 398-399: la ruta actual mide 0.18 km; el trazado viejo de los mojones, 0.98 km.
- **vuelta (km decreciente)**: recorrido de 167.290 km. Donde el trazado coincide con los mojones (162 de 164): 166.845 km en el juego vs. 166.790 km medidos por Vialidad -> error +0.033 %; peor kilómetro +133 m (km 272). OK
  - Variante km 230-231: la ruta actual mide 0.26 km; el trazado viejo de los mojones, 1.10 km.
  - Variante km 398-399: la ruta actual mide 0.18 km; el trazado viejo de los mojones, 0.98 km.

## Conectividad

- Red conectada a la RN 8: 881.4 de 884.4 km (99.7 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 8 conectados agregando 23 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 1 pedazos, 0.0 km.
- Sueltos que quedan: 4.
  - 1.29 km: unclassified (sin nombre) cerca de (-151455, 241417)
  - 1.06 km: unclassified (sin nombre) cerca de (-163236, 243427)
  - 0.37 km: unclassified (sin nombre) cerca de (-148311, 237860)
  - 0.31 km: unclassified (sin nombre) cerca de (-158157, 242559)

## Pueblos y ciudades

- General Villegas (town, 18275 hab. según OSM): a 2.0 km de la ruta, calles en 3.0 km a la redonda
- Florentino Ameghino (village, 7225 hab. según OSM): a 2.2 km de la ruta, calles en 1.2 km a la redonda
- General Pinto (village, 6557 hab. según OSM): a 3.3 km de la ruta, calles en 1.2 km a la redonda
- Banderaló (village, 1447 hab. según OSM): a 1.3 km de la ruta, calles en 1.2 km a la redonda
- Coronel Granada (village, 1176 hab. según OSM): a 1.6 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0716 %

## Contenido

- Tramos: 3370, nodos: 2185, corredor de 2000 m por lado.
- Km por clase: unclassified 374.5, residential 245.7, trunk 179.5, tertiary 47.7, secondary 34.5, trunk_link 1.6, living_street 0.8, secondary_link 0.1
- Carriles: {'default': 3207, 'osm': 163} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 1478, 'default': 1892}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 8, (1, 'osm'): 10, (2, 'default'): 77, (2, 'osm'): 77}; superficie {'asphalt': 164, 'paved': 8}.
- Puentes: 2 tramos, 0.05 km.
- Rotondas: 25 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 4291 x 1204 puntos cada 40 m; de 83.5 a 135.4 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 447.
- Puentes: 0 tramos de viaducto (sobre otra ruta), 2 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 0.
- Calzada más alta sobre el campo: 0.8 m (tramo 3392).

## Ciudades (build_towns.py)

- General Villegas: 439 manzanas, 0 edificios de OSM, 7420 casas generadas
- General Pinto: 225 manzanas, 9 edificios de OSM, 5308 casas generadas
- Florentino Ameghino: 144 manzanas, 0 edificios de OSM, 3499 casas generadas
- Coronel Granada: 43 manzanas, 0 edificios de OSM, 1332 casas generadas
- Banderaló: 40 manzanas, 0 edificios de OSM, 122 casas generadas

## Agua (build_water.py)

- 277 lagunas, lagos y represas; 228 tramos de ríos, arroyos y canales (91 km).
- Más grandes: sin nombre (1303 ha), sin nombre (686 ha), sin nombre (461 ha), sin nombre (427 ha), sin nombre (420 ha)

## Campo (build_fields.py)

- Alambrados: 1040 tramos, 1120.9 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).
