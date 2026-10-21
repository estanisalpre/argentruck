// DayNightCycle.h
// Reloj y calendario del juego: fecha (desde el 1 de enero de 2026), hora y estación, y el sol
// en la posición REAL para esa fecha, hora y lugar (ecuaciones solares de NOAA, con latitud,
// longitud y huso horario de Argentina). El cielo (SkyAtmosphere) se pinta solo según la altura
// del sol: amanecer naranja, día azul, atardecer rojizo y noche oscura. Trae una luna, el CIELO
// ESTRELLADO (una esfera con estrellas que giran con la hora alrededor del polo sur, D-061) y fija
// la exposición para que la noche se vea de noche (pero no negra).
// Hemisferio sur: el sol sale por el este, a mediodía está al NORTE (+Y en el mapa) y se pone
// por el oeste; en enero sale ~5:40 y se pone ~20:10; en junio, ~8:00 y ~17:50.
// Ejemplo: con TimeScale 10, un minuto real = 10 minutos de juego.
// Va UNO por mapa (lo coloca setup_day_night.py). Otros sistemas lo buscan con Get().
// Para probar con el juego andando (consola): ArgenTruck.Hora 19:30 / ArgenTruck.Escala 300 /
// ArgenTruck.Fecha 15/07.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DayNightCycle.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class UDirectionalLightComponent;
class UPostProcessComponent;
class UStaticMeshComponent;

/** Estación del año (hemisferio sur). */
UENUM(BlueprintType)
enum class ESeason : uint8
{
	Summer,   // verano: 21 dic - 20 mar
	Autumn,   // otoño: 21 mar - 20 jun
	Winter,   // invierno: 21 jun - 21 sep
	Spring    // primavera: 22 sep - 20 dic
};

/** Momento del día, para el HUD. */
UENUM(BlueprintType)
enum class EDayPhase : uint8
{
	Dawn,     // amanecer: una hora antes y después de la salida del sol
	Day,
	Dusk,     // atardecer: una hora antes y después de la puesta
	Night
};

UCLASS()
class ADayNightCycle : public AActor
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<USceneComponent> Root;

	/** Luna: luz tenue y azulada opuesta al sol; solo alumbra de noche. */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UDirectionalLightComponent> Moon;

	/** Exposición de la cámara (en todo el mapa): límites para que la noche no se "aclare". */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UPostProcessComponent> Exposure;

	/**
	 * Cielo estrellado (D-061): una esfera enorme que el material centra en la cámara, con las
	 * estrellas calculadas (sin texturas). Malla y material los pone night_sky_tools.py
	 * (/Engine/BasicShapes/Sphere + M_NightSky).
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Stars;

protected:
	/** El sol del mapa (luz direccional con "Atmosphere Sun Light"). */
	UPROPERTY(EditAnywhere, Category="Reloj|Escena")
	TObjectPtr<ADirectionalLight> Sun;

	/** Niebla del mapa: su brillo se apaga de noche (si no, brilla en la oscuridad). */
	UPROPERTY(EditAnywhere, Category="Reloj|Escena")
	TObjectPtr<AExponentialHeightFog> Fog;

	/** Segundos de juego por segundo real. Ejemplo: 10 -> 1 minuto real = 10 de juego. */
	UPROPERTY(EditAnywhere, Category="Reloj", meta=(ClampMin="0.1"))
	float TimeScale = 10.f;

	/** Hora con que empieza una partida nueva (0..24). Ejemplo: 8,5 = 08:30. */
	UPROPERTY(EditAnywhere, Category="Reloj", meta=(ClampMin="0", ClampMax="24"))
	float StartHour = 8.f;

	/** Fecha del día 1 de una partida nueva. */
	UPROPERTY(EditAnywhere, Category="Reloj|Calendario", meta=(ClampMin="1900"))
	int32 StartYear = 2026;

	UPROPERTY(EditAnywhere, Category="Reloj|Calendario", meta=(ClampMin="1", ClampMax="12"))
	int32 StartMonth = 1;

	UPROPERTY(EditAnywhere, Category="Reloj|Calendario", meta=(ClampMin="1", ClampMax="31"))
	int32 StartDayOfMonth = 1;

	/** Lugar (para el sol): latitud (sur negativo) y longitud (oeste negativo), grados.
	 *  Por defecto Buenos Aires: -34,6 / -58,4. */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol")
	float Latitude = -34.6f;

	UPROPERTY(EditAnywhere, Category="Reloj|Sol")
	float Longitude = -58.4f;

	/** Huso horario, horas respecto de UTC. Argentina: -3 (sin horario de verano). */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol")
	float UtcOffsetHours = -3.f;

	/** Intensidad del sol de día, lux (se apaga al pasar bajo el horizonte). */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol", meta=(ClampMin="0"))
	float SunIntensity = 10.f;

	/** Intensidad de la luna, lux. Ejemplo: 0,345 con un sol de 10 = de noche se ve la ruta y el
	 *  campo, apagados (0,08, 0,15 y 0,3 eran oscuros, pedido del usuario; D-061). */
	UPROPERTY(EditAnywhere, Category="Reloj|Luna", meta=(ClampMin="0"))
	float MoonIntensity = 0.345f;

	/** Cuánto ilumina la luna a las nubes (1 = igual que al suelo). Más bajo = nubes de noche más
	 *  oscuras y transparentes. Ejemplo: 0,35 -> nubes grises apagadas, no blancas (D-061). */
	UPROPERTY(EditAnywhere, Category="Reloj|Luna", meta=(ClampMin="0", ClampMax="1"))
	float MoonCloudBrightness = 0.35f;

	UPROPERTY(EditAnywhere, Category="Reloj|Luna")
	FLinearColor MoonColor = FLinearColor(0.55f, 0.65f, 1.f);

	/**
	 * Exposición mínima y máxima (EV100). La mínima impide que la cámara "aclare" la noche.
	 * Más alta = noches más oscuras. Ejemplo: 0 deja que la cámara aclare la noche el doble que
	 * con 1 (D-061: con 1 la noche se veía casi negra).
	 */
	UPROPERTY(EditAnywhere, Category="Reloj|Exposición")
	float MinExposureEV100 = 0.f;

	UPROPERTY(EditAnywhere, Category="Reloj|Exposición")
	float MaxExposureEV100 = 16.f;

	/** Brillo de la niebla de día (de noche baja a NightFogFactor de esto). */
	UPROPERTY(EditAnywhere, Category="Reloj|Niebla")
	FLinearColor DayFogColor = FLinearColor(0.447f, 0.638f, 1.f);

	UPROPERTY(EditAnywhere, Category="Reloj|Niebla", meta=(ClampMin="0", ClampMax="1"))
	float NightFogFactor = 0.02f;

	/** Brillo de las estrellas (1 = normal). Ejemplo: 2 = el doble de brillantes. */
	UPROPERTY(EditAnywhere, Category="Reloj|Estrellas", meta=(ClampMin="0"))
	float StarBrightness = 1.f;

	/** Altura del sol (grados) a la que empiezan a verse las estrellas y a la que se ven todas.
	 *  Ejemplo: -4 y -14 -> aparecen en el crepúsculo y están todas ~1 h después de la puesta. */
	UPROPERTY(EditAnywhere, Category="Reloj|Estrellas")
	float StarsAppearSunDeg = -4.f;

	UPROPERTY(EditAnywhere, Category="Reloj|Estrellas")
	float StarsFullSunDeg = -14.f;

public:
	ADayNightCycle();

	/** El reloj del mapa (o nulo si el mapa no tiene). */
	static ADayNightCycle* Get(const UObject* WorldContextObject);

	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	/** Hora del día (0..24, decimal). Ejemplo: 13,25 = 13:15. */
	UFUNCTION(BlueprintPure, Category="Clock")
	float GetHour() const { return Hour; }

	/** Día de la partida (empieza en 1). */
	UFUNCTION(BlueprintPure, Category="Clock")
	int32 GetDay() const { return Day; }

	/** Fecha de hoy (sin hora). Ejemplo: día 1 -> 1/1/2026; día 32 -> 1/2/2026. */
	FDateTime GetDate() const;

	/** Mes (1..12) y día del año (1..365/366) de hoy. */
	int32 GetMonth() const { return GetDate().GetMonth(); }
	int32 GetDayOfYear() const { return GetDate().GetDayOfYear(); }

	UFUNCTION(BlueprintPure, Category="Clock")
	ESeason GetSeason() const;

	/** Salida y puesta del sol de hoy (hora local decimal). Ejemplo: enero ~5,7 y ~20,2. */
	UFUNCTION(BlueprintPure, Category="Clock")
	float GetSunriseHour() const;
	UFUNCTION(BlueprintPure, Category="Clock")
	float GetSunsetHour() const;

	/** Salida y puesta del sol de cualquier fecha (hora local decimal). */
	void GetSunTimes(const FDateTime& Date, float& OutSunrise, float& OutSunset) const;

	/** Altura del sol ahora, grados (negativo = bajo el horizonte). */
	float GetSunElevation() const { return SunElevation; }

	/**
	 * Cuánto deja pasar el clima: el sistema de clima lo pone según las nubes. 1 = cielo
	 * despejado; 0,1 = tapado y lluvia. Ejemplo: SetWeatherLight(0,35) en un día nublado.
	 */
	void SetWeatherLight(float SunFactor, float Greyness = 0.f)
	{
		WeatherSunFactor = FMath::Clamp(SunFactor, 0.f, 1.f);
		WeatherGreyness = FMath::Clamp(Greyness, 0.f, 1.f);
	}

	/** "Jueves 1 de enero de 2026". */
	FText GetDateText() const;

	/** "Verano", "Otoño"... */
	static FText GetSeasonText(ESeason Season);

	/** Pone una fecha del año del calendario (mismo año en curso). Ejemplo: SetDate(15, 7). */
	UFUNCTION(BlueprintCallable, Category="Clock")
	void SetDate(int32 DayOfMonth, int32 Month);

	UFUNCTION(BlueprintPure, Category="Clock")
	float GetTimeScale() const { return TimeScale; }

	UFUNCTION(BlueprintPure, Category="Clock")
	EDayPhase GetPhase() const;

	/** Pone el reloj en un día y hora (al cargar la partida o en pruebas). */
	UFUNCTION(BlueprintCallable, Category="Clock")
	void SetTime(int32 NewDay, float NewHour);

	/** Cambia la velocidad del reloj (comando ArgenTruck.Escala). Ejemplo: 300 = muy rápido. */
	void SetTimeScale(float NewScale) { TimeScale = FMath::Max(NewScale, 0.1f); }

	/** Adelanta el reloj (p. ej. 8 horas al dormir); pasa de día si hace falta. */
	UFUNCTION(BlueprintCallable, Category="Clock")
	void AdvanceHours(float Hours);

	/** Texto de la hora. Ejemplo: 8,25 -> "08:15". */
	FText GetClockText() const;

	/** Nombre del momento. Ejemplo: "Atardecer". */
	static FText GetPhaseText(EDayPhase Phase);

protected:
	virtual void BeginPlay() override;

private:
	float Hour = 8.f;
	int32 Day = 1;
	float SunElevation = 0.f;
	float WeatherSunFactor = 1.f;
	float WeatherGreyness = 0.f;

	/** Estrellas: cuánto se ven (noche, nubes) y cómo está girado el cielo a esta hora. */
	void UpdateStars(float SunElevationDeg);

	/**
	 * Sol según NOAA para una fecha y hora local: altura y azimut (grados; azimut 0 = norte,
	 * 90 = este). También devuelve la salida y la puesta de ese día (hora local).
	 */
	void ComputeSun(const FDateTime& Date, float LocalHour, float& OutElevation, float& OutAzimuth,
		float* OutSunrise = nullptr, float* OutSunset = nullptr) const;

	/** Sol, luna, niebla y exposición según la hora. */
	void UpdateLighting();
};
