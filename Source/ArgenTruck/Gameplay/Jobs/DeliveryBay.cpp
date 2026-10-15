// DeliveryBay.cpp
// Comprobación de "semi bien estacionado" y brillo verde en el piso.

#include "Gameplay/Jobs/DeliveryBay.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Vehicles/TrailerVehicle.h"

ADeliveryBay::ADeliveryBay()
{
	// Revisar 10 veces por segundo alcanza para prender el brillo.
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	// Solo sirve como medida: no choca con nada ni se ve en el juego.
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	Area->SetupAttachment(Root);
	Area->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Area->SetHiddenInGame(true);
	Area->SetBoxExtent(FVector(777.f, 190.f, 100.f));

	Glow = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Root);
	Glow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Glow->SetCastShadow(false);
	Glow->SetVisibility(false);

	BayLabel = NSLOCTEXT("DeliveryBay", "DefaultLabel", "Dársena");
}

void ADeliveryBay::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Verde solo si es LA dársena del trabajo y el semi (enganchado) quedó bien adentro.
	const UJobSubsystem* Jobs = GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr;
	const bool bShow = Jobs && Jobs->GetActiveJob().AssignedBay.Get() == this && Jobs->IsJobTrailerParkedInBay();
	if (Glow->IsVisible() != bShow)
	{
		Glow->SetVisibility(bShow);
	}
}

bool ADeliveryBay::IsTrailerParked(const ATrailerVehicle* Trailer) const
{
	const USkeletalMeshComponent* Mesh = Trailer ? Trailer->GetMesh() : nullptr;
	const USkeletalMesh* Asset = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
	if (!Asset)
	{
		return false;
	}
	if (Trailer->GetVelocity().Size() * 0.036f > MaxParkedSpeedKmh)
	{
		return false;  // todavía se mueve
	}

	// Planta del semi = caja de la malla (largo x ancho). Ejemplo, la mula: 13,54 x 2,6 m.
	const FBoxSphereBounds Bounds = Asset->GetImportedBounds();
	const FVector Min = Bounds.Origin - Bounds.BoxExtent;
	const FVector Max = Bounds.Origin + Bounds.BoxExtent;
	const FTransform& TrailerTransform = Mesh->GetComponentTransform();
	const FTransform& AreaTransform = Area->GetComponentTransform();
	const FVector Extent = Area->GetScaledBoxExtent();

	// Las 4 esquinas, pasadas al espacio del rectángulo: todas tienen que caer adentro (la
	// altura no importa).
	for (const float X : {Min.X, Max.X})
	{
		for (const float Y : {Min.Y, Max.Y})
		{
			const FVector World = TrailerTransform.TransformPosition(FVector(X, Y, 0.f));
			const FVector Local = AreaTransform.InverseTransformPositionNoScale(World);
			if (FMath::Abs(Local.X) > Extent.X || FMath::Abs(Local.Y) > Extent.Y)
			{
				return false;
			}
		}
	}
	return true;
}
