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
#include "Gameplay/Needs/DriverNeedsComponent.h"
#include "World/DayNightCycle.h"
#include "World/WeatherSystem.h"
#include "Gameplay/Jobs/JobBoard.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Vehicles/TrailerVehicle.h"
#include "Vehicles/TruckVehicle.h"
#include "Core/WorldGround.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Gameplay/Economy/GarageSubsystem.h"
#include "TimerManager.h"
#include "WheeledVehiclePawn.h"
#include "World/Garage/Garage.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "HAL/FileManager.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

namespace
{
	/**
	 * Si lo cargado quedó bajo tierra (p. ej. una partida grabada antes de que el mapa tuviera
	 * relieve), lo sube a la superficie + Lift cm. Ejemplo: camión a 0 m con el terreno a 40 m ->
	 * aparece a 40,6 m (D-044).
	 */
	void LiftIfUnderground(AActor* Actor, double Lift)
	{
		double GroundZ = 0.0;
		if (Actor && WorldGround::IsUnderground(Actor->GetWorld(), Actor->GetActorLocation(), {Actor}, GroundZ))
		{
			const FVector From = Actor->GetActorLocation();
			Actor->SetActorLocation(FVector(From.X, From.Y, GroundZ + Lift), false, nullptr, ETeleportType::TeleportPhysics);
			UE_LOG(LogArgenTruck, Warning, TEXT("%s estaba bajo tierra (Z %.0f m): se lo sube a la superficie (%.0f m)"),
				*Actor->GetName(), From.Z / 100.0, GroundZ / 100.0);
		}
	}
}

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

FString USaveGameSubsystem::GetSlotName(const UWorld* World)
{
	// Sin el prefijo de Play in Editor ("UEDPIE_0_"). El mapa de pruebas usa "Partida" (como
	// antes de haber varios mapas; test_save.sh respalda ese archivo).
	return GetSlotNameForMap(UGameplayStatics::GetCurrentLevelName(World, true));
}

FString USaveGameSubsystem::GetSlotNameForMap(const FString& MapName)
{
	return MapName == TEXT("L_Proto_Depot") || MapName.IsEmpty() ? FString(TEXT("Partida")) : FString::Printf(TEXT("Partida_%s"), *MapName);
}

bool USaveGameSubsystem::HasSaveForMap(const FString& MapPath)
{
	return UGameplayStatics::DoesSaveGameExist(GetSlotNameForMap(FPackageName::GetShortName(MapPath)), 0);
}

void USaveGameSubsystem::StartNewGame(const FNewGameRequest& Request, const FString& MapPath)
{
	// La partida que había en ese mapa no se pierde: se copia a Respaldos con la fecha y la hora.
	// Ejemplo: Saved/SaveGames/Respaldos/Partida_L_BuenosAires_20261024-153012.sav
	const FString Slot = GetSlotNameForMap(FPackageName::GetShortName(MapPath));
	if (UGameplayStatics::DoesSaveGameExist(Slot, 0))
	{
		const FString Dir = FPaths::ProjectSavedDir() / TEXT("SaveGames");
		const FString Backup = Dir / TEXT("Respaldos") / FString::Printf(TEXT("%s_%s.sav"), *Slot, *FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S")));
		IFileManager::Get().MakeDirectory(*FPaths::GetPath(Backup), true);
		if (IFileManager::Get().Copy(*Backup, *(Dir / Slot + TEXT(".sav"))) == COPY_OK)
		{
			UE_LOG(LogArgenTruck, Log, TEXT("Nueva partida: la anterior quedó en %s"), *Backup);
		}
		else
		{
			UE_LOG(LogArgenTruck, Warning, TEXT("Nueva partida: no se pudo respaldar %s (se reemplaza igual)"), *Slot);
		}
		UGameplayStatics::DeleteGameInSlot(Slot, 0);
	}
	PendingNewGame = Request;
	bSavingAllowed = false;   // hasta abrir el mapa nuevo (BeginWorld lo vuelve a habilitar)
	UE_LOG(LogArgenTruck, Log, TEXT("Nueva partida: empresa \"%s\", galpón %s, en %s"), *Request.CompanyName, *Request.HomeGarageId.ToString(), *MapPath);
}

void USaveGameSubsystem::ApplyNewGame(UWorld* World, AArgenTruckPlayerController* PC)
{
	Placing = PendingNewGame.GetValue();
	PendingNewGame.Reset();
	UGameInstance* GI = GetGameInstance();
	// La plata, los trabajos y los galpones viven en la GameInstance (siguen de la partida anterior): de cero.
	if (UWalletSubsystem* Wallet = GI->GetSubsystem<UWalletSubsystem>())
	{
		Wallet->SetMoney(Placing.StartMoney);
	}
	if (UJobSubsystem* Jobs = GI->GetSubsystem<UJobSubsystem>())
	{
		Jobs->ResetForNewGame();
	}
	if (UGarageSubsystem* Garages = GI->GetSubsystem<UGarageSubsystem>())
	{
		Garages->ResetForNewGame(Placing.HomeGarageId);
	}
	if (ATruckVehicle* Truck = FindPlayerTruck(World, PC))
	{
		Truck->SetOdometerKm(Placing.OdometerKm);
	}
	CompanyName = Placing.CompanyName;
	bHasGame = true;
	// El chofer va ya al galpón (así el mapa empieza a cargar ahí), quieto en el aire hasta que haya suelo.
	if (ACharacter* Driver = Cast<ACharacter>(PC->GetPawn()))
	{
		Driver->TeleportTo(Placing.PlayerTransform.GetLocation() + FVector(0.f, 0.f, 300.f), Placing.PlayerTransform.Rotator(), false, true);
		Driver->GetCharacterMovement()->DisableMovement();
	}
	PlacingWaited = 0.f;
	World->GetTimerManager().SetTimer(PlaceTimer, FTimerDelegate::CreateUObject(this, &USaveGameSubsystem::TryPlaceNewGame,
		TWeakObjectPtr<UWorld>(World)), 0.25f, true);
	UE_LOG(LogArgenTruck, Log, TEXT("Partida nueva empezada: \"%s\" en %s, $%lld (esperando el suelo del galpón)"), *CompanyName,
		*Placing.HomeGarageId.ToString(), Placing.StartMoney);
}

void USaveGameSubsystem::TryPlaceNewGame(TWeakObjectPtr<UWorld> WeakWorld)
{
	UWorld* World = WeakWorld.Get();
	AArgenTruckPlayerController* PC = World ? Cast<AArgenTruckPlayerController>(World->GetFirstPlayerController()) : nullptr;
	if (!World || !PC)
	{
		return;
	}
	PlacingWaited += 0.25f;
	// Listo cuando el mapa alrededor terminó de cargar y el galpón está en el mundo (su piso tiene colisión).
	bool bGarageLoaded = false;
	for (TActorIterator<AGarage> It(World); It && !bGarageLoaded; ++It)
	{
		bGarageLoaded = It->GarageId == Placing.HomeGarageId;
	}
	const UWorldPartitionSubsystem* WP = World->GetSubsystem<UWorldPartitionSubsystem>();
	const bool bStreamed = !WP || WP->IsStreamingCompleted();
	if (!(bStreamed && bGarageLoaded) && PlacingWaited < 60.f)
	{
		return;
	}
	World->GetTimerManager().ClearTimer(PlaceTimer);
	if (!bGarageLoaded)
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("Partida nueva: el galpón %s no apareció en 60 s; se ubica igual"), *Placing.HomeGarageId.ToString());
	}
	// Alto del suelo en un punto (el piso del playón o del galpón; el techo no choca). Ejemplo: 7.430 cm.
	auto Ground = [World](const FVector& At)
	{
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(NewGamePlace), false);
		for (TActorIterator<AWheeledVehiclePawn> It(World); It; ++It)
		{
			Params.AddIgnoredActor(*It);
		}
		const bool bHit = World->LineTraceSingleByObjectType(Hit, At + FVector(0.f, 0.f, 2000.f), At - FVector(0.f, 0.f, 5000.f),
			FCollisionObjectQueryParams(ECC_WorldStatic), Params);
		return bHit ? Hit.ImpactPoint.Z : At.Z;
	};
	auto OnGround = [&Ground](const FTransform& T, float Lift)
	{
		FVector At = T.GetLocation();
		At.Z = Ground(At) + Lift;
		return FTransform(T.GetRotation(), At);
	};
	// 1. El camión en el playón, con el acoplado SUELTO adentro del galpón (como LoadGame con un acoplado suelto).
	if (ATruckVehicle* Truck = FindPlayerTruck(World, PC))
	{
		if (Truck->GetCoupledTrailer())
		{
			Truck->UncoupleTrailer(true, true);
		}
		Truck->SetActorTransform(OnGround(Placing.TruckTransform, 60.f), false, nullptr, ETeleportType::TeleportPhysics);
		if (ATrailerVehicle* Own = Truck->GetStartingTrailer())
		{
			Own->TeleportWithDolly(OnGround(Placing.TrailerTransform, 60.f));
		}
	}
	// 2. El chofer parado al lado, mirando al camión; ya puede caminar.
	if (ACharacter* Driver = Cast<ACharacter>(PC->GetPawn()))
	{
		const float Half = Driver->GetCapsuleComponent() ? Driver->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
		const FTransform Stand = OnGround(Placing.PlayerTransform, Half + 5.f);
		Driver->TeleportTo(Stand.GetLocation(), Stand.Rotator(), false, true);
		Driver->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		PC->SetControlRotation(Stand.Rotator());
	}
	RememberPlayer(PC);
	SaveGame(World, PC);
	UE_LOG(LogArgenTruck, Log, TEXT("Partida nueva: camión, acoplado y chofer en el galpón %s (%.1f s)"), *Placing.HomeGarageId.ToString(), PlacingWaited);
}

void USaveGameSubsystem::BeginWorld(bool bAllowSaving)
{
	bLoadAttempted = false;
	bHasLastPlayerState = false;
	bSavingAllowed = bAllowSaving;
}

bool USaveGameSubsystem::SaveGame(UWorld* World, AArgenTruckPlayerController* PC)
{
	if (!bSavingAllowed)
	{
		return false;   // mapa de prueba ("?SinPartida")
	}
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
	Save->CompanyName = CompanyName;
	if (const UGarageSubsystem* Garages = GI->GetSubsystem<UGarageSubsystem>())
	{
		Save->HomeGarageId = Garages->GetHomeGarage();
		Save->OwnedGarages = Garages->GetOwnedGarages();
	}

	if (const UWalletSubsystem* Wallet = GI->GetSubsystem<UWalletSubsystem>())
	{
		Save->Money = Wallet->GetMoney();
	}

	if (const ATruckVehicle* Truck = FindPlayerTruck(World, PC))
	{
		Save->bHasTruck = true;
		Save->TruckName = Truck->GetFName();
		Save->TruckTransform = Truck->GetActorTransform();
		Save->TruckFuelLiters = Truck->GetFuelLiters();
		Save->TruckOdometerKm = Truck->GetOdometerKm();
		if (const ATrailerVehicle* Own = Truck->GetStartingTrailer())
		{
			Save->bHasOwnTrailer = true;
			Save->OwnTrailerTransform = Own->GetActorTransform();
			Save->bOwnTrailerCoupled = Truck->GetCoupledTrailer() == Own;
		}
	}

	// Reloj.
	if (const ADayNightCycle* Clock = ADayNightCycle::Get(World))
	{
		Save->ClockDay = Clock->GetDay();
		Save->ClockHour = Clock->GetHour();
	}

	// Clima.
	if (const AWeatherSystem* Weather = AWeatherSystem::Get(World))
	{
		Save->bHasWeather = true;
		Save->Weather = Weather->GetWeather();
		Save->WeatherDailyAnomaly = Weather->GetDailyAnomaly();
	}

	// Necesidades del chofer.
	if (const UDriverNeedsComponent* Needs = PC->GetDriver() ? PC->GetDriver()->GetNeeds() : nullptr)
	{
		Save->DriverFatigue = Needs->GetFatigue();
		Save->DriverHunger = Needs->GetHunger();
		Save->DriverThirst = Needs->GetThirst();
		Save->ConsumedSinceRest = Needs->GetConsumedSinceRestMap();
	}

	// Jugador: el último lugar anotado por RememberPlayer (al volante, o a pie donde estaba).
	if (bHasLastPlayerState)
	{
		Save->bPlayerInTruck = bLastPlayerInTruck;
		Save->PlayerTransform = LastPlayerTransform;
		Save->PlayerControlRotation = LastPlayerControlRotation;
	}
	else
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("Guardado sin posición del jugador (no hay personaje)"));
	}

	const UJobSubsystem* Jobs = GI->GetSubsystem<UJobSubsystem>();
	if (Jobs)
	{
		Save->LastWaybillNumber = Jobs->GetLastWaybillNumber();
	}
	if (Jobs && Jobs->HasActiveJob())
	{
		const FActiveJob& Job = Jobs->GetActiveJob();
		Save->bHasJob = true;
		Save->JobContractId = Job.ContractId;
		Save->JobStage = Job.Stage;
		Save->JobSecondsLeft = Jobs->GetSecondsLeft(World->GetTimeSeconds());
		Save->JobWaybill = Job.Waybill;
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

	if (!UGameplayStatics::SaveGameToSlot(Save, GetSlotName(World), 0))
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("No se pudo guardar la partida"));
		return false;
	}
	LastSaveTime = World->GetTimeSeconds();
	UE_LOG(LogArgenTruck, Log, TEXT("Partida guardada: $%lld, trabajo %s, al volante %d, jugador en %s"), Save->Money,
		*Save->JobContractId.ToString(), Save->bPlayerInTruck ? 1 : 0, *Save->PlayerTransform.GetLocation().ToCompactString());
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
	if (PendingNewGame.IsSet())
	{
		ApplyNewGame(World, PC);   // "Nueva partida" (D-069): no se carga nada, se empieza de cero con lo elegido
		return true;
	}
	if (!UGameplayStatics::DoesSaveGameExist(GetSlotName(World), 0))
	{
		UE_LOG(LogArgenTruck, Log, TEXT("No hay partida guardada: se empieza de cero"));
		CompanyName.Reset();
		bHasGame = false;
		if (UGarageSubsystem* Garages = GetGameInstance()->GetSubsystem<UGarageSubsystem>())
		{
			Garages->ResetForNewGame(NAME_None);
		}
		return false;
	}
	const UArgenTruckSaveGame* Save = Cast<UArgenTruckSaveGame>(UGameplayStatics::LoadGameFromSlot(GetSlotName(World), 0));
	if (!Save)
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("La partida guardada no se pudo leer"));
		return false;
	}
	UGameInstance* GI = GetGameInstance();
	CompanyName = Save->CompanyName;
	bHasGame = true;
	if (UGarageSubsystem* Garages = GI->GetSubsystem<UGarageSubsystem>())
	{
		Garages->Restore(Save->OwnedGarages, Save->HomeGarageId);
	}

	// 0. Reloj.
	if (ADayNightCycle* Clock = ADayNightCycle::Get(World); Clock && Save->ClockDay > 0)
	{
		Clock->SetTime(Save->ClockDay, Save->ClockHour);
	}

	// 0b. Clima (después del reloj: la variación del día va con la fecha).
	if (AWeatherSystem* Weather = AWeatherSystem::Get(World); Weather && Save->bHasWeather)
	{
		Weather->RestoreState(Save->Weather, Save->WeatherDailyAnomaly);
	}

	// 1. Plata.
	if (UWalletSubsystem* Wallet = GI->GetSubsystem<UWalletSubsystem>())
	{
		Wallet->SetMoney(Save->Money);
	}

	// 2. Camión, donde quedó.
	ATruckVehicle* Truck = FindPlayerTruck(World, PC, Save->TruckName);
	if (Truck && Save->bHasTruck)
	{
		// Si el camión ya arrancó enganchado a su acoplado (partida nueva), se suelta antes de
		// moverlo: después se lo deja donde quedó o se lo vuelve a enganchar.
		if (Truck->GetCoupledTrailer())
		{
			Truck->UncoupleTrailer(true, true);
		}
		Truck->SetActorTransform(Save->TruckTransform, false, nullptr, ETeleportType::TeleportPhysics);
		LiftIfUnderground(Truck, 60.0);
		if (Save->TruckFuelLiters >= 0.f)
		{
			Truck->SetFuelLiters(Save->TruckFuelLiters);
		}
		if (Save->TruckOdometerKm >= 0.0)
		{
			Truck->SetOdometerKm(Save->TruckOdometerKm);
		}

		// Acoplado propio: suelto, donde quedó; enganchado (o partida vieja), derecho detrás.
		if (ATrailerVehicle* Own = Truck->GetStartingTrailer())
		{
			if (Save->bHasOwnTrailer && !Save->bOwnTrailerCoupled)
			{
				Own->TeleportWithDolly(Save->OwnTrailerTransform);
				LiftIfUnderground(Own, 60.0);
				Own->TeleportWithDolly(Own->GetActorTransform());   // el tren delantero, con la caja
			}
			else
			{
				Truck->PlaceTrailerBehind(Own);
				Truck->CoupleTrailer(Own);
			}
		}
	}

	// 3. Trabajo: el semi es el que el tablero estacionó para ese contrato; se lo lleva a donde
	//    quedó y, si iba enganchado, se lo vuelve a enganchar.
	UJobSubsystem* Jobs = GI->GetSubsystem<UJobSubsystem>();
	if (Jobs)
	{
		Jobs->SetLastWaybillNumber(Save->LastWaybillNumber);
	}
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
			Trailer->TeleportWithDolly(Save->TrailerTransform);
			LiftIfUnderground(Trailer, 60.0);
			Trailer->TeleportWithDolly(Trailer->GetActorTransform());   // acoplado: el tren delantero, con la caja

			ADeliveryBay* Bay = nullptr;
			for (TActorIterator<ADeliveryBay> BayIt(World); BayIt && !Save->AssignedBayLabel.IsEmpty(); ++BayIt)
			{
				if (BayIt->GetZoneId() == Offers[Index].DestinationZone && BayIt->GetBayLabel().ToString() == Save->AssignedBayLabel)
				{
					Bay = *BayIt;
					break;
				}
			}
			Jobs->RestoreJob(Save->JobContractId, Offers[Index], Trailer, Save->JobStage, Save->JobSecondsLeft, Bay, World->GetTimeSeconds(),
				Save->JobWaybill);
			if (Save->bTrailerCoupled && Truck && !Truck->GetCoupledTrailer())
			{
				Truck->PlaceTrailerBehind(Trailer);   // derecho detrás, con el enganche en su lugar
				Truck->CoupleTrailer(Trailer);
			}
			bRestored = true;
		}
		if (!bRestored)
		{
			UE_LOG(LogArgenTruck, Warning, TEXT("El trabajo guardado %s ya no existe en los tableros: se descarta"), *Save->JobContractId.ToString());
		}
	}

	// 4. Necesidades del chofer.
	if (UDriverNeedsComponent* Needs = PC->GetDriver() ? PC->GetDriver()->GetNeeds() : nullptr; Needs && Save->DriverFatigue >= 0.f)
	{
		Needs->SetNeeds(Save->DriverFatigue, Save->DriverHunger, Save->DriverThirst);
		Needs->SetConsumedSinceRest(Save->ConsumedSinceRest);
	}

	// 5. Jugador: al volante, o a pie donde estaba. (La carga espera a que exista el personaje:
	//    ver IsPlayerReady.)
	bool bPlayerPlaced = false;
	if (Save->bPlayerInTruck && Truck)
	{
		bPlayerPlaced = PC->EnterVehicle(Truck);
	}
	else if (APawn* Pawn = PC->GetPawn(); Pawn && !Save->PlayerTransform.Equals(FTransform::Identity))
	{
		bPlayerPlaced = Pawn->TeleportTo(Save->PlayerTransform.GetLocation(), Save->PlayerTransform.Rotator(), false, true);
		LiftIfUnderground(Pawn, 100.0);
		PC->SetControlRotation(Save->PlayerControlRotation);
	}
	if (!bPlayerPlaced && Truck)
	{
		// Sin un lugar válido guardado (p. ej. partidas viejas): aparece bajando del camión, al
		// lado de la puerta. Si no hay lugar para bajar, queda al volante.
		bPlayerPlaced = PC->EnterVehicle(Truck);
		if (bPlayerPlaced)
		{
			PC->ExitVehicle();
		}
		UE_LOG(LogArgenTruck, Log, TEXT("Sin lugar guardado del jugador: aparece junto al camión"));
	}
	bHasLastPlayerState = bPlayerPlaced;
	bLastPlayerInTruck = Save->bPlayerInTruck;
	LastPlayerTransform = Save->PlayerTransform;
	LastPlayerControlRotation = Save->PlayerControlRotation;

	UE_LOG(LogArgenTruck, Log, TEXT("Partida cargada (v%d): $%lld, trabajo %s, al volante %d, jugador en %s"), Save->Version, Save->Money,
		*Save->JobContractId.ToString(), Save->bPlayerInTruck ? 1 : 0, *Save->PlayerTransform.GetLocation().ToCompactString());
	return true;
}

void USaveGameSubsystem::RememberPlayer(const AArgenTruckPlayerController* PC)
{
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || Pawn->IsActorBeingDestroyed() || !bLoadAttempted)
	{
		return;  // antes de cargar no: se pisaría el lugar guardado con el del inicio
	}
	bHasLastPlayerState = true;
	bLastPlayerInTruck = PC->GetCurrentVehicle() != nullptr;
	if (!bLastPlayerInTruck)
	{
		LastPlayerTransform = Pawn->GetActorTransform();
		LastPlayerControlRotation = PC->GetControlRotation();
	}
}

bool USaveGameSubsystem::IsPlayerReady(UWorld* World)
{
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC && PC->GetPawn();
}

