// TrailerDolly.h
// Tren delantero de un ACOPLADO (D-057): el eje de adelante con su plato giratorio y la LANZA.
// Es un vehículo de Chaos aparte (Chaos no articula dos cuerpos dentro de un mismo vehículo):
// la caja del acoplado (ATrailerVehicle) lo crea al empezar y lo une con el plato (solo gira en
// planta); el camión engancha la punta de la lanza (DrawbarEye) en su perno.
// Ejemplo: al doblar, el camión tira de la lanza hacia un costado; la lanza y este eje giran
// juntos (como en un acoplado de verdad) y la caja los sigue por el plato.

#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "Vehicles/VehicleSpec.h"
#include "TrailerDolly.generated.h"

class UTrailerSpec;

UCLASS(abstract)
class ATrailerDolly : public AWheeledVehiclePawn, public IVehicleSpecProvider
{
	GENERATED_BODY()

	/** Ojo de la lanza: el punto que se engancha en el perno del camión (lanza horizontal). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> DrawbarEye;

protected:
	/** Masa, centro de masa y eje del tren delantero. Ejemplo: DA_Trailer_AcopladoDolly. */
	UPROPERTY(EditDefaultsOnly, Category="Dolly")
	TObjectPtr<UTrailerSpec> Spec;

	/** Hueso de la lanza: gira (cabeceo) en su bisagra para que la punta llegue al perno. */
	UPROPERTY(EditDefaultsOnly, Category="Dolly|Lanza")
	FName DrawbarBoneName = TEXT("drawbar");

	/** Suelta, la lanza queda caída este ángulo (negativo = punta hacia abajo), grados. */
	UPROPERTY(EditDefaultsOnly, Category="Dolly|Lanza", meta=(Units="Degrees"))
	float DrawbarRestPitch = -6.f;

	/** Máximo que sube o baja la lanza, grados. */
	UPROPERTY(EditDefaultsOnly, Category="Dolly|Lanza", meta=(Units="Degrees", ClampMin="0", ClampMax="45"))
	float DrawbarMaxPitch = 25.f;

	/** Qué tan rápido se mueve la lanza cuando cambia de posición (grados por segundo). */
	UPROPERTY(EditDefaultsOnly, Category="Dolly|Lanza", meta=(ClampMin="1"))
	float DrawbarPitchSpeed = 40.f;

public:
	ATrailerDolly(const FObjectInitializer& ObjectInitializer);

	FORCEINLINE USceneComponent* GetDrawbarEye() const { return DrawbarEye; }
	FORCEINLINE FName GetDrawbarBoneName() const { return DrawbarBoneName; }

	/** Ángulo actual de la lanza (cabeceo, grados; positivo = punta arriba). Lo usa la animación. */
	UFUNCTION(BlueprintPure, Category="Dolly")
	float GetDrawbarPitch() const { return DrawbarPitch; }

	// IVehicleSpecProvider
	virtual const UVehicleSpec* GetVehicleSpec() const override;

	/**
	 * Enganchado a un perno (Hitch) o suelto (nullptr). Suelto: frenado (frenos de resorte, como
	 * la caja) y la lanza cae a su ángulo de reposo. Enganchado: la lanza apunta al perno.
	 */
	void SetHitch(USceneComponent* Hitch);

	/** Freno y freno de mano que manda el camión enganchado. */
	void SetBrakes(float Brake, bool bHandbrake);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	TWeakObjectPtr<USceneComponent> HitchPoint;
	float DrawbarPitch = 0.f;
};
