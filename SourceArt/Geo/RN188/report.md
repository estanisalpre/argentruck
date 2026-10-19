# Informe del corredor RN 188 Junín - Lincoln

Generado 2026-10-16 15:07 con OSM del 261014 y mojones de Vialidad (2018/2019).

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

- Red conectada a la RN 8: 1427.6 de 1427.6 km (100.0 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 4 conectados agregando 14 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 2 pedazos, 0.2 km.
- Sueltos que quedan: 0.

## Pueblos y ciudades

- Junín (city, 101500 hab. según OSM): a 2.9 km de la ruta, calles en 5.0 km a la redonda
- Lincoln (town, 28051 hab. según OSM): a 3.2 km de la ruta, calles en 3.0 km a la redonda
- Agustín Roca (village, 995 hab. según OSM): a 3.4 km de la ruta, calles en 1.2 km a la redonda
- Bayauca (village, 516 hab. según OSM): a 8.0 km de la ruta, calles en 1.2 km a la redonda
- Saforcada (village, 431 hab. según OSM): a 6.1 km de la ruta, calles en 1.2 km a la redonda
- Balneario Laguna de Gómez (village, 230 hab. según OSM): a 4.3 km de la ruta, calles en 1.2 km a la redonda

Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0146 %

## Contenido

- Tramos: 10198, nodos: 6276, corredor de 2000 m por lado.
- Km por clase: residential 662.5, unclassified 399.7, tertiary 141.6, trunk 115.4, secondary 90.5, motorway 6.2, trunk_link 4.1, primary 4.0, living_street 3.4, secondary_link 0.2
- Carriles: {'default': 9837, 'osm': 361} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'default': 6422, 'osm': 3776}.
- RN 8 (tramos de la ruta): carriles {(1, 'default'): 4, (1, 'osm'): 8, (2, 'default'): 157, (2, 'osm'): 80, (3, 'osm'): 1}; superficie {'asphalt': 126, 'paved': 124}.
- Puentes: 20 tramos, 0.85 km.
- Rotondas: 129 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 1959 x 1321 puntos cada 40 m; de 64.1 a 105.4 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 291.
- Puentes: 2 tramos de viaducto (sobre otra ruta), 18 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 6.
- Calzada más alta sobre el campo: 7.3 m (tramo 9387).

## Ciudades (build_towns.py)

- Junín: 1880 manzanas, 18 edificios de OSM, 41231 casas generadas
- Lincoln: 567 manzanas, 156 edificios de OSM, 15479 casas generadas
- Saforcada: 56 manzanas, 0 edificios de OSM, 1478 casas generadas
- Bayauca: 47 manzanas, 5 edificios de OSM, 1248 casas generadas
- Balneario Laguna de Gómez: 41 manzanas, 0 edificios de OSM, 537 casas generadas
- Agustín Roca: 15 manzanas, 0 edificios de OSM, 305 casas generadas

## Agua (build_water.py)

- 107 lagunas, lagos y represas; 312 tramos de ríos, arroyos y canales (112 km).
- Más grandes: Laguna de Gómez (3201 ha), Laguna de Gómez (532 ha), Laguna de Gómez (434 ha), sin nombre (422 ha), Laguna de Gómez (381 ha)

## Campo (build_fields.py)

- Alambrados: 3273 tramos, 1105.9 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).
