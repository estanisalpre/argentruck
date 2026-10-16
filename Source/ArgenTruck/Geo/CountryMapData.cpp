// CountryMapData.cpp
// Búsquedas sobre los datos del mapa: en qué provincia está un punto y cuál es el pueblo más cercano.

#include "Geo/CountryMapData.h"

namespace
{
	/**
	 * ¿El punto está adentro del anillo? Se cuenta cuántas veces una línea horizontal desde el
	 * punto cruza los lados: impar = adentro. Ejemplo: un punto en el medio de La Pampa cruza 1 vez.
	 */
	bool IsInsideRing(const TArray<FVector2D>& Ring, const FVector2D& P)
	{
		bool bInside = false;
		for (int32 I = 0, J = Ring.Num() - 1; I < Ring.Num(); J = I++)
		{
			const FVector2D& A = Ring[I];
			const FVector2D& B = Ring[J];
			if ((A.Y > P.Y) != (B.Y > P.Y) && P.X < (B.X - A.X) * (P.Y - A.Y) / (B.Y - A.Y) + A.X)
			{
				bInside = !bInside;
			}
		}
		return bInside;
	}

	/** Distancia aproximada en km entre dos puntos lon/lat (sirve para "a 3 km de..."). */
	double ApproxKm(const FVector2D& A, const FVector2D& B)
	{
		const double CosLat = FMath::Cos(FMath::DegreesToRadians((A.Y + B.Y) * 0.5));
		const double Dx = (A.X - B.X) * 111.32 * CosLat;
		const double Dy = (A.Y - B.Y) * 110.57;
		return FMath::Sqrt(Dx * Dx + Dy * Dy);
	}
}

FString UCountryMapData::FindProvince(const FVector2D& LonLat) const
{
	for (const FMapProvince& Province : Provinces)
	{
		for (const FMapPolyline& Ring : Province.Rings)
		{
			if (IsInsideRing(Ring.Points, LonLat))
			{
				return Province.Name;
			}
		}
	}
	return FString();
}

const FMapCity* UCountryMapData::FindNearestCity(const FVector2D& LonLat, double& OutKm) const
{
	const FMapCity* Best = nullptr;
	OutKm = TNumericLimits<double>::Max();
	for (const FMapCity& City : Cities)
	{
		const double Km = ApproxKm(City.LonLat, LonLat);
		if (Km < OutKm)
		{
			OutKm = Km;
			Best = &City;
		}
	}
	return Best;
}
