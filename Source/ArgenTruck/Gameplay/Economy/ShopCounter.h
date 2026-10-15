// ShopCounter.h
// Mostrador del minimercado de la estación: se le habla al vendedor (F) y se abre la lista de
// productos (de DT_ShopItems); con 1..5 se compra uno y se consume en el acto.
// Ejemplo: F -> "1) Agua mineral 500 ml  $1.200  (sed -35)" -> 1 -> la sed baja y la plata también.
// Forma (mostrador y vendedor provisorios) y tabla en el Blueprint hijo (BP_ShopCounter).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "Gameplay/Economy/ShopItem.h"
#include "ShopCounter.generated.h"

class UDataTable;
class UStaticMeshComponent;

UCLASS(abstract)
class AShopCounter : public AActor, public IInteractable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Counter;

	/** El vendedor (cuerpo y cabeza provisorios). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> VendorBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> VendorHead;

protected:
	/** Productos que vende (filas de FShopItem). Ejemplo: DT_ShopItems. */
	UPROPERTY(EditAnywhere, Category="Shop")
	TObjectPtr<UDataTable> Items;

	/** Texto al mirarlo. Ejemplo: "[F] Comprar". */
	UPROPERTY(EditAnywhere, Category="Shop")
	FText InteractText;

public:
	AShopCounter();

	/** Productos en orden (el primero es la tecla 1). Como mucho 5 (teclas 1..5). */
	void GetItems(TArray<FShopItem>& OutItems, TArray<FName>* OutIds = nullptr) const;

	// --- IInteractable ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;
};
