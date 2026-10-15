// ArgenTruckPlayerController.cpp
// Controles del jugador y subida/bajada del camión (etapa 1.4 de la Fase 1).
//
// Subir:  esconder personaje → sin colisión ni movimiento → sentarlo en DriverSeat →
//         controlar el camión mirando al frente → controles de vehículo.
// Bajar:  ¿va despacio? → ¿hay lugar y piso en ExitPoint? → soltar al personaje ahí →
//         mostrarlo con colisión y caminando → controlarlo → controles a pie.

#include "Core/ArgenTruckPlayerController.h"
#include "ArgenTruck.h"
#include "Characters/ArgenTruckCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputMappingContext.h"
#include "Vehicles/TruckVehicle.h"
#include "Gameplay/Jobs/JobBoard.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Engine/GameInstance.h"
#include "Core/SaveGameSubsystem.h"
#include "Gameplay/Economy/ShopCounter.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Needs/DriverNeedsComponent.h"
#include "World/DayNightCycle.h"
#include "Vehicles/Lights/VehicleLightsComponent.h"
#include "InputKeyEventArgs.h"
#include "HAL/IConsoleManager.h"
#include "Core/ZoomCameraModifier.h"
#include "Camera/PlayerCameraManager.h"

void AArgenTruckPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	// Se arranca a pie.
	if (IsLocalPlayerController())
	{
		SwapMappingContexts({}, OnFootMappingContexts);
	}

	// Menú del tablero de trabajos (provisorio): teclas fijas. Solo hacen algo con el menú abierto.
	InputComponent->BindKey(EKeys::One, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuOption1);
	InputComponent->BindKey(EKeys::Two, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuOption2);
	InputComponent->BindKey(EKeys::Three, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuOption3);
	InputComponent->BindKey(EKeys::Four, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuOption4);
	InputComponent->BindKey(EKeys::Five, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuOption5);
	// (No Esc: en el editor, Esc corta el Play.)
	InputComponent->BindKey(EKeys::BackSpace, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuClose);
	// Dormir en la cucheta (provisorio: tecla fija; solo hace algo al volante).
	InputComponent->BindKey(EKeys::H, IE_Pressed, this, &AArgenTruckPlayerController::OnSleepKey);
	// Tabla con la carta de porte (provisorio: tecla fija; a pie y al volante).
	InputComponent->BindKey(EKeys::Tab, IE_Pressed, this, &AArgenTruckPlayerController::ToggleClipboard);
	// Rueda: zoom de la tabla o de la cámara (provisorio: tecla fija, como las de arriba).
	InputComponent->BindKey(EKeys::MouseScrollUp, IE_Pressed, this, &AArgenTruckPlayerController::OnWheelUp);
	InputComponent->BindKey(EKeys::MouseScrollDown, IE_Pressed, this, &AArgenTruckPlayerController::OnWheelDown);
}

void AArgenTruckPlayerController::ToggleClipboard()
{
	bClipboardOpen = !bClipboardOpen;
	// Con la tabla afuera el mouse mueve la hoja, no la cámara. (Ignorar la mirada se apila:
	// cada true lleva su false, igual que al dormir.)
	SetIgnoreLookInput(bClipboardOpen);
	ClipboardZoomStep = 0;
	ClipboardPan = FVector2D::ZeroVector;
}

void AArgenTruckPlayerController::ZoomStep(int32 Delta)
{
	if (bClipboardOpen)
	{
		// Ejemplo: 4 pasos -> 1,0 / 1,2 / 1,4 / 1,6 / 1,8.
		ClipboardZoomStep = FMath::Clamp(ClipboardZoomStep + Delta, 0, FMath::Max(ZoomSteps, 1));
		if (ClipboardZoomStep == 0)
		{
			ClipboardPan = FVector2D::ZeroVector;
		}
		return;
	}
	if (!ZoomModifier && PlayerCameraManager)
	{
		ZoomModifier = Cast<UZoomCameraModifier>(PlayerCameraManager->AddNewCameraModifier(UZoomCameraModifier::StaticClass()));
	}
	if (ZoomModifier)
	{
		ZoomModifier->MaxMagnification = WorldMaxZoom;
		ZoomModifier->Steps = ZoomSteps;
		ZoomModifier->AddSteps(Delta);
	}
}

namespace
{
	/** ArgenTruck.MostrarTeclas 1: muestra el nombre de cada tecla apretada (para configurar teclas). */
	TAutoConsoleVariable<int32> CVarShowKeys(TEXT("ArgenTruck.MostrarTeclas"), 0,
		TEXT("Muestra en pantalla el nombre de cada tecla apretada (1 = sí)"));

	/** ¿Es la tecla de este carácter? Por nombre o por lo que muestra. Ejemplo: '+' -> "+", "Add", "Equals". */
	bool IsKeyFor(const FKey& Key, const TCHAR* Character, std::initializer_list<const TCHAR*> Names)
	{
		const FString Display = Key.GetDisplayName().ToString();
		if (Display == Character)
		{
			return true;
		}
		// Teclas "sintéticas" de caracteres sin nombre: "SyntheticChar<código>".
		if (Key.GetFName().ToString() == FString::Printf(TEXT("%s%d"), FKey::SyntheticCharPrefix, (int32)Character[0]))
		{
			return true;
		}
		for (const TCHAR* Name : Names)
		{
			if (Key.GetFName() == FName(Name))
			{
				return true;
			}
		}
		return false;
	}
}

bool AArgenTruckPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	if (Params.Event == IE_Pressed)
	{
		if (CVarShowKeys.GetValueOnGameThread() != 0)
		{
			ShowMessage(FText::FromString(FString::Printf(TEXT("Tecla: %s (\"%s\")"), *Params.Key.GetFName().ToString(),
				*Params.Key.GetDisplayName().ToString())), 3.f);
		}
		// Guiños, solo al volante. ´ = izquierdo, + = derecho (teclado latinoamericano, a la
		// derecha de la P). Nombres de respaldo para otras distribuciones.
		if (UVehicleLightsComponent* TruckLights = CurrentVehicle ? CurrentVehicle->GetLights() : nullptr)
		{
			if (IsKeyFor(Params.Key, TEXT("\u00B4"), {TEXT("Acute"), TEXT("LeftBracket"), TEXT("Semicolon")}))
			{
				TruckLights->ToggleIndicator(EIndicatorState::Left);
				return true;
			}
			if (IsKeyFor(Params.Key, TEXT("+"), {TEXT("Add"), TEXT("Equals"), TEXT("RightBracket")}))
			{
				TruckLights->ToggleIndicator(EIndicatorState::Right);
				return true;
			}
		}
	}
	return Super::InputKey(Params);
}

void AArgenTruckPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (USaveGameSubsystem* Saves = GetGameInstance() ? GetGameInstance()->GetSubsystem<USaveGameSubsystem>() : nullptr)
	{
		Saves->SaveGame(GetWorld(), this);
	}
	Super::EndPlay(EndPlayReason);
}

void AArgenTruckPlayerController::SwapMappingContexts(const TArray<TObjectPtr<UInputMappingContext>>& ToRemove,
	const TArray<TObjectPtr<UInputMappingContext>>& ToAdd)
{
	UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
	if (!Subsystem)
	{
		return;
	}

	// Primero se quita y después se agrega: si un contexto está en los dos juegos
	// (p. ej. IMC_MouseLook), queda puesto.
	for (UInputMappingContext* Context : ToRemove)
	{
		if (Context)
		{
			Subsystem->RemoveMappingContext(Context);
		}
	}
	for (UInputMappingContext* Context : ToAdd)
	{
		if (Context)
		{
			Subsystem->AddMappingContext(Context, 0);
		}
	}
}

bool AArgenTruckPlayerController::EnterVehicle(ATruckVehicle* Vehicle)
{
	AArgenTruckCharacter* Driver = Cast<AArgenTruckCharacter>(GetPawn());
	if (!Vehicle || !Driver || CurrentVehicle)
	{
		return false;
	}

	// 1. El personaje "desaparece" dentro de la cabina: quieto, invisible y sin chocar.
	UCharacterMovementComponent* Movement = Driver->GetCharacterMovement();
	Movement->StopMovementImmediately();
	Movement->DisableMovement();
	Driver->SetActorEnableCollision(false);
	Driver->SetActorHiddenInGame(true);
	Driver->SetFlashlightOn(false);  // en la cabina la E es el motor: la linterna se guarda

	// 2. Queda pegado al asiento: si el camión se mueve (Fase 2), el personaje viaja con él.
	Driver->AttachToComponent(Vehicle->GetDriverSeat(), FAttachmentTransformRules::SnapToTargetNotIncludingScale);

	// 3. Ahora se controla el camión, mirando hacia adelante y desde la cabina (D-011).
	Possess(Vehicle);
	SetControlRotation(Vehicle->GetActorRotation());
	Vehicle->UseCabinCamera();

	SeatedCharacter = Driver;
	CurrentVehicle = Vehicle;
	SwapMappingContexts(OnFootMappingContexts, VehicleMappingContexts);

	UE_LOG(LogArgenTruck, Log, TEXT("Subió al camión %s"), *GetNameSafe(Vehicle));
	return true;
}

bool AArgenTruckPlayerController::ExitVehicle()
{
	ATruckVehicle* Vehicle = CurrentVehicle;
	AArgenTruckCharacter* Driver = SeatedCharacter;
	if (!Vehicle || !Driver)
	{
		return false;
	}

	if (!Vehicle->IsSlowEnoughToExit())
	{
		ShowMessage(NSLOCTEXT("ArgenTruckPC", "ExitTooFast", "Detené el camión para bajar"));
		return false;
	}

	FVector ExitLocation;
	if (!FindSafeExitLocation(Vehicle, Driver, ExitLocation))
	{
		ShowMessage(NSLOCTEXT("ArgenTruckPC", "ExitBlocked", "No hay lugar para bajar"));
		return false;
	}

	// 1. Se suelta al personaje en el punto de bajada, mirando hacia donde indica ExitPoint.
	const FRotator ExitRotation(0.f, Vehicle->GetExitPoint()->GetComponentRotation().Yaw, 0.f);
	Driver->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	Driver->SetActorLocationAndRotation(ExitLocation, ExitRotation, false, nullptr, ETeleportType::TeleportPhysics);

	// 2. Vuelve a ser visible, sólido y caminante.
	Driver->SetActorHiddenInGame(false);
	Driver->SetActorEnableCollision(true);
	Driver->GetCharacterMovement()->SetMovementMode(MOVE_Walking);

	// 3. El camión queda listo para la próxima vez (siempre se entra en cabina) y se vuelve
	//    a controlar al personaje.
	Vehicle->UseCabinCamera();
	Possess(Driver);
	SetControlRotation(ExitRotation);

	SeatedCharacter = nullptr;
	CurrentVehicle = nullptr;
	SwapMappingContexts(VehicleMappingContexts, OnFootMappingContexts);

	UE_LOG(LogArgenTruck, Log, TEXT("Bajó del camión %s"), *GetNameSafe(Vehicle));
	return true;
}

bool AArgenTruckPlayerController::FindSafeExitLocation(const ATruckVehicle* Vehicle, const AArgenTruckCharacter* Driver, FVector& OutLocation) const
{
	const UCapsuleComponent* Capsule = Driver->GetCapsuleComponent();
	const float Radius = Capsule->GetScaledCapsuleRadius();
	const float HalfHeight = Capsule->GetScaledCapsuleHalfHeight();

	// ExitPoint marca aproximadamente dónde van los pies. El piso real puede estar un poco
	// más arriba o más abajo (banquina, rampa, tierra), así que primero se BUSCA el piso.
	const FVector Feet = Vehicle->GetExitPoint()->GetComponentLocation();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TruckExit), false, Driver);

	// 1. Piso: rayo hacia abajo desde la cintura hasta ExitGroundCheckDistance bajo los pies.
	//    Ejemplo: con 50 cm, un pozo de 1 m al lado de la puerta cuenta como "sin piso".
	FHitResult GroundHit;
	const FVector ProbeStart = Feet + FVector(0.f, 0.f, HalfHeight);
	const FVector ProbeEnd = Feet - FVector(0.f, 0.f, ExitGroundCheckDistance);
	if (!GetWorld()->LineTraceSingleByChannel(GroundHit, ProbeStart, ProbeEnd, ECC_Visibility, Params))
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("Bajada bloqueada: no hay piso bajo %s"), *Feet.ToCompactString());
		return false;
	}

	// 2. La cápsula se apoya 5 cm por encima del piso encontrado (cae esos 5 cm al bajar).
	//    Apoyarla justo sobre el piso cuenta como "chocar" en la prueba siguiente.
	const FVector Center = GroundHit.ImpactPoint + FVector(0.f, 0.f, HalfHeight + 5.f);

	// 3. ¿Entra la cápsula sin chocar con nada? (incluido el propio camión, p. ej. el escalón)
	FHitResult BlockingHit;
	if (GetWorld()->SweepSingleByChannel(BlockingHit, Center, Center, FQuat::Identity, ECC_Pawn,
		FCollisionShape::MakeCapsule(Radius, HalfHeight), Params))
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("Bajada bloqueada: la cápsula choca con %s (%s)"),
			*GetNameSafe(BlockingHit.GetActor()), *GetNameSafe(BlockingHit.GetComponent()));
		return false;
	}

	OutLocation = Center;
	return true;
}

void AArgenTruckPlayerController::ShowMessage(const FText& Message, float Seconds)
{
	ActiveMessage = Message;
	MessageEndTime = GetWorld()->GetTimeSeconds() + Seconds;
}

bool AArgenTruckPlayerController::GetActiveMessage(FText& OutMessage) const
{
	if (GetWorld()->GetTimeSeconds() < MessageEndTime)
	{
		OutMessage = ActiveMessage;
		return true;
	}
	return false;
}

// --- Tablero de trabajos ------------------------------------------------------------------

void AArgenTruckPlayerController::OpenJobBoard(AJobBoard* Board)
{
	CloseShop();
	OpenBoard = Board;
}

void AArgenTruckPlayerController::CloseJobBoard()
{
	OpenBoard = nullptr;
}

void AArgenTruckPlayerController::SelectJobOffer(int32 OptionNumber)
{
	AJobBoard* Board = OpenBoard.Get();
	if (!Board)
	{
		return;  // sin menú abierto, las teclas 1/2/3 no hacen nada
	}

	TArray<FName> Ids;
	TArray<FCargoContract> Offers;
	Board->GetOffers(Ids, Offers);
	const int32 Index = OptionNumber - 1;
	if (!Offers.IsValidIndex(Index))
	{
		return;
	}

	UJobSubsystem* Jobs = GetGameInstance()->GetSubsystem<UJobSubsystem>();
	if (!Jobs->AcceptContract(Ids[Index], Offers[Index], Board->GetOfferTrailer(Index), GetWorld()->GetTimeSeconds()))
	{
		ShowMessage(NSLOCTEXT("ArgenTruckPC", "JobBusy", "Ya tenés un trabajo en curso"));
		return;
	}

	// Ejemplo: "Trabajo aceptado: Cemento en bolsas. Buscá el semi en la playa y engancharlo (J)".
	ShowMessage(FText::Format(NSLOCTEXT("ArgenTruckPC", "JobAccepted", "Trabajo aceptado: {0}. Buscá el semi en la playa y engancharlo (J)"),
		Offers[Index].Cargo), 5.f);
	CloseJobBoard();
}

void AArgenTruckPlayerController::OnMenuOption(int32 OptionNumber)
{
	// La tecla va al menú que esté abierto (si no hay ninguno, no hace nada).
	if (OpenBoard.IsValid())
	{
		SelectJobOffer(OptionNumber);
	}
	else if (OpenShopCounter.IsValid())
	{
		BuyShopItem(OptionNumber);
	}
}

// --- Minimercado ----------------------------------------------------------------------------

void AArgenTruckPlayerController::OpenShop(AShopCounter* Shop)
{
	CloseJobBoard();
	OpenShopCounter = Shop;
}

void AArgenTruckPlayerController::CloseShop()
{
	OpenShopCounter = nullptr;
}

AArgenTruckCharacter* AArgenTruckPlayerController::GetDriver() const
{
	if (AArgenTruckCharacter* OnFoot = Cast<AArgenTruckCharacter>(GetPawn()))
	{
		return OnFoot;
	}
	return SeatedCharacter;
}

bool AArgenTruckPlayerController::BuyShopItem(int32 OptionNumber)
{
	const AShopCounter* Shop = OpenShopCounter.Get();
	if (!Shop)
	{
		return false;
	}
	TArray<FShopItem> Items;
	TArray<FName> Ids;
	Shop->GetItems(Items, &Ids);
	if (!Items.IsValidIndex(OptionNumber - 1))
	{
		return false;
	}
	const FShopItem& Item = Items[OptionNumber - 1];
	const FName ItemId = Ids[OptionNumber - 1];
	UWalletSubsystem* Wallet = UWalletSubsystem::Get(this);
	UDriverNeedsComponent* Needs = GetDriver() ? GetDriver()->GetNeeds() : nullptr;
	if (!Wallet || !Needs)
	{
		return false;
	}
	// Límite por descanso. Ejemplo: el cuarto café -> "Ya tomaste 3 de Café: lo que necesitás es dormir".
	if (Item.MaxPerRest > 0 && Needs->GetConsumedSinceRest(ItemId) >= Item.MaxPerRest)
	{
		ShowMessage(FText::Format(NSLOCTEXT("ArgenTruckPC", "ShopLimit", "Ya tomaste {0} de {1}: lo que necesitás es dormir"),
			FText::AsNumber(Item.MaxPerRest), Item.Name), 3.f);
		return false;
	}
	if (Wallet->GetMoney() < Item.PriceARS)
	{
		ShowMessage(FText::Format(NSLOCTEXT("ArgenTruckPC", "ShopNoMoney", "No te alcanza para {0}"), Item.Name));
		return false;
	}
	// Se paga y se consume en el acto. Ejemplo: "Compraste Agua mineral 500 ml ($1.200)".
	Wallet->AddMoney(-Item.PriceARS);
	Needs->ChangeNeeds(Item.Fatigue, Item.Hunger, Item.Thirst);
	if (Item.MaxPerRest > 0)
	{
		Needs->NoteConsumed(ItemId);
	}
	ShowMessage(FText::Format(NSLOCTEXT("ArgenTruckPC", "ShopBought", "Compraste {0} ({1})"), Item.Name,
		UWalletSubsystem::FormatPesos(Item.PriceARS)), 3.f);
	return true;
}

// --- Dormir -----------------------------------------------------------------------------------

bool AArgenTruckPlayerController::SleepInBunk()
{
	ATruckVehicle* Truck = CurrentVehicle;
	const UDriverNeedsComponent* Needs = GetDriver() ? GetDriver()->GetNeeds() : nullptr;
	if (!Truck || !Needs || bSleeping)
	{
		return false;  // la cucheta es del camión: hay que estar al volante
	}
	if (!Truck->IsSlowEnoughToExit())
	{
		ShowMessage(NSLOCTEXT("ArgenTruckPC", "SleepMoving", "Detené el camión para dormir"));
		return false;
	}
	if (!Needs->IsTiredEnoughToSleep())
	{
		ShowMessage(NSLOCTEXT("ArgenTruckPC", "NotTired", "Aún podés seguir conduciendo, no estás tan cansado"), 3.f);
		return false;
	}
	Truck->StopEngine();
	return StartSleep(false);
}

bool AArgenTruckPlayerController::StartSleep(bool bHotel)
{
	UDriverNeedsComponent* Needs = GetDriver() ? GetDriver()->GetNeeds() : nullptr;
	if (!Needs || bSleeping)
	{
		return false;
	}
	bSleeping = true;
	bSleepingAtHotel = bHotel;
	SleepElapsed = 0.f;
	SleepScreenSeconds = Needs->GetSleepScreenSeconds();
	Needs->SetAsleep(true);
	CloseJobBoard();
	CloseShop();
	// Sin control mientras duerme (ni caminar ni manejar ni mirar).
	if (APawn* MyPawn = GetPawn())
	{
		MyPawn->DisableInput(this);
	}
	SetIgnoreLookInput(true);
	SetIgnoreMoveInput(true);
	return true;
}

float AArgenTruckPlayerController::GetSleepProgress() const
{
	return bSleeping ? FMath::Clamp(SleepElapsed / FMath::Max(SleepScreenSeconds, 0.1f), 0.f, 1.f) : 0.f;
}

void AArgenTruckPlayerController::WakeUp()
{
	UDriverNeedsComponent* Needs = GetDriver() ? GetDriver()->GetNeeds() : nullptr;
	bSleeping = false;
	if (APawn* MyPawn = GetPawn())
	{
		MyPawn->EnableInput(this);
	}
	SetIgnoreLookInput(false);
	SetIgnoreMoveInput(false);
	if (!Needs)
	{
		return;
	}
	Needs->SetAsleep(false);
	Needs->ApplySleep(bSleepingAtHotel);
	// Las horas dormidas pasan en el reloj (se despierta 8 horas después) y en el plazo del trabajo.
	if (ADayNightCycle* Clock = ADayNightCycle::Get(this))
	{
		Clock->AdvanceHours(Needs->GetSleepHours());
	}
	if (UJobSubsystem* Jobs = UJobSubsystem::Get(this))
	{
		Jobs->AdvanceTime(Needs->GetSleepRealSeconds());
	}
	// Ejemplo: "Dormiste 8 horas en la cucheta. Cansancio 30 %".
	ShowMessage(FText::Format(NSLOCTEXT("ArgenTruckPC", "WokeUp", "Dormiste {0} horas {1}. Cansancio {2} %"),
		FText::AsNumber(FMath::RoundToInt(Needs->GetSleepHours())),
		bSleepingAtHotel ? NSLOCTEXT("ArgenTruckPC", "AtHotel", "en el hotel (con desayuno)") : NSLOCTEXT("ArgenTruckPC", "InBunk", "en la cucheta"),
		FText::AsNumber(FMath::RoundToInt(Needs->GetFatigue()))), 5.f);
	if (USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		Saves->SaveGame(GetWorld(), this);
	}
}

void AArgenTruckPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	// Tabla acercada: el mouse elige qué parte de la hoja se ve. Mouse a la derecha -> se ve
	// más la derecha; mouse arriba -> más arriba.
	if (bClipboardOpen && ClipboardZoomStep > 0)
	{
		float DeltaX = 0.f, DeltaY = 0.f;
		GetInputMouseDelta(DeltaX, DeltaY);
		ClipboardPan.X = FMath::Clamp(ClipboardPan.X + DeltaX * ClipboardPanSpeed, -1.f, 1.f);
		ClipboardPan.Y = FMath::Clamp(ClipboardPan.Y + DeltaY * ClipboardPanSpeed, -1.f, 1.f);
	}

	// Durmiendo: cuando termina la pantalla de "Durmiendo...", se despierta.
	if (bSleeping)
	{
		SleepElapsed += DeltaTime;
		if (SleepElapsed >= SleepScreenSeconds)
		{
			WakeUp();
		}
	}

	// Para el guardado: dónde está el jugador (al salir del juego ya no se puede preguntar).
	if (USaveGameSubsystem* Saves = GetGameInstance() ? GetGameInstance()->GetSubsystem<USaveGameSubsystem>() : nullptr)
	{
		Saves->RememberPlayer(this);
	}

	// Los menús se cierran solos si el jugador se aleja o ya no está a pie.
	const APawn* MyPawn = GetPawn();
	auto TooFar = [MyPawn, this](const AActor* MenuActor)
	{
		return !Cast<AArgenTruckCharacter>(MyPawn) || FVector::Dist(MyPawn->GetActorLocation(), MenuActor->GetActorLocation()) > JobBoardMaxDistance;
	};
	if (const AJobBoard* Board = OpenBoard.Get(); Board && TooFar(Board))
	{
		CloseJobBoard();
	}
	if (const AShopCounter* Shop = OpenShopCounter.Get(); Shop && TooFar(Shop))
	{
		CloseShop();
	}
}

