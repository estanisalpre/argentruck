// WeatherSoundComponent.cpp
// Síntesis de la lluvia (ruido filtrado) y de los truenos (ruido grave con envolvente).

#include "World/WeatherSoundComponent.h"

UWeatherSoundComponent::UWeatherSoundComponent(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	NumChannels = 1;
	bAllowSpatialization = false;  // ambiente: se oye igual desde cualquier lado
}

bool UWeatherSoundComponent::Init(int32& SampleRate)
{
	SampleRateHz = static_cast<float>(SampleRate);
	return true;
}

float UWeatherSoundComponent::Random()
{
	RandomState = RandomState * 1664525u + 1013904223u;
	return static_cast<float>(RandomState >> 8) / 8388608.f - 1.f;
}

void UWeatherSoundComponent::SetRain(float Intensity, bool bMuffled)
{
	SynthCommand([this, Intensity, bMuffled]()
	{
		TargetRain = FMath::Clamp(Intensity, 0.f, 1.f);
		bMuffledTarget = bMuffled;
	});
}

void UWeatherSoundComponent::AddThunder(float DelaySeconds, float DistanceKm)
{
	SynthCommand([this, DelaySeconds, DistanceKm]()
	{
		if (Thunders.Num() >= 6)
		{
			return;  // ya hay muchos sonando
		}
		// Más cerca = más fuerte, más corto el ataque ("¡crac!") y con más agudos.
		// Ejemplo: 1 km -> fuerte y seco; 10 km -> retumbo grave y suave.
		const float Km = FMath::Max(DistanceKm, 0.3f);
		FThunder T;
		T.StartIn = FMath::Max(DelaySeconds, 0.f);
		T.Loudness = FMath::Clamp(1.2f / Km, 0.08f, 0.7f);  // de cerca, fuerte pero sin reventar
		T.Attack = FMath::Lerp(0.03f, 0.6f, FMath::Clamp(Km / 10.f, 0.f, 1.f));
		T.Cutoff = FMath::Lerp(0.06f, 0.008f, FMath::Clamp(Km / 10.f, 0.f, 1.f));
		T.Duration = FMath::Lerp(3.f, 7.f, FMath::Abs(Random()));
		Thunders.Add(T);
	});
}

int32 UWeatherSoundComponent::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	const float Dt = 1.f / SampleRateHz;
	for (int32 Index = 0; Index < NumSamples; ++Index)
	{
		// Cambios suaves (sin saltos de volumen).
		Rain += (TargetRain - Rain) * 0.00005f;
		Muffle += ((bMuffledTarget ? 1.f : 0.f) - Muffle) * 0.0002f;

		// --- Lluvia: ruido blanco por dos filtros pasabajos y uno pasaaltos. Más lluvia = más
		//     agudos ("chhh" fuerte); apagado = solo graves (golpeteo en la chapa).
		const float White = Random();
		const float Bright = FMath::Lerp(0.35f, 0.75f, Rain) * FMath::Lerp(1.f, 0.12f, Muffle);
		RainLow1 += (White - RainLow1) * Bright;
		RainLow2 += (RainLow1 - RainLow2) * Bright;
		RainHigh = 0.995f * (RainHigh + RainLow2 - RainHighIn);
		RainHighIn = RainLow2;
		// La lluvia es un "shhh" continuo: suave con llovizna (tapado) y pleno con lluvia de verdad.
		// (Las gotas sueltas sobre el piso y el golpeteo en la chapa se sacaron: sintetizados sonaban
		// mal; van con grabaciones reales.) Ejemplo: 0,1 -> ~45 % del volumen; 0,6 o más -> pleno.
		const float Continuous = 0.4f + 0.6f * FMath::SmoothStep(0.12f, 0.6f, Rain);
		float Sample = RainHigh * RainVolume * FMath::Sqrt(Rain) * Continuous * FMath::Lerp(1.f, 1.6f, Muffle);

		// --- Truenos: ruido "marrón" (grave), filtrado, con un retumbo que sube y baja.
		for (FThunder& T : Thunders)
		{
			if (T.StartIn > 0.f)
			{
				T.StartIn -= Dt;
				continue;
			}
			T.Elapsed += Dt;
			T.Brown = FMath::Clamp(T.Brown + Random() * 0.08f, -1.f, 1.f) * 0.999f;
			T.Low1 += (T.Brown - T.Low1) * T.Cutoff * 4.f;
			T.Low2 += (T.Low1 - T.Low2) * T.Cutoff * 4.f;
			// Retumbo: cada tanto cambia la fuerza (como los ecos que llegan desordenados).
			T.RollTimer -= Dt;
			if (T.RollTimer <= 0.f)
			{
				T.RollTarget = 0.4f + 0.6f * FMath::Abs(Random());
				T.RollTimer = 0.15f + 0.3f * FMath::Abs(Random());
			}
			T.Roll += (T.RollTarget - T.Roll) * 0.0005f;
			const float Env = FMath::Min(T.Elapsed / T.Attack, 1.f) * FMath::Exp(-3.f * T.Elapsed / T.Duration);
			Sample += T.Low2 * 3.f * Env * T.Roll * T.Loudness * ThunderVolume * FMath::Lerp(1.f, 0.7f, Muffle);
		}
		// Limitador suave: los picos se redondean en vez de cortarse (sin saturar).
		// Ejemplo: 0,5 -> 0,43; 2 -> 0,87; nunca pasa de 1.
		OutAudio[Index] = Sample / (1.f + FMath::Abs(Sample) * 0.35f) * 0.9f;
	}
	Thunders.RemoveAll([](const FThunder& T) { return T.StartIn <= 0.f && T.Elapsed > T.Duration * 1.5f; });
	return NumSamples;
}
