// TruckMovementComponent.h
// Movimiento con ruedas de Chaos que toma sus números del Data Asset del vehículo (UVehicleSpec:
// UTruckSpec para tractores, UTrailerSpec para semis). Justo antes de que Chaos cree la física,
// copia masa, centro de masa y aerodinámica (y en tractores, motor y caja). Ejemplo: cambiar MassKg en DA_Truck_Mule cambia la masa al próximo Play,
// sin tocar el Blueprint.

#pragma once

#include "CoreMinimal.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "TruckMovementComponent.generated.h"

class UVehicleSpec;
struct FTruckAxleSpec;

UCLASS()
class UTruckMovementComponent : public UChaosWheeledVehicleMovementComponent
{
	GENERATED_BODY()

public:
	/**
	 * Vuelve a calcular masa y centro de masa (Spec + carga) y los aplica al cuerpo que YA existe,
	 * sin rearmar la física. Ejemplo: un semi aparece vacío (7 t), se le asigna la carga de un
	 * contrato y pasa a 31 t.
	 */
	void RefreshMass();

protected:
	/** Aplica el Spec del camión y recién después deja que Chaos cree el vehículo. */
	virtual void OnCreatePhysicsState() override;

private:
	/** Copia los valores del vehículo (no los de las ruedas) a la configuración de Chaos. */
	void ApplySpec(const UVehicleSpec& VehicleSpec);

	/** Masa y centro de masa: los del Spec más la carga del dueño, si lleva (ver ApplySpec). */
	void ApplyMass(const UVehicleSpec& VehicleSpec);

	/**
	 * Chaos lee las ruedas de su CLASE (BP_*_Wheel*), no del Spec. Si no coinciden, avisa en
	 * el log cómo arreglarlo. Ejemplo: "wheel_fl: SpringRate 3000 en la rueda, 5000 en el Spec".
	 */
	void WarnIfWheelsDifferFromSpec(const UVehicleSpec& Spec) const;
};
