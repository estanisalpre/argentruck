# Roadmap y estado

Fases del documento maestro (VISION.md §8) con su estado real. Una etapa se marca como
completa solo cuando sus criterios de aceptación se comprobaron en el editor.

| Fase | Tema | Estado |
|---|---|---|
| 0 | Preparación | Validada en editor (2026-10-14) |
| 1 | Personaje e interacción | Validada (1.1–1.4); limpieza 1.1b hecha (2026-10-15) |
| 2 | Vehículo (Chaos Vehicles, motor, caja secuencial) | Validada (2026-10-14); tablero, luces y freno de estacionamiento al final |
| 3 | Remolque | Validada en editor (2026-10-15) |
| 4 | Primer trabajo | Validada en editor (2026-10-15); documentación (carta de porte) y gastos pendientes |
| 5 | Inmersión (guardado, combustible, necesidades, mate, descanso) | En curso (`fase-5/inmersion`) |
| 6 | Clima (calendario, sol real, tiempo, temperatura, lluvia) | Validada en editor (2026-10-15); sonidos reales y efectos en el camión pendientes |
| 7 | Argentina 1:1, rutas primero (piloto RN 8 Pilar → Pergamino) | En curso (`fase-7/mundo-real`): etapas 0-1 hechas; mapa M; RN 8 jugable con relieve, puentes, distribuidores y 26 pueblos |
| 8 | Simulación ampliada | — |

---

## Fase 0 — Preparación

- [x] Verificar versión del motor: UE 5.8.
- [x] Proyecto C++ creado y compilando (editor y juego, Development Win64).
- [x] Git + Git LFS, remoto `git@github.com:estanisalpre/argentruck.git`.
- [x] Limpieza de la plantilla (variantes, mapa, plugins sin uso).
- [x] Estructura de carpetas de código y contenido.
- [x] Convenciones ([CONVENTIONS.md](CONVENTIONS.md)).
- [x] Escena de pruebas `L_Proto_Depot` como mapa por defecto.
- [x] Decisiones técnicas documentadas ([DECISIONS.md](DECISIONS.md)).
- [x] Scripts de compilación, automatización y verificación desde WSL.

**Validación en el editor (aprobada por el usuario el 2026-10-14):**
1. El editor abre directamente `L_Proto_Depot` sin errores en *Message Log*.
2. Content Browser muestra `ArgenTruck/` con la estructura nueva; no existen `ThirdPerson/`
   ni `Variant_*`.
3. *Play* (Alt+P): el personaje aparece en la playa de estacionamiento, camina, salta y
   mira con el mouse.
4. Se ve la ruta, la playa, el depósito y el cielo con iluminación correcta.

## Fase 1 — Personaje e interacción

Cámaras y teclas definidas en D-011: primera persona a pie, F para interactuar/subir/bajar,
C para alternar cabina ↔ exterior dentro del camión.

Objetivo: el jugador camina en primera persona, detecta objetos interactuables, sube a un
camión provisional y vuelve a bajar en una posición segura, sin perder el control.

Etapas, cada una se valida antes de pasar a la siguiente:

1. ✅ **Cámara en primera persona a pie** (validada en editor, 2026-10-14). `FirstPersonCamera`
   a ~1,66 m, el cuerpo gira con el mouse, malla propia invisible (`OwnerNoSee`). Se quitó el
   salto (`JumpAction`, `DoJumpStart/End`) por decisión de diseño: por ahora no se salta.
   1b. ✅ Soporte táctil y salto eliminados (2026-10-15, `cleanup_touch.py`): se sacó
       `BPI_TouchInterface` de `BP_DriverCharacter` y se borraron `Input/Touch/*` (UI_TouchSimple,
       UI_Thumbstick, BPI_TouchInterface) e `IA_Jump`, sin usos según el Asset Registry.
2. **Sistema de interacción.** `IInteractable` (interfaz C++, implementable en Blueprint) +
   `UInteractionComponent` en el personaje: traza desde la cámara, detecta el objeto enfocado,
   expone el texto de acción ("Subir al camión") y ejecuta con `IA_Interact` (tecla F).
   ✅ **Validado en editor (2026-10-14).** Se probó directamente con la puerta del camión
   (sin actor de prueba). Alcance 2,5 m, canal Visibility; HUD provisional con punto de mira y
   cartel "[F] Subir al camión" (D-013).
3. ✅ **Camión provisional** (validado en editor, 2026-10-14). `ATruckVehicle` (C++, pawn
   quieto) con `DoorInteraction`, `DriverSeat`, `ExitPoint`, `CabinCamera` y cámara exterior
   en brazo. `BP_TruckProto` (cajas a escala de un tractor 4x2), estacionado en
   `L_Proto_Depot` (D-012). Retirado en la Fase 2.2: lo reemplaza `BP_TruckMule`.
   Se adelantó a 1.1b y 1.2 a pedido del usuario. Validar: se ve a ~7 m del inicio, con la
   puerta izquierda de frente; tamaño creíble junto al personaje; no se puede atravesar.
4. **Entrada y salida.** Posesión del camión desde el PlayerController; el personaje se oculta,
   se desactiva su colisión y se adjunta. Al salir: se valida el punto de salida con un
   barrido de cápsula (sin geometría, con suelo debajo), se restaura todo y se vuelve a
   poseer al personaje. Cambio de Input Mapping Context a pie ↔ vehículo.
   ✅ **Validado en editor (2026-10-14).** F sube/baja, C alterna cabina ↔ exterior, siempre
   se entra en cabina. Bajar exige ≤ 5 km/h (`MaxExitSpeedKmh` en el BP del camión), lugar libre
   para la cápsula y piso a ≤ 50 cm; si no, aviso en pantalla. Inputs creados por
   `Tools/EditorPython/setup_vehicle_input.py` (`IA_Interact`, `IA_ExitVehicle`,
   `IA_ToggleCamera`, `IMC_Vehicle`).

Criterios de aceptación de la fase (VISION.md §10):
- El personaje entra y sale del camión sin perder el control.
- No se puede entrar si el vehículo no admite la interacción.
- No se puede salir si el camión supera una velocidad configurable.
- Nunca aparece dentro de geometría, debajo del camión ni en el aire.
- Estados del personaje y del vehículo sincronizados tras 20 ciclos de entrar/salir.

## Fase 2 — Vehículo (rama `fase-2/vehiculo`)

Objetivo: el camión se maneja con física de Chaos Vehicles, motor con RPM y caja manual con
embrague, manteniendo la subida/bajada y las cámaras de la Fase 1. Cada etapa se valida antes
de la siguiente.

1. ✅ **Mula de física** (validada en editor, 2026-10-14). Tractor 4x2 con medidas reales generado por script en
   Blender (`Tools/Blender/make_truck_mule.py` → `SourceArt/Vehicles/Trucks/Mule/SKM_TruckMule.fbx`):
   hueso `root` + `wheel_fl/fr/rl/rr`, origen en el piso entre ejes (D-015).
   Hecho: FBX generado y revisado con renders; importado con
   `Tools/EditorPython/import_truck_mule.py` en `Vehicles/Trucks/Mule/` (`SKM_TruckMule`,
   `SK_TruckMule`, `MI_TruckMule_*`). Verificado por script: 607 × 390 cm, apoyado en z = 0,
   5 huesos en su lugar, lado conductor en -Y, esqueleto conectado y colores (verificado desde
   disco con `check_truck_mule.py`).
   El Physics Asset no se generó en la importación: se arma a medida en la etapa 2.2.
2. ✅ **Chaos Vehicles básico** (validado en editor, 2026-10-14).
   `ATruckVehicle` hereda de `AWheeledVehiclePawn`. `BP_TruckMule` (8,5 t, motor 2300 Nm,
   caja automática de 9 marchas, tracción trasera) reemplaza al camión de cajas en la playa;
   armado por `setup_truck_mule.py`, verificado con `check_truck_mule_physics.py` (D-016).
   Regenerable completa con `Tools/Scripts/rebuild_truck_mule.sh`. Corregido: física apagada
   en la malla y esqueleto con escala 100 (ruedas mal ubicadas).
   W/S/A/D/Espacio; HUD con km/h, rpm y marcha. Falta: probar y medir 0–60 km/h y frenado
   desde 60 km/h. Pendiente conocido: las ruedas no giran a la vista (falta el Animation
   Blueprint con el nodo Wheel Controller).
   **Ajuste de manejo (en curso, pedido del usuario):** (a) ✅ `UTruckSpec` / `DA_Truck_Mule`
   con todos los números, reutilizable por cualquier camión (D-017), verificado por script;
   (b) ✅ volante simulado (D-017), ajustado por el usuario; (c) ✅ ruedas animadas, volante
   visible y suspensión de cabina (D-018), validados en editor (2026-10-14);
   (d) ✅ suspensión neumática del chasis (D-019); (e) ✅ motor con arranque (E) y caja
   secuencial (Shift/Ctrl) (D-019); (f) ✅ sonido de motor sintetizado (provisorio, a
   reemplazar por grabaciones) y cambios sin tirón (D-020). Validados en editor (2026-10-14).
   Las etapas 3 (tren motriz), 4 (motor) y 5 (caja) quedan cubiertas en lo esencial con
   Chaos + caja secuencial; el embrague se pospone hasta adaptar volantes/joysticks.
3. **Prueba del tren motriz.** Decidir con números si alcanza la transmisión de Chaos o se
   escribe un modelo propio de motor/embrague/caja que entregue par a las ruedas.
4. **Motor.** Arranque y apagado, ralentí, RPM, curva de par en `Curve_`.
5. **Caja manual.** Embrague, punto muerto, relaciones en Data Asset, calado.
6. **Cabina y cierre.** Tablero mínimo (RPM, velocidad, marcha), freno de estacionamiento,
   sonido de motor por RPM.

## Fase 3 — Semirremolque (rama `fase-3/remolque`)

Objetivo: enganchar un semirremolque con la **J**, manejar el conjunto articulado (curvas,
frenadas, marcha atrás) y desengancharlo, con todo reutilizable para cualquier semi.
(Tablero, luces y testigos de la Fase 2.6 se posponen al final, a pedido del usuario.)

Fase 3 validada en editor (2026-10-15). (La etapa 3 "manejo del conjunto" quedó cubierta con
`simulate_coupling.py` / `simulate_jackknife.py` y las pruebas del usuario.)

1. ✅ **Mula del semi** (vista en editor; corregida la altura de reposo en la 3.2):
   `make_trailer_mule.py` → `SKM_TrailerMule`; `ATrailerVehicle` + `DA_Trailer_Mule`
   (`UTrailerSpec`); `BP_TrailerMule` estacionado detrás del camión, apoyado en sus patas y
   frenado. Regenerable con `Tools/Scripts/rebuild_trailer_mule.sh` (D-021).
2. ✅ **Enganche / desenganche con J** (validado en editor, 2026-10-14): cartel amarillo "[J] Enganchar", articulación física, patas que se
   recogen, freno compartido, colisión del tractor en dos cajas (D-022).
3. **Manejo del conjunto**: estabilidad en curva y frenada, marcha atrás; medido con pruebas
   automáticas.
4. ✅ **Cámara y maniobras**: cámara exterior que encuadra el conjunto (validada). Ajustes
   pedidos: desenganche por "tijera" a 100°, colisión camión-semi, semi nivelado al enganchar
   (resorte trasero del tractor a 2200 N/cm); validados en editor (2026-10-15).
   Sin ayudas de marcha atrás (decisión de diseño).

## Fase 4 — Primer trabajo (rama `fase-4/trabajos`)

Objetivo del día: circuito completo de un trabajo — elegir contrato, buscar el semi cargado,
viajar, entregar y cobrar. Pesos argentinos (valores de prueba).

1. ✅ **Tablero de trabajos**: `DT_Contracts` desde CSV, `UJobSubsystem`, `BP_JobBoard` frente
   al depósito, menú con 1/2/3 y objetivo en el HUD (D-023). Validado en editor (2026-10-15).
2. ✅ **Semi cargado por contrato** (estilo ETS2, pedido del usuario; reemplaza la "dársena de
   carga") — validado en editor (2026-10-15): un semi por oferta en la playa,
   con el peso de la carga en la física; solo se engancha el del trabajo aceptado; resortes y
   freno automático de Chaos ajustados para 25–33 t (D-024).
3. ✅ **Acopio de destino y descarga** (validado en editor, 2026-10-15):
   "Acopio del Sur" a ~2,9 km; garita donde Seguridad asigna una puerta (A1..A8); dársenas sin
   marcas entre semis estacionados; brillo verde + J para desenganchar = entregado (D-025).
4. ✅ **Pago y billetera** (validado en editor, 2026-10-15): caja
   en el acopio, se cobra una sola vez con descuento por demora, plata en el HUD; el semi
   descargado se retira y el tablero repone otro (D-026). La plata aún no se guarda al cerrar.

Fuera de esta fase: documentación legal real (regla 7), combustible/peajes, guardado de partida
(este último pasó a la 5.0).

## Fase 5 — Inmersión (rama `fase-5/inmersion`)

Orden acordado con el usuario (2026-10-15): primero que la plata ganada se conserve y tenga
en qué gastarse.

0. ✅ **Guardado de partida** (validado en editor, 2026-10-15; la posición del jugador se
   corrigió después y falta re-probarla): plata, camión, jugador y trabajo en curso;
   autoguardado cada 60 s, al cobrar, al cargar gasoil y al salir (D-027).
1. ✅ **Combustible y estación de servicio** (validado en editor, 2026-10-15):
   consumo según la potencia del motor, medidor en el HUD, motor que se apaga sin gasoil,
   estación a 1,5 km con playero que carga y cobra (D-028).
2. ✅ **Necesidades** (validado en editor, 2026-10-15): cansancio, hambre y sed con barras en
   el HUD, parpadeos y microsueños, minimercado en la estación (D-029).
   2b. ✅ **Dormir** (validado en editor, 2026-10-15): cucheta con H (-50
       puntos) u hotel pago (todo a 0), desde 80 % de cansancio; 3 cafés por descanso; las 8 h
       corren para el plazo (D-030).
3. ✅ **Reloj del día** (validado en editor, 2026-10-15; la noche se aclaró en D-032): amanecer, día,
   atardecer y noche con sol argentino (al norte a mediodía), luna, exposición y niebla;
   hora en el HUD; dormir adelanta el reloj (D-031).
4. **Mate** (al final de la fase, pedido del usuario; la comida ya está en el minimercado).

## Fase 6 — Clima (rama `fase-6/clima`)

Pedido del usuario (2026-10-15): fecha real con estaciones, cinco estados del tiempo
(soleado, nublado, tapado, lluvia, tormenta), temperatura según datos reales; base para la
física y el desgaste del camión más adelante. Datos: normales 1991-2020 del SMN.

1. ✅ **Calendario y sol real** (validado en editor, 2026-10-15): 1/1/2026,
   estaciones del hemisferio sur, sol con ecuaciones de NOAA (salida y puesta reales) (D-032).
2. ✅ **Temperatura** (validado en editor, 2026-10-15): normales del SMN, ciclo
   del día, variación diaria y efecto del tiempo (D-033).
3. ✅ **Estados del tiempo** (validado en editor, 2026-10-15): sorteo por mes
   con datos del SMN, nubes, luz, gris, niebla; HUD y comandos (D-033).
4. ✅ **Lluvia, relámpagos y viento** (validado en editor, 2026-10-15; el clima cambia en
   escalera; sonido de lluvia provisorio hasta tener grabaciones): telones de lluvia, gotas en la pantalla y en los vidrios, relámpagos y refucilos,
   truenos con la demora del sonido, golpeteo en la chapa en la cabina, ráfagas (D-034, con
   ajustes tras la primera prueba).
5. (Futuro) Efectos en el camión: piso mojado, viento lateral, desgaste.

## Luces y limpiaparabrisas (adelantado de la Fase 2, en `fase-6/clima`)

✅ Validado en el editor (2026-10-15, D-035): luces del camión y del
semi (bajas, altas, posición, guiños con auto-cancelación, balizas, freno, marcha atrás,
laterales, gálibo), señas de luces, limpiaparabrisas de 4 posiciones que borra las gotas.
Pendiente de la Fase 2 original: tablero de instrumentos y freno de estacionamiento real.

## Carta de porte (pendiente de la Fase 4, en `fase-6/clima`)

Hecho y revisado con capturas, pendiente de probar (2026-10-15, D-036): con **TAB** se ve la
tabla del chofer. Sin trabajo, la tabla sola; desde que se acepta un contrato, su carta de
porte (remitente, destinatario, transportista, vehículo, bultos, peso, recorrido, flete, plazo)
que se va firmando: remitente al emitir, transportista al enganchar, destinatario con sello
"RECIBIDO CONFORME" al entregar. Al cobrar, la carta queda en el destino. Se guarda con la
partida (versión 7). Pendiente de la Fase 4: gastos.

Ajustes (2026-10-15, D-037): la tabla entra desde la izquierda y sale con TAB; rueda = acercar
la hoja (hasta x1,8) y mouse = moverla; cinta abajo con los datos del chofer; sin la tabla, la
rueda hace un zoom chico de la cámara (x1,5, a pie y en el camión). Revisado con capturas,
pendiente de probar.
**Pendiente a futuro**: los datos del chofer (nombre, DNI, empresa, CUIT, patente) hoy son
ficticios en `UWaybillSettings`; tienen que salir del perfil del jugador (menú "Nueva partida",
guardado en la partida).

## Linterna del chofer (en `fase-6/clima`)

Hecha y revisada con capturas, pendiente de probar (2026-10-15, D-038): **E** a pie prende y
apaga una linterna que alumbra hacia donde se mira, de día (tenue) o de noche. Al subir al
camión se apaga sola (ahí la E es el motor).

## Fase 7 — Argentina 1:1, rutas primero (rama `fase-7/mundo-real`)

Plan y fuentes en D-039. Objetivo: rutas reales a escala 1:1 generadas desde datos abiertos
(OpenStreetMap + mojones de Vialidad + relieve Copernicus), retocables a mano; ciudades en gris.
Piloto: RN 8 Pilar → Pergamino (~150 km), franja de terreno de ~2 km por lado + horizonte.

0. ✅ **Rama y decisiones** (2026-10-15): fuentes, licencias, arquitectura y demarcación
   argentina documentadas (D-039).
1. **Pipeline de rutas** (fuera de Unreal): OSM → grafo propio del corredor; largo vs. mojones
   oficiales < 1 %; informe de datos faltantes.
   Hecho, pendiente de revisar (2026-10-15, D-040): `Tools/GeoPipeline/build_roads.py` →
   `SourceArt/Geo/RN8/` (2.816 tramos, recorrido de 168,5 km). Largo vs. mojones donde el
   trazado coincide: +0,10 % / +0,18 %; variantes de la autopista nueva informadas aparte.
   Proyección local por región (0,002 %).
   Adelantado a pedido (2026-10-15, D-041): **mapa de la Argentina con la M** (provincias, rutas
   nacionales, ciudades, Malvinas, "Estás en: ...") y **L_Region_RN8 jugable en plano** (rutas
   reales como cintas, piso plano, camión en el km 55), ahora mapa por defecto. Revisado con
   capturas, pendiente de probar.
   Ajustes (2026-10-15, D-042): **ENTER reacomoda el camión** (volcado o trabado) y
   **demarcación argentina** en todas las rutas (bordes, carriles, eje blanco discontinuo o doble
   amarilla); fecha de los datos al pie del mapa M. Revisado con capturas, pendiente de probar.
2. **Terreno** de la franja + horizonte. Hecho, pendiente de probar (2026-10-15, D-043):
   Copernicus DEM sin árboles ni techos, celdas de 2 km cada 40 m + horizonte, rutas sobre
   terraplén con taludes. World Partition en `L_Region_RN8`: sigue pendiente (todo cargado).
3. **Generador de rutas** en Unreal: perfiles por clase, demarcación argentina (adelantada,
   D-042), terreno aplanado, **puentes y distribuidores a distinto nivel** (OSM `bridge` +
   `layer`: 151 puentes en el corredor; rampas con pendiente máxima, pilares, barandas).
   Puentes y distribuidores hechos, pendientes de probar (D-043): 51 tramos de viaducto a
   6,5 m con rampas de 5 %, 101 puentes sobre agua, 163 pilares, barandas de hormigón.
   Falta: agua en ríos y arroyos, mejor forma de los cruces a nivel y rotondas.
4. **Manejable de punta a punta**: rendimiento, memoria, disco por km. Se decide la escala de
   tiempo (1:1 o reloj acelerado).
5. **Ciudades grises**, mojones en su km real y carteles. Ciudades hechas, pendientes de probar
   (2026-10-15, D-045): 26 pueblos y ciudades con sus calles reales, 100 % conectados a la RN 8,
   6.382 manzanas con vereda, 41.287 edificios de OSM (Pergamino) y 143.793 casas generadas.
   Faltan mojones visibles y carteles. Ajuste (2026-10-16, D-046): pueblos separados de la
   autopista con su entrada real; cámara libre (Alt) para recorrer el mapa probando.
   Mojones visibles cada 1 km exacto en todas las rutas de la región (D-047).
   **Segunda región** (2026-10-16, D-047): RN 188 Junín - Lincoln (km 150 a 230) con Junín y
   Lincoln enteras; mapa por defecto con el camión en Junín.
   Materiales del pack MetaRoad: CitySample (2026-10-16, D-049): asfalto con textura en rutas y
   calles, veredas y hormigón, con nuestras líneas argentinas pintadas encima. Pendiente de probar.
   **El campo** (2026-10-16, D-050), pendiente de probar:
   - eje amarillo en las rutas de doble mano;
   - alambrados a los costados de rutas y caminos;
   - suelo con el Grass Material Pack y lotes de cultivos;
   - maíz, girasol, soja, trigo y colza en hileras, yuyos en la zona de camino y grupos de plantas,
     generados alrededor del jugador mientras se maneja;
   - lodo en los caminos de tierra.
6. **Gameplay** sobre el mapa real (depósitos, acopio, estación, contratos entre ciudades).
7. **Informe** para escalar al país.

Pendientes de la Fase 7: confirmar las licencias de datos.gob.ar e IGN; pantalla de créditos
con las atribuciones (OSM, Copernicus).
