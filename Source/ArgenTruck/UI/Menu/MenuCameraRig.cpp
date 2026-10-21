// MenuCameraRig.cpp
// Cámara que gira alrededor del camión en el menú.

#include "UI/Menu/MenuCameraRig.h"
#include "Camera/CameraComponent.h"

AMenuCameraRig::AMenuCameraRig()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;   // el menú pausa el juego, pero la cámara sigue girando
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	RootComponent = Camera;
	Camera->SetFieldOfView(55.f);
}

void AMenuCameraRig::Setup(AActor* InTarget, float DistanceM, float HeightM, float OrbitSeconds)
{
	Target = InTarget;
	Distance = DistanceM * 100.f;
	Height = HeightM * 100.f;
	DegreesPerSecond = 360.f / FMath::Max(OrbitSeconds, 10.f);
	if (InTarget)
	{
		// Empezar mirando el camión de 3/4 de adelante (ángulo respecto de hacia dónde apunta).
		Angle = InTarget->GetActorRotation().Yaw + 35.f;
	}
	Place();
}

void AMenuCameraRig::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// Con el juego en pausa DeltaSeconds sigue llegando (tick en pausa); se limita por si hubo un salto.
	Angle = FMath::Fmod(Angle + DegreesPerSecond * FMath::Min(DeltaSeconds, 0.1f), 360.f);
	Place();
}

void AMenuCameraRig::Place()
{
	const AActor* T = Target.Get();
	if (!T)
	{
		return;
	}
	// Centro: el medio del camión (su caja de colisión), un poco más bajo que el techo.
	FVector Origin, Extent;
	T->GetActorBounds(true, Origin, Extent);
	const FVector Center = Origin + FVector(0.0, 0.0, -Extent.Z * 0.25);
	const float Rad = FMath::DegreesToRadians(Angle);
	const FVector Eye = Center + FVector(FMath::Cos(Rad) * Distance, FMath::Sin(Rad) * Distance, Height);
	SetActorLocationAndRotation(Eye, (Center - Eye).Rotation());
}
