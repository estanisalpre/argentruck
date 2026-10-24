// CityTypes.h
// Datos de las CIUDADES (D-065): qué malla es cada modelo del armado de manzanas (DA_CityCatalog) y cómo se
// prenden los faroles (DA_CityLights). Los arma setup_city.py; los usa el armado en el editor
// (UGeoImportLibrary::SpawnCityProps) y, jugando, UStreetLightSubsystem.
// Ejemplo: en city.json dice "m": "CITY_HOUSE" -> DA_CityCatalog.Models["CITY_HOUSE"].Mesh = SM_City_CITY_HOUSE.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "CityTypes.generated.h"

class UStaticMesh;
class UMaterialParameterCollection;

/** Un modelo de la ciudad: su malla y lo que hace falta para ponerlo. */
USTRUCT(BlueprintType)
struct FCityModel
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	TObjectPtr<UStaticMesh> Mesh;

	/** house, building, special, wall, lamp o tree (de catalog.json). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	FName Kind;

	/**
	 * Lo clara que es la pared original (0..1): el material divide por esto para que el color nuevo conserve las
	 * sombras de la textura. Ejemplo: pared blanca 0,8 -> una parte de 0,4 queda con la mitad del color nuevo.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	float WallLum = 1.f;

	/** Farol: dónde está la lámpara respecto del pie del poste (cm; el brazo va hacia +Y). Ejemplo: (0, 205, 780). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	FVector LightOffset = FVector::ZeroVector;
};

/** Todos los modelos de la ciudad por su nombre de catalog.json (DA_CityCatalog). */
UCLASS(BlueprintType)
class ARGENTRUCK_API UCityCatalog : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	TMap<FName, FCityModel> Models;

	/**
	 * Hasta qué distancia de la cámara se dibujan (m; 0 = siempre), por tipo de modelo: los árboles (sin Nanite, por las
	 * hojas recortadas) son lo que más cuesta de una ciudad, y de lejos casi no se ven. Se desvanecen en el último 20 %.
	 * Ejemplo: árboles 350 -> a 280 m empiezan a desaparecer, a 350 m ya no están. Lo aplica SpawnCityProps (rearmar).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Rendimiento", meta=(ClampMin="0"))
	float TreeCullDistanceM = 350.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Rendimiento", meta=(ClampMin="0"))
	float LampCullDistanceM = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Rendimiento", meta=(ClampMin="0"))
	float BuildingCullDistanceM = 0.f;
};

/**
 * Cómo se prenden los FAROLES (DA_CityLights). Cada farol tiene un retraso propio (como las fotocélulas: no se
 * prenden todos juntos). Solo los más cercanos al jugador tienen luz de verdad (las luces cuestan); en todos se
 * prende la lámpara (material M_CityLamp, con la hora de MPC_City).
 * Ejemplo: OnHour 19,5 y SpreadMinutes 12 -> se van prendiendo entre las 19:30 y las 19:42.
 */
UCLASS(BlueprintType)
class ARGENTRUCK_API UCityLightsSpec : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Hora en que se prenden (19,5 = 19:30) y en que se apagan (6,5 = 6:30). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Horario", meta=(ClampMin="0", ClampMax="24"))
	float OnHour = 19.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Horario", meta=(ClampMin="0", ClampMax="24"))
	float OffHour = 6.5f;

	/** Hasta cuántos minutos (del juego) de diferencia entre un farol y otro. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Horario", meta=(ClampMin="0"))
	float SpreadMinutes = 12.f;

	/** Luz: candelas (como los faros de los vehículos), color (Kelvin: 2900 = amarillenta, no blanca) y alcance (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz", meta=(ClampMin="0"))
	float Intensity = 400.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz", meta=(ClampMin="1000", ClampMax="12000"))
	float Temperature = 2900.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz", meta=(ClampMin="0"))
	float AttenuationRadius = 1800.f;

	/** Cono de la luz hacia abajo (grados): pleno hasta Inner, se desvanece hasta Outer. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz")
	float InnerCone = 45.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz")
	float OuterCone = 72.f;

	/**
	 * Con sol, cuánto queda de la luz (0..1), igual que los faros de los vehículos (D-035): el mundo usa una escala de luz
	 * no física (sol de 10 lux) y a las 19:30 de verano todavía es de día. Ejemplo: 0,008 -> de día casi no se nota en el piso.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz", meta=(ClampMin="0", ClampMax="1"))
	float DaylightLightFactor = 0.008f;

	/** Sombras de los faroles (caras: apagadas por defecto). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Luz")
	bool bCastShadows = false;

	/** Cuántas luces de verdad como mucho, y hasta qué distancia del jugador (m). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Rendimiento", meta=(ClampMin="0", ClampMax="256"))
	int32 MaxLights = 40;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Rendimiento", meta=(ClampMin="10"))
	float MaxDistanceM = 260.f;

	/** Parámetros globales que lee M_CityLamp: "Hour", "OnHour", "OffHour" y "Daylight" (0 noche .. 1 día) (MPC_City). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto")
	TObjectPtr<UMaterialParameterCollection> Params;
};
