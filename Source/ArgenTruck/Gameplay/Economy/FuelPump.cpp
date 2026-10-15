// FuelPump.cpp
// Carga de gasoil: el playero llena el tanque de a poco y se cobra lo cargado.

#include "Gameplay/Economy/FuelPump.h"
#include "ArgenTruck.h"
#include "Components/StaticMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Core/SaveGameSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Vehicles/TruckVehicle.h"

AFuelPump::AFuelPump()
{
	// Solo trabaja mientras carga (se prende y apaga en StartFilling / FinishFilling).
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Island = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Island"));
	Island->SetupAttachment(Root);
	Dispenser = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Dispenser"));
	Dispenser->SetupAttachment(Root);
	AttendantBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AttendantBody"));
	AttendantBody->SetupAttachment(Root);
	AttendantHead = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AttendantHead"));
	AttendantHead->SetupAttachment(Root);

	InteractText = NSLOCTEXT("FuelPump", "InteractText", "Hablar con el playero");
}

ATruckVehicle* AFuelPump::FindNearbyTruck() const
{
	ATruckVehicle* Best = nullptr;
	float BestDistance = MaxTruckDistance;
	for (TActorIterator<ATruckVehicle> It(GetWorld()); It; ++It)
	{
		const float Distance = FVector::Dist2D(It->GetActorLocation(), GetActorLocation());
		if (Distance <= BestDistance)
		{
			Best = *It;
			BestDistance = Distance;
		}
	}
	return Best;
}

bool AFuelPump::StartFilling(ATruckVehicle* Truck, FText& OutReason)
{
	const UWalletSubsystem* Wallet = UWalletSubsystem::Get(this);
	if (!Truck)
	{
		OutReason = NSLOCTEXT("FuelPump", "NoTruck", "Playero: ¿Y el camión? Arrimalo al surtidor.");
		return false;
	}
	if (Truck->GetEngineState() != ETruckEngineState::Off)
	{
		OutReason = NSLOCTEXT("FuelPump", "EngineOn", "Playero: Apagá el motor, jefe.");
		return false;
	}
	if (Truck->GetFuelLiters() >= Truck->GetFuelCapacity() - 0.5f)
	{
		OutReason = NSLOCTEXT("FuelPump", "Full", "Playero: Ya tenés el tanque lleno.");
		return false;
	}
	if (!Wallet || Wallet->GetMoney() < PricePerLiter)
	{
		OutReason = NSLOCTEXT("FuelPump", "NoMoney", "Playero: No te alcanza ni para un litro.");
		return false;
	}
	FillingTruck = Truck;
	FilledLiters = 0.f;
	Charged = 0;
	SetActorTickEnabled(true);
	UE_LOG(LogArgenTruck, Log, TEXT("Surtidor %s: carga a %s (%.0f / %.0f L)"), *GetName(), *Truck->GetName(),
		Truck->GetFuelLiters(), Truck->GetFuelCapacity());
	return true;
}

void AFuelPump::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ATruckVehicle* Truck = FillingTruck.Get();
	UWalletSubsystem* Wallet = UWalletSubsystem::Get(this);
	if (!Truck || !Wallet)
	{
		FinishFilling(FText::GetEmpty());
		return;
	}
	// Se corta si arrancan o se mueven (la manguera sigue puesta...). Solo cuenta la velocidad
	// horizontal: el rebote de la suspensión al subir o bajar no es "moverse".
	if (Truck->GetEngineState() != ETruckEngineState::Off || Truck->GetVelocity().Size2D() * 0.036f > 1.f)
	{
		FinishFilling(NSLOCTEXT("FuelPump", "Interrupted", "Playero: ¡Pará, que no terminé!"));
		return;
	}

	// Carga de este cuadro, limitada por lo que se puede pagar.
	// Ejemplo: 2,5 L/s a $1.500 -> $3.750 por segundo.
	const float Affordable = static_cast<float>(Wallet->GetMoney()) / static_cast<float>(PricePerLiter);
	const float Added = Truck->AddFuel(FMath::Min(FillRateLitersPerSecond * DeltaSeconds, Affordable));
	FilledLiters += Added;
	// Se cobra lo cargado hasta ahora, redondeado: así no se pierde ni se regala ningún peso.
	const int64 ShouldHaveCharged = FMath::RoundToInt64(FilledLiters * PricePerLiter);
	Wallet->AddMoney(-(ShouldHaveCharged - Charged));
	Charged = ShouldHaveCharged;

	if (Truck->GetFuelLiters() >= Truck->GetFuelCapacity() - 0.01f)
	{
		FinishFilling(NSLOCTEXT("FuelPump", "Done", "Playero: Listo, lleno."));
	}
	else if (Wallet->GetMoney() < PricePerLiter * 0.1f || Added <= 0.f)
	{
		FinishFilling(NSLOCTEXT("FuelPump", "OutOfMoney", "Playero: Hasta acá te alcanza."));
	}
}

void AFuelPump::FinishFilling(const FText& Reason)
{
	SetActorTickEnabled(false);
	if (AArgenTruckPlayerController* PC = Customer.Get(); PC && !Reason.IsEmpty())
	{
		// Ejemplo: "Playero: Listo, lleno. Cargué 280 L: son $420.000".
		PC->ShowMessage(FText::Format(NSLOCTEXT("FuelPump", "Summary", "{0} Cargué {1} L: son {2}"), Reason,
			FText::AsNumber(FMath::RoundToInt(FilledLiters)), UWalletSubsystem::FormatPesos(Charged)), 6.f);
	}
	UE_LOG(LogArgenTruck, Log, TEXT("Surtidor %s: cargó %.1f L, cobró $%lld"), *GetName(), FilledLiters, Charged);
	FillingTruck = nullptr;
	if (Charged > 0)
	{
		if (USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
		{
			Saves->SaveGame(GetWorld());  // plata y gasoil al día
		}
	}
}

bool AFuelPump::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	return HitComponent == Dispenser || HitComponent == AttendantBody || HitComponent == AttendantHead;
}

FText AFuelPump::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return InteractText;
}

void AFuelPump::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	AArgenTruckPlayerController* PC = InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr;
	if (!PC)
	{
		return;
	}
	if (IsFilling())
	{
		PC->ShowMessage(NSLOCTEXT("FuelPump", "Busy", "Playero: Ya te estoy cargando, aguantá."), 3.f);
		return;
	}
	FText Reason;
	Customer = PC;
	if (StartFilling(FindNearbyTruck(), Reason))
	{
		PC->ShowMessage(FText::Format(NSLOCTEXT("FuelPump", "Start", "Playero: ¿Lleno? Dale. ({0} el litro)"),
			UWalletSubsystem::FormatPesos(PricePerLiter)), 4.f);
	}
	else
	{
		PC->ShowMessage(Reason, 4.f);
	}
}
