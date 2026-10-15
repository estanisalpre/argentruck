// PayDesk.h
// Caja de pago de un destino: con la carga ya entregada, el jugador camina hasta la caja y
// habla con el cajero (F); cobra el flete (una sola vez) con el descuento por demora.
// Ejemplo: "Cajero: Cemento en bolsas, Puerta A5. Son $1.050.000" -> la billetera sube.
// Forma (casilla y cajero provisorios) en el Blueprint hijo (BP_PayDesk).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "PayDesk.generated.h"

class UStaticMeshComponent;

UCLASS(abstract)
class APayDesk : public AActor, public IInteractable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	/** Casilla de la caja. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Booth;

	/** El cajero (cuerpo y cabeza provisorios). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> CashierBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> CashierHead;

protected:
	/** Destino al que pertenece: paga los trabajos entregados acá. Ejemplo: "Acopio_Dock". */
	UPROPERTY(EditAnywhere, Category="Delivery")
	FName ZoneId;

	/** Texto al mirarlo. Ejemplo: "[F] Cobrar". */
	UPROPERTY(EditAnywhere, Category="Delivery")
	FText InteractText;

public:
	APayDesk();

	FName GetZoneId() const { return ZoneId; }

	// --- IInteractable ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;
};
