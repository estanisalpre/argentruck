// DayNightCycle.cpp
// Hora del juego y posición del sol y la luna.

#include "World/DayNightCycle.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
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

	// Estrellas: esfera de 50 km de radio (la malla de 1 m x 100.000) que el material lleva a la
	// cámara. Sin colisión ni sombras; caja de visibilidad enorme para que no se oculte nunca, y
	// dibujada antes que otros translúcidos (lluvia, vidrios).
	Stars = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stars"));
	Stars->SetupAttachment(Root);
	Stars->SetMobility(EComponentMobility::Movable);
	Stars->SetRelativeScale3D(FVector(100000.0));
	Stars->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Stars->SetCanEverAffectNavigation(false);
	Stars->SetCastShadow(false);
	Stars->bVisibleInRayTracing = false;
	Stars->bVisibleInRealTimeSkyCaptures = false;
	Stars->bVisibleInReflectionCaptures = false;
	Stars->BoundsScale = 40.f;            // 50 km x 40 = 2.000 km: se ve desde toda la provincia
	Stars->bNeverDistanceCull = true;
	Stars->TranslucencySortPriority = -1000;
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
	const float Sunrise = GetSunriseHour();
	const float Sunset = GetSunsetHour();
	if (FMath::Abs(Hour - Sunrise) <= 1.f)
	{
		return EDayPhase::Dawn;
	}
	if (FMath::Abs(Hour - Sunset) <= 1.f)
	{
		return EDayPhase::Dusk;
	}
	return (Hour > Sunrise && Hour < Sunset) ? EDayPhase::Day : EDayPhase::Night;
}

FDateTime ADayNightCycle::GetDate() const
{
	return FDateTime(StartYear, StartMonth, StartDayOfMonth) + FTimespan::FromDays(Day - 1);
}

ESeason ADayNightCycle::GetSeason() const
{
	// Fechas astronómicas aproximadas del hemisferio sur (equinoccios y solsticios).
	const FDateTime Date = GetDate();
	const int32 Key = Date.GetMonth() * 100 + Date.GetDay();  // Ejemplo: 21 de junio -> 621
	if (Key >= 1221 || Key < 321) { return ESeason::Summer; }
	if (Key < 621) { return ESeason::Autumn; }
	if (Key < 922) { return ESeason::Winter; }
	return ESeason::Spring;
}

FText ADayNightCycle::GetSeasonText(ESeason Season)
{
	switch (Season)
	{
	case ESeason::Summer: return NSLOCTEXT("DayNight", "Summer", "Verano");
	case ESeason::Autumn: return NSLOCTEXT("DayNight", "Autumn", "Otoño");
	case ESeason::Winter: return NSLOCTEXT("DayNight", "Winter", "Invierno");
	default: return NSLOCTEXT("DayNight", "Spring", "Primavera");
	}
}

FText ADayNightCycle::GetDateText() const
{
	static const TCHAR* Days[] = {TEXT("Lunes"), TEXT("Martes"), TEXT("Miércoles"), TEXT("Jueves"), TEXT("Viernes"), TEXT("Sábado"), TEXT("Domingo")};
	static const TCHAR* Months[] = {TEXT("enero"), TEXT("febrero"), TEXT("marzo"), TEXT("abril"), TEXT("mayo"), TEXT("junio"), TEXT("julio"),
		TEXT("agosto"), TEXT("septiembre"), TEXT("octubre"), TEXT("noviembre"), TEXT("diciembre")};
	const FDateTime Date = GetDate();
	return FText::FromString(FString::Printf(TEXT("%s %d de %s de %d"), Days[(int32)Date.GetDayOfWeek()], Date.GetDay(),
		Months[Date.GetMonth() - 1], Date.GetYear()));
}

void ADayNightCycle::SetDate(int32 DayOfMonth, int32 Month)
{
	// Mismo año en curso. Ejemplo: SetDate(15, 7) -> 15 de julio.
	const int32 Year = GetDate().GetYear();
	if (!FDateTime::Validate(Year, Month, DayOfMonth, 0, 0, 0, 0))
	{
		return;
	}
	const FDateTime Start(StartYear, StartMonth, StartDayOfMonth);
	Day = FMath::Max(1, (FDateTime(Year, Month, DayOfMonth) - Start).GetDays() + 1);
	UpdateLighting();
}

void ADayNightCycle::GetSunTimes(const FDateTime& Date, float& OutSunrise, float& OutSunset) const
{
	float Elevation, Azimuth;
	ComputeSun(Date, 12.f, Elevation, Azimuth, &OutSunrise, &OutSunset);
}

float ADayNightCycle::GetSunriseHour() const
{
	float Elevation, Azimuth, Sunrise = 6.f, Sunset = 20.f;
	ComputeSun(GetDate(), 12.f, Elevation, Azimuth, &Sunrise, &Sunset);
	return Sunrise;
}

float ADayNightCycle::GetSunsetHour() const
{
	float Elevation, Azimuth, Sunrise = 6.f, Sunset = 20.f;
	ComputeSun(GetDate(), 12.f, Elevation, Azimuth, &Sunrise, &Sunset);
	return Sunset;
}

void ADayNightCycle::ComputeSun(const FDateTime& Date, float LocalHour, float& OutElevation, float& OutAzimuth,
	float* OutSunrise, float* OutSunset) const
{
	// Ecuaciones de la NOAA (General Solar Position Calculations). Ángulos en radianes.
	// 1. Año fraccional, ecuación del tiempo (min) y declinación del sol.
	const double DaysInYear = FDateTime::IsLeapYear(Date.GetYear()) ? 366.0 : 365.0;
	const double Gamma = 2.0 * PI / DaysInYear * (Date.GetDayOfYear() - 1 + (LocalHour - UtcOffsetHours - 12.0) / 24.0);
	const double EqTime = 229.18 * (0.000075 + 0.001868 * FMath::Cos(Gamma) - 0.032077 * FMath::Sin(Gamma)
		- 0.014615 * FMath::Cos(2 * Gamma) - 0.040849 * FMath::Sin(2 * Gamma));
	const double Decl = 0.006918 - 0.399912 * FMath::Cos(Gamma) + 0.070257 * FMath::Sin(Gamma) - 0.006758 * FMath::Cos(2 * Gamma)
		+ 0.000907 * FMath::Sin(2 * Gamma) - 0.002697 * FMath::Cos(3 * Gamma) + 0.00148 * FMath::Sin(3 * Gamma);
	const double Lat = FMath::DegreesToRadians((double)Latitude);

	// 2. Hora solar verdadera y ángulo horario. Ejemplo, Buenos Aires: el mediodía solar cae
	//    ~12:50 (está al oeste de su huso horario).
	const double TimeOffset = EqTime + 4.0 * Longitude - 60.0 * UtcOffsetHours;
	const double SolarMinutes = LocalHour * 60.0 + TimeOffset;
	const double HourAngle = FMath::DegreesToRadians(SolarMinutes / 4.0 - 180.0);

	// 3. Altura y azimut (desde el norte, hacia el este).
	const double CosZenith = FMath::Clamp(FMath::Sin(Lat) * FMath::Sin(Decl) + FMath::Cos(Lat) * FMath::Cos(Decl) * FMath::Cos(HourAngle), -1.0, 1.0);
	OutElevation = 90.f - FMath::RadiansToDegrees(FMath::Acos(CosZenith));
	const double AzFromSouth = FMath::Atan2(FMath::Sin(HourAngle), FMath::Cos(HourAngle) * FMath::Sin(Lat) - FMath::Tan(Decl) * FMath::Cos(Lat));
	OutAzimuth = FMath::Fmod(FMath::RadiansToDegrees(AzFromSouth) + 180.f + 360.f, 360.f);

	// 4. Salida y puesta (sol a -0,833°, con la refracción).
	if (OutSunrise || OutSunset)
	{
		const double CosH0 = FMath::Clamp((FMath::Cos(FMath::DegreesToRadians(90.833)) - FMath::Sin(Lat) * FMath::Sin(Decl))
			/ (FMath::Cos(Lat) * FMath::Cos(Decl)), -1.0, 1.0);
		const double H0 = FMath::RadiansToDegrees(FMath::Acos(CosH0));
		const double NoonMinutes = 720.0 - TimeOffset;  // mediodía solar, hora local
		if (OutSunrise) { *OutSunrise = (NoonMinutes - 4.0 * H0) / 60.0; }
		if (OutSunset) { *OutSunset = (NoonMinutes + 4.0 * H0) / 60.0; }
	}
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
	// 1. Dónde está el sol, de verdad, para esta fecha, hora y lugar.
	// Ejemplo: 15 de enero a las 13:00 en Buenos Aires -> ~77° de altura, casi al norte.
	float Elevation = 0.f;
	float Azimuth = 0.f;
	ComputeSun(GetDate(), Hour, Elevation, Azimuth);
	SunElevation = Elevation;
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
			SunLight->SetIntensity(SunIntensity * SunFactor * WeatherSunFactor);  // las nubes tapan el sol
		}
	}
	Moon->SetWorldRotation((ToSun).Rotation());  // del lado opuesto al sol
	Moon->SetIntensity(MoonIntensity * MoonFactor * FMath::Lerp(0.4f, 1.f, WeatherSunFactor));  // y la luna
	Moon->SetLightColor(MoonColor);
	// Las nubes reciben menos luz de luna que el suelo: si no, de noche se ven blancas (D-061).
	const FLinearColor CloudScale(MoonCloudBrightness, MoonCloudBrightness, MoonCloudBrightness);
	if (!Moon->CloudScatteredLuminanceScale.Equals(CloudScale))
	{
		Moon->CloudScatteredLuminanceScale = CloudScale;
		Moon->MarkRenderStateDirty();
	}

	// 3. Niebla: de noche casi no brilla.
	if (Fog)
	{
		const float FogFactor = FMath::Lerp(NightFogFactor, 1.f, FMath::Clamp((Elevation + 6.f) / 12.f, 0.f, 1.f));
		// Con cielo gris (clima), la niebla pasa a gris del mismo brillo.
		const float Luma = DayFogColor.GetLuminance();
		const FLinearColor FogColor = FMath::Lerp(DayFogColor, FLinearColor(Luma, Luma, Luma), WeatherGreyness);
		Fog->GetComponent()->SetFogInscatteringColor(FogColor * FogFactor);
	}

	// 4. Exposición: la cámara se adapta, pero sin pasar de estos límites.
	Exposure->Settings.bOverride_AutoExposureMinBrightness = true;
	Exposure->Settings.AutoExposureMinBrightness = MinExposureEV100;
	Exposure->Settings.bOverride_AutoExposureMaxBrightness = true;
	Exposure->Settings.AutoExposureMaxBrightness = MaxExposureEV100;

	// 5. Estrellas.
	UpdateStars(Elevation);
}

void ADayNightCycle::UpdateStars(float SunElevationDeg)
{
	if (!Stars || !Stars->GetMaterial(0))
	{
		return;   // sin material (mapa viejo): no hay estrellas
	}
	// Los valores van al material por "Custom Primitive Data" del componente (sin material dinámico):
	// 0 = cuánto se ven, 1 = giro del cielo (radianes), 2..4 = eje del polo sur.
	// Cuánto se ven: 0 con el sol a StarsAppearSunDeg (-4°), 1 a StarsFullSunDeg (-14°); las nubes
	// las tapan (tapado y lluvia: casi nada). Ejemplo: noche despejada = 1, nublada = ~0,35.
	const float Night = FMath::Clamp((StarsAppearSunDeg - SunElevationDeg) / FMath::Max(StarsAppearSunDeg - StarsFullSunDeg, 0.1f), 0.f, 1.f);
	const float Clear = FMath::Clamp((WeatherSunFactor - 0.15f) / 0.85f, 0.f, 1.f) * (1.f - WeatherGreyness);
	const float Visibility = Night * Night * Clear * StarBrightness;
	Stars->SetCustomPrimitiveDataFloat(0, Visibility);
	Stars->SetVisibility(Visibility > 0.001f);

	// Giro del cielo: una vuelta por día sideral (23 h 56 min) alrededor del polo sur, que en
	// Buenos Aires está a 34,6° sobre el horizonte, al sur. Mismos ejes que el sol (X este, Y norte).
	// Ejemplo: a las 23:00 las estrellas están 15° más al oeste que a las 22:00.
	const float PoleElev = FMath::DegreesToRadians(FMath::Abs(Latitude));
	const FVector SouthPole(0.0, -FMath::Cos(PoleElev), FMath::Sin(PoleElev));
	const double SiderealHours = (Day - 1) * 24.0 + Hour;
	const double Angle = FMath::Fmod(SiderealHours / 23.9345, 1.0) * 2.0 * PI;
	Stars->SetCustomPrimitiveDataFloat(1, static_cast<float>(Angle));
	Stars->SetCustomPrimitiveDataVector3(2, SouthPole);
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

	/** ArgenTruck.Fecha 15/07 -> salta a esa fecha del año en curso (misma hora). */
	FAutoConsoleCommandWithWorldAndArgs GSetDateCommand(
		TEXT("ArgenTruck.Fecha"),
		TEXT("Pone la fecha (día/mes del año en curso). Ejemplo: ArgenTruck.Fecha 15/07"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			ADayNightCycle* Clock = FindRunningClock(World);
			FString D, M;
			if (!Clock || Args.Num() < 1 || !Args[0].Split(TEXT("/"), &D, &M))
			{
				UE_LOG(LogTemp, Warning, TEXT("Uso (con el juego andando): ArgenTruck.Fecha 15/07"));
				return;
			}
			Clock->SetDate(FCString::Atoi(*D), FCString::Atoi(*M));
			UE_LOG(LogTemp, Log, TEXT("Fecha: %s"), *Clock->GetDateText().ToString());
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

