// TrailerSpec.h
// Especificación de un modelo de semirremolque (Data Asset DA_Trailer_*): masa y centro de
// masa (de UVehicleSpec) y su eje (todos los ejes del semi son iguales: un tridem usa el mismo
// valor para las 6 ruedas). No tiene motor: lo arrastra el tractor.
// Ejemplo: DA_Trailer_Mule tiene MassKg = 7000 y Axle.SpringRate = 720 N/cm.

#pragma once

#include "CoreMinimal.h"
#include "Vehicles/VehicleSpec.h"
#include "TrailerSpec.generated.h"

UCLASS(BlueprintType)
class UTrailerSpec : public UVehicleSpec
{
	GENERATED_BODY()

public:
	UTrailerSpec()
	{
		MassKg = 7000.f;
		CenterOfMass = FVector(-600.f, 0.f, 170.f);
		DragCoefficient = 0.5f;
	}

	/** Suspensión, neumáticos y frenos de todos los ejes del semi. */
	UPROPERTY(EditAnywhere, Category="Ejes")
	FTruckAxleSpec Axle;

	virtual const FTruckAxleSpec& GetAxleSpecForWheel(bool bSteeringWheel) const override { return Axle; }
};
