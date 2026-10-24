# Arquitectura

Estado actual y dirección prevista. Lo marcado como *(previsto)* todavía no existe: se crea
cuando una fase lo necesita, no antes.

## Principios

1. **C++ para el núcleo, Blueprint para la configuración.** Sistemas con estado, reglas o
   cálculo por frame (interacción, posesión, motor, transmisión, economía) se escriben en
   C++ y se exponen a Blueprint. Los Blueprints hijos asignan mallas, sonidos y valores.
2. **Datos fuera del código.** Todo valor de diseño vive en Data Assets, Data Tables o
   curvas. Un camión nuevo = assets de datos nuevos, no código nuevo.
3. **Composición.** Interfaces para contratos comunes (`IInteractable`), componentes para
   comportamiento reutilizable (`UInteractionComponent`), actores para entidades del mundo.
4. **Identificadores estables.** Los objetos de juego que se guardan o se referencian entre
   sistemas (cargas, empresas, depósitos, modelos de camión) se identifican por
   `FPrimaryAssetId` o `FGameplayTag`, nunca por nombre visible ni por ruta de asset.
5. **Independencia del proveedor de mapas.** El mundo se construye con contenido propio. Un
   futuro importador de datos geográficos será un módulo de editor separado que produce
   assets propios; el juego nunca depende del formato de origen (ver VISION.md §12).
6. **Lógica testeable separada de los actores.** Cálculos puros (relaciones de caja, par,
   consumo, tarifas) en funciones o structs sin dependencias de mundo, para poder probarlos
   con Automation Tests sin abrir un mapa.

## Módulos de código

Hoy hay **un único módulo de juego**, `ArgenTruck` (`Source/ArgenTruck/`). Dividir en más
módulos tiene costo (dependencias explícitas, exportaciones) y hoy no aporta.

Se crea un módulo nuevo solo cuando haya un motivo concreto:

| Módulo *(previsto)* | Cuándo | Para qué |
|---|---|---|
| `ArgenTruckEditor` ✅ (existe desde la Fase 2.2) | Primera herramienta de editor en C++ | `UVehicleSetupLibrary`; a futuro importadores, validadores de datos, utilidades de mapa. Tipo `Editor`, nunca se empaqueta. |
| `ArgenTruckVehicles` | Si la simulación del vehículo crece lo suficiente como para justificar aislarla y compilarla aparte | Motor, transmisión, frenos, remolque. |

## Código fuente (`Source/ArgenTruck/`)

```
ArgenTruck.h / .cpp        Módulo y categoría de log LogArgenTruck
Core/                      GameMode, PlayerController, (previsto) GameInstance, ajustes
Characters/                Personaje a pie (conductor)
Interaction/               IInteractable (interfaz), UInteractionComponent (rayo desde los ojos)
Vehicles/      (Fase 1-2)  ATruckVehicle (pawn del camión); Fase 2: Engine/, Transmission/, Brakes/; Trailer/ (Fase 3)
Gameplay/      (Fase 4+)   Jobs/, Cargo/, Economy/, Needs/, Weather/, Traffic/, Documentation/
UI/                        AArgenTruckHUD (HUD en Canvas: del jugador con íconos, ArgenTruckHUD_Player.cpp, F1; de desarrollo,
                           `ArgenTruck.HudDev 1`; contador de FPS `ArgenTruck.FPS`), UHudStyle (DA_HUDStyle; D-063)
                           Menu/: UFrontEndComponent (en el PlayerController: pantalla inicial, menú con ESC/F10, carga,
                           fundidos, pausa), SFrontEndWidget (Slate), AMenuCameraRig (cámara del menú), UMenuStyle
                           (DA_MenuStyle) + FLoadingTipRow (DT_LoadingTips) (D-064); Nueva partida y cinemática en
                           SFrontEndWidget_NewGame.cpp, datos en UNewGameSpec (Core/NewGameSpec.h, DA_NewGame) (D-069)
World/Garage/              AGarage (galpón de un pueblo con su cartel de venta y la compra con F), UGarageLayout (DA_GarageLayout:
                           cómo es un galpón), UGarageCatalog (DA_Garages: los 96 galpones) (D-071); Gameplay/Economy/GarageSubsystem:
                           cuáles son del jugador (se guardan en la partida)
World/City/                UCityCatalog (DA_CityCatalog: modelo -> malla), UCityLightsSpec (DA_CityLights), ACityProps
                           (casas/faroles/árboles de una celda, en instancias con color propio), UStreetLightSubsystem
                           (faroles de noche: hora a MPC_City y focos en los más cercanos) (D-065)
Core/MapTravelSubsystem    ArgenTruck.Mapa N (lista en DefaultGame.ini; "?Inicio=", "?SinPartida") (D-065)
```

Hoy existen `Core/` y `Characters/` con las clases heredadas de la plantilla Third Person:

| Clase | Rol actual | Plan |
|---|---|---|
| `AArgenTruckGameMode` | GameMode base; define `HUDClass = AArgenTruckHUD` (el BP usa `BP_ArgenTruckHUD`, con `DA_HUDStyle`) | Se mantiene. |
| `AArgenTruckPlayerController` | Contextos de input a pie / vehículo; `EnterVehicle` / `ExitVehicle` (posesión, ocultar y sentar al personaje, bajada segura); avisos breves para el HUD | Sin soporte táctil. |
| `AArgenTruckCharacter` | Conductor a pie en primera persona (`FirstPersonCamera`, sin salto) | Fase 1: suma la interacción. |
| `UJobSubsystem` / `AJobBoard` (`Gameplay/Jobs/`) | Trabajo en curso y tablero de contratos; el tablero estaciona un semi cargado por oferta y el subsistema decide cuál se puede enganchar (D-023, D-024) | 4.3–4.4: entrega, pago. |
| `UVehicleSpec` / `UTrailerSpec` (`Vehicles/`) | Base común de especificaciones y la del semi (D-021) | — |
| `FWaybill` / `UWaybillSettings` (`Gameplay/Jobs/`) | Carta de porte del trabajo: número, emisión, plazo y recepción (en `FActiveJob`); datos del transportista en DefaultGame.ini. La dibuja el HUD con TAB (`ArgenTruckHUD_Clipboard.cpp`) (D-036) | Widget (WBP_) cuando la interfaz crezca; datos del jugador desde la partida. |
| Linterna (`AArgenTruckCharacter`, componente `Flashlight`) | Foco pegado a la cámara a pie, E prende/apaga, tenue de día (D-038) | — |
| `UCountryMapData` / `UGeoSettings` / `AGeoReference` (`Geo/`) | Mapa de la Argentina (M): datos (DA_CountryMap), configuración y la referencia geográfica de cada mapa real (lat/lon, km de ruta) (D-041) | Región más grande, más rutas. |
| `UZoomCameraModifier` (`Core/`) | Zoom chico con la rueda en cualquier cámara (a pie, cabina, afuera): achica el FOV después de que la cámara lo calcula (D-037) | — |
| `AGateGuard` / `ADeliveryBay` / `APayDesk` (`Gameplay/Jobs/`) | Garita que asigna dársena, dársena que comprueba el semi bien estacionado y caja donde se cobra (D-025, D-026) | — |
| `UWalletSubsystem` (`Gameplay/Economy/`) | Plata del jugador (pesos) y formato "$1.150.000" (D-026) | — |
| `AFuelPump` (`Gameplay/Economy/`) | Surtidor con playero: carga el tanque del camión y cobra (D-028) | — |
| `AShopCounter` / `FShopItem` (`Gameplay/Economy/`) | Minimercado: productos de DT_ShopItems que calman necesidades (D-029) | — |
| `UDriverNeedsComponent` / `UDriverNeedsSpec` (`Gameplay/Needs/`) | Cansancio, hambre y sed del chofer, parpadeos, microsueños y efecto de dormir (D-029, D-030) | 5.4: el reloj del día reemplaza la escala provisoria. |
| `ADayNightCycle` (`World/`) | Reloj y calendario del juego (fecha desde 1/1/2026, hora, escala, estación) y sol real (NOAA), luna, cielo estrellado, exposición y niebla (D-031, D-032, D-061) | — |
| `AWeatherSystem` / `UWeatherSpec` / `FClimateMonth` (`World/`) | Clima: estado del tiempo sorteado por mes (datos SMN), temperatura, nubes, luz y gris; telón de lluvia, relámpagos y viento con ráfagas (D-033, D-034) | Efectos en el camión (piso mojado, viento lateral). |
| `UWeatherSoundComponent` (`World/`) | Lluvia y truenos sintetizados (provisorio) (D-034) | Grabaciones reales. |
| `AKmPost` (`World/`) | Mojón cada 1 km exacto: placa con la ruta y el km, de los dos lados (D-047) | Carteles de distancia. |
| `UTrafficSubsystem` / `ATrafficVehicle` / `TrafficTypes.h` (`Traffic/`) | El tránsito: agentes (datos) movidos por los carriles sin física, velocidad del art. 51 (`DT_SpeedLimits`) x perfil del conductor, frenada antes de curvas, elección en los cruces, seguir y frenar con IDM (también detrás del jugador), aparecer y desaparecer alrededor del jugador con actores reciclados, cruces (ceder el paso, prioridad, no bloquear el cruce); tipos en `DA_TV_*` y `DA_Traffic` (D-062, T1) | Adelantar (T6), semáforos (T5b), luces (T8), más modelos (T7). |
| `UTrafficLaneGraph` / `ATrafficNetwork` (`Traffic/`) | Red de carriles del tránsito por región (tramos, carriles, conectores, cruces con control y brazos para semáforos futuros), de `lanes.json` (`build_lanes.py`); la red del mapa y su dibujo `ArgenTruck.TransitoDebug` (D-062, T0) | Los vehículos del tránsito (T1+). |
| `AFieldDressing` / `UFieldDressingSpec` / `UFieldZoneMap` / `FieldLots.h` (`World/`) | Campo vivo alrededor del jugador: cultivos en hileras por lote, yuyos y grupos de plantas, según las zonas de la región y el mismo sorteo de lotes que el material del suelo (D-050) | Cultivos según la estación, animales. |
| `UGeoImportLibrary` (módulo ArgenTruckEditor) | Lo que Python no puede: mallas de rutas, terreno, pueblos y agua, casas y alambrados instanciados, zonas del campo, grilla de World Partition (D-040 a D-053) | Más tipos de obra (túneles, puentes grandes). |
| `AHotelDesk` (`Gameplay/Needs/`) | Recepción del hotel: cobra y hace dormir (D-030); la cucheta (H) la maneja el PlayerController | — |
| `USaveGameSubsystem` / `UArgenTruckSaveGame` (`Core/`) | Guardado y carga de la partida (versión 7): plata, camión y gasoil, jugador y necesidades, trabajo con su carta de porte, reloj y clima (D-027, D-036) | — |
| `UVehicleLightsComponent` / `UVehicleLightsSpec` (`Vehicles/Lights/`) | Luces y limpiaparabrisas de cualquier vehículo desde su Data Asset (D-035) | — |
| `ATrailerVehicle` (`Vehicles/`) | Semirremolque de Chaos sin motor, frenado suelto (D-021); lleva carga (kg + contrato, `SetCargo`) que suma a su masa (D-024). Con `DollyClass` es un ACOPLADO: crea su tren delantero y lo une con el plato giratorio (D-057) | — |
| `AGasStation` (`Gameplay/Economy/`) | Estación de servicio de marca: malla + surtidores, caja y precios en sus sockets (child actors), D-058 | Fase 8.2: ubicarlas en el mapa real. |
| `ATrailerDolly` (`Vehicles/`) | Tren delantero del acoplado: eje, plato y lanza (vehículo de Chaos aparte; la lanza sube/baja hacia el perno del camión, D-057) | — |
| `FTrailerPaint` / `DT_TrailerPaints` (`Vehicles/TrailerPaint.h`) | Colores de un semi/acoplado (barandas, lona, letras); `ATrailerVehicle::ApplyLook` (jugando) pone un material dinámico en cada ranura pintable (`PaintMaterials`) con su color y escribe `OwnerText` en 3 carteles de la lona (D-068) | El nombre del jugador desde el perfil de la partida. |
| `UTruckSpec` (`Vehicles/TruckSpec.h`) | Data Asset con todos los números de un modelo de camión (D-017) | Fase 4: la carga suma masa en tiempo de juego. |
| `UTruckAnimInstance` (`Vehicles/`) | Animación C++ sin AnimBP: ruedas, cabina y volante (D-018) | Reutilizable por cualquier camión con esos huesos. |
| `UTruckEngineSoundComponent` (`Vehicles/`) | Sonido de motor diésel sintetizado (D-020) | Reemplazar por grabaciones para el juego final. |
| `FCabSuspension` (`Vehicles/`) | Simulador C++ puro de la suspensión de cabina (D-018) | — |
| `UTruckMovementComponent` (`Vehicles/`) | Movimiento de Chaos que aplica el Spec antes de crear la física | Fase 2: motor/caja propios (2.3–2.5). |
| `ATruckVehicle` (`Vehicles/`) | Hereda de `AWheeledVehiclePawn` (Chaos). Puerta, asiento, bajada y dos cámaras colgados de la malla; controles de manejo; estacionado (`SetParked`) sin conductor. Física y medidas en el BP hijo | Fase 2: motor y caja manual propios (2.3–2.5). |

## Contenido (`Content/ArgenTruck/`)

```
Core/                 BP_ArgenTruckGameMode, BP_ArgenTruckPlayerController
Characters/Driver/    BP_DriverCharacter
Characters/Animation/
Vehicles/Base|Trucks|Trailers|Components/   Trucks/Mule/ (BP_TruckMule, SKM/SK/PHYS_TruckMule, ruedas)
                      Trucks/T1114/ (BP_Truck1114, el camión del juego) y Trailers/Acoplado/ (BP_Acoplado +
                      Dolly/BP_AcopladoDolly), D-057; Trailers/AcopladoCerealero/ (4 ejes, BP_AcopladoCerealero +
                      Dolly/, D-068) y Trailers/Paint/ (M_TrailerPaint_*); Lights/SM_LampRound (vidrio de faro redondo)
Data/Vehicles/        Curve_Engine_Torque_Mule (curva de par, importada de SourceArt/Data/Vehicles/*.csv)
Interaction/
Input/Actions/        IA_*
Input/Contexts/       IMC_OnFoot, IMC_MouseLook  (previsto: IMC_Vehicle)
Input/Touch/          Heredado de la plantilla; se elimina en la Fase 1
UI/HUD|Dashboard|Menus|Common/
Gameplay/Jobs|Cargo|Economy|Needs|Weather|Traffic|Documentation/
World/Roads|Buildings|Depots|GasStations|Restaurants|Hotels|Props|Foliage/
Audio/Vehicles|Ambience|UI|Music/
Materials/Master|Functions|Instances/
Data/Vehicles|Economy|Cargo/
Maps/Prototype/       L_Proto_Depot (escenario del MVP)
Maps/Tests/           Un mapa por sistema
Maps/Regions/         Mundo del juego (World Partition)
```

Contenido de terceros en la raíz de `/Game/`: `Characters/Mannequins` (maniquíes de Epic,
animaciones de locomoción) y `LevelPrototyping` (mallas y materiales de grilla para blockout).

La estructura del documento maestro se adaptó así:
- `Vehicles/Transmission/` no existe como carpeta de contenido: la transmisión es lógica
  (C++) y configuración (`Data/Vehicles/`), no assets visuales.
- `Trailer/` pasó a `Trailers/` (plural, como el resto de colecciones).
- Se agregaron `World/Props`, `World/Foliage`, `UI/Common`, `Materials/*`, `Maps/Tests`
  y `Maps/Regions`.

## Escenario de pruebas: `L_Proto_Depot`

Generado por `Tools/EditorPython/create_prototype_map.py` (geometría provisional):

- Suelo de 2200 × 400 m.
- Ruta recta de 2 km a lo largo del eje X: calzada de 7,3 m (2 carriles de 3,65 m) y
  banquinas de 2,5 m. Sirve para acelerar y frenar el camión cargado en la Fase 2.
- Acceso de 12 m de ancho desde la ruta a una playa de estacionamiento de 120 × 60 m.
- Depósito de 40 × 25 × 9 m al fondo de la playa.
- Iluminación dinámica: sol (DirectionalLight), SkyAtmosphere, SkyLight en captura en tiempo
  real, niebla y nubes volumétricas.
- `PlayerStart` en la playa, mirando al depósito.

Es un mapa clásico (sin World Partition): es chico y se edita más rápido así.

## Pruebas

| Nivel | Herramienta | Uso |
|---|---|---|
| Integridad del proyecto | `Tools/EditorPython/verify_project.py` | Referencias rotas, redirectores, configuración de mapas y GameMode. Correr antes de cada commit con cambios de assets. |
| Lógica pura *(previsto)* | Automation Tests en C++ (`IMPLEMENT_SIMPLE_AUTOMATION_TEST` / Automation Spec) | Transmisión, motor, economía. |
| Comportamiento en mundo *(previsto)* | Functional Tests en `Maps/Tests/` | Entrar/salir del camión, estabilidad del remolque. |
| Validación manual | Play In Editor en `L_Proto_Depot` | Criterios de aceptación de cada etapa (ver ROADMAP.md). |

## Pipeline geográfico y mapa de la provincia (Fase 7)

**Datos → formato propio** (`Tools/GeoPipeline/`, Python en WSL con `uv`, fuera de Unreal). Por
región (un corredor de ruta, `regions/<región>.json`) escribe en `SourceArt/Geo/<id>/`, en este
orden:
1. `build_roads.py`: grafo de rutas de OSM, mojones y validación contra Vialidad.
2. `build_terrain.py`: relieve de Copernicus, terraplenes y puentes.
3. `build_towns.py`: manzanas, edificios y casas.
4. `build_water.py`: lagunas y ríos; hunde el suelo bajo las lagunas.
5. `build_fields.py`: alambrados y zonas del campo.

Formato en `Tools/GeoPipeline/README.md`.

**Marco común** (`frames/buenos_aires.json`, D-051): todas las regiones de la provincia comparten
una proyección y un origen, así conviven en un solo mapa. Cada celda de terreno, cada camino de
OSM y cada pueblo lo arma UNA región (`SourceArt/Geo/_BuenosAires/cells.json`, `owners.json`): una
región nueva se corre DESPUÉS de las que ya están.

**Un solo mapa con World Partition**: `Maps/Provinces/L_BuenosAires`.
- Celdas de carga de 4 km, cargadas a menos de 8 km del jugador; el horizonte siempre cargado.
- Cada región en su carpeta `Regions/<id>` (terreno, rutas, pueblos, agua, campo, mojones).
- Globales y siempre cargados: cielo, reloj y clima, `AGeoReference` (con los mojones de todas
  las rutas), el camión, el jugador y los `AFieldDressing` (campo vivo, generado alrededor del
  jugador).

**Armado en Unreal por etapas** (D-053):
- `setup_region.py` con `STAGE` = `terrain` | `roads` | `towns` | `water` | `field` | `globals`.
  Cada etapa corre en su sesión del editor y arma sus mallas en una carpeta nueva con fecha
  (`World/Regions/<id>/Roads_<fecha>`). Las viejas se borran después de guardar el mapa: si algo
  se cae, la región queda como estaba.
- Lo que Python no puede hacer lo hace `UGeoImportLibrary` (módulo ArgenTruckEditor): mallas de
  rutas, terreno, pueblos y agua, alambrados, zonas del campo y la grilla de World Partition.

**Armador desatendido**: `Tools/Scripts/build_queue.ps1` (desde WSL, `build_queue.sh`). Corre del
lado de Windows con una cola de `Tools/BuildQueue/` (pipeline y etapas por región), retoma,
reintenta, prueba el mapa al final (`capture_province.py`) y deja un informe en `Saved/BuildQueue/`.

**Qué va a git**: los datos (`SourceArt/Geo`), los scripts, los materiales, los modelos y los
Data Assets. Lo generado (`World/Regions`, `Maps/Provinces` y sus actores) NO va: se rearma con
`Tools/BuildQueue/buenos_aires.json`.
