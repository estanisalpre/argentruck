// CountryMapData.h
// Datos del MAPA DE LA ARGENTINA (tecla M): contorno del país (con Malvinas), provincias, rutas
// nacionales y ciudades, todo en longitud/latitud. Es el Data Asset DA_CountryMap, que se arma
// desde SourceArt/Geo/Argentina/country.json (Tools/GeoPipeline/build_country_map.py ->
// Tools/EditorPython/setup_country_map.py). Ver D-041.
// Ejemplo: Provinces[1] = {"Buenos Aires", rótulo en (-60.4, -36.6), anillos del contorno}.
// Fuentes: © colaboradores de OpenStreetMap (ODbL) y Natural Earth (dominio público).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "CountryMapData.generated.h"

/** Una línea o anillo en longitud/latitud. Ejemplo: el contorno de Entre Ríos. */
USTRUCT(BlueprintType)
struct FMapPolyline
{
	GENERATED_BODY()

	/** Puntos (X = longitud, Y = latitud), en grados. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FVector2D> Points;
};

/** Provincia: nombre, dónde va el rótulo y su contorno. */
USTRUCT(BlueprintType)
struct FMapProvince
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FString Name;

	/** Código ISO. Ejemplo: "AR-B" (Buenos Aires). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FString Iso;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FVector2D Label = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapPolyline> Rings;
};

/** Ruta nacional. Ejemplo: "RN 8" con sus tramos. */
USTRUCT(BlueprintType)
struct FMapRoute
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FString Ref;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapPolyline> Lines;
};

/** Ciudad o pueblo. Ejemplo: {"Pergamino", (-60.57, -33.89), 104.590 hab., ciudad}. */
USTRUCT(BlueprintType)
struct FMapCity
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FString Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FVector2D LonLat = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	int32 Population = 0;

	/** true = ciudad (place=city); false = pueblo (place=town). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	bool bCity = false;

	/** Capital de provincia o del país. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	bool bCapital = false;
};

/** Rótulo suelto. Ejemplo: "Islas Malvinas". */
USTRUCT(BlueprintType)
struct FMapLabel
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FString Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FVector2D LonLat = FVector2D::ZeroVector;
};

UCLASS(BlueprintType)
class UCountryMapData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Contorno del país (cada isla es un anillo). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapPolyline> Country;

	/** Tierra rellena: triángulos (de a 3 puntos) del contorno, para pintarla de otro color que el mar. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FVector2D> LandTriangles;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapProvince> Provinces;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapRoute> Routes;

	/** Ordenadas de más a menos habitantes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapCity> Cities;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	TArray<FMapLabel> Labels;

	/** Atribución que hay que mostrar. Ejemplo: "© colaboradores de OpenStreetMap (ODbL)". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mapa")
	FString Attribution;

	/**
	 * Provincia que contiene un punto (o vacío). Ejemplo: (-59.6, -34.2) -> "Buenos Aires".
	 * Prueba de "punto dentro del polígono" contra los anillos de cada provincia.
	 */
	FString FindProvince(const FVector2D& LonLat) const;

	/** Ciudad o pueblo más cercano y su distancia en km. Ejemplo: -> "San Antonio de Areco", 3,2 km. */
	const FMapCity* FindNearestCity(const FVector2D& LonLat, double& OutKm) const;
};
