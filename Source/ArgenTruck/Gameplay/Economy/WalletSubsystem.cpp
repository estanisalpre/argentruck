// WalletSubsystem.cpp
// Movimientos de la billetera.

#include "Gameplay/Economy/WalletSubsystem.h"
#include "ArgenTruck.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

void UWalletSubsystem::AddMoney(int64 Amount)
{
	Money += Amount;
	UE_LOG(LogArgenTruck, Log, TEXT("Billetera: %+lld -> %lld"), Amount, Money);
}

FText UWalletSubsystem::FormatPesos(int64 Amount)
{
	FString Digits = FString::Printf(TEXT("%lld"), FMath::Abs(Amount));
	for (int32 Pos = Digits.Len() - 3; Pos > 0; Pos -= 3)
	{
		Digits.InsertAt(Pos, TEXT("."));
	}
	return FText::FromString((Amount < 0 ? TEXT("-$") : TEXT("$")) + Digits);
}

UWalletSubsystem* UWalletSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UWalletSubsystem>() : nullptr;
}
