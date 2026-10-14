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
  generado por script (`create_proto_truck.py`) para que sea reproducible.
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
