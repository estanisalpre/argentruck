// VehicleLightsComponent.cpp
// Armado de luces y escobillas desde el Data Asset, y su lógica (llave, guiños, freno, limpia).

#include "Vehicles/Lights/VehicleLightsComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureLightProfile.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "World/DayNightCycle.h"

UVehicleLightsComponent::UVehicleLightsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

double UVehicleLightsComponent::Now() const
{
	return GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
}

void UVehicleLightsComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!Spec)
	{
		return;
	}
	BuildLamps();
	BuildWipers();
	UpdateLamps();
}

USceneComponent* UVehicleLightsComponent::GetBoneRoot(FName Bone)
{
	// Una raíz por hueso, pegada a él y ubicada donde está la malla al empezar: así las luces se
	// definen en coordenadas de la malla y después siguen al hueso (p. ej. la cabina se mece).
	if (TObjectPtr<USceneComponent>* Found = BoneRoots.Find(Bone))
	{
		return *Found;
	}
	USkeletalMeshComponent* Mesh = GetOwner()->FindComponentByClass<USkeletalMeshComponent>();
	if (!Mesh)
	{
		return nullptr;
	}
	USceneComponent* Root = NewObject<USceneComponent>(GetOwner());
	Root->SetupAttachment(Mesh);
	Root->RegisterComponent();
	Root->SetWorldTransform(Mesh->GetComponentTransform());
	const FName Socket = (!Bone.IsNone() && Mesh->GetBoneIndex(Bone) != INDEX_NONE) ? Bone : NAME_None;
	Root->AttachToComponent(Mesh, FAttachmentTransformRules::KeepWorldTransform, Socket);
	BoneRoots.Add(Bone, Root);
	Created.Add(Root);
	return Root;
}

void UVehicleLightsComponent::BuildLamps()
{
	for (const FVehicleLampDef& Def : Spec->Lamps)
	{
		USceneComponent* Root = GetBoneRoot(Def.Bone);
		if (!Root)
		{
			continue;
		}
		FLampInstance Lamp;
		Lamp.Def = &Def;

		// Vidrio: una caja del tamaño de la luz (la malla base mide 1 m) con su material propio.
		// Una luz puede traer su propia forma (Def.Mesh: p. ej. un faro redondo).
		if (UStaticMesh* LensMesh = Def.Mesh ? Def.Mesh.Get() : Spec->LampMesh.Get())
		{
			UStaticMeshComponent* Lens = NewObject<UStaticMeshComponent>(GetOwner());
			Lens->SetStaticMesh(LensMesh);
			Lens->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Lens->SetCastShadow(false);
			Lens->SetupAttachment(Root);
			Lens->SetRelativeLocationAndRotation(Def.Location, Def.Rotation);
			Lens->SetRelativeScale3D(Def.Size / 100.f);
			Lens->RegisterComponent();
			if (Spec->LampMaterial)
			{
				Lamp.Material = UMaterialInstanceDynamic::Create(Spec->LampMaterial, this);
				Lamp.Material->SetVectorParameterValue(TEXT("LensColor"), Def.Color);
				Lens->SetMaterial(0, Lamp.Material);
				Created.Add(Lamp.Material);
			}
			Lamp.Lens = Lens;
			Created.Add(Lens);
		}

		// Luz de verdad (un poco delante del vidrio para no iluminarse a sí misma).
		if (Def.LightKind != EVehicleLightKind::None)
		{
			ULocalLightComponent* Light = nullptr;
			if (Def.LightKind == EVehicleLightKind::Spot)
			{
				USpotLightComponent* SpotLight = NewObject<USpotLightComponent>(GetOwner());
				SpotLight->SetInnerConeAngle(Def.InnerCone);
				SpotLight->SetOuterConeAngle(Def.OuterCone);
				Light = SpotLight;
			}
			else
			{
				Light = NewObject<UPointLightComponent>(GetOwner());
			}
			Light->SetMobility(EComponentMobility::Movable);
			Light->SetIntensityUnits(ELightUnits::Candelas);
			Light->SetIntensity(0.f);
			Light->SetAttenuationRadius(Def.AttenuationRadius);
			Light->SetLightColor(Def.Color);
			Light->SetCastShadows(Def.bCastShadows);
			// Casi sin dispersión en la niebla/lluvia: con más, el haz formaba un velo blanco.
			Light->SetVolumetricScatteringIntensity(Def.LightKind == EVehicleLightKind::Spot ? 0.05f : 0.f);
			// Sin iluminar lo translúcido (vidrios, lluvia): Unreal lo ilumina con una grilla gruesa
			// y, con el faro a centímetros del parabrisas, el vidrio se "prendía" visto desde la cabina.
			Light->SetAffectTranslucentLighting(false);
			// Fuente con tamaño: bordes de sombra suaves (un faro no es un punto).
			if (UPointLightComponent* AsPoint = Cast<UPointLightComponent>(Light))
			{
				AsPoint->SetSourceRadius(FMath::Min(Def.Size.Y, Def.Size.Z) * 0.5f);
				AsPoint->SetSoftSourceRadius(FMath::Max(Def.Size.Y, Def.Size.Z));
			}
			if (Def.Profile)
			{
				Light->SetIESTexture(Def.Profile);
			}
			Light->SetupAttachment(Root);
			const FRotator Aim = Def.Rotation + FRotator(Def.AimPitch, 0.f, 0.f);
			Light->SetRelativeLocationAndRotation(Def.Location + Def.Rotation.RotateVector(FVector(Def.Size.X + 2.f, 0.f, 0.f)), Aim);
			Light->RegisterComponent();
			Lamp.Light = Light;
			Created.Add(Light);
		}
		Lamps.Add(Lamp);
	}
}

void UVehicleLightsComponent::BuildWipers()
{
	if (!Spec->WiperMesh)
	{
		return;
	}
	for (const FVehicleWiperDef& Def : Spec->Wipers)
	{
		USceneComponent* Root = GetBoneRoot(Def.Bone);
		if (!Root)
		{
			continue;
		}
		UStaticMeshComponent* Blade = NewObject<UStaticMeshComponent>(GetOwner());
		Blade->SetStaticMesh(Spec->WiperMesh);
		if (Spec->WiperMaterial)
		{
			Blade->SetMaterial(0, Spec->WiperMaterial);
		}
		Blade->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Blade->SetupAttachment(Root);
		// Escobilla: 1,5 cm de espesor, el largo y 2,5 cm de alto (la malla base mide 1 m).
		Blade->SetRelativeScale3D(FVector(0.015f, Def.Length / 100.f, 0.025f));
		Blade->RegisterComponent();
		Created.Add(Blade);
		WiperBlades.Add({&Def, Blade});
	}
	UpdateWipers(0.f);
}

void UVehicleLightsComponent::CycleHeadlights()
{
	Mode = static_cast<EHeadlightMode>((static_cast<uint8>(Mode) + 1) % 4);
}

void UVehicleLightsComponent::SetHeadlightMode(EHeadlightMode NewMode)
{
	Mode = NewMode;
}

void UVehicleLightsComponent::SetHighBeamHeld(bool bHeld)
{
	if (bHeld && !bHighHeld)
	{
		HighHeldSince = Now();
	}
	if (!bHeld && bHighHeld && Spec)
	{
		// Un toque corto: que el destello se vea aunque se haya soltado enseguida.
		FlashUntil = HighHeldSince + Spec->FlashSeconds;
	}
	bHighHeld = bHeld;
}

void UVehicleLightsComponent::ToggleIndicator(EIndicatorState Side)
{
	Indicator = (Indicator == Side) ? EIndicatorState::None : Side;
	bIndicatorArmed = false;
	if (Indicator != EIndicatorState::None && !bHazards)
	{
		BlinkStart = Now();  // el primer destello, ya
	}
}

void UVehicleLightsComponent::ToggleHazards()
{
	bHazards = !bHazards;
	if (bHazards)
	{
		BlinkStart = Now();
	}
}

void UVehicleLightsComponent::CycleWipers()
{
	WiperMode = static_cast<EWiperMode>((static_cast<uint8>(WiperMode) + 1) % 4);
	WiperWait = 0.f;  // al prender, arranca enseguida
}

void UVehicleLightsComponent::NotifySteeringAngle(float Degrees)
{
	// Como en un camión real: doblando más de SelfCancelAfter hacia el lado del guiño, y al
	// enderezar por debajo de SelfCancelBelow, el guiño se apaga solo.
	if (!Spec || Indicator == EIndicatorState::None)
	{
		return;
	}
	const float Toward = Indicator == EIndicatorState::Left ? -Degrees : Degrees;
	if (Toward > Spec->SelfCancelAfterDegrees)
	{
		bIndicatorArmed = true;
	}
	else if (bIndicatorArmed && FMath::Abs(Degrees) < Spec->SelfCancelBelowDegrees)
	{
		Indicator = EIndicatorState::None;
		bIndicatorArmed = false;
	}
}

void UVehicleLightsComponent::CopyStateFrom(const UVehicleLightsComponent& Source)
{
	Mode = Source.Mode;
	bHighHeld = Source.bHighHeld;
	FlashUntil = Source.FlashUntil;
	Indicator = Source.Indicator;
	bHazards = Source.bHazards;
	BlinkStart = Source.BlinkStart;  // mismos destellos, en sincronía
	bBraking = Source.bBraking;
	bReversing = Source.bReversing;
}

bool UVehicleLightsComponent::IsHighBeamOn() const
{
	return Mode == EHeadlightMode::High || bHighHeld || Now() < FlashUntil;
}

bool UVehicleLightsComponent::IsBlinkOn() const
{
	if (!Spec || (Indicator == EIndicatorState::None && !bHazards))
	{
		return false;
	}
	// Mitad del ciclo prendido, mitad apagado. Ejemplo: 1,45 Hz -> 0,34 s prendido.
	return FMath::Frac((Now() - BlinkStart) * Spec->IndicatorHz) < 0.5;
}

float UVehicleLightsComponent::GetLampLevel(EVehicleLampFunction Function) const
{
	if (!bPowered)
	{
		return 0.f;
	}
	const bool bPosition = Mode != EHeadlightMode::Off;
	switch (Function)
	{
	case EVehicleLampFunction::Position:
	case EVehicleLampFunction::SideMarker:
	case EVehicleLampFunction::Clearance:
		return bPosition ? 1.f : 0.f;
	case EVehicleLampFunction::LowBeam:
		return (Mode == EHeadlightMode::Low || Mode == EHeadlightMode::High) ? 1.f : 0.f;
	case EVehicleLampFunction::HighBeam:
		return IsHighBeamOn() ? 1.f : 0.f;
	case EVehicleLampFunction::TailBrake:
		// Freno siempre (aunque las luces estén apagadas); si no, tenue con las de posición.
		return bBraking ? 1.f : (bPosition ? 0.22f : 0.f);
	case EVehicleLampFunction::Reverse:
		return bReversing ? 1.f : 0.f;
	case EVehicleLampFunction::IndicatorLeft:
		return ((bHazards || Indicator == EIndicatorState::Left) && IsBlinkOn()) ? 1.f : 0.f;
	case EVehicleLampFunction::IndicatorRight:
		return ((bHazards || Indicator == EIndicatorState::Right) && IsBlinkOn()) ? 1.f : 0.f;
	default:
		return 0.f;
	}
}

float UVehicleLightsComponent::GetDaylight() const
{
	// Sol por encima de 14° = pleno día; por debajo de -6° = noche (como el reloj).
	const ADayNightCycle* Clock = ADayNightCycle::Get(this);
	return Clock ? FMath::Clamp((Clock->GetSunElevation() + 6.f) / 20.f, 0.f, 1.f) : 0.f;
}

void UVehicleLightsComponent::UpdateLamps()
{
	// Con sol, la luz de los faros casi no se nota y los vidrios brillan menos (ver Spec).
	const float Daylight = GetDaylight();
	const bool bDaylightChanged = FMath::Abs(Daylight - LastDaylight) > 0.01f;
	if (bDaylightChanged)
	{
		LastDaylight = Daylight;
	}
	const float LightScale = FMath::Lerp(1.f, Spec->DaylightLightFactor, LastDaylight);
	const float LensScale = FMath::Lerp(1.f, Spec->DaylightLensFactor, LastDaylight);
	for (FLampInstance& Lamp : Lamps)
	{
		const float Level = GetLampLevel(Lamp.Def->Function);
		if (FMath::IsNearlyEqual(Level, Lamp.Level) && !bDaylightChanged)
		{
			continue;
		}
		Lamp.Level = Level;
		if (Lamp.Material)
		{
			Lamp.Material->SetScalarParameterValue(TEXT("Emissive"), Lamp.Def->LensEmissive * Level * LensScale);
		}
		if (Lamp.Light)
		{
			Lamp.Light->SetIntensity(Lamp.Def->Intensity * Level * LightScale);
			Lamp.Light->SetVisibility(Level > 0.f);
		}
	}
}

void UVehicleLightsComponent::UpdateWipers(float DeltaTime)
{
	if (WiperBlades.Num() == 0 || !Spec)
	{
		return;
	}
	// 1. ¿Arranca un barrido? Lento y rápido, siempre; intermitente, uno cada N segundos. Al
	//    apagar, la escobilla termina el barrido y vuelve al reposo.
	if (!bWiperMoving && WiperMode != EWiperMode::Off)
	{
		WiperWait -= DeltaTime;
		if (WiperMode != EWiperMode::Intermittent || WiperWait <= 0.f)
		{
			bWiperMoving = true;
			WiperPhase = 0.f;
			WiperWait = Spec->WiperIntermittentSeconds;
		}
	}
	if (bWiperMoving)
	{
		const float Cycle = WiperMode == EWiperMode::Fast ? Spec->WiperFastCycleSeconds : Spec->WiperSlowCycleSeconds;
		const float Before = WiperPhase;
		WiperPhase += DeltaTime / FMath::Max(Cycle, 0.1f);
		// Pasó por arriba o volvió abajo: las gotas del parabrisas se borran.
		if ((Before < 0.5f && WiperPhase >= 0.5f) || WiperPhase >= 1.f)
		{
			if (Spec->WetParams)
			{
				UKismetMaterialLibrary::SetScalarParameterValue(this, Spec->WetParams, TEXT("WipeTime"), Now());
			}
		}
		if (WiperPhase >= 1.f)
		{
			WiperPhase = 0.f;
			bWiperMoving = false;
		}
	}

	// 2. Posición de cada escobilla: sube y baja con una curva suave (frena en los extremos).
	const float Sweep = 0.5f * (1.f - FMath::Cos(2.f * PI * WiperPhase));
	for (const FWiperInstance& Wiper : WiperBlades)
	{
		const FVehicleWiperDef& Def = *Wiper.Def;
		const float Angle = FMath::DegreesToRadians(Def.RestAngle + Def.SweepAngle * Sweep);
		const FVector Dir(0.f, FMath::Cos(Angle), FMath::Sin(Angle));  // en el plano del vidrio (mira a +X)
		const FRotator Rotation = FRotationMatrix::MakeFromXY(FVector::ForwardVector, Dir).Rotator();
		Wiper.Blade->SetRelativeLocationAndRotation(Def.Pivot + Dir * (Def.Length * 0.5f), Rotation);
	}
}

void UVehicleLightsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Spec)
	{
		return;
	}
	UpdateLamps();
	UpdateWipers(DeltaTime);
}

FText UVehicleLightsComponent::GetHeadlightText(EHeadlightMode InMode)
{
	switch (InMode)
	{
	case EHeadlightMode::Position: return NSLOCTEXT("VehicleLights", "Position", "Posición");
	case EHeadlightMode::Low: return NSLOCTEXT("VehicleLights", "Low", "Bajas");
	case EHeadlightMode::High: return NSLOCTEXT("VehicleLights", "High", "Altas");
	default: return NSLOCTEXT("VehicleLights", "Off", "Apagadas");
	}
}

FText UVehicleLightsComponent::GetWiperText(EWiperMode InMode)
{
	switch (InMode)
	{
	case EWiperMode::Intermittent: return NSLOCTEXT("VehicleLights", "WiperInt", "Intermitente");
	case EWiperMode::Slow: return NSLOCTEXT("VehicleLights", "WiperSlow", "Lento");
	case EWiperMode::Fast: return NSLOCTEXT("VehicleLights", "WiperFast", "Rápido");
	default: return NSLOCTEXT("VehicleLights", "WiperOff", "Apagado");
	}
}
