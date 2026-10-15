// WeatherSpec.h
// Cómo se ve y cómo pesa cada estado del tiempo (Data Asset DA_Weather): nubes, cuánto sol
// pasa, niebla y su efecto en la temperatura; y cada cuánto cambia el tiempo.
// Ejemplo: "Tapado" = nubes que cubren casi todo, 15 % del sol, máxima 4 °C más baja y mínima
// 1,5 °C más alta (las nubes de noche no dejan escapar el calor).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "WeatherSpec.generated.h"

/** Estado del tiempo. */
UENUM(BlueprintType)
enum class EWeatherKind : uint8
{
	Sunny,     // soleado: pocas nubes sueltas, sol fuerte
	Cloudy,    // nublado: el sol entra y sale entre nubes
	Overcast,  // tapado: cielo gris, llovizna, refucilos a lo lejos
	Rain,      // lluvia
	Storm      // tormenta: lluvia fuerte, viento, muchos relámpagos
};

/** Cómo se ve y cuánto pesa un estado del tiempo. */
USTRUCT(BlueprintType)
struct FWeatherLook
{
	GENERATED_BODY()

	/** Cobertura de nubes (parámetro Cloud_GlobalCoverage de las nubes del motor; más = más nubes). */
	UPROPERTY(EditAnywhere, Category="Cielo")
	float CloudCoverage = -0.2f;

	/** Densidad de las nubes (Cloud_GlobalDensity; más = más espesas y oscuras). */
	UPROPERTY(EditAnywhere, Category="Cielo")
	float CloudDensity = 0.008f;

	/** Nubes de tormenta (StormClouds, 0..1): grises oscuras y con relámpagos adentro. */
	UPROPERTY(EditAnywhere, Category="Cielo", meta=(ClampMin="0", ClampMax="1"))
	float StormClouds = 0.f;

	/** Cuánto sol pasa (0..1). */
	UPROPERTY(EditAnywhere, Category="Cielo", meta=(ClampMin="0", ClampMax="1"))
	float SunLight = 1.f;

	/**
	 * Qué tan gris se ve todo (0..1): le quita color a la imagen y vuelve gris la niebla. Sin
	 * esto, con poco sol las nubes quedan iluminadas solo por el cielo y se ven AZULES (un día
	 * tapado real es gris). Ejemplo: 0 soleado, 0,7 tapado.
	 */
	UPROPERTY(EditAnywhere, Category="Cielo", meta=(ClampMin="0", ClampMax="1"))
	float Greyness = 0.f;

	/**
	 * Oscurece la imagen, en pasos de exposición (-1 = la mitad de luz). La cámara se adapta
	 * sola a la poca luz y una tormenta quedaría casi tan clara como un día tapado.
	 */
	UPROPERTY(EditAnywhere, Category="Cielo", meta=(ClampMin="-4", ClampMax="0"))
	float ExposureBias = 0.f;

	/** Multiplica la densidad de la niebla (menos visibilidad con lluvia). */
	UPROPERTY(EditAnywhere, Category="Cielo", meta=(ClampMin="0"))
	float FogDensityFactor = 1.f;

	/** Cambio de la máxima y la mínima del día, °C. */
	UPROPERTY(EditAnywhere, Category="Temperatura")
	float MaxTempOffset = 0.f;

	UPROPERTY(EditAnywhere, Category="Temperatura")
	float MinTempOffset = 0.f;

	/** Lluvia (0..1, para el efecto de lluvia y, más adelante, el piso mojado) y viento, km/h. */
	UPROPERTY(EditAnywhere, Category="Lluvia y viento", meta=(ClampMin="0", ClampMax="1"))
	float RainIntensity = 0.f;

	UPROPERTY(EditAnywhere, Category="Lluvia y viento", meta=(ClampMin="0"))
	float WindKmh = 10.f;

	/** Ráfagas: cuánto puede subir el viento por encima del medio. Ejemplo: 0,6 = hasta +60 %. */
	UPROPERTY(EditAnywhere, Category="Lluvia y viento", meta=(ClampMin="0"))
	float GustFactor = 0.3f;

	/** Relámpagos por minuto (real), en promedio (0 = ninguno). */
	UPROPERTY(EditAnywhere, Category="Relámpagos", meta=(ClampMin="0"))
	float LightningPerMinute = 0.f;

	/** A qué distancia caen, km (al azar entre mínimo y máximo). Más de 15 km: sin trueno
	 *  ("refucilo"). Ejemplo: tormenta 0,5-8 km; tapado 15-30 km. */
	UPROPERTY(EditAnywhere, Category="Relámpagos")
	FVector2D LightningDistanceKm = FVector2D(3.f, 10.f);

	/** Cuánto dura este estado antes de cambiar, horas de juego (al azar entre mínimo y máximo). */
	UPROPERTY(EditAnywhere, Category="Duración")
	FVector2D DurationHours = FVector2D(3.f, 8.f);
};

UCLASS(BlueprintType)
class UWeatherSpec : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UWeatherSpec();

	/** Cómo es cada estado. */
	UPROPERTY(EditAnywhere, Category="Estados")
	TMap<EWeatherKind, FWeatherLook> Looks;

	/** Cuánto tarda en pasar de un estado a otro, minutos de juego. */
	UPROPERTY(EditAnywhere, Category="Cambios", meta=(ClampMin="1"))
	float TransitionMinutes = 40.f;

	/**
	 * De un día con lluvia, qué parte del tiempo llueve (los "días con lluvia" del SMN no llueven
	 * las 24 horas). SUPUESTO DE DISEÑO. Ejemplo: 0,35 -> en un día con lluvia, ~8 h de agua.
	 */
	UPROPERTY(EditAnywhere, Category="Cambios", meta=(ClampMin="0", ClampMax="1"))
	float RainyDayWetFraction = 0.35f;

	/** Hora de la máxima del día (la mínima es a la salida del sol). */
	UPROPERTY(EditAnywhere, Category="Temperatura", meta=(ClampMin="10", ClampMax="20"))
	float MaxTempHour = 15.f;

	/**
	 * Variación de un día a otro, °C (desvío). Cada día se aparta de lo normal un poco, y se
	 * parece al día anterior. Ejemplo: 3 -> días 3 °C más fríos o más cálidos que lo normal.
	 */
	UPROPERTY(EditAnywhere, Category="Temperatura", meta=(ClampMin="0"))
	float DailyAnomalyStdDev = 3.f;

	/** Cuánto se parece un día al anterior (0 = nada, 1 = igual). */
	UPROPERTY(EditAnywhere, Category="Temperatura", meta=(ClampMin="0", ClampMax="1"))
	float DailyAnomalyPersistence = 0.6f;
};
