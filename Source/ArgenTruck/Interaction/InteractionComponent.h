// InteractionComponent.h
// Componente que va en el personaje: cada frame tira un rayo desde los ojos y recuerda qué
// objeto interactuable está mirando ("foco"). Con F ejecuta la acción de ese objeto.
// Ejemplo: mirar la puerta del camión a menos de 2,5 m pone el foco en ella y el HUD muestra
// "[F] Subir al camión"; apretar F llama a TryInteract().

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InteractionComponent.generated.h"

class UPrimitiveComponent;

UCLASS(ClassGroup=(ArgenTruck), meta=(BlueprintSpawnableComponent))
class UInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UInteractionComponent();

	/** Busca el objeto enfocado en cada frame. */
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Usa el objeto enfocado. Devuelve true si se ejecutó algo. Ejemplo: F frente a la puerta. */
	UFUNCTION(BlueprintCallable, Category="Interaction")
	bool TryInteract();

	/** true si ahora mismo hay algo usable delante. */
	UFUNCTION(BlueprintPure, Category="Interaction")
	bool HasFocus() const { return FocusedActor.IsValid(); }

	/** Texto de la acción enfocada (vacío si no hay foco). Lo dibuja el HUD. */
	UFUNCTION(BlueprintPure, Category="Interaction")
	FText GetFocusedText() const;

protected:
	/** Alcance del rayo desde los ojos, en cm. Ejemplo: 250 = se puede usar algo a 2,5 m. */
	UPROPERTY(EditDefaultsOnly, Category="Interaction", meta=(Units="cm", ClampMin="50"))
	float TraceDistance = 250.f;

private:
	/** Tira el rayo y actualiza el foco. Si lo que se mira no es usable, el foco queda vacío. */
	void UpdateFocus();

	void ClearFocus();

	TWeakObjectPtr<AActor> FocusedActor;
	TWeakObjectPtr<UPrimitiveComponent> FocusedComponent;
};
