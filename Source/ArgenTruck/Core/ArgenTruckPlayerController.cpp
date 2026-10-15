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
	// (No Esc: en el editor, Esc corta el Play.)
	InputComponent->BindKey(EKeys::BackSpace, IE_Pressed, this, &AArgenTruckPlayerController::OnMenuClose);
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

void AArgenTruckPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	// El menú se cierra solo si el jugador se aleja del tablero o ya no está a pie.
	if (const AJobBoard* Board = OpenBoard.Get())
	{
		const APawn* MyPawn = GetPawn();
		if (!Cast<AArgenTruckCharacter>(MyPawn) || FVector::Dist(MyPawn->GetActorLocation(), Board->GetActorLocation()) > JobBoardMaxDistance)
		{
			CloseJobBoard();
		}
	}
}

