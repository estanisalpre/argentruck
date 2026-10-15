// DayNightCycle.cpp
// Hora del juego y posición del sol y la luna.

#include "World/DayNightCycle.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"

ADayNightCycle::ADayNightCycle()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	Moon = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Moon"));
	Moon->SetupAttachment(Root);
	Moon->SetMobility(EComponentMobility::Movable);
	Moon->SetAtmosphereSunLight(true);
	Moon->SetAtmosphereSunLightIndex(1);  // segunda luz del cielo (la primera es el sol)
	Moon->SetCastShadows(true);
	Moon->SetIntensity(0.f);

	Exposure = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Exposure"));
	Exposure->SetupAttachment(Root);
	Exposure->bUnbound = true;  // vale para todo el mapa
}

ADayNightCycle* ADayNightCycle::Get(const UObject* WorldContextObject)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<ADayNightCycle> It(World); It; ++It)
	{
		return *It;
	}
	return nullptr;
}

void ADayNightCycle::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// En el editor se ve la hora de inicio (para ajustar a ojo sin dar Play).
	Hour = StartHour;
	UpdateLighting();
}

void ADayNightCycle::BeginPlay()
{
	Super::BeginPlay();
	Hour = StartHour;  // partida nueva; si hay partida guardada, la carga lo pisa con SetTime
	Day = 1;
	UpdateLighting();
}

void ADayNightCycle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AdvanceHours(DeltaSeconds * TimeScale / 3600.f);
}

void ADayNightCycle::SetTime(int32 NewDay, float NewHour)
{
	Day = FMath::Max(NewDay, 1);
	Hour = FMath::Fmod(FMath::Max(NewHour, 0.f), 24.f);
	UpdateLighting();
}

void ADayNightCycle::AdvanceHours(float Hours)
{
	Hour += Hours;
	while (Hour >= 24.f)
	{
		Hour -= 24.f;
		++Day;
	}
	UpdateLighting();
}

EDayPhase ADayNightCycle::GetPhase() const
{
	if (FMath::Abs(Hour - SunriseHour) <= 1.f)
	{
		return EDayPhase::Dawn;
	}
	if (FMath::Abs(Hour - SunsetHour) <= 1.f)
	{
		return EDayPhase::Dusk;
	}
	return (Hour > SunriseHour && Hour < SunsetHour) ? EDayPhase::Day : EDayPhase::Night;
}

FText ADayNightCycle::GetClockText() const
{
	const int32 Minutes = FMath::FloorToInt(Hour * 60.f);
	return FText::FromString(FString::Printf(TEXT("%02d:%02d"), (Minutes / 60) % 24, Minutes % 60));
}

FText ADayNightCycle::GetPhaseText(EDayPhase Phase)
{
	switch (Phase)
	{
	case EDayPhase::Dawn: return NSLOCTEXT("DayNight", "Dawn", "Amanecer");
	case EDayPhase::Day: return NSLOCTEXT("DayNight", "Day", "Día");
	case EDayPhase::Dusk: return NSLOCTEXT("DayNight", "Dusk", "Atardecer");
	default: return NSLOCTEXT("DayNight", "Night", "Noche");
	}
}

void ADayNightCycle::UpdateLighting()
{
	// 1. Dónde está el sol. De día recorre de este (azimut 90°) a oeste (270°) pasando por el
	//    NORTE (0°) a mediodía, subiendo hasta NoonElevation. De noche sigue por el sur, bajo el
	//    horizonte. Azimut: 0 = norte (+Y), 90 = este (+X).
	// Ejemplo: 13:00 con sol de 6:30 a 19:30 -> mitad del día -> 65° de altura, al norte.
	const float DayLength = FMath::Max(SunsetHour - SunriseHour, 1.f);
	float Elevation;
	float Azimuth;
	if (Hour >= SunriseHour && Hour <= SunsetHour)
	{
		const float F = (Hour - SunriseHour) / DayLength;
		Elevation = NoonElevation * FMath::Sin(PI * F);
		Azimuth = 90.f - 180.f * F;
	}
	else
	{
		const float G = FMath::Fmod(Hour - SunsetHour + 24.f, 24.f) / (24.f - DayLength);
		Elevation = -MidnightDepth * FMath::Sin(PI * G);
		Azimuth = 270.f - 180.f * G;
	}
	const float ElevRad = FMath::DegreesToRadians(Elevation);
	const float AzRad = FMath::DegreesToRadians(Azimuth);
	// Vector hacia el sol (X = este, Y = norte, Z = arriba); la luz apunta al revés.
	const FVector ToSun(FMath::Cos(ElevRad) * FMath::Sin(AzRad), FMath::Cos(ElevRad) * FMath::Cos(AzRad), FMath::Sin(ElevRad));
	const FRotator SunRotation = (-ToSun).Rotation();

	// 2. Cuánto alumbra: el sol mantiene su intensidad hasta bien escondido (el cielo toma de él
	//    el naranja del amanecer y del atardecer; la atmósfera ya oscurece sola la luz que viene
	//    de abajo del horizonte) y se apaga entre -1° y -8°. La luna se prende a medida que el sol
	//    se esconde (de +2° a -6°), así el crepúsculo no queda más oscuro que la noche.
	const float SunFactor = FMath::Clamp((Elevation + 8.f) / 7.f, 0.f, 1.f);
	const float MoonFactor = FMath::Clamp((2.f - Elevation) / 8.f, 0.f, 1.f);

	if (Sun)
	{
		Sun->SetActorRotation(SunRotation);
		if (UDirectionalLightComponent* SunLight = Cast<UDirectionalLightComponent>(Sun->GetLightComponent()))
		{
			SunLight->SetIntensity(SunIntensity * SunFactor);
		}
	}
	Moon->SetWorldRotation((ToSun).Rotation());  // del lado opuesto al sol
	Moon->SetIntensity(MoonIntensity * MoonFactor);
	Moon->SetLightColor(MoonColor);

	// 3. Niebla: de noche casi no brilla.
	if (Fog)
	{
		const float FogFactor = FMath::Lerp(NightFogFactor, 1.f, FMath::Clamp((Elevation + 6.f) / 12.f, 0.f, 1.f));
		Fog->GetComponent()->SetFogInscatteringColor(DayFogColor * FogFactor);
	}

	// 4. Exposición: la cámara se adapta, pero sin pasar de estos límites.
	Exposure->Settings.bOverride_AutoExposureMinBrightness = true;
	Exposure->Settings.AutoExposureMinBrightness = MinExposureEV100;
	Exposure->Settings.bOverride_AutoExposureMaxBrightness = true;
	Exposure->Settings.AutoExposureMaxBrightness = MaxExposureEV100;
}

// --- Comandos de consola (para probar, con el juego andando) ----------------------------------
// Se escriben en la consola del juego (tecla a la izquierda del 1) o en el campo "Cmd" del
// Output Log del editor.

namespace
{
	/** El reloj del juego que está corriendo (Play en el editor o juego), aunque el comando
	 *  venga del editor. */
	ADayNightCycle* FindRunningClock(UWorld* World)
	{
		if (World && World->IsGameWorld())
		{
			return ADayNightCycle::Get(World);
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (Context.World() && Context.World()->IsGameWorld())
			{
				return ADayNightCycle::Get(Context.World());
			}
		}
		return nullptr;
	}

	/** "19:30" o "19.5" -> 19,5. Devuelve false si no se entiende. */
	bool ParseHour(const FString& Text, float& OutHour)
	{
		FString H, M;
		if (Text.Split(TEXT(":"), &H, &M))
		{
			OutHour = FCString::Atof(*H) + FCString::Atof(*M) / 60.f;
			return true;
		}
		if (Text.IsNumeric())
		{
			OutHour = FCString::Atof(*Text);
			return true;
		}
		return false;
	}

	/** ArgenTruck.Hora 19:30 -> el reloj salta a esa hora (mismo día). */
	FAutoConsoleCommandWithWorldAndArgs GSetHourCommand(
		TEXT("ArgenTruck.Hora"),
		TEXT("Pone el reloj del día en una hora. Ejemplo: ArgenTruck.Hora 19:30 (o 19.5)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			ADayNightCycle* Clock = FindRunningClock(World);
			float NewHour = 0.f;
			if (!Clock || Args.Num() < 1 || !ParseHour(Args[0], NewHour))
			{
				UE_LOG(LogTemp, Warning, TEXT("Uso (con el juego andando): ArgenTruck.Hora 19:30"));
				return;
			}
			Clock->SetTime(Clock->GetDay(), NewHour);
			UE_LOG(LogTemp, Log, TEXT("Reloj: día %d, %s"), Clock->GetDay(), *Clock->GetClockText().ToString());
		}));

	/** ArgenTruck.Escala 300 -> el tiempo corre 300 veces más rápido que el real (10 = normal). */
	FAutoConsoleCommandWithWorldAndArgs GSetScaleCommand(
		TEXT("ArgenTruck.Escala"),
		TEXT("Velocidad del reloj: segundos de juego por segundo real (10 = normal). Ejemplo: ArgenTruck.Escala 300"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			ADayNightCycle* Clock = FindRunningClock(World);
			if (!Clock || Args.Num() < 1 || !Args[0].IsNumeric())
			{
				UE_LOG(LogTemp, Warning, TEXT("Uso (con el juego andando): ArgenTruck.Escala 300"));
				return;
			}
			Clock->SetTimeScale(FCString::Atof(*Args[0]));
		}));
}

