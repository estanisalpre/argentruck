// PayDesk.cpp
// Lo que contesta el cajero y el cobro del trabajo entregado.

#include "Gameplay/Jobs/PayDesk.h"
#include "Components/StaticMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Core/SaveGameSubsystem.h"

APayDesk::APayDesk()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Booth = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Booth"));
	Booth->SetupAttachment(Root);
	CashierBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CashierBody"));
	CashierBody->SetupAttachment(Root);
	CashierHead = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CashierHead"));
	CashierHead->SetupAttachment(Root);

	InteractText = NSLOCTEXT("PayDesk", "InteractText", "Cobrar");
}

bool APayDesk::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	return HitComponent == Booth || HitComponent == CashierBody || HitComponent == CashierHead;
}

FText APayDesk::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return InteractText;
}

void APayDesk::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	AArgenTruckPlayerController* PC = InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr;
	UJobSubsystem* Jobs = GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr;
	if (!PC || !Jobs)
	{
		return;
	}
	auto Say = [PC](const FText& Text) { PC->ShowMessage(Text, 8.f); };

	const FActiveJob& Job = Jobs->GetActiveJob();
	if (!Jobs->HasActiveJob() || Job.Contract.DestinationZone != ZoneId)
	{
		Say(NSLOCTEXT("PayDesk", "Nothing", "Cajero: No tengo nada para pagarte."));
		return;
	}
	if (Job.Stage != EJobStage::Delivered)
	{
		Say(NSLOCTEXT("PayDesk", "NotYet", "Cajero: Primero descargá; después vení a cobrar."));
		return;
	}

	// Cobro (el trabajo se cierra: no se puede cobrar dos veces).
	const FText Cargo = Job.Contract.Cargo;
	int32 LateMinutes = 0;
	int32 DiscountPercent = 0;
	const int64 Paid = Jobs->CompleteJob(LateMinutes, DiscountPercent);
	// La plata recién cobrada se guarda en el acto (no espera al autoguardado).
	if (USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		Saves->SaveGame(GetWorld());
	}
	if (LateMinutes > 0)
	{
		// Ejemplo: "Cajero: Cemento en bolsas. Llegaste 3 min tarde: -6 %. Son $987.000".
		Say(FText::Format(NSLOCTEXT("PayDesk", "PaidLate", "Cajero: {0}. Llegaste {1} min tarde: -{2} %. Son {3}"),
			Cargo, FText::AsNumber(LateMinutes), FText::AsNumber(DiscountPercent), UWalletSubsystem::FormatPesos(Paid)));
	}
	else
	{
		Say(FText::Format(NSLOCTEXT("PayDesk", "Paid", "Cajero: {0}, entregado a tiempo. Son {1}. ¡Buen viaje!"), Cargo, UWalletSubsystem::FormatPesos(Paid)));
	}
}
