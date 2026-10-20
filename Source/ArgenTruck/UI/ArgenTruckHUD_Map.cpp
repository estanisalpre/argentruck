// ArgenTruckHUD_Map.cpp
// El MAPA DE LA ARGENTINA (tecla M, D-041): país con Malvinas, provincias, rutas nacionales,
// ciudades y "Estás acá". Se dibuja con Canvas (provisorio, como el resto del HUD).
//
// Cómo se ve:
//   - Sin zoom, el país entero. La rueda acerca (hasta GeoSettings.MaxZoom) yendo hacia donde
//     está el jugador; el mouse corre el mapa.
//   - Rótulos según el zoom: capitales y ciudades grandes siempre; más ciudades al acercar;
//     pueblos de cerca.
//   - Marcador amarillo con la flecha hacia donde se mira y un cartel: "Estás en: RN 8, km 112 -
//     Buenos Aires - a 3 km de San Antonio de Areco".
//   - En un mapa sin ubicación real (L_Proto_Depot) avisa que es el mapa de pruebas.
// Proyección de dibujo: longitud x cos(38°), latitud (simple y parecida a los mapas escolares).

#include "UI/ArgenTruckHUD.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Geo/CountryMapData.h"
#include "Geo/GeoReference.h"
#include "Geo/GeoSettings.h"

namespace
{
	// Encuadre de "todo el país" (sin zoom): grados de longitud y latitud.
	constexpr double FitWest = -74.5;
	constexpr double FitEast = -53.0;
	constexpr double FitNorth = -21.5;
	constexpr double FitSouth = -55.5;
	const double CosRef = FMath::Cos(FMath::DegreesToRadians(38.0));

	// Colores (lineales: se ven más claros que el número).
	const FLinearColor Sea(0.012f, 0.03f, 0.06f, 0.96f);
	const FLinearColor Land(0.62f, 0.55f, 0.38f);
	const FLinearColor ProvinceLine(0.16f, 0.13f, 0.09f, 0.9f);
	const FLinearColor CoastLine(0.05f, 0.04f, 0.03f);
	const FLinearColor RouteColor(0.55f, 0.04f, 0.02f, 0.9f);
	const FLinearColor MyRouteColor(1.f, 0.45f, 0.f);
	const FLinearColor CityColor(0.02f, 0.02f, 0.02f);
	const FLinearColor Marker(1.f, 0.85f, 0.f);

	/** Cómo se pasa de longitud/latitud a pantalla con el centro y la escala del momento. */
	struct FMapView
	{
		FVector2D ScreenCenter;
		FVector2D Center;      // lon/lat del centro de la pantalla
		double PixelsPerDeg = 1.0;

		FVector2D ToScreen(const FVector2D& LonLat) const
		{
			return ScreenCenter + FVector2D((LonLat.X - Center.X) * CosRef, -(LonLat.Y - Center.Y)) * PixelsPerDeg;
		}
	};

	/** Kilómetros "lindos" para la escala. Ejemplo: 137 km de ancho disponible -> 100 km. */
	double NiceKm(double MaxKm)
	{
		static const double Steps[] = {1, 2, 5, 10, 20, 50, 100, 200, 500, 1000};
		double Best = 1;
		for (double Step : Steps)
		{
			if (Step <= MaxKm)
			{
				Best = Step;
			}
		}
		return Best;
	}
}

void AArgenTruckHUD::DrawCountryMap()
{
	const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	if (!PC)
	{
		return;
	}
	// Aparece y se va con un fundido corto (0,2 s).
	const float DeltaSeconds = GetWorld()->GetDeltaSeconds();
	MapFade = FMath::Clamp(MapFade + (PC->IsMapOpen() ? 1.f : -1.f) * DeltaSeconds / 0.2f, 0.f, 1.f);
	if (MapFade <= 0.f)
	{
		MapZoomShown = 1.f;
		MapPanShown = FVector2D::ZeroVector;
		return;
	}
	if (!CountryMap)
	{
		const UGeoSettings* Settings = UGeoSettings::Get();
		CountryMap = Settings ? Settings->CountryMap.LoadSynchronous() : nullptr;
	}
	UFont* Font = GEngine->GetMediumFont();
	if (!CountryMap)
	{
		DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "NoMapData", "Falta el mapa (DA_CountryMap): correr setup_country_map.py"), Canvas->ClipY * 0.5f, FLinearColor::White);
		return;
	}
	MapZoomShown = FMath::FInterpTo(MapZoomShown, PC->GetMapZoom(), DeltaSeconds, 10.f);
	MapPanShown = FMath::Vector2DInterpTo(MapPanShown, PC->GetMapPan(), DeltaSeconds, 14.f);

	// --- Dónde está el jugador ---
	const AGeoReference* Geo = AGeoReference::Get(this);
	const APawn* Pawn = GetOwningPawn();
	bool bLocated = Geo && Pawn;
	FVector2D PlayerLonLat = FVector2D::ZeroVector;
	if (bLocated)
	{
		PlayerLonLat = Geo->WorldToLonLat(Pawn->GetActorLocation());
	}

	// --- Encuadre: país entero; al acercar, el centro va hacia el jugador; el mouse lo corre ---
	FMapView View;
	View.ScreenCenter = FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	const double FitPx = FMath::Min(Canvas->ClipY * 0.9 / (FitNorth - FitSouth), Canvas->ClipX * 0.9 / ((FitEast - FitWest) * CosRef));
	View.PixelsPerDeg = FitPx * MapZoomShown;
	const FVector2D CountryCenter((FitWest + FitEast) * 0.5, (FitNorth + FitSouth) * 0.5);
	const double TowardPlayer = bLocated ? FMath::Clamp((MapZoomShown - 1.0) / 2.0, 0.0, 1.0) : 0.0;
	View.Center = FMath::Lerp(CountryCenter, bLocated ? PlayerLonLat : CountryCenter, TowardPlayer)
		+ FVector2D(MapPanShown.X / CosRef, MapPanShown.Y);

	FCanvas* Draw = Canvas->Canvas;
	const float A = MapFade;
	auto Fade = [A](FLinearColor Color) { Color.A *= A; return Color; };
	const FBox2D Screen(FVector2D(-50.0, -50.0), FVector2D(Canvas->ClipX + 50.0, Canvas->ClipY + 50.0));

	// Línea con puntos lon/lat; se saltean los tramos que caen fuera de la pantalla.
	auto DrawPolyline = [&](const TArray<FVector2D>& Points, const FLinearColor& Color, float Thickness)
	{
		FBatchedElements* Lines = Draw->GetBatchedElements(FCanvas::ET_Line);
		FVector2D Prev = View.ToScreen(Points[0]);
		for (int32 Index = 1; Index < Points.Num(); ++Index)
		{
			const FVector2D Next = View.ToScreen(Points[Index]);
			if (Screen.IsInside(Prev) || Screen.IsInside(Next))
			{
				Lines->AddLine(FVector(Prev, 0.0), FVector(Next, 0.0), Color, FHitProxyId(), Thickness);
			}
			Prev = Next;
		}
	};

	// --- Mar y tierra ---
	DrawRect(Fade(Sea), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	{
		TArray<FCanvasUVTri> Tris;
		Tris.Reserve(CountryMap->LandTriangles.Num() / 3);
		const FLinearColor LandColor = Fade(Land);
		for (int32 Index = 0; Index + 2 < CountryMap->LandTriangles.Num(); Index += 3)
		{
			FCanvasUVTri Tri;
			Tri.V0_Pos = View.ToScreen(CountryMap->LandTriangles[Index]);
			Tri.V1_Pos = View.ToScreen(CountryMap->LandTriangles[Index + 1]);
			Tri.V2_Pos = View.ToScreen(CountryMap->LandTriangles[Index + 2]);
			Tri.V0_Color = Tri.V1_Color = Tri.V2_Color = LandColor;
			Tris.Add(Tri);
		}
		FCanvasTriangleItem LandItem(Tris, GWhiteTexture);
		LandItem.BlendMode = SE_BLEND_Translucent;
		Draw->DrawItem(LandItem);
	}

	// --- Provincias, costa, rutas ---
	for (const FMapProvince& Province : CountryMap->Provinces)
	{
		for (const FMapPolyline& Ring : Province.Rings)
		{
			DrawPolyline(Ring.Points, Fade(ProvinceLine), 1.f);
		}
	}
	for (const FMapPolyline& Ring : CountryMap->Country)
	{
		DrawPolyline(Ring.Points, Fade(CoastLine), 1.5f);
	}
	// La ruta "de acá" (naranja): la del mojón más cercano al jugador (en la provincia hay varias).
	FString MyRoute = Geo ? Geo->RouteRef : FString();
	if (const APawn* Me = GetOwningPawn(); Geo && Me)
	{
		int32 NearKm = 0;
		float NearMeters = 0.f;
		FString NearRoute;
		if (Geo->FindNearestRouteKm(Me->GetActorLocation(), NearRoute, NearKm, NearMeters))
		{
			MyRoute = NearRoute;
		}
	}
	const float RouteWidth = FMath::Clamp(1.f + MapZoomShown * 0.12f, 1.f, 4.f);
	for (const FMapRoute& Route : CountryMap->Routes)
	{
		const bool bMine = !MyRoute.IsEmpty() && Route.Ref == MyRoute;
		for (const FMapPolyline& Line : Route.Lines)
		{
			DrawPolyline(Line.Points, Fade(bMine ? MyRouteColor : RouteColor), bMine ? RouteWidth + 1.5f : RouteWidth);
		}
	}

	// --- Rótulos: provincias (de cerca), ciudades según el zoom, Malvinas ---
	auto Label = [&](const FString& Text, const FVector2D& Pos, const FLinearColor& Color, float Scale)
	{
		if (Screen.IsInside(Pos))
		{
			DrawText(Text, Fade(Color), Pos.X + 4.f, Pos.Y - 8.f * Scale, Font, Scale);
		}
	};
	if (MapZoomShown >= 1.8f)
	{
		for (const FMapProvince& Province : CountryMap->Provinces)
		{
			const FVector2D Pos = View.ToScreen(Province.Label);
			float W = 0.f, H = 0.f;
			GetTextSize(Province.Name.ToUpper(), W, H, Font, 0.75f);
			Label(Province.Name.ToUpper(), Pos - FVector2D(W * 0.5f + 4.f, 0.f), FLinearColor(0.1f, 0.08f, 0.05f, 0.6f), 0.75f);
		}
	}
	for (const FMapCity& City : CountryMap->Cities)
	{
		// Ejemplo: sin zoom, capitales y ciudades de más de 300.000; con x3, más de 50.000; con x8, todos.
		const bool bShow = City.bCapital || City.Population >= 300000 || (MapZoomShown >= 3.f && City.Population >= 50000)
			|| (MapZoomShown >= 8.f && City.bCity) || MapZoomShown >= 14.f;
		if (!bShow)
		{
			continue;
		}
		const FVector2D Pos = View.ToScreen(City.LonLat);
		if (!Screen.IsInside(Pos))
		{
			continue;
		}
		const float Dot = City.bCapital ? 5.f : 3.f;
		DrawRect(Fade(CityColor), Pos.X - Dot * 0.5f, Pos.Y - Dot * 0.5f, Dot, Dot);
		Label(City.Name, Pos, CityColor, City.bCapital ? 0.85f : 0.7f);
	}
	for (const FMapLabel& Extra : CountryMap->Labels)
	{
		Label(Extra.Name, View.ToScreen(Extra.LonLat), FLinearColor(0.1f, 0.08f, 0.05f), 0.8f);
	}

	// --- Jugador: punto que late y flecha hacia donde mira ---
	FString Where;
	if (bLocated)
	{
		const FVector2D Pos = View.ToScreen(PlayerLonLat);
		const float Pulse = 7.f + 3.f * FMath::Sin(GetWorld()->GetRealTimeSeconds() * 5.f);
		FBatchedElements* Lines = Draw->GetBatchedElements(FCanvas::ET_Line);
		for (int32 Index = 0; Index < 20; ++Index)
		{
			const float A0 = Index / 20.f * 2.f * PI;
			const float A1 = (Index + 1) / 20.f * 2.f * PI;
			Lines->AddLine(FVector(Pos + FVector2D(FMath::Cos(A0), FMath::Sin(A0)) * Pulse, 0.0),
				FVector(Pos + FVector2D(FMath::Cos(A1), FMath::Sin(A1)) * Pulse, 0.0), Fade(Marker), FHitProxyId(), 2.5f);
		}
		DrawRect(Fade(Marker), Pos.X - 3.f, Pos.Y - 3.f, 6.f, 6.f);
		// Flecha: el yaw de la cámara (0 = este en el mundo; Y del mundo = sur = abajo en pantalla).
		if (const APlayerCameraManager* Camera = PlayerOwner ? PlayerOwner->PlayerCameraManager.Get() : nullptr)
		{
			const double Yaw = FMath::DegreesToRadians(Camera->GetCameraRotation().Yaw);
			const FVector2D Dir(FMath::Cos(Yaw), FMath::Sin(Yaw));
			const FVector2D Tip = Pos + Dir * 22.f;
			Lines->AddLine(FVector(Pos + Dir * (Pulse + 2.f), 0.0), FVector(Tip, 0.0), Fade(Marker), FHitProxyId(), 3.f);
		}

		// Cartel: ruta y km (si está cerca de un mojón), provincia y pueblo más cercano.
		// Ejemplo: "Estás en: RN 8, km 112  -  Buenos Aires  -  a 3 km de San Antonio de Areco".
		TArray<FString> Parts;
		int32 Km = 0;
		float Meters = 0.f;
		FString Route;
		if (Geo->FindNearestRouteKm(Pawn->GetActorLocation(), Route, Km, Meters) && Meters < 1500.f)
		{
			Parts.Add(FString::Printf(TEXT("%s, km %d"), *Route, Km));
		}
		const FString Province = CountryMap->FindProvince(PlayerLonLat);
		if (!Province.IsEmpty())
		{
			Parts.Add(Province);
		}
		double CityKm = 0.0;
		if (const FMapCity* City = CountryMap->FindNearestCity(PlayerLonLat, CityKm))
		{
			Parts.Add(CityKm < 1.5 ? FString::Printf(TEXT("en %s"), *City->Name) : FString::Printf(TEXT("a %.0f km de %s"), CityKm, *City->Name));
		}
		Where = TEXT("Estás en: ") + FString::Join(Parts, TEXT("   -   "));
	}
	else
	{
		Where = Geo ? TEXT("Ubicación desconocida") : TEXT("Mapa de pruebas: este lugar no tiene ubicación real");
	}
	float W = 0.f, H = 0.f;
	GetTextSize(Where, W, H, Font);
	DrawRect(Fade(FLinearColor(0.f, 0.f, 0.f, 0.6f)), 20.f, 20.f, W + 30.f, H + 16.f);
	DrawText(Where, Fade(Marker), 35.f, 28.f, Font);

	// --- Escala (abajo a la izquierda). Ejemplo: barra de 100 km ---
	const double KmPerPixel = 111.32 / View.PixelsPerDeg;   // en el ecuador del dibujo (x cos 38°)
	const double BarKm = NiceKm(KmPerPixel * 180.0);
	const float BarPx = static_cast<float>(BarKm / KmPerPixel);
	const float BarY = Canvas->ClipY - 60.f;
	DrawRect(Fade(FLinearColor::White), 30.f, BarY, BarPx, 4.f);
	DrawText(FString::Printf(TEXT("%.0f km"), BarKm), Fade(FLinearColor::White), 30.f, BarY - 24.f, Font, 0.8f);

	// --- Ayuda y atribución ---
	DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "MapHelp", "[Rueda] Acercar / alejar     [Mouse] Mover     [M] Cerrar"),
		Canvas->ClipY - 34.f, Fade(FLinearColor(1.f, 1.f, 1.f, 0.85f)));
	GetTextSize(CountryMap->Attribution, W, H, Font, 0.65f);
	DrawText(CountryMap->Attribution, Fade(FLinearColor(1.f, 1.f, 1.f, 0.55f)), Canvas->ClipX - W - 20.f, Canvas->ClipY - 22.f, Font, 0.65f);
}
