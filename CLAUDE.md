# CLAUDE.md — Camionero Argentino (ArgenTruck)

Simulador de vida camionera ambientado en Argentina, para PC (Windows) y Steam, en
Unreal Engine 5.8. Desarrollador independiente. Vos sos su socio técnico: arquitecto,
desarrollador senior de UE5 (C++ y Blueprints) y especialista en simulación de vehículos.

**Leé antes de trabajar:**
- [docs/VISION.md](docs/VISION.md) — documento maestro: visión, pilares, MVP, roadmap,
  metodología y reglas de propiedad intelectual. Es la fuente de verdad del alcance.
- [docs/ROADMAP.md](docs/ROADMAP.md) — fase actual, qué está validado y qué sigue.
- [docs/DECISIONS.md](docs/DECISIONS.md) — decisiones técnicas tomadas y por qué.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) y [docs/CONVENTIONS.md](docs/CONVENTIONS.md).
- [docs/TRAFFIC.md](docs/TRAFFIC.md) — plan del tránsito con IA (Fase 8, D-062; pendiente de aprobación).

## Reglas de trabajo (no negociables)

1. **Una mecánica funcional y comprobada antes de la siguiente.** No avanzar de etapa hasta
   que el usuario la valide en el editor, salvo pedido explícito.
2. **No afirmar lo que no se hizo.** Distinguir siempre entre: compilado por vos (sí podés),
   verificado por script (sí podés), y probado jugando en el editor (no podés: lo hace el
   usuario). Nunca decir "funciona" de algo que solo compiló.
3. **Inspeccionar antes de modificar.** Revisar dependencias (Asset Registry, referencias,
   includes) antes de borrar, mover o sobrescribir. Nada de borrar contenido a ciegas.
4. **Para cada tarea:** objetivo breve → archivos/assets a tocar → pasos → (Blueprint: nodos,
   conexiones y variables exactas) → integración en Unreal → cómo probar → resultado esperado
   y errores frecuentes.
5. **Sin abstracciones prematuras.** Crear clases, componentes o módulos solo con una
   necesidad concreta de la fase en curso.
6. **Datos fuera del código.** Valores de diseño (masas, relaciones, precios, tiempos) en
   Data Assets / Data Tables / curvas, nunca dispersos como literales.
7. **Propiedad intelectual.** No usar ni extraer contenido de Mapa Ceibo, ETS2/ATS ni marcas
   sin autorización. Arquitectura independiente del proveedor de mapas. Requisitos legales
   argentinos (carta de porte, balanzas, etc.) solo con fuentes argentinas verificadas; no
   inventarlos.
8. **Contenido sensible.** Robos, controles policiales y corrupción: siempre contextuales y
   ficticios, sin estigmatizar provincias, poblaciones ni grupos.
9. Hablar con el usuario en español (rioplatense, voseo).
10. **Comentarios.** En el código, cada archivo tiene que tener en sus primeras lineas el comentario de lo que realizará el archivo, y además, cada función/clase/mecanismo se debe ir comentando. Los comentarios deben ser sencillos, en español, fácil de entender y con ejemplos claros del funcionamiento.
11. **Actualización de docs** Cada vez que realizamos cambios, los /docs e incluso el Claude.md debe ir actualizado con los cambios aplicados.
12. **Subidas a github** Cada subida a github debe de ir primero autorizada por el usuario. No puedes subir cambios a github sin autorización previa.

## Entorno

- Proyecto en Windows: `C:\Users\USUARIO\Documents\Unreal Projects\ArgenTruck`
  = `/mnt/c/Users/USUARIO/Documents/Unreal Projects/ArgenTruck` en WSL
  (symlink: `~/Projects/argentruck`). La ruta tiene espacios: siempre entre comillas.
- Motor: `C:\Program Files\Epic Games\UE_5.8` (launcher). Visual Studio 2026.
- Claude corre en WSL y llama a los ejecutables de Windows (`.exe`) directamente.
- WSL no tiene `pip`: los scripts de Python fuera de Unreal (p. ej. `Tools/GeoPipeline/`) usan
  `uv` (`~/.local/bin/uv`, instalado el 2026-10-15) con sus dependencias aisladas.
- Remoto: `git@github.com:estanisalpre/argentruck.git`, rama `main`, Git LFS para binarios.

## Comandos

```bash
Tools/Scripts/build.sh                     # Compila ArgenTruckEditor (Development). Requiere editor cerrado.
Tools/Scripts/build.sh ArgenTruck          # Compila el juego standalone
Tools/Scripts/editor_python.sh <script.py>         # Script de editor sin interfaz (commandlet)
Tools/Scripts/editor_python.sh <script.py> --gui   # Editor completo; necesario para renombrar/mover assets o crear niveles
Tools/Scripts/editor_python.sh Tools/EditorPython/verify_project.py   # Chequeo de integridad: debe terminar en VERIFY_OK
Tools/Scripts/gen_intellisense.sh          # Regenera .vscode/c_cpp_properties.json (IntelliSense en WSL)
Tools/Scripts/blender.sh <script.py> [args]        # Script de Blender sin interfaz (Blender 5.2 LTS en Windows)
Tools/Scripts/editor_close.sh / editor_open.sh     # Cierra (amable, solo este proyecto) / abre el editor
Tools/Scripts/rebuild_truck_mule.sh        # Regenera la mula del camión en Unreal desde el FBX, con verificación
Tools/Scripts/rebuild_trailer_mule.sh      # Ídem para la mula del semirremolque
Tools/Scripts/blender.sh Tools/Blender/make_truck_1114.py [--renders <carpeta>]   # Camión 1114 (D-057) -> SourceArt/Vehicles/Trucks/T1114
Tools/Scripts/blender.sh Tools/Blender/make_acoplado.py [--renders <carpeta>]     # Acoplado 3 ejes (caja + tren delantero)
Tools/Scripts/rebuild_1114.sh [--reset]    # Arma en Unreal el 1114 + acoplado, luces, vidrio, contratos y lo pone en los mapas
Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_acoplado.py --gui-tick   # Prueba sin jugar: enganchado, doblar, cargado
Tools/Scripts/blender.sh Tools/Blender/make_acoplado_cerealero.py [--renders <carpeta>]   # Acoplado cerealero 4 ejes (D-068) desde carroceria.fbx + wheels_trailer.fbx
Tools/Scripts/rebuild_acoplado_cerealero.sh [--reset]   # Lo arma en Unreal (pintura por unidad, nombre en la lona, luces) + playón de 11 colores en L_Proto_Depot
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_trailer_showroom.py --gui-tick   # Capturas del playón (Simulate) + revisa tren delantero y colores
Tools/Scripts/editor_python.sh Tools/EditorPython/apply_truck_spec.py   # Tras editar los ejes de un DA_Truck_*
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_jobs.py --gui    # Reimporta DT_Contracts.csv, lugares de los semis y tablero
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_service_station.py --gui   # Rehace la estación de servicio
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_day_night.py --gui   # Pone el reloj del día en el mapa (sol, niebla)
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_day_night.py --gui-tick   # Capturas a 8 horas -> Saved/Screenshots/DayNight
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_hud.py --gui   # HUD del jugador: DA_HUDStyle (Roboto, colores), BP_ArgenTruckHUD y el GameMode lo usa (D-063)
Tools/Scripts/capture_hud.sh               # Capturas del HUD con Play real (a pie, camión, noche, desarrollo) -> Saved/Screenshots/HUD; respalda la partida
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_menu.py --gui   # Menú (D-064): DT_LoadingTips.csv, imágenes de carga, DA_MenuStyle (licencias) en el controlador
uv run --with pillow Tools/UI/make_cursors.py   # Cursores propios -> Content/Slate/Cursors/*.png
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_new_game.py   # DA_NewGame (ciudades, camión 650.000 km, plata, cinemática) en DA_MenuStyle (D-069)
Tools/GeoPipeline/run.sh build_garages.py --region rn188_junin_lincoln   # Un galpón en cada pueblo -> garages.json (lo llama build_city.py; D-071)
Tools/Scripts/build_queue.sh Tools/BuildQueue/galpones.json   # Etapa garages: pone los galpones (AGarage + DA_Garages) en las 8 regiones, sin rehacer ciudad ni campo (~9 min)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_galpon.py --gui   # Galpón del usuario (D-070): mallas, materiales y lugar de ejemplo en L_Proto_Depot
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_garages.py --gui   # DA_GarageLayout (copia del ejemplo) + DA_Garages vacío (D-071)
Tools/Scripts/capture_newgame.sh           # Prueba de Nueva partida con Play real (menú -> formulario -> cinemática -> Junín); respalda la partida -> Saved/Screenshots/NewGame
Tools/Scripts/capture_menu.sh              # Capturas del menú con Play real (inicial, menú, carga, manejando, pausa) -> Saved/Screenshots/Menu; respalda la partida
Tools/Scripts/blender.sh Tools/Blender/inspect_models.py <carpeta> <salida>   # Revisa modelos DESCARGADOS: tamaño, materiales, texturas + foto de cada uno
Tools/Scripts/blender.sh Tools/Blender/make_city_models.py [--only <Id>] [--views <carpeta>]   # Ciudad (D-065): modelos a tamaño real, paredes para pintar -> SourceArt/City + catalog.json
~/.local/bin/uv run --with numpy --with pillow Tools/Textures/make_sidewalk.py   # Vereda de 64 panes -> SourceArt/City/Sidewalk
Tools/GeoPipeline/run.sh build_city_test.py   # Manzana + plaza de prueba (city_blocks.py, city_style.json) -> SourceArt/Geo/_CityTest/city.json
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_city.py --gui   # Ciudad en Unreal: materiales, mallas, DA_CityCatalog/DA_CityLights y la manzana en L_Proto_Depot
Tools/Scripts/capture_city.sh              # Capturas de la manzana de prueba (día, tarde, noche) + faroles prendidos -> Saved/Screenshots/City
Tools/Scripts/test_map_travel.sh           # Prueba de ArgenTruck.Mapa 2 con el menú (aparece en el PlayerStart "Ciudad")
Tools/GeoPipeline/run.sh build_city_test.py --grid 15   # Prueba de CARGA: 225 manzanas -> SourceArt/Geo/_CityLoad/city.json
echo '{"target": "load"}' > Saved/city_args.json && Tools/Scripts/editor_python.sh Tools/EditorPython/setup_city.py --gui   # -> L_Proto_CityLoad (ArgenTruck.Mapa 3)
Tools/Scripts/bench_city.sh "etiqueta"     # Cuadros/s de la ciudad de carga (8 vistas, día y noche) -> Saved/Bench/city.csv; SHOTS=true para fotos
Tools/GeoPipeline/run.sh build_city.py --region rn188_junin_lincoln --town Junín   # CIUDAD con el sistema nuevo (D-066), DESPUÉS de build_fields
Tools/Scripts/build_queue.sh Tools/BuildQueue/junin.json   # Junín en L_BuenosAires: RN 188 towns (sin Junín) + city + field (~5 min)
Tools/Scripts/bench_junin.sh "etiqueta"    # Cuadros/s de Junín en la provincia (respalda la partida); SHOTS=true para fotos
Tools/GeoPipeline/run.sh build_city.py --region <id>        # TODOS los pueblos de la región (D-067; nada a 200 m de las rutas)
Tools/GeoPipeline/run.sh build_roadside.py --region <id>    # Banquina de 3 m de las rutas -> roadside.json (después de build_city)
Tools/Scripts/blender.sh Tools/Blender/make_field_crops.py [--renders <carpeta>]   # Cultivos del usuario (maíz, trigo, sembrado, arado) + pasto de banquina
Tools/Scripts/build_queue.sh Tools/BuildQueue/provincia_ciudades.json   # Todas las regiones: towns + city + field (~1 h); junin_campo.json = solo el campo de la RN 188
Tools/Scripts/capture_rural.sh [RN188] [etiqueta]   # Fotos y cuadros/s: ruta, banquina, lotes desde 30 m, entrada a la ciudad, autovía desde arriba
Tools/Scripts/editor_python.sh Tools/EditorPython/reimport_roadside.py   # Vuelve a cargar las banquinas (roadside.json) en los mapas de zonas, sin rearmar
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_night_sky.py --gui   # Cielo estrellado (M_NightSky) en L_Proto_Depot y L_BuenosAires, sin regenerar (D-061)
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_night.py --gui-tick   # Capturas de la noche en L_BuenosAires (horizonte y cielo) -> Saved/Screenshots/Night
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_weather.py --gui     # DA_Weather + DT_Climate_Pampa + M_Rain, MPC_Weather, M_ScreenRainDrops + clima en el mapa
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_truck_mule_glass.py  # Vidrio del camión (con gotas de lluvia; después de setup_weather)
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_weather.py --gui-tick   # Capturas de los 5 estados + chequeo de sol/temperatura
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_vehicle_lights.py --gui   # Luces de las mulas (DA_Lights_*), teclas L/K/B/P, M_VehicleLamp
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_flashlight.py --gui   # IA_Flashlight (E) en IMC_OnFoot y en BP_DriverCharacter
Tools/Scripts/test_save.sh [prueba.py] [patrón]   # Prueba con Play real (guardado por defecto; respalda y restaura Partida.sav)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_needs.py --gui   # DA_DriverNeeds en el personaje + reimporta DT_ShopItems.csv
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_destination.py --gui   # Rehace el Acopio del Sur (ruta extendida, garita, dársenas, caja)
Tools/Scripts/blender.sh Tools/Blender/make_truck_mule.py --renders <carpeta>   # Regenera la mula + renders
Tools/GeoPipeline/download.sh                     # Fase 7: baja OSM Argentina (foto fija) + mojones de Vialidad
Tools/GeoPipeline/run.sh build_roads.py --region rn8_pilar_pergamino   # Grafo de rutas -> SourceArt/Geo/RN8/ (+ informe)
Tools/GeoPipeline/run.sh build_terrain.py --region rn8_pilar_pergamino  # Relieve + alturas de rutas y puentes (DESPUÉS de build_roads)
Tools/GeoPipeline/run.sh build_towns.py --region rn8_pilar_pergamino    # Manzanas y edificios (DESPUÉS de build_terrain)
Tools/GeoPipeline/run.sh build_fields.py --region rn8_pilar_pergamino   # Alambrados + zonas del campo (DESPUÉS de build_towns; D-050)
Tools/GeoPipeline/run.sh build_water.py --region rn8_pilar_pergamino    # Lagunas, lagos y ríos de OSM (DESPUÉS de build_terrain; D-051)
Tools/GeoPipeline/run.sh build_lanes.py --region rn188_junin_lincoln   # Carriles del tránsito -> lanes.json (DESPUÉS de build_terrain/build_towns; D-062)
Tools/Scripts/build_queue.sh Tools/BuildQueue/transito.json             # Carriles del tránsito en las 9 regiones (build_lanes + etapa traffic)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_traffic.py --gui   # DT_SpeedLimits (art. 51), tipos de prueba DA_TV_Test*, DA_Traffic en la red del mapa (T1)
Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic.py --gui-tick   # Prueba del tránsito sin jugar: velocidades en ruta, pueblo y curva -> TRAFFICSIM_RESULT
Tools/Scripts/blender.sh Tools/Blender/import_traffic_model.py PICKUP_01 [--renders <carpeta>]   # Vehículo DESCARGADO (STL/OBJ/FBX) -> sin marcas, colores, ruedas aparte (datos en traffic_models.json)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_traffic_models.py --gui   # Modelos del tránsito a Unreal (Nanite, M_TV_*, colisión, DA_TV_<Id> en DA_Traffic)
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_traffic_model.py --gui-tick   # Capturas de un modelo del tránsito andando (Saved/traffic_model_args.json = {"type": ...})
Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic_ring.py --gui-tick   # Aparecer/desaparecer: ruta, andando, pueblo, noche; nadie a la vista (T3)
Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic_junction.py --gui-tick   # Cruces: un cruce de Junín con autos por los 4 brazos, sin y con reglas (T5)
Tools/Scripts/editor_python.sh Tools/EditorPython/simulate_traffic_follow.py --gui-tick   # Seguir y frenar: detrás de un camión lento y del camión del jugador parado (T2)
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_traffic_lanes.py --gui-tick   # Capturas de la red de carriles dibujada -> Saved/Screenshots/TrafficLanes
Tools/GeoPipeline/run.sh build_fuel.py --region rn7_lujan_junin         # Estaciones de servicio de OSM -> fuel.json (ANTES de build_fields; D-059)
Tools/Scripts/build_queue.sh Tools/BuildQueue/fuel_buenos_aires.json    # Pone las estaciones en L_BuenosAires (fuel + field de las 8 regiones)
Tools/Scripts/build_queue.sh Tools/BuildQueue/campo_y_manchas.json      # Generador único del campo + frenadas y manchas en las rutas (D-060)
Tools/Scripts/build_queue.sh Tools/BuildQueue/alambrados.json           # Rehace solo los alambrados (etapa field) de 7 regiones
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_field_perf.py --gui   # Cultivos livianos + tarjetas (LOD1) y niveles de calidad en DA_FieldDressing
Tools/Scripts/bench_field.sh "etiqueta" ["comando" ...]   # Mide cuadros/s del campo (RN 188, quieto y a 90 km/h); respalda la partida
Tools/Scripts/blender.sh Tools/Blender/make_field_props.py [--renders <carpeta>]   # Cultivos y alambrado -> SourceArt/Field/*.fbx
Tools/Scripts/blender.sh Tools/Blender/make_gas_stations.py [--only CPF_V1] [--renders <carpeta>]   # 9 estaciones (CPF/Maxion/Bhell) -> SourceArt/GasStations/ (FBX + GasStations.blend; D-056)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_gas_stations.py --gui [--materials]   # Estaciones en Unreal: mallas, BP por marca, BP_GasStation_* y 3 de prueba en L_Proto_Depot (D-058)
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_gas_stations.py --gui-tick   # Prueba (surtidores, caja, precio, colisión, puerta) + capturas
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_field_dressing.py --gui  # Rehace SOLO el campo (material + etapa field) de la RN 188 en L_BuenosAires
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_field.py --gui-tick   # Capturas del campo en L_BuenosAires + plantas y cuadros/s (respaldar antes la partida)
Tools/GeoPipeline/run.sh build_country_map.py     # Mapa de la Argentina -> SourceArt/Geo/Argentina/country.json
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_country_map.py          # -> DA_CountryMap (mapa M)
Tools/Scripts/build_queue.sh Tools/BuildQueue/buenos_aires.json   # ARMA DE CERO L_BuenosAires (todas las regiones hechas, ~1 h 15 min; lo normal tras clonar)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region.py --gui         # RN 8 en L_BuenosAires, todas las etapas en una sesión (mejor: el armador)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_materials.py --gui   # Asfalto/veredas/hormigón del pack CitySample en las regiones (D-049)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn188.py --gui   # RN 188 Junín - Lincoln en L_BuenosAires (la región de arranque), ~4 min
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn188n.py --gui  # RN 188 San Nicolás - Junín en L_BuenosAires (7.0.1)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn7.py --gui     # RN 7 Luján - Junín en L_BuenosAires (7.0.1)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn7w.py --gui    # RN 7 Junín - límite (7.0.1); ídem rn188w (Lincoln - límite) y rn8n (Pergamino - límite)
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_region_rn9.py --gui     # RN 9 Escobar - San Nicolás (7.0.2); ídem rn12 (Zárate - Brazo Largo). Mejor: cola 702_parana
Tools/Scripts/editor_python.sh Tools/EditorPython/capture_province.py --gui-tick   # Prueba de L_BuenosAires: arranque, manejo, laguna, salto a la RN 8 y carga por celdas
Tools/Scripts/editor_python.sh Tools/EditorPython/setup_province_streaming.py --gui # Grilla de carga (4 km / 8 km) y horizonte siempre cargado, sin regenerar
Tools/Scripts/build_queue.sh Tools/BuildQueue/<cola>.json   # ARMADOR DESATENDIDO (D-053): pipeline + etapas de Unreal, retoma y reintenta; informe en Saved/BuildQueue/
```

- **IntelliSense de VS Code**: `.vscode/c_cpp_properties.json` no se versiona; se genera desde
  los `.rsp` de UBT convirtiendo rutas a `/mnt/c`. Regenerarlo tras agregar módulos, plugins o
  dependencias en `Build.cs`, o si aparece "#include errors detected". Los errores reales de
  compilación los da `build.sh`, no IntelliSense.
- **Memoria (PC de 16 GB)**: editor + WSL + VS Code + compilador no entran juntos con WSL en
  10 GB. Síntoma: `C3859 ... El archivo de paginación es demasiado pequeño` al compilar.
  Ver la configuración recomendada de `.wslconfig` y archivo de paginación en DECISIONS D-014.
- **Errores y formato en vivo (C++)**: IntelliSense de cpptools + Error Lens muestran errores
  mientras se escribe; `.clang-format` (estilo Epic) se aplica al guardar, solo a las líneas
  cambiadas. Sin `clang-tidy` (lento y con falsos positivos en WSL; ver CONVENTIONS.md).
- **Autocompletado de Python (`unreal`)**: el stub `Intermediate/PythonStub/unreal.py` lo genera
  el editor al abrirse con interfaz (`bDeveloperMode` en `DefaultEngine.ini`). Si falta, correr
  cualquier script con `--gui` una vez.

- Con el editor **abierto**, los scripts se niegan a correr. Para C++ con el editor abierto,
  el usuario usa Live Coding (Ctrl+Alt+F11) — los cambios en headers o en `UPROPERTY`/
  `UFUNCTION` requieren cerrar el editor y compilar.
- Para saber si el editor está abierto: `tasklist.exe | grep -i UnrealEditor`.
- Log del editor/commandlet: `Saved/Logs/ArgenTruck.log`. Los errores `LogAutomationTest:
  Error: Condition failed` al iniciar son autopruebas internas del motor: ignorarlos.

## Qué puede y qué no puede hacer Claude acá

| Puede | No puede |
|---|---|
| Escribir y compilar C++ | Ver la pantalla ni jugar |
| Editar `.ini`, `.uproject`, `Build.cs` | Editar grafos de Blueprint directamente |
| Crear/mover/borrar assets y niveles con Python del editor | Abrir assets binarios con Read |
| Consultar el Asset Registry (referencias, dependencias) | Validar sensaciones de manejo o visuales |
| Git: commits, ramas, push | |

Cuando algo requiere el editor (grafos de Blueprint, ajustes visuales, probar jugando),
dar instrucciones exactas al usuario y pedirle el resultado.

## Estructura

```
Source/ArgenTruck/          Módulo único de juego; carpetas por dominio
  ArgenTruck.h/.cpp         Módulo + LogArgenTruck
  Core/                     AArgenTruckGameMode (carga y autoguardado), AArgenTruckPlayerController,
                            UZoomCameraModifier (zoom de la rueda en cualquier cámara),
                            USaveGameSubsystem + UArgenTruckSaveGame (partida en Saved/SaveGames/Partida.sav; Nueva
                            partida: StartNewGame/ApplyNewGame, respaldo en SaveGames/Respaldos/, D-069),
                            UNewGameSpec (DA_NewGame: camión de arranque, plata, cinemática)
  Characters/               AArgenTruckCharacter (conductor a pie, primera persona, linterna con E)
  Interaction/              IInteractable, UInteractionComponent (F)
  Vehicles/                 ATruckVehicle (pawn, volante simulado), ATrailerVehicle (semi; o ACOPLADO con
                            ATrailerDolly = tren delantero con plato y lanza, D-057; colores por unidad de
                            DT_TrailerPaints/FTrailerPaint y nombre del dueño en la lona, D-068),
                            UTruckMovementComponent (aplica el Spec de cualquier vehículo),
                            UVehicleSpec -> UTruckSpec / UTrailerSpec (Data Assets DA_Truck_* / DA_Trailer_*),
                            UTruckAnimInstance (ruedas/cabina/volante sin AnimBP), FCabSuspension,
                            Lights/: UVehicleLightsComponent + UVehicleLightsSpec (DA_Lights_*)
  Gameplay/Jobs/            FCargoContract (filas de DT_Contracts), UJobSubsystem (trabajo en curso),
                            AJobBoard (tablero F + un semi cargado por oferta en la playa),
                            AGateGuard (garita: asigna dársena), ADeliveryBay (dársena de descarga),
                            APayDesk (caja: cobra y cierra el trabajo)
  Gameplay/Economy/         UWalletSubsystem (plata del jugador), AFuelPump (surtidor con playero),
                            AGasStation (estación de marca: pone surtidores, caja y precios en sus sockets, D-058),
                            AShopCounter + FShopItem (minimercado, DT_ShopItems)
  Gameplay/Needs/           UDriverNeedsComponent (en el personaje) + UDriverNeedsSpec (DA_DriverNeeds),
                            AHotelDesk (hotel); dormir en la cucheta (H) lo maneja el PlayerController
  World/                    AKmPost (mojón cada 1 km), AFieldDressing + UFieldDressingSpec (DA_FieldDressing)
                            + UFieldZoneMap + FieldLots.h (campo vivo: cultivos, yuyos, grupos; D-050),
                            ADayNightCycle (reloj y calendario: fecha, hora, sol real, luna, exposición),
                            AWeatherSystem + UWeatherSpec (DA_Weather) + FClimateMonth (DT_Climate_*, SMN),
                            UWeatherSoundComponent (lluvia y truenos sintetizados)
  Traffic/                  Tránsito (Fase 8, D-062): UTrafficLaneGraph (red de carriles de una región, DA_TrafficLanes),
                            ATrafficNetwork (TrafficNetwork_Province: todas las redes + dibujo ArgenTruck.TransitoDebug),
                            UTrafficSubsystem (el cerebro: mueve los vehículos), ATrafficVehicle (lo que se ve),
                            TrafficTypes.h (DT_SpeedLimits, DA_TV_*, DA_Traffic)
  World/Garage/             Galpones (D-071): AGarage (uno por pueblo: galpón, playón, cartel SE VENDE, compra con F), UGarageLayout
                            (DA_GarageLayout), UGarageCatalog (DA_Garages); Gameplay/Economy/GarageSubsystem (los del jugador)
  World/City/               Ciudad (D-065): ACityProps (casas, faroles y árboles en instancias), UStreetLightSubsystem
                            (faroles de noche), UCityCatalog/UCityLightsSpec (DA_CityCatalog, DA_CityLights)
  UI/                       AArgenTruckHUD (HUD en Canvas con DOS modos: del jugador, moderno con íconos, en
                            ArgenTruckHUD_Player.cpp + UHudStyle/DA_HUDStyle, F1; y de desarrollo, ArgenTruck.HudDev 1; la tabla con la carta de
                            porte en ArgenTruckHUD_Clipboard.cpp)
Source/ArgenTruckEditor/    Módulo SOLO de editor: UVehicleSetupLibrary (lo que Python no puede:
                            cuerpos del Physics Asset, modificadores de input, interfaces de BP),
                            UGeoImportLibrary (country.json -> DA_CountryMap, roads.json -> mallas de ruta)
Content/ArgenTruck/         TODO el contenido propio (por dominio, ver CONVENTIONS.md)
  Core/ Characters/ Vehicles/ Interaction/ Input/ UI/ Gameplay/ World/ Audio/ Materials/ Data/ Maps/
Content/Characters/Mannequins, Content/LevelPrototyping   Contenido de Epic (terceros)
Content/UnrealDrive_CitySample   Pack de Fab "MetaRoad: CitySample" (terceros; materiales de ruta, D-049)
Content/GrassMat, Content/STF, Content/WaterMaterials   Packs de terceros: Grass Material Pack, Landscape Pro 2.0, agua (D-050)
                            (los 4 packs de Fab NO van a git: .gitignore; se agregan desde Fab, ver README)
Tools/Scripts/              build.sh, editor_python.sh, blender.sh, gen_intellisense.sh, env.sh
Tools/Blender/              Scripts de Blender (mule_common + make_truck_mule / make_trailer_mule, make_field_props,
                            make_gas_stations + gas_station_kit + gas_stations.json: estaciones de marca, D-056)
SourceArt/                  Archivos fuente de arte (FBX), fuera de Content/; Git LFS
Tools/EditorPython/         Scripts de editor (blockout_tools = funciones comunes de armado de lugares, verify_project, create_prototype_map, setup_vehicle_input,
                            import_truck_mule, check_truck_mule, setup_truck_mule,
                            check_truck_mule_physics, migraciones)
Tools/GeoPipeline/          Fase 7: datos abiertos -> formato propio (Python con uv, fuera de Unreal; README)
SourceArt/Geo/<región>/     Salida del pipeline: region.json, roads.json (LFS), kmposts.json, report.md
docs/                       VISION, ROADMAP, DECISIONS, ARCHITECTURE, CONVENTIONS
```

- Includes del proyecto con ruta de dominio: `#include "Core/ArgenTruckGameMode.h"`.
- Mapa por defecto (juego y editor): `/Game/ArgenTruck/Maps/Provinces/L_BuenosAires` (provincia,
  World Partition, D-051/D-052: el noroeste, RN 7, RN 8 y RN 188; arranque en Junín la primera
  vez, después donde quedó el camión). Los mapas por región se borraron (D-052). El de pruebas, `/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot`, sigue para pruebas
  (los scripts simulate_*/capture_* viejos lo abren por su ruta).
- GameMode global: `BP_ArgenTruckGameMode` → pawn `BP_DriverCharacter`, controller
  `BP_ArgenTruckPlayerController`.

## Convenciones clave (detalle en docs/CONVENTIONS.md)

- Identificadores en inglés; comentarios, docs y commits en español.
- Prefijos de assets: `BP_ BPI_ WBP_ ABP_ AM_ SM_ SKM_ M_ MI_ MF_ T_ IA_ IMC_ DA_ DT_ Curve_ MS_ NS_ L_`.
- Clases C++ nuevas sin prefijo de proyecto (`ATruckVehicle`, `UInteractionComponent`).
- Sin rutas `/Game/...` escritas en C++: las referencias a contenido van en BP hijos o Data Assets.
- Ramas `fase-N/<tema>`; merge a `main` cuando la etapa está validada.

## Trampas conocidas

- **Colores por unidad en mallas CON ESQUELETO (D-068)**: el Custom Primitive Data no llegó al material de una
  SkeletalMesh (los datos estaban y se veía el color de fábrica): usar materiales dinámicos jugando. Y cambiar por
  Python el material de una ranura de una SkeletalMesh (`materials`) no queda guardado: ponerlo desde el BP/C++
  (`ATrailerVehicle::PaintMaterials`). Revisar SIEMPRE con una foto: los colores del FBX pueden parecerse a los buscados.
- **Materiales de INSTANCIAS por script (D-065)**: marcar `used_with_instanced_static_meshes` (y `used_with_nanite`)
  ANTES de guardar el material; si no, el editor lo marca recién al usarlo, no se guarda y jugando se ve el material gris
  por defecto, sin error en el log ("needed to set usage flag" en Display). Colores de vértice de Blender: exportar en
  **sRGB** (`colors_type="SRGB"`); en lineal se ven oscuros.
- **Material Parameter Collection por script**: NO rehacer la lista de parámetros de un MPC que ya existe (cada parámetro
  tiene un identificador y los materiales lo guardan): solo agregar los que faltan. Si no, al abrir el editor de nuevo:
  "CollectionParameter has invalid parameter None" y el material sale gris (le pasó a MPC_City, D-065).
- **Copiar un MAPA por script**: `duplicate_asset` de un mapa y abrirlo enseguida tira el editor ("Old world ... not cleaned
  up by garbage collection"). Abrir el original y `EditorLoadingAndSavingUtils.save_map(world, <ruta nueva>)` ("Guardar
  como"); ver setup_city.py.
- **Python no crea actores en el mundo de Play**: para una cámara de capturas, ponerla en el mapa del editor ANTES de
  Play (no transitoria, con una etiqueta) y buscarla en el mundo de juego (ver `capture_city.py`).
- **Pruebas con Play real y el menú (D-064)**: el juego arranca en la pantalla inicial y el menú (en pausa). Todo
  script nuevo que use Play tiene que ejecutar `ArgenTruck.Menu 0` en el mundo del editor ANTES de
  `editor_request_begin_play` (ver `capture_hud.py`); si no, el juego queda en el menú y la prueba no avanza. En PIE, ESC
  corta Play: el menú se abre con F10.
- **No marcar archivos LFS como `lockable`**: Git LFS los deja de solo lectura y Unreal no
  puede guardarlos (D-005). Si un asset aparece de solo lectura: `chmod u+w` sobre el archivo.
- **Archivo nuevo que genera el pipeline (`SourceArt/Geo/<región>/*.json`)**: agregarlo a `.gitattributes`
  (LFS) ANTES del primer commit. GitHub rechaza el push entero si un archivo pasa los 100 MB (le pasó a
  `city.json`, 186 MB en la RN 9, el 2026-10-24). Si ya está commiteado sin subir: `git lfs migrate import
  --include="<patrón>" --include-ref=refs/heads/main --exclude-ref=refs/remotes/origin/main` y después
  `git lfs checkout` (la migración deja los punteros en la carpeta en vez de los archivos).
- **Renombrar assets referenciados desde `.ini`** (p. ej. el GameMode en `DefaultEngine.ini`)
  abre un diálogo que en modo desatendido se cancela solo: quitar la referencia del `.ini`,
  mover, y volver a escribirla con la ruta nueva.
- **Borrar un mapa con One File Per Actor** deja `__ExternalActors__/<mapa>` que ya no se puede
  cargar; esos paquetes se borran del disco después de borrar el mapa.
- Mover/renombrar assets: usar `AssetTools.rename_assets` en lote y en modo `--gui`; luego
  `verify_project.py`.
- Cambios en `.uproject` (plugins) requieren recompilar antes de abrir el editor.
- **Un `APawn` colocado en el mapa recibe un controlador de IA al empezar** (`AutoPossessAI =
  PlacedInWorld`). Para saber si "lo maneja alguien" usar `IsPlayerControlled()`, no
  `GetController() == nullptr`; en pawns que solo maneja el jugador, `AutoPossessAI = Disabled`.
- **Scripts de Python que editan assets:** muchas funciones (p. ej. `InputMappingContext.map_key`)
  no marcan el asset como modificado; llamar `asset.modify()` y guardar con
  `only_if_is_dirty=False`. Verificar SIEMPRE releyendo en una sesión nueva del editor (o
  revisando `git status`): releer en la misma sesión solo muestra lo que hay en memoria.
- **Renombrar assets por script deja redirectores**: después de `rename_assets`, llamar
  `fixup_referencers`, borrar los redirectores y guardar los referenciadores; si no, p. ej. una
  malla puede quedar sin esqueleto. Verificar en una sesión nueva.
- **Python no puede editar todo**: la lista de cuerpos de un Physics Asset, las curvas
  "embebidas" (`RuntimeFloatCurve`) y los modificadores de un mapeo de input no son editables.
  Usar `unreal.VehicleSetupLibrary` (módulo ArgenTruckEditor) o un asset aparte (curvas por CSV).
- **`AWheeledVehiclePawn` crea la malla sin física** (`bSimulatePhysics = false`): sin activarla
  (lo hace `ATruckVehicle`), Chaos no simula y el vehículo queda congelado (0 rpm, sin contacto).
- **Chaos sin conductor ignora los pedales** (`bRequiresControllerForInputs`): para dejar un
  vehículo frenado sin nadie al volante, usar `SetParked(true)`.
- **Nanite + colisión compleja**: la colisión sale de la malla de respaldo (fallback), que se
  simplifica por defecto (dejó una joroba de 1,7 m en una rampa). En mallas generadas: fallback al
  100 % de triángulos (D-046).
- **Pruebas de manejo: medir tiempo de juego, no cuadros** (60 a 240 cuadros/s según la máquina).
- **Cámara libre** para recorrer un mapa probando: Alt izquierdo; teclado numérico 8/2/5/0/4/6;
  9 trae el camión ahí (D-046). La rueda cambia la velocidad de 1 a 6000 km/h (x1,5 por paso).
- **Mallas generadas grandes** (terreno, rutas): Nanite activado y fuera del trazado de rayos
  (`visible_in_ray_tracing = False`); si no, avisos de sombras virtuales y de memoria de RT (D-043).
- **Regenerar un mapa cambia las alturas**: las partidas viejas pueden quedar bajo tierra; la carga
  las sube a la superficie (`Core/WorldGround.h`, D-044). Probar con `check_underground_load.py`.
- **Materiales de las regiones** (`World/Materials/M_Region_*`): cambiarlos cambia todo sin
  regenerar; `setup_region.py` ya no los pisa si existen (D-048) y prefiere las `MI_Region_*` del
  pack CitySample (D-049). Sus texturas son **virtuales**: en un material propio, muestreador
  `Virtual Color`/`Virtual Normal` (si no, no compila). `consolidate_assets` no cambia un
  `Material` por una instancia (clases distintas): se cambia ranura por ranura en cada malla.
- **Orden del pipeline**: `build_roads.py` → `build_terrain.py` (agrega alturas a roads.json; se
  niega a correr dos veces sobre el mismo) → `build_towns.py` → `build_water.py` (hunde el suelo bajo
  las lagunas; usa terrain_dry.u16) → `build_fuel.py` (estaciones, D-059) → `build_fields.py` (saca
  alambrados y plantas de los lotes) → `build_city.py` (TODOS los pueblos con el sistema nuevo, D-066/D-067: corrige el
  campo adentro y escribe towns_geom_nocity.json; si se vuelve a correr build_fields, correr build_city después) →
  `build_roadside.py` (banquina) → `build_garages.py` (un galpón por pueblo, lo llama build_city.py al final; D-071) → etapas de Unreal (la ciudad: etapa `city`, después de `towns`; los galpones: etapa `garages`; la última, `fuel`).
- **Armador que "ya hizo" una cola**: retoma desde `Saved/BuildQueue/<cola>.state.json`; para repetirla, borrar ese archivo.
- **Materiales del campo y la ciudad**: todo lo que dibuja el generador del campo o una ciudad va en INSTANCIAS: el
  material tiene que estar marcado y guardado para instancias (`field_tools.ensure_instanced`); si no, gris.
- **La partida del usuario NO se borra**: antes de una prueba con Play, copiar
  `Saved/SaveGames/Partida_L_BuenosAires.sav` a `Saved/SaveBackup/` y restaurarla después (la
  prueba la pisa al salir). El usuario sigue donde dejó el camión (D-052).
- **Memoria (WSL de 5 GB)**: nada de dos procesos pesados a la vez (compilar + pipeline). Si WSL se
  queda sin memoria se cierra VS Code. Rasters grandes, por bloques (`build_fields.py`).
- **Editor colgado al cerrar**: si `tasklist` muestra un `UnrealEditor.exe` viejo después de un
  script, ocupa memoria y el próximo editor se cae ("archivo de paginación demasiado pequeño").
- **PNG de códigos** (zonas): leerlos SIN pasar de sRGB a lineal (`FImage.GammaSpace = Linear`).
- **Hojas en Nanite**: material común y las dos caras en la geometría; con "Two Sided (Foliage)"
  salían grises (D-050).
- **Mapa de la provincia (D-051)**: `L_BuenosAires` con World Partition; regiones con `"frame":
  "buenos_aires"` comparten proyección (frames/) y se arman en ese mapa, cada una en
  `Regions/<id>`. Registros de dueños en `SourceArt/Geo/_BuenosAires/` (cells.json, owners.json):
  correr el pipeline de una región nueva DESPUÉS de las que ya están (lo de otra no se repite).
  Con World Partition el editor no tiene cargado todo: un script que borra/rehace actores tiene
  que cargarlos antes (`load_actors`). Lo que viaja o es global (camión, cielo, GeoReference,
  FieldDressing) va con `is_spatially_loaded = False`.
- **Lo generado NO va a git** (D-053): `Content/ArgenTruck/World/Regions/`, `Maps/Provinces/` y sus
  `__ExternalActors__`/`__ExternalObjects__` están en `.gitignore`. Se rearman desde `SourceArt/Geo`
  con `build_queue.sh Tools/BuildQueue/buenos_aires.json`. Lo hecho a mano sobre el mapa
  se pierde al regenerar: los retoques van en los datos o en los scripts.
- **Armar regiones: con el armador** (`build_queue.sh`, D-053), por etapas, una sesión del editor
  por etapa. `setup_region.py` con `STAGE="all"` en una sola sesión se queda sin memoria en las
  regiones grandes. Las mallas de cada armado van a carpetas con fecha (`Roads_<fecha>`); las
  viejas se borran recién después de guardar el mapa.
- **Editor "zombi"**: a veces el editor termina ("Log file closed", `HasExited` = True) pero queda en
  la lista con 1 hilo y varios GB tomados (trabado en el driver de video al cerrarse); `taskkill`
  dice "no hay ninguna instancia activa". Solo se libera **reiniciando Windows**. El armador ya no
  lo toma como editor abierto y cierra a los 30 s un editor que terminó pero no se cierra.
- **PowerShell + programas que escriben en stderr**: con `$ErrorActionPreference = "Stop"`, en Windows
  PowerShell 5.1 una línea en stderr de un programa (`& wsl.exe ... 2>&1`: un aviso de Python, un
  traceback) es un error que MATA el script en el acto, sin dejar rastro en el log (le pasó dos veces
  al armador el 2026-10-20). Juntar stderr DENTRO de bash (`... 2>&1` en el comando) y `Continue` en
  esa función. Además el armador se crea por WMI (`build_queue_launch.ps1`), suelto de la terminal.
- **Esperar a otro proceso en un script**: nunca `pgrep -f "<texto>"` desde un comando que contiene
  ese mismo texto (se encuentra a sí mismo y espera para siempre: perdió 2 h el 2026-10-16).
  Encadenar los pasos uno detrás del otro.
- **Precisión lejos del origen**: a cientos de km, nada de HLSL con la posición absoluta del
  mundo (float): restar un origen con nodos de material (LWC) o usar la UV de la malla.
- **Campo**: el cultivo de cada lote lo sortean IGUAL `World/FieldLots.h` y el HLSL de
  `field_tools.py` (M_Region_Farmland): si se cambia uno, cambiar el otro.
  Anchos de calzada en `Tools/GeoPipeline/road_profiles.json` (lo usan el pipeline y Unreal).
- **Mover un vehículo de Chaos por código**: `SetActorLocationAndRotation(..., TeleportPhysics)`
  (con `ResetPhysics` vuelve a donde estaba) y NUNCA `ResetVehicle()` (rehace la física: D-024).
- **Chaos frena a fondo a todo vehículo casi quieto sin acelerador ni freno** (`StopThreshold`,
  10 cm/s). En semis está en 0 (si no, cargado no se puede arrastrar; D-024).
- **Comandos de consola de prueba** (con el juego andando, consola o "Cmd" del Output Log):
  `ArgenTruck.Hora 19:30`, `ArgenTruck.Escala 300` (reloj; 10 = normal), `ArgenTruck.Fecha 15/07`,
  `ArgenTruck.Clima Tormenta` (Soleado/Nublado/Tapado/Lluvia/Tormenta; `suave` = con transición),
  `ArgenTruck.ClimaInfo` (sol y probabilidades por mes al log), `ArgenTruck.Rayo 2` (relámpago a 2 km),
  `ArgenTruck.GotasPantalla 0/1` (gotas de lluvia en la pantalla), `ArgenTruck.FPS 0/1` (contador de cuadros/s del HUD),
  `ArgenTruck.Calidad 0..3` (Bajo/Medio/Alto/Épico, se guarda), `ArgenTruck.HudDev 1` (HUD de desarrollo; F1 muestra/oculta el del jugador), `ArgenTruck.Mapa 2` / `1` (mapa de prueba de la ciudad / volver a la provincia, D-065), `ArgenTruck.TransitoDebug 1` / `ArgenTruck.TransitoDebugRadio 500` (dibuja los carriles del tránsito), `ArgenTruck.Transito 0/1` (tránsito automático), `ArgenTruck.TransitoCruces 0/1` (reglas de los cruces), `ArgenTruck.TransitoLog 1`, `ArgenTruck.TransitoSombras 0`, `ArgenTruck.TransitoAca 3 [Truck]`,
  `ArgenTruck.TransitoPrueba 20`, `ArgenTruck.TransitoBorrar`, `ArgenTruck.TransitoInfo` (vehículos de prueba del tránsito), `ArgenTruck.Campo 0/1` (apaga las plantas, para medir),
  `ArgenTruck.CampoHISM`, `ArgenTruck.CampoHilos`, `ArgenTruck.CampoPorCuadro` (pruebas del generador), `ArgenTruck.MostrarTeclas 1`
  (nombre de cada tecla apretada, para teclas que cambian con el teclado como ´ y +).
- **Escala de luz no física** (sol de 10 lux): luces de vehículos con intensidad real se
  compensan con la luz del día (D-035). Si se pasa el mundo a escala física, revisar faros,
  exposición, relámpagos (`LightningMaxLux`), niebla y el brillo de la lluvia.
- **La lluvia (telón) sigue a la cámara del JUGADOR**: en Simulate no se ve. Para capturas con
  lluvia usar Play real: `Tools/Scripts/test_save.sh Tools/EditorPython/capture_rain.py RAINCAP`.
- **Parámetros de material**: el nombre en el script que crea el material y en el C++ que lo
  cambia tienen que coincidir (p. ej. `RainAmount`); si no, el cambio no hace nada y no avisa.
- **Materiales por script**: si no compilan, Unreal usa el material por defecto SIN avisar en
  pantalla: buscar `Failed to compile Material` en el log después de crearlos. Crearlos de cero
  (borrar el asset): `delete_all_material_expressions` deja nodos viejos. En post-proceso, el
  nodo SceneTexture recibe coordenadas del VISOR (ScreenPosition.ViewportUV), sin convertir.
  Para separar canales, un nodo HLSL chico (una ComponentMask quedó con R, G y B activos).
- **Datos reales del clima**: normales 1991-2020 del SMN en el archivo de NOAA/NCEI (WMO
  Normals, Región 3, Argentina, un CSV por estación). Ver `SourceArt/Data/Climate/README.md`.
- **Revisar cosas visuales sin jugar**: `unreal.AutomationLibrary.take_high_res_screenshot` en
  Simulate (con `set_level_viewport_camera_info` para la cámara) guarda PNG que Claude puede
  mirar; ver `capture_day_night.py`. Contar cuadros, no segundos (una captura demora).
- **Guardado (D-027)**: no se guarda sin jugador ni antes de cargar; el guardado al salir
  va en `AArgenTruckPlayerController::EndPlay` (en el `EndPlay` del GameMode el mundo ya no
  tiene al controlador), y en ese momento el personaje ya está desarmado (posición 0,0,0): la
  posición del jugador se anota en cada cuadro (`RememberPlayer`). La carga espera al personaje. Cada mapa tiene su archivo: `Partida.sav` (L_Proto_Depot),
  `Partida_<mapa>.sav` (regiones). Para empezar de cero: borrar el del mapa. `test_save.sh`
  respalda solo `Partida.sav`.
- **Python no ve `SubsystemBlueprintLibrary`**: para llegar a un subsistema desde Python,
  darle un `static Get(WorldContext)` BlueprintPure (como `UWalletSubsystem::Get`).
- **Aparición diferida no evita la física**: los componentes (y Chaos) se crean antes de
  `FinishSpawning`. Para cambiar masa después, `UTruckMovementComponent::RefreshMass()`; no
  `RecreatePhysicsState()` (duplica la suspensión y deja las ruedas frenadas).
- **Blender → Unreal con esqueleto: exportar en CENTÍMETROS** (unidad de escena 0,01 y escala
  aplicada). En metros, el hueso raíz llega con escala 100: se ve bien, pero Chaos ubica las
  ruedas 100 veces más cerca del centro y el camión sale disparado. Además, **todos los huesos
  apuntando a +Y con giro 0** (sin rotación en Unreal): Chaos ubica el centro de masa y la caja
  de colisión relativos al hueso raíz; si viene rotado, quedan girados y el camión se tumba.
  `import_truck_mule.py` verifica escala 1 y rotación 0 en todos los huesos.
- **Probar la física sin jugar**: `editor_python.sh Tools/EditorPython/simulate_truck.py --gui-tick`
  (Simulate in Editor 6 s, veredicto OK/INESTABLE en el log) y `simulate_truck_drive.py --gui-tick`
  (acelera, frena y dobla solo; mide velocidad, cabina y animación de ruedas) y
  `simulate_coupling.py --gui-tick` (engancha, maneja, desengancha; mide el conjunto) y
  `simulate_jackknife.py --gui-tick` (retrocede doblado hasta la tijera) y
  `simulate_delivery.py --gui-tick` (pone un semi en la Puerta A5 bien y mal estacionado) y
  `simulate_fuel.py --gui-tick` (consumo, quedarse sin gasoil y carga en el surtidor) y
  `simulate_weather_ladder.py --gui-tick` (el tiempo cambia de a un escalón, reloj acelerado).
- **Rutas de scripts para Unreal con "/"**: con "\\" Unreal interpreta "\\r" (p. ej. en
  `\\reset_...py`). `editor_python.sh` ya convierte la ruta.
- **Acoplado = dos vehículos de Chaos (D-057)**: la caja (`ATrailerVehicle`) crea su tren delantero
  (`ATrailerDolly`) en el MISMO origen y los une con el plato. Para mover un acoplado por código usar
  `TeleportWithDolly` / `PlaceCouplingPointAt` (mover solo la caja rompe el plato). El camión engancha
  la lanza (`GetCouplingPoint`/`GetCouplingMesh`), no la caja.
- **FBX estáticos en Unreal 5.8 (Interchange, D-058)**: NO trae las colisiones `UCX_` y agrega sockets
  con otros nombres. Colisión y sockets van en un `<malla>.mesh.json` que aplica el script de Unreal
  (ver setup_gas_stations.py). Mallas con detalles chicos (logos, letras): SIN Nanite (los rompe).
- **Medir rendimiento (D-060)**: `bench_field.sh`; la máquina varía ±8 cuadros/s entre corridas: comparar
  solo dentro de la misma tanda (y repetir). Construcciones con la etiqueta "NoPlants": el campo no planta encima.
- **Rayos al suelo después de cargar con World Partition (D-060)**: las mallas recién cargadas pueden seguir
  compilándose y no tener colisión (salían 0 alambrados en varias regiones). En C++ de editor, antes de tirar
  rayos: `FAssetCompilingManager::Get().FinishAllCompilation()` (ya lo hace `SpawnFenceInstances`).
- **Valores del reloj al material sin material dinámico**: `SetCustomPrimitiveData*` en el componente y en el
  material parámetros con "Use Custom Primitive Data" (así lo hacen las estrellas, D-061). Un material
  dinámico creado en `OnConstruction` puede quedar referenciado en el mapa al guardarlo (evitado, no probado).
- **Actores que se dibujan en el editor desde un script**: con `editor_python.sh --gui-tick` el `Tick` de un actor
  (aun con `ShouldTickIfViewportsOnly`) no corre; para capturas, una función BlueprintCallable que dibuje con
  duración (ver `ATrafficNetwork::DrawDebugAt`). Jugando, el `Tick` anda normal.
- **Modelos descargados (D-062)**: STL/SketchUp no traen colores ni normales suaves; `import_traffic_model.py` borra
  logos y letras (piezas sueltas por cajas en `traffic_models.json`; texto grabado: se reemplaza la pieza), suaviza por
  ángulo y exporta normales. Vidrios opacos (Nanite no tiene transparencias). Licencia comercial SIEMPRE antes de usarlo.
- **Decals (D-060)**: en Unreal 5.8, crear el material poniendo primero el modo translúcido y después el tipo decal.
- **Blender → FBX**: el color exportado es el "Base Color" del nodo Principled BSDF, no
  `Material.diffuse_color` (ese es solo de la vista).
- **Mallas estáticas Blender → Unreal (D-056)**: colisión simple = objetos `UCX_<malla>_NN`
  convexos en el mismo FBX; sockets = empties `SOCKET_<nombre>` HIJOS de la malla. El eje Y se
  invierte (lo que en Blender está en +Y, en Unreal queda en −Y): piezas con "lado" (el mostrador
  de la caja) se modelan pensando en eso; ver `build_counter` en `make_gas_stations.py`.
- **Cerrar el editor (y `LiveCodingConsole`) antes de `git switch`, `pull` o `merge`.** Con Unreal
  abierto, Windows bloquea los `.uasset` y Git no puede borrarlos ni reemplazarlos: quedan como
  archivos sin rastrear y el siguiente `pull` aborta ("untracked working tree files would be
  overwritten"). Arreglo: cerrar el editor, comparar esas copias con la rama remota, borrarlas
  (`chmod u+w` si están de solo lectura) y repetir el `pull`. Para cerrar el editor desde la
  terminal sin perder nada: `Tools/Scripts/editor_close.sh`.
- **`main` local queda atrás**: las PR se mergean en GitHub; después hay que hacer
  `git switch main && git pull` (con el editor cerrado). Si no, `main` muestra el proyecto viejo
  y "behind by N".

## Estado actual

Fase 0 validada en el editor. Fase 1 — personaje en primera persona, sistema de
interacción y entrada/salida de un camión provisional (cámaras y teclas en D-011). Etapas
1.1 a 1.4 validadas en el editor (D-011 a D-013); 1.1b (borrar soporte táctil e `IA_Jump`)
hecha el 2026-10-15.
Fase 2 en la rama `fase-2/vehiculo`: 2.1 (mula) y 2.2 (Chaos, `DA_Truck_Mule`, volante
simulado, ruedas/cabina/volante animados; D-015 a D-018) validadas en el editor. En curso:
motor con arranque (E), caja secuencial (Shift/Ctrl), `BP_TruckBase`, suspensión neumática
(D-019), sonido de motor sintetizado (provisorio) y cambios sin tirón (D-020): validados.
Tablero, luces y freno de estacionamiento real se posponen al final (pedido del usuario).
Fase 3 (semirremolque) en curso en `fase-3/remolque`: 3.1 mula del semi (D-021) y 3.2
enganche con J (D-022), cámara del conjunto, tijera (hoy 135,6° en el DA, a pedido), colisión camión-semi y semi
nivelado: Fase 3 validada (2026-10-15). Fase 4 (primer trabajo) en curso en
`fase-4/trabajos`: 4.1 tablero de trabajos (D-023) validado. 4.2 estilo ETS2 (un semi cargado
por contrato en la playa; solo se engancha el del trabajo; resortes para carga; D-024) validado. 4.3 (Acopio del Sur a ~2,9 km, garita que asigna
puerta, dársenas sin marcas, brillo verde + J = entregado; D-025) validado. 4.4 (caja de
pago, descuento por demora, billetera en el HUD; D-026) validado: **Fase 4 validada
(2026-10-15)** y mergeada a `main`. Pendientes de la fase según VISION: documentación (carta
de porte, solo con fuentes argentinas verificadas) y gastos.
Fase 5 (inmersión): 5.0 guardado, 5.1 gasoil y estación, 5.2 necesidades, dormir y 5.3 reloj
del día validados y mergeados a `main` (D-027 a D-031). Pendiente de la fase: mate (al final).
Fase 6 (clima) validada en `fase-6/clima` (2026-10-15): calendario y sol real (D-032),
temperatura y tiempo en escalera con datos del SMN (D-033), lluvia, gotas, relámpagos, truenos y
viento (D-034). Pendientes: grabaciones reales (las busca el usuario) y efectos en el camión
(viento lateral: anotado, no se hace por ahora).
Luces y limpiaparabrisas (D-035, en la misma rama) validados en el editor (2026-10-15).
Carta de porte (D-036, misma rama): TAB muestra la tabla del chofer con la carta de porte del
trabajo (de aceptar a cobrar), entra animada, rueda = acercar la hoja y mouse = moverla; cinta
con los datos del chofer (ficticios: PENDIENTE tomarlos del perfil del jugador cuando exista
"Nueva partida"). Rueda sin la tabla = zoom chico de la cámara (D-037). Revisado con capturas,
pendiente de probar.
Linterna del chofer (D-038, misma rama): E a pie, alumbra hacia donde se mira; revisada con
capturas, pendiente de probar.
Fase 7 (Argentina 1:1, rutas primero; D-039) en `fase-7/mundo-real`: etapa 0 hecha (fuentes,
licencias, arquitectura, demarcación argentina). Piloto RN 8 Pilar → Pergamino. Etapa 1
(pipeline de rutas, D-040) hecha: grafo en `SourceArt/Geo/RN8/`. Adelantado (D-041): mapa de la
Argentina con la M y `L_Region_RN8` jugable en plano, ahora mapa por defecto (el de pruebas
`L_Proto_Depot` sigue para pruebas). ENTER reacomoda el camión y las rutas tienen demarcación
argentina (D-042). Relieve, terraplenes, puentes y distribuidores a distinto nivel (D-043); pueblos y ciudades de
la región con calles conectadas, manzanas y edificios en gris (D-045), con entradas reales y sin
casas pegadas a la autopista; cámara libre con Alt (D-046). Mojones cada 1 km y segunda región
RN 188 Junín - Lincoln, ahora mapa por defecto con el camión en Junín (D-047). Asfalto, veredas y hormigón del pack
MetaRoad: CitySample (`Content/UnrealDrive_CitySample`) con nuestras líneas argentinas (D-049).
El campo (D-050): eje amarillo en rutas de doble mano, alambrados, suelo de lotes, cultivos en
hileras, yuyos y grupos de plantas generados al jugar, lodo en caminos de tierra; revisado con
capturas, pendiente de probar.
Provincia de Buenos Aires (D-051 a D-053, ROADMAP "Fase 7.0"): 7.0.0 hecha (L_BuenosAires con
World Partition, marco común, agua opaca de OSM, suelo hundido bajo las lagunas). 7.0.1 Noroeste
completa: siete regiones (RN 8 y RN 8 norte, RN 188 en tres tramos, RN 7 y RN 7 oeste); la RN 8 y
la RN 7 se rehicieron con el armador por etapas (cola `701_arreglo`, 2026-10-19: todo bien, prueba
de la provincia 5/5, `verify_project` OK). MVP aligerado (D-054): sin caminos de tierra rurales,
agua apoyada en el suelo; probado por el usuario (2026-10-19). Contador de FPS en el HUD (abajo a
la derecha; `ArgenTruck.FPS 0` lo apaga). Sigue: **rendimiento** (~54 cuadros/s con 7 regiones;
juntar los `AFieldDressing`, perfilar) y prueba de cocinado. Un solo mapa para todo el país, con el
marco de Buenos Aires (D-055). 7.0.2 Corredor del Paraná (RN 9 Escobar - San Nicolás, RN 12 Zárate -
Brazo Largo) armada con la cola `702_parana` (2026-10-20); revisada por script, pendiente de probar.
Camión del juego (D-057): un "1114 trompudo" sin marcas con caja cerealera y acoplado de 3 ejes con
lanza articulada (BP_Truck1114 + BP_Acoplado), ya puesto en L_Proto_Depot y L_BuenosAires; probado
por script, pendiente de probar jugando.
Estaciones de servicio en Unreal (D-058): BP_GasStation_* (9) con surtidores y caja de cada marca; 3 de
prueba en L_Proto_Depot. En L_BuenosAires (D-059): 84 en sus lugares reales de OSM (las de ruta; las de
ciudad no entran), modelos variados; pendiente de probar jugando.
Noche más clara (luna 0,345 lux, nubes de noche apagadas, exposición mínima 0) y cielo estrellado que gira con la hora (D-061); revisado con
capturas, pendiente de probar jugando.
Fase 8 — tránsito con IA propia (D-062, plan en docs/TRAFFIC.md, aprobado 2026-10-20) en `fase-8/transito`: T0 (red de
carriles de las 9 regiones, con cruces preparados para semáforos) revisada por el usuario. T1 (un vehículo sigue su carril a la
velocidad del art. 51, frena antes de las curvas, elige en los cruces) validada por el usuario. T2 (sigue al de adelante con IDM y
se detiene detrás del camión del jugador) validada por el usuario. T3 (aparece y desaparece solo alrededor del jugador, por vía,
hora y ruta; nunca a la vista) probada por script (`simulate_traffic_ring.py` OK) y medida (~1 ms, 5-7 cuadros/s); pendiente
de probar jugando. Primer modelo de verdad: camioneta PICKUP_01 (STL descargado por el usuario, sin marcas, gris; licencia
PENDIENTE de confirmar), pendiente de probar jugando. T5 (cruces: ceder el paso por prioridad y por la derecha, no bloquear el cruce, 30 km/h en
cruces de pueblo) probada por script (`simulate_traffic_junction.py`); trabas ocasionales: las revisa el usuario jugando.
HUD del jugador nuevo (D-063: moderno, con íconos, F1; el viejo queda como HUD de desarrollo) revisado con capturas, pendiente
de probar jugando.
Menú principal (D-064, parte A): el juego abre con pantalla inicial (licencias) y menú con el camión de fondo; ESC (F10 en
el editor) lo abre en pausa; primera salida con pantalla de carga (imágenes, datos curiosos). Revisado con capturas, pendiente
de probar jugando. Siguen: Partidas guardadas (B) y Configuración (C).
Nueva partida (D-069/D-071, rama `fase-8/nueva-partida`): botón en el menú, empresa, ciudad de origen = cualquiera de Buenos
Aires (96 galpones, uno por pueblo, ver D-071), "Camión 619" usado de 650.000 km, $2.000.000, cinemática provisoria de 10 s y
arranque en el galpón (chofer parado, camión en el playón, acoplado suelto adentro); la partida anterior queda en
Saved/SaveGames/Respaldos. Los otros galpones tienen cartel SE VENDE (F para comprar, +3 lugares de camión, menú "Garages";
no se venden). "Continuar" = la última partida guardada (apagado sin partida). Probada por script (`capture_newgame.sh`),
pendiente de probar jugando.
Ciudad de prueba (D-065): manzana y plaza en L_Proto_Depot con cordón, veredas argentinas de 5 colores, casas descargadas
pintadas, faroles (19:30 a 6:30), luz en ventanas de noche y árboles con colisión; `ArgenTruck.Mapa 2` / `1` para ir y volver. Revisada con capturas, pendiente
de probar jugando; licencia de los modelos PENDIENTE. **Junín entero** con este sistema en L_BuenosAires (D-066, cola
`junin`; sin campo adentro de la ciudad): medido ~70 cuadros/s. **Toda la provincia** (D-067): todos los pueblos con el sistema
nuevo, nada a 200 m de las rutas, calles con el asfalto de las rutas, banquina de 3 m con pasto corto y alto, cultivos del
usuario (maíz, trigo, sembrado, arado) y lotes vacíos de color, montes con los árboles de la ciudad (cola `provincia_ciudades`);
pendiente de probar jugando.
Acoplado cerealero de 4 ejes y 16 cubiertas (D-068) desde la carrocería y las ruedas del usuario: 11 combinaciones de
colores (DT_TrailerPaints, por unidad, se ven jugando) y "TRANSPORTE ARGENTRUCK" en los costados y atrás de la lona; playón
con los 11 en L_Proto_Depot (ArgenTruck.Mapa 2). Revisado con capturas, pendiente de probar jugando y de engancharlo al 1114
(licencia de los modelos PENDIENTE).
Hallazgo: huecos sin calle entre regiones (RN 188 a 437 m de la RN 188 oeste, RN 7 a 2,8 km): ver D-062.
Después, Fase 8 (estaciones, hoteles, empresas y trabajos sobre el mapa real). Adelantado (D-056):
estaciones de servicio de 3 marcas ficticias (CPF, Maxion, Bhell) x 3 modelos, por código en Blender,
con minimercado transitable y sockets para surtidores y caja; scripts revisados con planos, pendiente
correr Blender e importar a Unreal.
Actualizar esta sección y docs/ROADMAP.md al cerrar cada etapa.
