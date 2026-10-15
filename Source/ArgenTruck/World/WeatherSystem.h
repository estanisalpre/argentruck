// WeatherSystem.h
// El tiempo (clima) del mapa: soleado, nublado, tapado, lluvia o tormenta, y la temperatura.
// Cada cierto tiempo elige el próximo estado al azar, con las probabilidades del MES según los
// datos del SMN (días con lluvia, nubosidad) y pasa de uno a otro de a poco (nubes, luz, niebla).
// La temperatura sigue las máximas y mínimas normales del mes, con la mínima a la salida del sol
// y la máxima a las 15, más una variación propia de cada día y el efecto de las nubes.
// Ejemplo: 15 de julio, 7:30, tapado -> ~8 °C; 15 de enero, 15:00, soleado -> ~31 °C.
// Va UNO por mapa (setup_weather.py). Otros sistemas (HUD, y más adelante el camión: piso
// mojado, desgaste) lo buscan con Get().

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/WeatherSpec.h"
#include "World/ClimateMonth.h"
#include "WeatherSystem.generated.h"

class AExponentialHeightFog;
class ADayNightCycle;
class AVolumetricCloud;
class UDataTable;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class UStaticMeshComponent;
class UDirectionalLightComponent;
class UWeatherSoundComponent;
class UMaterialInterface;
class UMaterialParameterCollection;

UCLASS()
class AWeatherSystem : public AActor
{
	GENERATED_BODY()

	/** Quita color a la imagen con cielo gris (en todo el mapa). */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UPostProcessComponent> Greyscale;

	/**
	 * Telones de lluvia: tres cilindros alrededor de la cámara (cerca 5 m, medio 15 m, lejos
	 * 40 m de radio) con el material de gotas que caen (M_Rain). Siguen a la cámara; los tapan
	 * las cosas más cercanas (la cabina, el semi) y las gotas se desvanecen al llegar al piso
	 * (sin el "borde" que se veía con uno solo). Malla y material en setup_weather.py.
	 */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UStaticMeshComponent> RainCurtain;

	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UStaticMeshComponent> RainCurtainMid;

	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UStaticMeshComponent> RainCurtainFar;

	/** Luz del relámpago: un fogonazo blanco-azulado de décimas de segundo. */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UDirectionalLightComponent> LightningLight;

	/** Lluvia y truenos (sintetizados). */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UWeatherSoundComponent> Sound;

protected:
	/** Cómo es cada estado (DA_Weather). */
	UPROPERTY(EditAnywhere, Category="Clima")
	TObjectPtr<UWeatherSpec> Spec;

	/** Clima normal de la región, una fila por mes ("01".."12"). Ejemplo: DT_Climate_Pampa. */
	UPROPERTY(EditAnywhere, Category="Clima")
	TObjectPtr<UDataTable> Climate;

	/** Nubes y niebla del mapa. */
	UPROPERTY(EditAnywhere, Category="Clima|Escena")
	TObjectPtr<AVolumetricCloud> Clouds;

	UPROPERTY(EditAnywhere, Category="Clima|Escena")
	TObjectPtr<AExponentialHeightFog> Fog;

	/** Gotas en la pantalla (post-proceso M_ScreenRainDrops) cuando se mira desde afuera. */
	UPROPERTY(EditAnywhere, Category="Clima|Lluvia")
	TObjectPtr<UMaterialInterface> ScreenDropsMaterial;

	/**
	 * Parámetros globales del clima para los materiales (MPC_Weather): "Rain" (0..1) lo usan
	 * los vidrios del camión para mojarse.
	 */
	UPROPERTY(EditAnywhere, Category="Clima|Lluvia")
	TObjectPtr<UMaterialParameterCollection> WeatherParams;

	/** Brillo máximo de un relámpago cercano, lux (el sol es ~10). */
	UPROPERTY(EditAnywhere, Category="Clima|Relámpagos", meta=(ClampMin="0"))
	float LightningMaxLux = 30.f;

public:
	AWeatherSystem();

	/** El clima del mapa (o nulo). */
	static AWeatherSystem* Get(const UObject* WorldContextObject);

	virtual void Tick(float DeltaSeconds) override;

	/** Estado actual (al que se va llegando si está en transición). */
	UFUNCTION(BlueprintPure, Category="Weather")
	EWeatherKind GetWeather() const { return TargetKind; }

	/** Temperatura ahora, °C. */
	UFUNCTION(BlueprintPure, Category="Weather")
	float GetTemperature() const { return Temperature; }

	/** Lluvia (0..1) y viento (km/h) de este momento (mezclados durante las transiciones). */
	UFUNCTION(BlueprintPure, Category="Weather")
	float GetRainIntensity() const { return Current.RainIntensity; }

	/** Viento de este momento con ráfagas, km/h. */
	UFUNCTION(BlueprintPure, Category="Weather")
	float GetWindKmh() const { return WindKmh; }

	/**
	 * Viento como vector (hacia dónde sopla), cm/s, en el mapa (X = este, Y = norte). Para
	 * empujar el camión más adelante. Ejemplo: 45 km/h desde el sudoeste -> hacia el noreste.
	 */
	UFUNCTION(BlueprintPure, Category="Weather")
	FVector GetWindVelocity() const;

	/** Hace caer un relámpago ya (para probar). Ejemplo: ForceLightning(2.0) = rayo a 2 km. */
	UFUNCTION(BlueprintCallable, Category="Weather")
	void ForceLightning(float DistanceKm);

	/** Brillo del relámpago en curso (0 = ninguno), lux. */
	UFUNCTION(BlueprintPure, Category="Weather")
	float GetLightningLux() const { return LightningLux; }

	/**
	 * Cambia el tiempo. bImmediate: sin transición (para probar). Ejemplo: SetWeather(Storm, true).
	 */
	UFUNCTION(BlueprintCallable, Category="Weather")
	void SetWeather(EWeatherKind Kind, bool bImmediate);

	/** Variación del día (°C) y su fecha, para el guardado. */
	float GetDailyAnomaly() const { return DailyAnomaly; }
	void RestoreState(EWeatherKind Kind, float Anomaly);

	/** "Soleado", "Nublado"... */
	static FText GetWeatherText(EWeatherKind Kind);

	/** Probabilidad de cada estado en un mes (para el sorteo y para pruebas). Suma 1. */
	TMap<EWeatherKind, float> GetMonthProbabilities(int32 Month) const;

	/**
	 * Escalera del tiempo de un mes: probabilidad de subir y de bajar un escalón desde cada
	 * estado (0 soleado ... 4 tormenta). Ver PickNext.
	 */
	void GetLadder(int32 Month, float OutUp[5], float OutDown[5]) const;

protected:
	virtual void BeginPlay() override;

private:
	/** Estado de destino, de origen y avance de la transición (0..1). */
	EWeatherKind TargetKind = EWeatherKind::Sunny;
	FWeatherLook From;
	FWeatherLook Current;
	float TransitionAlpha = 1.f;

	/** Horas de juego que faltan para el próximo cambio. */
	float HoursToNextChange = 4.f;

	float Temperature = 20.f;
	float DailyAnomaly = 0.f;
	int32 AnomalyDay = -1;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> CloudMaterial;

	float BaseFogDensity = -1.f;

	/** Un material por telón (cada uno con su opacidad y su altura). */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> RainMaterials;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> ScreenDrops;

	/** Qué tan mojada está la pantalla (0..1): sube bajo la lluvia, se seca bajo techo o en la cabina. */
	float ScreenWetness = 0.f;
	bool bSheltered = false;
	float ShelterCheckIn = 0.f;

	/** Viento: de dónde sopla (grados, 0 = norte, 90 = este) y velocidad con ráfagas. */
	float WindFromDeg = 225.f;
	float WindKmh = 10.f;
	float WindTime = 0.f;

	/** Relámpagos: segundos hasta el próximo y el destello en curso (pulsos). */
	float NextLightningIn = 10.f;
	/** Un destello: sube en Attack segundos y se apaga de a poco (Decay = tiempo de caída). */
	struct FFlash
	{
		float Start = 0.f;
		float Attack = 0.03f;
		float Decay = 0.1f;
		float Peak = 1.f;
	};
	TArray<FFlash> Flashes;
	float FlashElapsed = 0.f;
	float LightningLux = 0.f;

	/** Viento, relámpagos, telón de lluvia y sonido (cada cuadro). */
	void UpdateWindAndRain(float DeltaSeconds);
	void UpdateScreenDrops(float DeltaSeconds, const class APlayerCameraManager* Camera, bool bViewInside);
	void UpdateLightning(float DeltaSeconds);
	void StartLightning(float DistanceKm);

	const FClimateMonth* GetMonth(int32 Month) const;
	FWeatherLook GetLook(EWeatherKind Kind) const;

	/**
	 * Próximo estado, como una ESCALERA: Soleado <-> Nublado <-> Tapado <-> Lluvia <-> Tormenta.
	 * En cada cambio sube un escalón, baja uno o se queda (nunca salta: para una tormenta tiene
	 * que nublarse, taparse y llover antes; y se calma al revés). Las probabilidades de subir y
	 * bajar se calculan para que, en promedio, el tiempo que pasa en cada estado sea el del mes
	 * (datos del SMN). Ejemplo, enero: desde soleado sube el 27 % de las veces y si no, sigue.
	 */
	EWeatherKind PickNext(int32 Month) const;

	/** Estado de una partida nueva: sorteado directo con las probabilidades del mes. */
	EWeatherKind PickInitial(int32 Month) const;


	/** Temperatura según fecha, hora y tiempo. */
	void UpdateTemperature(const ADayNightCycle& Clock);

	/** Nubes, luz del sol y niebla según el estado actual. */
	void ApplyLook();
};
