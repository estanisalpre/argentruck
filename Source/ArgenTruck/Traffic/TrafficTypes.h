// TrafficTypes.h
// DATOS del tránsito (Fase 8; D-062, docs/TRAFFIC.md), fuera del código:
//   FTrafficSpeedLimitRow   una fila de DT_SpeedLimits: velocidad máxima por tipo de vía y de vehículo
//                           (art. 51 de la Ley 24.449). Ejemplo: fila "Rural" -> autos 110, camiones 80.
//   UTrafficVehicleSpec     cómo es un tipo de vehículo del tránsito (DA_TV_*): tamaño, aceleración,
//                           frenada, velocidad máxima, cuánto se anima en las curvas, malla.
//   UTrafficSettings        el tránsito en general (DA_Traffic): la tabla de velocidades, los tipos de
//                           vehículo y el "perfil" de los conductores.
// Los usa UTrafficSubsystem. Unidades: m, m/s², km/h (como se piensan); el código pasa a cm.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/DataTable.h"
#include "Traffic/TrafficLaneGraph.h"
#include "TrafficTypes.generated.h"

class UStaticMesh;
class UMaterialInterface;

/** Tipo de vehículo para la velocidad máxima legal (columnas de DT_SpeedLimits). */
UENUM(BlueprintType)
enum class ETrafficVehicleKind : uint8
{
	Moto,
	Car,      // autos familiares
	Pickup,   // camionetas
	Van,      // utilitarios y furgones (hasta 3.500 kg: mismos límites que los autos)
	Truck,    // camiones
	Bus       // ómnibus y micros
};

/**
 * Velocidad máxima (km/h) en un tipo de vía. El nombre de la fila es la categoría de la vía
 * (Rural, SemiMotorway, Motorway, RouteUrban, UrbanAvenue, UrbanStreet). Fuente: art. 51 Ley 24.449.
 */
USTRUCT(BlueprintType)
struct FTrafficSpeedLimitRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Velocidad") float MotoKmh = 110.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Velocidad") float CarKmh = 110.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Velocidad") float PickupKmh = 110.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Velocidad") float VanKmh = 110.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Velocidad") float TruckKmh = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Velocidad") float BusKmh = 90.f;

	/** La columna de un tipo de vehículo. Ejemplo: Get(Truck) en "Rural" -> 80. */
	float Get(ETrafficVehicleKind Kind) const;
};

/** Un tipo de vehículo del tránsito (DA_TV_<Id>). */
UCLASS(BlueprintType)
class ARGENTRUCK_API UTrafficVehicleSpec : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Para la velocidad máxima legal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tipo")
	ETrafficVehicleKind Kind = ETrafficVehicleKind::Car;

	/** Largo, ancho y alto (m). Ejemplo: auto familiar 4,0 x 1,75 x 1,5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tamaño")
	FVector SizeM = FVector(4.0, 1.75, 1.5);

	/** Aceleración máxima (m/s²). Ejemplo: auto 2,0; camión cargado 0,6. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo", meta=(ClampMin="0.1"))
	float MaxAccel = 2.0f;

	/** Frenada normal (m/s²): la que usa para frenar antes de una curva o un cruce. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo", meta=(ClampMin="0.1"))
	float ComfortDecel = 2.0f;

	/** Frenada máxima (m/s²), de emergencia. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo", meta=(ClampMin="0.1"))
	float MaxDecel = 7.0f;

	/** Velocidad máxima del vehículo (km/h), aunque la ruta deje más. Ejemplo: furgón 105. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo")
	float MaxSpeedKmh = 140.f;

	/** Cuánta aceleración de costado acepta en una curva (m/s²): más = dobla más rápido.
	 *  Ejemplo: 2,5 en un auto -> una curva de 100 m de radio a ~57 km/h. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo", meta=(ClampMin="0.3"))
	float LateralAccel = 2.5f;

	/** Distancia en el tiempo con el de adelante (s), andando. Ejemplo: 1,5 s a 90 km/h = 37 m. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo", meta=(ClampMin="0.3"))
	float TimeHeadway = 1.5f;

	/** Distancia con el de adelante quieto (m). Ejemplo: 3 m detrás del camión parado. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Manejo", meta=(ClampMin="0.5"))
	float MinGapM = 3.0f;

	/** Malla de la carrocería: con el origen en el piso, en el medio, mirando a +X. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto")
	TObjectPtr<UStaticMesh> Mesh;

	/** true = la malla es un cubo de 1 m que se estira a SizeM (los vehículos de prueba, cajas). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto")
	bool bStretchMesh = true;

	/** Color de la pintura. En las cajas, el del material; en los modelos, la ranura "Paint" (M_TV_Paint). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto")
	FLinearColor Color = FLinearColor(0.1f, 0.3f, 0.9f);

	/** Rueda (una IZQUIERDA con el centro en el origen; las derechas se espejan). Vacía = sin ruedas aparte. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto")
	TObjectPtr<UStaticMesh> WheelMesh;

	/** Centro de cada rueda respecto del origen del vehículo (cm). Y > 0 = lado derecho (se espeja). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto")
	TArray<FVector> WheelOffsets;

	/** Radio de las ruedas (cm): para que giren a la velocidad justa. Ejemplo: 38,5 en una camioneta. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aspecto", meta=(ClampMin="1"))
	float WheelRadius = 35.f;

	/** Cuántos de este tipo EN RUTA, en relación a los otros. Ejemplo: 3 = tres veces más que uno con 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tipo", meta=(ClampMin="0"))
	float Weight = 1.f;

	/** Cuántos de este tipo EN LOS PUEBLOS (calles y avenidas). Ejemplo: motos 15, camiones con semi 2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tipo", meta=(ClampMin="0"))
	float WeightTown = 1.f;
};

/** El tránsito en general (DA_Traffic). */
UCLASS(BlueprintType)
class ARGENTRUCK_API UTrafficSettings : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Velocidades máximas por vía y vehículo (DT_SpeedLimits, filas FTrafficSpeedLimitRow). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reglas")
	TObjectPtr<UDataTable> SpeedLimits;

	/** Tipos de vehículo que aparecen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Vehículos")
	TArray<TObjectPtr<UTrafficVehicleSpec>> Vehicles;

	/** Material de los vehículos de prueba (con un parámetro de color "Color"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Vehículos")
	TObjectPtr<UMaterialInterface> TestMaterial;

	/**
	 * Cuánto respeta la máxima cada conductor (se sortea uno por vehículo, entre estos dos).
	 * Ejemplo: 0,92 - 1,05 -> en una ruta de 110, unos van a 101 y otros a 115. Supuesto de diseño.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Conductores")
	float DriverSpeedMin = 0.92f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Conductores")
	float DriverSpeedMax = 1.05f;

	/** Hasta dónde mira adelante para frenar antes de las curvas (m). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Conductores", meta=(ClampMin="20"))
	float LookAheadM = 160.f;

	/** Máximo de vehículos a la vez. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cantidad", meta=(ClampMin="0"))
	int32 MaxVehicles = 70;

	/**
	 * Vehículos por km de CARRIL según el tipo de vía, a la hora de más tránsito (supuesto de diseño).
	 * Ejemplo: Rural 0,5 -> en una ruta de doble mano, uno cada ~2 km por mano.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cantidad")
	TMap<ETrafficRoadCategory, float> DensityPerKm;

	/** Cuánto tránsito hay a cada hora (24 valores, 0 = medianoche; 1 = el de DensityPerKm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cantidad")
	TArray<float> HourFactor;

	/** Más o menos tránsito en una ruta (por su número). Ejemplo: RN7 1,5 = la mitad más que lo normal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cantidad")
	TMap<FName, float> RouteDensity;

	/** Más o menos CAMIONES en una ruta. Ejemplo: RN8 1,8 -> casi el doble de camiones que lo normal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cantidad")
	TMap<FName, float> RouteTruckFactor;

	/** Aparecen entre estas distancias del jugador (m); desaparecen más allá de DespawnM. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aparecer")
	float SpawnMinM = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aparecer")
	float SpawnMaxM = 1800.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aparecer")
	float DespawnM = 2300.f;

	/** Adelante (a la vista), no aparecen más cerca que esto (m): así nadie aparece de golpe delante tuyo. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Aparecer")
	float VisibleSpawnMinM = 1300.f;
};
