// Garage.h
// UN GALPÓN DEL MAPA (D-071), con su lugar: el galpón, el playón de tierra con alambrado y portón, lo que hay tirado
// (cubiertas, tambores, un camión destrozado), manchas de aceite y la entrada de tierra hasta la calle. Todo sale de
// DA_GarageLayout (el mismo para todos) y se dibuja como instancias.
// Si NO es del jugador, afuera, al lado del portón, hay un CARTEL DE VENTA con el precio: mirándolo, F = comprarlo
// (con la plata de la billetera). Al comprarlo el cartel desaparece y el galpón aparece en el menú "Garages".
// Los pone la etapa "garages" de setup_region.py, uno por pueblo (garages.json de build_garages.py).
// Ejemplo: Garage_Lincoln -> "Comprar el galpón de Lincoln ($ 25.000.000)"; con $30.000.000, F -> quedan $5.000.000.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "Garage.generated.h"

class UGarageLayout;
class UStaticMeshComponent;
class UTextRenderComponent;

UCLASS()
class ARGENTRUCK_API AGarage : public AActor, public IInteractable
{
	GENERATED_BODY()

public:
	AGarage();

	virtual void OnConstruction(const FTransform& Transform) override;

	/** Identificador (el mismo de DA_Garages y de la partida). Ejemplo: "Garage_Junin". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FName GarageId;

	/** Pueblo. Ejemplo: "Junín". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FString TownName;

	/** Precio en pesos y lugar para cuántos camiones. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	int64 Price = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	int32 Slots = 3;

	/** Cómo es (DA_GarageLayout). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TObjectPtr<UGarageLayout> Layout;

	/** Entrada del portón a la calle: largo (m) y cuánto más alta está la calle que el playón (m; negativo = más baja). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	float DrivewayLengthM = 6.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	float DrivewayDropM = 0.f;

	/** Compra el galpón para el jugador PC (lo mismo que F en el cartel; también para las pruebas por script). */
	UFUNCTION(BlueprintCallable, Category="Galpón")
	bool TryBuy(APlayerController* PC);

	/** ¿Es del jugador? */
	UFUNCTION(BlueprintPure, Category="Galpón")
	bool IsOwnedByPlayer() const;

	// IInteractable: el cartel de venta.
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** Con o sin cartel según si es del jugador. */
	void RefreshSign();

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;

	/**
	 * La chapa del cartel (lo que se mira para comprar) y sus postes y letras (se esconden si es del jugador). Se crean en
	 * OnConstruction; se guardan con el actor (así también existen jugando, sin volver a armarlo).
	 */
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> SignBoard;

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> SignParts;

	FDelegateHandle ChangedHandle;
};
