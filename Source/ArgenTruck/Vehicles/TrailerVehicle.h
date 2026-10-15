// TrailerVehicle.h
// Semirremolque: vehículo de Chaos SIN motor (ruedas con suspensión y frenos). Suelto queda
// frenado (como los semis reales, que frenan solos sin aire) y apoyado en sus patas; enganchado
// a un tractor (etapa 3.2) frena con él.
// Ejemplo: BP_TrailerMule (malla SKM_TrailerMule, Data Asset DA_Trailer_Mule) estacionado en
// la playa; el tractor retrocede, pone la quinta rueda bajo KingpinPoint y engancha con J.

#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "Vehicles/VehicleSpec.h"
#include "TrailerVehicle.generated.h"

class UTrailerSpec;
class UVehicleLightsComponent;

UCLASS(abstract)
class ATrailerVehicle : public AWheeledVehiclePawn, public IVehicleSpecProvider
{
	GENERATED_BODY()

	/** Luces del semi (cuáles y dónde: DA_Lights_* en el BP). Enganchado repiten las del camión. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UVehicleLightsComponent> Lights;


	/** Perno rey: el punto que se engancha en la quinta rueda del tractor (posición en el BP). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> KingpinPoint;

protected:
	/** Especificación del semi (masa, centro de masa, ejes). Ejemplo: DA_Trailer_Mule. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer")
	TObjectPtr<UTrailerSpec> Spec;

	/** Hueso de las patas de apoyo (suben al enganchar). */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs")
	FName LegsBoneName = TEXT("legs");

	/** Cuánto suben las patas al recogerlas, cm. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs", meta=(Units="cm", ClampMin="0"))
	float LegsRetractDistance = 35.f;

	/** Cuánto tardan en subir/bajar, s. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs", meta=(Units="Seconds", ClampMin="0.1"))
	float LegsMoveTime = 2.f;

	/**
	 * Qué forma de colisión del cuerpo "root" son las patas (en el orden del Physics Asset).
	 * Ejemplo: en PHYS_TrailerMule, 0 = carrocería y 1 = patas.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs", meta=(ClampMin="0"))
	int32 LegsShapeIndex = 1;

public:
	ATrailerVehicle(const FObjectInitializer& ObjectInitializer);

	FORCEINLINE USceneComponent* GetKingpinPoint() const { return KingpinPoint; }

	// IVehicleSpecProvider
	virtual const UVehicleSpec* GetVehicleSpec() const override;
	virtual float GetCargoMassKg() const override { return CargoMassKg; }
	virtual FVector GetCargoCenterOfMass() const override;

	/**
	 * Carga el semi para un contrato (en la aparición diferida, o después): su física se rearma y
	 * pasa a pesar semi + carga. Ejemplo: SetCargo("YerbaMate", 24000) -> 7 t + 24 t.
	 */
	void SetCargo(FName ContractId, float WeightKg);

	/** Luces del semi (el camión enganchado las maneja). */
	UVehicleLightsComponent* GetLights() const { return Lights; }

	/** Contrato al que pertenece este semi (o None si es libre). */
	FName GetJobContractId() const { return JobContractId; }

	/**
	 * Enganchado (true) o suelto (false). Enganchado: frenos de resorte sueltos (frena con el
	 * tractor) y patas arriba (sin colisión). Suelto: frenado y patas abajo (apoyado en ellas).
	 * Lo llama ATruckVehicle al enganchar/desenganchar con J.
	 */
	void SetCoupled(bool bNewCoupled);

	UFUNCTION(BlueprintPure, Category="Trailer")
	bool IsCoupled() const { return bCoupled; }

	/** Cuánto están subidas las patas ahora, cm (lo usa la animación). */
	float GetLegsOffset() const { return LegsRetractAlpha * LegsRetractDistance; }
	FName GetLegsBoneName() const { return LegsBoneName; }

	/** Mueve las patas hacia arriba/abajo de a poco. */
	virtual void Tick(float DeltaSeconds) override;

protected:
	/** Empieza suelto: frenado (estacionado) y con las patas abajo. */
	virtual void BeginPlay() override;

private:
	bool bCoupled = false;

	/** Peso de la carga, kg, y contrato dueño de este semi. */
	float CargoMassKg = 0.f;
	FName JobContractId;

	/** 0 = patas abajo, 1 = arriba. */
	float LegsRetractAlpha = 0.f;
};
