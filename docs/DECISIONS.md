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
