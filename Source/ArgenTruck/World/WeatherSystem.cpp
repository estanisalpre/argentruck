// WeatherSystem.cpp
// Sorteo del tiempo por mes, transiciones y temperatura.

#include "World/WeatherSystem.h"
#include "ArgenTruck.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Core/ArgenTruckPlayerController.h"
#include "World/WeatherSoundComponent.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Camera/CameraComponent.h"
#include "Vehicles/TruckVehicle.h"
#include "Engine/DataTable.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "World/DayNightCycle.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"

namespace
{
	/** Mezcla dos estados. Ejemplo: a mitad de camino de soleado a tapado, la mitad de las nubes. */
	FWeatherLook LerpLook(const FWeatherLook& A, const FWeatherLook& B, float T)
	{
		FWeatherLook R = B;
		R.CloudCoverage = FMath::Lerp(A.CloudCoverage, B.CloudCoverage, T);
		R.CloudDensity = FMath::Lerp(A.CloudDensity, B.CloudDensity, T);
		R.StormClouds = FMath::Lerp(A.StormClouds, B.StormClouds, T);
		R.SunLight = FMath::Lerp(A.SunLight, B.SunLight, T);
		R.FogDensityFactor = FMath::Lerp(A.FogDensityFactor, B.FogDensityFactor, T);
		R.Greyness = FMath::Lerp(A.Greyness, B.Greyness, T);
		R.ExposureBias = FMath::Lerp(A.ExposureBias, B.ExposureBias, T);
		R.MaxTempOffset = FMath::Lerp(A.MaxTempOffset, B.MaxTempOffset, T);
		R.MinTempOffset = FMath::Lerp(A.MinTempOffset, B.MinTempOffset, T);
		R.RainIntensity = FMath::Lerp(A.RainIntensity, B.RainIntensity, T);
		R.WindKmh = FMath::Lerp(A.WindKmh, B.WindKmh, T);
		R.GustFactor = FMath::Lerp(A.GustFactor, B.GustFactor, T);
		R.LightningPerMinute = FMath::Lerp(A.LightningPerMinute, B.LightningPerMinute, T);
		return R;
	}
}

AWeatherSystem::AWeatherSystem()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	// Post-proceso propio (en todo el mapa) para quitar color con cielo gris.
	Greyscale = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Greyscale"));
	Greyscale->SetupAttachment(RootComponent);
	Greyscale->bUnbound = true;

	auto MakeCurtain = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Curtain = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Curtain->SetupAttachment(RootComponent);
		Curtain->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Curtain->SetCastShadow(false);
		Curtain->SetUsingAbsoluteLocation(true);
		Curtain->SetUsingAbsoluteRotation(true);
		Curtain->SetVisibility(false);
		return Curtain;
	};
	RainCurtain = MakeCurtain(TEXT("RainCurtain"));
	RainCurtainMid = MakeCurtain(TEXT("RainCurtainMid"));
	RainCurtainFar = MakeCurtain(TEXT("RainCurtainFar"));

	LightningLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("LightningLight"));
	LightningLight->SetupAttachment(RootComponent);
	LightningLight->SetMobility(EComponentMobility::Movable);
	LightningLight->SetIntensity(0.f);
	LightningLight->SetLightColor(FLinearColor(0.75f, 0.82f, 1.f));
	LightningLight->SetCastShadows(false);  // un destello: las sombras no valen el costo
	LightningLight->SetAtmosphereSunLight(false);

	Sound = CreateDefaultSubobject<UWeatherSoundComponent>(TEXT("Sound"));
	Sound->SetupAttachment(RootComponent);
}

AWeatherSystem* AWeatherSystem::Get(const UObject* WorldContextObject)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (World)
	{
		for (TActorIterator<AWeatherSystem> It(World); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}

void AWeatherSystem::BeginPlay()
{
	Super::BeginPlay();

	// Material propio de las nubes, para poder cambiar cobertura y tormenta en vivo.
	if (Clouds)
	{
		UVolumetricCloudComponent* CloudComponent = Clouds->FindComponentByClass<UVolumetricCloudComponent>();
		if (CloudComponent && CloudComponent->GetMaterial())
		{
			CloudMaterial = UMaterialInstanceDynamic::Create(CloudComponent->GetMaterial(), this);
			CloudComponent->SetMaterial(CloudMaterial);
		}
	}
	if (Fog)
	{
		BaseFogDensity = Fog->GetComponent()->FogDensity;
	}
	// Un material propio por telón: cuanto más lejos, más tenue. Su altura (m) mantiene la
	// velocidad real de las gotas en cualquier tamaño de cilindro.
	const TPair<UStaticMeshComponent*, float> CurtainLayers[] = {{RainCurtain, 1.f}, {RainCurtainMid, 0.7f}, {RainCurtainFar, 0.45f}};
	for (const TPair<UStaticMeshComponent*, float>& Layer : CurtainLayers)
	{
		if (Layer.Key->GetMaterial(0))
		{
			UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Layer.Key->GetMaterial(0), this);
			Mid->SetScalarParameterValue(TEXT("LayerOpacity"), Layer.Value);
			Mid->SetScalarParameterValue(TEXT("CurtainHeight"), Layer.Key->GetRelativeScale3D().Z);  // el cilindro mide 1 m
			Layer.Key->SetMaterial(0, Mid);
			RainMaterials.Add(Mid);
		}
	}
	// Gotas en la pantalla: post-proceso que se suma al del clima.
	if (ScreenDropsMaterial)
	{
		ScreenDrops = UMaterialInstanceDynamic::Create(ScreenDropsMaterial, this);
		Greyscale->Settings.WeightedBlendables.Array.Add(FWeightedBlendable(0.f, ScreenDrops));
	}
	Sound->Start();

	// Partida nueva: un estado sorteado para el mes (si hay partida guardada, se pisa al cargar).
	const ADayNightCycle* Clock = ADayNightCycle::Get(this);
	SetWeather(PickInitial(Clock ? Clock->GetMonth() : 1), true);
}

const FClimateMonth* AWeatherSystem::GetMonth(int32 Month) const
{
	return Climate ? Climate->FindRow<FClimateMonth>(*FString::Printf(TEXT("%02d"), Month), TEXT("Weather")) : nullptr;
}

FWeatherLook AWeatherSystem::GetLook(EWeatherKind Kind) const
{
	const FWeatherLook* Look = Spec ? Spec->Looks.Find(Kind) : nullptr;
	return Look ? *Look : FWeatherLook();
}

TMap<EWeatherKind, float> AWeatherSystem::GetMonthProbabilities(int32 Month) const
{
	// Del SMN: fracción de días con lluvia (días con >= 1 mm / días del mes) y nubosidad (octas).
	// Ejemplo, enero en la Pampa (7,5 días de lluvia, 3,2 octas): ~58 % soleado, ~25 % nublado,
	// ~9 % tapado, ~5 % lluvia, ~3 % tormenta. Junio: más nublado y tapado, casi sin tormentas.
	TMap<EWeatherKind, float> P;
	const FClimateMonth* Data = GetMonth(Month);
	const float WetDays = Data ? Data->RainDays / 30.4f : 0.2f;
	const float StormShare = Data ? Data->StormShare : 0.3f;
	const float Oktas = Data ? Data->CloudOktas : 4.f;
	const float WetFraction = Spec ? Spec->RainyDayWetFraction : 0.35f;

	P.Add(EWeatherKind::Storm, WetDays * StormShare * WetFraction);
	P.Add(EWeatherKind::Rain, WetDays * (1.f - StormShare) * WetFraction);
	P.Add(EWeatherKind::Overcast, WetDays * WetFraction + FMath::Max(0.f, Oktas - 3.f) * 0.05f);
	const float Rest = FMath::Max(0.f, 1.f - P[EWeatherKind::Storm] - P[EWeatherKind::Rain] - P[EWeatherKind::Overcast]);
	const float CloudyShare = FMath::Clamp((Oktas - 2.f) / 4.f, 0.15f, 0.7f);
	P.Add(EWeatherKind::Cloudy, Rest * CloudyShare);
	P.Add(EWeatherKind::Sunny, Rest * (1.f - CloudyShare));
	return P;
}

EWeatherKind AWeatherSystem::PickInitial(int32 Month) const
{
	const TMap<EWeatherKind, float> P = GetMonthProbabilities(Month);
	float Roll = FMath::FRand();
	for (const TPair<EWeatherKind, float>& Pair : P)
	{
		Roll -= Pair.Value;
		if (Roll <= 0.f)
		{
			return Pair.Key;
		}
	}
	return EWeatherKind::Sunny;
}

void AWeatherSystem::GetLadder(int32 Month, float OutUp[5], float OutDown[5]) const
{
	// Escalones en orden: 0 soleado, 1 nublado, 2 tapado, 3 lluvia, 4 tormenta.
	// La fracción del TIEMPO en cada estado tiene que ser la del mes (P). Como cada estado dura
	// distinto (soleado ~7 h, tormenta ~1 h), las VISITAS a cada uno son P / duración media.
	// Entre dos escalones vecinos, lo que sube tiene que ser igual a lo que baja (si no, el clima
	// se iría "corriendo" para un lado): se usa la mitad de la menor de las dos visitas.
	// Ejemplo, enero: soleado sube 0,27; nublado sube 0,27 y baja 0,5; tormenta baja 0,25.
	const TMap<EWeatherKind, float> P = GetMonthProbabilities(Month);
	const EWeatherKind Order[5] = {EWeatherKind::Sunny, EWeatherKind::Cloudy, EWeatherKind::Overcast, EWeatherKind::Rain, EWeatherKind::Storm};
	float Visits[5];
	float Total = 0.f;
	for (int32 Index = 0; Index < 5; ++Index)
	{
		const FVector2D Duration = GetLook(Order[Index]).DurationHours;
		Visits[Index] = FMath::Max(P.FindRef(Order[Index]), 1e-4f) / FMath::Max(0.5f * (Duration.X + Duration.Y), 0.1f);
		Total += Visits[Index];
		OutUp[Index] = 0.f;
		OutDown[Index] = 0.f;
	}
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const float Flow = 0.5f * FMath::Min(Visits[Index], Visits[Index + 1]);
		OutUp[Index] = Flow / Visits[Index];
		OutDown[Index + 1] = Flow / Visits[Index + 1];
	}
}

EWeatherKind AWeatherSystem::PickNext(int32 Month) const
{
	float Up[5], Down[5];
	GetLadder(Month, Up, Down);
	const int32 Step = static_cast<int32>(TargetKind);
	const float Roll = FMath::FRand();
	if (Roll < Up[Step])
	{
		return static_cast<EWeatherKind>(FMath::Min(Step + 1, 4));
	}
	if (Roll < Up[Step] + Down[Step])
	{
		return static_cast<EWeatherKind>(FMath::Max(Step - 1, 0));
	}
	return TargetKind;  // se queda (con una duración nueva)
}

void AWeatherSystem::SetWeather(EWeatherKind Kind, bool bImmediate)
{
	From = bImmediate ? GetLook(Kind) : Current;
	TargetKind = Kind;
	TransitionAlpha = bImmediate ? 1.f : 0.f;
	Current = bImmediate ? GetLook(Kind) : Current;
	const FVector2D Duration = GetLook(Kind).DurationHours;
	HoursToNextChange = FMath::FRandRange(Duration.X, Duration.Y);
	ApplyLook();
	UE_LOG(LogArgenTruck, Log, TEXT("Clima: %s (%.1f h)"), *GetWeatherText(Kind).ToString(), HoursToNextChange);
}

void AWeatherSystem::RestoreState(EWeatherKind Kind, float Anomaly)
{
	DailyAnomaly = Anomaly;
	if (const ADayNightCycle* Clock = ADayNightCycle::Get(this))
	{
		AnomalyDay = Clock->GetDay();
	}
	SetWeather(Kind, true);
}

void AWeatherSystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const ADayNightCycle* Clock = ADayNightCycle::Get(this);
	if (!Clock)
	{
		return;
	}
	const float Hours = DeltaSeconds * Clock->GetTimeScale() / 3600.f;

	// Cambio de tiempo cuando se cumple su duración.
	HoursToNextChange -= Hours;
	if (HoursToNextChange <= 0.f)
	{
		SetWeather(PickNext(Clock->GetMonth()), false);
		// El viento cambia de dirección con el tiempo; las tormentas en la Pampa suelen
		// entrar desde el sudoeste (pampero).
		WindFromDeg = TargetKind == EWeatherKind::Storm ? FMath::FRandRange(200.f, 250.f) : FMath::FRandRange(0.f, 360.f);
	}

	// Transición de a poco. Ejemplo: 40 minutos de juego de nublado a tapado.
	if (TransitionAlpha < 1.f)
	{
		const float TransitionHours = (Spec ? Spec->TransitionMinutes : 40.f) / 60.f;
		TransitionAlpha = FMath::Min(1.f, TransitionAlpha + Hours / FMath::Max(TransitionHours, 0.01f));
		Current = LerpLook(From, GetLook(TargetKind), FMath::SmoothStep(0.f, 1.f, TransitionAlpha));
		ApplyLook();
	}
	UpdateTemperature(*Clock);
	UpdateWindAndRain(DeltaSeconds);
	UpdateLightning(DeltaSeconds);
}

FVector AWeatherSystem::GetWindVelocity() const
{
	// "Viene del sudoeste" = sopla hacia el noreste. Azimut: 0 = norte (+Y), 90 = este (+X).
	const float ToRad = FMath::DegreesToRadians(WindFromDeg + 180.f);
	return FVector(FMath::Sin(ToRad), FMath::Cos(ToRad), 0.f) * (WindKmh / 0.036f);
}

void AWeatherSystem::UpdateWindAndRain(float DeltaSeconds)
{
	// 1. Viento con ráfagas: el medio del estado más un ruido suave que sube y baja.
	// Ejemplo: tormenta 45 km/h con ráfagas de hasta +80 % -> picos de ~80 km/h.
	WindTime += DeltaSeconds;
	const float Gust = FMath::Clamp(FMath::PerlinNoise1D(WindTime * 0.35f) * 2.f, 0.f, 1.f);
	WindKmh = Current.WindKmh * (1.f + Current.GustFactor * Gust);
	WindFromDeg += FMath::PerlinNoise1D(WindTime * 0.05f + 100.f) * 2.f * DeltaSeconds;

	// 2. ¿Dónde está la cámara y si se está en la cabina (la lluvia se oye apagada, la cámara
	//    no se moja pero los vidrios sí)?
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APlayerCameraManager* Camera = PC ? PC->PlayerCameraManager.Get() : nullptr;
	const AArgenTruckPlayerController* TruckPC = Cast<AArgenTruckPlayerController>(PC);
	const ATruckVehicle* Truck = TruckPC ? TruckPC->GetCurrentVehicle() : nullptr;
	const bool bInCab = Truck != nullptr;
	const bool bViewInside = Truck && Truck->GetCabinCamera() && Truck->GetCabinCamera()->IsActive();

	// 3. Telones de lluvia alrededor de la cámara: cantidad, inclinación por el viento y brillo
	//    (de noche casi no se ve; con un relámpago, sí).
	const float RainAmount = Current.RainIntensity;
	const bool bShowRain = RainAmount > 0.01f && Camera;
	for (UStaticMeshComponent* Curtain : {RainCurtain.Get(), RainCurtainMid.Get(), RainCurtainFar.Get()})
	{
		Curtain->SetVisibility(bShowRain);
		if (bShowRain)
		{
			Curtain->SetWorldLocation(Camera->GetCameraLocation());
		}
	}
	if (bShowRain)
	{
		const ADayNightCycle* Clock = ADayNightCycle::Get(this);
		const float Daylight = Clock ? FMath::Clamp((Clock->GetSunElevation() + 6.f) / 20.f, 0.f, 1.f) : 1.f;
		// Las gotas compensan el oscurecimiento del clima (si no, en la tormenta casi no se ven).
		const float ExposureCompensation = FMath::Pow(2.f, -Current.ExposureBias);
		const float Brightness = (0.08f + 0.6f * Daylight) * ExposureCompensation + LightningLux / FMath::Max(LightningMaxLux, 1.f);
		for (UMaterialInstanceDynamic* Mid : RainMaterials)
		{
			Mid->SetScalarParameterValue(TEXT("RainAmount"), RainAmount);
			Mid->SetScalarParameterValue(TEXT("Slant"), FMath::Clamp(WindKmh / 120.f, 0.f, 0.6f));
			Mid->SetScalarParameterValue(TEXT("Brightness"), Brightness);
		}
	}

	// Lluvia para los materiales (vidrios del camión).
	if (WeatherParams)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, WeatherParams, TEXT("Rain"), RainAmount);
	}

	UpdateScreenDrops(DeltaSeconds, Camera, bViewInside);

	// 4. Sonido de la lluvia.
	Sound->SetRain(RainAmount, bInCab);
}

namespace
{
	/** Gotas en la pantalla: 1 = sí (normal), 0 = apagadas. Consola: ArgenTruck.GotasPantalla 0 */
	TAutoConsoleVariable<int32> CVarScreenDrops(TEXT("ArgenTruck.GotasPantalla"), 1,
		TEXT("Gotas de lluvia en la pantalla cuando se mira desde afuera (1 = sí, 0 = no)"));
}

void AWeatherSystem::UpdateScreenDrops(float DeltaSeconds, const APlayerCameraManager* Camera, bool bViewInside)
{
	if (!ScreenDrops || !Camera)
	{
		return;
	}
	// ¿Hay techo arriba? (estación de servicio, galpón...): ahí no caen gotas nuevas.
	ShelterCheckIn -= DeltaSeconds;
	if (ShelterCheckIn <= 0.f)
	{
		ShelterCheckIn = 0.25f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(RainShelter), false, Camera->GetViewTarget());
		const FVector CameraLocation = Camera->GetCameraLocation();
		bSheltered = GetWorld()->LineTraceSingleByChannel(Hit, CameraLocation, CameraLocation + FVector(0.f, 0.f, 3000.f), ECC_Visibility, Params);
	}
	// La pantalla se moja rápido bajo la lluvia y se seca más despacio (en la cabina no se moja:
	// ahí se mojan los vidrios). Ejemplo: tormenta -> llega a 1 en ~2 s; bajo techo, 0 en ~8 s.
	const float Target = (!bViewInside && !bSheltered) ? Current.RainIntensity : 0.f;
	const float Rate = Target > ScreenWetness ? 0.5f : 0.12f;
	ScreenWetness = FMath::FInterpConstantTo(ScreenWetness, Target, DeltaSeconds, Rate);
	ScreenDrops->SetScalarParameterValue(TEXT("Wetness"), ScreenWetness);
	if (Greyscale->Settings.WeightedBlendables.Array.Num() > 0)
	{
		const bool bEnabled = CVarScreenDrops.GetValueOnGameThread() != 0;
		Greyscale->Settings.WeightedBlendables.Array[0].Weight = (bEnabled && ScreenWetness > 0.001f) ? 1.f : 0.f;
	}
}

void AWeatherSystem::UpdateLightning(float DeltaSeconds)
{
	// Próximo relámpago: al azar, en promedio LightningPerMinute por minuto.
	if (Current.LightningPerMinute > 0.01f)
	{
		NextLightningIn -= DeltaSeconds;
		if (NextLightningIn <= 0.f)
		{
			const FVector2D Range = GetLook(TargetKind).LightningDistanceKm;
			StartLightning(FMath::FRandRange(Range.X, Range.Y));
			// Tiempo entre relámpagos con distribución exponencial (al azar, sin ritmo fijo).
			NextLightningIn = -FMath::Loge(FMath::Max(FMath::FRand(), 0.01f)) * 60.f / Current.LightningPerMinute;
		}
	}

	// Destello en curso: cada pulso sube rápido y se apaga de a poco (curva exponencial).
	LightningLux = 0.f;
	if (Flashes.Num() > 0)
	{
		FlashElapsed += DeltaSeconds;
		bool bAnyLeft = false;
		for (const FFlash& Flash : Flashes)
		{
			const float T = FlashElapsed - Flash.Start;
			if (T < Flash.Attack + 5.f * Flash.Decay)
			{
				bAnyLeft = true;
			}
			if (T >= 0.f)
			{
				const float Value = T < Flash.Attack ? Flash.Peak * T / Flash.Attack : Flash.Peak * FMath::Exp(-(T - Flash.Attack) / Flash.Decay);
				LightningLux = FMath::Max(LightningLux, Value);
			}
		}
		if (!bAnyLeft)
		{
			Flashes.Reset();
		}
	}
	LightningLight->SetIntensity(LightningLux);
}

void AWeatherSystem::ForceLightning(float DistanceKm)
{
	StartLightning(DistanceKm);
}

void AWeatherSystem::StartLightning(float DistanceKm)
{
	// Brillo según la distancia: cerca enceguece, lejos es un resplandor.
	// Ejemplo: 1 km -> 30 lux (3 veces el sol); 20 km -> ~1,5 lux.
	const float Km = FMath::Max(DistanceKm, 0.3f);
	const float Peak = LightningMaxLux * FMath::Clamp(1.2f / Km, 0.05f, 1.f);
	FlashElapsed = 0.f;
	Flashes.Reset();
	if (Km > 15.f)
	{
		// Refucilo lejano (tapado): el cielo se ilumina de a poco, tenue, y se apaga lento, a
		// veces con un segundo resplandor. Ejemplo: sube en 0,2 s y se apaga en ~1,5 s.
		Flashes.Add({0.f, FMath::FRandRange(0.15f, 0.3f), FMath::FRandRange(0.3f, 0.5f), Peak});
		if (FMath::FRand() < 0.5f)
		{
			Flashes.Add({FMath::FRandRange(0.35f, 0.7f), 0.2f, 0.35f, Peak * FMath::FRandRange(0.4f, 0.8f)});
		}
	}
	else
	{
		// Rayo: 1 a 3 pulsos rápidos, cada uno con su "cola" que se apaga (más larga cuanto más
		// lejos). Ejemplo, a 1 km: sube en 0,02 s y cae en ~0,3 s.
		const int32 Count = FMath::RandRange(1, 3);
		const float Decay = FMath::Lerp(0.06f, 0.2f, FMath::Clamp(Km / 15.f, 0.f, 1.f));
		float Start = 0.f;
		for (int32 Index = 0; Index < Count; ++Index)
		{
			Flashes.Add({Start, 0.02f, Decay, Peak * (Index == 0 ? 1.f : FMath::FRandRange(0.5f, 0.9f))});
			Start += FMath::FRandRange(0.08f, 0.2f);
		}
	}
	// Viene de algún lado del cielo, desde arriba.
	LightningLight->SetWorldRotation(FRotator(-FMath::FRandRange(35.f, 75.f), FMath::FRandRange(0.f, 360.f), 0.f));
	// Trueno con la demora del sonido (343 m/s); a más de 15 km casi no se oye ("refucilo").
	if (Km <= 15.f)
	{
		Sound->AddThunder(Km * 1000.f / 343.f, Km);
	}
}

void AWeatherSystem::UpdateTemperature(const ADayNightCycle& Clock)
{
	// 1. Variación propia del día (se sortea una vez por día y se parece a la del día anterior).
	if (AnomalyDay != Clock.GetDay())
	{
		const float StdDev = Spec ? Spec->DailyAnomalyStdDev : 3.f;
		const float Persist = Spec ? Spec->DailyAnomalyPersistence : 0.6f;
		const float Gaussian = FMath::Sqrt(-2.f * FMath::Loge(FMath::Max(FMath::FRand(), 1e-6f))) * FMath::Cos(2.f * PI * FMath::FRand());
		DailyAnomaly = DailyAnomaly * Persist + Gaussian * StdDev * FMath::Sqrt(1.f - Persist * Persist);
		AnomalyDay = Clock.GetDay();
	}

	// 2. Normales del día: se interpola entre los meses (cada valor vale para el día 15).
	// Ejemplo: 30 de enero -> entre enero (30,1) y febrero (28,9) -> ~29,5 de máxima.
	const FDateTime Date = Clock.GetDate();
	const int32 Month = Date.GetMonth();
	const float DayFrac = (Date.GetDay() - 15.f) / 30.4f;  // -0,5..0,5
	const int32 Other = DayFrac >= 0.f ? (Month % 12) + 1 : ((Month + 10) % 12) + 1;
	const FClimateMonth* A = GetMonth(Month);
	const FClimateMonth* B = GetMonth(Other);
	const float T = FMath::Abs(DayFrac);
	const float TMax = (A && B ? FMath::Lerp(A->TMaxMean, B->TMaxMean, T) : 25.f) + Current.MaxTempOffset + DailyAnomaly;
	const float TMin = (A && B ? FMath::Lerp(A->TMinMean, B->TMinMean, T) : 15.f) + Current.MinTempOffset + DailyAnomaly;

	// 3. Ciclo del día: mínima a la salida del sol, máxima a las 15; sube y baja en forma de
	//    coseno. Ejemplo: enero, salida 5:45, 10:00 -> ~40 % del camino de la mínima a la máxima.
	const float Sunrise = Clock.GetSunriseHour();
	const float PeakHour = Spec ? Spec->MaxTempHour : 15.f;
	const float H = Clock.GetHour();
	float Warmth;  // 0 = mínima, 1 = máxima
	if (H >= Sunrise && H <= PeakHour)
	{
		Warmth = 0.5f * (1.f - FMath::Cos(PI * (H - Sunrise) / (PeakHour - Sunrise)));
	}
	else
	{
		const float Since = FMath::Fmod(H - PeakHour + 24.f, 24.f);
		Warmth = 0.5f * (1.f + FMath::Cos(PI * Since / (24.f - (PeakHour - Sunrise))));
	}
	Temperature = TMin + (TMax - TMin) * Warmth;
}

void AWeatherSystem::ApplyLook()
{
	if (CloudMaterial)
	{
		CloudMaterial->SetScalarParameterValue(TEXT("Cloud_GlobalCoverage"), Current.CloudCoverage);
		CloudMaterial->SetScalarParameterValue(TEXT("Cloud_GlobalDensity"), Current.CloudDensity);
		CloudMaterial->SetScalarParameterValue(TEXT("StormClouds"), Current.StormClouds);
	}
	if (ADayNightCycle* Clock = ADayNightCycle::Get(this))
	{
		Clock->SetWeatherLight(Current.SunLight, Current.Greyness);
	}
	// Menos color con cielo gris. Ejemplo: tapado (0,7) -> saturación 0,58.
	Greyscale->Settings.bOverride_ColorSaturation = true;
	const float Saturation = 1.f - 0.6f * Current.Greyness;
	Greyscale->Settings.ColorSaturation = FVector4(Saturation, Saturation, Saturation, 1.f);
	Greyscale->Settings.bOverride_AutoExposureBias = true;
	Greyscale->Settings.AutoExposureBias = Current.ExposureBias;
	if (Fog && BaseFogDensity >= 0.f)
	{
		Fog->GetComponent()->SetFogDensity(BaseFogDensity * Current.FogDensityFactor);
	}
}

FText AWeatherSystem::GetWeatherText(EWeatherKind Kind)
{
	switch (Kind)
	{
	case EWeatherKind::Sunny: return NSLOCTEXT("Weather", "Sunny", "Soleado");
	case EWeatherKind::Cloudy: return NSLOCTEXT("Weather", "Cloudy", "Nublado");
	case EWeatherKind::Overcast: return NSLOCTEXT("Weather", "Overcast", "Tapado");
	case EWeatherKind::Rain: return NSLOCTEXT("Weather", "Rain", "Lluvia");
	default: return NSLOCTEXT("Weather", "Storm", "Tormenta");
	}
}

// --- Comando de consola (para probar, con el juego andando) -----------------------------------
// ArgenTruck.Clima Tormenta -> cambia el tiempo en el acto. Nombres: Soleado, Nublado, Tapado,
// Lluvia, Tormenta. Con "suave" al final, pasa de a poco: ArgenTruck.Clima Lluvia suave.
namespace
{
	FAutoConsoleCommandWithWorldAndArgs GSetWeatherCommand(
		TEXT("ArgenTruck.Clima"),
		TEXT("Cambia el tiempo: Soleado, Nublado, Tapado, Lluvia o Tormenta (agregar 'suave' para transición)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			AWeatherSystem* Weather = nullptr;
			for (const FWorldContext& Context : GEngine->GetWorldContexts())
			{
				if (Context.World() && Context.World()->IsGameWorld())
				{
					Weather = AWeatherSystem::Get(Context.World());
					break;
				}
			}
			static const TMap<FString, EWeatherKind> Names = {{TEXT("soleado"), EWeatherKind::Sunny}, {TEXT("nublado"), EWeatherKind::Cloudy},
				{TEXT("tapado"), EWeatherKind::Overcast}, {TEXT("lluvia"), EWeatherKind::Rain}, {TEXT("tormenta"), EWeatherKind::Storm}};
			const EWeatherKind* Kind = Args.Num() > 0 ? Names.Find(Args[0].ToLower()) : nullptr;
			if (!Weather || !Kind)
			{
				UE_LOG(LogTemp, Warning, TEXT("Uso (con el juego andando): ArgenTruck.Clima Soleado|Nublado|Tapado|Lluvia|Tormenta [suave]"));
				return;
			}
			const bool bSmooth = Args.Num() > 1 && Args[1].ToLower() == TEXT("suave");
			Weather->SetWeather(*Kind, !bSmooth);
		}));
}

// ArgenTruck.ClimaInfo -> escribe en el log, mes por mes (día 15): salida y puesta del sol y
// la probabilidad de cada tiempo según los datos del SMN. Para revisar los números.
namespace
{
	FAutoConsoleCommandWithWorld GWeatherInfoCommand(
		TEXT("ArgenTruck.ClimaInfo"),
		TEXT("Escribe en el log, mes por mes, sol y probabilidades del tiempo"),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			for (const FWorldContext& Context : GEngine->GetWorldContexts())
			{
				UWorld* Game = Context.World();
				const AWeatherSystem* Weather = Game && Game->IsGameWorld() ? AWeatherSystem::Get(Game) : nullptr;
				const ADayNightCycle* Clock = Game && Game->IsGameWorld() ? ADayNightCycle::Get(Game) : nullptr;
				if (!Weather || !Clock)
				{
					continue;
				}
				for (int32 Month = 1; Month <= 12; ++Month)
				{
					float Rise = 0.f, Set = 0.f;
					Clock->GetSunTimes(FDateTime(Clock->GetDate().GetYear(), Month, 15), Rise, Set);
					const TMap<EWeatherKind, float> P = Weather->GetMonthProbabilities(Month);
					UE_LOG(LogArgenTruck, Log, TEXT("CLIMAINFO mes %02d: sol %02d:%02d-%02d:%02d | soleado %.0f%% nublado %.0f%% tapado %.0f%% lluvia %.0f%% tormenta %.0f%%"),
						Month, (int32)Rise, (int32)(FMath::Frac(Rise) * 60), (int32)Set, (int32)(FMath::Frac(Set) * 60),
						P[EWeatherKind::Sunny] * 100, P[EWeatherKind::Cloudy] * 100, P[EWeatherKind::Overcast] * 100,
						P[EWeatherKind::Rain] * 100, P[EWeatherKind::Storm] * 100);
					float Up[5], Down[5];
					Weather->GetLadder(Month, Up, Down);
					UE_LOG(LogArgenTruck, Log, TEXT("CLIMAINFO        subir: sol %.2f nub %.2f tap %.2f llu %.2f | bajar: nub %.2f tap %.2f llu %.2f tor %.2f"),
						Up[0], Up[1], Up[2], Up[3], Down[1], Down[2], Down[3], Down[4]);
				}
				return;
			}
		}));
}

// ArgenTruck.Rayo 2 -> cae un relámpago a 2 km (el trueno llega ~6 s después). Sin número: 1 km.
namespace
{
	FAutoConsoleCommandWithWorldAndArgs GLightningCommand(
		TEXT("ArgenTruck.Rayo"),
		TEXT("Hace caer un relámpago a esa distancia en km (sin número: 1 km). Ejemplo: ArgenTruck.Rayo 3"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (const FWorldContext& Context : GEngine->GetWorldContexts())
			{
				if (AWeatherSystem* Weather = Context.World() && Context.World()->IsGameWorld() ? AWeatherSystem::Get(Context.World()) : nullptr)
				{
					Weather->ForceLightning(Args.Num() > 0 ? FCString::Atof(*Args[0]) : 1.f);
					return;
				}
			}
		}));
}

