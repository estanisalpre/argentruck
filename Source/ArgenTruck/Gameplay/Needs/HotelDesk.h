// HotelDesk.h
// Recepción de un hotel de ruta: con el cansancio alto (>= 80 %), se paga una noche y se duerme
// 8 horas en una cama de verdad: el cansancio queda en 0 % y, con el desayuno, también el hambre
// y la sed. Más caro que la cucheta (gratis), pero descansa del todo.
// Ejemplo: "Recepción: Una noche con desayuno son $45.000" -> Durmiendo... -> 0/0/0.
// Forma (mostrador y recepcionista provisorios) en el Blueprint hijo (BP_HotelDesk).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "HotelDesk.generated.h"

class AArgenTruckPlayerController;
class UStaticMeshComponent;

UCLASS(abstract)
class AHotelDesk : public AActor, public IInteractable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Desk;

	/** La recepcionista (cuerpo y cabeza provisorios). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> ReceptionistBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> ReceptionistHead;

protected:
	/** Precio de una noche con desayuno, pesos. VALOR DE PRUEBA, no un precio real. */
	UPROPERTY(EditAnywhere, Category="Hotel", meta=(ClampMin="0"))
	int64 PricePerNight = 45000;

	/** Texto al mirarlo. Ejemplo: "[F] Pedir una habitación". */
	UPROPERTY(EditAnywhere, Category="Hotel")
	FText InteractText;

public:
	AHotelDesk();

	/**
	 * Pide una habitación: comprueba el cansancio y la plata, cobra y hace dormir al jugador.
	 * Devuelve false (y avisa) si no se puede. Lo usa la recepción y las pruebas.
	 */
	UFUNCTION(BlueprintCallable, Category="Hotel")
	bool CheckIn(AArgenTruckPlayerController* PC);

	// --- IInteractable ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;
};
