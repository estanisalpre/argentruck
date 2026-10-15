// SaveGameSubsystem.cpp
// Guardar: se recorre el mundo y se anota lo importante. Cargar: se aplica en orden (plata ->
// camión -> trabajo y su semi -> jugador), porque el enganche necesita el camión ya ubicado y
// subir al camión necesita el camión en su lugar.

#include "Core/SaveGameSubsystem.h"
#include "ArgenTruck.h"
#include "Characters/ArgenTruckCharacter.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Core/ArgenTruckSaveGame.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Jobs/DeliveryBay.h"
#include "Gameplay/Jobs/JobBoard.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Vehicles/TrailerVehicle.h"
#include "Vehicles/TruckVehicle.h"

const FString USaveGameSubsystem::SlotName = TEXT("Partida");

namespace
{
	/** El camión del jugador: el que maneja, o si no, el primero del mapa (hoy hay uno solo). */
	ATruckVehicle* FindPlayerTruck(UWorld* World, const AArgenTruckPlayerController* PC, FName PreferredName = NAME_None)
	{
		if (PC && PC->GetCurrentVehicle())
		{
			return PC->GetCurrentVehicle();
		}
		ATruckVehicle* First = nullptr;
		for (TActorIterator<ATruckVehicle> It(World); It; ++It)
		{
			if (It->GetFName() == PreferredName)
			{
				return *It;
			}
			First = First ? First : *It;
		}
		return First;
	}
}

bool USaveGameSubsystem::SaveGame(UWorld* World, AArgenTruckPlayerController* PC)
{
	if (!bLoadAttempted)
	{
		UE_LOG(LogArgenTruck, Log, TEXT("No se guarda: todavía no se cargó la partida"));
		return false;
	}
	// Sin jugador (p. ej. "Simulate in Editor" de las pruebas automáticas) no se guarda: se
	// pisaría la partida real con un mundo sin nadie.
	if (!PC && World)
	{
		PC = Cast<AArgenTruckPlayerController>(World->GetFirstPlayerController());
	}
	if (!PC || !World)
	{
		UE_LOG(LogArgenTruck, Log, TEXT("No se guarda: no hay jugador"));
		return false;
	}
	UArgenTruckSaveGame* Save = Cast<UArgenTruckSaveGame>(UGameplayStatics::CreateSaveGameObject(UArgenTruckSaveGame::StaticClass()));
	const UGameInstance* GI = GetGameInstance();

	if (const UWalletSubsystem* Wallet = GI->GetSubsystem<UWalletSubsystem>())
	{
		Save->Money = Wallet->GetMoney();
	}

	if (const ATruckVehicle* Truck = FindPlayerTruck(World, PC))
	{
		Save->bHasTruck = true;
		Save->TruckName = Truck->GetFName();
		Save->TruckTransform = Truck->GetActorTransform();
	}

	Save->bPlayerInTruck = PC->GetCurrentVehicle() != nullptr;
	if (const APawn* Pawn = PC->GetPawn(); Pawn && !Save->bPlayerInTruck)
	{
		Save->PlayerTransform = Pawn->GetActorTransform();
		Save->PlayerControlRotation = PC->GetControlRotation();
	}

	const UJobSubsystem* Jobs = GI->GetSubsystem<UJobSubsystem>();
	if (Jobs && Jobs->HasActiveJob())
	{
		const FActiveJob& Job = Jobs->GetActiveJob();
		Save->bHasJob = true;
		Save->JobContractId = Job.ContractId;
		Save->JobStage = Job.Stage;
		Save->JobSecondsLeft = Jobs->GetSecondsLeft(World->GetTimeSeconds());
		if (const ADeliveryBay* Bay = Job.AssignedBay.Get())
		{
			Save->AssignedBayLabel = Bay->GetBayLabel().ToString();
		}
		if (const ATrailerVehicle* Trailer = Job.Trailer.Get())
		{
			Save->TrailerTransform = Trailer->GetActorTransform();
			Save->bTrailerCoupled = Trailer->IsCoupled();
		}
	}

	if (!UGameplayStatics::SaveGameToSlot(Save, SlotName, 0))
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("No se pudo guardar la partida"));
		return false;
	}
	LastSaveTime = World->GetTimeSeconds();
	UE_LOG(LogArgenTruck, Log, TEXT("Partida guardada: $%lld, trabajo %s, al volante %d"), Save->Money,
		*Save->JobContractId.ToString(), Save->bPlayerInTruck ? 1 : 0);
	return true;
}

bool USaveGameSubsystem::LoadGame(UWorld* World)
{
	AArgenTruckPlayerController* PC = World ? Cast<AArgenTruckPlayerController>(World->GetFirstPlayerController()) : nullptr;
	if (!PC)
	{
		return false;  // sin jugador (Simulate): ni se carga ni se va a guardar
	}
	bLoadAttempted = true;
	if (!UGameplayStatics::DoesSaveGameExist(SlotName, 0))
	{
		UE_LOG(LogArgenTruck, Log, TEXT("No hay partida guardada: se empieza de cero"));
		return false;
	}
	const UArgenTruckSaveGame* Save = Cast<UArgenTruckSaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName, 0));
	if (!Save)
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("La partida guardada no se pudo leer"));
		return false;
	}
	UGameInstance* GI = GetGameInstance();

	// 1. Plata.
	if (UWalletSubsystem* Wallet = GI->GetSubsystem<UWalletSubsystem>())
	{
		Wallet->SetMoney(Save->Money);
	}

	// 2. Camión, donde quedó.
	ATruckVehicle* Truck = FindPlayerTruck(World, PC, Save->TruckName);
	if (Truck && Save->bHasTruck)
	{
		Truck->SetActorTransform(Save->TruckTransform, false, nullptr, ETeleportType::TeleportPhysics);
	}

	// 3. Trabajo: el semi es el que el tablero estacionó para ese contrato; se lo lleva a donde
	//    quedó y, si iba enganchado, se lo vuelve a enganchar.
	UJobSubsystem* Jobs = GI->GetSubsystem<UJobSubsystem>();
	if (Save->bHasJob && Jobs)
	{
		bool bRestored = false;
		for (TActorIterator<AJobBoard> It(World); It && !bRestored; ++It)
		{
			TArray<FName> Ids;
			TArray<FCargoContract> Offers;
			It->GetOffers(Ids, Offers);
			const int32 Index = Ids.IndexOfByKey(Save->JobContractId);
			ATrailerVehicle* Trailer = Index != INDEX_NONE ? It->GetOfferTrailer(Index) : nullptr;
			if (!Trailer)
			{
				continue;
			}
			Trailer->SetActorTransform(Save->TrailerTransform, false, nullptr, ETeleportType::TeleportPhysics);

			ADeliveryBay* Bay = nullptr;
			for (TActorIterator<ADeliveryBay> BayIt(World); BayIt && !Save->AssignedBayLabel.IsEmpty(); ++BayIt)
			{
				if (BayIt->GetZoneId() == Offers[Index].DestinationZone && BayIt->GetBayLabel().ToString() == Save->AssignedBayLabel)
				{
					Bay = *BayIt;
					break;
				}
			}
			Jobs->RestoreJob(Save->JobContractId, Offers[Index], Trailer, Save->JobStage, Save->JobSecondsLeft, Bay, World->GetTimeSeconds());
			if (Save->bTrailerCoupled && Truck)
			{
				Truck->CoupleTrailer(Trailer);
			}
			bRestored = true;
		}
		if (!bRestored)
		{
			UE_LOG(LogArgenTruck, Warning, TEXT("El trabajo guardado %s ya no existe en los tableros: se descarta"), *Save->JobContractId.ToString());
		}
	}

	// 4. Jugador: al volante, o a pie donde estaba.
	if (Save->bPlayerInTruck && Truck)
	{
		PC->EnterVehicle(Truck);
	}
	else if (APawn* Pawn = PC->GetPawn())
	{
		Pawn->SetActorTransform(Save->PlayerTransform, false, nullptr, ETeleportType::TeleportPhysics);
		PC->SetControlRotation(Save->PlayerControlRotation);
	}

	UE_LOG(LogArgenTruck, Log, TEXT("Partida cargada (v%d): $%lld, trabajo %s, al volante %d"), Save->Version, Save->Money,
		*Save->JobContractId.ToString(), Save->bPlayerInTruck ? 1 : 0);
	return true;
}
