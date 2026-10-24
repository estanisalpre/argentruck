// StreetLightSubsystem.cpp
// Faroles de noche: hora al material de las lámparas y focos de verdad en los faroles prendidos más cercanos.

#include "World/City/StreetLightSubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "World/City/CityProps.h"
#include "World/City/CityTypes.h"
#include "World/DayNightCycle.h"

namespace
{
	constexpr float AssignInterval = 0.25f;   // cada cuánto (s reales) se reparten los focos
}

UStreetLightSubsystem* UStreetLightSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UStreetLightSubsystem>() : nullptr;
}

bool UStreetLightSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UStreetLightSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UStreetLightSubsystem, STATGROUP_Tickables);
}

void UStreetLightSubsystem::Register(ACityProps* Props)
{
	if (Props)
	{
		Sources.AddUnique(Props);
		if (!Spec)
		{
			Spec = Props->LightsSpec;
		}
		bGridDirty = true;
	}
}

void UStreetLightSubsystem::Unregister(ACityProps* Props)
{
	Sources.Remove(Props);
	bGridDirty = true;
}

void UStreetLightSubsystem::RebuildGrid()
{
	Grid.Reset();
	GridCellCm = FMath::Max(Spec ? Spec->MaxDistanceM : 260.f, 50.f) * 100.0;
	for (const TWeakObjectPtr<ACityProps>& Source : Sources)
	{
		const ACityProps* Props = Source.Get();
		if (!Props)
		{
			continue;
		}
		for (int32 I = 0; I < Props->LampHeads.Num(); ++I)
		{
			const FVector& P = Props->LampHeads[I];
			Grid.FindOrAdd(FIntPoint(FMath::FloorToInt(P.X / GridCellCm), FMath::FloorToInt(P.Y / GridCellCm)))
				.Add({P, Props->LampDelays.IsValidIndex(I) ? Props->LampDelays[I] : 0.f});
		}
	}
	bGridDirty = false;
}

int32 UStreetLightSubsystem::GetLampCount() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<ACityProps>& Source : Sources)
	{
		Count += Source.IsValid() ? Source->LampHeads.Num() : 0;
	}
	return Count;
}

bool UStreetLightSubsystem::IsLampOn(float Hour, float DelayMinutes) const
{
	if (!Spec)
	{
		return false;
	}
	// Ventana de la noche corrida por el retraso de este farol; puede cruzar la medianoche (19:30 -> 6:30).
	const float Shift = DelayMinutes / 60.f;
	const float On = FMath::Fmod(Spec->OnHour + Shift, 24.f);
	const float Off = FMath::Fmod(Spec->OffHour + Shift, 24.f);
	return On <= Off ? (Hour >= On && Hour < Off) : (Hour >= On || Hour < Off);
}

void UStreetLightSubsystem::EnsurePool()
{
	if (PoolActor || !Spec)
	{
		return;
	}
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	PoolActor = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	if (!PoolActor)
	{
		return;
	}
	USceneComponent* Root = NewObject<USceneComponent>(PoolActor, TEXT("Root"));
	PoolActor->SetRootComponent(Root);
	Root->RegisterComponent();
	for (int32 I = 0; I < Spec->MaxLights; ++I)
	{
		USpotLightComponent* Light = NewObject<USpotLightComponent>(PoolActor);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(Spec->Intensity);
		Light->SetUseTemperature(true);
		Light->SetTemperature(Spec->Temperature);
		Light->SetAttenuationRadius(Spec->AttenuationRadius);
		Light->SetInnerConeAngle(Spec->InnerCone);
		Light->SetOuterConeAngle(Spec->OuterCone);
		Light->SetCastShadows(Spec->bCastShadows);
		Light->SetVolumetricScatteringIntensity(0.f);
		Light->SetVisibility(false);
		Light->SetupAttachment(Root);
		Light->RegisterComponent();
		Pool.Add(Light);
	}
}

void UStreetLightSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	const ADayNightCycle* Clock = ADayNightCycle::Get(World);
	if (!Spec || !Clock)
	{
		return;
	}
	const float Hour = Clock->GetHour();
	// Sol por encima de 14° = pleno día; por debajo de -6° = noche (igual que los faros de los vehículos).
	Daylight = FMath::Clamp((Clock->GetSunElevation() + 6.f) / 20.f, 0.f, 1.f);
	// La hora al material de las lámparas (cada lámpara compara con su propio retraso).
	if (Spec->Params)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(World, Spec->Params, TEXT("Hour"), Hour);
		UKismetMaterialLibrary::SetScalarParameterValue(World, Spec->Params, TEXT("OnHour"), Spec->OnHour);
		UKismetMaterialLibrary::SetScalarParameterValue(World, Spec->Params, TEXT("OffHour"), Spec->OffHour);
		UKismetMaterialLibrary::SetScalarParameterValue(World, Spec->Params, TEXT("Daylight"), Daylight);
	}
	AssignTimer -= DeltaTime;
	if (AssignTimer > 0.f)
	{
		return;
	}
	AssignTimer = AssignInterval;
	const APlayerController* PC = World->GetFirstPlayerController();
	if (PC && PC->PlayerCameraManager)
	{
		AssignLights(PC->PlayerCameraManager->GetCameraLocation(), Hour);
	}
}

void UStreetLightSubsystem::AssignLights(const FVector& Camera, float Hour)
{
	// Los faroles prendidos dentro del alcance, del más cercano al más lejano (solo los 9 cuadrados de alrededor).
	if (bGridDirty)
	{
		RebuildGrid();
	}
	const double MaxDist2 = FMath::Square(Spec->MaxDistanceM * 100.0);
	const FIntPoint Here(FMath::FloorToInt(Camera.X / GridCellCm), FMath::FloorToInt(Camera.Y / GridCellCm));
	TArray<TPair<double, FVector>> Near;
	for (int32 DX = -1; DX <= 1; ++DX)
	{
		for (int32 DY = -1; DY <= 1; ++DY)
		{
			const TArray<FLamp>* Cell = Grid.Find(Here + FIntPoint(DX, DY));
			if (!Cell)
			{
				continue;
			}
			for (const FLamp& Lamp : *Cell)
			{
				const double D2 = FVector::DistSquared(Lamp.Head, Camera);
				if (D2 < MaxDist2 && IsLampOn(Hour, Lamp.Delay))
				{
					Near.Emplace(D2, Lamp.Head);
				}
			}
		}
	}
	if (Near.IsEmpty() && ActiveLights == 0)
	{
		return;   // de día o lejos de toda ciudad: no se crea nada
	}
	EnsurePool();
	Near.Sort([](const TPair<double, FVector>& A, const TPair<double, FVector>& B) { return A.Key < B.Key; });
	ActiveLights = FMath::Min(Near.Num(), Pool.Num());
	const float Intensity = Spec->Intensity * FMath::Lerp(1.f, Spec->DaylightLightFactor, Daylight);
	for (int32 I = 0; I < Pool.Num(); ++I)
	{
		USpotLightComponent* Light = Pool[I];
		if (I < ActiveLights)
		{
			// Apenas debajo de la lámpara, apuntando al piso.
			Light->SetWorldLocationAndRotation(Near[I].Value - FVector(0, 0, 10), FRotator(-90.f, 0.f, 0.f));
			Light->SetIntensity(Intensity);
			Light->SetVisibility(true);
		}
		else if (Light->IsVisible())
		{
			Light->SetVisibility(false);
		}
	}
}
