// GeoReference.cpp
// Conversión de posiciones del juego a longitud/latitud (inversa de la Transversal de Mercator
// sobre el elipsoide WGS84, fórmulas de Snyder, "Map Projections: A Working Manual", USGS 1987)
// y búsqueda del mojón más cercano.

#include "Geo/GeoReference.h"
#include "EngineUtils.h"
#include "Engine/World.h"

namespace
{
	// Elipsoide WGS84 (el de GPS y OpenStreetMap).
	constexpr double SemiMajor = 6378137.0;
	constexpr double Flattening = 1.0 / 298.257223563;

	/** Distancia por el meridiano desde el ecuador hasta la latitud Phi (radianes), metros. */
	double MeridianArc(double Phi, double E2)
	{
		const double E4 = E2 * E2;
		const double E6 = E4 * E2;
		return SemiMajor * ((1.0 - E2 / 4.0 - 3.0 * E4 / 64.0 - 5.0 * E6 / 256.0) * Phi
			- (3.0 * E2 / 8.0 + 3.0 * E4 / 32.0 + 45.0 * E6 / 1024.0) * FMath::Sin(2.0 * Phi)
			+ (15.0 * E4 / 256.0 + 45.0 * E6 / 1024.0) * FMath::Sin(4.0 * Phi)
			- (35.0 * E6 / 3072.0) * FMath::Sin(6.0 * Phi));
	}
}

AGeoReference::AGeoReference()
{
	PrimaryActorTick.bCanEverTick = false;
	// Solo datos: no se ve ni choca. En el editor se ve como un ícono.
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

AGeoReference* AGeoReference::Get(const UObject* WorldContextObject)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}
	TActorIterator<AGeoReference> It(World);
	return It ? *It : nullptr;
}

FVector2D AGeoReference::WorldToLonLat(const FVector& WorldLocation) const
{
	// Mundo (cm, Unreal: Y hacia el sur) -> metros de la proyección (x este, y norte).
	const double X = WorldLocation.X / 100.0 + OriginEasting;
	const double Y = -WorldLocation.Y / 100.0 + OriginNorthing;

	const double E2 = Flattening * (2.0 - Flattening);
	const double Ep2 = E2 / (1.0 - E2);
	const double Phi0 = FMath::DegreesToRadians(Lat0);
	const double M = MeridianArc(Phi0, E2) + Y;
	const double Mu = M / (SemiMajor * (1.0 - E2 / 4.0 - 3.0 * E2 * E2 / 64.0 - 5.0 * E2 * E2 * E2 / 256.0));
	const double E1 = (1.0 - FMath::Sqrt(1.0 - E2)) / (1.0 + FMath::Sqrt(1.0 - E2));
	// Latitud "de pie" (la del punto del meridiano central con el mismo arco).
	const double Phi1 = Mu + (3.0 * E1 / 2.0 - 27.0 * FMath::Pow(E1, 3) / 32.0) * FMath::Sin(2.0 * Mu)
		+ (21.0 * E1 * E1 / 16.0 - 55.0 * FMath::Pow(E1, 4) / 32.0) * FMath::Sin(4.0 * Mu)
		+ (151.0 * FMath::Pow(E1, 3) / 96.0) * FMath::Sin(6.0 * Mu)
		+ (1097.0 * FMath::Pow(E1, 4) / 512.0) * FMath::Sin(8.0 * Mu);
	const double SinPhi1 = FMath::Sin(Phi1);
	const double CosPhi1 = FMath::Cos(Phi1);
	const double TanPhi1 = FMath::Tan(Phi1);
	const double C1 = Ep2 * CosPhi1 * CosPhi1;
	const double T1 = TanPhi1 * TanPhi1;
	const double N1 = SemiMajor / FMath::Sqrt(1.0 - E2 * SinPhi1 * SinPhi1);
	const double R1 = SemiMajor * (1.0 - E2) / FMath::Pow(1.0 - E2 * SinPhi1 * SinPhi1, 1.5);
	const double D = X / N1;
	const double Lat = Phi1 - (N1 * TanPhi1 / R1) * (D * D / 2.0
		- (5.0 + 3.0 * T1 + 10.0 * C1 - 4.0 * C1 * C1 - 9.0 * Ep2) * FMath::Pow(D, 4) / 24.0
		+ (61.0 + 90.0 * T1 + 298.0 * C1 + 45.0 * T1 * T1 - 252.0 * Ep2 - 3.0 * C1 * C1) * FMath::Pow(D, 6) / 720.0);
	const double Lon = FMath::DegreesToRadians(Lon0) + (D - (1.0 + 2.0 * T1 + C1) * FMath::Pow(D, 3) / 6.0
		+ (5.0 - 2.0 * C1 + 28.0 * T1 - 3.0 * C1 * C1 + 8.0 * Ep2 + 24.0 * T1 * T1) * FMath::Pow(D, 5) / 120.0) / CosPhi1;
	return FVector2D(FMath::RadiansToDegrees(Lon), FMath::RadiansToDegrees(Lat));
}

bool AGeoReference::FindNearestKmPost(const FVector& WorldLocation, int32& OutKm, float& OutMeters) const
{
	FString Route;
	return FindNearestRouteKm(WorldLocation, Route, OutKm, OutMeters);
}

bool AGeoReference::FindNearestRouteKm(const FVector& WorldLocation, FString& OutRoute, int32& OutKm, float& OutMeters) const
{
	if (KmPosts.IsEmpty())
	{
		return false;
	}
	const FVector2D P(WorldLocation.X / 100.0, -WorldLocation.Y / 100.0);
	double Best = TNumericLimits<double>::Max();
	for (const FGeoKmPost& Post : KmPosts)
	{
		const double Dist = FVector2D::Distance(Post.XY, P);
		if (Dist < Best)
		{
			Best = Dist;
			OutKm = Post.Km;
			OutRoute = Post.Route.IsEmpty() ? RouteRef : Post.Route;
		}
	}
	OutMeters = static_cast<float>(Best);
	return true;
}
