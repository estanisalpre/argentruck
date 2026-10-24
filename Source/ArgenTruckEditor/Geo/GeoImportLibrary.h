// GeoImportLibrary.h
// Herramientas de editor de la Fase 7 (D-039 a D-041): convierten la salida del pipeline
// geográfico (SourceArt/Geo, JSON) en assets de Unreal. Se usan desde los scripts de Python
// (Tools/EditorPython/setup_country_map.py y setup_region.py).
// Ejemplo (Python):
//   unreal.GeoImportLibrary.import_country_map("C:/.../country.json", da_country_map)
//   meshes, locations = unreal.GeoImportLibrary.build_road_meshes(roads, "/Game/.../Roads", ...)

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GeoImportLibrary.generated.h"

class UCountryMapData;
class UFieldZoneMap;
class UTrafficLaneGraph;
class UCityCatalog;
class UCityLightsSpec;
class UMaterialInterface;
class UStaticMesh;

/**
 * Cómo se ve una clase de ruta en la malla provisoria (plana). Ejemplo: autopista = 3,65 m por
 * carril + 4 m de banquinas, 10 cm sobre el piso.
 */
USTRUCT(BlueprintType)
struct FRoadClassProfile
{
	GENERATED_BODY()

	/** Ancho de cada carril, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ruta")
	float LaneWidthM = 3.5f;

	/** Ancho extra total (banquinas pavimentadas), m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ruta")
	float ExtraWidthM = 1.f;

	/** Altura sobre el piso, m: las más importantes van arriba para no "pelearse" en los cruces. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ruta")
	float HeightM = 0.03f;

	/** ¿Lleva demarcación? (las de tierra nunca). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	bool bMarkings = true;

	/** Ancho de las líneas de borde y de las de eje/carril, m (Manual DNV, tabla 3.2). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float EdgeLineM = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float LaneLineM = 0.15f;

	/** Borde izquierdo amarillo (autovía: calzadas separadas pero con cruces); blanco en autopista. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	bool bLeftEdgeYellow = false;

	/** Calle de pueblo: otro material (StreetMaterial), sin pintura. Ejemplo: residential. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ruta")
	bool bStreet = false;
};

/**
 * Reglas comunes de la demarcación (Manual de Señalamiento Horizontal de la DNV, D-039).
 * Ejemplo: trazos de 3 m cada 12 m; doble amarilla en curvas de menos de 450 m de radio.
 */
USTRUCT(BlueprintType)
struct FRoadMarkingStyle
{
	GENERATED_BODY()

	/** Trazo pintado y vacío de las líneas discontinuas, m (rural: 3 / 9). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float DashM = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float GapM = 9.f;

	/** Altura de la pintura sobre la calzada, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float PaintHeightM = 0.015f;

	/** En rutas de doble mano: curvas más cerradas que esto llevan doble amarilla (no se puede pasar). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float NoPassingRadiusM = 450.f;

	/** La doble amarilla empieza y termina esto antes y después de la curva o el puente, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float NoPassingExtendM = 100.f;

	/** Sin pintura a menos de esto de un cruce (ahí se juntan las calzadas), m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float JunctionClearM = 15.f;

	/** Separación entre las dos líneas de la doble amarilla, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Demarcación")
	float DoubleLineGapM = 0.12f;
};

/**
 * Obras de la ruta: terraplenes, puentes y pilares (D-043).
 * Ejemplo: talud 1:3 (por cada metro de alto, 3 de ancho); viaducto con tablero de 1,2 m,
 * barandas de hormigón de 0,9 m y pilares de 1,2 m cada 30 m.
 */
USTRUCT(BlueprintType)
struct FRoadStructureStyle
{
	GENERATED_BODY()

	/** Ancho del talud del terraplén por metro de alto. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float SlopeRatio = 3.f;

	/** Espesor del tablero de los puentes, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float DeckThicknessM = 1.2f;

	/** Baranda de hormigón (tipo New Jersey simplificada): alto y ancho, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float BarrierHeightM = 0.9f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float BarrierWidthM = 0.4f;

	/** Pilares: cada cuánto, de qué lado y desde qué altura libre bajo el tablero se ponen, m. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float PillarSpacingM = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float PillarSizeM = 1.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Obras")
	float PillarMinClearanceM = 2.f;
};

UCLASS()
class UGeoImportLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Llena el Data Asset del mapa de la Argentina con SourceArt/Geo/Argentina/country.json.
	 * Devuelve false si el archivo no se pudo leer. Ejemplo: 24 provincias, 144 rutas, 578 ciudades.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static bool ImportCountryMap(const FString& JsonFile, UCountryMapData* Target);

	/**
	 * Arma las mallas de las rutas de una región desde su roads.json: cada tramo es una cinta del
	 * ancho de su clase (carriles x ancho + banquinas) a la altura de cada punto ("z", si
	 * build_terrain.py la calculó), con su DEMARCACIÓN (Manual de la DNV, ver Style), los TALUDES
	 * del terraplén hasta el piso ("zg") y, en los puentes, tablero, barandas y pilares
	 * (Structures). Todo cortado en celdas cuadradas de
	 * CellSizeM metros (una malla por celda, con colisión). Devuelve las mallas creadas y, en
	 * OutLocations, dónde va cada una (centro de su celda, en cm).
	 * Profiles: clase de OSM sin "_link" -> perfil ("motorway", "primary"...); "default" para el resto.
	 * Ejemplo: RN 8 con celdas de 2 km -> ~250 mallas en /Game/ArgenTruck/World/Regions/RN8/Roads.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static TArray<UStaticMesh*> BuildRoadMeshes(const FString& RoadsJsonFile, const FString& PackageFolder,
		const TMap<FString, FRoadClassProfile>& Profiles, const FRoadMarkingStyle& Style, const FRoadStructureStyle& Structures,
		UMaterialInterface* PavedMaterial, UMaterialInterface* UnpavedMaterial, UMaterialInterface* WhitePaint,
		UMaterialInterface* YellowPaint, UMaterialInterface* EmbankmentMaterial, UMaterialInterface* ConcreteMaterial,
		UMaterialInterface* StreetMaterial, float CellSizeM, TArray<FVector>& OutLocations);

	/**
	 * Arma las MANZANAS (vereda con cordón) y los EDIFICIOS de OSM de una región desde
	 * towns_geom.json (build_towns.py), en celdas de CellSizeM, con colisión.
	 * Ejemplo: RN 8 -> 6.382 manzanas y 41.287 edificios (casi todos de Pergamino).
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static TArray<UStaticMesh*> BuildTownMeshes(const FString& TownsJsonFile, const FString& PackageFolder,
		UMaterialInterface* SidewalkMaterial, UMaterialInterface* WallMaterial, UMaterialInterface* RoofMaterial,
		float CellSizeM, TArray<FVector>& OutLocations);

	/**
	 * Pone las CASAS GENERADAS de towns_geom.json como instancias de una caja (una sola malla
	 * repetida: liviano aunque sean 140.000): un actor por celda con un componente de instancias.
	 * Crea la caja (SM_HouseBox, Nanite) en PackageFolder. Devuelve cuántas casas puso.
	 * Ejemplo: Arrecifes -> 14.299 cajas de 8-12 m de frente, 1 o 2 pisos.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo", meta=(WorldContext="WorldContextObject"))
	static int32 SpawnHouseInstances(UObject* WorldContextObject, const FString& TownsJsonFile, const FString& PackageFolder,
		UMaterialInterface* Material, float CellSizeM, const FString& FolderPath);

	/**
	 * Arma el TERRENO de una región desde terrain.json + terrain.u16 (build_terrain.py): celdas de
	 * detalle (las de la cabecera, con un punto cada "spacing_m") cerca de las rutas y, debajo de
	 * todo, celdas grandes de "horizonte" (HorizonCellM, un punto cada HorizonSpacingM) hundidas
	 * HorizonDropM para que donde hay detalle no se vean. Todas con colisión.
	 * Ejemplo: RN 8 -> 460 celdas de 2 km (cada 40 m) + ~130 de horizonte de 10 km (cada 400 m).
	 */
	/**
	 * Llena un mapa de zonas del campo (D-050) desde fieldzones.png + fieldmask.json
	 * (build_fields.py), comprimido por corridas. Devuelve false si no pudo leerlos.
	 * Ejemplo: RN 188 -> 7.876 x 5.208 cuadraditos de 10 m en ~1 MB de corridas.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static bool ImportFieldZones(const FString& ZonesPngFile, const FString& MetaJsonFile, UFieldZoneMap* Target);

	/**
	 * Pone en un mapa de zonas los tramos de BANQUINA de roadside.json (build_roadside.py, D-067): la línea del medio de
	 * la franja de pasto a cada lado del asfalto de las rutas, pasada a cm de Unreal. Devuelve cuántos tramos.
	 * Ejemplo: RN 188 -> ~40.000 tramos; el generador del campo planta ahí el pasto corto y el alto.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static int32 ImportRoadside(const FString& RoadsideJsonFile, UFieldZoneMap* Target);

	/**
	 * Pone los ALAMBRADOS de fences.json (build_fields.py): cada tramo se parte en paños iguales
	 * de casi PanelLengthM (la malla del paño mide eso, con su poste al principio) apoyados en el
	 * suelo (rayo hacia abajo), y un poste al final. Un actor por celda con las instancias.
	 * Devuelve cuántos paños puso. Ejemplo: RN 188 -> ~94.000 paños de 12 m en 1.132 km.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo", meta=(WorldContext="WorldContextObject"))
	static int32 SpawnFenceInstances(UObject* WorldContextObject, const FString& FencesJsonFile, UStaticMesh* PanelMesh,
		UStaticMesh* PostMesh, float PanelLengthM, float CellSizeM, float CullDistanceM, const FString& FolderPath);

	/**
	 * Saca las instancias (p. ej. paños y postes de alambrado) que caen adentro de unos rectángulos, en los actores de las
	 * carpetas que empiezan con FolderPrefix (D-071: el lugar de cada galpón). Cada rectángulo es un transform (centro y
	 * giro) con medio tamaño HalfExtent (cm, en X e Y del rectángulo). Se mira el comienzo, el medio y el final de cada
	 * paño (va a lo largo de su X). Devuelve cuántas sacó. Ejemplo: 12 galpones -> 340 paños y postes menos.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo", meta=(WorldContext="WorldContextObject"))
	static int32 RemoveInstancesInBoxes(UObject* WorldContextObject, const FString& FolderPrefix, const TArray<FTransform>& Boxes,
		FVector2D HalfExtent);

	/**
	 * Mallas de AGUA de water.json (build_water.py, D-051): lagunas y lagos (polígonos ya
	 * triangulados, planos a su altura) y ríos, arroyos y canales (cintas de su ancho que siguen
	 * el relieve), en celdas de CellSizeM. Dos materiales: lagos y ríos (pack WaterMaterials).
	 * Ejemplo: RN 188 -> la laguna de Gómez y el río Salado en sus celdas de 2 km.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static TArray<UStaticMesh*> BuildWaterMeshes(const FString& WaterJsonFile, const FString& PackageFolder,
		UMaterialInterface* LakeMaterial, UMaterialInterface* RiverMaterial, float CellSizeM, TArray<FVector>& OutLocations);

	/**
	 * Grilla de carga de World Partition del mapa abierto (D-051): tamaño de celda y radio de
	 * carga de cada grilla, en metros. Python no puede (las propiedades son privadas): se
	 * cambian por reflexión, sirve para la grilla común (Runtime Hash Set) y la vieja (Spatial Hash).
	 * Ejemplo: (4000, 8000) -> celdas de 4 km que se cargan a menos de 8 km del jugador.
	 * Devuelve cuántas grillas cambió (0 = no es un mapa con World Partition).
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo", meta=(WorldContext="WorldContextObject"))
	static int32 ConfigureWorldPartitionStreaming(UObject* WorldContextObject, float CellSizeM, float LoadingRangeM);

	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static TArray<UStaticMesh*> BuildTerrainMeshes(const FString& TerrainJsonFile, const FString& PackageFolder,
		UMaterialInterface* Material, float HorizonCellM, float HorizonSpacingM, float HorizonDropM, TArray<FVector>& OutLocations);

	/**
	 * Llena la red de carriles del tránsito de una región (Fase 8, T0; D-062) desde lanes.json
	 * (build_lanes.py): tramos, carriles, conectores y cruces, pasados a cm de Unreal. Devuelve false si
	 * no pudo leerlo. Ejemplo: RN 188 -> 8.354 tramos, 16.644 carriles, 31.024 conectores.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static bool ImportTrafficLanes(const FString& LanesJsonFile, UTrafficLaneGraph* Target);

	/**
	 * Arma el PISO de las manzanas de city.json (city_blocks.py, D-065) en mallas por celda de CellSizeM: calle, cordón
	 * (arriba y su cara), las 5 veredas, el fondo de los lotes, el pasto de las plazas y las cazuelas de los árboles.
	 * GroupMaterials: un material por grupo, en el orden de "groups" del JSON (street, curb, sidewalk_0..4, lot, park, pit).
	 * Las baldosas quedan paralelas al cordón (UV en metros, girada con "uv_angle"). Con colisión (se camina y se maneja).
	 * Ejemplo: la manzana de prueba -> 1 malla con 10 materiales.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo")
	static TArray<UStaticMesh*> BuildCityMeshes(const FString& CityJsonFile, const FString& PackageFolder,
		const TArray<UMaterialInterface*>& GroupMaterials, float CellSizeM, TArray<FVector>& OutLocations);

	/**
	 * Pone lo que va ARRIBA de las manzanas de city.json (D-065): casas, edificios y muros (con su color de pared en los
	 * datos de cada instancia), faroles (con su retraso) y árboles, como instancias de las mallas de Catalog, en un
	 * ACityProps por celda. Devuelve cuántas instancias puso. Ejemplo: manzana de prueba -> 36 + 24 + 40.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Geo", meta=(WorldContext="WorldContextObject"))
	static int32 SpawnCityProps(UObject* WorldContextObject, const FString& CityJsonFile, UCityCatalog* Catalog,
		UCityLightsSpec* LightsSpec, float CellSizeM, const FString& FolderPath);
};
