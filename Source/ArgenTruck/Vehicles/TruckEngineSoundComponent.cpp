// TruckEngineSoundComponent.cpp
// Síntesis del sonido del motor: tren de explosiones + ruido + filtro según la carga.

#include "Vehicles/TruckEngineSoundComponent.h"

UTruckEngineSoundComponent::UTruckEngineSoundComponent(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	NumChannels = 1;  // mono: Unreal lo ubica en 3D

	// Sonido en 3D: se oye desde la posición del motor y se apaga con la distancia.
	bAllowSpatialization = true;
	bOverrideAttenuation = true;
	AttenuationOverrides.bAttenuate = true;
	AttenuationOverrides.bSpatialize = true;
	AttenuationOverrides.FalloffDistance = 6000.f;
}

void UTruckEngineSoundComponent::Configure(const FTruckEngineSoundSpec& Spec)
{
	AttenuationOverrides.FalloffDistance = Spec.FalloffDistance;
	SynthCommand([this, Spec]()
	{
		Params = Spec;
		Params.Cylinders = FMath::Clamp(Spec.Cylinders, 1, 16);
		for (int32 Index = 0; Index < 16; ++Index)
		{
			CylinderGain[Index] = 0.85f + 0.3f * FMath::Abs(Random());
		}
	});
}

void UTruckEngineSoundComponent::SetEngineState(float InRPM, float InLoad, bool bInRunning, bool bInStarting)
{
	SynthCommand([this, InRPM, InLoad, bInRunning, bInStarting]()
	{
		bStarting = bInStarting;
		TargetRPM = bInStarting ? 180.f : InRPM;  // el burro de arranque gira el motor a ~180 rpm
		TargetLoad = FMath::Clamp(InLoad, 0.f, 1.f);
		if (bInRunning)
		{
			TargetVolume = Params.Volume * FMath::Lerp(Params.IdleVolume, 1.f, TargetLoad);
		}
		else if (bInStarting)
		{
			TargetVolume = Params.Volume * Params.IdleVolume;
		}
		else
		{
			TargetVolume = 0.f;  // apagado: se desvanece (el motor "se para")
		}
	});
}

bool UTruckEngineSoundComponent::Init(int32& SampleRate)
{
	SampleRateHz = static_cast<float>(SampleRate);
	for (int32 Index = 0; Index < 16; ++Index)
	{
		CylinderGain[Index] = 0.85f + 0.3f * FMath::Abs(Random());
	}
	return true;
}

float UTruckEngineSoundComponent::Random()
{
	RandomState = RandomState * 1664525u + 1013904223u;
	return static_cast<float>(RandomState >> 8) / 8388608.f - 1.f;
}

int32 UTruckEngineSoundComponent::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	const float Dt = 1.f / SampleRateHz;
	// Suavizado de parámetros: rpm y volumen no saltan de golpe entre cuadros.
	const float RpmSmoothing = 1.f - FMath::Exp(-Dt / 0.06f);
	const float VolumeSmoothing = 1.f - FMath::Exp(-Dt / (TargetVolume > Volume ? 0.05f : 0.35f));

	for (int32 Sample = 0; Sample < NumSamples; ++Sample)
	{
		RPM += (TargetRPM - RPM) * RpmSmoothing;
		Load += (TargetLoad - Load) * RpmSmoothing;
		Volume += (TargetVolume - Volume) * VolumeSmoothing;

		// Explosiones: motor de 4 tiempos = cilindros/2 explosiones por vuelta.
		const float FiringHz = FMath::Max(RPM, 1.f) / 60.f * Params.Cylinders * 0.5f;
		FiringPhase += FiringHz * Dt;
		if (FiringPhase >= 1.f)
		{
			FiringPhase -= 1.f;
			PulseEnvelope = CylinderGain[CurrentCylinder] * (0.9f + 0.1f * Random());
			CurrentCylinder = (CurrentCylinder + 1) % Params.Cylinders;
		}
		// Cada golpe se apaga antes del siguiente (más rápido a más rpm).
		PulseEnvelope *= FMath::Exp(-Dt * FiringHz * 4.f);

		// Golpe = parte "sorda" (presión) + ruido (combustión), más ruido cuanto más carga.
		const float Noise = Random();
		float Raw = PulseEnvelope * (0.55f + (0.35f + 0.4f * Load) * Noise);

		// Burro de arranque: zumbido agudo mientras arranca.
		if (bStarting)
		{
			StarterPhase += 140.f * Dt;
			StarterPhase -= FMath::FloorToFloat(StarterPhase);
			Raw += Params.StarterVolume * 0.35f * (StarterPhase < 0.5f ? 1.f : -1.f);
		}

		// Timbre: filtro pasa-bajos que se abre al acelerar (sordo en ralentí, áspero a fondo).
		const float RpmFraction = FMath::Clamp(RPM / 2200.f, 0.f, 1.f);
		const float CutoffHz = FMath::Lerp(Params.DullToneHz, Params.BrightToneHz, 0.7f * Load + 0.3f * RpmFraction);
		const float Alpha = 1.f - FMath::Exp(-2.f * PI * CutoffHz * Dt);
		LowPass1 += Alpha * (Raw - LowPass1);
		LowPass2 += Alpha * (LowPass1 - LowPass2);

		// Sin componente continua (evita "golpes" en los parlantes) y saturación suave.
		DcOutput = LowPass2 - DcInput + 0.995f * DcOutput;
		DcInput = LowPass2;
		OutAudio[Sample] = FMath::Tanh(DcOutput * 2.5f) * Volume;
	}
	return NumSamples;
}
