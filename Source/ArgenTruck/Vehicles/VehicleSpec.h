// VehicleSpec.h
// Base común de las especificaciones de vehículos (Data Assets): lo que comparte cualquier
// vehículo con ruedas de Chaos -masa, centro de masa, aerodinámica y ejes-. De ella heredan
// UTruckSpec (tractor: además motor, caja, volante...) y UTrailerSpec (semirremolque).
// Ejemplo: UTruckMovementComponent aplica MassKg y CenterOfMass de cualquier UVehicleSpec.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "UObject/Interface.h"
#include "VehicleSpec.generated.h"

/** Suspensión, neumáticos y frenos de UN eje (se aplica a sus dos lados). */
USTRUCT(BlueprintType)
struct FTruckAxleSpec
{
	GENERATED_BODY()

	/** Rigidez del resorte, N/cm. Ejemplo: 5000 con 27.000 N por rueda => se hunde ~5 cm. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="1"))
	float SpringRate = 3000.f;

	/** Fuerza del resorte independiente del recorrido, N. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="0"))
	float SpringPreload = 0.f;

	/** Amortiguación: 0 = rebota mucho, 1 = vuelve sin rebotar (más lento). */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="0", ClampMax="2"))
	float DampingRatio = 0.5f;

	/** Recorrido hacia arriba (compresión) y hacia abajo (extensión), cm. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(Units="cm", ClampMin="1"))
	float MaxRaise = 10.f;

	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(Units="cm", ClampMin="1"))
	float MaxDrop = 10.f;

	/** Barra estabilizadora (resistencia a inclinarse en curva): 1 = normal, menos = se inclina más. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="0"))
	float RollbarScaling = 0.15f;

	/** Agarre lateral del neumático (cuánta fuerza hace al doblar). */
	UPROPERTY(EditAnywhere, Category="Neumáticos", meta=(ClampMin="0"))
	float CorneringStiffness = 5000.f;

	/** Multiplicador general de fricción del neumático. */
	UPROPERTY(EditAnywhere, Category="Neumáticos", meta=(ClampMin="0"))
	float FrictionMultiplier = 3.f;

	/** Par de freno máximo por rueda, Nm. */
	UPROPERTY(EditAnywhere, Category="Frenos", meta=(ClampMin="0"))
	float MaxBrakeTorque = 8000.f;

	/** Par del freno de mano por rueda, Nm (0 = este eje no tiene freno de mano). */
	UPROPERTY(EditAnywhere, Category="Frenos", meta=(ClampMin="0"))
	float MaxHandbrakeTorque = 0.f;

	/** Ángulo máximo de las ruedas, grados (0 = el eje no dobla). */
	UPROPERTY(EditAnywhere, Category="Dirección", meta=(Units="Degrees", ClampMin="0", ClampMax="60"))
	float MaxSteerAngle = 0.f;
};


/** Especificación común de un vehículo. Abstracta: se usa UTruckSpec o UTrailerSpec. */
UCLASS(Abstract, BlueprintType)
class UVehicleSpec : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Masa del vehículo vacío, kg. La carga se sumará en la Fase 4. */
	UPROPERTY(EditAnywhere, Category="Chasis", meta=(Units="Kilograms", ClampMin="100"))
	float MassKg = 8500.f;

	/** Centro de masa respecto del origen del vehículo, cm. */
	UPROPERTY(EditAnywhere, Category="Chasis")
	FVector CenterOfMass = FVector(55.f, 0.f, 110.f);

	/** Coeficiente aerodinámico (Cd). Un tractor: ~0,6–0,8. */
	UPROPERTY(EditAnywhere, Category="Chasis", meta=(ClampMin="0"))
	float DragCoefficient = 0.7f;

	/**
	 * Qué eje del Spec corresponde a una rueda. Ejemplo: en un tractor, la rueda que dobla usa
	 * FrontAxle; en un semi, todas usan Axle.
	 */
	virtual const FTruckAxleSpec& GetAxleSpecForWheel(bool bSteeringWheel) const
	{
		static const FTruckAxleSpec Default;
		return Default;
	}
};

/**
 * Lo implementa todo vehículo que tiene un UVehicleSpec (ATruckVehicle, ATrailerVehicle), para
 * que UTruckMovementComponent lo encuentre sin saber de qué tipo es.
 */
UINTERFACE(MinimalAPI, meta=(CannotImplementInterfaceInBlueprint))
class UVehicleSpecProvider : public UInterface
{
	GENERATED_BODY()
};

class IVehicleSpecProvider
{
	GENERATED_BODY()

public:
	virtual const UVehicleSpec* GetVehicleSpec() const = 0;

	/**
	 * Masa de la carga que lleva el vehículo, kg (se suma a la del Spec al crear la física).
	 * Ejemplo: un semi con 24 t de yerba devuelve 24000.
	 */
	virtual float GetCargoMassKg() const { return 0.f; }

	/** Dónde está el centro de esa carga, cm (relativo al vehículo). */
	virtual FVector GetCargoCenterOfMass() const { return FVector::ZeroVector; }
};
