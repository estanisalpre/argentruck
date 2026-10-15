// TruckEngineSoundComponent.h
// Sonido de motor diésel sintetizado por código (provisorio, sin grabaciones). Cualquier camión
// lo tiene: ATruckVehicle le pasa en cada cuadro las rpm, cuánto se acelera y si el motor está
// en marcha, arrancando o apagado.
// Cómo suena: un "golpe" por cada explosión (6 cilindros a 600 rpm = 30 por segundo, el
// "tuc-tuc" del ralentí), más fuerte y más áspero cuanto más se acelera; burro de arranque al
// arrancar; se apaga suave. Se reemplazará por grabaciones reales para el juego final.

#pragma once

#include "CoreMinimal.h"
#include "Components/SynthComponent.h"
#include "Vehicles/TruckSpec.h"
#include "TruckEngineSoundComponent.generated.h"

UCLASS(ClassGroup=(ArgenTruck), meta=(BlueprintSpawnableComponent))
class UTruckEngineSoundComponent : public USynthComponent
{
	GENERATED_BODY()

public:
	UTruckEngineSoundComponent(const FObjectInitializer& ObjectInitializer);

	/** Copia los parámetros del Spec (cilindros, volumen, timbre, distancia). */
	void Configure(const FTruckEngineSoundSpec& Spec);

	/**
	 * Estado del motor para este cuadro (hilo del juego). Ejemplo: (1450 rpm, 0.8, true, false)
	 * = acelerando fuerte en marcha.
	 */
	void SetEngineState(float InRPM, float InLoad, bool bInRunning, bool bInStarting);

protected:
	virtual bool Init(int32& SampleRate) override;

	/** Genera el audio (hilo de audio): NumSamples muestras mono en OutAudio. */
	virtual int32 OnGenerateAudio(float* OutAudio, int32 NumSamples) override;

private:
	/** Número pseudoaleatorio entre -1 y 1 (rápido, para el ruido de cada explosión). */
	float Random();

	// --- Todo lo de abajo lo usa solo el hilo de audio ---
	FTruckEngineSoundSpec Params;
	float SampleRateHz = 48000.f;
	float TargetRPM = 0.f;
	float TargetLoad = 0.f;
	float TargetVolume = 0.f;
	bool bStarting = false;

	float RPM = 0.f;
	float Load = 0.f;
	float Volume = 0.f;
	float FiringPhase = 0.f;
	float StarterPhase = 0.f;
	float PulseEnvelope = 0.f;
	float LowPass1 = 0.f;
	float LowPass2 = 0.f;
	float DcInput = 0.f;
	float DcOutput = 0.f;
	int32 CurrentCylinder = 0;
	uint32 RandomState = 22222u;

	/** Cada cilindro suena un poco distinto (así no parece una máquina perfecta). */
	float CylinderGain[16] = {};
};
