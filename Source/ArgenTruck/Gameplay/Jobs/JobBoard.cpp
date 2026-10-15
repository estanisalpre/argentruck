// JobBoard.cpp
// Tablero de trabajos: lista de contratos, semis estacionados por oferta y apertura del menú
// (el menú lo maneja el PlayerController).

#include "Gameplay/Jobs/JobBoard.h"
#include "Components/StaticMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/DataTable.h"
#include "ArgenTruck.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Vehicles/TrailerVehicle.h"

AJobBoard::AJobBoard()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	Post = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Post"));
	Post->SetupAttachment(Root);

	Panel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Panel"));
	Panel->SetupAttachment(Root);

	InteractText = NSLOCTEXT("JobBoard", "InteractText", "Ver trabajos");
}

void AJobBoard::GetOffers(TArray<FName>& OutIds, TArray<FCargoContract>& OutContracts) const
{
	OutIds.Reset();
	OutContracts.Reset();
	if (!Contracts)
	{
		return;
	}
	// Por ahora, las primeras filas de la tabla (más adelante: al azar, según el día, etc.).
	for (const FName& RowName : Contracts->GetRowNames())
	{
		if (OutIds.Num() >= MaxOffers)
		{
			break;
		}
		if (const FCargoContract* Row = Contracts->FindRow<FCargoContract>(RowName, TEXT("JobBoard")))
		{
			OutIds.Add(RowName);
			OutContracts.Add(*Row);
		}
	}
}

void AJobBoard::BeginPlay()
{
	Super::BeginPlay();
	SpawnOfferTrailers();
}

void AJobBoard::SpawnOfferTrailers()
{
	TArray<FName> Ids;
	TArray<FCargoContract> Offers;
	GetOffers(Ids, Offers);
	OfferTrailers.SetNum(Offers.Num());
	for (int32 Index = 0; Index < Offers.Num(); ++Index)
	{
		OfferTrailers[Index] = SpawnOfferTrailer(Index, Ids[Index], Offers[Index]);
	}
}

ATrailerVehicle* AJobBoard::SpawnOfferTrailer(int32 Index, FName ContractId, const FCargoContract& Offer)
{
	if (!TrailerSlots.IsValidIndex(Index))
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("%s: no hay lugar en la playa para el semi de %s"), *GetName(), *ContractId.ToString());
		return nullptr;
	}
	UClass* TrailerClass = Offer.TrailerClass.LoadSynchronous();
	if (!TrailerClass)
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("%s: el contrato %s no tiene TrailerClass"), *GetName(), *ContractId.ToString());
		return nullptr;
	}

	// Aparición "diferida": la carga se pone antes de que empiece a jugar (BeginPlay), así el semi
	// ya arranca pesando lo que corresponde. Ejemplo: Cemento -> 7.000 kg del semi + 26.000 de carga.
	const FTransform Slot = TrailerSlots[Index] * GetActorTransform();
	ATrailerVehicle* Trailer = GetWorld()->SpawnActorDeferred<ATrailerVehicle>(TrailerClass, Slot, this, nullptr,
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Trailer)
	{
		return nullptr;
	}
	Trailer->SetCargo(ContractId, Offer.WeightKg);
	Trailer->FinishSpawning(Slot);
	UE_LOG(LogArgenTruck, Log, TEXT("Semi de %s (%.0f kg) estacionado en %s"), *ContractId.ToString(), Offer.WeightKg,
		*Slot.GetLocation().ToCompactString());
	return Trailer;
}

ATrailerVehicle* AJobBoard::GetOfferTrailer(int32 OfferIndex)
{
	if (!OfferTrailers.IsValidIndex(OfferIndex))
	{
		return nullptr;
	}
	if (!OfferTrailers[OfferIndex].IsValid())
	{
		TArray<FName> Ids;
		TArray<FCargoContract> Offers;
		GetOffers(Ids, Offers);
		if (Offers.IsValidIndex(OfferIndex))
		{
			OfferTrailers[OfferIndex] = SpawnOfferTrailer(OfferIndex, Ids[OfferIndex], Offers[OfferIndex]);
		}
	}
	return OfferTrailers[OfferIndex].Get();
}

bool AJobBoard::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	// Cualquier parte del cartel sirve (panel o poste).
	return HitComponent == Panel || HitComponent == Post;
}

FText AJobBoard::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return InteractText;
}

void AJobBoard::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	// El menú lo maneja el PlayerController (teclas 1/2/3 y Esc) y lo dibuja el HUD.
	if (AArgenTruckPlayerController* PC = InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr)
	{
		PC->OpenJobBoard(this);
	}
}
