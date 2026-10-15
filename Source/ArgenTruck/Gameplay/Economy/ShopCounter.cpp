// ShopCounter.cpp
// Lista de productos y apertura del menú (la compra la hace el PlayerController).

#include "Gameplay/Economy/ShopCounter.h"
#include "Components/StaticMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/DataTable.h"
#include "GameFramework/Pawn.h"

AShopCounter::AShopCounter()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Counter = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Counter"));
	Counter->SetupAttachment(Root);
	VendorBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VendorBody"));
	VendorBody->SetupAttachment(Root);
	VendorHead = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VendorHead"));
	VendorHead->SetupAttachment(Root);
	InteractText = NSLOCTEXT("ShopCounter", "InteractText", "Comprar");
}

void AShopCounter::GetItems(TArray<FShopItem>& OutItems, TArray<FName>* OutIds) const
{
	OutItems.Reset();
	if (OutIds)
	{
		OutIds->Reset();
	}
	if (!Items)
	{
		return;
	}
	for (const FName& RowName : Items->GetRowNames())
	{
		if (OutItems.Num() >= 5)
		{
			break;  // teclas 1..5
		}
		if (const FShopItem* Row = Items->FindRow<FShopItem>(RowName, TEXT("ShopCounter")))
		{
			OutItems.Add(*Row);
			if (OutIds)
			{
				OutIds->Add(RowName);
			}
		}
	}
}

bool AShopCounter::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	return HitComponent == Counter || HitComponent == VendorBody || HitComponent == VendorHead;
}

FText AShopCounter::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return InteractText;
}

void AShopCounter::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	if (AArgenTruckPlayerController* PC = InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr)
	{
		PC->OpenShop(this);
	}
}
