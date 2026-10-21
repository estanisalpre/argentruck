# Informe del corredor RN 12 Zárate - Brazo Largo (límite con Entre Ríos)

Generado 2026-10-20 10:09 con OSM del 261014 y mojones de Vialidad (2018/2019).

## Validación del largo (mojones oficiales)

- **ida (km creciente)**: recorrido de 30.756 km. Donde el trazado coincide con los mojones (29 de 31): 29.519 km en el juego vs. 29.010 km medidos por Vialidad -> error +1.756 %; peor kilómetro +310 m (km 93). FUERA DE TOLERANCIA
  - Variante km 81-82: la ruta actual mide 0.76 km; el trazado viejo de los mojones, 1.00 km.
  - Variante km 111-112: la ruta actual mide 0.48 km; el trazado viejo de los mojones, 1.00 km.
- **vuelta (km decreciente)**: recorrido de 30.861 km. Donde el trazado coincide con los mojones (29 de 31): 29.505 km en el juego vs. 29.010 km medidos por Vialidad -> error +1.706 %; peor kilómetro +310 m (km 93). FUERA DE TOLERANCIA
  - Variante km 81-82: la ruta actual mide 0.88 km; el trazado viejo de los mojones, 1.00 km.
  - Variante km 111-112: la ruta actual mide 0.48 km; el trazado viejo de los mojones, 1.00 km.

## Conectividad

- Red conectada a la RN 12: 4.3 de 8.6 km (50.5 %).
- Pedazos que estaban sueltos (sus accesos salen del corredor): 11 conectados agregando 64 tramos reales de OSM.
- Descartados por no tener camino a la red en 15 km: 4 pedazos, 1.0 km.
- Sueltos que quedan: 3.
  - 4.11 km: trunk Complejo Ferrovial Zárate - Brazo Largo cerca de (104429, 343647)
  - 0.08 km: trunk Ruta Provincial 6 cerca de (91648, 316769)
  - 0.06 km: primary Ruta Nacional 193 cerca de (82237, 315649)

## Pueblos y ciudades


Error de la proyección local (largo proyectado vs. geodésico, todo el grafo): +0.0105 %

## Contenido

- Tramos: 15, nodos: 5031, corredor de 2000 m por lado.
- Km por clase: trunk 8.5, primary 0.1, trunk_link 0.0
- Carriles: {'osm': 12, 'default': 3} (default = OSM no lo dice, se usa el de la clase).
- Superficie: {'osm': 14, 'default': 1}.
- RN 12 (tramos de la ruta): carriles {(2, 'default'): 17, (2, 'osm'): 68}; superficie {'concrete': 21, 'paved': 24, 'asphalt': 40}.
- Puentes: 9 tramos, 7.60 km.
- Rotondas: 0 tramos.

Datos: © colaboradores de OpenStreetMap (ODbL); mojones: Vialidad Nacional (datos.gob.ar).

## Relieve y puentes (build_terrain.py)

- Relieve: 811 x 1021 puntos cada 40 m; de -5.1 a 37.0 m sobre el nivel del mar.
- Celdas de 2 km con detalle: 18.
- Puentes: 0 tramos de viaducto (sobre otra ruta), 9 sobre agua u otra cosa.
- Tramos con rampa (a más de 0,5 m sobre el terraplén): 0.
- Calzada más alta sobre el campo: 1.3 m (tramo 4552).

## Ciudades (build_towns.py)


## Ciudades (build_towns.py)

## Agua (build_water.py)

- 4 lagunas, lagos y represas; 12 tramos de ríos, arroyos y canales (23 km).
- Más grandes: sin nombre (30 ha), sin nombre (11 ha), sin nombre (9 ha), sin nombre (3 ha)

## Campo (build_fields.py)

- Alambrados: 6 tramos, 2.0 km.
- Zonas cada 10 m (fieldzones.png) y máscara del suelo cada 20 m (fieldmask.png).

## Estaciones de servicio (build_fuel.py)

- En OpenStreetMap: 0 en la región (~2455 en la provincia).
- Puestas: 0 ().

## Tránsito (build_lanes.py)

- 15 tramos, 29 carriles (17 km de carril), 22 conectores.
- Cruces: 0; rotondas (puntos): 0; calles sin salida: 0; entradas/salidas en el borde: 8; continuaciones: 11.
- Cruces que conviene semaforizar (rutas que se cruzan, cruces físicos): 0.
- Red principal (de cualquier carril se llega a cualquier otro): 10.1 % del largo; carriles sin salida: 6.
- Km de carril por categoría: rural 0, semi_motorway 17.
