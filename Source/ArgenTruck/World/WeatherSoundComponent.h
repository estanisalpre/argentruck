// WeatherSoundComponent.h
// Sonido del tiempo sintetizado por código (provisorio, sin grabaciones): lluvia y truenos.
// - Lluvia: un "shhh" continuo (suave con llovizna, pleno con lluvia); adentro de la cabina se
//   oye apagado, como de lejos. Provisorio: va a reemplazarse por grabaciones reales.
// - Truenos: retumbo grave que llega con la demora real de la distancia (el sonido viaja a
//   343 m/s: un rayo a 3 km se oye ~9 s después) y suena más fuerte y seco cuanto más cerca.
// - Al final, un limitador suave: aunque se junten truenos y lluvia fuerte, no satura.
// Ejemplo: AddThunder(9.0, 3.0) -> dentro de 9 s, un trueno de un rayo a 3 km.
// Se oye igual desde cualquier lado (sonido ambiente, no ubicado en el mundo).

#pragma once

#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "WeatherSoundComponent.generated.h"

UCLASS(ClassGroup=(ArgenTruck), meta=(BlueprintSpawnableComponent))
class UWeatherSoundComponent : public USynthComponent
{
	GENERATED_BODY()

public:
	UWeatherSoundComponent(const FObjectInitializer& ObjectInitializer);

	/** Volumen general de la lluvia y de los truenos (0..1). */
	UPROPERTY(EditAnywhere, Category="Sonido")
	float RainVolume = 0.35f;

	UPROPERTY(EditAnywhere, Category="Sonido")
	float ThunderVolume = 0.55f;


	/** Cuánto llueve (0..1) y si se oye desde adentro de la cabina (apagado). */
	void SetRain(float Intensity, bool bMuffled);

	/** Programa un trueno. Ejemplo: AddThunder(9.0, 3.0) = rayo a 3 km, se oye en 9 s. */
	void AddThunder(float DelaySeconds, float DistanceKm);

protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;

private:
	/** Número pseudoaleatorio entre -1 y 1. */
	float Random();

	// --- Lo de abajo lo usa solo el hilo de audio ---
	float SampleRateHz = 48000.f;
	uint32 RandomState = 98765u;

	float TargetRain = 0.f;
	float Rain = 0.f;
	bool bMuffledTarget = false;
	float Muffle = 0.f;
	float RainLow1 = 0.f, RainLow2 = 0.f, RainHigh = 0.f, RainHighIn = 0.f;

	/** Un trueno en curso o por venir. */
	struct FThunder
	{
		float StartIn = 0.f;     // segundos hasta que empieza
		float Elapsed = 0.f;
		float Duration = 4.f;
		float Loudness = 1.f;
		float Attack = 0.2f;     // cerca: seco y rápido; lejos: lento
		float Cutoff = 0.02f;    // filtro (más alto = más "crac")
		float Brown = 0.f, Low1 = 0.f, Low2 = 0.f;
		float Roll = 0.f, RollTarget = 1.f, RollTimer = 0.f;
	};
	TArray<FThunder> Thunders;
};
