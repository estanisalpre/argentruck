// InteractionComponent.cpp
// Rayo de interacción desde la vista del jugador (canal Visibility) y uso del objeto enfocado.

#include "Interaction/InteractionComponent.h"
#include "Interaction/Interactable.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/Controller.h"

UInteractionComponent::UInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UInteractionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UpdateFocus();
}

void UInteractionComponent::UpdateFocus()
{
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	AController* Controller = OwnerPawn ? OwnerPawn->GetController() : nullptr;

	// Sin controlador (p. ej. el personaje está sentado en el camión) no se busca nada.
	if (!Controller || !Controller->IsLocalPlayerController())
	{
		ClearFocus();
		return;
	}

	// El rayo sale de la cámara del jugador, en la dirección en que mira.
	FVector ViewLocation;
	FRotator ViewRotation;
	Controller->GetPlayerViewPoint(ViewLocation, ViewRotation);
	const FVector TraceEnd = ViewLocation + ViewRotation.Vector() * TraceDistance;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(InteractionTrace), false, OwnerPawn);
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, ViewLocation, TraceEnd, ECC_Visibility, Params))
	{
		ClearFocus();
		return;
	}

	// Solo cuenta si el actor es interactuable Y acepta esta parte concreta.
	// Ejemplo: mirar el paragolpes del camión no enfoca nada; mirar la puerta, sí.
	AActor* HitActor = Hit.GetActor();
	UPrimitiveComponent* HitComponent = Hit.GetComponent();
	if (HitActor && HitActor->Implements<UInteractable>()
		&& IInteractable::Execute_CanInteract(HitActor, OwnerPawn, HitComponent))
	{
		FocusedActor = HitActor;
		FocusedComponent = HitComponent;
	}
	else
	{
		ClearFocus();
	}
}

void UInteractionComponent::ClearFocus()
{
	FocusedActor.Reset();
	FocusedComponent.Reset();
}

bool UInteractionComponent::TryInteract()
{
	AActor* Target = FocusedActor.Get();
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!Target || !OwnerPawn)
	{
		return false;
	}

	// Se vuelve a preguntar: entre el último frame y la tecla pudo cambiar el estado.
	UPrimitiveComponent* Component = FocusedComponent.Get();
	if (!IInteractable::Execute_CanInteract(Target, OwnerPawn, Component))
	{
		return false;
	}

	IInteractable::Execute_Interact(Target, OwnerPawn, Component);
	return true;
}

FText UInteractionComponent::GetFocusedText() const
{
	AActor* Target = FocusedActor.Get();
	return Target ? IInteractable::Execute_GetInteractionText(Target, FocusedComponent.Get()) : FText::GetEmpty();
}
