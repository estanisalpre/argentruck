// HotelDesk.cpp
// Cobro de la noche y paso a dormir (el sueño en sí lo maneja el PlayerController).

#include "Gameplay/Needs/HotelDesk.h"
#include "Characters/ArgenTruckCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "GameFramework/Pawn.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Needs/DriverNeedsComponent.h"

AHotelDesk::AHotelDesk()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Desk = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Desk"));
	Desk->SetupAttachment(Root);
	ReceptionistBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ReceptionistBody"));
	ReceptionistBody->SetupAttachment(Root);
	ReceptionistHead = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ReceptionistHead"));
	ReceptionistHead->SetupAttachment(Root);
	InteractText = NSLOCTEXT("HotelDesk", "InteractText", "Pedir una habitación");
}

bool AHotelDesk::CheckIn(AArgenTruckPlayerController* PC)
{
	const AArgenTruckCharacter* Driver = PC ? PC->GetDriver() : nullptr;
	const UDriverNeedsComponent* Needs = Driver ? Driver->GetNeeds() : nullptr;
	UWalletSubsystem* Wallet = UWalletSubsystem::Get(this);
	if (!Needs || !Wallet)
	{
		return false;
	}
	// Primero el cansancio: no se cobra una noche que no se va a dormir.
	if (!Needs->IsTiredEnoughToSleep())
	{
		PC->ShowMessage(NSLOCTEXT("HotelDesk", "NotTired", "Aún podés seguir conduciendo, no estás tan cansado"), 3.f);
		return false;
	}
	if (Wallet->GetMoney() < PricePerNight)
	{
		PC->ShowMessage(FText::Format(NSLOCTEXT("HotelDesk", "NoMoney", "Recepción: La noche son {0}, no te alcanza"),
			UWalletSubsystem::FormatPesos(PricePerNight)), 4.f);
		return false;
	}
	if (!PC->StartSleep(true))
	{
		return false;
	}
	Wallet->AddMoney(-PricePerNight);
	return true;
}

bool AHotelDesk::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	return HitComponent == Desk || HitComponent == ReceptionistBody || HitComponent == ReceptionistHead;
}

FText AHotelDesk::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return FText::Format(NSLOCTEXT("HotelDesk", "InteractWithPrice", "{0} ({1})"), InteractText, UWalletSubsystem::FormatPesos(PricePerNight));
}

void AHotelDesk::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	CheckIn(InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr);
}
