# Registro de decisiones técnicas

Cada decisión indica fecha, contexto, qué se decidió y qué implica. Si una decisión se
revierte, no se borra: se marca como reemplazada y se agrega la nueva.

---

## D-001 · Unreal Engine 5.8, proyecto C++ desde plantilla Third Person
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** Hay UE 5.8 instalado (launcher) y Visual Studio 2026. El documento maestro
pide Blueprints con C++ cuando aporte ventaja real; la simulación del camión lo va a necesitar.

**Decisión:** Proyecto C++ (`ArgenTruck`) creado desde la plantilla Third Person, que trae
personaje, Enhanced Input y cámara listos.

**Consecuencias:** Hay que compilar para abrir el editor tras cambios de C++. Se puede
trabajar en Blueprint igual que en un proyecto solo-Blueprint.

## D-002 · Proyecto en disco de Windows, edición desde WSL
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** Unreal corre en Windows; abrir proyectos desde el filesystem de WSL (`\\wsl$`)
es lento y rompe el monitoreo de archivos y Live Coding.

**Decisión:** El proyecto vive en `C:\Users\USUARIO\Documents\Unreal Projects\ArgenTruck`.
Desde WSL se accede por `/mnt/c/...` (y el symlink `~/Projects/argentruck`). Compilación y
automatización del editor se invocan desde WSL con los scripts de `Tools/Scripts/`.

**Consecuencias:** Git sobre `/mnt/c` es algo más lento. Hay que usar rutas de Windows al
pasar argumentos a ejecutables de Windows (`wslpath -w`), cosa que los scripts ya hacen.

## D-003 · Un único módulo de juego
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:** Todo el código de juego en el módulo `ArgenTruck`, organizado por carpetas de
dominio con include path en la raíz del módulo. Se crean módulos nuevos solo con un motivo
concreto (ver ARCHITECTURE.md).

**Consecuencias:** Simplicidad ahora; si más adelante se separa un dominio en su propio
módulo, los includes por ruta de dominio facilitan moverlo.

## D-004 · Contenido propio bajo `/Game/ArgenTruck/`
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** El documento maestro propone carpetas en la raíz de `Content/`. Los paquetes de
Fab/Marketplace se instalan en la raíz con su propio nombre y se mezclarían con las nuestras.

**Decisión:** Todo lo propio dentro de `Content/ArgenTruck/` con la estructura por dominio
del documento maestro (adaptada, ver ARCHITECTURE.md). Lo de terceros queda en la raíz.

**Consecuencias:** Se distingue de un vistazo qué es nuestro, qué hay que licenciar y qué se
puede borrar. Facilita auditar licencias antes de publicar (VISION.md §11).

## D-005 · Git LFS sin bloqueo de archivos
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** Inicialmente se marcaron `.uasset`/`.umap` como `lockable`. Git LFS deja de solo
lectura los archivos *lockable* que no están bloqueados, y Unreal no pudo guardar ni mover
assets ("No está reservado ni es escribible").

**Decisión:** LFS sin `lockable`. Desarrollo de una sola persona: el bloqueo no aporta.

**Consecuencias:** Si se suma gente que edite los mismos assets binarios, reactivar
`lockable` y configurar el proveedor de Git en el editor (Revision Control) para que bloquee
al editar.

## D-006 · Automatización del editor con Python
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:** Se habilitan `PythonScriptPlugin` y `EditorScriptingUtilities` (solo editor; no
se empaquetan). Las operaciones masivas o repetibles sobre assets se hacen con scripts en
`Tools/EditorPython/`, ejecutados con `Tools/Scripts/editor_python.sh`.

**Consecuencias:** Mover, borrar o crear assets queda documentado y es reproducible. Los
scripts que modifican assets requieren el editor cerrado.

Nota: las operaciones que renombran assets fallan en modo commandlet (`-run=pythonscript`)
y necesitan el editor completo (`--gui`).

Nota: `bDeveloperMode=True` (en `DefaultEngine.ini`) hace que el editor genere
`Intermediate/PythonStub/unreal.py` al abrirse con interfaz (no en modo commandlet). VS Code
lo usa vía `python.analysis.extraPaths` para autocompletar la API `unreal`.

## D-007 · Limpieza de la plantilla
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:** Se eliminaron las variantes Combat, Platforming y SideScrolling (código y
contenido), el mapa `Lvl_ThirdPerson`, los interactuables de `LevelPrototyping` y los plugins
StateTree/GameplayStateTree. Antes se verificó con el Asset Registry que solo los usaban los
propios mapas de la plantilla (script `Tools/EditorPython/phase0_reorganize_content.py`).
Los Blueprints e Input reutilizables se movieron a `/Game/ArgenTruck/` corrigiendo
referencias.

**Consecuencias:** StateTree puede volver más adelante (IA de tráfico, NPCs). El soporte táctil
heredado (`Input/Touch`) sigue porque `BP_DriverCharacter` implementa `BPI_TouchInterface`;
se elimina al rehacer el personaje en la Fase 1.

## D-008 · Mapas de prototipo sin World Partition
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:** Los mapas de `Maps/Prototype` y `Maps/Tests` son niveles clásicos. Los mapas de
`Maps/Regions` usarán World Partition (con Large World Coordinates, ya activo por defecto en
UE5) cuando empiece la Fase 6.

## D-009 · Configuración de render de la plantilla, sin cambios por ahora
**Fecha:** 2026-10-14 · **Estado:** pendiente de revisión

**Contexto:** La plantilla deja activos Lumen, Virtual Shadow Maps, Substrate y
`r.RayTracing=True`. El ray tracing por hardware duplica la compilación de shaders y exige GPU
compatible.

**Decisión:** No se toca hasta tener contenido representativo (camión y ruta) para medir.
Revisar en la Fase 2 o 6 junto con los requisitos mínimos de PC para Steam.

## D-010 · Idioma de código y documentación
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:** Identificadores en inglés; comentarios, documentación y commits en español;
texto del juego en español rioplatense como `FText` localizable (ver CONVENTIONS.md).

## D-011 · Cámaras del jugador y teclas de subir/bajar
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- **A pie:** solo primera persona. Sin cámara en tercera persona y sin cuerpo visible por
  ahora (se reevalúa cuando haya manos en el volante).
- **En el vehículo:** al subir se sigue en primera persona (cabina). La tecla **C** alterna
  entre cabina y tercera persona exterior del camión.
- **Al bajar:** siempre se vuelve a primera persona a pie.
- **Tecla F:** interactuar a pie (incluye subir al camión cuando se está cerca de la puerta)
  y bajar del camión. No hay conflicto: cada acción vive en su propio Input Mapping Context
  (a pie / vehículo).

**Consecuencias:** El personaje pierde el brazo de cámara de la plantilla. Las dos cámaras
del vehículo pertenecen al camión, no al personaje.

## D-012 · Camión provisional: pawn quieto de cajas, medidas en el Blueprint
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** Para subir y bajar (Fase 1) no hace falta física ni un modelo final. Los modelos
de camión gratuitos de internet suelen ser extracciones de ETS2/ATS o réplicas con marcas
(regla 7) y traen huesos y escalas que complican Chaos Vehicles.

**Decisión:**
- `ATruckVehicle` hereda de `APawn` en la Fase 1; en la Fase 2 pasa a `AWheeledVehiclePawn`
  manteniendo sus componentes (`DoorInteraction`, `DriverSeat`, `ExitPoint`, `CabinCamera`,
  `ExteriorSpringArm`/`ExteriorCamera`).
- C++ crea los componentes sin medidas; posiciones y tamaños viven en el Blueprint hijo,
  generado por script (`create_proto_truck.py`, retirado en la Fase 2.2) para que sea reproducible.
- Medidas de tractor 4x2 típico: 6,5 × 2,5 × 3,9 m, 3,8 m entre ejes, ruedas de 1 m.
  Puerta del conductor a la izquierda (circulación por la derecha).
- `DoorInteraction` solo bloquea trazas del canal Visibility (lo usará el rayo de
  interacción de la etapa 1.2) y no frena al jugador.
- Para la física (Fase 2) se hará una "mula" propia en Blender por script (malla con huesos
  por rueda, medidas reales). El modelo final se compra con licencia comercial (Fab) o se
  encarga, con diseño propio y sin marcas.

**Consecuencias:** La vista de cabina mira desde dentro de un cubo: sus caras no se ven desde
adentro, así que se ve el exterior "a través" de la cabina; el tablero y el volante de cajas
sirven de referencia hasta tener una cabina modelada.

## D-013 · Interacción y subida/bajada del camión
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- **Interacción:** `IInteractable` recibe la parte exacta mirada (`HitComponent`), así un actor
  puede tener varias zonas (p. ej. solo la puerta del camión es usable, no el paragolpes).
  `UInteractionComponent` tira un rayo por el canal Visibility desde la vista del jugador.
- **Subir/bajar en el PlayerController**, no en el camión ni en el personaje: es quien cambia
  de pawn y de controles. El camión solo pide `EnterVehicle` / `ExitVehicle`.
- **Al subir**, el personaje no se destruye: se oculta, sin colisión ni movimiento, enganchado
  a `DriverSeat` (viaja con el camión en la Fase 2).
- **`ExitPoint` marca aproximadamente los pies.** Al bajar, el código busca el piso real con un
  rayo hacia abajo (desde la cintura hasta 50 cm bajo los pies) y apoya la cápsula 5 cm por
  encima; recién ahí comprueba que no choque con nada. Sirve para cualquier altura de
  personaje y para pisos desparejos. (Apoyar la cápsula exactamente sobre el piso cuenta como
  choque: fue la causa del primer "No hay lugar para bajar".) El motivo de cada bajada
  bloqueada queda en el log como `Warning` de `LogArgenTruck`.
- **Controles por contexto:** `IMC_OnFoot` + `IMC_MouseLook` a pie; `IMC_Vehicle` +
  `IMC_MouseLook` en el camión. F existe en ambos sin conflicto.
- **HUD provisional en C++ con Canvas** (`AArgenTruckHUD`): punto de mira, cartel de
  interacción, ayuda de teclas y avisos. Evita depender de widgets que hoy no se pueden armar
  por script; se reemplaza por WBP_ cuando la interfaz crezca.

## D-014 · Memoria en la PC de desarrollo (16 GB)
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** Live Coding falló con `C3859 / C1076` (sin memoria virtual para el PCH): 15,9 GB
físicos con 29,7 de 30,5 GB comprometidos. WSL ocupaba sus 10 GB (`memory=10GB`) entre
VS Code, IntelliSense y caché de archivos, que WSL no devuelve a Windows por sí solo.

**Decisión (configuración recomendada):**
- `C:\Users\USUARIO\.wslconfig`: `memory=6GB` y, en `[experimental]`,
  `autoMemoryReclaim=gradual` (WSL devuelve la caché a Windows).
- Archivo de paginación de Windows administrado por el sistema o fijo de 32 GB en el SSD:
  el compilador de Unreal reserva mucha memoria virtual por cada PCH.
- IntelliSense limitado a 2 GB por proceso (`C_Cpp.intelliSenseMemoryLimit`).
- Preferir el VS Code de Windows con la extensión WSL: la interfaz deja de ocupar memoria de WSL.

## D-015 · Mula de física generada por script en Blender
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- La malla de prueba de la Fase 2 se genera con `Tools/Blender/make_truck_mule.py`
  (Blender 5.2 LTS, sin interfaz, vía `Tools/Scripts/blender.sh`). Las medidas son parámetros
  al principio del script: tractor 4x2, 3,70 m entre ejes, cubiertas 295/80 R22.5 (1,04 m),
  duales atrás, quinta rueda a 1,20 m, cabina cab-over de 2,48 m de ancho y 3,90 m de alto.
- Esqueleto: `root` en el origen (piso, punto medio entre ejes) y `wheel_fl`, `wheel_fr`,
  `wheel_rl`, `wheel_rr` en el centro de cada rueda (los duales comparten hueso). Todos los
  huesos apuntan a +Y con giro 0, para llegar a Unreal sin rotación (con `root` apuntando a Z,
  el centro de masa y la caja de colisión de Chaos quedaban girados 90° y el camión volcaba). Cada rueda
  está pegada 100 % a su hueso. El modelo final deberá respetar estos nombres.
- Blender: X adelante, +Y izquierda; en Unreal el lado del conductor queda en -Y.
- Exportación FBX **en centímetros** (escena con unidad 0,01 y escala ×100 aplicada antes de
  exportar) y la armadura llamada `Armature` (Unreal no la agrega como hueso extra). Corrección
  de la Fase 2.2: exportado en metros, el hueso `root` llegaba con escala 100 y Chaos calculaba
  las ruedas 100 veces más cerca del centro (camión disparado, resortes de 2,8 MN).
- **Archivos fuente de arte** en `SourceArt/` (fuera de `Content/`, por Git LFS). Los renders
  de control van a `Saved/Previews/` (no se versionan).

**Consecuencias:** Cambiar medidas = editar un número y regenerar. La verificación visual se
hace con renders automáticos (Workbench) con una persona de 1,75 m como escala.
Importación en Unreal (`import_truck_mule.py`, UE 5.8 vía Interchange): los materiales llegan
como instancias (`MaterialInstanceConstant`) y se renombran a `MI_TruckMule_*`; la opción
`create_physics_asset` se ignora, así que el Physics Asset se crea aparte (etapa 2.2).
Dos errores del primer intento, ya corregidos en los scripts: (1) en Blender el color que se
exporta es el "Base Color" del Principled BSDF, no `diffuse_color` (si no, todo llega blanco);
(2) renombrar el esqueleto dejó la malla apuntando a un redirector que no se guardó, y la malla
quedó sin esqueleto. Ahora el script repara referencias, borra redirectores, guarda todo, y
`check_truck_mule.py` verifica desde el disco en una sesión nueva.

## D-016 · Camión con Chaos Vehicles (Fase 2.2)
**Fecha:** 2026-10-14 · **Estado:** vigente (valores iniciales, se ajustan probando)

**Decisión:**
- Plugin `ChaosVehiclesPlugin` (Experimental en UE 5.8) habilitado. `ATruckVehicle` hereda de
  `AWheeledVehiclePawn`: la raíz es la malla esquelética y todo lo demás cuelga de ella.
- `BP_TruckMule` (en `Vehicles/Trucks/Mule/`) reemplaza a `BP_TruckProto`, que se retiró.
  Valores de partida (en `setup_truck_mule.py`, guardados en los BP): 8500 kg, centro de masa
  en (55, 0, 110) cm; chasis = una caja de 607 × 248 × 345 cm con base a 45 cm; motor 2300 Nm,
  2200 rpm máx., ralentí 600; caja automática de 9 marchas (12,3 → 1,0) con diferencial 3,4;
  tracción trasera; ruedas de 52,2 cm de radio, dirección 35°, freno 8000 Nm por rueda,
  freno de mano 16000 Nm atrás. Suspensión y rigidez lateral escaladas desde los valores de
  auto de Chaos (×~5,7): sujeto a ajuste.
  Corrección: el resorte de Chaos está en N/cm. Adelante 5000 N/cm y atrás 3000 N/cm (~5–7 cm
  de hundimiento quieto, dentro de los 10 cm de recorrido); con 1400 la suspensión hacía tope.
  Verificado con `simulate_truck.py`: se asienta derecho, 4 ruedas en contacto, ~64/36 % de
  carga adelante/atrás.
- La curva de par vive en `SourceArt/Data/Vehicles/Curve_Engine_Torque_Mule.csv` (rpm,fracción)
  y se importa como `Curve_Engine_Torque_Mule`: Python no puede escribir curvas embebidas.
- `ATruckVehicle` activa `bSimulatePhysics` en la malla: `AWheeledVehiclePawn` la crea
  apagada (en la plantilla de Epic se tilda a mano) y sin eso Chaos no simula.
- Diagnóstico de manejo en el log, 1 vez por segundo con conductor
  (`argentruck.TruckDiagnostics`, encendido por defecto mientras se ajusta la física).
- Vidrios: `M_ProtoGlass` (translúcido, dos caras) asignado a la ranura `M_Glass` de la mula por
  `setup_truck_mule_glass.py`.
- Sin conductor, Chaos ignora pedales y freno de mano: el camión se deja con `SetParked(true)`
  al empezar y al bajar; al subir se libera.
- Se crea el módulo de editor `ArgenTruckEditor` con `UVehicleSetupLibrary` para lo que Python
  no puede hacer: dejar un solo cuerpo en el Physics Asset, leer/editar ese cuerpo y mapear
  una tecla con el modificador Negate (A = dirección a la izquierda).
- Caja automática por ahora: la caja manual con embrague es la etapa 2.5 y depende de la
  prueba del tren motriz (2.3).

**Pendiente conocido:** las ruedas no giran ni doblan a la vista: falta un Animation Blueprint
(clase `VehicleAnimationInstance` con el nodo *Wheel Controller*), que se arma en el editor.


## D-017 · Especificación de camión en Data Asset y volante simulado
**Fecha:** 2026-10-14 · **Estado:** vigente

**Contexto:** Los números de física vivían en el Blueprint del camión, cargados por script: un
segundo camión obligaba a repetirlos. El usuario pidió que la mecánica sea reutilizable por
todos los camiones y un volante "tipo Euro Truck Simulator".

**Decisión:**
- `UTruckSpec` (Data Asset `DA_Truck_*`, en `Data/Vehicles/`) concentra masa, centro de masa,
  aerodinámica, motor (con su curva), caja, ejes (`FTruckAxleSpec`: resorte N/cm,
  amortiguación, recorrido, barra estabilizadora, neumáticos, frenos, ángulo de dirección) y
  volante (`FTruckSteeringSpec`). Un camión nuevo = malla + Data Asset + BP hijo de
  `ATruckVehicle`, sin código.
- `UTruckMovementComponent` (subclase de `UChaosWheeledVehicleMovementComponent`, que
  `ATruckVehicle` usa por defecto) aplica chasis, motor y caja desde el Spec justo antes de
  que Chaos cree la física.
- Chaos lee suspensión/neumáticos/frenos de la **clase** de rueda: los ejes del Spec se copian
  a `BP_*_Wheel*` con `apply_truck_spec.py` (todos los camiones del proyecto). Al empezar,
  el camión avisa en el log si una rueda no coincide con su Spec.
- **Volante simulado** en `ATruckVehicle` (tick solo con conductor): mientras se mantiene A/D
  gira progresivamente (360°/s detenido → 90°/s a 80 km/h); al soltar vuelve solo al centro
  (15°/s detenido → 240°/s desde 40 km/h). 720° por lado = ruedas a 35°. Las ruedas siguen
  al volante; el retardo propio de Chaos en la dirección se anula. Al bajarse, el volante
  queda donde estaba. HUD y diagnóstico muestran el ángulo del volante.

## D-018 · Animación del camión en C++, suspensión de cabina y volante visible
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- `UTruckAnimInstance` (C++, sin Animation Blueprint): `ATruckVehicle` la asigna sola a su
  malla. Mueve los huesos de las ruedas con el giro, la dirección y la suspensión que calcula
  Chaos (misma convención que el nodo Wheel Controller de Epic), el hueso `cab` con la
  suspensión de cabina y `steering_wheel` con el volante simulado. Cualquier camión con huesos
  así nombrados la usa sin hacer nada (nombres y eje de la columna configurables en el BP).
- **Suspensión de cabina** (`FCabSuspension`, C++ puro): resorte-amortiguador por eje que
  sigue la aceleración del chasis. Frenar = nariz abajo, acelerar = atrás, curva = hacia
  afuera. Parámetros en `UTruckSpec.Cab` (inclinación por g, topes, frecuencia, rebote).
  El asiento, la cámara de cabina y el conductor van montados en el hueso `cab`.
- **Mula:** hueso `cab` (pivote en el piso de la cabina, con cabina, deflector, vidrios,
  faros, parrilla y espejos) y `steering_wheel` (hijo de `cab`; aro de 44 cm, 3 rayos, marca
  a las 12 y "logo" con barra descentrada; columna a 60° sobre la horizontal).
- Ruedas delanteras a 50° (real 45–50°). El volante quedó como lo ajustó el usuario
  (900° por lado y retornos rápidos).
- `EngineRevUpMOI` / `EngineRevDownRate` en el Spec (20 / 400): con la inercia de motor de
  auto de Chaos, el motor en punto muerto se aceleraba tanto que la caja automática "cazaba"
  marchas y el camión no pasaba de ~12 km/h. Con 20 sube de 1ª a 4ª normalmente.
- `setup_truck_mule.py` ya no pisa un `DA_Truck_Mule` existente.

Corrección validada en editor: el volante gira con ángulo POSITIVO alrededor del eje de la
columna (Unreal es "mano izquierda"); con el signo negativo, D lo giraba a la izquierda.

**Verificación automática:** `simulate_truck_drive.py` (acelera, frena y dobla solo): cabina
+3,1° al acelerar, −3,6° al frenar, 2° en curva; ruedas animadas; 37 km/h en 5 s.

## D-019 · Motor con arranque, caja secuencial, BP_TruckBase y suspensión neumática
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- **Motor** (`ETruckEngineState`: Off / Starting / Running) en `ATruckVehicle`. El camión
  empieza apagado; **E** (solo en los controles de vehículo, o sea, adentro) arranca: dura
  `StartDuration` (1,2 s) con vibración de la cámara de **cabina** (en tercera persona no) y
  queda en ralentí. E de nuevo lo apaga, aun andando. Apagado: sin par (`SetMaxEngineTorque(0)`),
  rpm 0 en el HUD y **dirección dura** (`EngineOffRateStopped` 5°/s, `EngineOffRateMoving`
  15°/s). Valores en el Spec.
- **Caja secuencial** (`bAutomatic = false` en `DA_Truck_Mule`): **Shift** sube, **Ctrl**
  baja (… 1 → N → R). En secuencial, S es solo freno (`bReverseAsBrake = bAutomatic`).
  Embrague: más adelante, junto con volantes/joysticks. HUD muestra R / N / número.
- **`BP_TruckBase`** (`Vehicles/Base/`): padre de todos los camiones con los controles ya
  asignados (`IA_EngineToggle` E, `IA_ShiftUp` Shift / RB, `IA_ShiftDown` Ctrl / LB y los
  anteriores). `BP_TruckMule` hereda de él.
- **Suspensión neumática** en la mula: resortes 1800 / 1000 N/cm, amortiguación 1,2, barra
  0,1, recorrido 20 / 15 cm. Medido: chasis 2° de cabeceo al frenar y 3,7° en curva (antes
  0,8° y 1,1°, y volvía en 0,07 s).
- `apply_truck_spec.py` saltea camiones base sin Spec.

**Sonido:** se evaluaron opciones (sintetizado en C++, grabaciones con licencia libre, paquete
pago o grabación propia). Recomendado: sintetizado como provisorio; reemplazo con grabaciones
para el juego final.

## D-020 · Sonido de motor sintetizado y cambios sin tirón
**Fecha:** 2026-10-14 · **Estado:** vigente (sonido provisorio)

**Decisión:**
- `UTruckEngineSoundComponent` (subclase de `USynthComponent`, módulo AudioMixer): diésel
  sintetizado en C++, sin grabaciones. Un "golpe" por explosión (cilindros/2 por vuelta),
  ruido de combustión que crece con la carga, filtro que se abre al acelerar, burro de
  arranque (~180 rpm + zumbido) y desvanecimiento al apagar. Sonido 3D, ubicado en el motor
  (en la mula: 210, 0, 100). Parámetros en `UTruckSpec.EngineSound` (cilindros, volumen,
  volumen en ralentí, timbre sordo/abierto, burro, distancia). Se reemplazará por grabaciones
  con licencia (o propias) para el juego final, sin cambiar la lógica.
- **Cambios sin tirón:** después de entrar cada marcha el par sube de 15 % a 100 % en
  `ShiftTorqueRampTime` (0,6 s), como soltar el embrague con suavidad; y el acelerador sube
  a `ThrottleRiseRate` (2/s = de 0 a fondo en 0,5 s) y baja a `ThrottleFallRate` (4/s).
  El par máximo (2300 Nm) no se tocó: el problema era cómo llegaba a las ruedas.

## D-021 · Semirremolque: ATrailerVehicle, especificaciones comunes y herramientas compartidas
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- **`UVehicleSpec`** (base abstracta, `Vehicles/VehicleSpec.h`): masa, centro de masa,
  aerodinámica y "qué eje usa cada rueda". `UTruckSpec` y **`UTrailerSpec`** (un único `Axle`
  para todo el tridem) heredan de ella. Los valores ya guardados en `DA_Truck_Mule` se
  conservaron (Unreal guarda las propiedades por nombre). `FTruckAxleSpec` se movió a
  `VehicleSpec.h` (mismo nombre, para no perder datos).
- **`IVehicleSpecProvider`** (interfaz): `UTruckMovementComponent` obtiene el Spec del dueño
  sin saber su tipo. Si no es un `UTruckSpec`, no hay motor (par 0), el freno no exige
  controlador (lo manda el tractor) y S no hace reversa.
- **`ATrailerVehicle`** (Chaos, sin motor): `KingpinPoint`, anima ruedas con
  `UTruckAnimInstance` (ahora sirve para cualquier `AWheeledVehiclePawn`; cabina y volante
  solo en camiones) y suelto queda **frenado** (`SetParked`), como un semi sin aire.
- **Mula del semi** (`make_trailer_mule.py`): 13,54 × 2,5 × 4,1 m, origen bajo el perno rey
  (perno a 1,20 m = altura de la quinta rueda del tractor), tridem a −8,28 / −9,59 / −10,90 m
  con duales, patas en −2,2 m. Física: un cuerpo con dos cajas (carrocería desde el plano del
  perno rey hacia arriba, y patas). `DA_Trailer_Mule`: 7000 kg, centro de masa (−600, 0, 170),
  suspensión neumática 720 N/cm. Estacionado detrás del camión, alineado para retroceder.
- **Herramientas compartidas:** `Tools/Blender/mule_common.py` (piezas, ruedas, esqueleto,
  exportación en cm, renders), `Tools/EditorPython/vehicle_import_tools.py` (importar,
  renombrar, verificar escala/huesos/rotación; reset genérico). `apply_truck_spec.py` y
  `truck_spec_tools.py` sirven para camiones y semis. `simulate_truck.py` vigila a los dos.

**Verificación automática:** ambos se asientan y quedan quietos; el semi apoya en sus patas
con −1,7° de cabeceo.

## D-022 · Enganche con J: quinta rueda, articulación física y patas que se recogen
**Fecha:** 2026-10-14 · **Estado:** vigente

**Decisión:**
- `ATruckVehicle` tiene `FifthWheel` (en la mula, (-145, 0, 120)). Con conductor, busca cada
  cuadro un `ATrailerVehicle` suelto cuyo `KingpinPoint` esté a ≤ `CouplingDistance` (35 cm)
  en planta, entre −10 y +`CouplingHeightTolerance` (30 cm) de altura y con ≤ 20° de
  diferencia de rumbo: el HUD muestra **"[J] Enganchar" en amarillo**. Parámetros en
  `UTruckSpec.Coupling`.
- **J** (`IA_Couple`, en `BP_TruckBase`): crea un `UPhysicsConstraintComponent` en la quinta
  rueda con el eje X hacia arriba: giro a los costados libre (twist), cabeceo ±10° y
  inclinación ±4° (swings), sin colisión entre camión y semi. El marco del lado del semi es su
  **perno rey**, así la física lo lleva a la quinta rueda. J de nuevo desengancha si el camión
  va a ≤ 3 km/h. El semi enganchado recibe freno y freno de mano del camión; al bajarse el
  conductor, ambos quedan estacionados.
- **Patas del semi** con hueso propio (`legs`), 10 cm más largas: suelto, el perno rey descansa
  apenas por encima de la quinta rueda (el tractor pasa por debajo). Enganchado, las patas
  suben 35 cm en 2 s (animación) y su forma de colisión (índice 1) se apaga; al desenganchar
  bajan y vuelven a apoyar.
- **Colisión del tractor en dos cajas**: cabina (alta) y chasis bajo (hasta 112 cm, por debajo
  de la quinta rueda), para que el frente del semi pase por encima.

**Verificación automática** (`simulate_coupling.py`): perno rey 1,6 cm sobre la quinta rueda en
reposo; engancha; separación 0,0 cm andando a 24 km/h; articulación hasta 47° en curva con
1,7° de inclinación del semi; frenada sin tijera; desengancha y el semi queda en sus patas.
- **Cámara exterior con semi** (`UTruckSpec.Camera`): al enganchar, el brazo se alarga
  `CoupledArmExtra` (14 → 27 m) y su centro de giro se corre hacia el centro del semi
  (`CoupledPivotBlend` 0,5) y sube 1,5 m, en 1 s (`TransitionSpeed`); al desenganchar vuelve.
  Con semi, el brazo no se acorta por colisión (el semi quedaría "en el medio").
- **Tijera** (`Coupling.JackknifeAngle`, 100°): si el ángulo camión-semi lo supera, el semi se
  desengancha solo (a cualquier velocidad) y avisa en pantalla. Verificado con
  `simulate_jackknife.py`: retrocediendo con el volante a fondo se suelta a los 100°.
- **Camión y semi chocan entre sí** (la articulación ya no desactiva la colisión): doblado de
  más, el semi pega contra la cabina. (En la mula, la cabina está lejos del frente del semi:
  el desenganche por tijera llega antes que el golpe.)
- **Semi nivelado al enganchar**: la causa del "semi mirando el piso" era la suspensión trasera
  del tractor dimensionada para ir vacío (1000 N/cm): con los ~2600 kg del semi hacía tope y
  la cola se hundía. Trasero a **2200 N/cm** (vacío ~7 cm, enganchado ~12 cm de hundimiento):
  medido, el semi enganchado queda a −0,07° (antes −1,5°). Patas del semi 5 cm más largas
  (pie a −15 cm): suelto, el perno rey descansa ~3 cm sobre la quinta rueda.
  `Coupling.CoupledKingpinLift` permite además levantar el frente unos cm (hoy 0).
- Sin ayudas para la marcha atrás (líneas, cámara trasera): decisión de diseño, por realismo.

## D-023 · Trabajos: contratos en tabla, subsistema de trabajos y tablero
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- **Contratos** = filas `FCargoContract` en `DT_Contracts` (`Data/Cargo`), importada desde
  `SourceArt/Data/Jobs/DT_Contracts.csv` (fuente de verdad; se reimporta con
  `setup_jobs.py`). Campos: mercadería, peso (kg), zona de origen/destino (Id + nombre),
  pago en pesos, plazo (min) y descuento por minuto de demora. **Valores de prueba, no tarifas
  reales.** Cargas compatibles con un semi furgón: yerba mate y cemento en bolsas, alimentos
  envasados (los granos a granel irán con un semi tolva).
- **`UJobSubsystem`** (GameInstance): el trabajo en curso (`FActiveJob`: contrato, etapa
  `PickUp` / `InTransit` / `Delivered`, hora de aceptación) y el plazo. De a un trabajo.
  (La etapa "cargar en dársena" se reemplazó por "buscar el semi ya cargado": ver D-024.)
- **`AJobBoard`** (interactuable con F, `BP_JobBoard` frente al depósito): ofrece hasta 3
  contratos de su tabla. Menú provisorio en el HUD: 1/2/3 acepta, Retroceso cierra (Esc
  corta el Play en el editor); se cierra solo al alejarse 4 m o subir a un vehículo.
- HUD: objetivo del trabajo arriba a la izquierda ("Cargá en ..." / "Llevá la carga a ...")
  con el tiempo restante (en rojo si hay demora).
- Documentación legal (carta de porte, balanzas): fuera de esta fase; solo con fuentes
  argentinas verificadas (regla 7).

## D-024 · Un semi cargado por contrato (estilo ETS2) y física con carga
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión (pedido del usuario):** como en Euro Truck, cada contrato ofrecido tiene **su semi
ya cargado estacionado en la playa**; al aceptar, hay que ir a buscarlo con el camión y
engancharlo. Reemplaza la etapa 4.2 "dársena de carga con F".
- **Contrato → semi:** columna `TrailerClass` en `DT_Contracts.csv` (`TSoftClassPtr` a
  `BP_TrailerMule` por ahora; más adelante, tolva, tanque, etc.).
- **`AJobBoard::TrailerSlots`** (relativos al tablero, editables con widget en el mapa): al
  empezar, el tablero hace aparecer el semi de cada oferta en su lugar (aparición diferida) y le
  pone la carga (`ATrailerVehicle::SetCargo`: contrato + kg). Hoy: perno rey en x = 25 m,
  y = 52 / 60 / 68 m, mirando a +X. `setup_jobs.py` los configura y **saca el semi suelto**
  `Trailer_Mule` del mapa; `setup_trailer_mule.py` ya no coloca ninguno (salvo `--place`).
- **Carga en la física:** `IVehicleSpecProvider` suma `GetCargoMassKg()` /
  `GetCargoCenterOfMass()` (centro de la carga en `UTrailerSpec::CargoCenterOfMass`, 2,40 m de
  alto). `UTruckMovementComponent::ApplyMass` suma la masa y promedia el centro de masa.
  Ejemplo: 7 t + 26 t de cemento = 33 t con el centro a ~2,1 m. Como los componentes se crean
  antes de que termine la aparición diferida, `SetCargo` llama a `RefreshMass()`, que actualiza
  el cuerpo ya creado (**no** `RecreatePhysicsState`: duplicaba la suspensión de Chaos).
- **Reglas del enganche:** un semi de contrato solo se engancha si es el del trabajo aceptado
  (`UJobSubsystem::CanCoupleTrailer`; si no: "Ese semi es de otro trabajo"). Enganchar el del
  trabajo pasa a "Llevá la carga a ..." (`InTransit`); soltarlo antes de entregar vuelve a
  "Buscá el semi". HUD: "Buscá el semi (a N m) y engancharlo".
- **Resortes para carga** (`migrate_loaded_springs.py`): tridem del semi 720 → **2700 N/cm**
  y eje trasero del tractor 2200 → **6000 N/cm**. Con 33 t, el tridem lleva ~20 t y la quinta
  rueda ~13 t: con los valores viejos hacían tope y el piso del semi se apoyaba en el chasis.
  Contra: vacíos son más duros (se hunden ~3 cm).
- **Freno automático de Chaos desactivado en semis** (`StopThreshold = 0`): Chaos frena a fondo
  a todo vehículo casi quieto (< 10 cm/s) sin acelerador ni freno. Un semi nunca acelera:
  cargado, el tractor no lograba sacarlo de ese umbral y quedaba clavado (0,2 km/h, motor en
  ralentí). Suelto lo sigue frenando `SetParked`.

**Medido (simulaciones, sin jugar):** semis de 25 / 31 / 33 t estacionados quietos;
`simulate_coupling` con el de 33 t: engancha, llega a 16,6 km/h, dobla, frena y desengancha;
`simulate_truck_drive` (solo el camión) sin cambios notables (cabeceo al frenar -1,9°);
`simulate_jackknife`: con `JackknifeAngle = 135,6°` (valor actual del DA) el semi choca contra
la cabina a ~125° y no se desengancha solo. El usuario decide dejarlo así (2026-10-15).

**Validado en editor** (2026-10-15): el usuario aceptó un contrato, enganchó su semi cargado y
lo arrastró.

## D-025 · Destino lejano, garita de seguridad y dársenas sin marcas
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión (pedido del usuario):** entregar como en un acopio real.
- **"Acopio del Sur"** a ~2,9 km del depósito (la ruta se extendió hasta x = 3,1 km), al sur
  de la ruta: acceso, playa, galpón con 8 portones numerados **A1..A8 en la pared** y cartel en
  la entrada. Lo arma `setup_destination.py` (re-ejecutable: borra y rehace las carpetas
  `Acopio` y `Environment/RoadExt` del mapa).
- **Garita** (`AGateGuard`, `BP_GateGuard`): hay que bajarse y hablar con Seguridad (F). Si se
  trae el semi del trabajo enganchado (a menos de 200 m), asigna al azar una dársena libre del
  destino: "Andá a la Puerta A5". Si no, contesta según el caso (no hay nada a tu nombre, traé
  el semi, ya te dije la A5, ya está descargado).
- **Dársenas** (`ADeliveryBay`, `BP_DeliveryBay`), una por portón, **sin marcas en el piso**.
  5 tienen un semi de decorado (`SkeletalMeshActor` con la malla de la mula: sólido, no se
  engancha); las libres (A3, A5, A7) quedan entre dos semis, a 2,5 m de cada uno. Un
  rectángulo invisible de 15,5 x 3,8 m comprueba que las 4 esquinas de la planta del semi
  (caja de la malla) estén adentro y que esté detenido (< 1 km/h): ~±0,65 m de costado y
  ~±1 m de largo de margen; torcido 8° ya no entra.
- Bien estacionado y enganchado: **brillo verde difuminado** en el piso (plano con
  `M_BayGlow`: verde sin luz; rectangular con bordes difuminados y suave —brillo 1, opacidad
  0,35—, a pedido del usuario tras probarlo: el primero era un óvalo muy intenso) y HUD "Bien estacionado
  [J] Desenganchar". Desenganchar ahí = **entregado** (`Delivered`, se congela el plazo, la
  dársena queda ocupada con ese semi, que ya no se puede volver a enganchar). Soltarlo en otro
  lado vuelve a "Buscá el semi" (la dársena asignada se mantiene).
- El trabajo sigue en curso hasta **cobrar** (4.4, en una caja): no se toma otro antes.
- HUD: flecha + distancia hacia el objetivo (tu semi, o la garita del destino). La dársena NO
  tiene flecha: se busca por el número del portón.
- La "carta de porte" u otro papel con la dársena queda fuera: requisitos legales solo con
  fuentes argentinas verificadas (regla 7). Por ahora Seguridad lo dice de palabra.

**Medido (`simulate_delivery.py`, sin jugar):** semi de 33 t puesto en la Puerta A5 — derecho
y 40 cm corrido: estacionado; 1 m corrido, girado 8° o 2 m afuera: no. 5/5.

**Validado en editor** (2026-10-15): garita, dársenas, brillo y entrega con J.

## D-026 · Caja de pago y billetera
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- **Caja** (`APayDesk`, `BP_PayDesk`) en el acopio, a la izquierda entrando a la playa, con
  cartel "CAJA". Con la carga entregada, se habla con el cajero (F) y se **cobra**:
  `UJobSubsystem::CompleteJob` calcula el pago, lo suma a la billetera y **cierra el trabajo**
  (no se puede cobrar dos veces; recién ahí se puede tomar otro).
- **Descuento por demora:** `LatePenaltyPerMinute` por minuto (o fracción) pasado del plazo al
  momento de la **entrega**, sin bajar de $0. Ejemplo: $1.050.000, 3 min tarde, 2 %/min ->
  -6 % -> $987.000. El cajero lo dice ("Llegaste 3 min tarde: -6 %").
- **Billetera** (`UWalletSubsystem`, `Gameplay/Economy/`): pesos en `int64`, empieza en $0, se
  ve arriba a la derecha del HUD. Vive en la GameInstance: dura toda la partida pero **todavía
  no se guarda al cerrar el juego** (llega con el guardado de partida, pendiente).
  `UWalletSubsystem::FormatPesos` es el formato único de pesos ("$1.150.000").
- Al cobrar, el semi descargado **se retira** (se destruye: "se lo lleva otro chofer") y su
  dársena queda libre; el tablero pone un semi nuevo, cargado, en su lugar de la playa la
  próxima vez que se toma ese contrato.
- HUD con la carga entregada: "cobrá en la caja de ..." con flecha hacia la caja.

**Validado en editor** (2026-10-15): circuito completo de la Fase 4 (tablero -> semi ->
viaje -> garita -> dársena -> caja -> plata en el HUD).

## D-027 · Guardado de partida (Fase 5.0)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- Un solo lugar de guardado, **"Partida"** (`Saved/SaveGames/Partida.sav`), con
  `UArgenTruckSaveGame` (versión 1): plata, camión (transformación), jugador (al volante, o a
  pie con posición y mirada) y trabajo en curso (contrato, etapa, plazo restante, dársena
  asignada por su nombre, posición del semi y si iba enganchado).
- `USaveGameSubsystem` (`Core/`, GameInstance) guarda y carga:
  - **Carga** un cuadro después de empezar (`AArgenTruckGameMode::BeginPlay`, ya existen el
    jugador y los semis del tablero). Orden: plata -> camión -> trabajo (el semi es el que el
    tablero estacionó para ese contrato: se lo lleva a donde quedó y se lo re-engancha) ->
    jugador (sube al camión con `EnterVehicle` o aparece a pie). El plazo sigue desde lo que
    quedaba (se corre la hora de aceptación).
  - **Guarda:** autoguardado cada `AutosaveIntervalSeconds` (60 s, en el GameMode), al cobrar
    en la caja y al salir (`AArgenTruckPlayerController::EndPlay`: el GameMode no sirve para
    esto, al parar el Play el mundo ya soltó al controlador). HUD: "Partida guardada" 2 s.
  - **No guarda** antes de haber intentado cargar (pisaría la partida con el mapa recién
    abierto) ni sin jugador (las simulaciones con "Simulate in Editor" no tocan la partida).
- Para empezar de cero: borrar `Saved/SaveGames/Partida.sav` con el juego cerrado.
- `UWalletSubsystem::Get` / `UJobSubsystem::Get` (y `GetStage`): acceso desde Blueprint y
  Python.

**Medido (`Tools/Scripts/test_save.sh`, Play real automático; respalda y restaura la partida
real):** partida 1 con $12.345 y el semi de Cemento enganchado -> partida 2: misma plata,
camión a 0 cm, trabajo en viaje con el semi enganchado, plazo 1498 -> 1495 s. Sin probar por
script: un trabajo ya entregado.

**Corrección tras probarlo (2026-10-15):** el jugador aparecía siempre en el inicio.
(1) Al parar el Play el personaje ya está desarmado y su posición da (0,0,0): ahora el
PlayerController anota en cada cuadro dónde está el jugador (`RememberPlayer`) y el guardado
usa eso. (2) La carga espera a que exista el personaje (`IsPlayerReady`, reintenta cada 0,1 s;
sin jugador abandona a los 5 s). `test_save.sh` ahora hace 3 partidas: jugador a pie a 0 cm de
donde quedó y, tras subirlo al camión, aparece al volante. (3) Si la partida no tiene un
lugar válido del jugador (archivos de antes de la corrección), aparece **bajando del camión**,
al lado de la puerta (a pedido del usuario: había quedado lejos).

**Validado en editor** (2026-10-15), salvo la posición del jugador (corregida después).

## D-028 · Gasoil y estación de servicio con playero (Fase 5.1)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- **Consumo físico**, sin tablas por velocidad: litros/hora = ralentí + potencia (kW) x
  litros por kWh, con potencia = acelerador x `MaxTorque` x curva de par(rpm) x rpm. Con carga
  se acelera más y en marchas más bajas: gasta más solo. Valores en `UTruckSpec::Fuel`
  (`FTruckFuelSpec`): tanque 400 L, partida nueva con 150 L, ralentí 2,5 L/h, 0,24 L/kWh
  (diésel ~200 g/kWh), `ConsumptionScale` (1 = real; para pruebas o dificultad), reserva 10 %.
- **Sin gasoil** el motor se apaga ("¡Te quedaste sin gasoil!") y no arranca.
- HUD en el camión: "Gasoil 152 / 400 L (46 L/h)"; naranja con "RESERVA" bajo el 10 %.
- **Estación de servicio** a mitad de camino (x = 1,5 km, lado norte), armada por
  `setup_service_station.py`: playón, 2 islas con surtidor y **playero** (`AFuelPump`,
  `BP_FuelPump`, en `Gameplay/Economy/`), techo, minimercado y cartel de precio. Como en
  Argentina, carga el playero: se estaciona al lado (a menos de 12 m), **motor apagado**, se
  baja y se le habla (F). Llena de a 2,5 L/s (real ~1,3; se acelera para no esperar tanto) y
  cobra lo cargado de la billetera; se corta si el camión arranca o se mueve, o si no alcanza la
  plata. Al terminar avisa los litros y el total, y guarda la partida.
- Precio **de prueba**: $1.500 el litro (en `BP_FuelPump`), no un precio real.
- La partida guarda el gasoil (`UArgenTruckSaveGame` versión 2).
- `blockout_tools.py`: funciones comunes de armado de lugares (las usan el acopio y la
  estación).

**Medido (`simulate_fuel.py`, sin jugar):** ralentí 2,5 L/h; acelerando (0,7) ~54 L/h; con
0,02 L el motor se apaga y no vuelve a arrancar; surtidor: 10 L en 4 s, cobró $15.039
(= litros x precio). **Validado en editor** (2026-10-15). Con el consumo real, un viaje al acopio y vuelta gasta pocos litros: para
probar la reserva, subir `ConsumptionScale` en `DA_Truck_Mule`.

## D-029 · Necesidades del chofer y minimercado (Fase 5.2)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- **Cansancio, hambre y sed** (0 = bien, 100 = al límite) en `UDriverNeedsComponent`, en el
  personaje (sigue corriendo al volante: el personaje viaja sentado en la cabina). Números en
  `DA_DriverNeeds` (`UDriverNeedsSpec`, `Data/Needs/`), **por hora de juego**: cansancio 6,25
  %/h (16 h despierto), x1,5 manejando (> 5 km/h); hambre 12,5 %/h (8 h); sed 20 %/h (5 h);
  con hambre o sed al 100 %, el cansancio sube al doble.
- **Escala de tiempo provisoria** en el Spec: 1 s real = 10 s de juego (1 minuto real = 10 de
  juego), hasta que el reloj del día (5.4) tome ese papel. Así, la sed se llena en ~30 min
  reales, el hambre en ~48 y el cansancio en ~1,5 h (o ~1 h manejando).
- **Efectos de cansancio** (dibujados por el HUD como pantalla negra): desde 75 %, parpadeos
  lentos cada 20-40 s (0,6 s, hasta 85 % de oscuridad); desde 95 %, **microsueños**: negro
  total 1 a 2,5 s cada 15-30 s.
- HUD: tres barras abajo a la izquierda; naranja desde 75 %, roja desde 95 %.
- **Minimercado** de la estación: mostrador con vendedor (`AShopCounter`, `BP_ShopCounter`,
  `Gameplay/Economy/`). F abre el menú; 1..5 compra y se consume en el acto. Productos en
  `DT_ShopItems` desde `SourceArt/Data/Shop/DT_ShopItems.csv` (`FShopItem`: nombre, precio,
  cambio en cada necesidad). **Precios de prueba**: agua $1.200 (sed -35), gaseosa $2.000,
  sándwich de milanesa $6.500 (hambre -45), alfajor $1.500, café $2.500 (cansancio -12).
- El menú usa las mismas teclas que el tablero (ahora 1..5 y Retroceso); el controlador manda
  la tecla al menú abierto.
- **Dormir** (lo que baja el cansancio de verdad) queda para la 5.4, junto con el reloj.
- La partida guarda las necesidades (`UArgenTruckSaveGame` versión 3).
- `Tools/Scripts/test_save.sh` acepta otra prueba de Play real y respalda la partida.

**Medido (`test_save.sh simulate_needs.py NEEDS`, Play real):** el personaje tiene
DA_DriverNeeds y arranca en 10/20/20; la sed sube 0,56 puntos en 10 s (lo esperado); con 96 %
de cansancio llega un microsueño de 2 s (pantalla negra total); el mostrador tiene los 5
productos. **Validado en editor** (2026-10-15).

## D-030 · Dormir: cucheta (H) u hotel, y límite de café
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión (pedido del usuario tras probar la 5.2):**
- **Ritmo del cansancio:** 100 % en **2 horas reales manejando** (`FatiguePerHour` 3,33 x1,5
  manejando = 5 %/h de juego, con la escala de 10). A pie o detenido, ~3 h.
- **Café:** cansancio -5 (antes -12) y **3 por descanso**: columna `MaxPerRest` en
  `DT_ShopItems.csv` (0 = sin límite; sirve para cualquier producto). El contador se reinicia
  al dormir y se guarda en la partida (versión 4). Al pasarse: "Ya tomaste 3 de Café: lo que
  necesitás es dormir".
- **Dormir exige cansancio >= 80 %** (`SleepMinFatigue`); si no, en amarillo: "Aún podés
  seguir conduciendo, no estás tan cansado" (texto del usuario, pasado a voseo).
- **Cucheta** (tecla **H**, al volante, en cualquier lado, camión detenido; apaga el motor):
  8 h de juego (`SleepHours`); el cansancio baja 50 puntos (`BunkFatigueRecovery`: 80 -> 30,
  100 -> 50). Hambre y sed suben más lento durmiendo (2 y 3 %/h: +16 y +24 en la noche).
- **Hotel de ruta** junto a la estación (`AHotelDesk`, `BP_HotelDesk`, `Gameplay/Needs/`):
  recepción con F; con cansancio >= 80 % (se comprueba **antes** de cobrar) cobra la noche
  ($45.000, **valor de prueba**) y se duerme 8 h: cansancio, hambre y sed a **0** (cama y
  desayuno).
- Mientras duerme: pantalla negra "Durmiendo en la cucheta... N h" (4 s reales,
  `SleepScreenSeconds`), sin control. Al despertar avisa y guarda la partida.
- **Las 8 horas corren para el plazo del trabajo** (`UJobSubsystem::AdvanceTime`: 8 h de juego
  = 2880 s reales con la escala de 10). Un trabajo ya entregado no se ve afectado.

**Medido (`test_save.sh simulate_sleep.py SLEEP`, Play real):** 3,333 %/h; 4 cafés -> se venden
3; cucheta rechaza con 50 % y duerme con 90/40/40 -> 40/56/64, plazo -2885 s, cafés a 0;
hotel con 85/50/50 -> 0/0/0 y cobra $45.000. **Validado en editor** (2026-10-15). El mate
queda para el final de la fase (pedido del usuario).

## D-031 · Reloj del día: amanecer, día, atardecer y noche (Fase 5.4)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- **`ADayNightCycle`** (`World/`), uno por mapa (`setup_day_night.py`, carpeta Lighting): lleva
  el día y la hora y es **el reloj del juego** (`Get()`): las necesidades toman su escala
  (`TimeScale` 10: 1 minuto real = 10 de juego; la del Spec de necesidades queda solo para
  mapas sin reloj), dormir lo adelanta 8 h y la partida guarda día y hora (versión 5). Partida
  nueva: día 1, 08:00.
- **Sol de Argentina:** sale por el este (06:30), a mediodía está al **norte** (+Y del mapa) a
  65° y se pone por el oeste (19:30); de noche sigue por el sur bajo el horizonte (35° a
  medianoche). El cielo (SkyAtmosphere, ya en el mapa) se colorea solo según la altura del sol.
- El sol mantiene su intensidad hasta -1° y se apaga a -8°: el cielo toma de él el color del
  amanecer y del atardecer (la primera versión lo apagaba en el horizonte y no había color).
- **Luna**: luz direccional propia del reloj (segunda luz del cielo), azulada, 0,08 lux (0,15
  desde D-032: la noche era demasiado oscura), opuesta
  al sol; se prende entre +2° y -6° de sol, así el crepúsculo no queda más oscuro que la noche.
- **Exposición** (post-proceso del reloj, en todo el mapa): EV100 mínimo 1, máximo 16. Sin el
  mínimo, la cámara "aclaraba" la noche hasta parecer de día.
- **Niebla**: su brillo baja de noche al 2 % (si no, brilla en la oscuridad).
- HUD: "Día 2 - 19:40 - Atardecer" debajo de la plata. Amanecer y atardecer = una hora antes y
  después de la salida y la puesta.
- Todo ajustable en el actor DayNightCycle del mapa (horas, alturas, intensidades, exposición).
- **Comandos de consola** para probar con el juego andando (consola del juego o campo "Cmd"
  del Output Log): `ArgenTruck.Hora 19:30` (o `19.5`) y `ArgenTruck.Escala 300` (10 = normal).
  Verificados en Simulate (19:30 -> 19,50 h; escala 300).

**Revisado con capturas** (`capture_day_night.py`, Simulate in Editor, 8 horas x este/oeste en
`Saved/Screenshots/DayNight/`): 05:30 y 06:30 nubes rosadas al este; 13:00 cielo azul con
nubes; 18:30 sol bajo al oeste y luz cálida; 19:30 nubes rojizas y cielo apagándose; 20:30 casi
negro; 23:00 noche azulada con luna. `test_save.sh`: el reloj vuelve en el día 3 a las 21:00.
Pendiente: las luces del camión (pospuestas por el usuario) hacen falta para manejar de noche.

## D-032 · Calendario y sol astronómico (Fase 6.1)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- El reloj (`ADayNightCycle`) pasa a ser **calendario**: partida nueva el **1 de enero de 2026**
  (configurable); el día N es esa fecha + N-1 días (años bisiestos incluidos, con `FDateTime`).
  HUD: "Jueves 15 de enero de 2026 - Verano". Estaciones astronómicas del hemisferio sur:
  verano 21/12, otoño 21/3, invierno 21/6, primavera 22/9.
- **Sol real**: ecuaciones de la NOAA (General Solar Position Calculations): ecuación del
  tiempo, declinación, ángulo horario -> altura y azimut, y salida y puesta (-0,833°). Lugar por
  defecto Buenos Aires (-34,6°, -58,4°), huso UTC-3. Reemplaza las horas fijas de salida y
  puesta y las alturas a mano de D-031. Resultado (15 de cada mes): enero 05:55-20:09, junio
  07:58-17:49 (coincide con las tablas de salida y puesta de Buenos Aires).
- Noche más clara (pedido del usuario): luna 0,08 -> 0,15 lux.
- Comando `ArgenTruck.Fecha 15/07`.

## D-033 · Clima: estados, temperatura y datos del SMN (Fase 6.2-6.3)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Fuente de datos:** normales climatológicas 1991-2020 del **Servicio Meteorológico Nacional**
para Buenos Aires Observatorio (OMM 87585), presentadas a la OMM (archivo de NOAA/NCEI, ver
`SourceArt/Data/Climate/README.md`). Región pampeana como región por defecto.
**Dato que corrige una idea previa:** en la región pampeana el invierno es la época **más
seca** (junio 4,9 días con lluvia y 61 mm; enero 7,5 días y 134 mm); las lluvias se concentran
en verano, otoño temprano y primavera. Hay regiones donde llueve más en invierno (cordillera
patagónica), que irán con su propia tabla cuando haya mapa de esas zonas.

**Decisión:**
- `DT_Climate_Pampa` (`FClimateMonth`, desde `DT_Climate_Pampa.csv`): por mes, máxima y mínima
  medias, días con lluvia >= 1 mm, lluvia total, nubosidad (octas), horas de sol, días con
  helada y con granizo (todo del SMN) y `StormShare` (parte de la lluvia que es tormenta:
  **supuesto de diseño**, el archivo no trae días con tormenta).
- **5 estados** (`EWeatherKind`): soleado, nublado, tapado, lluvia, tormenta. Cómo es cada uno
  en `DA_Weather` (`UWeatherSpec`, `FWeatherLook`): nubes del motor (`Cloud_GlobalCoverage`,
  `Cloud_GlobalDensity`, `StormClouds` del material de nubes volumétricas), cuánto sol pasa,
  gris (quita saturación y vuelve gris la niebla: sin eso el cielo cubierto se veía azul),
  compensación de exposición (si no, la cámara aclaraba la tormenta), niebla, efecto en la
  máxima y la mínima, lluvia (0..1), viento y duración.
- **Sorteo por mes** (`AWeatherSystem`, `World/`): probabilidad de lluvia/tormenta/tapado según
  los días con lluvia del mes y `RainyDayWetFraction` (0,35: en un día con lluvia llueve ~8 h;
  supuesto de diseño); nublado vs soleado según las octas. Ejemplo: enero 57 % soleado, 25 %
  nublado, 10 % tapado, 5 % lluvia, 4 % tormenta; junio 35/47/12/5/1. No se larga a llover con
  sol: antes se tapa. Cambia cada 0,5-10 h de juego según el estado, con 40 min de transición.
  **Escalera** (desde 2026-10-15, pedido del usuario: "no puede pasar a tormenta de la nada"):
  el tiempo solo se mueve de a un escalón por cambio, Soleado <-> Nublado <-> Tapado <-> Lluvia
  <-> Tormenta, o se queda. Las probabilidades de subir y bajar salen de las del mes y de la
  duración media de cada estado (visitas = fracción de tiempo / duración; entre vecinos, lo que
  sube = lo que baja), así el promedio de largo plazo sigue siendo el del SMN. Verificado: una
  simulación de 200.000 cambios da exactamente las fracciones del SMN para enero y junio sin
  saltos, y en el juego (`simulate_weather_ladder.py`, reloj x20000) 0 saltos. Partida nueva:
  estado sorteado directo con las probabilidades del mes. `ArgenTruck.ClimaInfo` muestra la
  escalera de cada mes.
- **Temperatura**: máxima y mínima normales del día (interpoladas entre meses), mínima a la
  salida del sol y máxima a las 15 (curva coseno), + variación propia de cada día (desvío 3 °C,
  se parece al día anterior en 0,6) + efecto del tiempo (soleado +1 de máxima; tapado -4 de
  máxima y +1,5 de mínima; tormenta -6/-1). Verificado: 15/1 soleado 19,9 °C a las 6 y 31,3 a
  las 15; 15/7 7,6 y 16,8 (normales SMN: 20,2/30,1 y 7,5/15,5).
- HUD: "19:40 - Atardecer - Nublado - 27 °C". Partida: guarda estado y variación del día
  (versión 6).
- Comandos: `ArgenTruck.Clima Tormenta` (o `... Lluvia suave` con transición) y
  `ArgenTruck.ClimaInfo` (sol y probabilidades por mes al log).
- Lluvia, viento y temperatura quedan expuestos (`GetRainIntensity`, `GetWindKmh`,
  `GetTemperature`) para la física y el desgaste del camión más adelante.

**Revisado con capturas** (`capture_weather.py`): soleado (pocas nubes, cielo azul), nublado
(nubes grandes), tapado (gris parejo), lluvia y tormenta (gris oscuro). **Validado en
editor** (2026-10-15).

## D-034 · Lluvia, relámpagos, truenos y viento (Fase 6.4)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Decisión:**
- **Lluvia visible** sin partículas ni arte nuevo: un **telón** (cilindro de 10 m de diámetro y
  14 m de alto, `RainCurtain` de `AWeatherSystem`) que sigue a la cámara del jugador, con el
  material `M_Rain` (nodo HLSL, `setup_weather.py`): dos capas de trazos que caen a 7,5-11 m/s
  (lluvia real ~9 m/s), 35-60 cm de trazo, inclinados por el viento. Cantidad, largo y opacidad
  según la intensidad: el tapado es llovizna (pocas gotas finas), la tormenta un aguacero. Lo
  tapan las cosas más cercanas (cabina, semi). Brillo según la luz del día, compensado por el
  oscurecimiento del clima (si no, en la tormenta no se veían) y más fuerte con un relámpago.
- **Relámpagos** (`LightningLight`, luz direccional blanco-azulada sin sombras): 1 a 3 pulsos
  de 0,06-0,18 s; brillo según la distancia (1 km = 30 lux, 3 veces el sol). Frecuencia por
  estado (`LightningPerMinute`, al azar con distribución exponencial): tormenta 5/min a
  0,5-8 km; lluvia 0,5/min a 4-14 km; tapado 1/min a 16-30 km = **refucilos** sin trueno.
- **Truenos y lluvia sintetizados** (`UWeatherSoundComponent`, provisorio como el motor): el
  trueno llega con la demora real del sonido (343 m/s: a 3 km, ~9 s) y es más fuerte y seco
  cuanto más cerca; la lluvia es ruido filtrado según la intensidad y se oye apagada dentro de
  la cabina. Para reemplazar por grabaciones.
- **Viento con ráfagas**: el medio del estado (tormenta 45 km/h) + ráfagas por ruido suave
  (`GustFactor`, tormenta hasta +80 % = ~80 km/h); dirección al azar en cada cambio, las
  tormentas desde el sudoeste (pampero). `GetWindVelocity()` listo para empujar el camión.
  HUD: "Viento 45 km/h" cuando pasa de 30.
- Comando `ArgenTruck.Rayo 2` (relámpago a 2 km).

**Revisado con capturas con Play real** (`test_save.sh capture_rain.py RAINCAP`; en Simulate no
hay cámara de jugador y el telón no se ve): tapado = llovizna, lluvia, tormenta = aguacero
inclinado; tormenta de noche con relámpago. Un error encontrado así: el parámetro del material
se llamaba distinto en el script y en el C++ y la intensidad no cambiaba nada. El **sonido no
se puede verificar sin oírlo**.

**Ajustes tras probarlo (2026-10-15, pedidos del usuario):**
- **La lluvia se cortaba en un círculo** (un solo telón de 5 m: borde donde tocaba el piso y
  nada más allá). Ahora son **tres telones** (5, 15 y 40 m de radio; los lejanos más tenues) y
  las gotas se desvanecen en 1,5 m al tocar el piso (`DepthFade`). Cada telón pasa su altura
  (`CurtainHeight`) para mantener la velocidad real de las gotas.
- **Gotas en la pantalla** (a pie o con la cámara exterior; no en la cabina): post-proceso
  `M_ScreenRainDrops` (después del tonemapper): grilla de gotas que aparecen, se quedan y se
  secan; cada una es una lente (refracta la imagen) con brillo al centro y borde un poco más
  oscuro; pocas con llovizna, bastantes con tormenta, siempre chicas. La pantalla se moja en
  ~2 s y se seca en ~8 s; bajo techo (traza hacia arriba) no se moja. Consola:
  `ArgenTruck.GotasPantalla 0/1`.
- **Vidrios mojados en la cabina**: `M_ProtoGlass` dibuja gotas (posición local del vidrio,
  viajan con el camión) según el parámetro `Rain` de `MPC_Weather`, que pone el clima.
- **Truenos sin saturar**: volumen 0,55, de cerca como mucho 0,7 y limitador suave al final.
- **Sonido de lluvia**: en el tapado solo gotas sueltas sobre el piso; el "shhh" aparece con
  lluvia de verdad. En la cabina: lluvia apagada + golpeteo metálico en la chapa (dos modos de
  resonancia, ~50 ms), de ~4 a ~200 golpes por segundo según la intensidad.
- **Lluvia y tormenta más luminosas de día** (sol 0,35 / 0,25; exposición -0,2 / -0,5).
- **Relámpagos con envolvente**: cada pulso sube y se apaga de a poco (exponencial); el
  refucilo del tapado se ilumina en ~0,2 s y se apaga en ~1,5 s, tenue, a veces con un segundo
  resplandor.

**Errores encontrados con las capturas** (para no repetirlos):
1. Un material que **no compila** se reemplaza por el material por defecto **sin avisar en
   pantalla** (se veía un marco de piedra): revisar `Failed to compile Material` en el log.
2. El nodo SceneTexture recibe coordenadas **del visor** y las convierte solo; convertirlas
   antes las corre y tiñe la imagen.
3. `delete_all_material_expressions` deja nodos viejos: los materiales generados por script se
   borran y se crean de cero. Una máscara de canal (ComponentMask) quedó con R, G y B activos
   aunque se pidió solo B: para separar canales, mejor un nodo HLSL chico.
- **Gotas que se deslizan** (pedido del usuario, con un video de referencia): el efecto de
  pantalla pasó a ser "lluvia sobre vidrio": gotas que bajan a los tirones (avance + frenadas)
  con un leve zigzag, dejando un **rastro de gotitas** que se borra; cada una vive 2-4 s y, al
  terminar, la siguiente nace **en otro lugar al azar** (el sorteo usa el número de ciclo), o
  no nace. Más gotitas quietas, también en lugares nuevos en cada ciclo. Cantidad según la
  lluvia. Verificado con dos capturas seguidas (posiciones distintas, rastros visibles); el
  movimiento se juzga jugando.
- **Forma de las gotas** (pedido del usuario: se veían muy redondas, con borde negro y efecto
  "ojo de pez"): las que se deslizan tienen forma de **lágrima** (media esfera abajo, cola que
  se afina hacia arriba); las quietas, **contorno irregular** (el radio varía con el ángulo).
  Zigzag al doble, con dos ondas mezcladas. Refracción a la mitad y más fuerte al centro que en
  el borde (sin "ojo de pez"); casi sin borde oscuro; menos brillo propio (más transparentes).
- **Sonido de gotas sueltas y golpeteo en la chapa: sacados** (al usuario le sonaban mal
  sintetizados). Queda el "shhh" continuo (con llovizna al ~45 %) y, en la cabina, apagado. Los
  sonidos de lluvia, truenos y viento se van a reemplazar por **grabaciones con licencia
  comercial** que busca el usuario (fuentes y palabras de búsqueda en la conversación del
  2026-10-15: Sonniss GDC Bundle, Freesound con filtro CC0, Pixabay, Fab; NO la biblioteca
  gratuita de la BBC, que no permite uso comercial).

## D-035 · Luces y limpiaparabrisas (reutilizables por cualquier vehículo)
**Fecha:** 2026-10-15 · **Estado:** vigente (se adelantó del "final" de la Fase 2, pedido del usuario)

**Decisión:**
- **Datos**: `UVehicleLightsSpec` (Data Asset `DA_Lights_*`): lista de luces (`FVehicleLampDef`:
  función, hueso, posición y orientación en el espacio de la malla, tamaño del vidrio, color,
  brillo y luz proyectada opcional —foco o puntual, candelas, alcance, conos, inclinación,
  perfil IES—) y escobillas (`FVehicleWiperDef`: eje, largo, reposo y barrido). Un vehículo
  nuevo solo necesita su Data Asset (`setup_vehicle_lights.py` tiene los de las mulas).
- **`UVehicleLightsComponent`** (`Vehicles/Lights/`): crea vidrios (cubo con `M_VehicleLamp`:
  color oscuro apagado, emisivo al prender) y luces (focos con perfil IES del motor:
  `NarrowComplex` las bajas, `Narrow1000` las altas, `90Degree` marcha atrás). Las luces van
  pegadas a su hueso (las de la cabina se mecen con ella).
- **Teclas**: **L** apagadas -> posición -> bajas -> altas; **K** altas mientras se aprieta y
  "señas de luces" con un toque (mínimo 0,3 s); **B** balizas; **P** limpiaparabrisas apagado
  -> intermitente (cada 5 s) -> lento (1,6 s) -> rápido (0,95 s); **´ / +** guiño izquierdo /
  derecho. ´ y + cambian de nombre según el teclado (y la ´ es tecla muerta): el
  PlayerController las reconoce por el carácter (`InputKey`), con nombres de respaldo;
  `ArgenTruck.MostrarTeclas 1` muestra el nombre de cada tecla.
- **Lógica real**: guiños a 87 por minuto (reglamento 60-120) y **auto-cancelación** al
  enderezar el volante después de girar más de 90°; balizas sobre los guiños; **freno siempre**
  (aunque las luces estén apagadas; la calavera queda tenue con las de posición); marcha atrás
  con la R; altas = bajas + altas (como en un camión).
- **Semi**: tiene el mismo componente; enganchado recibe la corriente y copia el estado del
  camión en cada cuadro (guiños en sincronía); suelto, apagado.
- **Limpiaparabrisas**: escobillas que barren el parabrisas (curva suave, terminan el barrido
  al apagar) y, al pasar, publican `WipeTime` en `MPC_Weather`: el vidrio borra sus gotas del
  parabrisas (no de las ventanillas) y se vuelven a formar en 4 s (llovizna) a 1,2 s (tormenta).
- **Mulas**: camión 25 luces (bajas, altas, posición, guiños adelante/costado/atrás, 5 de gálibo
  en el techo, laterales, calaveras, marcha atrás) + 2 escobillas; semi 22 (calaveras, guiños,
  marcha atrás, gálibo blancas adelante y rojas atrás, 6 laterales por lado —la última roja—).
- **Escala de luz**: el mundo usa un sol de 10 lux (no físico); con faros de intensidad real,
  de día iluminaban el piso más que el sol. Se compensa con la luz del día (`DaylightLightFactor`
  0,03 para la luz proyectada, `DaylightLensFactor` 0,4 para los vidrios); al atardecer y de
  noche, pleno. Pasar el mundo a escala física (sol ~100.000 lux) queda como mejora futura.

**Revisado con capturas** (`test_save.sh capture_lights.py LIGHTCAP`, Play real): de noche, frente
con bajas y altas (haz con forma IES, gálibo ámbar), cola del semi frenando con guiño (al
principio los focos pegados al vidrio pintaban toda la chapa: ahora son focos que miran hacia
afuera), costado con laterales; de día con lluvia, escobilla barriendo y gotas en el parabrisas.
Sin probar por script: las teclas ´ y + (se reconocen al apretarlas).

**Ajuste tras probarlo** (2026-10-15, pedido del usuario: "desde la cabina se super ilumina el
vidrio"; "difuminar mucho más los bordes"):
- Las luces de los vehículos **no iluminan lo translúcido** (`SetAffectTranslucentLighting(false)`):
  Unreal ilumina vidrios y lluvia con una grilla gruesa y, con el faro a centímetros del
  parabrisas, el vidrio se veía lechoso desde la cabina.
- Faros **sin perfil IES** (dibujaba anillos en el piso), núcleo chico y cono exterior ancho
  (bajas 4°/55°, altas 2°/32°): bordes muy difuminados. Intensidades para la exposición
  nocturna del juego: bajas 3.000 cd, altas 10.000 cd (con 10.000/40.000 el piso de adelante
  quedaba blanco quemado). Casi sin dispersión en la niebla (0,05). De día, la luz proyectada
  queda al 0,8 %. Fuentes con tamaño (sombras de borde suave).
- Revisado con capturas desde la cabina: tapado de día con bajas (sin velo) y noche con altas
  (ruta iluminada con degradé suave).


## D-036 · Carta de porte en la tabla del chofer (TAB)

**Contexto**: pendiente de la Fase 4 ("documentación: carta de porte, solo con fuentes
argentinas verificadas"). El usuario pidió verla con TAB, en una hoja agarrada a una tabla:
sin viaje, la tabla sola; con trabajo, la carta; al cobrar, desaparece.

**Qué dice la ley** (investigado el 2026-10-15):
- **Código Civil y Comercial**, arts. 1296 a 1300: el cargador debe indicar el contenido de la
  carga, identificar los bultos, el destino y el destinatario (1296). La **carta de porte** es
  el documento firmado por el cargador con esos datos y lo convenido; emitirla prueba que el
  transportista recibió la carga (1298). Puede pedirse un segundo ejemplar (1299); sin carta de
  porte, vale una "guía" como recibo (1300). El cargador responde por datos falsos (1297).
- **Ley 24.653** (transporte automotor de cargas): el transporte entre jurisdicciones requiere
  carta de porte o contrato de ejecución continuada.
- **Decreto 1035/2002**, art. 4 (texto actualizado por el Decreto 1109/2024): lo único exigible
  para circular es RTO, licencia, documento de transporte (carta de porte o guía), cédula,
  seguro, documentación de mercancías peligrosas y permisos especiales.
- **Granos**: aparte, con la **Carta de Porte Electrónica** de ARCA (RG Conjunta 5017/2021 y
  modificatorias), con número CTG. No se usa todavía (no hay cargas de granos).
- Conclusión: para **carga general** (yerba, cemento, alimentos) la ley dice QUÉ datos lleva,
  pero **no hay un formulario oficial**: el diseño de la hoja es propio.

Fuentes: argentina.gob.ar (Decreto 1035/2002 actualizado, RG 5235), arca.gob.ar (Carta de porte
electrónica de granos), conceptosjuridicos.com/ar y codigocivilonline.com.ar (arts. 1296 y
1298 del CCyC).

**Decisión**:
- La hoja tiene: número de talonario (`0001-00000017`), "ORIGINAL", fecha, hora y lugar de
  emisión; remitente y destinatario (razón social, CUIT, domicilio); transportista, chofer
  (DNI), dominios del tractor y del semi (formato Mercosur); mercadería (bultos, embalaje,
  descripción, peso); lugares de carga y entrega; flete, plazo como hora del reloj y descuento
  por demora; firmas.
- Se va **firmando con el juego**: el remitente al emitirla (con el sello de su empresa), el
  transportista al enganchar el semi (recibió la carga) y el destinatario al entregar, con
  sello rojo "RECIBIDO CONFORME", fecha, hora y dársena. La dársena que da Seguridad aparece
  anotada en birome. Al cobrar, la carta queda en el destino y la tabla vuelve a estar vacía.
- **Datos fuera del código**: remitente, destinatario, bultos y dominio del semi son columnas
  nuevas de `DT_Contracts.csv`; el transportista (el jugador) está en `UWaybillSettings`
  (Configuración del proyecto > Juego > Carta de porte, guardado en `DefaultGame.ini`).
- **Todo ficticio**: empresas inventadas, CUIT con dígito verificador inválido, DNI y dominios
  inventados; la hoja lo aclara al pie.
- Lo variable (número, emisión, plazo, recepción) va en `FWaybill` dentro del trabajo y se
  guarda con la partida (**versión 7**, también el último número usado). Partidas viejas con
  trabajo: se emite una carta al cargar.
- Dibujada con Canvas (como el resto del HUD provisional) en `ArgenTruckHUD_Clipboard.cpp`;
  escala con el alto de la pantalla. TAB es tecla fija (como H y los menús); Retroceso también
  la cierra.

**Revisado con capturas** (`test_save.sh capture_waybill.py WAYBILL`, Play real, 5/5): tabla
vacía, carta emitida, en viaje con dársena, entregada con sello y, después de cobrar, tabla
vacía otra vez.

## D-037 · Tabla animada con zoom, datos del chofer y zoom de cámara con la rueda

**Contexto**: pedido del usuario tras ver la carta de porte (2026-10-15): que la tabla entre
animada desde la izquierda y se vaya con TAB, poder acercar la carta para leerla, tener los
datos del jugador en algún lugar (ficticios por ahora) y, sin la tabla, un zoom chico de la
cámara con la rueda, a pie y en el camión.

**Decisión**:
- **Animación**: el HUD lleva `ClipboardSlide` (0 guardada .. 1 afuera): entra en 0,45 s con
  curva que frena al llegar (ease out cúbica) y vuelve a la izquierda en 0,3 s. El fondo se
  oscurece con ella.
- **Zoom de la hoja**: con la tabla afuera la rueda acerca en 4 pasos hasta x1,8 (suavizado) y
  la mirada queda bloqueada (`SetIgnoreLookInput`): el mouse elige qué parte de la tabla se ve
  (paneo de -1 a 1 por eje, limitado a lo que sobra de pantalla). Al guardarla vuelve a x1.
- **Datos del chofer**: cinta de papel pegada abajo de la tabla, "escrita con fibrón" (nombre,
  DNI, empresa, CUIT, patente del tractor), visible siempre. Hoy salen de `UWaybillSettings`
  (ficticios). **Pendiente**: tomarlos del perfil del jugador cuando exista "Nueva partida".
- **Zoom de cámara**: `UZoomCameraModifier`, un modificador de cámara del `PlayerCameraManager`
  que achica el FOV de la cámara activa (sea cual sea): 4 pasos hasta x1,5 (90° -> 67°),
  suavizado. Así sirve igual a pie, en la cabina y afuera sin tocar cada cámara. Con la tabla
  afuera, la rueda es solo para la hoja.
- Valores en el PlayerController (`WorldMaxZoom`, `ClipboardMaxZoom`, `ZoomSteps`,
  `ClipboardPanSpeed`), editables en `BP_ArgenTruckPlayerController`. Rueda y TAB son teclas
  fijas (provisorio, como H y los menús).

**Revisado con capturas** (`capture_waybill.py`, 8/8): hoja acercada legible, tabla a mitad de
la entrada, cinta con datos y FOV 90° -> 67,4° con la rueda a fondo. Sin probar por script: el
paneo con el mouse (necesita mover el mouse de verdad).

## D-038 · Linterna del chofer (E) y limpieza 1.1b

**Contexto**: pedido del usuario (2026-10-15): con la E prender una linterna, de día o de
noche, que alumbre hacia donde se mira. En la misma tanda, la limpieza pendiente 1.1b.

**Decisión (linterna)**:
- `USpotLightComponent` "Flashlight" en `AArgenTruckCharacter`, pegado a la cámara de los ojos
  (un poco a la derecha y abajo, como en la mano): sigue la mirada sin código extra.
- Valores de una linterna LED común: 800 cd, 6.000 K, haz de 6°/26°, alcance 25 m, con sombras,
  sin iluminar lo translúcido (como los faros, D-035). Editables en `BP_DriverCharacter`.
- De día se baja a `FlashlightDaylightFactor` (5 %; 40 cd al mediodía) con la misma luz del día
  que los faros: el sol del mundo es de 10 lux (no físico) y a pleno la linterna lavaría el piso.
  Se puede prender siempre; de día se nota en la sombra o adentro.
- E solo a pie (`IA_Flashlight` en `IMC_OnFoot`): en el camión la E es el motor. Al subir al
  camión la linterna se apaga sola. No se guarda en la partida.

**Decisión (1.1b)**: `cleanup_touch.py` saca `BPI_TouchInterface` de `BP_DriverCharacter` con
`UVehicleSetupLibrary::RemoveBlueprintInterface` (Python no puede quitar interfaces), comprueba
con el Asset Registry que nadie más use `Input/Touch/*` ni `IA_Jump` y los borra. Cierra la
consecuencia pendiente de D-007.

**Revisado con capturas** (`test_save.sh capture_flashlight.py FLASHCAP`, 4/4): de noche apagada
y prendida (círculo de luz con borde suave en el piso y el camión), de día prendida (40 cd) y
apagada al subir al camión. `verify_project.py`: VERIFY_OK.

## D-039 · Fase 7: Argentina a escala 1:1, rutas primero, generada desde datos abiertos
**Fecha:** 2026-10-15 · **Estado:** vigente (plan aprobado; etapa 0)

**Contexto**: el usuario quiere Argentina a escala 1:1 en kilómetros (viajes que duran lo que
duran) y que el mundo se genere solo la primera vez desde datos, para retocarlo después en el
editor, como Microsoft Flight Simulator. Empezar por las rutas; ciudades en gris por ahora.
Decisiones del usuario: piloto **RN 8 Pilar → Pergamino** (~150 km); **franja de terreno
detallado de ~2 km a cada lado + horizonte de baja resolución**; la **escala de tiempo** (todo
1:1 o reloj acelerado) se decide después de manejar el piloto.

**Cómo lo hace Flight Simulator**: imagen satelital de Bing + datos de OpenStreetMap (rutas,
huellas de edificios) + IA de Blackshark.ai que reconstruyó ~1.500 millones de edificios.
Todo generado por algoritmo (con errores de datos visibles en el juego). Google Maps, Street
View y sus 3D Tiles **no se pueden usar**: sus términos prohíben extraer, guardar offline y usar
los datos fuera de su visor.

**Fuentes elegidas** (licencias a releer completas antes de distribuir):
- **OpenStreetMap** (extracto Argentina de Geofabrik): trazado, `highway` (clase), `lanes`,
  `oneway`, `surface`, `bridge`, `ref` (RN/RP), `maxspeed`. Licencia ODbL: uso comercial con
  atribución visible ("© colaboradores de OpenStreetMap"); el juego es "obra producida".
- **Datos de Vialidad Nacional en datos.gob.ar** (Observatorio Nacional de Transporte): rutas
  nacionales y **postes kilométricos** (2019); también hay TMDA (tránsito), peajes, pavimentos y
  cruces ferroviarios para fases futuras. Licencia "Otra (Abierta)": texto **pendiente de
  confirmar**; por ahora solo para validar largos y ubicar mojones. Vialidad Nacional fue
  disuelta (2025-2026): OSM es la fuente principal.
- **Relieve**: Copernicus DEM GLO-30 (libre, con aviso de copyright de DLR/Airbus y la UE/ESA);
  alternativa IGN MDE-Ar v2.1 (30 m; términos a confirmar).
- **Futuro**: ESA WorldCover 10 m (CC BY 4.0) para campos y monte; huellas de edificios de OSM y
  Microsoft (ODbL) para edificios generados.

**Arquitectura**: datos crudos (no versionados, se bajan por script) → `Tools/GeoPipeline/`
(Python en WSL con `uv`) → **formato propio** en `SourceArt/Geo/<región>/` (grafo de rutas,
ciudades, mojones, alturas) → importador de editor → `Maps/Regions/L_Region_<nombre>` con
World Partition (D-008) y Large World Coordinates. Cada fuente entra por su importador (regla 7:
independiente del proveedor). Proyección conforme (Lambert) con error de escala medido y
reportado; el km que ve el jugador sale del mojón real. Cada tramo generado puede marcarse
"bloqueado" para que regenerar no pise los retoques a mano. El grafo sirve después para
tráfico, GPS, contratos entre ciudades, peajes y balanzas.

**Demarcación argentina** (Manual de Señalamiento Horizontal de la DNV, Res. 2501/2012, ed. AAC;
Anexo L de la Ley 24.449, Dto. 779/95, puntos 26-27):
- Blanco: separa tránsito del mismo sentido (líneas de carril), bordes derechos, marcas
  transversales. Excepción: en rutas de dos carriles, la **línea central discontinua donde se
  puede pasar es blanca**.
- Amarillo: separa sentidos opuestos donde **no** se puede pasar (doble línea continua amarilla,
  o doble línea mixta: discontinua blanca + continua amarilla del lado que no puede pasar);
  **borde izquierdo amarillo en autovías** (blanco en autopistas). Puentes, túneles y cruces
  ferroviarios: doble continua amarilla.
- Trazos discontinuos rurales: módulo 12 m, **3 m pintado / 9 m vacío** (rutas ya marcadas:
  4,5/12); carriles de aceleración: 1 m / 1 m. Anchos: 0,10 a 0,20 m según la calzada (borde
  0,20 m y eje 0,15 m en las multicarril). En hormigón, contraste negro de 5 cm.

**Etapas**: 0 rama y decisiones · 1 pipeline de rutas (OSM → grafo, largo vs. mojones < 1 %) ·
2 terreno de la franja · 3 generador de rutas en Unreal · 4 manejable de punta a punta (acá se
decide la escala de tiempo) · 5 ciudades grises, mojones y carteles · 6 gameplay sobre el mapa
real · 7 informe para escalar al país (~40.000 km de rutas nacionales).

Fuentes: TechCrunch (Blackshark.ai y MSFS, 2020); políticas de Map Tiles API de Google; OSMF
(Licence and Legal FAQ, Attribution Guideline); wiki OSM ES:Argentina/Rutas nacionales;
datos.gob.ar (transporte-rutas-nacionales, transporte-postes-kilometricos); licencia COPDEM-30;
ESA WorldCover; Manual de Señalamiento Horizontal DNV (aacarreteras.org.ar).

## D-040 · Pipeline de rutas: proyección local por región y validación con mojones
**Fecha:** 2026-10-15 · **Estado:** vigente (etapa 7.1)

**Proyección**: medido con `pyproj`, ninguna proyección única sirve para todo el país a 1:1: la
mejor cónica conforme de Lambert (paralelos -27° / -50,5°) tiene hasta **2,2 %** de error de
escala, y **1,7 %** en la RN 8 (unos 3 km en 170 km). Una **Transversal de Mercator local**
centrada en cada región da **0,002 %** (medido: largo proyectado vs. geodésico de todo el grafo).
Decisión: cada región usa su proyección local, con el (0, 0) en su mojón de inicio, y guarda la
latitud y longitud de origen, así se puede volver a proyectar. Unir regiones en un solo mundo
continuo queda como problema de la etapa 7 (informe de escala país).

**Fuentes en la práctica**:
- OSM, foto fija de Geofabrik (`argentina-261014.osm.pbf`, 433 MB, verificada con MD5).
- Mojones: servicio WFS del Observatorio Nacional de Transporte (`poste_1km_2018`, 27.143
  mojones de todas las rutas nacionales; campos `cod_ruta`, `progresiva` = km, `distancia` =
  km medido por Vialidad). Su servidor no manda la cadena de certificados completa: se baja con
  el `curl.exe` de Windows (que la completa) en vez de desactivar la verificación.

**Hallazgos del piloto** (RN 8, km 54 a 224; `SourceArt/Geo/RN8/report.md`):
- En OSM la RN 8 es **autopista** casi entera (dos calzadas, 2-3 carriles por mano, velocidad
  máxima cargada) y la relación de la ruta está completa en el corredor.
- Los mojones (2018) siguen el **trazado viejo**: la autopista tiene **variantes** (Areco, km
  106-116; km 141-147; y desde el km 171 hasta Pergamino, 51 km por un trazado nuevo hasta 3,6 km
  al sur). Por eso la validación compara solo donde el trazado coincide (mojón a menos de 80 m) e
  informa las variantes aparte, con su largo nuevo y viejo.
- Resultado: donde coincide (≈100 km), el largo del juego difiere **+0,10 %** (ida) y **+0,18 %**
  (vuelta) del medido por Vialidad. Objetivo < 1 %: cumplido. Recorrido total: 168,5 km.
- OSM no trae `lanes` en ~70 % de los tramos menores (se usa el valor de la clase, marcado
  `default`); la RN 8 sí lo trae en la mayoría.

**Corredor**: el recorrido se busca en una franja ancha (6 km por lado de los mojones) y el
corredor final son 2 km a cada lado del recorrido REAL (no de los mojones, que en las variantes
quedan lejos). La búsqueda prefiere la relación de la ruta y, donde le faltaran tramos, sigue
por la calle más importante (costos por clase en `PATH_COST`).

Formato de salida documentado en `Tools/GeoPipeline/README.md`. `roads.json` va por Git LFS.

## D-041 · Mapa de la Argentina (M) y primer mapa real jugable (RN 8, plano)
**Fecha:** 2026-10-15 · **Estado:** vigente

**Pedido del usuario**: un mapa con la M que muestre toda la Argentina, con zoom hasta cierto
punto y "dónde estoy"; que el juego cargue el mapa nuevo (el de pruebas queda guardado).

**Mapa de la Argentina (M)**:
- Datos: `Tools/GeoPipeline/build_country_map.py` → `SourceArt/Geo/Argentina/country.json`
  → `setup_country_map.py` → `DA_CountryMap` (`UCountryMapData`), referenciado desde
  `DefaultGame.ini` (`UGeoSettings`). 24 jurisdicciones y 144 rutas nacionales de OSM, 578
  ciudades y pueblos (OSM, pueblos de 2.000 habitantes o más), tierra rellena (triángulos).
- **Contorno con las Islas Malvinas, Georgias del Sur y Sandwich del Sur** como parte de la
  Argentina: Natural Earth 1:10M versión "punto de vista argentino" (dominio público), según la
  Ley 26.651 (mapa bicontinental). El sector antártico no se dibuja (queda fuera del mapa de
  rutas). Los límites provinciales de OSM se recortan con la costa (en OSM entran al mar).
- Dibujo con Canvas (`ArgenTruckHUD_Map.cpp`), proyección simple (longitud × cos 38°, latitud).
  Rueda: zoom ×1,6 por paso hasta ×40, acercándose hacia el jugador; mouse: corre el mapa (la
  mirada se bloquea, como con la tabla). Rótulos según el zoom; la ruta de la región en naranja;
  marcador con la dirección de la mirada; cartel "Estás en: RN 8, km 112 - Buenos Aires - a 3 km
  de San Antonio de Areco" (el km solo si hay un mojón a menos de 1,5 km: en las variantes nuevas
  de la autopista no hay mojones de 2018). Escala en km y atribución.
- `AGeoReference` (uno por mapa de región): proyección + mojones; convierte la posición del
  juego a latitud/longitud con la inversa de la Transversal de Mercator (Snyder). Verificado: el
  origen del mapa da la latitud/longitud del mojón de inicio con 0,000 m de error.

**Mapa real jugable** (`Maps/Regions/L_Region_RN8`, ahora el mapa por defecto del juego y del
editor; `L_Proto_Depot` queda para pruebas):
- `setup_region.py`: piso plano (losas de 20 km), **rutas reales como cintas planas** del ancho
  de su clase (carriles × ancho + banquinas, perfiles provisorios en el script), en celdas de 2 km
  con colisión (`UGeoImportLibrary::BuildRoadMeshes`, módulo ArgenTruckEditor): 1.167 km de rutas
  en 229 mallas (4,8 MB). Materiales provisorios por HLSL: asfalto con parches, tierra, campo con
  lotes de cultivos y surcos (para sentir la velocidad). Cielo, reloj y clima como en el de
  pruebas. Camión en el carril de ida del km 55, jugador al lado.
- **Nivel clásico**, no World Partition todavía: con todo plano y liviano, cargar todo junto
  alcanza; World Partition entra con el relieve (etapa 2), que es cuando conviene cargar por
  zonas. (Ajusta D-008.)
- Sin relieve ni demarcación ni puentes elevados (los cruces quedan a nivel, separados por
  centímetros según la clase): eso es la etapa 2 y 3. Es una versión para probar a escala 1:1.
- Triángulos: en los números de Unreal la cara de adelante tiene producto vectorial con Z
  negativa (al revés, la ruta no se veía desde arriba y el camión la atravesaba).
- **Guardado por mapa**: `Partida.sav` sigue siendo la del mapa de pruebas; cada región tiene la
  suya (`Partida_L_Region_RN8.sav`).

**Revisado con capturas** (`capture_region.py`, Play real, 3/3): camión a 79 km/h por la
autopista sin caerse; a 140 km del origen anda igual (83 km/h: la física aguanta lejos); mapa M
entero y con zoom (RN 8 en naranja con Pilar, San Antonio de Areco, Capitán Sarmiento,
Arrecifes y Pergamino en su lugar).

## D-042 · Reacomodar el camión (ENTER) y demarcación argentina en todas las rutas
**Fecha:** 2026-10-15 · **Estado:** vigente

**Reacomodar (ENTER)**: el usuario volcó el camión y quedó así. `ATruckVehicle::ResetUpright`
lo pone derecho sobre el piso donde está (rayo hacia abajo, +60 cm), con el rumbo que tenía (en
planta, aunque esté volcado), quieto; si lleva el semi, lo alinea detrás con el perno rey sobre
la quinta rueda. A pie, ENTER reacomoda el camión más cercano (hasta 40 m). Hallazgos:
- Hay que teletransportar con `ETeleportType::TeleportPhysics`; con `ResetPhysics` el vehículo de
  Chaos vuelve a donde estaba.
- NO usar `ResetVehicle()` de Chaos: rehace la física del vehículo (`OnDestroyPhysicsState` +
  `OnCreatePhysicsState`) = la trampa de D-024 (suspensión duplicada, ruedas frenadas).
- Por ahora es gratis y se puede usar andando (provisorio; más adelante puede costar o pedir grúa).
- **Cámara** (ajuste tras la prueba del usuario: "la cámara quedó volcada"): las cámaras del
  camión siguen la rotación de control, y al subir se le copiaba la rotación COMPLETA del camión
  (con la inclinación si estaba volcado, por ejemplo al cargar la partida así). Ahora al subir se
  copia solo el rumbo, ENTER también endereza la cámara y la cabina deja de bambolearse.
  Verificado subiendo con el camión volcado y apretando ENTER: cámara inclinada 0,0°.

**Demarcación** (`UGeoImportLibrary::BuildRoadMeshes`, reglas de D-039 / Manual DNV): la
pintura es geometría (tiras de 10 a 20 cm, 1,5 cm sobre la calzada), no textura: así sigue cada
curva y sirve para cualquier ruta generada.
- Mano única (autopista, autovía, ramas): borde derecho blanco continuo; borde izquierdo blanco
  (autopista) o **amarillo (autovía, "trunk")**; líneas de carril blancas discontinuas 3 m / 9 m.
  Banquina izquierda chica (25 %) y derecha grande (75 %).
- Doble mano: bordes blancos continuos; eje **blanco discontinuo** donde se puede pasar y **doble
  amarilla continua** donde no: curvas de radio menor a 450 m y puentes, 100 m antes y después.
  (Las zonas de no adelantar reales dependen de la visibilidad; el radio es una aproximación.)
- Sin pintura a 15 m de los cruces (nodos con 3 tramos o más) y en caminos de tierra.
- Parámetros por clase en `setup_region.py` (`PROFILES`) y comunes en `MARKING`
  (`FRoadMarkingStyle`). Resultado en la RN 8: 1.499 km de líneas en 1.167 km de rutas.

**Fecha de los datos del mapa M**: se muestra al pie ("Rutas y ciudades al 14/10/2026"): es la
foto de OpenStreetMap usada (`OSM_DATE`); el contorno es Natural Earth 5.1.1.

**Revisado con capturas** (`capture_region.py`, 4/4): manejo a 77 km/h; camión tumbado de
costado (arriba = 0,00) → reacomodado (arriba = 1,00) a 2 m de donde estaba, y vuelve a andar;
líneas de carril y bordes en la autopista vistas desde la cabina.

## D-043 · Relieve, terraplenes, puentes y distribuidores a distinto nivel
**Fecha:** 2026-10-15 · **Estado:** vigente (etapa 7.2 y parte de la 7.3)

**Relieve** (`Tools/GeoPipeline/build_terrain.py`, después de `build_roads.py`):
- Copernicus DEM GLO-30 (6 pedazos de 1° x 1°, bajados una vez desde el bucket público de AWS;
  atribución obligatoria de DLR/Airbus/UE/ESA en `region.json` y `terrain.json`).
- Es un modelo de SUPERFICIE (árboles y techos incluidos): apertura morfológica de 200 m +
  gaussiana de 80 m. En la pampa queda el terreno real: de -6 m (delta del Paraná) a 81 m; se
  reconocen los valles del Areco y del Arrecifes (`preview_terrain.png`).
- Grilla cada 40 m en `terrain.u16` (enteros de 16 bits en cm, 14 MB, Git LFS) + `terrain.json`.

**Rutas con altura**: cada tramo se densifica (un punto cada 20 m) con `zg` (campo) y `z`
(calzada = campo + terraplén de su clase: autopista 0,8 m ... rural 0,25 m; en los cruces empalma
el de la ruta más alta en 40 m). Los taludes 1:3 bajan del borde de la calzada al campo.

**Puentes** (OSM `bridge` + `layer`):
- **Viaducto** si el puente cruza en planta otra ruta de capa más baja (51 tramos en el
  corredor): tablero a 6,5 m por capa; desde sus puntas las rampas bajan con **5 %** de pendiente
  propagándose por el grafo (también por las ramas de los distribuidores: "orejas" a distinto
  nivel). Calzada más alta: 7,3 m sobre el campo.
- **Sobre agua u otra cosa** (101 tramos): tablero recto entre sus puntas (cruza el bajo del
  arroyo), al menos 0,6 m sobre el campo.
- Geometría (`UGeoImportLibrary::BuildRoadMeshes`, `FRoadStructureStyle`): tablero de 1,2 m con
  costados y panza de hormigón, barandas de 0,9 x 0,4 m (con colisión), pilares de 1,2 m cada
  30 m donde la panza queda a más de 2 m del campo (163 en el corredor). La pintura de borde se
  corre hacia adentro de las barandas.
- Las alturas son ESTIMADAS (OSM no las trae): el trazado es exacto, la altura no.

**Terreno en Unreal** (`UGeoImportLibrary::BuildTerrainMeshes`): 460 celdas de 2 km con un
punto cada 40 m alrededor de las rutas + 136 de "horizonte" de 10 km (cada 400 m) hundidas 2 m
debajo, todas con colisión. Reemplaza el piso plano. 52 MB entre terreno y rutas.

**Rendimiento**: con cientos de mallas grandes aparecieron dos avisos: "Nanite page marking queue
overflow" (sombras virtuales) y "RAY TRACING GEOMETRY ... EXCEEDS 20 % OF THE BUDGET". Se activa
**Nanite** en todas las mallas generadas y se las saca del trazado de rayos
(`visible_in_ray_tracing = False`). Los avisos desaparecieron.

**Revisado con capturas** (`capture_region.py`, 5/5): manejo por la autopista con relieve y
rampas (72 km/h, apoyado a 6 cm), vuelco + reacomodar, a 139 km del origen, viaducto visto desde
el campo (tablero a 7,3 m con pilares y rampas), cámara derecha, mapa M.

## D-044 · Nunca bajo tierra: superficie al cargar, al reacomodar y ante caídas
**Fecha:** 2026-10-15 · **Estado:** vigente

**Problema** (prueba del usuario: "estoy respawneando volando, como en caída"): la partida de
`L_Region_RN8` se grabó en la versión plana (camión a 0 m); con el relieve (D-043) el terreno
ahí está a ~40 m: al cargar, el camión quedaba 40 m bajo tierra y caía sin fin (−159 m en el log).
Va a volver a pasar cada vez que se regenere un mapa con otra altura.

**Decisión** (`Core/WorldGround.h`):
- `FindGround`: piso justo debajo (de +8 m a −50 m: así debajo de un puente se queda debajo); si
  no hay, desde 2 km arriba hacia abajo. `IsUnderground`: el piso cercano o el de arriba queda
  más alto que el punto.
- **Al cargar la partida**: camión, semi y jugador a pie que queden bajo tierra suben a la
  superficie (+60 cm el camión, +1 m el jugador), con aviso en el log.
- **ENTER** (reacomodar) usa `FindGround`: también rescata un camión que cayó del mundo.
- **Red de seguridad**: si el pawn del jugador cae a más de 25 m/s por más de 2 s, se lo pone
  sobre la superficie (al volante: reacomodar; a pie: sobre el piso) y avisa "Te caíste del mapa".

**Verificado** con la partida real del usuario (`check_underground_load.py`): camión de −159 m a
40,4 m, quieto, a 11 cm del piso. (La partida se respaldó y se dejó como estaba: se arregla sola
al cargarla.)

## D-045 · Ciudades y pueblos de la región: calles conectadas, manzanas y edificios en gris
**Fecha:** 2026-10-15 · **Estado:** vigente

**Pedido**: "cada ciudad de Argentina, todo conectado; las calles en otro color". Alcance real:
**cada ciudad y pueblo de la región** (el país entero necesita más regiones, etapa 7); el proceso
es el mismo para cualquier región.

**Pueblos**: `build_roads.py` toma los `place=city/town/village` a menos de 8 km del recorrido (26
en la RN 8: Pergamino, Pilar, Villa Rosa, Arrecifes, San Antonio de Areco, Capitán Sarmiento...)
y agrega sus calles (`residential`, `living_street`) en un círculo de 4 km (ciudad), 2,5 km
(pueblo) o 1,2 km (villa). Parámetros en `regions/<región>.json` → `towns`.

**Todo conectado** (verificado en el informe): los pedazos de red sueltos (pueblos cuyo acceso sale
del corredor) se unen agregando el camino real más corto de OSM hasta la red (aunque salga del
corredor; prefiere rutas importantes, hasta 15 km); lo que no tiene camino se descarta. Resultado:
**100 %** de los 3.381 km conectado a la RN 8 (80 pedazos unidos con 369 tramos de OSM; 29
pedacitos sin camino, 10,9 km, descartados).

**Manzanas y edificios** (`build_towns.py` → `towns_geom.json`, Git LFS):
- Manzanas = caras que encierran las calles (polygonize) menos el ancho de cada calle (perfiles en
  `Tools/GeoPipeline/road_profiles.json`, compartido con `setup_region.py`). Vereda con cordón de
  15 cm; edificios 2,5 m adentro. Los círculos de pueblos vecinos se pisan: cada manzana una vez.
- Edificios de OSM donde cubren la manzana (Pergamino: ~40.000, casi todos con pisos → 3 m por
  piso + 1 m). Donde no: **casas generadas** a la argentina (lotes de 8-12 m de frente y 15-20 m
  de fondo sobre la línea municipal, 1 piso 70 %, 2 pisos 25 %, 3-4 pisos 5 % solo en ciudades;
  semilla fija por pueblo = siempre iguales).
- RN 8: 6.382 manzanas, 41.287 edificios de OSM, 143.793 casas generadas.

**En Unreal**: calles con su propio material (`M_Region_Street`, gris más claro, sin pintura;
`FRoadClassProfile.bStreet`); manzanas y edificios de OSM como mallas por celda de 2 km
(`BuildTownMeshes`, Nanite, con colisión); casas generadas como **instancias de una caja**
(`SpawnHouseInstances`: una sola malla repetida, un actor por celda) para que 144.000 casas no
pesen. Todo gris (vereda, paredes, techos) por ahora. Contenido generado: ~120 MB.

**Revisado con capturas** (`capture_region.py`, 7/7): calles de Pergamino (calle San Nicolás) y de
San Antonio de Areco (Ruiz de Arellano) con piso, veredas y edificios; resto igual que D-043/D-044.
Sin avisos de rendimiento en el log.

**Pendiente**: carteles de entrada y de calles, plazas y espacios verdes, vías del tren, agua;
más adelante, fachadas y techos con textura (assets).

## D-046 · Entradas a los pueblos, cámara libre (Alt) y colisión exacta en mallas Nanite
**Fecha:** 2026-10-16 · **Estado:** vigente

**Pueblos con entrada** (prueba del usuario: "Areco parece una ciudad sobre la ruta"): el círculo de
cada pueblo llegaba a la autopista y se llenaban de casas las caras entre la autopista y caminos
rurales. Ahora (`build_towns.py`): manzanas y casas solo en **zona urbana** (a menos de 80 m de una
calle de pueblo), **franja sin casas de 150 m** a cada lado de autopistas y autovías, y casas
generadas solo en manzanas de hasta 2 ha. Los pueblos quedan separados y se entra por su acceso
real de OSM (en Areco, el trébol y los accesos). Lo que de verdad está sobre la ruta vieja se
mantiene. RN 8: 5.810 manzanas, 39.345 edificios de OSM, 103.028 casas generadas
(`preview_town_*.png`).

**Cámara libre** (Alt izquierdo, para recorrer y probar el mapa): una cámara suelta que atraviesa
todo; teclado numérico 8/2 sube/baja, 5/0 adelante/atrás, 4/6 izquierda/derecha (Bloq Num
activado); mouse para mirar; rueda para la velocidad (400 km/h al empezar, de 30 a 6.000). El
pawn deja de recibir teclas mientras se vuela. **9**: trae el camión (y el semi) al piso debajo
de la cámara, mirando hacia donde mira, sube al jugador y sale. HUD con velocidad y km de ruta.
Valores en el PlayerController (`FreeCamera*`). Herramienta de prueba: más adelante se puede
limitar a modo desarrollo.

**Colisión exacta con Nanite**: el camión se volcaba al subir un viaducto en el km 55. La malla
visible estaba bien, pero la colisión "compleja" de una malla Nanite se arma con su malla de
**respaldo (fallback)**, que por defecto se simplifica: en la rampa quedó una joroba de 1,7 m.
`WriteMesh` ahora pide respaldo con el 100 % de los triángulos (`FallbackTarget =
PercentTriangles`, `FallbackPercentTriangles = 1`). Verificado con rayos a lo ancho de la rampa:
de 26,05 m en la joroba a 24,25-24,36 (plano), y el camión la pasa a 107 km/h.

**Prueba de manejo por tiempo**: `capture_region.py` medía cuadros; según la máquina el juego va a
60 o 240 cuadros por segundo (6 s o 25 s de juego). Ahora mide 25 s de juego.

**Revisado con capturas** (`capture_region.py`, 9/9): manejo 107 km/h por el viaducto, vuelco y
reacomodar, a 139 km del origen, viaducto, calles de Pergamino y Areco, cámara libre volando sobre
Areco, traer el camión (a 0,5 m del punto, apoyado, al volante), cámara derecha, mapa M.

## D-047 · Mojones cada 1 km y segunda región: RN 188 Junín - Lincoln
**Fecha:** 2026-10-16 · **Estado:** vigente

**Mojones** (pedido: "cada ruta con su contador de km, cada 1 km exacto, al costadito"; referencia:
foto de un mojón de Vialidad, placa blanca con banda negra "RN 16" y el km grande "201"):
- `build_roads.py` (`game_kmposts`) los calcula sobre el recorrido de ida, **cada 1.000 m exactos**
  desde el mojón oficial de inicio, en la banquina derecha (sentido de km creciente) a 1,5 m del
  borde de la calzada. `kmposts.json` ahora son estos (con rumbo); los oficiales de 2018 quedan en
  `kmposts_official.json` (siguen el trazado viejo en las variantes: solo anclan el primero).
- `AKmPost` (`World/KmPost.h`): poste y placa de 45 x 55 cm (banda negra de 17 cm con la ruta en
  blanco, km en negro), legible de los dos lados, sin colisión. Medidas editables en el actor.
  Los pone `setup_region.py` apoyados en el piso (rayo hacia abajo) y mirando a los que vienen.
  El mapa M y la cámara libre usan los mismos mojones para "km de ruta".

**Región RN 188** (`regions/rn188_junin_lincoln.json`, `setup_region_rn188.py`): km 150 a 230 de la
RN 188 (relación de OSM 1770473), con Junín (ciudad, círculo de 5 km) y Lincoln (3 km), más
Agustín Roca, Bayauca, Saforcada y el Balneario Laguna de Gómez. Largo vs. mojones donde el
trazado coincide: −0,17 %. 2.606 manzanas, 179 edificios de OSM, 60.231 casas generadas, 78
mojones (km 150 a 227). **Mapa por defecto**: `L_Region_RN188`, con el camión en Junín (calle
Bartolomé Mitre, centro). "Junín, Buenos Aires" = la ciudad bonaerense (no CABA).
- Cada región trae en su JSON `game.start`: `{"km": 55}` (carril de ida en ese mojón) o
  `{"town": "Junín"}` (calle principal más cercana al centro, carril derecho).
- `setup_region.py` arma la región de `REGION_CFG_NAME` (por defecto la RN 8); para otra, un
  script de dos líneas que la fija y lo ejecuta (`setup_region_rn188.py`).

**Generación 7 veces más rápida y liviana**: sin campo de distancia en las mallas generadas
(`DistanceFieldResolutionScale = 0`): pesaba 2-3 MB por malla (más de 1 GB por región) y tardaba
segundos cada una. La RN 188 pasó de 26 min a 3 min 45 s. (La luz exterior casi no lo usa.)

**Mapa M, colores**: rojo = todas las rutas nacionales (referencia, OSM); naranja = la ruta de la
región donde se está. No indica qué está construido en el juego (posible mejora).

**Revisado con capturas** (`capture_junin.py`, 3/3): 78 mojones sin saltos, camión apoyado en
Junín, arranque por la calle, mojón "RN 188 / 158" visto de cerca, mapa M "Estás en: RN 188,
km 158 - Buenos Aires - a 3 km de Junín".

## D-048 · Los materiales de las regiones no se pisan al regenerar
**Fecha:** 2026-10-16 · **Estado:** vigente

Las mallas generadas solo apuntan a materiales (`World/Materials/M_Region_*`): cambiar un material
cambia todas las rutas, calles, veredas y edificios de todas las regiones al instante, sin
regenerar. Antes `setup_region.py` borraba y rehacía esos materiales en cada regeneración (se
habría perdido una textura de asfalto puesta a mano). Ahora, si el material ya existe, se usa
como está; para volver a los provisorios: `REBUILD_MATERIALS = True` en un script que ejecute
`setup_region.py`. Preparado para usar las texturas de MetaRoad (pendiente de que estén en el
proyecto: se agregaron a la biblioteca de Fab pero todavía no se bajaron a `Content/`).

## D-049 · Asfalto, veredas y hormigón del pack "MetaRoad: CitySample"
**Fecha:** 2026-10-16 · **Estado:** vigente (revisado con capturas, pendiente de probar)

El usuario agregó el pack de Fab **MetaRoad: CitySample** (`Content/UnrealDrive_CitySample`,
3,8 GB, contenido de terceros con licencia de Fab). Son materiales comunes del motor y no
dependen del plugin de MetaRoad. `Tools/EditorPython/setup_region_materials.py --gui` crea
instancias propias sobre los materiales del pack:

| Instancia propia | Base del pack | Reemplaza a |
|---|---|---|
| `MI_Region_Asphalt` (rutas) | `MI_Asphalt_Raw` (asfalto 8K con grietas, parches y huellas) | `M_Region_Asphalt` |
| `MI_Region_Street` (calles) | `M_Asphalt_Master_Inst` | `M_Region_Street` |
| `MI_Region_Sidewalk` (veredas) | `M_Sidewalk_Master_Inst_2` (baldosas con piedritas) | `M_Region_Sidewalk` |
| `MI_Region_Concrete` (puentes) | `MI_FreewayConcrete_Side` | `M_Region_Concrete` |
| `MI_Region_PaintWhite` / `PaintYellow` | `M_Region_LinePaint` (propio) | `M_Region_Paint*` |

Después cambia esos materiales en las mallas de rutas y pueblos ya generadas: 605 mallas en
unos 6 minutos, sin regenerar. El terreno no se toca.

- **Las líneas siguen siendo las nuestras**, porque respetan la demarcación argentina (D-042):
  - ruta de dos carriles: amarilla al medio y blancas a los costados;
  - autopista: blancas cortadas entre carriles, blanca a la derecha y amarilla a la izquierda.

  Las líneas del pack no sirven: su `M_Mark` es un calco (*deferred decal*), que pinta sobre
  lo que tiene debajo y no se puede usar en nuestras mallas. Lo que se toma del pack es el
  aspecto: `M_Region_LinePaint` es color de pintura vial (parámetro `PaintColor`), gastada con
  la textura del asfalto del pack y con su relieve, así la línea sigue el granito.
- **Las texturas del pack son virtuales**: en un material propio, el muestreador tiene que ser
  `Virtual Color` / `Virtual Normal`. Si no, el material no compila y Unreal usa el gris por
  defecto (le pasó a la primera versión de las líneas).
- **No se pudo "consolidar"**: `consolidate_assets` exige la misma clase, y un `Material` y una
  `MaterialInstanceConstant` son clases distintas. Por eso se cambia ranura por ranura en cada
  malla (`StaticMesh.set_material`). Los `M_Region_*` quedan por si se quiere volver atrás
  (`REBUILD_MATERIALS`, D-048).
- `setup_region.py` usa `MI_Region_X` si existe; si no, `M_Region_X`. Así, regenerar una región
  ya sale con el pack.
- El script se puede volver a correr: reusa las instancias. Para rehacer `M_Region_LinePaint`
  hay que borrarlo antes.

**Revisado con capturas** (`capture_junin.py`, 3/3, sin errores de compilación de materiales):
- RN 188 con textura de asfalto, doble amarilla al medio y blancas a los costados;
- calle de Junín con asfalto urbano y línea blanca cortada.

Pendiente posible: barandas (`Modular_Rail_Guard_4m`) y barreras de hormigón del pack en los
puentes.

## D-050 · El campo: línea amarilla al medio, alambrados, suelo de lotes, cultivos, yuyos y grupos de plantas
**Fecha:** 2026-10-16 · **Estado:** vigente (revisado con capturas, pendiente de probar)

**Línea del medio en rutas de doble mano: AMARILLA.** El usuario vio la RN 188 "como autopista":
el eje era blanco cortado, igual a la línea entre carriles de una autopista. Ahora:
- en las rutas de doble mano, el eje es amarillo cortado donde se puede pasar y doble amarillo
  continuo donde no;
- en las calzadas de mano única, el blanco cortado sigue separando carriles del mismo sentido.

El amarillo separa sentidos opuestos según una guía vial argentina (Municipalidad de Bariloche,
"Señales viales"). Queda por confirmar con el Manual de Señalamiento Horizontal de la DNV.

Ruta o autopista lo decide OSM (sin cambios): un tramo de mano única dibujado como dos calzadas es
autovía o autopista; uno de doble mano es ruta común. La RN 188 en Junín - Lincoln es de doble
mano, salvo 6,2 km que OSM marca como `motorway`.

**Pipeline: `build_fields.py`** (después de `build_towns.py`; 20 s en la RN 188, 1 min en la RN 8).
Calcula por bloques de 2.048 píxeles con margen: WSL tiene 5 GB y el raster entero de la RN 8
(139 millones de píxeles) la agotó y cerró VS Code.
- `fences.json`, los alambrados:
  - van a `fence_offset_m` del eje, según la clase (`road_profiles.json`): 30 m en `trunk`, 20 m
    en `secondary`, 10 m en caminos de tierra y nada en calles de pueblo. Son valores a ojo de
    fotos, NO la medida legal de la zona de camino;
  - se cortan donde entra otro camino (su zona de camino abre la "tranquera") y no entran a los
    pueblos (manzanas + 50 m);
  - largo: 1.132 km en la RN 188 y 1.737 km en la RN 8.
- `fieldzones.png` (cada 10 m): 0 banquina cortada (hasta 12 m del asfalto), 1 yuyos (resto de
  la zona de camino), 2 orilla, 3 lote, 4 pueblo. El valor de cada píxel es el código × 60.
- `fieldmask.png` (cada 20 m, gris sin comprimir): metros por fuera del alambrado, y 0 en los
  pueblos. Es la máscara del suelo.

**Modelos: `Tools/Blender/make_field_props.py`** → `SourceArt/Field/*.fbx`.
- Tramos de 4 m de una hilera: maíz (2,3 m, con panoja amarilla y choclo), girasol, soja, trigo
  (3 hileras por tramo) y colza.
- Alambrado como la foto del usuario: paño de 12 m con poste, 5 varillas y 5 hilos de púa, y
  un poste suelto.
- Color en los vértices. Las hojas llevan sus dos caras en la geometría: con el material "Two
  Sided" o "Two Sided Foliage" de Unreal + Nanite salían GRISES (verificado: con el material común
  sale el color).

**Unreal: `Tools/EditorPython/field_tools.py`** (lo llama `setup_region.py`; para rehacer solo el
campo: `setup_field_dressing.py`).
- Importa los modelos (Nanite, sin colisión) y los reimporta si el FBX es más nuevo.
- `DA_FieldDressing` (`UFieldDressingSpec`) guarda todos los valores; si ya existe, no se pisa.
- `DA_FieldZones` (`UFieldZoneMap`) guarda las zonas comprimidas por corridas: 650 KB en la RN 188.
- `M_Region_Farmland` + `MI_Region_Farmland_<id>`, el suelo:
  - base del Grass Material Pack (pasto cortado en la zona de camino);
  - lotes de 400 m con el cultivo sorteado: tierra de Landscape Pro con surcos cerca y el color
    del cultivo de lejos. Potrero = pasto 2; rastrojo = pasto 4; barbecho = tierra arada.
- Lodo de los caminos de tierra: `MI_Region_Dirt` sobre `IM_GrassMat_Inst4` (barro con pasto). El
  `MIC_Riverbank_Pond` del pack de agua quedaba casi blanco en nuestras mallas.
- Alambrados: `UGeoImportLibrary::SpawnFenceInstances` los apoya en el suelo con un rayo, en paños
  iguales de casi 12 m (94.334 en la RN 188), con un actor de instancias por celda de 2 km.

**Campo vivo: `AFieldDressing`** (C++, `World/`) genera las plantas MIENTRAS SE JUEGA, en baldosas
alrededor de la cámara (como el pasto de un Landscape). Así no se guardan millones de plantas para
miles de km. Las capas:
- cultivos, hasta 220 m, baldosas de 50 m;
- yuyos y pasto largo del Landscape Pro, en la zona de camino, las orillas y algo en los
  potreros: hasta 160 m;
- grupos de 10 a 15 árboles y arbustos, 4 por km² donde pueden ir: hasta 2,5 km.

El sorteo es fijo, así que pasar dos veces por el mismo lugar muestra las mismas plantas. El
cultivo de cada lote sale del mismo hash en C++ (`World/FieldLots.h`) y en el HLSL del material:
si no coinciden, el suelo dice "girasol" y crece maíz.

La altura de las plantas se mide con 36 rayos por baldosa (cada 10 m) y se interpola: no se tira
un rayo por planta.

**Hallazgos:**
- Los PNG de códigos (no colores) se leen sin pasar de sRGB a lineal (`FImage.GammaSpace =
  Linear`). Con la conversión, el 180 de "lote" llegaba como 116 y se leía "orilla": cero
  cultivos y yuyos por todo el campo.
- En un nodo Custom, un parámetro vectorial entra por su salida "RGBA" si el código lee `.w` (la
  salida "" es RGB y el material no compila: "vector swizzle 'w' is out of bounds").
- Abrir el mapa con muchas texturas 4K nuevas agotaba el archivo de paginación (Unreal convierte
  todas a la vez): `Editor.AsyncTextureCompilationMaxConcurrency=2` en `DefaultEngine.ini`.
- Un editor que se cuelga al cerrar después de guardar deja 2,6 GB ocupados y hace caer a los
  siguientes por falta de memoria: revisar `tasklist` antes de abrir otro.

**Revisado con capturas** (`capture_field.py`, 2/2: unas 47.000 plantas alrededor, 0 baldosas
pendientes, 80 a 87 cuadros por segundo):
- banquina con pasto cortado, yuyos y el alambrado frente a un girasolar;
- adentro de un maizal;
- la RN 188 con la amarilla al medio;
- un camino de tierra con lodo entre maizales alambrados;
- desde 120 m, los lotes de colores.

**Pendiente:**
- cultivos según la estación (hoy todo crecido todo el año);
- vacas en los potreros;
- tranqueras;
- molinos y casas de campo;
- agua;
- confirmar el color del eje con el manual de la DNV.

## D-051 · Plan de la provincia de Buenos Aires (Fase 7.0)
**Fecha:** 2026-10-16 · **Estado:** aprobado por el usuario (2026-10-16: "un solo mapa, que no le
cargue todo"); 7.0.0 hecha y 7.0.1 empezada (ver "Implementación" abajo)

El usuario pidió la provincia de Buenos Aires completa antes del gameplay, por zonas, con el
campo, el relieve, las ciudades y además el agua (ríos, lagos, lagunas y puentes, con el pack
de agua).

**Problema de escala.** Lo de hoy es un mapa por región, todo cargado.
- La RN 8 tiene 2.400 km² con detalle y ocupa 136 MB; la RN 188, 1.170 km² y 57 MB.
- La provincia (~307.000 km²) es más de 100 veces la RN 8.
- El editor ya usa 4,4 GB con la RN 188 sola, y la PC tiene 16 GB con un archivo de paginación
  chico.
- WSL tiene 5 GB: el raster de 10 m de la RN 8 la agotó.

**Decisiones propuestas** (detalle en ROADMAP, Fase 7.0):
1. **Un solo mapa con World Partition** (`L_BuenosAires`), con carga por celdas y HLOD. Lo
   generado ya va en celdas de 2 km.
2. **Proyección única** para la provincia, con el error medido en los bordes, y prueba de la
   física de Chaos a 400-500 km del origen.
3. **Pipeline y armado por bloques** de unos 50 km, con margen. Una zona nueva no rehace las demás.
4. **Agua desde OSM** (`natural=water`, `waterway`, `natural=coastline`): el suelo se hunde, hay
   mallas de agua con los materiales del pack, y los puentes quedan sobre agua.
5. **Medir antes de escalar**: un bloque de prueba de 100 x 100 km (disco, memoria, cuadros por
   segundo y tiempo). Con eso se decide la resolución de las celdas y si entran todos los caminos
   rurales.
6. **Zonas 7.0.1 a 7.0.9**: Noroeste agrícola, Paraná, Oeste, Salado, Costa, Sudeste serrano,
   Sudoeste, Gran Buenos Aires y cierre. Cada una se valida antes de la siguiente.
7. Gasolineras, hoteles, empresas y trabajos pasan a la **Fase 8**, sobre la provincia ya hecha.
   Sin marcas reales.

**Riesgos:**
- Peso en disco y en Git LFS: hay que decidir si lo generado se versiona o se regenera.
- Calidad de OSM en zonas rurales.
- El Gran Buenos Aires (cantidad de edificios).
- La física lejos del origen.
- La memoria de la PC.

### D-051 · Implementación de la 7.0.0 (y comienzo de la 7.0.1)
Hecho el 2026-10-16, mientras el usuario no estaba ("hacelo vos"). Revisado por script; falta
la prueba del usuario.

**Marco común** (`Tools/GeoPipeline/frames/buenos_aires.json`):
- Transversal de Mercator con (0, 0) en lat −37, lon −60. La región que lo pide (`"frame"` en su
  JSON) usa esa proyección y ese origen. Junín queda en (−87 km, +267 km).
- Error de la proyección medido: +0,015 % en la RN 188 y +0,006 % en la RN 8.
- Largos contra los mojones: RN 188 −0,16 %, RN 8 +0,10 %, RN 188 norte +0,08 %, RN 7 +0,75 %.

**Todo con dueño** (`SourceArt/Geo/_BuenosAires/`):
- `cells.json`: cada celda de terreno de 2 km (detalle) o 10 km (horizonte, en grilla global) la
  arma una sola región. Lo calcula `build_terrain.py`.
- `owners.json`: cada camino de OSM y cada pueblo, una sola región. Lo calcula `build_roads.py`:
  la RN 188 norte no repite Pergamino (que es de la RN 8); la RN 7 no repite Junín.
- `build_fields.py` marca "afuera" (zona 5) lo que no es de la región: dos generadores del campo
  no siembran lo mismo. Las zonas van ahora × 50 en el PNG.

**Agua** (`build_water.py` + `UGeoImportLibrary::BuildWaterMeshes`):
- de OSM: lagunas, lagos y represas (áreas, incluidas las multipolígono) y ríos, arroyos y
  canales (cintas de 30, 10, 4 y 2 m si OSM no da el ancho);
- la altura del agua sale del relieve, que sobre el agua es plano;
- solo en las celdas propias, con los materiales `MI_Region_Lake` / `MI_Region_River` (pack
  WaterMaterials) y sin colisión;
- ejemplo: la laguna de Gómez, 3.200 ha.

Falta: el mar y el Río de la Plata (`natural=coastline`, para la 7.0.5) y hundir el suelo bajo los
ríos.

**Un solo mapa**: `Maps/Provinces/L_BuenosAires`, con World Partition.
- Cada región va en su carpeta `Regions/<id>`. `setup_region.py` con `"frame"` crea el mapa con
  `new_level(..., True)`.
- Al rearmar una región, primero carga los actores de su rectángulo
  (`WorldPartitionBlueprintLibrary.get_intersecting_actor_descs` + `load_actors`). Si no, el editor
  no los "ve" y quedarían duplicados.
- No se cargan por celdas: el cielo, el reloj y el clima, el `GeoReference` (uno por mapa, con
  los mojones de todas las rutas: `FGeoKmPost.Route`, `FindNearestRouteKm`), el camión y el
  jugador (los pone solo la `start_region`, la RN 188, en Junín) y los generadores del campo.
- Todo lo demás (terreno, rutas, pueblos, casas, alambrados, agua, mojones) se carga por celdas.

**Precisión lejos del origen** (a 300 km, un float pierde centímetros):
- `M_Region_Farmland` trabaja relativo a un origen por región (`OriginCm`), restado con
  precisión de mundo grande (LWC) antes de los nodos HLSL. El origen es múltiplo de 36,4 km
  (múltiplo común de los lotes de 400 m y de los surcos de 20, 35, 52 y 70 cm), así que la cuenta
  da igual que en C++.
- Las texturas del suelo y la pintura usan la UV de la malla (relativa a su celda).
- El pasto de las banquinas pasa a `MI_Region_Grass` (Grass Material Pack 3).

**Grilla de carga** (`UGeoImportLibrary::ConfigureWorldPartitionStreaming`, por reflexión porque
Python no llega):
- celdas de 4 km cargadas a menos de 8 km; el valor de fábrica de Unreal era un radio de 256 m y
  dejaba UNA celda alrededor del jugador;
- el horizonte (`SM_Horizon_*`) siempre cargado;
- `setup_province_streaming.py` lo aplica a un mapa ya armado.

**Prueba** (`capture_province.py`, 5/5, con los cuatro corredores):
- en Junín, 80 celdas cargadas a menos de 15 km y el camión apoyado y andando;
- salto a la RN 8 km 100 (unos 180 km): el suelo aparece en 0,4 s y las celdas de Junín se
  descargan;
- el mapa M dice "Estás en: RN 8, km 100";
- en el mapa hay mojones de la RN 7, la RN 8 y la RN 188.

**Mapa por defecto**: `L_BuenosAires`. Los viejos `L_Region_RN8` y `L_Region_RN188` quedaron con
referencias rotas (sus mallas se regeneraron para el mapa nuevo): se borran cuando el usuario lo
apruebe.

**7.0.1 empezada**: RN 188 San Nicolás - Junín (km 1 a 150) y RN 7 Luján - Junín (km 60 a 262)
armadas en el mismo mapa. El mapa suma ahora 613 celdas de terreno de la RN 7, 593 mojones y unos
510.000 paños de alambrado entre las cuatro regiones. Faltan RN 7 Junín - límite (262-385), RN 188 Lincoln - límite (230-399) y RN 8
Pergamino - límite (224-286).

## D-052 · Agua de verdad, el camión donde quedó y cierre de la 7.0.1
**Fecha:** 2026-10-16 · **Estado:** vigente (revisado por script, pendiente de probar)

El usuario probó `L_BuenosAires` y pidió tres cosas:
- que el camión quede donde lo dejó (no "reiniciado" en Junín);
- que bajo el agua no se vea el campo, porque son ríos o agua profunda;
- que el agua "no se mueva tanto".

**Agua:**
- Los materiales del pack WaterMaterials animan olas con la posición del mundo. A cientos de km
  del centro de la provincia (float) temblaban, y además eran transparentes.
- `M_Region_Water` (propio, `field_tools.water_master`): opaco, casi espejado (rugosidad 0,06),
  con dos capas de ondas de `T_Water_Normal_Large` del pack que se deslizan despacio (2-3 cm/s),
  en coordenadas de la malla. `MI_Region_Lake` es verdosa y `MI_Region_River`, marrón de llanura.
- `build_water.py` hunde el suelo 3 m bajo cada laguna (y 40 m afuera de la orilla, un punto del
  relieve) en `terrain.u16`. Guarda el relieve original en `terrain_dry.u16`, así que correrlo dos
  veces no hunde dos veces; `build_terrain.py` borra esa copia al rehacer el relieve. Los ríos van
  25 cm sobre el suelo.
- `build_fields.py` lee `water.json`: en el agua no hay plantas (zona 0) y el alambrado se corta.

**Orden del pipeline**: `build_roads` → `build_terrain` → `build_towns` → **`build_water`** →
`build_fields`.

**El camión donde quedó:**
- `setup_region.py` ya no vuelve a poner el camión en el arranque si ya está en el mapa de la
  provincia. La posición la trae la partida (`Partida_L_BuenosAires.sav`).
- Las pruebas ya NO borran la partida al terminar: se respalda antes (`Saved/SaveBackup/`) y se
  restaura después.

**Mapas viejos borrados**: `L_Region_RN8` y `L_Region_RN188` (sin referencias en el Asset
Registry). Queda `L_Proto_Depot` para pruebas.

**Cierre de la 7.0.1 (Noroeste)**: tres corredores nuevos en el mismo mapa:
- RN 7 Junín - límite (km 262 a 385);
- RN 188 Lincoln - límite con La Pampa (230 a 399);
- RN 8 Pergamino - límite con Santa Fe (221 a 286).

Con eso, el noroeste completo son siete regiones: RN 8, RN 8 norte, RN 188 (tres tramos), RN 7 y
RN 7 oeste.

**Estado al 2026-10-19**:
- Las 7 regiones están en `L_BuenosAires`.
- Dos armados se quedaron sin memoria a mitad de camino (archivo de paginación chico) y hay que
  rehacerlos:
  - RN 8: sus mallas de pueblos se borraron y no se volvieron a crear;
  - RN 7 Luján - Junín: le falta el agua.
- El resto pasó la prueba `capture_province.py` (5/5): el camión arrancó donde lo había dejado el
  usuario y el agua se ve opaca y quieta.

## D-053 · Armado por etapas, armador desatendido y camino a Steam
**Fecha:** 2026-10-19 · **Estado:** vigente. La primera cola (`701_arreglo`: RN 7 y RN 8 completas)
salió toda bien en unos 20 minutos, cada etapa de 1 a 4 minutos, sin caídas de memoria;
prueba de la provincia 5/5 y `verify_project` OK.

**Problema**: con 16 GB, el editor se quedaba sin memoria armando regiones grandes (RN 8 y RN 7,
dos veces cada una). Y como `setup_region.py` borraba las carpetas de mallas ANTES de armar las
nuevas, cada caída dejaba la región rota a medias. Además, todo dependía de que VS Code y WSL
siguieran abiertos.

**Memoria**: el usuario agrandó el archivo de paginación de Windows a 32 GB (antes era el
automático; ver D-014).

**Armado por etapas** (`setup_region.py`, `STAGE`): `terrain`, `roads`, `towns`, `water`,
`field`, `globals` (cielo y reloj, GeoReference y mojones, camión) o `all`. Cada etapa corre en
su propia sesión del editor:
- carga solo sus actores (por el comienzo del nombre) dentro del rectángulo de la región, más lo
  que necesita (`field` carga el terreno y las rutas para apoyar los alambrados);
- arma sus mallas en una carpeta NUEVA con fecha (`Regions/RN8/Roads_20261019_112629`);
- cambia los actores (en memoria) y guarda el mapa;
- recién después borra las carpetas viejas de esa etapa.

Si se cae en el medio, el mapa del disco queda como estaba.

Los mojones toman la altura de `roads.json` (calzada más cercana − 30 cm), sin rayo, para no
necesitar el terreno cargado.

**Armador desatendido** (`Tools/Scripts/build_queue.ps1`; desde WSL, `build_queue.sh <cola>`):
- corre del lado de Windows, así que sigue aunque se cierren VS Code o WSL;
- una cola JSON (`Tools/BuildQueue/*.json`) dice qué regiones, qué pasos del pipeline (corren
  con `wsl.exe`) y qué etapas de Unreal (`build_stage.py` lee `Saved/BuildQueue/job.json`);
- anota lo hecho (`<cola>.state.json`) y retoma desde ahí;
- reintenta 2 veces y cierra a la fuerza solo los editores que lanzó él (nunca el del usuario);
- no arranca si hay un editor abierto;
- al final corre la prueba de la provincia (con la partida del usuario respaldada y devuelta)
  y deja `<cola>.report.md` y `<cola>.log` en `Saved/BuildQueue/`.

**Git (aplicado el 2026-10-19 con el OK del usuario)**: extrapolando lo medido, el país
serían unos 30 GB y cientos de miles de archivos, y eso no entra en GitHub LFS. Propuesta:
- versionar datos (`SourceArt/Geo`), scripts y lo hecho a mano;
- regenerar el mapa con el armador (el generador es determinista: sorteos fijos);
- sacar del repositorio, a futuro, `Content/ArgenTruck/World/Regions` y los actores de
  `L_BuenosAires`.

**Steam (decisión de rumbo)**: el juego se instala ya armado y **cocinado** (cook: sin datos de
editor, comprimido con Oodle, empaquetado).
- Con World Partition la memoria del juego es casi la misma en cualquier lugar del mapa; se
  pide SSD.
- Se puede dividir en partes de Steam ("depots"/DLC por región, como ETS2).
- Se descartó generar las mallas en la PC del jugador: sin Nanite (que se prepara al cocinar),
  rinde peor a esta escala.
- **Pendiente**: un cocinado de prueba de `L_BuenosAires` para medir el tamaño instalado por km,
  la memoria y los cuadros por segundo. Con eso se decide en serio.

**Tropiezos del armador (resueltos)**:
- PowerShell 5 escribe los JSON con BOM: `build_stage.py` los lee como `utf-8-sig`.
- Una ventana de PowerShell en "modo selección" (un clic adentro) congela lo que escribe en
  pantalla: el armador escribe solo al archivo de log y corre con la ventana oculta.

**Git, aplicado (2026-10-19)**:
- Salen del repositorio, con `git rm --cached` (los archivos siguen en el disco), y quedan en
  `.gitignore`: `Content/ArgenTruck/World/Regions/`, `Content/ArgenTruck/Maps/Provinces/` y los
  `__ExternalActors__`/`__ExternalObjects__` de `L_BuenosAires`. Son 15.336 archivos.
- Para armar el mapa de cero: `Tools/BuildQueue/buenos_aires_noroeste.json`, las 7 regiones
  desde los datos.
- Lo que YA se subió sigue ocupando la cuota de LFS en el historial. Para recuperarlo habría que
  reescribir el historial; no se hace.
- Consecuencia: los retoques hechos a mano sobre el mapa se pierden al regenerar. Van en los
  datos (`SourceArt/Geo`, configuración de regiones) o en los scripts.

**Puesta al día (2026-10-19)**:
- Los scripts que apuntaban a los mapas viejos pasan a `L_BuenosAires`: `capture_field.py`,
  `check_underground_load.py`, `setup_field_dressing.py` (ahora: material + etapa `field`) y el
  encabezado de `setup_region.py`.
- Se borran `capture_junin.py` y `capture_region.py`: probaban mapas que ya no existen; los
  reemplaza `capture_province.py`.
- `capture_field.py` suma los 7 generadores del campo del mapa (miraba solo uno y daba 0 plantas).
  En `L_BuenosAires`: 52.040 plantas alrededor del km 160 de la RN 188 y 54 cuadros/s (contra 80
  a 87 en el mapa de una sola región): a medir en el cocinado de prueba.
- `check_underground_load.py` no se volvió a probar (necesita una partida bajo tierra).

## D-054 · MVP de Buenos Aires: sin caminos de tierra y agua apoyada en el suelo
**Fecha:** 2026-10-19 · **Estado:** hecha y probada por el usuario en el editor (2026-10-19)

**Rumbo del usuario**: lanzar primero solo la provincia de Buenos Aires completa (MVP) y sumar
las otras provincias de a una después. Preocupa el rendimiento del Gran Buenos Aires. Antes de
avanzar, aligerar.

**Sin caminos de tierra rurales** (`skip_unpaved_roads` en `frames/buenos_aires.json`, filtro en
`build_roads.py` DESPUÉS de encontrar el recorrido de la ruta):
- se quedan las rutas asfaltadas, nacionales y provinciales, y las autopistas, con su
  demarcación, y las calles de los pueblos aunque sean de tierra (sin ellas no hay manzanas);
- un camino de tierra que haga falta (p. ej. el de una empresa) se agrega a mano;
- ahorra mallas, alambrados (los de los caminos de tierra) y memoria.

Superficies "de tierra": `UNPAVED` en `build_roads.py`. Un `unclassified` sin superficie en OSM
vale `unpaved` (por `default_surface`), así que también sale.

Por qué después y no al leer OSM: filtrando al leer, la RN 188 se cortaba en Lincoln (un tramo de
su recorrido figura en OSM como de tierra) y quedaba de 40 km en vez de 77. Ahora el filtro deja
siempre los tramos del recorrido principal (`main_path`) y las calles de los pueblos.

**Agua apoyada en el suelo** (el usuario la veía "flotando" cerca del camión). La causa: el suelo
se hundía 3 m también 40 m AFUERA de la orilla, así que esa franja quedaba más baja que el agua y
el borde quedaba en el aire. Ahora:
- el suelo se hunde 3 m en TODOS los puntos de la grilla de adentro de la laguna (con un margen
  de 10 m hacia adentro, las lagunas angostas quedaban sin hundir y el pasto tapaba el agua);
- la laguna va a la altura de su orilla más baja (percentil 2 del relieve SIN hundir,
  `terrain_dry.u16`) menos 5 cm;
- la malla del agua se dibuja 20 m más grande que la laguna (`LAKE_SPILL_M`): el borde queda
  debajo de la orilla y no se ve el canto ni por debajo;
- los ríos van 5 cm sobre el suelo (antes 25 cm);
- solo ríos y canales: arroyos, desagües y zanjas (de 2 a 4 m) casi no se ven y eran la mayoría
  de los tramos.

**Rearmado**: la cola `Tools/BuildQueue/buenos_aires_mvp.json` hace las 7 regiones (pipeline
completo y las 6 etapas) en el orden de siempre. Para retocar solo una parte: `mvp_rutas.json`
(rutas) y `mvp_agua.json` (pipeline de agua y campo; etapas terrain, water y field).

**Resultado** (2026-10-19): las rutas quedan enteras (RN 188 77,2 km, RN 8 167,2, RN 188 norte
146,3, RN 7 200,7, RN 7 oeste 122,6, RN 188 oeste 167,3, RN 8 norte 62,9). `mvp_agua` tardó 156
min (con un editor colgado al cerrarse: el armador ahora lo corta a los 30 s del "Log file
closed" e ignora editores "zombis", ver CLAUDE.md). El usuario lo probó y lo ve bien.

**Contador de FPS en el HUD** (para la etapa de rendimiento que sigue): abajo a la derecha,
"58 FPS   17,2 ms   peor 31 ms", medido cada medio segundo con el reloj real; "peor" es el
cuadro más lento de ese medio segundo (muestra los tirones, p. ej. al cargar celdas). Color:
verde 45 o más, blanco 30-45, amarillo 20-30, rojo menos de 20. `ArgenTruck.FPS 0` lo apaga.
Hoy con las 7 regiones: ~54 cuadros/s (con una sola región daba 80-87); sospechoso: los 7
`AFieldDressing` generando a la vez.

## D-055 · Un solo mapa para el país y 7.0.2 Corredor del Paraná
**Fecha:** 2026-10-20 · **Estado:** decidido; 7.0.2 armada (cola `702_parana`), pendiente de probar

**Un solo mapa que crece**: cuando se sume otra provincia, se arma en el MISMO mapa
(`L_BuenosAires`, el nombre puede quedar) y con el MISMO marco (`frames/buenos_aires.json`). Las
rutas se unen solas en la frontera: son los mismos caminos de OSM en el mismo plano. Sin
transiciones de escena: World Partition carga celdas alrededor del camión.

**El marco de Buenos Aires sirve para todo el país** (decisión del usuario: es un juego, no hace
falta más precisión). Lo que se estiran las distancias con la Transversal de Mercator centrada en
lon −60: Córdoba 0,2 %; Misiones, Jujuy y Ushuaia 0,35 %; Mendoza y oeste de Salta 0,8 %;
cordillera (Neuquén, Bariloche) 1,1 %. Lo descartado: un marco por provincia (en la frontera las
rutas llegan giradas 1-2°, kilómetros de diferencia a lo largo del límite) y un marco nacional
nuevo (había que rearmar todo lo hecho). Pendiente para cuando haga falta: probar física y dibujo
a ~2.000 km del origen (a 300 km ya se probó).

**7.0.2 Corredor del Paraná** (dos regiones, en este orden):
- `rn9_escobar_san_nicolas` (id `RN9`, relación OSM 3429120): RN 9 / Panamericana del km 50
  (Escobar) al 236; el km 237 ya es Santa Fe (Arroyo del Medio) según el contorno de la provincia
  de `country.json`. 185,3 km, error −0,19 % contra los mojones. Del km 12 al 50 queda para el
  Gran Buenos Aires (7.0.8). San Nicolás ya es de la RN 188 norte (no se repite).
- `rn12_zarate_brazo_largo` (id `RN12`, relación 4455835): km 81 (RN 9 en Zárate) a 112; el 113
  ya es Entre Ríos. La RN 9 ya se queda con 22 de sus 30 km (los suma al conectar sus pedazos
  sueltos): esta región aporta el resto, y el terreno, el agua y el campo del Delta. Su informe
  dice "FUERA DE TOLERANCIA" (+1,7 %) por los mojones de Vialidad de esa ruta, mal espaciados (de
  730 a 1.300 m en línea recta entre mojones consecutivos), no por la ruta.

**Pueblos lejos de la ruta** (`"include"` en `towns` de la región): San Pedro y Ramallo están
sobre el Paraná, a 10-12 km de la autopista (el corte normal es 8 km) y son los puertos del
corredor. Entran por nombre, hasta 20 km. Arreglado de paso: el informe y la imagen de control
decían "RN 8" en cualquier región.

**Arreglos del armador en esta corrida**: se cortaba en silencio al empezar un paso del pipeline
(dos veces). Causa: en Windows PowerShell, con `ErrorActionPreference = Stop`, cualquier línea que
el paso escribe en stderr (avisos de Python, un traceback) mata el script. Ahora stderr se junta
dentro de bash y esa función sigue ante errores; el paso fallido queda anotado y se reintenta.
`build_queue.sh` lanza el armador por WMI (`build_queue_launch.ps1`): queda suelto de la terminal.
`build_towns.py` ya no se cae en una región sin pueblos (la RN 12: islas y puentes).

**Cola para armar de cero**: `buenos_aires_noroeste.json` pasa a ser `Tools/BuildQueue/buenos_aires.json`
(las 9 regiones, en el orden en que se armaron). Cada zona nueva se agrega al final.

**Resultado de `702_parana`** (2026-10-20): las dos regiones armadas sin fallas (RN 9: 158.318
casas en 108 mallas; río Paraná de las Palmas como agua, 1.408 ha en la región). Prueba de la
provincia 3/5: los mojones de la RN 9 y la RN 12 están, la carga y descarga por celdas anda; las dos
que fallan son por la partida del usuario (camión a 4,8 m del suelo, en la laguna), igual que antes de
sumar las regiones. Pendiente de probar por el usuario.

## D-056 · Estaciones de servicio de marca (CPF, Maxion, Bhell), armadas en Blender por código
**Fecha:** 2026-10-20 · **Estado:** scripts escritos y revisados sin Blender (planos de control);
pendiente de correr Blender, importar a Unreal y probar

**Qué**: 3 marcas FICTICIAS con 3 modelos cada una, tomados de fotos de referencia del usuario
(`Saved/Previews/screenshots/gas_stations/`). De las marcas reales solo se toman los colores y la
forma general; nombres, logos y textos son propios (regla 7):
- **CPF** (azul, como YPF): V1 techos-nube con borde LED y cielorraso de madera; V2 techo oscuro
  con franja LED y tiras de luz; V3 la clásica de ruta, techo blanco con carteles en las esquinas.
  Logo: rectángulo azul redondeado, "CPF" en blanco y una rayita celeste.
- **Maxion** (magenta, como Axion): V1 techo blanco de bordes redondos; V2 el techo baja curvo al
  piso en las dos puntas; V3 en una sola. Logo: círculo magenta con una X blanca despareja.
- **Bhell** (amarillo y rojo, como Shell): V1 frente amarillo con franja roja; V2 frente que
  brilla; V3 playa larga de ruta (12 surtidores, columnas rojas). Logo: círculo rojo con centro
  amarillo y una B (no la concha).
El minimercado es el mismo "autoservicio" para las tres (foto del usuario), con los colores de
cada una: frente vidriado con la **puerta corrediza abierta** (se entra caminando), fachada blanca
con círculos, nombre ("CPF Mercado", etc.) y adentro piso, cielorraso de listones, heladeras,
góndolas, mesas, baños, pantallas del menú, barra de café y la caja.

**Cómo** (decisiones):
- **Todo por código** (`Tools/Blender/make_gas_stations.py` + `gas_station_kit.py`), como la mula
  y los cultivos: se puede rehacer, cambiar y versionar. Colores y medidas en
  `Tools/Blender/gas_stations.json` (regla 6). Color en los vértices y 4 materiales genéricos
  (`M_GS_Paint`, `M_GS_Metal`, `M_GS_Glass`, `M_GS_Emissive`), como el campo (D-050).
- **Geometría separada de la funcionalidad**: la estación (`SM_GS_<ID>`) no trae los surtidores ni
  la caja; trae **sockets** (`Pump_NN`, `ShopCounter`, `ShopVendor`, `ShopDoor`, `PriceSign`,
  `CarStall_NN`, `TruckStall_NN`) y las piezas van en los Blueprints que ya cobran y venden
  (Fase 5): `SM_GS_<Marca>_Island` y `_Dispenser` en `BP_FuelPump`, `_Counter` en
  `BP_ShopCounter`. Así el surtidor de una estación nueva anda sin código nuevo.
- **Vidrios en malla aparte** (`SM_GS_<ID>_Glass`): son transparentes y Nanite no los admite.
- **Colisión simple a mano** (cajas `UCX_`): paredes, vidrios (con el hueco de la puerta), muebles,
  columnas, islas, patas curvas (una caja por tramo). No colisión compleja (D-046).
- **Medidas de camión**: techos de 5,8 a 6,6 m libres; islas a lo largo de la ruta (X) cada 8 m
  (carriles de 6,5 m entre islas); patas de Maxion sobre la línea de las islas (no tapan carriles);
  cajones de camión de 4,2 x 22 m en un costado, cajones de auto de 2,6 x 5 m de frente al
  minimercado, senda peatonal frente a la puerta. Origen = medio del frente del lote: se apoya
  al borde de la ruta.
- **Lado del vendedor**: Blender → Unreal invierte el eje Y. El mostrador se modela con el
  cliente en +Y de Blender (−Y en Unreal) y el vendedor del otro lado (donde `AShopCounter` lo
  pone), y la estación lo gira 180°. Por las dudas, `ShopVendor` marca dónde tiene que quedar el
  vendedor: el script de Unreal puede verificar la orientación con ese socket.
- **Para usar en Blender**: `SourceArt/GasStations/GasStations.blend` trae cada estación como
  **asset** (colección `GS_<ID>`, ya armada con sus surtidores y la caja); Asset Browser →
  arrastrar a la escena. La colección "Vitrina" las muestra todas juntas.

**Revisado sin Blender** (el usuario pidió no correrlo mientras se armaban regiones): el script se
corrió con módulos de Blender de imitación (Python puro) y se dibujaron planta, alzado e interior
de cada estación: sin errores, sin avisos de distribución (nada fuera del lote, cajones sin pisar el
techo, columnas bajo el techo), de 16.000 a 28.000 triángulos por estación sin contar las letras.
Lo que NO se probó: las letras (fuente de Blender), los materiales, la exportación FBX y los sockets
en Unreal.

**Pendiente**: correr Blender (`blender.sh ... --renders`), mirar los renders, importar a Unreal
(script nuevo: mallas, materiales, BP por marca, actor de estación que pone surtidores y caja en los
sockets) y probar cargar gasoil y comprar en una de cada marca. Después, la Fase 8.2: ubicarlas en
las estaciones reales de OSM.

## D-057 · El camión del juego: un "1114 trompudo" con acoplado de 3 ejes
**Fecha:** 2026-10-20 · **Estado:** armado y probado por script; pendiente de probar jugando

**Pedido del usuario**: reemplazar el camión mula (tractor con semi) por un camión como el
Mercedes-Benz L-1114 de la foto (`Saved/Previews/screenshots/trucks/`), con su acoplado, sin marcas
ni logos, y con la lanza del acoplado que se articula al doblar.

**Datos reales** (ficha del L/LS/LK 1114 en el blog [Camión Argentino](https://camionargentino.blogspot.com/2012/05/mercedes-benz-lls-1114.html),
que coincide con la de Wikipedia del LO 1114 en motor y distancias entre ejes): motor OM 352,
6 cilindros, 5.675 cm³, 130 CV DIN a 2800 rpm, 37 kgm DIN (363 Nm) a 2000 rpm; caja de 5 marchas
6,08 / 4,78 / 2,75 / 1,66 / 1,00; versión /48 con 4,83 m entre ejes y 7,5 m de largo; ancho
2,30 m, alto 2,51 m, trochas 1,92 / 1,746 m, chasis a 0,839 m, cubiertas 9.00-20, tanque de 140 L.
No se encontraron con fuente: tara, pesos por eje, relación de la marcha atrás ni relación final
confirmada (el diferencial de dos velocidades da velocidades de la ficha que no cierran entre sí):
se eligieron valores razonables (5,2 t; marcha atrás 6,5; final 6,0 -> ~90 km/h en 5ta) y quedan en
`DA_Truck_1114` para ajustar. El acoplado (3 ejes, caja de 8,6 m, lona) usa medidas típicas, no de
un fabricante: no se encontró una ficha confiable de plato y lanza.

**Cómo funciona un acoplado (y cómo se simula)**: la caja se apoya atrás en el tándem y adelante en
el TREN DELANTERO a través de un PLATO GIRATORIO (aro de bolas: gira solo en planta). La LANZA sale
del tren delantero, se articula arriba/abajo en una bisagra y su OJO entra en el perno del camión.
Al doblar, el camión tira de la lanza hacia el costado; la lanza y el eje delantero giran juntos y
la caja los sigue. Chaos no articula cuerpos dentro de un mismo vehículo, así que son DOS:
- `ATrailerVehicle` con `DollyClass` (BP_Acoplado: caja + tándem) crea al empezar su
  `ATrailerDolly` (BP_AcopladoDolly: eje + aro de abajo + lanza) en el MISMO origen (el piso bajo el
  centro del plato) y los une con una articulación: giro en planta libre hasta ±60°, cabeceo e
  inclinación casi trabados (1°), sin choque entre ellos.
- El camión engancha el OJO de la lanza (`GetCouplingPoint`) con la misma articulación que la quinta
  rueda (giro libre, cabeceo ±30°, inclinación ±10°) más un JUEGO VERTICAL de ±40 cm
  (`HitchVerticalPlay`): la lanza no carga peso y sube o baja con la altura del perno. El ángulo
  de la lanza es solo visual (hueso "drawbar", lo calcula el tren delantero hacia el perno).
- La "tijera" se mide entre el camión y la LANZA (80°). Los frenos van a la caja y al tren delantero.
- La colisión del tren delantero es solo el eje y el plato: la lanza no choca con el camión.

**Camión**: `Tools/Blender/make_truck_1114.py` (+ `vehicle_shapes.py`: trompa y guardabarros con
cortes redondeados, paneles en ángulo, tapizado a cuadritos). Mismos huesos que la mula (el código
del camión no cambia). La cabina es HUECA (paneles con espesor) para ver el interior desde el
asiento: tablero oscuro con 3 relojes, consola con perillas, volante de 3 rayos sin logo, palanca
larga, asientos con tela de 4 colores (como la foto del interior). Emblema propio en la parrilla
(aro con una barra). Faros REDONDOS: nueva forma por luz (`FVehicleLampDef::Mesh` = SM_LampRound).
Limpiaparabrisas colgados de arriba del parabrisas; el vidrio sabe dónde empieza el parabrisas por
parámetro (`WindshieldMinX`, MI_Glass_Truck1114). Blender escribe `*_points.json` con todas las
medidas y puntos ya en ejes de Unreal: los scripts de Unreal los leen (una sola fuente de verdad).

**Acoplado propio del camión**: `ATruckVehicle::StartingTrailer` (en el mapa). Partida nueva: aparece
enganchado y derecho detrás. La partida (versión 8) guarda dónde quedó y si iba enganchado; al
cargarla, enganchado = derecho detrás del camión (`PlaceTrailerBehind`), suelto = donde quedó. Una
partida vieja (sin ese dato) lo engancha detrás. Lo mismo para el semi/acoplado de un trabajo.

**Trabajos**: los contratos usan `BP_Acoplado` y se bajaron las cargas a lo que entra en un acoplado
de 3 ejes (yerba 15 t, cemento 18 t, alimentos 12 t; bultos en proporción; la paga no cambió). Los
textos dicen "semi" o "acoplado" según lo enganchado (`KindName`).

**Mapas**: `replace_truck_1114.py` cambia la mula por el 1114 + acoplado en L_Proto_Depot y en
L_BuenosAires (mismo lugar); `setup_region.py` ya pone el 1114 con su acoplado al armar de cero
(`truck_place_tools.py`). La mula queda (las pruebas viejas `simulate_*` la usan).

**Para regenerar**: `blender.sh make_truck_1114.py` y `make_acoplado.py`, después
`Tools/Scripts/rebuild_1114.sh --reset`. Prueba sin jugar: `simulate_acoplado.py --gui-tick`.

## D-058 · Estaciones de servicio en Unreal: actor AGasStation y surtidores/caja por marca
**Fecha:** 2026-10-20 · **Estado:** armado y probado por script en L_Proto_Depot; pendiente de
probar jugando y de ubicarlas en el mapa real

**Qué**: las 9 estaciones de D-056 ya están en Unreal y funcionan con lo de la Fase 5 (cargar
gasoil con el playero, comprar en la caja):
- `AGasStation` (C++, `Gameplay/Economy/`): la malla de la estación + vidrios. En sus sockets crea
  (en el editor y al jugar, como "child actors") un `BP_FuelPump_<Marca>` por cada `Pump_NN` y el
  `BP_ShopCounter_<Marca>` en `ShopCounter`, girado para que el vendedor quede del lado del socket
  `ShopVendor`. En el tótem escribe el precio del litro (el del surtidor de la marca) en la fila
  DIÉSEL (`PriceDigits_<fila>_<cara>`); las otras filas muestran rayas (el juego vende solo gasoil).
- `BP_FuelPump_<Marca>` / `BP_ShopCounter_<Marca>` (hijos de los de la Fase 5): isla, surtidor y
  mostrador de la marca. `BP_GasStation_<ID>` (9): cada estación con su marca.
- Materiales `M_GS_*` con el color en los vértices; `M_GS_Emissive` brilla ("Glow" = 3).
- Prueba en `L_Proto_Depot` (carpeta GasStations): CPF_V1 (x = -500 m, al norte), MAXION_V1 (x = -500 m,
  al sur) y BHELL_V3 (x = 700 m, al norte), sobre la ruta de pruebas.

**Problemas encontrados y cómo se resolvieron**:
- La importación de FBX de Unreal 5.8 (Interchange) NO trae las colisiones `UCX_` y agrega sockets
  propios con otros nombres (aparecían surtidores repetidos y en lugares raros). Ahora Blender escribe
  junto a cada FBX un `<malla>.mesh.json` con las cajas de colisión y los sockets ya en ejes de Unreal,
  y `setup_gas_stations.py` los aplica: borra TODOS los sockets (`VehicleSetupLibrary.
  RemoveAllStaticMeshSockets`, Python no puede) y pone los del JSON. Colisión simple también para los
  rayos (las ruedas apoyan en el playón liso, sin la trampa del fallback de Nanite, D-046).
- Con Nanite, logos, letras y pantallas se veían como triángulos rotos (la versión simplificada se come
  los detalles chicos). Las estaciones van SIN Nanite (~50.000 triángulos cada una). El FBX sale además
  en triángulos (`use_triangles`).
- La primera sesión del editor después de cambiar las mallas, la colisión todavía no está lista (la
  prueba falló una vez por eso; en la siguiente, todo OK).

**Probado por script** (`capture_gas_stations.py`): en las 3 estaciones, surtidores justos (6, 6 y 12),
una caja, precio "$ 1.500" en el cartel, el piso del playón y las paredes del minimercado con
colisión, y la puerta abierta deja pasar. Capturas de día y de noche, tótem, surtidor e interior.

**Pendiente**: probar jugando (cargar gasoil en un surtidor de marca, comprar en la caja, entrar al
minimercado). Después, la Fase 8.2: ubicarlas en las estaciones reales de OSM (`amenity=fuel`) del mapa
de la provincia.

## D-059 · Estaciones de servicio en sus lugares reales (OpenStreetMap)
**Fecha:** 2026-10-20 · **Estado:** armado (cola `fuel_buenos_aires`); pendiente de probar jugando

**Pedido del usuario**: poner estaciones donde están en la realidad, al menos en Buenos Aires, con
los 3 modelos del juego variados; la marca real no importa, solo la posición.

**De dónde**: OpenStreetMap, `amenity=fuel` (nodos y áreas), de la misma foto de OSM que usa el
resto del pipeline (`argentina-261014.osm.pbf`, ODbL). En la Argentina hay ~6.000; en la provincia,
~2.450; en las 9 regiones armadas, 305.

**Cómo** (`Tools/GeoPipeline/build_fuel.py`, un paso más del pipeline, después de build_water y antes
de build_fields; salida `SourceArt/Geo/<id>/fuel.json` + sección en report.md):
1. Cada estación la arma la región dueña de su celda de 2 km (como los pueblos, D-051).
2. El tramo de ruta más cercano (autopista a terciaria) a menos de 150 m; el frente del lote va al
   borde de la calzada (+2 m), del lado donde está la estación, alineado con la ruta (o la colectora).
3. Los 9 modelos en un orden sorteado POR ESTACIÓN (siempre el mismo para la misma estación de OSM:
   variadas y repetibles), cada uno corrido hasta ±60 m a lo largo de la ruta (muchas están en un
   cruce). Queda el primero cuyo lote no pisa otra calle, manzanas, edificios, casas, agua ni otro
   lote, y con el suelo por debajo del playón (que va a la altura de la ruta) y no más de 2,4 m.
4. `build_fields.py` saca alambrados y plantas de adentro de los lotes (como el agua).
5. Unreal: etapa nueva `fuel` de `setup_region.py` (BP_GasStation_<modelo>, carpeta Regions/<id>/Fuel,
   carga por celdas). La cola para armar de cero (`buenos_aires.json`) ya la incluye.
- El playón tiene ahora un faldón de 2,5 m (antes 40 cm): la ruta suele ir sobre un terraplén y el
  campo queda más bajo.

**Resultado**: 84 estaciones de 305 (RN 7 Luján-Junín 19, RN 9 22, RN 8 14, RN 188 17, RN 7 oeste 8,
RN 8 norte 4); todos los modelos aparecen. Las que no entran son casi todas de las CIUDADES (esquinas
de Junín, Pergamino, San Nicolás, Pilar...): un lote de ruta de 90 a 140 m siempre pisa calles. Para
esas haría falta un modelo URBANO chico (una isla + minimercado en ~35 x 40 m) y sacar las casas
generadas debajo (build_towns): queda propuesto, no hecho.

## D-060 · Rendimiento del campo, calidad gráfica y estaciones más reales (entrada, asfalto, verde, manchas)
**Fecha:** 2026-10-20 · **Estado:** hecho y medido por script; pendiente de probar jugando

**Pedido del usuario**: (1) no puede haber cultivos ni plantas encima de una construcción; (2) la
estación tiene que estar conectada a la ruta (entrada de pavimento); (3) verde decorativo como su foto;
(4) piso de asfalto con granitos, más clarito; (5) manchas de aceite y frenadas, pocas; y el plan de
rendimiento de las plantas (A a E): la gran caída de cuadros/s venía de los cultivos, no de las sombras.

**Medir primero** (`Tools/Scripts/bench_field.sh`, Play real con una partida nueva; la del usuario se
respalda y se devuelve): cámara a 3 m en la banquina de la RN 188 (km 160) quieta y a 90 km/h por 20 s.
La máquina varía ±8 cuadros/s entre corridas: se compara SOLO dentro de la misma tanda.
- Antes: 54 (quieto) / 48 (andando) con campo contra 71 / 72 sin campo: el campo costaba 25-35 %.
- Después (calidad Alto): 83-87 / 82-87 contra 85-96 sin campo en la misma tanda: ~4-8 %.

**Qué se hizo (plan del usuario)**:
- A. Cultivos más livianos (`make_field_props.py`): la mitad de las hojas, de una cara (material de dos
  caras `M_Field_Foliage`); y TARJETAS: una foto de costado de la hilera (Blender, PNG con
  transparencia) en un plano de 4 m + dos planitos cruzados, como LOD1 desde ~60 m (`field_tools.
  import_crop`; `VehicleSetupLibrary.SetStaticMeshLODScreenSizes`, Python no puede). Más lejos, nada:
  el suelo del lote ya dibuja las hileras.
- B. Sombras solo cerca: cada baldosa proyecta sombra si está a menos de ShadowRadiusM (se actualiza al
  andar). La base de cada planta, más oscura desde el color de los vértices (sin costo).
- C. Nanite contra LOD clásico: medido en la misma tanda, dan lo mismo (86-90 y 85-87). Se eligió LOD +
  tarjetas: anda también en placas sin Nanite y se puede bajar por calidad (Bajo: 92-94).
- D. Las posiciones de cultivos y yuyos se calculan en otros hilos (UE::Tasks, prioridad baja); en el
  principal quedan los rayos al suelo (cada 10 m). Baldosas de 100 m. UN solo generador para toda la
  provincia (`FieldDressing_Province`, con los mapas de zonas de las 9 regiones). Instancias simples (ISM)
  en vez de jerárquicas (algo mejor medido; `ArgenTruck.CampoHISM 1` vuelve a las jerárquicas).
- E. Calidad gráfica Bajo / Medio / Alto / Épico en `DA_FieldDressing.Qualities` (hasta dónde hay
  cultivos y yuyos, cuántos yuyos, hasta dónde hay sombras). La elige la calidad de vegetación de Unreal;
  `ArgenTruck.Calidad 0..3` cambia y guarda la calidad general (para el menú de Steam, más adelante).
- Pendiente de revisar jugando: quedan tirones de ~45 ms en lugares fijos del recorrido de prueba; no los
  causa ningún paso del generador (medido). El usuario los revisa jugando (puede ser la prueba).

**Estaciones**:
- Sin plantas encima: el generador no planta donde el rayo al suelo pega en un actor con la etiqueta
  "NoPlants" (AGasStation la tiene; sirve para cualquier construcción futura).
- Entrada pavimentada: franja de asfalto de 3,5 m (apron_depth) del frente del lote hacia la ruta.
- Piso: `M_GS_Asphalt`, la textura de asfalto con granitos del pack (más clara, x1,6), con UV en planta
  cada 4 m; bajo el techo de los surtidores sigue el hormigón.
- Verde: canteros con pasto, arbolitos y arbustos en las dos esquinas del frente y a los costados.
- Manchas y frenadas (`decal_tools.py`, materiales calculados sin texturas): en cada estación (AGasStation,
  sorteadas por lugar) una o dos manchas por isla, una en ~1 de cada 3 cajones y una o dos frenadas en la
  entrada; en las rutas (etapa nueva `decals` de setup_region) una frenada cada ~3 km de ruta principal,
  manchas sueltas y en algunos cruces. Se dejan de dibujar de lejos.
- Trampa: un material de decal en Unreal 5.8 se crea poniendo PRIMERO el modo (translúcido) y después el
  tipo (decal); al revés, compila una vez opaco y avisa "Failed to compile".

**Alambrados que faltaban** (encontrado al armar, 2026-10-20): en 6 de las 9 regiones la etapa `field` ponía
0 paños de alambrado (también en armados anteriores: mvp_agua, fuel_buenos_aires), al azar. Causa: el
terreno y las rutas recién cargados por World Partition seguían compilándose en segundo plano y todavía
no tenían colisión, así que los rayos no encontraban el suelo. `SpawnFenceInstances` ahora espera a que
termine toda compilación (`FAssetCompilingManager::FinishAllCompilation`), arma la física que falte y
avisa cuántos postes quedaron sin suelo. Rehecho con la cola `alambrados`: las 9 regiones con alambrado
(p. ej. RN 188: 21.426 paños, 0 postes sin suelo).
- Medido otra vez CON alambrados (RN 188, Alto, misma tanda): 83-86 cuadros/s quieto y andando, contra
  85 sin plantas; peor cuadro 16-34 ms (en esta tanda no aparecieron los de ~45 ms).

## D-061 · Noche más clara y cielo estrellado
**Fecha:** 2026-10-20 · **Estado:** vigente

**Pedido del usuario:** la noche era demasiado oscura (a las 23:00 la pantalla quedaba casi negra) y
quería ver muchas estrellas; "un poco más clara, tampoco tan clara".

**Decisión:**
- Noche más clara: luna 0,15 -> **0,3 lux** y exposición mínima (EV100) 1 -> **0** (la cámara puede aclarar
  la noche el doble). De día no cambia nada (la exposición de día está muy por encima de esos límites;
  revisado: 19:30 igual que antes). Los dos en el actor DayNightCycle (`MoonIntensity`, `MinExposureEV100`).
- **Estrellas** (antes no había): componente `Stars` del `ADayNightCycle`, una esfera de 50 km de radio
  (`/Engine/BasicShapes/Sphere` x 100.000) con `M_NightSky` (`World/Sky/`, lo crea `night_sky_tools.py`):
  aditivo, sin luz, sin niebla. El material lleva la esfera a la cámara (World Position Offset = cámara -
  objeto), así siempre queda "en el cielo"; caja de visibilidad x40 para que no se oculte en ningún lugar
  de la provincia; se dibuja antes que otros translúcidos (lluvia, vidrios).
- Estrellas calculadas, sin texturas: tres capas (muchas tenues, algunas medianas, pocas brillantes),
  colores apenas azulados o cálidos, parpadeo leve, una Vía Láctea suave con más estrellas adentro, y se
  apagan cerca del horizonte.
- El reloj le pasa al material, por **Custom Primitive Data** (sin material dinámico, que podía quedar
  guardado en el mapa): 0 = cuánto se ven, 1 = giro del cielo, 2..4 = eje del polo sur. Aparecen con el
  sol a -4° y están todas a -14° (`StarsAppearSunDeg`, `StarsFullSunDeg`); las nubes del clima las tapan
  (tapado y lluvia: nada; nublado: pocas). Brillo general: `StarBrightness` (actor) y `Gain` (material).
- **Giro real**: una vuelta por día sideral (23 h 56 min) alrededor del polo sur celeste, que en Buenos
  Aires está a 34,6° sobre el horizonte, al sur (mismos ejes que el sol).
- Los mapas armados se actualizan sin regenerar: `setup_night_sky.py` (L_Proto_Depot y L_BuenosAires).
  Al armar de cero lo hacen `setup_day_night.py` y la etapa `globals` de `setup_region.py`.

**Revisado con capturas** (`capture_night.py`, en el editor, junto al camión en Junín, 19:30 / 20:30 /
23:00 / 03:00): 19:30 igual que antes; 20:30 crepúsculo con las primeras estrellas; 23:00 cielo
estrellado y la calle y las casas visibles (antes, casi negro). Primera versión descartada por las
capturas: demasiadas estrellas, grandes y algunas cortadas en triángulos.
- Límite conocido: las nubes volumétricas no tapan las estrellas una por una (el material no sabe dónde hay
  nube); con cielo despejado y algunas nubes, se ven estrellas encima de ellas. Si molesta jugando: cielo
  propio con "Is Sky" que pinte la atmósfera y las estrellas debajo de las nubes (más trabajo).
- Pendiente: probarlo jugando (que las estrellas no titilen de más con el movimiento de la cámara).
- **Ajuste tras la primera prueba del usuario** (2026-10-20, "las estrellas excelente"): de noche las nubes
  se veían muy blancas -> `MoonCloudBrightness` 0,35 (la luna ilumina a las nubes al 35 %, con
  `CloudScatteredLuminanceScale`): quedan grises apagadas y casi transparentes. Noche un 15 % más clara:
  luna 0,3 -> 0,345 lux. Revisado con capturas (`v3_*`).

## D-062 · Tránsito con IA propia sobre nuestro grafo de rutas
**Fecha:** 2026-10-20 · **Estado:** vigente (aprobado por el usuario el 2026-10-20)

**Decisión propuesta:** sistema de tránsito propio (no Mass Traffic de City Sample ni plugins de Fab):
carriles sacados de `roads.json` por el pipeline (`build_lanes.py`), un subsistema que mueve los vehículos
sin física (cinemáticos) solo alrededor del jugador, con IDM para seguir y frenar (incluido detrás del
camión del jugador) y MOBIL + art. 42 de la Ley 24.449 para adelantar; velocidades del art. 51 en una Data
Table; modelos ficticios hechos por código en Blender. Motivos, comparación de opciones, fuentes y etapas
(T0 a T10) en [TRAFFIC.md](TRAFFIC.md).

**Pedido del usuario al aprobar:** a futuro habrá **semáforos** (no como en la realidad, pero casi seguro en los
cruces de rutas): la red se arma pensando en eso.

**T0 — red de carriles (2026-10-20):**
- `Tools/GeoPipeline/build_lanes.py` -> `lanes.json`: tramos (eje con altura de calzada, categoría del art. 51,
  `maxspeed` de OSM, tramos sin adelantar: curvas < 450 m, puentes y 60 m de cada cruce), carriles (tramo +
  sentido + desplazamiento; carril 0 = derecha), conectores (giro recto/derecha/izquierda/vuelta; la curva la
  calcula el juego, Bézier entre las puntas: así el archivo pesa 7 MB y no 70) y cruces.
- **Preparado para semáforos**: cada cruce tiene `control` (hoy `priority`; `signal` existe en el enum y en el
  formato), sus **brazos de llegada** (rumbo, carriles, prioridad: tiene paso / cede / derecha del art. 41) y un
  **grupo** = cruce físico (los 2 a 4 nodos de OSM de una autovía que cruza otra; el semáforo manejará el grupo).
  `signal_candidate` = cruce a nivel de dos rutas con número distinto (RN 188: 5 grupos; RN 8: 50).
- Prioridad: brazo de la calle más importante = tiene paso; los demás ceden; todos iguales = el de la derecha.
  Rotondas: tiene paso el que ya está adentro.
- Puntas sueltas: de calle importante (terciaria o más) = borde de la región (el tránsito entra y sale);
  si no, calle sin salida (se permite la vuelta en U).
- Red principal: de cualquier carril se llega a cualquier otro (contando el borde como "sale y vuelve a entrar");
  el tránsito aparecerá solo ahí. RN 188: 90,9 % del largo (la ruta, 96 %); lo que queda afuera son calles de
  OSM mal conectadas o de mano única sin salida.
- Unreal: `UTrafficLaneGraph` (`Traffic/`, `Regions/<id>/Traffic/DA_TrafficLanes`, importado en C++ por
  `UGeoImportLibrary::ImportTrafficLanes`), `ATrafficNetwork` (`TrafficNetwork_Province`, siempre cargado, con
  las 9 redes), etapa `traffic` del armador, cola `transito.json` (9 regiones, 7,7 min, todo bien: ~22.000 km
  de carril).
- Dibujo de depuración `ArgenTruck.TransitoDebug 1` (+ `ArgenTruck.TransitoDebugRadio`): colores por tipo de
  vía, rojo = no adelantar, conectores por prioridad, cartel en cada cruce ("SEMÁFORO (futuro)").
- Revisado con capturas (`capture_traffic_lanes.py`): cruce RN 7 x 054-01 en Junín (autovía, 4 nodos, un
  grupo), centro de Junín, la ruta en el campo: los carriles caen sobre las calzadas, uno por mano.
- Pendiente para T3: unir las redes de regiones vecinas en los bordes (hoy cada región es una red aparte; la
  RN 12, casi todo puentes entre bordes, queda en 10 % de red principal hasta entonces).

**T1 — un vehículo por su carril (2026-10-20):**
- `UTrafficSubsystem` (subsistema del mundo, solo jugando): agentes como datos simples (carril, distancia,
  conector, velocidad, plan de los próximos 4 conectores) y un `ATrafficVehicle` por agente (en la T1, un cubo
  del tamaño y color del tipo; choca, pero no simula física: lo pone el subsistema donde va).
- Velocidad = máxima de `DT_SpeedLimits` (`SourceArt/Data/Traffic/DT_SpeedLimits.csv`, art. 51; fuentes y
  supuestos en su README) para la categoría de la vía y el tipo de vehículo, o el cartel de OSM (a camiones y
  micros no les sube la máxima), x el perfil del conductor (0,92 - 1,05, sorteado; supuesto de diseño), tope del
  vehículo.
- Curvas: mira 160 m adelante cada 10 m; radio = 30 m / ángulo girado en 30 m; velocidad de la curva =
  raíz(aceleración de costado x radio) (auto 2,5 m/s², camión 1,5, moto 3,5); frena a tiempo con su frenada
  normal (v² = v_curva² + 2·frenada·distancia). También baja antes de un tramo con menos máxima (entrar a un
  pueblo). Aceleración: la parte "ruta libre" del modelo IDM.
- En los cruces elige por dónde seguir: derecho 1, doblar 0,3, vuelta en U 0,02; x0,35 si baja a una calle menos
  importante; x0,01 hacia carriles fuera de la red principal. En la T1 no frena en los cruces ni ve a nadie.
- Fin del camino: en el borde de la región sale del mapa (se saca); en una calle sin salida frena y se saca.
- Datos: `setup_traffic.py` (DT_SpeedLimits, DA_TV_TestCar/Truck/Moto, DA_Traffic -> TrafficNetwork).
- Probado por script (`simulate_traffic.py`, Simulate en L_BuenosAires, 25 s): RN 188 rural auto 111, camión 80,
  moto 104 km/h (cada uno con su perfil); Junín 38-42 en calles y 56-61 en avenidas; el auto puesto antes del
  tramo con curvas bajó a 32 y volvió a 113; 16 de 16 siguen andando. TRAFFICSIM_RESULT OK.
- Comandos: `ArgenTruck.TransitoAca [n] [tipo]`, `ArgenTruck.TransitoPrueba [n]`, `ArgenTruck.TransitoBorrar`,
  `ArgenTruck.TransitoInfo`; con `ArgenTruck.TransitoDebug 1` cada uno muestra "velocidad / objetivo".

**T2 — seguir y frenar (2026-10-20; T1 validada por el usuario):**
- Modelo **IDM** (Intelligent Driver Model): aceleración = máx · [1 - (v/objetivo)⁴ - (distancia deseada / real)²],
  distancia deseada = mínima quieto + v · tiempo de seguimiento + v·Δv / (2·raíz(máx·frenada normal)).
  Por tipo (`DA_TV_*`, supuestos de diseño): auto 1,5 s y 3 m; camión 2 s y 4 m; moto 1,2 s y 2,5 m.
- "El de adelante": cada cuadro se arma una lista de obstáculos (cajas giradas vistas desde arriba): los
  vehículos del tránsito y **todos los Pawn** (camión del jugador, acoplado y su tren delantero, el chofer a pie,
  semis estacionados), con el tamaño de sus partes. Cada vehículo recorre su camino planeado (carriles y
  conectores) hasta 5 s de marcha + 30 m (40 a 200 m) buscando el primer punto donde su paragolpes delantero
  tocaría un obstáculo (de a 2 m y después afinando a ~25 cm), con 30 cm de margen de costado. Lo que está a
  más de 4 m de altura del camino (puentes) no cuenta. Otros del tránsito que cruzan o vienen de frente no
  cuentan (los resuelven los cruces, T5); el jugador cuenta en cualquier posición.
- Además de IDM, si una curva, una máxima menor o el fin del camino piden frenar en cierta distancia, se frena
  lo necesario ((v² - V²)/2D): IDM solo frenaba muy suave cuando iba apenas pasado del objetivo, y un auto
  entraba a una calle de 40 a 50 (lo encontró `simulate_traffic.py`).
- Parado detrás de alguien cuenta el tiempo (`WaitTime`: para la bocina, T8, y para pasarlo, T6).
- Probado por script (`simulate_traffic_follow.py`, Simulate en L_BuenosAires): un auto alcanza a un camión a 80
  y lo sigue a 81 km/h a 45 m (nunca más cerca); con el 1114 del jugador y su acoplado parados en el carril de la
  RN 188, un auto que venía a 110 se detiene a 2,8 m del acoplado y otro a 2,8 m del primero (captura
  `fila_detras_del_camion.png`); cuando el camión se va, arrancan (80 y 65 km/h a los 12 s). `simulate_traffic.py`
  sigue OK. TRAFFICSIM2_RESULT OK.

**T3 — aparecer y desaparecer solos (2026-10-20; T2 validada por el usuario):**
- Cantidad (supuestos de diseño en `setup_traffic.py` -> `DA_Traffic`, para ajustar jugando): vehículos por km de
  carril a la hora pico según la vía (ruta 0,7, autovía 0,8, autopista 1, ruta en pueblo y avenida 1, calle 0,1:
  un pueblo tiene cientos de km de calle), x la hora del reloj (24 valores: 0,08 a la madrugada, 1 de 8 a 19), x la
  ruta (RN 8 y RN 9 x1,6, RN 7 x1,4, RN 12 x1,2, RN 188 x0,7: pedido del usuario, la RN 188 tranquila). Más
  camiones en RN 8 (x1,8), RN 9 (x1,6), RN 7 (x1,5); en los pueblos otra mezcla (`WeightTown`: más motos, casi
  sin semis). Tope: 70 vehículos.
- Cada 0,25 s: los que quedaron a más de 2,3 km se van; si faltan, aparecen hasta 2, en un carril sorteado por su
  peso (km de carril dentro de 1,8 km x vehículos por km), entre 500 m y 1,8 km, NUNCA a la vista (adelante de
  la cámara, no más cerca de 1,3 km) ni a menos de 60 m de otro vehículo o del jugador. Si sobran (bajó la hora,
  se pasó de un pueblo a la ruta), se va de a uno alguno que no se ve.
- Los actores se reciclan (pila de hasta 120 ocultos y sin colisión): crear y destruir andando da tirones.
- Rendimiento: el largo de las curvas de giro se calcula al cargar; la tabla de velocidades se copia a memoria;
  cada vehículo mira curvas y máximas 5 veces por segundo (2,5 si está a más de 600 m del jugador) y los lejanos
  buscan al de adelante cada 3 cuadros; sin avisos de superposición (moverlos cada cuadro los buscaba contra las
  decenas de miles de plantas y alambrados). Con 70 vehículos en Junín, de 3,6 ms a 0,98 ms por cuadro.
- Probado por script (`simulate_traffic_ring.py`, foco de prueba sin jugador, 10 de la mañana): ruta quieto 4 de
  3,4 pedidos; andando 80 s a 90 km/h, 14 aparecieron (el más cerca a 540 m, ninguno a la vista); Junín 70 (tope)
  de 91 pedidos, 0,98 ms; a las 3 de la mañana bajó de 70 a 12. TRAFFICSIM3_RESULT OK.
- Medido jugando (`bench_field.sh`, RN 188 km 160, cerca de Junín: ~37 cerca y 55 en total), en la misma tanda: sin
  tránsito 84 cuadros/s, con tránsito 77,5 quieto y 75 andando (~1 ms; el tránsito solo, 0,75 ms); sin las sombras
  de los vehículos, casi igual (se dejan prendidas). Otra tanda: 73,5/66,7 contra 68,8/68,6.
- Lejos (> 400 m) con instancias en vez de actores (lo previsto en el plan): no hizo falta por ahora; se revisa con
  los modelos de Blender (T4), que pesan más que las cajas.
- Hallazgo (no es del tránsito): entre regiones vecinas faltan tramos de calle en el mapa: la RN 188 de la región
  Junín - Lincoln termina a 437 m de donde empieza la de Lincoln - límite, y la RN 7 a 2,8 km de la RN 7 oeste (las
  mallas de ruta salen del mismo roads.json). Ahí el tránsito sale del mapa (en un borde de región). Pendiente:
  revisar en el pipeline quién es dueño de esos tramos y rearmar.

**Primer modelo de verdad: camioneta descargada (2026-10-20, pedido del usuario):**
- El usuario bajó un STL (SketchUp) de una camioneta doble cabina conocida y pidió: sin logo, sin parrilla de la
  marca, gris, al juego. Licencia del archivo: no vino; **pendiente de confirmar uso comercial** antes de publicar.
- `Tools/Blender/import_traffic_model.py` (reutilizable; datos por modelo en `traffic_models.json`): el STL viene en
  pulgadas, en 738 piezas sueltas. Borró: la parrilla entera con su emblema y letras (82 piezas), las letras de la
  compuerta (12) y la marca al lado de la óptica (6), las de los guardabarros y esquinas (36), los logos del centro
  de las 4 ruedas; los 4 barreros traían el nombre grabado: se cambiaron por barreros lisos. Parrilla nueva propia
  (panel negro hundido y 4 barras). Revisado con renders de cerca (frente, compuerta): sin marcas a la vista.
- Clases por reglas de cajas (vidrios, marcos, faros, ópticas, plásticos bajos); ruedas aparte (la izquierda, las
  derechas espejadas en Unreal), giran según lo que avanza el vehículo (ángulo = distancia / radio).
- STL sin normales suaves: se veía facetado; ahora suavizado por ángulo (35°) y FBX con normales.
- Unreal: Nanite (257 mil triángulos), vidrios opacos y oscuros (Nanite no tiene transparencia), pintura por Custom
  Primitive Data (gris oscuro, 0,11 lineal; cada vehículo podrá tener su color), colisión de una caja.
  `UTrafficVehicleSpec` suma `bStretchMesh` (cajas de prueba sí, modelos no), `WheelMesh`, `WheelOffsets`, `WheelRadius`.
- Capturas andando (`capture_traffic_model.py`): va por su carril a 111 km/h, gris, ópticas rojas, sin marcas. Las
  ruedas se ven claras por el desenfoque de movimiento a esa velocidad (sus colores son negro y gris oscuro).
- En `DA_Traffic` con peso 6 en ruta y 5 en pueblos (aparece seguido, para probar); las cajas de prueba siguen.

**T5 — cruces (2026-10-21; T3 y la camioneta validadas por el usuario):**
- Conflicto entre dos conectores del mismo cruce (`UTrafficLaneGraph::ConnectorsConflict`, guardado al calcularlo): sí si
  sus curvas se cruzan, si pasan a menos de 2,5 m (dos giros a la izquierda de frente no se cruzan pero los autos se
  tocarían) o si terminan en el mismo carril; los que salen del mismo carril, no (van en fila).
- Cada cuadro se arma quién usa cada cruce: adentro (en el conector o "comprometido") o llegando (a menos de 200 m,
  con su tiempo de llegada). A 60 m del cruce cada vehículo decide:
  - si alguien que se pisa con su camino está adentro, espera; si llega alguien con prioridad en menos de 5 s, le cede
    el paso. Prioridad: brazo de la vía más importante (de `lanes.json`); entre iguales, el que viene por la DERECHA
    (art. 41: su rumbo es el mío + 90°); entre dos con paso, el que dobla a la izquierda cede al que viene de frente.
    Los que ya están cediendo no cuentan como "con prioridad" (si no, se esperan entre ellos).
  - el jugador (y todo lo de verdad) en el cruce o llegando en menos de 5 s: el que no tiene paso lo espera.
  - ceder = una línea de pare en la punta de su carril (para el modelo IDM es "alguien parado ahí").
  - "no bloquear el cruce": entra solo si es el primero de la fila y del otro lado hay lugar para todo su largo.
  - libre: se compromete cuando ya no le daría para frenar cómodo, y queda anotado en el acto (dos que deciden en el
    mismo cuadro se ven); si queda parado sin entrar más de 3 s, suelta el compromiso.
  - si varios se esperan "al de la derecha" en ronda, pasa el que más esperó (más de 4 s).
- Velocidad: el que cede llega a 25 km/h (para mirar); en cruces de pueblo sin semáforo, nadie a más de 30 (art. 51).
- Al aparecer (cualquier forma), cada vehículo mira si tiene a alguien adelante y arranca a una velocidad con la que
  puede frenar (antes aparecía a la velocidad de la calle detrás de uno parado y lo chocaba: lo encontró la prueba).
  `SpawnAhead` (TransitoAca) no pone a nadie encima de otro o del jugador.
- Prueba (`simulate_traffic_junction.py`): un cruce de 4 brazos del centro de Junín con autos por los cuatro lados
  cada 3 s, 60 s sin reglas (`ArgenTruck.TransitoCruces 0`) y 60 s con reglas: sin reglas, en el 3-5 % del tiempo hay
  autos pisándose; con reglas, 0 % en todas las corridas, ~9 cediendo el paso a la vez, el cruce sigue pasando autos
  (30-42 en 60 s). En 2 de cada ~6 corridas quedan 2 a 5 trabados más de 30 s (un auto "adentro" que no sale): el
  usuario pidió no seguir persiguiéndolo ahora; lo revisa jugando. `simulate_traffic.py`, `_follow` y `_ring` siguen OK.
- Para depurar: `GetOverlapReport`, `GetStuckReport` (quién cede a quién y el estado del que bloquea).

## D-063 · HUD del jugador (moderno, con íconos) y HUD de desarrollo
**Fecha:** 2026-10-21 · **Estado:** vigente

**Pedido del usuario:** dos HUD: uno de desarrollo (el que había: todo en texto con las teclas), que se prende
por comando; y el del jugador, moderno y limpio, sin teclas, con íconos: cansancio/hambre/sed, velocidad abajo a la
derecha, fecha/hora/clima arriba a la derecha y el dinero arriba a la izquierda "de forma bonita"; F1 lo muestra y
lo oculta. (Antes había elegido: estilo "moderno limpio" y, por ahora, sin la máxima de la vía en el HUD.)

**Decisión:**
- Se sigue con Canvas (sin UMG: Claude no puede armar grafos de Blueprint), pero con tipografía **Roboto** del motor
  (`FSlateFontInfo`, nítida a cualquier tamaño, medida con el servicio de fuentes de Slate) y formas propias:
  paneles con esquinas redondeadas, barras, arcos y **íconos dibujados con triángulos** (sin texturas: moneda,
  reloj con las agujas en la hora del juego, calendario, sol, luna, nubes, lluvia, tormenta, viento, surtidor,
  "Zz", cubiertos, gota, carga, guiños, bajas, altas, balizas, freno de mano, limpia, motor). Las formas se juntan
  en una lista y se dibujan de una vez antes de cada texto.
- Todo escala con la pantalla (medidas pensadas a 1080 px de alto). Colores, tamaños, umbrales y la tipografía en
  `DA_HUDStyle` (`UHudStyle`, regla 6), asignado en `BP_ArgenTruckHUD`, que usa el GameMode (`setup_hud.py`).
- HUD del jugador (`ArgenTruckHUD_Player.cpp`):
  - arriba a la izquierda: moneda + "DINERO" + saldo (rojo si es negativo); debajo, el trabajo en curso (carga,
    tiempo, qué hacer y flecha + distancia al objetivo) y "Partida guardada";
  - arriba a la derecha: reloj + hora + momento del día, calendario + fecha + estación, ícono del clima (de noche,
    luna o nube) + temperatura, y viento si pasa de 30 km/h;
  - abajo a la izquierda: cansancio, hambre y sed con ícono y barra (naranja desde el aviso de DA_DriverNeeds,
    roja desde `NeedDanger`);
  - abajo a la derecha (en el camión): velocidad grande, marcha en un recuadro, rpm en segmentos (naranja y rojo
    cerca del máximo), gasoil con barra; encima, una tira con los testigos PRENDIDOS (guiños que titilan, bajas o
    altas, balizas, limpia, freno de mano, acoplado enganchado, motor apagado);
  - al centro, solo los avisos necesarios para jugar, como píldora con su tecla: [F] usar, [E] arrancar el motor,
    [J] enganchar/desenganchar, carga de gasoil, cámara libre, avisos breves.
  - F1 (tecla fija en el PlayerController, sin acción de Enhanced Input: es solo la vista) lo oculta y lo muestra.
- HUD de desarrollo: el de antes, sin cambios, con `ArgenTruck.HudDev 1` (reemplaza al del jugador).
- En los dos: menús del tablero de trabajos y del minimercado (por ahora con el estilo viejo), carta de porte (TAB),
  mapa (M) y cuadros por segundo (en el del jugador, chiquitos arriba al medio; abajo a la derecha está el tablero).
- Revisado con capturas jugando (`capture_hud.sh`: a pie, en el camión, de noche con lluvia, desarrollo); la primera
  versión tenía los textos chicos muy chicos: se agrandaron (los de menos de 16 px, más).
- Pendiente: probarlo jugando; menús del tablero y del minimercado con el estilo nuevo; máxima de la vía (más adelante).


## D-064 · Menú principal (ESC), pantalla inicial y pantalla de carga
**Fecha:** 2026-10-21 · **Estado:** vigente (parte A: estructura y pantallas; faltan Partidas guardadas y Configuración)

**Pedido del usuario:** un menú bonito al apretar ESC, con el camión de fondo (estilo ETS2), con: Ir a pasear (la
primera vez pasa por una pantalla de carga; después de un ESC vuelve al juego en pausa, con transición), Banco,
Garages, Camiones, Semis y acoplados, Repeticiones (por ahora solo la pestaña, "Próximamente"), Partidas guardadas
(lista, elegir, borrar), Configuración (Generales, Gráficos, Sonido y Conducción con Teclado/Ratón, Mando y Volante:
por ahora solo teclado y ratón) y Salir del juego (guarda antes). Cursor propio. El juego SIEMPRE abre en esa vista,
antes una pantalla inicial con licencias y copyright y una barra de carga usada "estratégicamente", con fundidos. La
pantalla de carga del juego: imágenes que pasan (capturas, por ahora), barra y una tarjeta con datos curiosos de rutas
argentinas y consejos, con botón "Otro dato".

**Decisión:**
- **Slate en C++** (`UI/Menu/SFrontEndWidget*.cpp`), no UMG: Claude no puede armar grafos de Blueprint y Slate da
  botones, foco y mouse de verdad (el HUD en Canvas no). Roboto del motor, medidas pensadas a 1080 px (Slate escala).
- **`UFrontEndComponent`** en el PlayerController (`FrontEnd`) maneja cuatro pantallas: inicial → menú → carga →
  jugando. Cada cambio es un fundido a negro (la mitad oscurece, la mitad aclara); el cambio se hace en lo más oscuro.
  Todo con el reloj real (`FApp::GetDeltaTime`), porque en el menú el juego está en **pausa**.
- **Pantalla inicial**: la barra mide cosas reales antes de dejar ver el menú: la partida cargada, el mapa alrededor del
  camión (World Partition, `IsStreamingCompleted`), los sombreadores pendientes y las imágenes de la carga (carga
  asíncrona); más un mínimo de 4 s para leer las licencias.
- **Menú**: el juego en pausa y una cámara (`AMenuCameraRig`, anda en pausa) gira despacio alrededor del camión del
  jugador. Columna a la izquierda (logo, "Ir a pasear" con dónde está el camión, secciones, Salir) y una tarjeta
  abajo a la derecha (plata, fecha y hora). Las secciones abren un panel a la derecha.
- **Pantalla de carga** (solo la primera vez que se sale a pasear): imágenes a pantalla completa con fundido entre ellas
  y acercamiento lento; mientras tanto se carga el mapa, se **llena el tránsito** (`PrewarmPopulation`: los vehículos
  aparecen con la pantalla tapando) y el campo siembra lo cercano. Mínimo 5 s, máximo 90 s (por si algo no termina).
- Datos en **`DA_MenuStyle`** (`UMenuStyle`, regla 6): imágenes, `DT_LoadingTips` (de
  `SourceArt/Data/UI/DT_LoadingTips.csv`: 12 datos con su fuente, Ley 24.449 y Vialidad, y 6 consejos), licencias,
  tiempos, colores y versión. Lo arma `setup_menu.py`.
- **Licencias de la pantalla inicial**: Unreal Engine, OpenStreetMap (ODbL), Copernicus DEM, SMN, Roboto, Fab,
  marcas ficticias y © 2026. Cumple el pendiente de la Fase 7 de mostrar las atribuciones.
- **Cursor**: cursores de hardware propios (`Content/Slate/Cursors/Pointer.png` y `Hand.png`, de `Tools/UI/make_cursors.py`;
  `[/Script/Engine.UserInterfaceSettings] HardwareCursors` en DefaultEngine.ini; `Slate` se empaqueta como archivos
  sueltos, DefaultGame.ini).
- **ESC** abre y cierra el menú. En el editor ESC corta Play: ahí se usa **F10** (también anda en el juego).
- **Salir del juego** guarda (en el lugar del jugador), funde a negro y cierra.
- Las pruebas por script no quieren el menú: **`ArgenTruck.Menu 0`** (antes de Play) arranca directo jugando; se
  agregó a todos los scripts que usan Play real. `capture_menu.sh` recorre todo con capturas (respalda la partida).
- El HUD no se dibuja mientras el menú tapa el juego.

**Revisado con capturas** (`capture_menu.sh`: inicial, menú, sección, carga, manejando, pausa, vuelta), con la partida
del usuario intacta. Pendiente: probarlo jugando; parte B (Partidas guardadas: varias ranuras, cargar, borrar con
confirmación, nueva partida) y parte C (Configuración con `UGameUserSettings` y teclas cambiables); imágenes de carga
propias (hoy son capturas de prueba).

## D-065 · Ciudad: cordón, veredas argentinas, casas de colores, faroles y árboles (prueba en L_Proto_Depot)
**Fecha:** 2026-10-23 · **Estado:** vigente (prueba en el mapa de pruebas; falta pasarlo a las ciudades de OSM)

**Pedido del usuario:** primera prueba con modelos descargados (`Saved/Previews/Buildings/city`):
- cordón en las cuadras de ciudades y pueblos;
- en plazas y parques, cordón y una vereda de 4 m;
- vereda de baldosas como la de `vereda_argentina.png`, en unos 5 colores (gris, blanca, amarillita, rosada...);
- una manzana de prueba con todos los edificios mezclados al azar, para que no se repita;
- casas pintadas de colores;
- faroles típicos con luz amarillenta y tenue desde las 18:30, 3 por cuadra de cada lado;
- árboles en las veredas de la mayoría de las cuadras, con el álamo (`tree_3`) de vez en cuando y árboles secos variados;
- un comando para ir al mapa de prueba (`ArgenTruck.Mapa 2`) y volver a donde estaba (`1`), con pantalla de carga.
Después se pasa al mapa real con el mismo algoritmo.

**Decisión:**
- **Modelos** (`Tools/Blender/make_city_models.py` + `city_models.json`):
  - Cada modelo se lleva a su tamaño real (escala pareja hasta un alto elegido, porque llegan de 1 a 9.800 unidades).
  - La fachada queda mirando a +Y en Unreal y el origen en el piso, en el medio del frente.
  - El color de cada cara pasa a colores de vértice (en **sRGB**). En el alfa se marca qué es pared para pintar, de tres
    formas:
    - `auto`: paredes grises;
    - `colored`: colores que cubren al menos el 8 % de la fachada, sin vidrios ni tanques;
    - por nombre de material.
  - Los modelos grises reciben techo de tejas y losa.
  - El farol lleva el origen al pie del poste, la lámpara anotada (1,8 m hacia la calle, a 7,4 m de alto) y la cara de
    abajo marcada para brillar.
  - Los árboles se separan uno por uno si vienen juntos. Los que traen hojas con textura conservan sus texturas; el
    resto (álamo, pinos, grupo) va con colores de vértice.
  - Todo sale a `SourceArt/City/` con `catalog.json` (tamaños, tipo, peso, "lo clara que es la pared").
- **Vereda**: textura nuestra (`Tools/Textures/make_sidewalk.py`):
  - baldosas de 20 cm de 64 panes, 1,6 m por imagen, sin costuras;
  - cada baldosa con un tono propio; a veces cambiada o rajada, con tierra en las juntas;
  - en gris neutro, de modo que los 5 colores son la misma textura teñida (`MI_CitySidewalk_0..4`).
- **Algoritmo de la manzana** (`Tools/GeoPipeline/city_blocks.py`, datos en `city_style.json`), que es el mismo que
  después usará `build_towns.py`:
  - Cordón de 15 x 15 cm con esquinas redondeadas (radio 4 m).
  - Vereda de 3 m (4 m en plazas). **Cada casa tiene su vereda de un color**: en Argentina cada frentista hace la suya.
  - Casas y edificios pegados sobre la línea municipal (entre medianeras), elegidos al azar entre los que entran en lo
    que queda: 70 % casas, 28 % edificios, 2 % especiales (uno por pueblo). Cada uno lleva un color de una paleta de
    16 tonos; los que ya traen colores se repintan la mitad de las veces.
  - En las esquinas, el lado siguiente empieza donde termina el fondo de la última casa.
  - Si no entra ninguna, va un muro de ladrillo (baldío).
  - 3 faroles por lado, a 0,5 m del cordón, con el brazo hacia la calle.
  - Árboles en cazuelas de 0,9 m cada 7 a 11 m, lejos de faroles y esquinas, en el 85 % de las manzanas.
  - Plazas con pasto, diagonales de baldosas, una rueda en el centro y árboles sueltos.
  - Todo sale igual para la misma semilla.
- **Unreal**:
  - `UGeoImportLibrary::BuildCityMeshes` arma el piso: calle, cordón, 5 veredas, lotes, pasto y cazuelas. Las baldosas
    quedan paralelas al cordón (UV girada por manzana) y tiene colisión.
  - `SpawnCityProps` pone casas, faroles y árboles como **instancias** (HISM) en un `ACityProps` por celda.
  - Cada casa lleva en sus datos de instancia el color, cuánto se repinta y la claridad de la pared original. Los lee
    `M_CityBuilding`, que tiñe conservando las sombras de la textura.
  - Datos en `DA_CityCatalog` (modelo → malla) y `DA_CityLights` (horario y luz).
- **Faroles** (`UStreetLightSubsystem`):
  - Cada farol tiene un **retraso propio** de 0 a 12 minutos, como una fotocélula.
  - La lámpara la prende el material `M_CityLamp` con la hora de `MPC_City`, para todos los faroles.
  - Luz de verdad solo en los **40 más cercanos** a la cámara (una pila de focos que se reparte 4 veces por segundo,
    hasta 260 m).
  - Focos hacia abajo de 400 cd, 2900 K y 18 m de alcance, sin sombras.
  - Con sol se atenúan como los faros (D-035): a las 18:30 de verano casi no se notan.
  - Horario: de 19:30 a 6:30 (pedido del usuario, 2026-10-23).
- **Viaje entre mapas** (`UMapTravelSubsystem`, lista en `DefaultGame.ini`):
  - `ArgenTruck.Mapa N` funde a negro, muestra la pantalla de carga y abre el mapa.
  - Al salir de un mapa se guarda su partida, como siempre, así que `1` vuelve a donde quedó el camión.
  - `?Inicio=Ciudad` hace aparecer al jugador en el PlayerStart con esa etiqueta.
  - `?SinPartida` hace que ese mapa ni cargue ni guarde.
  - El guardado se reinicia por mapa (`USaveGameSubsystem::BeginWorld`), porque dura todo el juego.
  - Al llegar viajando, el menú va directo a la pantalla de carga.
- **Errores encontrados al probar**:
  - Materiales de instancias sin "Used with Instanced Static Meshes / Nanite" marcado antes de guardar: jugando se ven
    con el material gris por defecto, sin aviso.
  - Colores de vértice exportados en lineal: se ven oscuros.
  - El asfalto de calles del pack (`M_Asphalt_Master`) sale con charcos en estas mallas: la ciudad usa el de las rutas.

**Revisado con capturas** (`capture_city.sh`: día, 19:00, noche, plaza, vereda de cerca, desde arriba). A las 15:00
alumbran 0 de 24 faroles; a las 19:00 y a las 22:00, los 24. `test_map_travel.sh`: menú → ir a pasear → `ArgenTruck.Mapa 2`
→ el jugador aparece en el PlayerStart "Ciudad" (OK). `verify_project` OK.

**Ajustes del 2026-10-23** (después de ver la primera versión):
- **Faroles a las 19:30.**
- **Lámpara**: no se veía prendida.
  - Ahora se marca toda la parte de abajo de la cabeza.
  - Brillo 150 (antes 30).
- **Luz en las ventanas**:
  - Las ventanas van marcadas con alfa 0,5 en los colores de vértice: por material (`windows` en `city_models.json`:
    DarkGrey, mirror, window) o solas (vidrio oscuro).
  - De noche, `M_CityBuilding` las hace brillar (cálido, `WindowGlow`) en las casas con luz (dato de instancia 5)
    hasta su hora (dato 6, entre las 22:30 y las 2:00).
  - Prenden 8 de cada 10 de las casas que tienen ventanas (`city_style.json`).
  - Los modelos grises (sin colores) y los de paleta (`BUILDING_2`, 3, 6, 8, 9 y 10), donde el vidrio y el marco son
    la misma cara, quedan sin luz por ahora.
- **Casas grises con color**: los modelos que llegaron sin colores (y el hospital) se pintan SIEMPRE con un color de la
  paleta; los que traen colores propios, la mitad de las veces.
- **MPC_City**: el script rehacía sus parámetros en cada corrida y los materiales quedaban apuntando a parámetros que ya no
  existían (grises al abrir de nuevo). Ahora solo agrega los que faltan; probado corriendo el armado dos veces seguidas.
- **Árboles con colisión**: una caja por tronco (los vértices del primer metro, juntados por cercanía; el grupo de
  árboles lleva una por tronco), de hasta 3 m de alto. Se choca con el tronco, no con el follaje.

**Prueba de carga (2026-10-23)**, pedida por el usuario antes de llevarlo a todo el mapa:
- Armado:
  - `build_city_test.py --grid 15`: 225 manzanas en 1,5 x 1,5 km, como el centro de una ciudad de la provincia.
  - Contenido: 7.768 casas de 22 modelos, 2.700 faroles y 4.135 árboles.
  - Va en `L_Proto_CityLoad`, una copia del mapa de prueba (`setup_city.py` con `{"target": "load"}`).
  - Se llega con `ArgenTruck.Mapa 3`.
- Medición: `bench_city.sh`, 8 vistas (calle, 35 m, aérea a 300 m y manejando a 50 km/h; de día y de noche), 6 s cada
  una, dos corridas por etapa. Cuadros/s en esta PC:

  | Vista | Base | Con ajustes |
  |---|---|---|
  | calle, día | 82-89 | 91-92 |
  | 35 m, día | 64-67 | 88-90 |
  | aérea, día | 61-63 | 91 |
  | manejando, día | 83-93 | 88-90 |
  | calle, noche (40 focos) | 76-82 | 88-89 |
  | 35 m, noche | 63-64 | 84-88 |
  | aérea, noche | 60-61 | 86-91 |

- Ajustes:
  - **Árboles**: 3 LOD (100 / 35 / 12 % de triángulos) y corte a 350 m con fundido.
  - **Faroles**: corte a 500 m. El subsistema de luces los agrupa en cuadrados del tamaño del alcance y mira solo los 9
    de alrededor (antes recorría todos: con cientos de miles daría tirones).
  - **Casas y muros**: colisión de caja en vez de su forma (menos física con miles de casas; el farol mantiene su
    forma).
  - Distancias en `DA_CityCatalog` (`TreeCullDistanceM`, `LampCullDistanceM`, `BuildingCullDistanceM`).
- Lectura de los resultados:
  - Lo que más costaba eran los **árboles a la distancia** (vistas abiertas: -35 a -45 %).
  - Con los ajustes, todas las vistas quedan cerca de 90 cuadros/s.
  - Los focos de noche cuestan poco (unos 2-3 cuadros/s).
  - Queda un cuadro lento (45-50 ms) al pasar a la vista aérea de noche (se apagan los 40 focos de golpe); no se repite
    mientras se juega quieto.
- No medido todavía: la carga de celdas con World Partition (en el mapa real); la física de miles de casas (solo
  manejando entre ellas).

**Pendientes:**
- Probarlo jugando.
- **Licencia de los modelos descargados** (`SourceArt/City/README.md`).
- Ventanas de los modelos grises y de paleta.
- Pasarlo a una ciudad real (Junín) y medir jugando, antes de toda la provincia.
- Fondo de los lotes vacío (los modelos tienen 6 a 15 m de fondo y el lote más).
- Ochavas.
- `ArgenTruck.Mapa 1` no se probó por script (la provincia tarda en cargar).
- Pasar el algoritmo a `build_towns.py` y a `L_BuenosAires`.

## D-066 · Junín entero con el sistema de ciudad (y sin campo adentro)
**Fecha:** 2026-10-23 · **Estado:** vigente (armado; pendiente de probar jugando)

**Pedido del usuario:** armar todo Junín con el sistema de D-065 (manzanas, veredas, casas de colores con luz en las
ventanas, faroles, árboles), y que adentro de la ciudad no quede pasto ni cultivo del campo. Solo Junín: no regenerar el
mapa. Antes de la provincia, el usuario lo prueba.

**Causa de los cultivos en Junín:** `build_towns.py` no arma manzanas a menos de 150 m de autopistas y autovías (D-046,
para no poner casas pegadas a la ruta). En Junín la RN 7 y la RN 188 pasan entre cuadras: esas cuadras quedaban sin
manzana. El campo marca "pueblo" solo a 50 m de las manzanas, así que en el resto plantaba cultivos.

**Decisión:**
- **`Tools/GeoPipeline/build_city.py --region <id> --town <nombre>`**, que se corre DESPUÉS de `build_fields.py`:
  - **Manzanas:** las caras que encierran las calles de OSM dentro del círculo de la ciudad, como hace
    `build_towns.py` pero SIN sacar las que están cerca de las rutas.
  - **Plazas:** las manzanas que un parque o plaza de OSM cubre en más de la mitad.
  - **Solo vereda:** las manzanas angostas.
  - Todas se arman con `city_blocks.make_block`, a la altura del suelo + 12 cm.
  - **"La ciudad"** = las manzanas juntas, con sus calles y huecos. Ahí:
    - `fieldzones.png` pasa a zona 4 (pueblo);
    - `fieldmask.png` pasa a 0 (sin surcos);
    - de `fences.json` salen los alambrados de adentro.
  - **`towns_geom_nocity.json`**: lo de `build_towns.py` sin la ciudad (manzanas grises y cajas de casas viejas).
- **`setup_region.py`**:
  - Etapa nueva **`city`**: vuelve a importar la máscara y las zonas del campo, arma el piso (mallas de 1 km) y las
    casas/faroles/árboles (`ACityProps` de 400 m, cargados por partes con World Partition).
  - Todo con la etiqueta **"NoPlants"**: el campo no planta encima.
  - La etapa `towns` usa `towns_geom_nocity.json` si existe.
- Cola **`Tools/BuildQueue/junin.json`**: de la RN 188 solo `towns`, `city` y `field` (4,9 min).

**Junín:**
- 2.115 manzanas: 2.023 con casas, 51 plazas y 41 solo vereda.
- 86.187 casas, edificios y muros.
- 27.192 faroles y 41.863 árboles.
- 27.672 casas con luz en las ventanas.
- Ciudad de 26,5 km².
- En Unreal: 59 mallas de piso y 155.242 instancias en 274 celdas.
- El resto de la RN 188 quedó con sus 17.268 casas viejas (Lincoln y pueblos chicos).

**Medido** (`bench_junin.sh`, Play real en L_BuenosAires, con la partida del usuario respaldada):
- 70-72 cuadros/s de día y 66-72 de noche, desde 35 m, a 300 m y por una calle del centro.
- La vista "calle" quedó tapada por el camión (el script lleva al jugador al lugar de la cámara y el jugador estaba
  manejando): esa medición no vale.
- Fotos: ciudad de colores con plazas y sin cultivos adentro; de noche, faroles y ventanas en toda la ciudad.

**Pendientes:**
- Probarlo jugando.
- Las calles de los pueblos usan `MI_Region_Street` (asfalto de calles del pack), que de noche se ve algo mojado: se
  puede cambiar por el de las rutas sin regenerar.
- Pasar el sistema a las otras ciudades después de la prueba.

## D-067 · Toda la provincia con el sistema de ciudad, rutas despejadas, banquina con pasto y campo nuevo
**Fecha:** 2026-10-23 · **Estado:** vigente (armado; pendiente de probar jugando)

**Pedido del usuario** (después de ver Junín):
1. Calles de pueblos y ciudades con el mismo asfalto de la manzana de prueba.
2. **Al lado de la ruta NUNCA edificios**: 2 cuadras sin nada, aunque OSM diga otra cosa (andando por la ruta no tiene
   que haber edificios pegados).
3. Banquina más ancha en todas las rutas (unos 3 m por lado), con la textura de pasto de abajo y encima el pasto corto
   del usuario (`grass_low`), más el pasto alto (`grass_tall`) esparcido en grupos al azar.
4. Los cultivos del usuario (`Saved/Previews/Fields`) en vez de los de hoy, fáciles de ver, y también lotes vacíos de
   color (amarillo, verde, marrón: ya trabajados).
5. Los árboles lejos de la ruta: los mismos de la ciudad, más densos, cerca y lejos.
6. Con todo esto, todos los pueblos y ciudades.

**Decisión:**
1. **Asfalto de las calles:** `MI_Region_Street` ahora tiene de base `MI_Asphalt_Raw` (el de las rutas, el de la manzana
   de prueba) en `setup_region_materials.py`. Cambia todas las calles sin regenerar.
2. **Rutas despejadas:** `build_city.py` no arma manzanas a menos de `route_clear_m` = 200 m (`city_style.json`) del eje
   de una ruta.
   - Ruta = motorway/trunk/primary, cualquier camino con número RN/RP o que se llama "Ruta..." (la vieja RN 8 es
     "Ex-Ruta Nacional 8", primaria sin número: Fontezuela quedaba pegada), mirando las rutas de TODAS las regiones.
   - La franja queda adentro del pueblo para el campo (zona 4): pasto liso, sin cultivos.
   - `build_city.py` arma TODOS los pueblos de la región (`towns.json`: cada pueblo lo arma una sola región).
3. **Banquina:**
   - `build_roadside.py` saca la línea del medio de la franja de 3 m a cada lado de la calzada, a medio ancho
     (`road_profiles.json`) + 1,5 m, en todos los caminos que no son calles de pueblo, sin puentes ni túneles y fuera de
     las ciudades. Sale a `roadside.json`.
   - `field_tools.prepare_region` la importa al mapa de zonas (`UFieldZoneMap::Shoulders`, con índice por cuadrados de
     100 m).
   - `AFieldDressing::BuildShoulders` la planta en las baldosas de yuyos, siempre igual (sorteo fijo por tramo):
     pasto corto cada 0,8 m, 3 a lo ancho, y grupos de 3 a 8 matas de pasto alto (~40 por km).
   - Datos en `DA_FieldDressing` (`ShoulderGrass`/`ShoulderTall`, espaciado, ancho, grupos).
   - **Nunca sobre el asfalto** (el usuario mostró pasto arriba de una autovía, `evidence_grass1/2`): en las autovías
     cada mano es un camino aparte y la banquina de adentro caía sobre la otra mano. `build_roadside.py` saca todo tramo
     con calzada (de cualquier camino) a menos de 1,45 m de su línea del medio: cada mano queda con banquina solo afuera;
     en el cantero ancho sí hay pasto. Ejemplo: RN 7 -> 136 km sacados; RN 9 -> 264 km.
   - **Sobre el talud**: en las rutas en terraplén (RN 8, RN 7) el pasto quedaba enterrado (la grilla de alturas cada
     10 m no sigue el talud). Cada tramo lleva ahora el alto de la calzada y del campo de su camino y de qué lado está el
     campo (`UFieldZoneMap::ShoulderZ`); cada mata va a alto de calzada − distancia al borde / 3, sin bajar del campo.
   - Solo se saca la banquina a menos de 5 m de una MANZANA (`city.json` guarda los contornos): en el corredor despejado
     de 200 m junto a la ruta (que es "ciudad" para el campo, sin cultivos) sí hay banquina.
   - `reimport_roadside.py` vuelve a cargar las banquinas en los mapas de zonas sin rearmar nada.
   - Pasto (`make_field_crops.py`, `SM_Road_GrassLow`/`Tall`): a su tamaño real, corto simplificado a 1.200
     triángulos, normales hacia arriba (las briznas verticales salían negras), 3 LOD.
4. **Cultivos:** `make_field_crops.py` lleva cada modelo del usuario al formato de siempre (tramo de 4 m, colores por
   altura, tarjeta de lejos):
   - maíz (2,4 m, verde) y trigo (1 m, dorado), que reemplazan a los de antes;
   - recién sembrado (tierra con brotes) y arado (surcos), nuevos.

   Tipos de lote (`field_tools.KINDS`): maíz, trigo, recién sembrado, arado, potrero (verde), rastrojo (amarillo) y
   barbecho (marrón). Soja, girasol y colza quedan importados pero no se siembran.
5. **Montes:** los árboles de la ciudad (común, álamo, normales, pinos, secos, grupo) más arbustos, 10 grupos por km² (antes
   4) de 12 a 30 plantas en 30 m. `field_tools.apply_design` escribe el diseño del campo en `DA_FieldDressing` en cada
   armado: el diseño vive en el código.
6. **Errores encontrados:**
   - `M_Field_Foliage` no estaba marcado para instancias: jugando se veía gris. Lo arregla `ensure_instanced`.
   - Cada reimportación de un cultivo sumaba una ranura de material (el maíz tenía 50).
   - El mapa de zonas de la RN 9 (213 Mpx) pasaba el límite de PIL.
   - El armador retoma: para repetir una cola hay que borrar `Saved/BuildQueue/<cola>.state.json`.
   - `prepare_region` guardaba el mapa de zonas ANTES de sumarle las banquinas: en la primera vuelta de la provincia
     no quedaron (en la RN 8 no había pasto). Corregido y rearmado.

**Números:**

| Región | Pueblos | Manzanas | Casas | Faroles | Árboles | Sacadas por ruta |
|---|---|---|---|---|---|---|
| RN 188 | 6 | 2.218 | 91.461 | 27.921 | 45.028 | 539 |
| RN 8 | 26 | 4.639 | 200.535 | 59.478 | 98.597 | 1.422 |
| RN 8 norte | 4 | 592 | 25.794 | 6.999 | 13.197 | 25 |
| RN 188 norte | 13 | 1.891 | 77.692 | 23.472 | 38.497 | 397 |
| RN 188 oeste | 5 | 794 | 34.684 | 9.234 | 18.688 | 47 |
| RN 7 | 13 | 3.008 | 132.293 | 37.347 | 65.800 | 386 |
| RN 7 oeste | 6 | 497 | 21.761 | 5.751 | 11.561 | 13 |
| RN 9 | 23 | 6.821 | 273.760 | 87.261 | 130.301 | 1.212 |
| RN 12 | 0 | 0 | 0 | 0 | 0 | 0 |

Banquina: 13.815 tramos (265 km) en la RN 188, 1.317 km en la RN 8, 1.500 km en la RN 9.

**Revisado en la RN 188** (`capture_rural.sh`: ruta en el campo, banquina, lotes desde 30 m, entrada a Junín):
- banquina verde con matas de pasto alto;
- lotes con los cultivos nuevos;
- sin edificios en los 200 m de la ruta;
- 64-83 cuadros/s.

**Revisado después de las correcciones** (`capture_rural.sh` RN 7 y RN 8, con vista de autovía desde arriba):
- banquina con pasto corto y alto sobre el talud;
- nada de pasto sobre el asfalto (tampoco en la autovía);
- Fontezuela (RN 8) ya no queda pegada a la ruta;
- 76-87 cuadros/s.

**Pendiente:** probarlo jugando; postes de luz (`Saved/Previews/Route/pole.obj`, no pedido todavía).

## D-068 · Acoplado cerealero de 4 ejes desde el modelo del usuario, con colores por unidad y nombre en la lona
**Fecha:** 2026-10-23 · **Estado:** armado en Unreal y revisado con capturas (Simulate, `capture_trailer_showroom.py`: 11/11 con tren delantero y su color); pendiente de probar jugando

**Pedido del usuario**: empezar "un sistema para los camiones" por el ACOPLADO: usar de base la carrocería que
trajo (`Saved/Previews/Vehicles/modelos_a_crear/acoplado/carroceria.fbx`) y las ruedas (`wheels_trailer.fbx`),
parecido a las fotos de referencia (cerealeros con barandas altas y lona), 16 cubiertas (duales), luces propias,
varias combinaciones de colores carrocería/lona y un TEXTO modificable (el nombre que elija el jugador) a los
costados y atrás de la lona. Mostrarlos en un playón del mapa de prueba 2 para inspeccionarlos.

**Modelo** (`Tools/Blender/make_acoplado_cerealero.py`; las piezas del usuario copiadas a
`SourceArt/Vehicles/Trailers/AcopladoCerealero/Source/`):
- la carrocería del usuario es una caja de camión brasileño de 6,1 x 2,1 m (barandas de 0,57 m, lona alta); se la
  lleva a medida de acoplado: 8,6 x 2,5 m, barandas de 1,16 m (1,39 a 2,55 m) y la lona BAJA (faldón a 2,20 m,
  techo a 2,90 m: pedido del usuario, la del modelo era casi una caja). Las texturas del modelo no vinieron: los
  colores los ponemos nosotros;
- 4 EJES y 16 cubiertas (como el cerealero blanco de las fotos): tren delantero de 2 ejes (1,30 m entre ejes, el
  plato al medio) y tándem atrás de 2 ejes (-5,25 / -6,55 m); duales en todos;
- ruedas: la cubierta lisa de ruta "DeliTire" (las otras dos del archivo tienen tacos de todoterreno) con la llanta
  de 10 bulones "disc_old", llevadas a 1,018 x 0,28 m (9.00-20, como el 1114);
- lo que el modelo no trae se arma por código: chasis, plato, lanza en A (bisagra a 1,30 m, ojo a 2,85 m),
  elásticos, guardabarros y barreros, protecciones laterales, auxilio y cajón;
- 110.000 + 30.000 triángulos (caja + tren delantero), dos mallas con el mismo origen como el de 3 ejes (D-057).
  El de 3 ejes (`BP_Acoplado`) no se toca hasta que el nuevo esté validado.

**Colores por unidad**: `FTrailerPaint` (fila de `DT_TrailerPaints`, CSV en `SourceArt/Data/Vehicles/`, 11
combinaciones). Jugando, `ATrailerVehicle::ApplyLook` crea un material dinámico en cada ranura pintable de la caja y
del tren delantero (`PaintMaterials`: M_Body -> `M_TrailerPaint_Body`, M_BodyTrim -> `MI_TrailerPaint_Trim` = barandas
x 0,7, M_Tarp -> `M_TrailerPaint_Tarp`) y le pone el color (`PaintColor`). Cada acoplado elige su fila con `PaintId`
(en el mapa o con `SetLook`). En el EDITOR (sin jugar) se ven los colores del FBX (rojo y azul): así el mapa no guarda
materiales sueltos. Se probó primero con Custom Primitive Data (sin materiales dinámicos): en una malla CON ESQUELETO
el material no lo leyó (los datos estaban en la malla y se seguía viendo el color de fábrica); y cambiar el material
de una ranura de la SkeletalMesh por Python (`materials`) no quedó guardado. Por eso el BP dice qué material va en
cada ranura y lo pone el C++.

**Nombre en la lona**: `OwnerText` y tres `UTextRenderComponent` (izquierda, derecha y atrás) que el script del
modelo ubica sobre la faja derecha de la lona (`text` del points.json); un nombre que no entra se achica
(`SideTextMaxWidth` 7,6 m, `BackTextMaxWidth` 2,2 m). Por ahora "TRANSPORTE ARGENTRUCK"; a futuro, el del jugador.
Pendiente: el mismo texto en la lona del camión.

**Luces**: `DA_Lights_AcopladoCerealero` (setup_vehicle_lights.py): las de atrás se prenden en los 8 faros redondos
que trae el modelo (ámbar = guiño, rojos = posición/freno), marcha atrás, gálibo y laterales.

**Playón** (`setup_trailer_showroom.py`): en L_Proto_Depot ("ArgenTruck.Mapa 2"), al sur de la ruta frente a la
manzana de la ciudad: losa de 80 x 105 m y los 11 acoplados en fila cada 6 m, mirando a la ruta, con un cartel con
número y colores.

**Para regenerar**: `blender.sh make_acoplado_cerealero.py` y `Tools/Scripts/rebuild_acoplado_cerealero.sh [--reset]`;
capturas: `editor_python.sh capture_trailer_showroom.py --gui-tick` (Saved/Screenshots/Showroom).
**Sin probar todavía**: engancharlo al 1114 y manejarlo (la lanza es más larga: ojo a 2,85 m del plato), luces de noche
enganchado, y que el texto se lea bien de cerca jugando.
**Licencia** de los dos modelos del usuario: PENDIENTE de confirmar (de dónde salieron y si permiten uso comercial).

## D-069 · Nueva partida: empresa, ciudad de origen, camión usado y cinemática

**Fecha**: 2026-10-24 · **Rama**: `fase-8/nueva-partida` · **Pedido del usuario**: empezar con la historia. El menú
tiene siempre "Nueva partida" (debajo de "Ir a pasear"). Antes de la cinemática se pregunta el nombre de la empresa,
la ciudad de origen (con un garage de regalo) y se muestra el camión de arranque (usado, 650.000 km, con caja
cerealera y acoplado cerealero). "Continuar" guarda todo y pasa a la cinemática (un video que hará el usuario; por
ahora el texto "Aquí va el video" durante 10 s) y después a la escena principal, en el garage elegido. Por ahora se
empieza siempre en Junín.

**Cómo funciona**:
- Pantallas nuevas en `UFrontEndComponent` (D-064): `NewGame` (4) y `Intro` (5). La de Nueva partida es Slate
  (`SFrontEndWidget_NewGame.cpp`), con el juego en pausa y el camión de fondo como el menú: nombre de la empresa
  (obligatorio, hasta 40 letras; Enter = Continuar), lista de ciudades (las que no están listas dicen "Próximamente"
  y no se pueden elegir) y la tarjeta del camión. Si ya hay una partida en ese mapa, avisa que queda de respaldo.
  ESC (F10 en el editor) vuelve al menú.
- Lo elegido se aplica recién al terminar la cinemática (hasta ahí la partida actual sigue intacta). Espacio, Enter o
  ESC la saltean (después de medio segundo, para que no se saltee con la misma tecla que confirmó).
- `USaveGameSubsystem::StartNewGame` copia la partida de ese mapa a `Saved/SaveGames/Respaldos/<slot>_<fecha>.sav`,
  la borra y deja de guardar en el mapa actual (si no, al cerrarse el mapa el PlayerController volvía a escribir la
  vieja). Después se abre el mapa de la ciudad con la pantalla de carga (`UMapTravelSubsystem::TravelTo`, ahora con
  opciones extra: `?Inicio=<PlayerStart>` si la ciudad tiene uno). Al llegar, `LoadGame` ve la partida pedida y en vez
  de cargar llama a `ApplyNewGame`: plata inicial, trabajos de cero (`UJobSubsystem::ResetForNewGame`; la plata y los
  trabajos viven en la GameInstance y si no seguían de la partida anterior), cuentakilómetros del camión, empresa, y
  guarda enseguida.
- Partida versión 9: `CompanyName`, `StartCityId` y `TruckOdometerKm`. El camión tiene cuentakilómetros
  (`ATruckVehicle::GetOdometerKm`, suma velocidad x tiempo cada cuadro).
- El menú muestra la empresa arriba de la plata (abajo a la derecha).

**Datos** (regla 6): `DA_NewGame` (`UNewGameSpec`, `Core/NewGameSpec.h`), armado por `setup_new_game.py` y referenciado
desde `DA_MenuStyle.NewGame` (sin él no aparece el botón). Largo del nombre, camión (nombre, descripción, km), plata
inicial, duración y texto de la cinemática y, desde D-071, el catálogo de galpones (las ciudades) y la ciudad marcada al
abrir. **Cambios de D-071**: la plata inicial pasó a $2.000.000; la lista de ciudades son los galpones de Buenos Aires;
el botón grande del menú es "Continuar" (la partida guardada) y sin partida guardada está apagado; el chofer, el camión y
el acoplado aparecen en el galpón (ver D-071).

**Sin marca** (regla 7; y la pantalla inicial dice "las marcas y vehículos del juego son ficticios"): el camión se
llama "Camión 619", sin el nombre del fabricante. El que se ve de fondo sigue siendo el 1114 (D-057) hasta que haya
modelo del 619.

**Prueba**: `Tools/Scripts/capture_newgame.sh` (Play real: menú -> Nueva partida -> cinemática -> carga -> jugando ->
menú; respalda y devuelve la partida del usuario y borra los respaldos que crea). 2026-10-24: 6/6 pasos, partida nueva
guardada con la empresa, $0 y el camión en 650.000 km; capturas en `Saved/Screenshots/NewGame/`. Pendiente de probar
jugando.

**Pendiente / siguiente**: el video (cuando lo tenga el usuario: reproducirlo con Media Framework en la pantalla
`Intro`); el galpón en Junín; el nombre de la empresa en la lona del acoplado (`OwnerText`, D-068) y en la carta de
porte (D-036); la lista de partidas guardadas (D-064 parte B) para volver a una de las de Respaldos.


## D-070 · El galpón (sede) del jugador: modelo del usuario, de ejemplo en el mapa de prueba

**Fecha**: 2026-10-24 · Hecho por el usuario con otra sesión: `Tools/Blender/make_galpon.py` (galpón de 30 x 24 m con arco,
oficina roja, frente abierto de 22 m; camión destrozado, acoplado sobre tambores, tambor y cubierta) y
`Tools/EditorPython/setup_galpon.py` (material `M_Abandoned` calculado, mallas con colisión por cajas, y el lugar de
ejemplo —playón de 70 x 65 m con alambrado, cubiertas, tambores y matas— en L_Proto_Depot, "ArgenTruck.Mapa 2"). Las mallas
quedan en `Content/ArgenTruck/World/Places/Galpon/`. D-071 lo usa como el galpón de cada pueblo.

## D-071 · Un galpón en cada pueblo: arranque, compra y menú "Garages"

**Fecha**: 2026-10-24 · **Rama**: `fase-8/nueva-partida` · **Pedido del usuario**: poner el galpón (D-070) en cada ciudad,
bien conectado a una calle, sin regenerar nada más y desde el script de generación de ciudades; que la lista de ciudades de
"Nueva partida" sean todas las de Buenos Aires con galpón; que se arranque en el galpón elegido (chofer parado, camión en el
playón, acoplado SIN enganchar adentro del galpón); que los demás galpones tengan un cartel de venta, se puedan comprar (suma
lugar para 3 camiones, se ve en "Garages" del menú) y que el propio no se pueda vender; que "Continuar" vaya siempre a la
última partida guardada y sin partida guardada no se pueda; y $2.000.000 de arranque.

**Dónde va cada galpón** (`Tools/GeoPipeline/build_garages.py`, medidas y precios en `garage_style.json`; lo llama
`build_city.py` al final): para cada pueblo de `city.json` se recorren las calles (no las rutas) cada 15 m, de los dos lados,
y en cada punto se prueba el lugar de 100 x 88 m con el portón a 6 m del borde de la calzada y el frente mirando a la calle.
Se descarta si pisa la ciudad (afuera: como los galpones de camiones), una manzana, una calzada, agua, una estación de
servicio u otro galpón, si queda a menos de 200 m de una ruta (D-067) o si el suelo varía más de 1,5 m. Si en un pueblo chico no
queda lugar afuera, se acepta la orilla de la ciudad (sin manzanas). De los 6 lugares más cerca del centro se sortea uno
(semilla = nombre: siempre el mismo). Salida: `SourceArt/Geo/<región>/garages.json` (x, y, z, giro, calle, precio) y
`preview_garages.png`; el campo no planta ni pone alambrados adentro (`patch_fields`, como la ciudad). Precio según los
habitantes ($15 M hasta 5.000, $25 M hasta 30.000, $40 M hasta 100.000, $60 M más). Resultado: **96 galpones, uno por pueblo de
las 8 regiones con ciudad** (94 en Buenos Aires y 2 de Santa Fe por el límite; Junín $60 M, Lincoln $25 M). RN 12 no tiene
pueblos.

**En Unreal**: etapa `garages` de `setup_region.py` (cola `Tools/BuildQueue/galpones.json`, ~9 min: solo galpones, sin rehacer
ciudad ni campo): un `AGarage` por lugar (`World/Garage/Garage.h`) en `Regions/<id>/Garages`, el catálogo `DA_Garages`
(`UGarageCatalog`: Id, pueblo, provincia, precio, lugar en el mundo) y la limpieza de los alambrados del campo que ya
estaban adentro (`GeoImportLibrary::RemoveInstancesInBoxes`). Todos los galpones comparten `DA_GarageLayout`
(`setup_garages.py`, copia del lugar de ejemplo de D-070: partes como instancias —galpón, pisos, alambrado, cubiertas, tambores,
camión destrozado, matas—, manchas de aceite, la entrada de tierra hasta la calle, el cartel y dónde se ubica cada cosa al
empezar). El Id lleva el nombre del pueblo con tilde ("Garage_Junín").

**Partida nueva** (`USaveGameSubsystem::ApplyNewGame`/`TryPlaceNewGame`): se pone la plata ($2.000.000), los trabajos de cero y
los galpones propios ({el elegido}); el chofer va al galpón en el aire; cuando el mapa de alrededor cargó y el galpón está en el
mundo, el camión va al playón (26 m del centro, paralelo al frente), el acoplado SUELTO adentro del galpón y el chofer parado
al lado mirando al camión (cada uno apoyado en el suelo con un rayo); se guarda. La pantalla de carga espera a que termine
("Abriendo tu galpón...").

**Comprar** (`UGarageSubsystem`, `AGarage`): el cartel "SE VENDE / precio / Galpón · 3 camiones" está afuera del alambrado, al
lado del portón, de frente a la calle. Mirando la chapa: "Comprar el galpón de Lincoln ($ 25.000.000)" y F. Sin plata: "Te
faltan $...". Con plata: se descuenta, desaparece el cartel, aparece en "Garages" y se guarda enseguida. No hay vender y se
pueden comprar todos. La partida (versión 10) guarda `HomeGarageId` y `OwnedGarages`.

**Menú**: "Continuar" (antes "Ir a pasear") carga la partida guardada y está apagado sin partida guardada o recién empezada;
"Garages" lista los galpones del jugador (el de arranque dice GALPÓN INICIAL) con el lugar para camiones; Nueva partida lista las
ciudades de Buenos Aires con buscador.

**Prueba**: `Tools/Scripts/capture_newgame.sh` (Play real, respaldando la partida): menú -> Nueva partida -> Junín -> cinemática ->
carga -> jugando (plata $2.000.000, camión 650.000 km a 26 m del galpón, acoplado a 4,5 m sin enganchar, chofer a 32 m) ->
Garages -> viaje a Lincoln -> cartel -> comprar: sin plata no deja, con plata sí (quedan $7.000.000 de $32 M - $25 M) y el
galpón pasa a ser propio. Capturas en `Saved/Screenshots/NewGame/` (revisadas: formulario, cartel de frente, cartel que
desaparece, sección Garages). Pendiente de probar jugando.

**Pendiente / no hecho todavía**: los "3 camiones más" son solo el número (todavía no hay flota ni camiones para comprar ni
guardar dentro: llega con el sistema de camiones); el nombre de la empresa en el cartel o el galpón; luz y puerta del galpón; los 2 galpones
de Santa Fe no aparecen en la lista (la provincia de arranque es Buenos Aires); el estado de los galpones no se muestra en el
mapa M. Un pueblo con el galpón a más de 1 km del centro (Junín: 1,8 km, sobre Nihuil): el sorteo prefiere los más cercanos al
centro que cumplan todo, y en Junín la ciudad es enorme.
