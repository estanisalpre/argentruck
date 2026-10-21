# Informe del corredor RN 188 Lincoln - límite con La Pampa

Generado 2026-10-19 17:05 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 167.291 km. Donde el trazado coincide con los mojones (162 de 164): 166.846 km en el juego vs. 166.790 km medidos por Vialidad -> error +0.034 %; peor kilómetro +133 m (km 272). OK
  - Variante km 230-231: la ruta actual mide 0.26 km; el trazado viejo de los mojones, 1.10 km.
  - Variante km 398-399: la ruta actual mide 0.18 km; el trazado viejo de los mojones, 0.98 km.
- **vuelta (km decreciente)**: recorrido de 167.290 km. Donde el trazado coincide con los mojones (162 de 164): 166.845 km en el juego vs. 166.790 km medidos por Vialidad -> error +0.033 %; peor kilómetro +133 m (km 272). OK
  - Variante km 230-231: la ruta actual mide 0.26 km; el trazado viejo de los mojones, 1.10 km.
  - Variante km 398-399: la ruta actual mide 0.18 km; el trazado viejo de los mojones, 0.98 km.

## Conectividad

- Red conectada a la RN 8: 471.4 de 473.4 km (99.6 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 8 conectados agregando 23 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 1 pedazos, 0.0 km.
- Sueltos que quedan: 3.
  - 1.10 km: residential (sin nombre) cerca de (-201024, 243225)
  - 0.49 km: residential (sin nombre) cerca de (-284517, 212379)
  - 0.44 km: living_street (sin nombre) cerca de (-172632, 244222)

## Pueblos y ciudades

- General Villegas (town, 18275 hab. según OSM): a 2.0 km de la ruta, calles en 3.0 km a la redonda
- Florentino Ameghino (village, 7225 hab. según OSM): a 2.2 km de la ruta, calles en 1.2 km a la redonda
- General Pinto (village, 6557 hab. según OSM): a 3.3 km de la ruta, calles en 1.2 km a la redonda
- Banderaló (village, 1447 hab. según OSM): a 1.3 km de la ruta, calles en 1.2 km a la redonda
- Coronel Granada (village, 1176 hab. según OSM): a 1.6 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0716 %

## Contenido

- Tramos: 2806, nodos: 2185, corredor de 2000 m por lado.
- Km por clase: residential 245.7, trunk 179.5, secondary 34.3, tertiary 9.4, unclassified 2.0, trunk_link 1.6, living_street 0.8, secondary_link 0.1
- Carriles: {'default': 2643, 'osm': 163} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 936, 'default': 1870}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 8, (1, 'osm'): 10, (2, 'default'): 77, (2, 'osm'): 77}; superficie {'asphalt': 164, 'paved': 8}.
- Puentes: 1 tramos, 0.02 km.
- Rotondas: 25 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 4291 x 1204 puntos cada 40 m; de 83.5 a 135.4 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 335.
- Puentes: 0 tramos de viaducto (sobre otra ruta), 1 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 0.
- Calzada más alta sobre el campo: 0.8 m (tramo 3392).

## Ciudades (build_towns.py)

- General Villegas: 382 manzanas, 0 edificios de OSM, 6342 casas generadas
- General Pinto: 223 manzanas, 9 edificios de OSM, 5278 casas generadas
- Florentino Ameghino: 132 manzanas, 0 edificios de OSM, 3271 casas generadas
- Banderaló: 37 manzanas, 0 edificios de OSM, 122 casas generadas
- Coronel Granada: 33 manzanas, 0 edificios de OSM, 1027 casas generadas

## Agua (build_water.py)

- 204 lagunas, lagos y represas; 36 tramos de ríos, arroyos y canales (29 km).
- Más grandes: sin nombre (739 ha), sin nombre (637 ha), sin nombre (452 ha), sin nombre (436 ha), sin nombre (428 ha)

## Estaciones de servicio (build_fuel.py)

- En OpenStreetMap: 12 en la región (~2455 en la provincia).
- Puestas: 4 (BHELL_V1 1, BHELL_V2 1, CPF_V2 1, CPF_V3 1).
- No entraron: 4 (lejos de una ruta armada).
- No entraron: 4 (pisa otra calle o ruta).

## Campo (build_fields.py)

- Alambrados: 178 tramos, 369.7 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).

## Tránsito (build_lanes.py)

- 2806 tramos, 5555 carriles (942 km de carril), 10366 conectores.
- Cruces: 1397; rotondas (puntos): 25; calles sin salida: 175; entradas/salidas en el borde: 10; continuaciones: 219.
- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): 7.
- Red principal (de cualquier carril se llega a cualquier otro): 81.1 % del largo; carriles sin salida: 105.
- Km de carril por categoría: rural 493, semi_motorway 11, urban_avenue 30, urban_street 409.
