// GeoReference.h
// Dice DÓNDE de la Argentina queda un mapa del juego: cada mapa (de región, como L_Region_RN8, o
// de provincia, como L_BuenosAires con todas sus rutas: D-051) tiene uno, con la proyección con la que se generó (Tools/GeoPipeline, D-040) y los mojones de
// su ruta. Con eso convierte una posición del juego en longitud/latitud y en "km de ruta".
// Ejemplo: el camión en (-4.912.000, -2.110.000, 30) cm -> lon -59,47, lat -34,25 -> "RN 8, km 112".
// Un mapa sin GeoReference (como L_Proto_Depot, el de pruebas) no tiene ubicación real.
// Lo coloca y llena Tools/EditorPython/setup_region.py desde SourceArt/Geo/<región>/region.json.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GeoReference.generated.h"

/** Un mojón: ruta, km y dónde está (metros de la región: x = este, y = norte). */
USTRUCT(BlueprintType)
struct FGeoKmPost
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo")
	int32 Km = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo")
	FVector2D XY = FVector2D::ZeroVector;

	/** Ruta del mojón (un mapa de provincia tiene varias). Vacío = la RouteRef del mapa. Ejemplo: "RN 188". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo")
	FString Route;
};

UCLASS()
class AGeoReference : public AActor
{
	GENERATED_BODY()

public:
	AGeoReference();

	/** El GeoReference del mapa actual (o nulo si el mapa no tiene ubicación real). */
	static AGeoReference* Get(const UObject* WorldContextObject);

	/**
	 * Longitud/latitud (grados) de un punto del mundo. Ejemplo: el origen del mapa (0, 0) ->
	 * el mojón de inicio (RN 8 km 54: -58,700 / -34,464).
	 */
	UFUNCTION(BlueprintPure, Category="Geo")
	FVector2D WorldToLonLat(const FVector& WorldLocation) const;

	/**
	 * Mojón más cercano y a cuántos metros está. Devuelve false si no hay mojones.
	 * Ejemplo: a 300 m del km 112 -> OutKm 112, OutMeters 300.
	 */
	UFUNCTION(BlueprintPure, Category="Geo")
	bool FindNearestKmPost(const FVector& WorldLocation, int32& OutKm, float& OutMeters) const;

	/**
	 * Igual, con la ruta del mojón (en un mapa con varias rutas, D-051).
	 * Ejemplo: cerca de Junín -> OutRoute "RN 188", OutKm 158, OutMeters 420.
	 */
	UFUNCTION(BlueprintPure, Category="Geo")
	bool FindNearestRouteKm(const FVector& WorldLocation, FString& OutRoute, int32& OutKm, float& OutMeters) const;

	/** Nombre de la región. Ejemplo: "RN 8 Pilar - Pergamino". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo")
	FString RegionName;

	/** Ruta de los mojones. Ejemplo: "RN 8". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo")
	FString RouteRef;

	/** Proyección Transversal de Mercator de la región: centro (grados, WGS84). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo|Proyección")
	double Lat0 = 0.0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo|Proyección")
	double Lon0 = 0.0;

	/** Dónde cae el (0, 0) del mapa en la proyección (metros este/norte del centro). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo|Proyección")
	double OriginEasting = 0.0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo|Proyección")
	double OriginNorthing = 0.0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geo")
	TArray<FGeoKmPost> KmPosts;
};
