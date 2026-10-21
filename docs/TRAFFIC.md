# Tránsito con IA — plan (Fase 8)

Estado: **aprobado** (2026-10-20, D-062). **T0 hecha** (red de carriles; revisada por el usuario). **T1 validada** por el usuario.
**T2 validada** por el usuario. **T3 validada**. **T5 hecha** (cruces: probada por script, pendiente de probar jugando). Primer modelo real: camioneta
`PICKUP_01` desde un STL descargado por el usuario (sin marcas, gris), con `import_traffic_model.py` (ver §5b). A futuro habrá **semáforos** en los cruces de rutas: la red ya los contempla (ver T0).
Rama prevista: `fase-8/transito`. Cada etapa se valida jugando antes de pasar a la siguiente (regla 1).

## 1. Qué se pide

- Tránsito "inteligente", con IA propia: cada vehículo decide su velocidad, frena, sigue al de
  adelante, adelanta, dobla y **se detiene detrás nuestro** (camión y acoplado incluidos).
- Velocidades según el tipo de ruta y de vehículo.
- Tipos de vehículo: **motos**, **autos familiares**, **utilitarios**, **camionetas**, **furgones tipo
  Sprinter** (o similares) y **camiones**. Sin marcas ni logos (regla 7): diseños genéricos propios.
- Modelos hechos por código en Blender (como el 1114 y las estaciones), y en Unreal: C++, datos
  en Data Assets / Data Tables, pruebas por script.

## 2. Investigación: ¿hay algo hecho?

| Opción | Qué es | A favor | En contra (para este juego) |
|---|---|---|---|
| **Mass Traffic** (City Sample de Epic) | El tránsito de la demo de Matrix: Mass (ECS) + ZoneGraph, miles de autos | Muy eficiente; código de Epic | **No es un plugin del motor**: hay que extraerlo de City Sample. Hay extracciones de la comunidad (p. ej. [MassTraffic-Test](https://github.com/Myxcil/MassTraffic-Test), "trying to understand it", para 5.7) con errores conocidos ([assert de ZoneGraph](https://forums.unrealengine.com/t/mass-traffic-assertion-failed-zone-graph-storage/2244928)). Pensado para una ciudad con semáforos, no para 1.400 km de ruta. ZoneGraph se "construye" en el editor con todo el mapa cargado (con World Partition y 16 GB, no entra). |
| **ZoneGraph del pack MetaRoad** ([UnrealDrive](https://unrealdrive.readthedocs.io/en/latest/integrations/ZoneGraph.html)) | Pasa los carriles de sus rutas a ZoneGraph | Ya tenemos el pack (materiales) | Solo en la versión **Pro**; y nuestras rutas NO son rutas de MetaRoad (son mallas generadas desde OSM). Además pide todas las regiones cargadas para construir. |
| **City Traffic Pro** ([Fab](https://www.fab.com/listings/b4aedd9f-2ca9-499d-b283-0d9864520a0d), [foro](https://forums.unrealengine.com/t/lyoshko-city-traffic-pro/2533887)) | Plugin pago: carriles, cruces, cambios de carril, cientos de autos | El más completo y actualizado (2026) | Rutas por splines puestas a mano; no sabe leer nuestro grafo; versión 5.8 sin confirmar; dependemos del vendedor. |
| [Traffic AI System](https://www.fab.com/listings/a279ba73-d690-4a97-9bfd-b14f658bea1b), [Intelligent Road Vehicle AI](https://www.fab.com/listings/f805ef8b-c244-49dd-a09e-655814c200bb), [Vehicle Traffic System](https://www.unrealengine.com/marketplace/en-US/product/vehicle-traffic-system), [Intelligent Traffic System](https://www.fab.com/listings/7f8c95c4-12fd-4e32-b4ab-e3e851799a0d) | Plugins pagos con splines, Chaos y árboles de comportamiento | Rápidos para una escena chica | Más viejos (5.2 en algún caso); física Chaos en cada auto (cara con decenas de autos); splines a mano. |
| [ue5-ai-traffic](https://github.com/rhapidfyre/ue5-ai-traffic) | Plugin gratis: Chaos + AIController | Código abierto, para aprender | Pequeño; mismo problema de splines y Chaos por auto. |

**Conclusión y propuesta (D-062): sistema propio y liviano**, sobre el grafo de rutas que YA tenemos
(`roads.json`: 8.000 a 30.000 tramos por región, con clase, mano única, carriles, velocidad máxima de
OSM cuando existe, puentes y alturas). Motivos:
1. Nuestro mundo sale de datos (1:1, toda la provincia); cualquier plugin pide rutas o splines puestas a
   mano. Convertir 1.400 km de rutas a splines de un plugin es más trabajo que escribir la IA.
2. Regla 7: "arquitectura independiente del proveedor" (de mapas y de código).
3. Rendimiento: el tránsito vive solo **alrededor del jugador** (~2 km) y se mueve **sin física**
   (cinemático, como en ETS2): siguen su carril calculando la posición. La física (Chaos) solo aparece
   si hay un choque. Así se pueden tener 40-80 vehículos con ~1 ms por cuadro.
4. Las reglas de manejo argentinas (prioridad de la derecha, adelantar por la izquierda, límites del art.
   51) se escriben tal cual, en datos.
Lo que sí tomamos de afuera: las ideas (carriles, reservas en los cruces, "LOD" de simulación como Mass
Traffic) y modelos clásicos de la literatura de tránsito: **IDM** (Intelligent Driver Model, para seguir
y frenar) y **MOBIL** (para decidir un cambio de carril o un adelantamiento).

## 3. Reglas de tránsito (fuente: Ley 24.449, [texto actualizado en Infoleg](https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/818/texact.htm))

Van a una Data Table (`DT_SpeedLimits`), no al código.
- **Art. 51, velocidad máxima.** Zona urbana: calles 40 km/h, avenidas 60 km/h; rutas que cruzan una
  zona urbana 60 km/h (salvo cartel). Zona rural: motos, autos y camionetas 110; micros y ómnibus 90;
  camiones 80. Semiautopistas: autos y motos 120. Autopistas: autos y motos 130, ómnibus 100.
  Encrucijadas urbanas sin semáforo: hasta 30.
- **Art. 52, mínimas.** Zona urbana y autopistas: la mitad de la máxima; caminos y semiautopistas: 40.
- **Art. 41, prioridad:** se cede el paso al que viene **por la derecha**, salvo señales, rotondas,
  semiautopistas, etc. (en el juego: la ruta principal tiene prioridad sobre la que llega).
- **Art. 42, adelantamiento:** por la izquierda, con el carril libre, nunca cerca de cruces, curvas,
  puentes o cimas; el adelantado facilita la maniobra (los camiones se corren en caminos angostos).
- Donde OSM trae `maxspeed`, manda ese dato (es el cartel real).
- **Ojo:** algunas provincias tienen ley propia (p. ej. Córdoba, Mendoza); para Buenos Aires vale la
  nacional (adhesión). Si se agregan otras provincias, revisar la de cada una.

Comportamiento de los conductores (supuesto de diseño, ajustable): cada uno tiene un "perfil" sorteado
(prudente, normal, apurado): quiere ir a un 85 % - 110 % de la máxima, deja más o menos distancia y
adelanta con más o menos margen. Los camiones van casi siempre a 80 o menos.

## 4. Tipos de vehículo (todos ficticios, sin marcas)

Medidas típicas del segmento (para que se sientan reales); valores finales en `traffic_vehicles.json`.
La "parte del tránsito" es un **supuesto de diseño** (no hay dato oficial a mano); va en `DT_TrafficMix`.

| Id | Tipo | Ejemplo de silueta | Largo x ancho x alto (m) | Velocidad deseada en ruta | Parte del tránsito (ruta / pueblo) |
|---|---|---|---|---|---|
| `MOTO_S` | Moto chica (110-150 cc) | moto de reparto | 1,9 x 0,7 x 1,1 (+ piloto) | 70-90 | 3 % / 15 % |
| `MOTO_R` | Moto de ruta (250-400 cc) | trail / naked | 2,1 x 0,8 x 1,2 (+ piloto) | 100-120 | 2 % / 3 % |
| `CAR_HATCH` | Auto familiar chico | hatchback 5 puertas | 4,0 x 1,75 x 1,5 | 95-115 | 18 % / 28 % |
| `CAR_SEDAN` | Auto familiar mediano | sedán 4 puertas | 4,5 x 1,8 x 1,48 | 100-120 | 16 % / 15 % |
| `CAR_WAGON` | Rural / SUV chico | familiar alta | 4,4 x 1,8 x 1,65 | 95-115 | 6 % / 6 % |
| `UTIL_S` | Utilitario chico | furgoneta compacta | 4,3 x 1,8 x 1,8 | 90-105 | 8 % / 12 % |
| `PICKUP` | Camioneta | pick-up doble cabina | 5,3 x 1,85 x 1,8 | 100-120 | 16 % / 10 % |
| `VAN_L` | Furgón grande | tipo Sprinter, techo alto | 5,9-7,0 x 2,0 x 2,7 | 90-100 | 7 % / 5 % |
| `TRUCK_M` | Camión mediano | chasis con caja (podemos reusar el 1114) | 8-9 x 2,5 x 3,3 | 75-80 | 8 % / 4 % |
| `TRUCK_SEMI` | Camión con semi | tractor + semi cerealero | 18,5 x 2,6 x 3,8 | 75-80 | 16 % / 2 % |
| (después) `BUS` | Colectivo de larga distancia | ómnibus 2 pisos | 14 x 2,6 x 4,1 | 90 | — |

Colores: cada vehículo sortea su pintura de una paleta realista (muchos blancos, grises y negros; pocos
colores fuertes), sin hacer un modelo por color.

## 5. Plan de Blender

Mismo método que el 1114, el acoplado y las estaciones: modelos armados **por código**, con colores por
vértice y datos en JSON.

**Archivos nuevos**
- `Tools/Blender/traffic_vehicles.json` — cada modelo: medidas, forma de la carrocería (perfil lateral
  en puntos: capot, parabrisas, techo, luneta, baúl), altura del piso, ruedas (radio, ancho, trocha,
  distancia entre ejes), luces (posición de faros, stops, giros), paleta de pintura, partes extra
  (barras de techo, caja de la pick-up, escalón del furgón).
- `Tools/Blender/traffic_kit.py` — piezas comunes (reusa `vehicle_shapes.py` del 1114): carrocería
  por **perfil extruido y redondeado** (el perfil lateral de cada modelo con su ancho por altura), vidrios,
  paragolpes, espejos, manijas, faros/ópticas, llantas y cubiertas, interior oscuro simple (asientos y
  tablero en bloques) y un **conductor** sentado simple (silueta de pocos polígonos, se ve a través del
  vidrio y de noche no importa). Moto: cuadro, tanque, asiento, ruedas y **piloto con casco**.
- `Tools/Blender/make_traffic_vehicles.py [--only CAR_HATCH] [--renders <carpeta>]` — arma todos los modelos,
  exporta a `SourceArt/Traffic/<Id>/` y deja `Traffic.blend` para retocar a mano.

**Qué exporta cada modelo**
- `SM_TV_<Id>.fbx` — carrocería SIN ruedas, en cm (D-021), origen en el piso en el medio del eje
  trasero (así el cálculo de la IA es simple: el vehículo "se apoya" en su eje trasero).
- Ruedas: una malla por tamaño (`SM_TV_Wheel_14`, `_16`, `_17LT`, `_22T` de camión, `_Moto`); la IA las
  gira por código (sin esqueleto: más barato que un SkeletalMesh por auto).
- `SM_TV_<Id>.mesh.json` — lo que el FBX no trae bien (D-058): sockets de las ruedas (`Wheel_FL`...), luces
  (`Light_HeadL`, `Light_Brake`, `Light_TurnL`...), punto del conductor, y la caja de colisión.
- **Ranuras de material** (comunes a todos): `Paint` (el color lo pone cada vehículo con Custom Primitive
  Data, sin material dinámico), `Trim` (plásticos y gomas), `Chrome`, `Glass`, `Lights` (emisivo: faros,
  stops, giros y balizas prendidos por Custom Primitive Data), `Interior`.
- **Niveles de detalle**: LOD0 ~8-15 mil triángulos (auto), LOD1 ~3 mil (desde ~40 m), LOD2 ~800 (caja
  con ventanas pintadas, desde ~150 m). Sin Nanite (detalles chicos: D-058).
- Renders de control por modelo (frente, perfil, 3/4 trasero y de noche con luces), como el 1114.

**Orden de los modelos** (se hace en tandas, cada tanda revisada con renders y en Unreal):
1. Tanda 1: `CAR_HATCH`, `PICKUP`, `UTIL_S` (cubren lo más común; prueban el kit).
2. Tanda 2: `CAR_SEDAN`, `CAR_WAGON`, `VAN_L`.
3. Tanda 3: `MOTO_S`, `MOTO_R` (con piloto).
4. Tanda 4: `TRUCK_M` (versión NPC del 1114, sin interior detallado) y `TRUCK_SEMI` (tractor + semi;
   el semi reusa la forma de la mula del semirremolque).

## 5b. Modelos descargados (agregado 2026-10-20, pedido del usuario)

Además de los modelos por código, se pueden usar vehículos **descargados** (STL, OBJ, FBX; SketchUp: exportar
antes a FBX u OBJ) con `Tools/Blender/import_traffic_model.py` y sus datos en `Tools/Blender/traffic_models.json`:
- Borra lo de la marca (regla 7): parrilla, letras y logos que vienen como piezas sueltas (cajas en el JSON); las
  piezas con texto grabado (barreros) se reemplazan por una lisa; el logo del centro de las ruedas se borra.
- Pone una parrilla genérica (panel negro con barras), separa las ruedas, pinta por clase (pintura, plásticos,
  vidrios, faros, ópticas, cubiertas, llantas), suaviza por ángulo y exporta en cm con el origen en el piso.
- `setup_traffic_models.py` lo importa con Nanite (muchos triángulos: sin simplificar a mano), materiales `M_TV_*`
  (la pintura la elige cada vehículo por Custom Primitive Data), colisión de caja y `DA_TV_<Id>` en `DA_Traffic`.
- **Licencia**: tiene que permitir uso comercial (Steam). El primero (camioneta doble cabina, STL de SketchUp) no
  trae licencia: PENDIENTE confirmarla antes de publicar. Diseños muy reconocibles: además de sacar logos, conviene
  cambiar la parrilla (hecho) y, si hace falta, ópticas.

## 6. Plan de Unreal y código

### 6.1 Pipeline: carriles desde `roads.json`
- `Tools/GeoPipeline/build_lanes.py --region <id>` (DESPUÉS de `build_terrain.py`): de cada tramo saca
  sus **carriles** (eje desplazado medio carril por lado, ancho de `road_profiles.json`, con alturas):
  - sentido, velocidad máxima (OSM `maxspeed` o la de la Data Table según clase y si está dentro de un
    pueblo: art. 51 "rutas que cruzan zona urbana: 60"), si se puede adelantar (mismas reglas que la
    doble línea amarilla de la demarcación: curvas de radio < 450 m, puentes, 15 m de los cruces),
  - **conexiones en cada cruce**: de qué carril a qué carril se puede seguir, con tipo de giro
    (derecho, izquierda, recto, vuelta en U prohibida) y **quién tiene prioridad** (ruta sobre calle;
    entre iguales, el de la derecha; rotondas: el que ya está adentro),
  - "salidas del mapa" (bordes de la región) para que el tránsito entre y salga.
  - Salida: `SourceArt/Geo/<región>/lanes.json` + sección en `report.md` (km de carril, cruces).
- `UGeoImportLibrary::ImportTrafficLanes` → `DA_TrafficLanes_<región>` (`UTrafficLaneGraph`: arreglos
  compactos, binario, se carga rápido). Etapa nueva `traffic` en `setup_region.py` y en el armador.

### 6.2 Clases nuevas (`Source/ArgenTruck/Traffic/`)
| Clase | Qué hace |
|---|---|
| `UTrafficLaneGraph` (Data Asset) | Carriles (puntos, largo acumulado, velocidad, adelantamiento), conexiones y cruces de una región. Busca "en qué carril estoy y a qué distancia" (grilla espacial). |
| `UTrafficSettings` (`DA_Traffic`) | Radios (aparecer a 0,6-2 km fuera de la vista, desaparecer a 2,5 km), cantidad por clase de ruta y por **hora del día** (curva), máximo de vehículos, perfiles de conductor, mezcla (`DT_TrafficMix` por ruta/pueblo), `DT_SpeedLimits`. |
| `UTrafficVehicleSpec` (`DA_TV_<Id>`) | Malla, ruedas, medidas, aceleración, frenada (normal y de emergencia), velocidad máxima, paleta, luces, sonido. |
| `UTrafficSubsystem` (subsistema del mundo, con Tick) | El cerebro: lista de "agentes" (estructuras simples, no actores), aparición/desaparición alrededor del jugador, IA de cada uno, y les da un actor visible solo a los cercanos. |
| `ATrafficVehicle` | Lo que se ve: carrocería + 4 ruedas que giran + luces + caja de colisión. Se reciclan (pool): no se crean ni destruyen en el juego. Lejos (> ~400 m): instancias simples por modelo, sin actor. |

### 6.3 La IA de cada vehículo (cada cuadro, en el subsistema)
1. **Seguir el carril**: avanza por la curva del carril (posición = distancia recorrida); la carrocería
   se apoya en la altura del carril y gira según la curva; ruedas delanteras giran como el volante.
2. **Velocidad deseada** = mínima entre: máxima de la vía para su tipo x su perfil, la de la curva
   (para no "doblar" a 100 en una curva cerrada), la del clima (lluvia: -15 %, niebla, noche).
3. **Seguir al de adelante (IDM)**: con la distancia y la velocidad del de adelante calcula cuánto
   acelerar o frenar, con distancia mínima y "tiempo de seguimiento" (~1,5 s). Ese "de adelante" puede ser
   otro vehículo del tránsito o **el jugador**: el camión y el acoplado se proyectan sobre los carriles
   como obstáculos (con su largo real). Si el jugador está parado en el carril, frenan y **se detienen
   detrás** (a ~3 m), esperan, tocan bocina si tarda, y si se puede, lo pasan.
4. **Adelantar (MOBIL + art. 42)**: en ruta de doble mano, si va más lento que lo que quiere, mira si el
   carril contrario está libre lo suficiente (distancia que necesita según las dos velocidades), si se
   puede adelantar en ese tramo, y si nadie de atrás ya está adelantando; pone el giro, adelanta y vuelve.
   En autovías, cambio de carril normal (y vuelve a la derecha).
5. **Cruces**: antes de un cruce, elige a dónde sigue (al azar, pesado por tipo de calle: en la ruta casi
   siempre sigue por la ruta) y pide **reserva** del cruce; si tiene que ceder (prioridad), frena y espera
   a que esté libre. Rotondas y accesos con la misma idea.
6. **Pueblos**: 40-60 km/h, más motos y autos, algunos estacionados al costado (después).
7. **Lo inesperado**: si algo bloquea mucho tiempo (choque, jugador cruzado), después de un rato esquiva
   lento o, si nadie lo ve, desaparece.
8. **Choque**: si el jugador lo golpea fuerte, ese vehículo pasa a física (una caja de Chaos con su masa),
   queda con balizas y sale de la IA; desaparece cuando nadie lo ve.

### 6.4 Rendimiento (metas)
- 40-80 vehículos activos alrededor del jugador en ruta; 0 en el campo lejos de rutas.
- IA: < 1 ms por cuadro en el hilo principal (agentes en arreglos simples, sin Tick por actor).
- Aparecen y desaparecen **fuera de la vista** (detrás de una curva, lejos, a espaldas), nunca de golpe
  delante del jugador.
- Medición con un `bench_traffic.sh` como el del campo (misma tanda, D-060).

### 6.5 Pruebas por script y comandos
- `simulate_traffic.py --gui-tick` (sin jugar): aparece tránsito alrededor de un punto, mide que nadie
  se superponga, que respeten la máxima, que **frenen detrás de un camión parado** y que adelanten.
- `capture_traffic.py --gui-tick`: capturas de día y de noche (luces).
- Comandos: `ArgenTruck.Transito 0/1`, `ArgenTruck.TransitoCantidad 2` (multiplica), `ArgenTruck.TransitoDebug 1`
  (dibuja carriles, reservas y a quién sigue cada uno), `ArgenTruck.TransitoAca CAR_HATCH` (pone uno adelante).

## 7. Etapas (una por vez, cada una validada jugando)

| Etapa | Qué se hace | Cómo se valida |
|---|---|---|
| **T0 Carriles** ✅ hecha (2026-10-20) | `build_lanes.py`, importación, etapa `traffic` del armador, dibujo de depuración; cruces con `control`, brazos y grupo para semáforos | Con `TransitoDebug 1`, los carriles caen sobre las rutas, con sentido, velocidad y conexiones correctas (revisado por script + el usuario mirando). |
| **T1 Un auto** ✅ validada (2026-10-20) | Subsistema + `ATrafficVehicle` con una caja de color (sin modelo todavía) que sigue el carril a su velocidad | El auto va por su mano, baja en las curvas, respeta 110 / 60 en pueblos. |
| **T2 Seguir y frenar** ✅ validada (2026-10-20) | IDM; el jugador (camión y acoplado) como obstáculo | Varios autos en fila sin chocarse; **se detienen detrás del camión parado** y arrancan cuando el camión arranca. |
| **T3 Aparecer y desaparecer** ✅ validada (2026-10-20) | Densidad por ruta y hora, pool, lejos = instancias | Manejar 50 km: siempre hay tránsito, nadie aparece de golpe a la vista, cuadros/s medidos. |
| **T4 Modelos, tanda 1** | Blender tanda 1 + importación + colores al azar + ruedas que giran | Se ven autos, camionetas y utilitarios de distintos colores. |
| **T5 Cruces y pueblos** ✅ por script (2026-10-21; trabas ocasionales: las revisa el usuario jugando) | Reservas, prioridad, giros, rotondas | En Junín: cruzan, ceden el paso, doblan; sin trabarse en 10 minutos de juego. |
| **T6 Adelantar** | MOBIL + reglas del art. 42 en doble mano; cambio de carril en autovía | Pasan al camión cuando hay recta y nadie de frente; nunca en curva o puente. |
| **T7 Modelos, tandas 2 a 4** | Sedán, rural, furgón, motos, camiones | Variedad completa en la ruta. |
| **T8 Luces, clima y sonido** | Faros de noche, stops al frenar, giros, balizas; más lento con lluvia; motor y bocina | De noche se ven las luces venir; con lluvia van más despacio. |
| **T9 Choques** | Física al chocar, balizas, limpieza | Chocar un auto no rompe el tránsito ni el juego. |
| **T5b Semáforos** (futuro, pedido del usuario) | `control = signal` en los cruces de rutas (`signal_candidate`), fases por brazo, una por grupo; el tránsito los respeta | El tránsito para en rojo; el jugador ve el semáforo. |
| **T10 Variedad** | Estacionados en pueblos, paradas en estaciones de servicio, colectivos | (Opcional, según el usuario.) |

Antes de T0: crear la rama `fase-8/transito` (con el editor cerrado) cuando el usuario lo autorice.

## 8. Riesgos y cosas a decidir

- **Decidir (usuario):** ¿sistema propio (recomendado) o comprar un plugin? Si se prefiere probar uno,
  se puede evaluar City Traffic Pro en un proyecto aparte, sin mezclarlo con este.
- **Decidir (usuario):** cuánto tránsito (sensación de ruta argentina: la RN 7 y la RN 8 cargadas de
  camiones; la RN 188 tranquila).
- Cruces de pueblos con calles de OSM mal conectadas: el pipeline las limpia o las deja sin tránsito.
- Los carriles salen del eje de OSM: en distribuidores y puentes puede haber saltos; se revisan con
  el dibujo de depuración.
- Choques con física: una caja simple al principio; deformación, nunca (fuera del alcance).
- Cinemático = no "siente" pozos ni barro: está bien para tránsito (como ETS2).
- Con World Partition, el tránsito no depende de que las rutas estén cargadas: el grafo de carriles es
  un dato aparte (siempre disponible), y las alturas vienen en él.

## Fuentes
- Ley Nacional de Tránsito 24.449, texto actualizado: [Infoleg](https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/818/texact.htm) (arts. 41, 42, 51, 52).
- Mass Traffic extraído de City Sample: [MassTraffic-Test](https://github.com/Myxcil/MassTraffic-Test); problemas: [foro de Epic](https://forums.unrealengine.com/t/mass-traffic-assertion-failed-zone-graph-storage/2244928); City Sample en 5.6: [foro de Epic](https://forums.unrealengine.com/t/how-can-i-use-the-city-sample-in-unreal-engine-5-6/2544089).
- ZoneGraph en MetaRoad (Pro): [UnrealDrive](https://unrealdrive.readthedocs.io/en/latest/integrations/ZoneGraph.html).
- Plugins de Fab: [City Traffic Pro](https://www.fab.com/listings/b4aedd9f-2ca9-499d-b283-0d9864520a0d), [Traffic AI System](https://www.fab.com/listings/a279ba73-d690-4a97-9bfd-b14f658bea1b), [Intelligent Road Vehicle AI](https://www.fab.com/listings/f805ef8b-c244-49dd-a09e-655814c200bb), [Intelligent Traffic System](https://www.fab.com/listings/7f8c95c4-12fd-4e32-b4ab-e3e851799a0d), [Vehicle Traffic System](https://www.unrealengine.com/marketplace/en-US/product/vehicle-traffic-system); libre: [ue5-ai-traffic](https://github.com/rhapidfyre/ue5-ai-traffic).
