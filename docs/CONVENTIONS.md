# Convenciones

Reglas para que el proyecto se mantenga ordenado a medida que crece. Si una regla estorba,
se cambia acá (y se registra en [DECISIONS.md](DECISIONS.md)), no se ignora en silencio.

## Idioma

| Qué | Idioma |
|---|---|
| Identificadores C++ y Blueprint (clases, funciones, variables, assets) | Inglés |
| Comentarios, documentación, mensajes de commit | Español |
| Texto visible para el jugador | Español rioplatense, siempre como `FText` localizable |

Motivo: la API de Unreal está en inglés y mezclar idiomas en identificadores vuelve el código
difícil de leer; la documentación y la intención del diseño se escriben en el idioma del equipo.

## Carpetas de contenido

- **Todo el contenido propio vive en `/Game/ArgenTruck/`.** Los paquetes de terceros (Fab,
  Marketplace, plantillas de Epic) quedan en la raíz de `/Game/` con su carpeta original,
  por ejemplo `/Game/Characters/Mannequins` o `/Game/LevelPrototyping`.
- Los assets se agrupan **por dominio**, no por tipo: los materiales de un camión van en
  `Vehicles/Trucks/<Modelo>/`, no en `Materials/`.
- `Materials/`, `Audio/` y `Data/` contienen solo lo **compartido** entre dominios
  (materiales maestros, funciones, mezclas de sonido, tablas globales).
- Un asset de un modelo concreto lleva su propia subcarpeta:
  `Vehicles/Trucks/<Modelo>/{Meshes,Materials,Textures,Audio}`.
- `Content/Developers/<usuario>/` es para pruebas personales y **no se versiona**.
- Las carpetas vacías tienen un `.gitkeep` para que Git las conserve; Unreal lo ignora.

## Nombres de assets

Formato: `Prefijo_NombreBase_Variante_Sufijo`, en PascalCase, sin espacios ni tildes.

| Tipo | Prefijo | Ejemplo |
|---|---|---|
| Blueprint (actor, componente, etc.) | `BP_` | `BP_DriverCharacter` |
| Blueprint Interface | `BPI_` | `BPI_Interactable` |
| Blueprint Function Library | `BPFL_` | `BPFL_Units` |
| Widget (UMG) | `WBP_` | `WBP_Dashboard` |
| Animation Blueprint | `ABP_` | `ABP_Driver` |
| Animation Montage | `AM_` | `AM_EnterCab` |
| Animation Sequence | `A_` | `A_Driver_SitIdle` |
| Blend Space | `BS_` | `BS_Driver_Locomotion` |
| Skeletal Mesh / Skeleton | `SKM_` / `SK_` | `SKM_Driver` |
| Static Mesh | `SM_` | `SM_Truck_Cab` |
| Material / Instance / Function | `M_` / `MI_` / `MF_` | `MI_Truck_Paint_Red` |
| Textura | `T_` + sufijo de canal | `T_Truck_Cab_D`, `_N`, `_ORM`, `_E` |
| Physical Material | `PM_` | `PM_Asphalt` |
| Physics Asset | `PHYS_` | `PHYS_TruckMule` |
| Input Action / Mapping Context | `IA_` / `IMC_` | `IA_Interact`, `IMC_Vehicle` |
| Data Asset | `DA_` | `DA_Truck_Generic6x2` |
| Data Table / Struct / Enum | `DT_` / `F` (C++) o `S_` (BP) / `E_` (BP) | `DT_CargoTypes` |
| Curva | `Curve_` | `Curve_Engine_Torque_Generic` |
| Sound Wave / Cue / MetaSound | `S_` / `SC_` / `MS_` | `MS_Engine_Diesel` |
| Niagara System | `NS_` | `NS_ExhaustSmoke` |
| Mapa (nivel) | `L_` | `L_Proto_Depot`, `L_Test_Transmission` |

Mapas: `Maps/Prototype/` (escenarios jugables provisorios), `Maps/Tests/` (un mapa por
sistema para pruebas aisladas y funcionales), `Maps/Regions/` (mundo real del juego).

## C++

- Seguir el [Coding Standard de Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/epic-cplusplus-coding-standard-for-unreal-engine):
  prefijos `A`/`U`/`F`/`I`/`E`/`T`, PascalCase, `b` para booleanos, tabulaciones.
- **Formato automático:** `.clang-format` en la raíz (estilo Epic: llaves Allman, tabulaciones,
  sin límite de columnas, includes sin reordenar porque `X.generated.h` debe ir último).
  VS Code formatea al guardar solo las líneas modificadas. Para formatear un archivo entero:
  *Shift+Alt+F*. No se usa `clang-tidy`: desde WSL tarda ~2 min por archivo y da falsos
  positivos con los macros del motor.
- **Sin prefijo de proyecto** en clases nuevas: `ATruckVehicle`, `UInteractionComponent`,
  `IInteractable`. Si un nombre choca con el motor o un plugin, se califica con el dominio
  (`UTruckTransmissionComponent`). Las tres clases heredadas de la plantilla conservan el
  prefijo `ArgenTruck` (`AArgenTruckGameMode`, etc.) porque renombrarlas rompe Blueprints.
- Un dominio = una carpeta dentro de `Source/ArgenTruck/`. Los includes del proyecto llevan
  la ruta del dominio: `#include "Vehicles/TruckVehicle.h"`.
- Nada de rutas a assets escritas en C++ (`ConstructorHelpers`, strings `/Game/...`): las
  referencias a contenido se asignan en el Blueprint hijo o en un Data Asset.
- Valores de diseño (masas, relaciones de caja, precios) **nunca** como literales en el
  código: van en Data Assets, Data Tables o curvas.
- Logging: categoría `LogArgenTruck` (declarada en `ArgenTruck.h`) o una por dominio cuando
  el volumen lo justifique (`LogTruckVehicle`).
- Exponer a Blueprint solo lo que el diseño necesita ajustar o usar (`EditDefaultsOnly`,
  `BlueprintReadOnly` por defecto; `BlueprintReadWrite` solo con motivo).

## Blueprints

- Un Blueprint por responsabilidad; si un grafo no entra en pantalla, se divide en funciones
  o se lleva lógica a un componente.
- Variables con categoría (`Config`, `State`, `Components`) y descripción.
- Lógica pesada por tick o cálculos de simulación → C++.
- Los BP hijos de clases C++ solo configuran: mallas, sonidos, valores, referencias.

## Arte fuente

- Los archivos de origen (FBX, y en el futuro .blend o texturas en alta) van en
  `SourceArt/<dominio>/...`, reflejando la carpeta de destino en `Content/ArgenTruck/`.
  Ejemplo: `SourceArt/Vehicles/Trucks/Mule/SKM_TruckMule.fbx` → `Vehicles/Trucks/Mule/`.
- Si un asset se genera por script (Blender o Python del editor), el script es la fuente de
  verdad y vive en `Tools/`; el archivo generado se versiona igual para no exigir Blender.

## Git

- Rama principal: `main`. Trabajo en ramas `fase-N/<tema>` (ej. `fase-1/interaccion`) y merge
  a `main` cuando la etapa está validada.
- Mensajes de commit en español, en imperativo: `Agrega sistema de interacción`.
- Los binarios (`.uasset`, `.umap`, texturas, audio, modelos) van por Git LFS según
  `.gitattributes`. No se usa bloqueo de archivos (ver DECISIONS.md, D-005).
- Antes de commitear assets movidos o renombrados: corregir redirectores
  (Content Browser → clic derecho en la carpeta → *Fix Up Redirectors*) o correr
  `Tools/EditorPython/verify_project.py`.
