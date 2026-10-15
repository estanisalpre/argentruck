// GateGuard.cpp
// Lo que contesta el de seguridad según cómo venga el trabajo, y la asignación de dársena.

#include "Gameplay/Jobs/GateGuard.h"
#include "ArgenTruck.h"
#include "Components/StaticMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Gameplay/Jobs/DeliveryBay.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Vehicles/TrailerVehicle.h"

AGateGuard::AGateGuard()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Booth = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Booth"));
	Booth->SetupAttachment(Root);
	GuardBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GuardBody"));
	GuardBody->SetupAttachment(Root);
	GuardHead = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GuardHead"));
	GuardHead->SetupAttachment(Root);

	InteractText = NSLOCTEXT("GateGuard", "InteractText", "Hablar con seguridad");
}

bool AGateGuard::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	// Se le habla mirándolo a él o a la casilla.
	return HitComponent == Booth || HitComponent == GuardBody || HitComponent == GuardHead;
}

FText AGateGuard::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return InteractText;
}

void AGateGuard::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	AArgenTruckPlayerController* PC = InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr;
	UJobSubsystem* Jobs = GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr;
	if (!PC || !Jobs)
	{
		return;
	}
	auto Say = [PC](const FText& Text) { PC->ShowMessage(Text, 7.f); };

	// 1. ¿Trae algo para acá?
	const FActiveJob& Job = Jobs->GetActiveJob();
	if (!Jobs->HasActiveJob() || Job.Contract.DestinationZone != ZoneId)
	{
		Say(NSLOCTEXT("GateGuard", "NothingForYou", "Seguridad: Buenas. No tengo nada a tu nombre para descargar acá."));
		return;
	}
	if (Job.Stage == EJobStage::Delivered)
	{
		Say(NSLOCTEXT("GateGuard", "AlreadyDelivered", "Seguridad: Ya quedó descargado. Lo que falta es cobrar."));
		return;
	}

	// 2. Ya tiene dársena: se la repite.
	if (const ADeliveryBay* Bay = Job.AssignedBay.Get())
	{
		Say(FText::Format(NSLOCTEXT("GateGuard", "RepeatBay", "Seguridad: Te dije la {0}. Dejalo de culata contra el galpón."), Bay->GetBayLabel()));
		return;
	}

	// 3. Tiene que venir con el semi del trabajo, enganchado y cerca de la garita.
	const ATrailerVehicle* Trailer = Job.Trailer.Get();
	if (Job.Stage != EJobStage::InTransit || !Trailer || !Trailer->IsCoupled()
		|| FVector::Dist2D(Trailer->GetActorLocation(), GetActorLocation()) > MaxTrailerDistance)
	{
		Say(NSLOCTEXT("GateGuard", "BringTrailer", "Seguridad: ¿Y la carga? Traé el semi hasta la entrada y hablamos."));
		return;
	}

	// 4. Asigna una dársena libre de este lugar, al azar.
	// Ejemplo: libres A3, A5 y A7 -> "Andá a la Puerta A5".
	TArray<ADeliveryBay*> FreeBays;
	for (TActorIterator<ADeliveryBay> It(GetWorld()); It; ++It)
	{
		if (It->GetZoneId() == ZoneId && !It->IsOccupied())
		{
			FreeBays.Add(*It);
		}
	}
	if (FreeBays.IsEmpty())
	{
		Say(NSLOCTEXT("GateGuard", "Full", "Seguridad: Está todo ocupado, esperá un rato."));
		return;
	}
	ADeliveryBay* Bay = FreeBays[FMath::RandRange(0, FreeBays.Num() - 1)];
	Jobs->AssignBay(Bay);
	Say(FText::Format(NSLOCTEXT("GateGuard", "AssignBay", "Seguridad: Buenas. {0}, ¿no? Andá a la {1}. Dejalo de culata contra el galpón."),
		Job.Contract.Cargo, Bay->GetBayLabel()));
	UE_LOG(LogArgenTruck, Log, TEXT("Seguridad asigna %s al trabajo %s"), *Bay->GetBayLabel().ToString(), *Job.ContractId.ToString());
}
