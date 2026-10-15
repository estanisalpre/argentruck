// DriverNeedsComponent.cpp
// Cómo suben las necesidades y cómo se calculan los parpadeos y microsueños.

#include "Gameplay/Needs/DriverNeedsComponent.h"
#include "ArgenTruck.h"
#include "GameFramework/Actor.h"
#include "Gameplay/Needs/DriverNeedsSpec.h"
#include "Vehicles/TruckVehicle.h"
#include "World/DayNightCycle.h"

UDriverNeedsComponent::UDriverNeedsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// Sigue andando con el personaje escondido en la cabina.
	PrimaryComponentTick.bTickEvenWhenPaused = false;
}

void UDriverNeedsComponent::BeginPlay()
{
	Super::BeginPlay();
	if (Fatigue < 0.f && Spec)
	{
		SetNeeds(Spec->StartingFatigue, Spec->StartingHunger, Spec->StartingThirst);
	}
	NextEffectIn = Spec ? FMath::FRandRange(Spec->BlinkIntervalSeconds.X, Spec->BlinkIntervalSeconds.Y) : 30.f;
}

float UDriverNeedsComponent::GetWarningLevel() const
{
	return Spec ? Spec->WarningLevel : 75.f;
}

bool UDriverNeedsComponent::IsDriving() const
{
	// Al volante, el personaje va pegado al asiento del camión.
	const ATruckVehicle* Truck = Cast<ATruckVehicle>(GetOwner()->GetAttachParentActor());
	return Truck && Truck->GetVelocity().Size() * 0.036f > 5.f;
}

void UDriverNeedsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Spec || Fatigue < 0.f || bAsleep)
	{
		return;  // durmiendo, la noche se aplica de una vez al despertar (ApplySleep)
	}

	// Horas de juego de este cuadro. Ejemplo: 1/60 s real x 10 = 1/6 s de juego.
	const float Hours = DeltaTime * GetTimeScale() / 3600.f;
	float FatigueRate = Spec->FatiguePerHour;
	if (IsDriving())
	{
		FatigueRate *= Spec->DrivingFatigueMultiplier;
	}
	if (Hunger >= 100.f || Thirst >= 100.f)
	{
		FatigueRate *= Spec->StarvingFatigueMultiplier;  // sin comer o sin tomar, cansa más
	}
	ChangeNeeds(FatigueRate * Hours, Spec->HungerPerHour * Hours, Spec->ThirstPerHour * Hours);
	UpdateEffects(DeltaTime);
}

void UDriverNeedsComponent::UpdateEffects(float DeltaTime)
{
	// Efecto en curso: los ojos se cierran y se abren (curva seno: suave al entrar y salir).
	// El microsueño queda en negro la mayor parte del tiempo.
	if (EffectKind != EEffect::None)
	{
		EffectElapsed += DeltaTime;
		const float T = FMath::Clamp(EffectElapsed / FMath::Max(EffectDuration, 0.01f), 0.f, 1.f);
		const float Curve = FMath::Sin(PI * T);
		EyesClosed = EffectKind == EEffect::Microsleep ? FMath::Clamp(Curve * 3.f, 0.f, 1.f) : Curve * 0.85f;
		if (EffectElapsed >= EffectDuration)
		{
			EffectKind = EEffect::None;
			EyesClosed = 0.f;
		}
		return;
	}

	// Sin efecto: cuenta hasta el próximo, si el cansancio da para eso.
	if (Fatigue < Spec->BlinkFromFatigue)
	{
		return;
	}
	NextEffectIn -= DeltaTime;
	if (NextEffectIn > 0.f)
	{
		return;
	}
	const bool bMicrosleep = Fatigue >= Spec->MicrosleepFromFatigue;
	EffectKind = bMicrosleep ? EEffect::Microsleep : EEffect::Blink;
	EffectElapsed = 0.f;
	EffectDuration = bMicrosleep ? FMath::FRandRange(Spec->MicrosleepSeconds.X, Spec->MicrosleepSeconds.Y) : Spec->BlinkSeconds;
	const FVector2D Interval = bMicrosleep ? Spec->MicrosleepIntervalSeconds : Spec->BlinkIntervalSeconds;
	NextEffectIn = FMath::FRandRange(Interval.X, Interval.Y);
	if (bMicrosleep)
	{
		UE_LOG(LogArgenTruck, Log, TEXT("Microsueño de %.1f s (cansancio %.0f %%)"), EffectDuration, Fatigue);
	}
}

void UDriverNeedsComponent::ChangeNeeds(float FatigueDelta, float HungerDelta, float ThirstDelta)
{
	Fatigue = FMath::Clamp(Fatigue + FatigueDelta, 0.f, 100.f);
	Hunger = FMath::Clamp(Hunger + HungerDelta, 0.f, 100.f);
	Thirst = FMath::Clamp(Thirst + ThirstDelta, 0.f, 100.f);
}

void UDriverNeedsComponent::SetNeeds(float NewFatigue, float NewHunger, float NewThirst)
{
	Fatigue = FMath::Clamp(NewFatigue, 0.f, 100.f);
	Hunger = FMath::Clamp(NewHunger, 0.f, 100.f);
	Thirst = FMath::Clamp(NewThirst, 0.f, 100.f);
}

bool UDriverNeedsComponent::IsTiredEnoughToSleep() const
{
	return Spec && Fatigue >= Spec->SleepMinFatigue;
}

void UDriverNeedsComponent::SetAsleep(bool bNewAsleep)
{
	bAsleep = bNewAsleep;
	EffectKind = EEffect::None;
	EyesClosed = 0.f;
}

void UDriverNeedsComponent::ApplySleep(bool bHotel)
{
	if (!Spec)
	{
		return;
	}
	if (bHotel)
	{
		SetNeeds(0.f, 0.f, 0.f);  // cama de verdad + desayuno
	}
	else
	{
		ChangeNeeds(-Spec->BunkFatigueRecovery, Spec->SleepHungerPerHour * Spec->SleepHours, Spec->SleepThirstPerHour * Spec->SleepHours);
	}
	ConsumedSinceRest.Reset();
	NextEffectIn = FMath::FRandRange(Spec->BlinkIntervalSeconds.X, Spec->BlinkIntervalSeconds.Y);
	UE_LOG(LogArgenTruck, Log, TEXT("Durmió %s: cansancio %.0f, hambre %.0f, sed %.0f"), bHotel ? TEXT("en el hotel") : TEXT("en la cucheta"),
		Fatigue, Hunger, Thirst);
}

float UDriverNeedsComponent::GetSleepHours() const
{
	return Spec ? Spec->SleepHours : 8.f;
}

float UDriverNeedsComponent::GetSleepRealSeconds() const
{
	// Ejemplo: 8 h de juego con escala 10 -> 2880 s reales (48 minutos).
	return Spec ? Spec->SleepHours * 3600.f / GetTimeScale() : 0.f;
}

float UDriverNeedsComponent::GetSleepScreenSeconds() const
{
	return Spec ? Spec->SleepScreenSeconds : 4.f;
}

float UDriverNeedsComponent::GetTimeScale() const
{
	if (const ADayNightCycle* Clock = ADayNightCycle::Get(this))
	{
		return Clock->GetTimeScale();
	}
	return Spec ? Spec->GameSecondsPerRealSecond : 10.f;
}

