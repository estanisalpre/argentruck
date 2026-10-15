// GateGuard.h
// Garita de seguridad de un destino (acopio, depósito...). El jugador llega con la carga, se
// baja, camina hasta la garita y habla con el de seguridad (F): este le asigna una dársena
// libre del lugar. Ejemplo: "Seguridad: Cemento en bolsas, ¿no? Andá a la Puerta A5".
// Forma (casilla y guardia provisorios) en el Blueprint hijo (BP_GateGuard).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "GateGuard.generated.h"

class UStaticMeshComponent;

UCLASS(abstract)
class AGateGuard : public AActor, public IInteractable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	/** Casilla de la garita. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Booth;

	/** El de seguridad (cuerpo y cabeza provisorios). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> GuardBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> GuardHead;

protected:
	/** Destino que custodia (igual a DestinationZone del contrato). Ejemplo: "Acopio_Dock". */
	UPROPERTY(EditAnywhere, Category="Delivery")
	FName ZoneId;

	/** El semi tiene que estar a esta distancia de la garita (cm) para asignar dársena. */
	UPROPERTY(EditAnywhere, Category="Delivery", meta=(ClampMin="0"))
	float MaxTrailerDistance = 20000.f;

	/** Texto al mirarlo. Ejemplo: "[F] Hablar con seguridad". */
	UPROPERTY(EditAnywhere, Category="Delivery")
	FText InteractText;

public:
	AGateGuard();

	FName GetZoneId() const { return ZoneId; }

	// --- IInteractable ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;
};
