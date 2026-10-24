// GarageSubsystem.cpp
// Los galpones del jugador: comprar, partida nueva y cargar (ver GarageSubsystem.h).

#include "Gameplay/Economy/GarageSubsystem.h"
#include "ArgenTruck.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Gameplay/Economy/WalletSubsystem.h"

UGarageSubsystem* UGarageSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UGarageSubsystem>() : nullptr;
}

bool UGarageSubsystem::Buy(FName GarageId, int64 Price)
{
	UWalletSubsystem* Wallet = GetGameInstance()->GetSubsystem<UWalletSubsystem>();
	if (GarageId.IsNone() || IsOwned(GarageId) || !Wallet || Wallet->GetMoney() < Price)
	{
		return false;
	}
	Wallet->AddMoney(-Price);
	Owned.Add(GarageId);
	UE_LOG(LogArgenTruck, Log, TEXT("Galpón comprado: %s por $%lld (%d galpones)"), *GarageId.ToString(), Price, Owned.Num());
	Changed();
	return true;
}

void UGarageSubsystem::ResetForNewGame(FName HomeGarage)
{
	Home = HomeGarage;
	Owned.Reset();
	if (!HomeGarage.IsNone())
	{
		Owned.Add(HomeGarage);
	}
	Changed();
}

void UGarageSubsystem::Restore(const TArray<FName>& OwnedGarages, FName HomeGarage)
{
	Home = HomeGarage;
	Owned = OwnedGarages;
	if (!Home.IsNone() && !Owned.Contains(Home))
	{
		Owned.Insert(Home, 0);
	}
	Changed();
}

void UGarageSubsystem::Changed()
{
	++Version;
	OnGaragesChanged.Broadcast();
}
