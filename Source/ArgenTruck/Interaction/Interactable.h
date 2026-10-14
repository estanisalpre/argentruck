// Interactable.h
// Interfaz para todo lo que el jugador puede usar con la tecla F: la puerta del camión hoy;
// más adelante surtidores, termos, puertas de depósito, etc.
// Ejemplo: el camión implementa IInteractable; cuando el jugador mira su puerta y aprieta F,
// el UInteractionComponent llama a Interact() y el camión pide al PlayerController subirlo.

#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "Interactable.generated.h"

class APawn;
class UPrimitiveComponent;

UINTERFACE(MinimalAPI, Blueprintable)
class UInteractable : public UInterface
{
	GENERATED_BODY()
};

/**
 * Contrato de un objeto interactuable. Se puede implementar en C++ o en Blueprint.
 * HitComponent es la parte exacta que mira el jugador: así un mismo actor puede tener varias
 * zonas (p. ej. puerta del conductor y, en el futuro, la del acompañante o el capó).
 */
class IInteractable
{
	GENERATED_BODY()

public:
	/** ¿Se puede usar ahora? Ejemplo: la puerta de un camión que ya tiene conductor devuelve false. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="Interaction")
	bool CanInteract(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const;

	/** Texto de la acción que se muestra en pantalla. Ejemplo: "Subir al camión". */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="Interaction")
	FText GetInteractionText(UPrimitiveComponent* HitComponent) const;

	/** Ejecuta la acción. Solo se llama si CanInteract devolvió true. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="Interaction")
	void Interact(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent);
};
