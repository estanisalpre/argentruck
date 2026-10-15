// WeatherSpec.cpp
// Valores por defecto de cada estado del tiempo (se ajustan después en DA_Weather).

#include "World/WeatherSpec.h"

UWeatherSpec::UWeatherSpec()
{
	// Soleado: pocas nubes sueltas, sol pleno; la máxima sube un poco y la noche enfría más.
	FWeatherLook Sunny;
	Sunny.CloudCoverage = -0.35f; Sunny.CloudDensity = 0.006f; Sunny.SunLight = 1.f;
	Sunny.MaxTempOffset = 1.f; Sunny.MinTempOffset = -0.5f; Sunny.WindKmh = 10.f;
	Sunny.DurationHours = FVector2D(4.f, 10.f);
	Looks.Add(EWeatherKind::Sunny, Sunny);

	// Nublado: más nubes, el sol entra y sale.
	FWeatherLook Cloudy;
	Cloudy.CloudCoverage = 0.1f; Cloudy.CloudDensity = 0.012f; Cloudy.SunLight = 0.6f; Cloudy.Greyness = 0.2f;
	Cloudy.MaxTempOffset = -1.5f; Cloudy.MinTempOffset = 0.5f; Cloudy.WindKmh = 15.f;
	Cloudy.DurationHours = FVector2D(3.f, 8.f);
	Looks.Add(EWeatherKind::Cloudy, Cloudy);

	// Tapado: cielo gris cerrado, llovizna, refucilos a lo lejos.
	FWeatherLook Overcast;
	Overcast.CloudCoverage = 0.6f; Overcast.CloudDensity = 0.02f; Overcast.StormClouds = 0.5f; Overcast.SunLight = 0.3f;
	Overcast.Greyness = 0.7f; Overcast.ExposureBias = -0.3f;
	Overcast.FogDensityFactor = 1.5f; Overcast.MaxTempOffset = -4.f; Overcast.MinTempOffset = 1.5f;
	Overcast.RainIntensity = 0.1f; Overcast.WindKmh = 20.f; Overcast.DurationHours = FVector2D(2.f, 6.f);
	Overcast.LightningPerMinute = 1.f; Overcast.LightningDistanceKm = FVector2D(16.f, 30.f);  // refucilos, sin trueno
	Looks.Add(EWeatherKind::Overcast, Overcast);

	// Lluvia.
	FWeatherLook Rain;
	// De día tiene que seguir siendo de día (pedido del usuario: antes parecía de noche).
	Rain.CloudCoverage = 0.75f; Rain.CloudDensity = 0.025f; Rain.StormClouds = 0.8f; Rain.SunLight = 0.35f;
	Rain.Greyness = 0.8f; Rain.ExposureBias = -0.2f;
	Rain.FogDensityFactor = 2.5f; Rain.MaxTempOffset = -5.f; Rain.MinTempOffset = 1.f;
	Rain.RainIntensity = 0.6f; Rain.WindKmh = 25.f; Rain.DurationHours = FVector2D(1.f, 5.f);
	Rain.GustFactor = 0.4f; Rain.LightningPerMinute = 0.5f; Rain.LightningDistanceKm = FVector2D(4.f, 14.f);
	Looks.Add(EWeatherKind::Rain, Rain);

	// Tormenta: lluvia fuerte, viento y relámpagos; refresca (frente frío).
	FWeatherLook Storm;
	Storm.CloudCoverage = 0.9f; Storm.CloudDensity = 0.03f; Storm.StormClouds = 1.f; Storm.SunLight = 0.25f;
	Storm.Greyness = 0.85f; Storm.ExposureBias = -0.5f;
	Storm.FogDensityFactor = 3.f; Storm.MaxTempOffset = -6.f; Storm.MinTempOffset = -1.f;
	Storm.RainIntensity = 1.f; Storm.WindKmh = 45.f; Storm.DurationHours = FVector2D(0.5f, 2.f);
	Storm.GustFactor = 0.8f; Storm.LightningPerMinute = 5.f; Storm.LightningDistanceKm = FVector2D(0.5f, 8.f);
	Looks.Add(EWeatherKind::Storm, Storm);
}
