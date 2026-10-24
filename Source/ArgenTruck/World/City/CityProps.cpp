// CityProps.cpp
// Las instancias de una celda de ciudad: al empezar a jugar, anota sus faroles para que se prendan de noche.

#include "World/City/CityProps.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "World/City/StreetLightSubsystem.h"

ACityProps::ACityProps()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
	Tags.Add(TEXT("NoPlants"));   // el campo no planta sobre las casas ni entre ellas (D-060)
}

void ACityProps::BeginPlay()
{
	Super::BeginPlay();
	if (UStreetLightSubsystem* Lights = GetWorld()->GetSubsystem<UStreetLightSubsystem>())
	{
		Lights->Register(this);
	}
}

void ACityProps::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UStreetLightSubsystem* Lights = GetWorld() ? GetWorld()->GetSubsystem<UStreetLightSubsystem>() : nullptr)
	{
		Lights->Unregister(this);
	}
	Super::EndPlay(Reason);
}
