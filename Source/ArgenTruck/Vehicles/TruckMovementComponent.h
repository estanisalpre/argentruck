// TruckMovementComponent.h
// Movimiento con ruedas de Chaos que toma sus números del Data Asset del camión (UTruckSpec).
// Justo antes de que Chaos cree la física, copia masa, centro de masa, aerodinámica, motor y
// caja desde el Spec. Ejemplo: cambiar MassKg en DA_Truck_Mule cambia la masa al próximo Play,
// sin tocar el Blueprint.

#pragma once

#include "CoreMinimal.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "TruckMovementComponent.generated.h"

class UTruckSpec;
struct FTruckAxleSpec;

UCLASS()
class UTruckMovementComponent : public UChaosWheeledVehicleMovementComponent
{
	GENERATED_BODY()

protected:
	/** Aplica el Spec del camión y recién después deja que Chaos cree el vehículo. */
	virtual void OnCreatePhysicsState() override;

private:
	/** Copia los valores del vehículo (no los de las ruedas) a la configuración de Chaos. */
	void ApplySpec(const UTruckSpec& Spec);

	/**
	 * Chaos lee las ruedas de su CLASE (BP_*_Wheel*), no del Spec. Si no coinciden, avisa en
	 * el log cómo arreglarlo. Ejemplo: "wheel_fl: SpringRate 3000 en la rueda, 5000 en el Spec".
	 */
	void WarnIfWheelsDifferFromSpec(const UTruckSpec& Spec) const;
};
