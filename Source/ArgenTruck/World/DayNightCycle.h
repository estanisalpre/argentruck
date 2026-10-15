// DayNightCycle.h
// Reloj del día: lleva la hora del juego y mueve el sol (y una luna) según la hora. El cielo
// (SkyAtmosphere) se pinta solo según la altura del sol: amanecer naranja, día azul, atardecer
// rojizo y noche oscura. También fija la exposición para que la noche se vea de noche.
// Sol de Argentina (hemisferio sur): sale por el este, a mediodía está al NORTE (+Y en el mapa)
// y se pone por el oeste.
// Ejemplo: con TimeScale 10, un minuto real = 10 minutos de juego; a las 12:00 el sol está alto
// al norte; a las 19:30 se pone por el oeste.
// Va UNO por mapa (lo coloca setup_day_night.py). Otros sistemas lo buscan con Get().
// Para probar con el juego andando (consola): ArgenTruck.Hora 19:30 / ArgenTruck.Escala 300.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DayNightCycle.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class UDirectionalLightComponent;
class UPostProcessComponent;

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

	/** Salida y puesta del sol (hora decimal). Ejemplo: 6,5 = 06:30. */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol", meta=(ClampMin="0", ClampMax="24"))
	float SunriseHour = 6.5f;

	UPROPERTY(EditAnywhere, Category="Reloj|Sol", meta=(ClampMin="0", ClampMax="24"))
	float SunsetHour = 19.5f;

	/** Altura del sol a mediodía, grados sobre el horizonte. */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol", meta=(ClampMin="5", ClampMax="90"))
	float NoonElevation = 65.f;

	/** Cuánto baja el sol bajo el horizonte a medianoche, grados. */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol", meta=(ClampMin="5", ClampMax="90"))
	float MidnightDepth = 35.f;

	/** Intensidad del sol de día, lux (se apaga al pasar bajo el horizonte). */
	UPROPERTY(EditAnywhere, Category="Reloj|Sol", meta=(ClampMin="0"))
	float SunIntensity = 10.f;

	/** Intensidad de la luna, lux. Ejemplo: 0,08 con un sol de 10 = de noche se ve, pero poco. */
	UPROPERTY(EditAnywhere, Category="Reloj|Luna", meta=(ClampMin="0"))
	float MoonIntensity = 0.08f;

	UPROPERTY(EditAnywhere, Category="Reloj|Luna")
	FLinearColor MoonColor = FLinearColor(0.55f, 0.65f, 1.f);

	/**
	 * Exposición mínima y máxima (EV100). La mínima impide que la cámara "aclare" la noche.
	 * Más alta = noches más oscuras.
	 */
	UPROPERTY(EditAnywhere, Category="Reloj|Exposición")
	float MinExposureEV100 = 1.f;

	UPROPERTY(EditAnywhere, Category="Reloj|Exposición")
	float MaxExposureEV100 = 16.f;

	/** Brillo de la niebla de día (de noche baja a NightFogFactor de esto). */
	UPROPERTY(EditAnywhere, Category="Reloj|Niebla")
	FLinearColor DayFogColor = FLinearColor(0.447f, 0.638f, 1.f);

	UPROPERTY(EditAnywhere, Category="Reloj|Niebla", meta=(ClampMin="0", ClampMax="1"))
	float NightFogFactor = 0.02f;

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

	/** Sol, luna, niebla y exposición según la hora. */
	void UpdateLighting();
};
