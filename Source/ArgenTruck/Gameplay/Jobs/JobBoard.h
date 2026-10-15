// JobBoard.h
// Tablero de trabajos: un cartel en el depósito. Mirándolo y apretando F se abre la lista de
// contratos disponibles (de la tabla DT_Contracts) para elegir uno con 1, 2 o 3.
// Ejemplo: el jugador baja del camión, camina hasta el tablero, F -> "1) Yerba mate en bolsas
// ... $1.150.000" -> 1 -> trabajo aceptado.
// Como en ETS2, cada contrato ofrecido tiene SU semi ya cargado, estacionado en la playa
// (TrailerSlots): al aceptarlo hay que ir a buscarlo con el camión y engancharlo.
// La forma (poste y panel), la tabla y los lugares se asignan en el Blueprint hijo (BP_JobBoard).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "Gameplay/Jobs/CargoContract.h"
#include "JobBoard.generated.h"

class UDataTable;
class ATrailerVehicle;
class UStaticMeshComponent;

UCLASS(abstract)
class AJobBoard : public AActor, public IInteractable
{
	GENERATED_BODY()

	/** Raíz (en el piso); poste y panel cuelgan de acá, cada uno con su escala. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	/** Panel del cartel (lo que se mira para interactuar). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Panel;

	/** Poste del cartel. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Post;

protected:
	/** Contratos que ofrece este tablero (filas de FCargoContract). Ejemplo: DT_Contracts. */
	UPROPERTY(EditAnywhere, Category="Jobs")
	TObjectPtr<UDataTable> Contracts;

	/** Cuántos contratos muestra a la vez (uno por tecla 1, 2, 3...). */
	UPROPERTY(EditAnywhere, Category="Jobs", meta=(ClampMin="1", ClampMax="9"))
	int32 MaxOffers = 3;

	/** Texto al mirarlo. Ejemplo: "[F] Ver trabajos". */
	UPROPERTY(EditAnywhere, Category="Jobs")
	FText InteractText;

	/**
	 * Lugares de la playa donde aparece el semi de cada oferta (relativos al tablero; el origen
	 * del semi es su perno rey). El 1.º es el de la opción 1, etc. Ejemplo: 3 lugares a 7 m uno
	 * del otro, mirando todos para el mismo lado.
	 */
	UPROPERTY(EditAnywhere, Category="Jobs", meta=(MakeEditWidget="true"))
	TArray<FTransform> TrailerSlots;

	virtual void BeginPlay() override;

public:
	AJobBoard();

	/**
	 * Contratos ofrecidos ahora, en orden (el primero es la opción 1).
	 * Ejemplo: OutIds = {"YerbaMate", "Cemento", "Alimentos"}.
	 */
	UFUNCTION(BlueprintCallable, Category="Jobs")
	void GetOffers(TArray<FName>& OutIds, TArray<FCargoContract>& OutContracts) const;

	/**
	 * El semi estacionado de la oferta N (0 = opción 1). Si ya no está (se entregó y se cobró),
	 * pone uno nuevo, cargado, en su lugar. Ejemplo: se cobró el Cemento -> al volver a tomarlo
	 * hay otro semi con cemento en la playa.
	 */
	UFUNCTION(BlueprintCallable, Category="Jobs")
	ATrailerVehicle* GetOfferTrailer(int32 OfferIndex);

	// --- IInteractable ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;

private:
	/** Semis estacionados, uno por oferta (mismo orden que GetOffers). */
	TArray<TWeakObjectPtr<ATrailerVehicle>> OfferTrailers;

	/** Hace aparecer, ya cargado, el semi de cada oferta en su lugar de la playa. */
	void SpawnOfferTrailers();

	/** Hace aparecer el semi de UNA oferta (Index) con su carga. */
	ATrailerVehicle* SpawnOfferTrailer(int32 Index, FName ContractId, const FCargoContract& Offer);
};
