// ArgenTruckHUD_Player.cpp
// HUD DEL JUGADOR: moderno y limpio, con íconos dibujados (sin texturas) y sin ayuda de teclas.
//   arriba a la izquierda: el dinero (y debajo, el trabajo en curso con la flecha al objetivo);
//   arriba a la derecha: hora, fecha, clima y temperatura (y viento si es fuerte);
//   abajo a la izquierda: cansancio, hambre y sed;
//   abajo a la derecha (en el camión): velocidad, marcha, rpm, gasoil y testigos (guiños, luces, balizas...);
//   al centro: avisos con su tecla cuando hacen falta para jugar ("[F] Subir al camión").
// F1 lo oculta y lo muestra. Colores y tamaños: DA_HUDStyle (UHudStyle). Medidas pensadas a 1080 px de alto.
// Las formas (paneles redondeados, barras, íconos) se juntan como triángulos y se dibujan de una vez.

#include "UI/ArgenTruckHUD.h"
#include "UI/HudStyle.h"
#include "CanvasItem.h"
#include "Camera/PlayerCameraManager.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Characters/ArgenTruckCharacter.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Core/SaveGameSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Gameplay/Economy/FuelPump.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Jobs/DeliveryBay.h"
#include "Gameplay/Jobs/GateGuard.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Gameplay/Jobs/PayDesk.h"
#include "Gameplay/Needs/DriverNeedsComponent.h"
#include "Geo/GeoReference.h"
#include "Interaction/InteractionComponent.h"
#include "Rendering/SlateRenderer.h"
#include "Vehicles/Lights/VehicleLightsComponent.h"
#include "Vehicles/TrailerVehicle.h"
#include "Vehicles/TruckVehicle.h"
#include "World/DayNightCycle.h"
#include "World/WeatherSystem.h"

namespace
{
	/** Mismo color con otra transparencia. Ejemplo: WithAlpha(Text, 0.5) = texto a medias. */
	FLinearColor WithAlpha(FLinearColor C, float A)
	{
		C.A *= A;
		return C;
	}

	/** Distancia para leer. Ejemplo: 450 m -> "450 m"; 2800 m -> "2,8 km". */
	FString FormatDistance(double Cm)
	{
		const double M = Cm / 100.0;
		if (M < 1000.0)
		{
			return FString::Printf(TEXT("%d m"), FMath::RoundToInt(M / 10.0) * 10);
		}
		FString Km = FString::Printf(TEXT("%.1f km"), M / 1000.0);
		return Km.Replace(TEXT("."), TEXT(","));
	}

	/** Minutos:segundos que quedan del trabajo. Ejemplo: 1120 s -> "18:40"; -65 s -> "-1:05". */
	FString FormatMinutes(double Seconds)
	{
		const int32 Total = FMath::Abs(FMath::RoundToInt(Seconds));
		return FString::Printf(TEXT("%s%d:%02d"), Seconds < 0 ? TEXT("-") : TEXT(""), Total / 60, Total % 60);
	}
}

// --- Estilo y formas -----------------------------------------------------------------------------------

const UHudStyle& AArgenTruckHUD::S() const
{
	return Style ? *Style : *GetDefault<UHudStyle>();
}

void AArgenTruckHUD::FlushShapes()
{
	if (Shapes.IsEmpty() || !Canvas)
	{
		return;
	}
	FCanvasTriangleItem Item(Shapes, GWhiteTexture);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
	Shapes.Reset();
}

void AArgenTruckHUD::AddTri(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& Color)
{
	FCanvasUVTri& T = Shapes.AddDefaulted_GetRef();
	T.V0_Pos = A;
	T.V1_Pos = B;
	T.V2_Pos = C;
	T.V0_Color = T.V1_Color = T.V2_Color = Color;
}

void AArgenTruckHUD::FillRect(float X, float Y, float W, float H, const FLinearColor& Color)
{
	if (W <= 0.f || H <= 0.f)
	{
		return;
	}
	AddTri(FVector2D(X, Y), FVector2D(X + W, Y), FVector2D(X + W, Y + H), Color);
	AddTri(FVector2D(X, Y), FVector2D(X + W, Y + H), FVector2D(X, Y + H), Color);
}

void AArgenTruckHUD::FillRounded(float X, float Y, float W, float H, float Radius, const FLinearColor& Color)
{
	// Rectángulo en cruz + un cuarto de círculo en cada esquina. Ejemplo: panel de 300 x 90 con esquinas de 12.
	const float R = FMath::Min(Radius, FMath::Min(W, H) * 0.5f);
	FillRect(X + R, Y, W - 2.f * R, H, Color);
	FillRect(X, Y + R, R, H - 2.f * R, Color);
	FillRect(X + W - R, Y + R, R, H - 2.f * R, Color);
	const FVector2D Corners[4] = {FVector2D(X + R, Y + R), FVector2D(X + W - R, Y + R), FVector2D(X + W - R, Y + H - R), FVector2D(X + R, Y + H - R)};
	const float Start[4] = {180.f, 270.f, 0.f, 90.f};
	constexpr int32 Steps = 6;
	for (int32 C = 0; C < 4; ++C)
	{
		for (int32 K = 0; K < Steps; ++K)
		{
			const float A0 = FMath::DegreesToRadians(Start[C] + 90.f * K / Steps);
			const float A1 = FMath::DegreesToRadians(Start[C] + 90.f * (K + 1) / Steps);
			AddTri(Corners[C], Corners[C] + R * FVector2D(FMath::Cos(A0), FMath::Sin(A0)),
				Corners[C] + R * FVector2D(FMath::Cos(A1), FMath::Sin(A1)), Color);
		}
	}
}

void AArgenTruckHUD::FillCircle(const FVector2D& Center, float Radius, const FLinearColor& Color, int32 Segments)
{
	for (int32 K = 0; K < Segments; ++K)
	{
		const float A0 = 2.f * PI * K / Segments;
		const float A1 = 2.f * PI * (K + 1) / Segments;
		AddTri(Center, Center + Radius * FVector2D(FMath::Cos(A0), FMath::Sin(A0)), Center + Radius * FVector2D(FMath::Cos(A1), FMath::Sin(A1)), Color);
	}
}

void AArgenTruckHUD::Arc(const FVector2D& Center, float Radius, float Thickness, float FromDeg, float ToDeg, const FLinearColor& Color)
{
	// Arco grueso (0° = derecha, 90° = abajo: la Y de la pantalla crece hacia abajo).
	const int32 Steps = FMath::Max(4, FMath::CeilToInt32(FMath::Abs(ToDeg - FromDeg) / 12.f));
	const float Inner = Radius - Thickness * 0.5f, Outer = Radius + Thickness * 0.5f;
	for (int32 K = 0; K < Steps; ++K)
	{
		const float A0 = FMath::DegreesToRadians(FMath::Lerp(FromDeg, ToDeg, K / static_cast<float>(Steps)));
		const float A1 = FMath::DegreesToRadians(FMath::Lerp(FromDeg, ToDeg, (K + 1) / static_cast<float>(Steps)));
		const FVector2D D0(FMath::Cos(A0), FMath::Sin(A0)), D1(FMath::Cos(A1), FMath::Sin(A1));
		AddTri(Center + D0 * Inner, Center + D0 * Outer, Center + D1 * Outer, Color);
		AddTri(Center + D0 * Inner, Center + D1 * Outer, Center + D1 * Inner, Color);
	}
}

void AArgenTruckHUD::Line(const FVector2D& A, const FVector2D& B, float Thickness, const FLinearColor& Color)
{
	const FVector2D Dir = (B - A).GetSafeNormal();
	const FVector2D N(-Dir.Y * Thickness * 0.5f, Dir.X * Thickness * 0.5f);
	AddTri(A + N, B + N, B - N, Color);
	AddTri(A + N, B - N, A - N, Color);
	// Puntas redondeadas (para que los íconos de líneas no se vean cortados).
	FillCircle(A, Thickness * 0.5f, Color, 8);
	FillCircle(B, Thickness * 0.5f, Color, 8);
}

void AArgenTruckHUD::Bar(float X, float Y, float W, float H, float Fraction, const FLinearColor& Color)
{
	FillRounded(X, Y, W, H, H * 0.5f, FLinearColor(1.f, 1.f, 1.f, 0.1f));
	const float Fill = W * FMath::Clamp(Fraction, 0.f, 1.f);
	if (Fill > 0.5f)
	{
		FillRounded(X, Y, FMath::Max(Fill, H), H, H * 0.5f, Color);
	}
}

// --- Texto ---------------------------------------------------------------------------------------------

namespace
{
	/** Los textos chicos se agrandan un poco más (para que se lean de lejos). Ejemplo: 11 -> 13; 30 -> 30. */
	float Readable(float Size)
	{
		return Size < 16.f ? Size + (16.f - Size) * 0.5f : Size;
	}
}

int32 AArgenTruckHUD::PointSize(float Size) const
{
	// px a 1080 -> puntos de la tipografía (x 0,9). Ejemplo: 30 px en 1080p -> 27 pt; en 1440p -> 36 pt.
	return FMath::Max(1, FMath::RoundToInt(U(Readable(Size)) * 0.9f));
}

FVector2D AArgenTruckHUD::MeasureLabel(const FString& Text, float Size, bool bBold) const
{
	const UHudStyle& St = S();
	if (St.Font && FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())
	{
		const FSlateFontInfo Info(St.Font, PointSize(Size), bBold ? FName("Bold") : FName("Regular"));
		return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Info);
	}
	float W = 0.f, H = 0.f;
	const_cast<AArgenTruckHUD*>(this)->GetTextSize(Text, W, H, GEngine->GetMediumFont());
	return FVector2D(W, H);
}

FVector2D AArgenTruckHUD::Label(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, int32 Align, bool bBold)
{
	// Las formas que estaban pendientes van primero (el texto queda encima de su panel).
	FlushShapes();
	const FVector2D Measured = MeasureLabel(Text, Size, bBold);
	const float Left = Align == 1 ? X - Measured.X * 0.5f : Align == 2 ? X - Measured.X : X;
	const UHudStyle& St = S();
	if (St.Font)
	{
		// Tamaño de la tipografía en puntos (ver PointSize).
		const FSlateFontInfo Info(St.Font, PointSize(Size), bBold ? FName("Bold") : FName("Regular"));
		FCanvasTextItem Item(FVector2D(Left, Y), FText::FromString(Text), Info, Color);
		Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.45f), FVector2D(1.f, 1.f));
		Canvas->DrawItem(Item);
	}
	else
	{
		DrawText(Text, Color, Left, Y, GEngine->GetMediumFont());
	}
	return Measured;
}

void AArgenTruckHUD::Prompt(const FString& Key, const FString& Text, float CenterX, float Y, const FLinearColor& Color)
{
	// Píldora: [tecla] texto. Ejemplo: "[F] Subir al camión", centrada en CenterX.
	const UHudStyle& St = S();
	const float Size = 17.f;
	const FVector2D TextSize = MeasureLabel(Text, Size);
	const float KeyW = Key.IsEmpty() ? 0.f : FMath::Max(U(26.f), MeasureLabel(Key, 14.f, true).X + U(12.f));
	const float Gap = Key.IsEmpty() ? 0.f : U(10.f);
	const float PadX = U(14.f), H = U(38.f);
	const float W = PadX * 2.f + KeyW + Gap + TextSize.X;
	const float X = CenterX - W * 0.5f;
	FillRounded(X, Y, W, H, H * 0.5f, St.Panel);
	if (!Key.IsEmpty())
	{
		FillRounded(X + PadX, Y + U(6.f), KeyW, H - U(12.f), U(5.f), WithAlpha(St.Text, 0.92f));
		Label(Key, X + PadX + KeyW * 0.5f, Y + (H - MeasureLabel(Key, 14.f, true).Y) * 0.5f, 14.f, FLinearColor(0.05f, 0.06f, 0.07f), 1, true);
	}
	Label(Text, X + PadX + KeyW + Gap, Y + (H - TextSize.Y) * 0.5f, Size, Color);
}

// --- Íconos --------------------------------------------------------------------------------------------

void AArgenTruckHUD::Icon(EHudIcon Kind, const FVector2D& C, float Size, const FLinearColor& Color)
{
	const float R = U(Size) * 0.5f;           // medio tamaño en px
	const float T = FMath::Max(1.5f, R * 0.16f); // grosor de línea
	const FLinearColor Dim = WithAlpha(Color, 0.55f);
	auto P = [&](float X, float Y) { return C + FVector2D(X, Y) * R; };   // X, Y de -1 a 1 dentro del ícono
	switch (Kind)
	{
	case EHudIcon::Coin:
		FillCircle(C, R, Color, 24);
		FillCircle(C, R * 0.78f, WithAlpha(Color * 0.75f, 1.f), 24);
		FlushShapes();
		Label(TEXT("$"), C.X, C.Y - MeasureLabel(TEXT("$"), Size * 0.85f, true).Y * 0.5f, Size * 0.85f, FLinearColor(0.25f, 0.17f, 0.02f), 1, true);
		break;
	case EHudIcon::Clock:
	{
		Arc(C, R * 0.85f, T, 0.f, 360.f, Color);
		// Agujas de la hora del juego. Ejemplo: 14:35 -> la chica cerca del 3, la grande en el 7.
		float Hour = 10.1f;
		if (const ADayNightCycle* Clock = ADayNightCycle::Get(this))
		{
			Hour = Clock->GetHour();
		}
		const float HourDeg = FMath::Fmod(Hour, 12.f) / 12.f * 360.f - 90.f;
		const float MinDeg = FMath::Fmod(Hour, 1.f) * 360.f - 90.f;
		Line(C, C + R * 0.42f * FVector2D(FMath::Cos(FMath::DegreesToRadians(HourDeg)), FMath::Sin(FMath::DegreesToRadians(HourDeg))), T, Color);
		Line(C, C + R * 0.62f * FVector2D(FMath::Cos(FMath::DegreesToRadians(MinDeg)), FMath::Sin(FMath::DegreesToRadians(MinDeg))), T * 0.8f, Color);
		break;
	}
	case EHudIcon::Calendar:
		FillRounded(C.X - R * 0.85f, C.Y - R * 0.65f, R * 1.7f, R * 1.55f, R * 0.22f, Dim);
		FillRounded(C.X - R * 0.85f, C.Y - R * 0.65f, R * 1.7f, R * 0.45f, R * 0.22f, Color);
		Line(P(-0.45f, -0.9f), P(-0.45f, -0.55f), T, Color);
		Line(P(0.45f, -0.9f), P(0.45f, -0.55f), T, Color);
		for (int32 I = 0; I < 3; ++I)
		{
			FillCircle(P(-0.45f + 0.45f * I, 0.3f), T * 0.75f, Color, 8);
		}
		break;
	case EHudIcon::Sun:
		FillCircle(C, R * 0.42f, Color, 20);
		for (int32 I = 0; I < 8; ++I)
		{
			const float A = I * PI / 4.f;
			Line(C + R * 0.66f * FVector2D(FMath::Cos(A), FMath::Sin(A)), C + R * 0.92f * FVector2D(FMath::Cos(A), FMath::Sin(A)), T, Color);
		}
		break;
	case EHudIcon::Moon:
		// Media luna: un círculo con otro encima del color del panel.
		FillCircle(C, R * 0.75f, Color, 24);
		FillCircle(P(0.38f, -0.25f), R * 0.62f, FLinearColor(S().Panel.R, S().Panel.G, S().Panel.B, 1.f), 24);
		break;
	case EHudIcon::Cloud:
	case EHudIcon::SunCloud:
	case EHudIcon::Rain:
	case EHudIcon::Storm:
	{
		const FLinearColor CloudColor = Kind == EHudIcon::Storm ? FLinearColor(0.62f, 0.65f, 0.7f) : FLinearColor(0.88f, 0.9f, 0.93f);
		const float Lift = (Kind == EHudIcon::Rain || Kind == EHudIcon::Storm) ? -0.25f : 0.f;
		if (Kind == EHudIcon::SunCloud)
		{
			FillCircle(P(0.35f, -0.35f), R * 0.38f, FLinearColor(1.f, 0.8f, 0.25f), 16);
			for (int32 I = 0; I < 5; ++I)
			{
				const float A = -PI * 0.9f + I * PI * 0.32f;
				const FVector2D Sc = P(0.35f, -0.35f);
				Line(Sc + R * 0.5f * FVector2D(FMath::Cos(A), FMath::Sin(A)), Sc + R * 0.68f * FVector2D(FMath::Cos(A), FMath::Sin(A)), T * 0.8f, FLinearColor(1.f, 0.8f, 0.25f));
			}
		}
		FillCircle(P(-0.35f, 0.15f + Lift), R * 0.36f, CloudColor, 16);
		FillCircle(P(0.05f, -0.1f + Lift), R * 0.46f, CloudColor, 18);
		FillCircle(P(0.45f, 0.18f + Lift), R * 0.33f, CloudColor, 16);
		FillRounded(C.X - R * 0.7f, C.Y + R * (0.12f + Lift), R * 1.45f, R * 0.4f, R * 0.2f, CloudColor);
		if (Kind == EHudIcon::Rain)
		{
			const FLinearColor Blue(0.4f, 0.7f, 1.f);
			for (int32 I = 0; I < 3; ++I)
			{
				Line(P(-0.4f + 0.4f * I, 0.45f), P(-0.52f + 0.4f * I, 0.8f), T, Blue);
			}
		}
		if (Kind == EHudIcon::Storm)
		{
			const FLinearColor Bolt(1.f, 0.85f, 0.2f);
			AddTri(P(0.05f, 0.25f), P(-0.25f, 0.62f), P(0.02f, 0.6f), Bolt);
			AddTri(P(0.02f, 0.55f), P(0.25f, 0.55f), P(-0.12f, 0.98f), Bolt);
		}
		break;
	}
	case EHudIcon::Wind:
		Line(P(-0.85f, -0.35f), P(0.45f, -0.35f), T, Color);
		Arc(P(0.45f, -0.55f), R * 0.2f, T, -90.f, 90.f, Color);
		Line(P(-0.85f, 0.05f), P(0.75f, 0.05f), T, Color);
		Line(P(-0.85f, 0.45f), P(0.3f, 0.45f), T, Color);
		Arc(P(0.3f, 0.65f), R * 0.2f, T, -90.f, 90.f, Color);
		break;
	case EHudIcon::Thermometer:
		Line(P(0.f, -0.8f), P(0.f, 0.3f), T * 2.2f, Dim);
		FillCircle(P(0.f, 0.55f), R * 0.32f, Color, 16);
		Line(P(0.f, -0.2f), P(0.f, 0.4f), T * 1.2f, Color);
		break;
	case EHudIcon::Fuel:
		// Surtidor: cuerpo, ventanita y manguera.
		FillRounded(C.X - R * 0.75f, C.Y - R * 0.8f, R * 1.0f, R * 1.65f, R * 0.15f, Color);
		FillRect(C.X - R * 0.58f, C.Y - R * 0.6f, R * 0.66f, R * 0.4f, FLinearColor(0.f, 0.f, 0.f, 0.55f));
		Line(P(0.25f, -0.25f), P(0.6f, -0.05f), T, Color);
		Line(P(0.6f, -0.05f), P(0.6f, 0.55f), T, Color);
		Line(P(0.6f, 0.55f), P(0.45f, 0.7f), T, Color);
		break;
	case EHudIcon::Sleep:
	{
		// "Zz" de cansancio, una más grande que la otra.
		FlushShapes();
		const float Big = Size * 0.95f, Small = Size * 0.6f;
		Label(TEXT("Z"), C.X - R * 0.25f, C.Y - MeasureLabel(TEXT("Z"), Big, true).Y * 0.5f + R * 0.1f, Big, Color, 1, true);
		Label(TEXT("z"), C.X + R * 0.55f, C.Y - R * 0.9f, Small, Color, 1, true);
		break;
	}
	case EHudIcon::Food:
		// Tenedor y cuchillo.
		Line(P(-0.4f, -0.85f), P(-0.4f, 0.85f), T, Color);
		for (int32 I = -1; I <= 1; ++I)
		{
			Line(P(-0.4f + 0.18f * I, -0.85f), P(-0.4f + 0.18f * I, -0.35f), T * 0.7f, Color);
		}
		Line(P(0.4f, -0.85f), P(0.4f, 0.85f), T, Color);
		AddTri(P(0.4f, -0.85f), P(0.62f, -0.6f), P(0.4f, 0.05f), Color);
		break;
	case EHudIcon::Drop:
		FillCircle(P(0.f, 0.28f), R * 0.52f, Color, 20);
		AddTri(P(0.f, -0.9f), P(-0.47f, 0.08f), P(0.47f, 0.08f), Color);
		break;
	case EHudIcon::Cargo:
		FillRounded(C.X - R * 0.8f, C.Y - R * 0.6f, R * 1.6f, R * 1.3f, R * 0.12f, Color);
		Line(P(-0.8f, -0.15f), P(0.8f, -0.15f), T, FLinearColor(0.f, 0.f, 0.f, 0.45f));
		Line(P(0.f, -0.6f), P(0.f, 0.7f), T, FLinearColor(0.f, 0.f, 0.f, 0.45f));
		break;
	case EHudIcon::IndicatorLeft:
		AddTri(P(-0.9f, 0.f), P(-0.05f, -0.7f), P(-0.05f, 0.7f), Color);
		FillRect(C.X - R * 0.05f, C.Y - R * 0.3f, R * 0.85f, R * 0.6f, Color);
		break;
	case EHudIcon::IndicatorRight:
		AddTri(P(0.9f, 0.f), P(0.05f, 0.7f), P(0.05f, -0.7f), Color);
		FillRect(C.X - R * 0.8f, C.Y - R * 0.3f, R * 0.85f, R * 0.6f, Color);
		break;
	case EHudIcon::LowBeam:
	case EHudIcon::HighBeam:
	{
		// Faro en "D" con rayos: bajas, inclinados para abajo; altas, derechos.
		Arc(P(-0.3f, 0.f), R * 0.45f, T, 90.f, 270.f, Color);
		Line(P(-0.3f, -0.45f), P(-0.3f, 0.45f), T, Color);
		const float Tilt = Kind == EHudIcon::LowBeam ? 0.25f : 0.f;
		for (int32 I = -1; I <= 1; ++I)
		{
			Line(P(0.05f, 0.35f * I), P(0.85f, 0.35f * I + Tilt), T, Color);
		}
		break;
	}
	case EHudIcon::Hazard:
		Line(P(0.f, -0.8f), P(-0.85f, 0.7f), T * 1.2f, Color);
		Line(P(-0.85f, 0.7f), P(0.85f, 0.7f), T * 1.2f, Color);
		Line(P(0.85f, 0.7f), P(0.f, -0.8f), T * 1.2f, Color);
		break;
	case EHudIcon::Handbrake:
	{
		Arc(C, R * 0.85f, T, 0.f, 360.f, Color);
		FlushShapes();
		Label(TEXT("P"), C.X, C.Y - MeasureLabel(TEXT("P"), Size * 0.8f, true).Y * 0.5f, Size * 0.8f, Color, 1, true);
		break;
	}
	case EHudIcon::Wiper:
		Arc(P(0.f, 0.75f), R * 1.1f, T, 200.f, 340.f, Dim);
		Line(P(0.f, 0.75f), P(-0.55f, -0.35f), T, Color);
		break;
	case EHudIcon::Engine:
		FillRounded(C.X - R * 0.7f, C.Y - R * 0.45f, R * 1.3f, R * 0.95f, R * 0.12f, Color);
		FillRect(C.X - R * 0.4f, C.Y - R * 0.7f, R * 0.6f, R * 0.25f, Color);
		FillRect(C.X - R * 0.95f, C.Y - R * 0.15f, R * 0.25f, R * 0.4f, Color);
		FillRect(C.X + R * 0.6f, C.Y - R * 0.25f, R * 0.3f, R * 0.55f, Color);
		break;
	case EHudIcon::Arrow:
	default:
		AddTri(P(0.f, -0.9f), P(0.7f, 0.7f), P(0.f, 0.35f), Color);
		AddTri(P(0.f, -0.9f), P(0.f, 0.35f), P(-0.7f, 0.7f), Color);
		break;
	}
}

// --- El HUD del jugador --------------------------------------------------------------------------------

void AArgenTruckHUD::DrawPlayerHud(APawn* Pawn)
{
	const UHudStyle& St = S();
	const float M = U(St.Margin);
	float Bottom = 0.f;
	DrawMoneyCard(M, M, Bottom);
	DrawJobCard(M, Bottom + U(10.f), Bottom);
	DrawClockCard();
	DrawNeedsCard();
	if (const ATruckVehicle* Truck = Cast<ATruckVehicle>(Pawn))
	{
		DrawDriveCluster(Truck);
	}
	DrawPrompts(Pawn);
	FlushShapes();
}

void AArgenTruckHUD::DrawMoneyCard(float X, float Y, float& OutBottom)
{
	// Moneda + "DINERO" chiquito + el saldo grande. Ejemplo: "$2.100.000"; en rojo si es negativo.
	const UHudStyle& St = S();
	const UWalletSubsystem* Wallet = GetGameInstance() ? GetGameInstance()->GetSubsystem<UWalletSubsystem>() : nullptr;
	OutBottom = Y;
	if (!Wallet)
	{
		return;
	}
	const int64 Money = Wallet->GetMoney();
	const FString Amount = UWalletSubsystem::FormatPesos(Money).ToString();
	const FVector2D AmountSize = MeasureLabel(Amount, 28.f, true);
	const float Pad = U(14.f), IconSize = 34.f;
	const float W = Pad * 3.f + U(IconSize) + FMath::Max(AmountSize.X, MeasureLabel(TEXT("DINERO"), 11.f, true).X);
	const float H = U(64.f);
	FillRounded(X, Y, W, H, U(St.CornerRadius), St.Panel);
	Icon(EHudIcon::Coin, FVector2D(X + Pad + U(IconSize) * 0.5f, Y + H * 0.5f), IconSize, St.Money);
	const float TextX = X + Pad * 2.f + U(IconSize);
	Label(TEXT("DINERO"), TextX, Y + U(9.f), 11.f, St.TextDim, 0, true);
	Label(Amount, TextX, Y + U(22.f), 28.f, Money < 0 ? St.Danger : St.Text, 0, true);
	OutBottom = Y + H;

	// "Partida guardada": píldora chica debajo, 2 s después de cada guardado.
	if (const USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		const double SavedAt = Saves->GetLastSaveTime();
		const double Ago = GetWorld()->GetTimeSeconds() - SavedAt;
		if (SavedAt >= 0.0 && Ago < 2.0)
		{
			const FString Saved = TEXT("Partida guardada");
			const FVector2D Sz = MeasureLabel(Saved, 12.f);
			const float Fade = static_cast<float>(FMath::Clamp((2.0 - Ago) / 0.5, 0.0, 1.0));
			FillRounded(X, OutBottom + U(6.f), Sz.X + U(20.f), U(24.f), U(12.f), WithAlpha(St.Panel, Fade));
			Label(Saved, X + U(10.f), OutBottom + U(6.f) + (U(24.f) - Sz.Y) * 0.5f, 12.f, WithAlpha(St.Good, Fade));
			OutBottom += U(30.f);
		}
	}
}

void AArgenTruckHUD::DrawJobCard(float X, float Y, float& OutBottom)
{
	// Trabajo en curso: carga y tiempo, qué hay que hacer y una flecha con la distancia al objetivo.
	// Ejemplo: "Cemento en bolsas · 18 t   18:40" / "Llevá la carga a Acopio del Sur..." / "↗ Garita: 2,8 km".
	OutBottom = Y;
	const UJobSubsystem* JobSys = Jobs();
	if (!JobSys || !JobSys->HasActiveJob())
	{
		return;
	}
	const UHudStyle& St = S();
	const FActiveJob& Job = JobSys->GetActiveJob();
	FString Step;
	FString TargetName;
	FVector Target = FVector::ZeroVector;
	bool bTarget = false;
	if (Job.Stage == EJobStage::PickUp)
	{
		const ATrailerVehicle* Trailer = Job.Trailer.Get();
		const FString Kind = Trailer ? Trailer->GetKindName().ToString() : TEXT("semi");
		Step = FString::Printf(TEXT("Buscá el %s y engancharlo"), *Kind);
		if (Trailer)
		{
			Target = Trailer->GetActorLocation();
			TargetName = FString::Printf(TEXT("Tu %s"), *Kind);
			bTarget = true;
		}
	}
	else if (Job.Stage == EJobStage::InTransit && !Job.AssignedBay.IsValid())
	{
		Step = FString::Printf(TEXT("Llevá la carga a %s"), *Job.Contract.DestinationLabel.ToString());
		for (TActorIterator<AGateGuard> It(GetWorld()); It; ++It)
		{
			if (It->GetZoneId() == Job.Contract.DestinationZone)
			{
				Target = It->GetActorLocation();
				TargetName = TEXT("Garita");
				bTarget = true;
				break;
			}
		}
	}
	else if (Job.Stage == EJobStage::InTransit)
	{
		Step = FString::Printf(TEXT("Estacioná en la %s y desenganchá"), *Job.AssignedBay->GetBayLabel().ToString());
	}
	else
	{
		Step = FString::Printf(TEXT("Carga entregada: cobrá en la caja de %s"), *Job.Contract.DestinationLabel.ToString());
		for (TActorIterator<APayDesk> It(GetWorld()); It; ++It)
		{
			if (It->GetZoneId() == Job.Contract.DestinationZone)
			{
				Target = It->GetActorLocation();
				TargetName = TEXT("Caja");
				bTarget = true;
				break;
			}
		}
	}
	const double Left = JobSys->GetSecondsLeft(GetWorld()->GetTimeSeconds());
	const FString Title = FString::Printf(TEXT("%s · %d t"), *Job.Contract.Cargo.ToString(), FMath::RoundToInt(Job.Contract.WeightKg / 1000.f));
	const FString Time = FormatMinutes(Left);
	const float Pad = U(14.f);
	const float W = FMath::Max(U(300.f), Pad * 3.f + U(22.f) + FMath::Max(MeasureLabel(Title, 16.f, true).X + MeasureLabel(Time, 16.f, true).X + U(20.f),
		MeasureLabel(Step, 13.f).X));
	const float H = U(bTarget ? 92.f : 66.f);
	FillRounded(X, Y, W, H, U(S().CornerRadius), St.Panel);
	Icon(EHudIcon::Cargo, FVector2D(X + Pad + U(11.f), Y + U(20.f)), 22.f, St.Accent);
	const float TextX = X + Pad * 2.f + U(22.f);
	Label(Title, TextX, Y + U(10.f), 16.f, St.Text, 0, true);
	Label(Time, X + W - Pad, Y + U(10.f), 16.f, Left >= 0 ? St.Good : St.Danger, 2, true);
	Label(Step, TextX, Y + U(36.f), 13.f, St.TextDim);
	if (bTarget && PlayerOwner && PlayerOwner->PlayerCameraManager)
	{
		// Flecha hacia el objetivo, respecto de hacia dónde mira la cámara (arriba = adelante).
		const FVector ToTarget = Target - PlayerOwner->PlayerCameraManager->GetCameraLocation();
		const float CamYaw = PlayerOwner->PlayerCameraManager->GetCameraRotation().Yaw;
		const float Rel = FMath::DegreesToRadians(FRotator::NormalizeAxis(ToTarget.Rotation().Yaw - CamYaw));
		const FVector2D Center(X + Pad + U(11.f), Y + U(70.f));
		const float R = U(10.f);
		auto Rot = [&](float Px, float Py) { return Center + FVector2D(Px * FMath::Cos(Rel) - Py * FMath::Sin(Rel), Px * FMath::Sin(Rel) + Py * FMath::Cos(Rel)) * R; };
		AddTri(Rot(0.f, -1.f), Rot(0.75f, 0.8f), Rot(0.f, 0.4f), St.Accent);
		AddTri(Rot(0.f, -1.f), Rot(0.f, 0.4f), Rot(-0.75f, 0.8f), St.Accent);
		Label(FString::Printf(TEXT("%s · %s"), *TargetName, *FormatDistance(ToTarget.Size2D())), TextX, Y + U(61.f), 14.f, St.Text);
	}
	OutBottom = Y + H;
}

void AArgenTruckHUD::DrawClockCard()
{
	// Arriba a la derecha: [reloj] 14:35 Atardecer / [calendario] Jueves 15 de enero de 2026 · Verano /
	// [clima] Nublado · 27 °C   [viento] 65 km/h (solo si pasa de 30).
	const ADayNightCycle* Clock = ADayNightCycle::Get(this);
	if (!Clock)
	{
		return;
	}
	const UHudStyle& St = S();
	const AWeatherSystem* Weather = AWeatherSystem::Get(this);
	const FString Time = Clock->GetClockText().ToString();
	const FString Phase = ADayNightCycle::GetPhaseText(Clock->GetPhase()).ToString();
	const FString Date = FString::Printf(TEXT("%s · %s"), *Clock->GetDateText().ToString(), *ADayNightCycle::GetSeasonText(Clock->GetSeason()).ToString());
	FString WeatherLine;
	EHudIcon WeatherIcon = EHudIcon::Sun;
	const bool bNight = Clock->GetPhase() == EDayPhase::Night;
	float Wind = 0.f;
	if (Weather)
	{
		WeatherLine = FString::Printf(TEXT("%s · %d °C"), *AWeatherSystem::GetWeatherText(Weather->GetWeather()).ToString(), FMath::RoundToInt(Weather->GetTemperature()));
		switch (Weather->GetWeather())
		{
		case EWeatherKind::Sunny: WeatherIcon = bNight ? EHudIcon::Moon : EHudIcon::Sun; break;
		case EWeatherKind::Cloudy: WeatherIcon = bNight ? EHudIcon::Cloud : EHudIcon::SunCloud; break;
		case EWeatherKind::Overcast: WeatherIcon = EHudIcon::Cloud; break;
		case EWeatherKind::Rain: WeatherIcon = EHudIcon::Rain; break;
		default: WeatherIcon = EHudIcon::Storm; break;
		}
		Wind = Weather->GetWindKmh();
	}
	const FString WindText = Wind > 30.f ? FString::Printf(TEXT("%d km/h"), FMath::RoundToInt(Wind)) : FString();

	const float Pad = U(14.f), IconW = U(26.f), Gap = U(10.f);
	const float Row1 = MeasureLabel(Time, 30.f, true).X + U(10.f) + MeasureLabel(Phase, 13.f).X;
	const float Row2 = MeasureLabel(Date, 13.f).X;
	const float Row3 = MeasureLabel(WeatherLine, 14.f).X + (WindText.IsEmpty() ? 0.f : U(18.f) + IconW + Gap + MeasureLabel(WindText, 14.f).X);
	const float W = Pad * 2.f + IconW + Gap + FMath::Max(Row1, FMath::Max(Row2, Row3));
	const float H = U(Weather ? 112.f : 82.f);
	const float X = Canvas->ClipX - U(St.Margin) - W;
	const float Y = U(St.Margin);
	FillRounded(X, Y, W, H, U(St.CornerRadius), St.Panel);
	const float IconX = X + Pad + IconW * 0.5f;
	const float TextX = X + Pad + IconW + Gap;
	Icon(EHudIcon::Clock, FVector2D(IconX, Y + U(28.f)), 24.f, St.Accent);
	const FVector2D TimeSize = Label(Time, TextX, Y + U(9.f), 30.f, St.Text, 0, true);
	Label(Phase, TextX + TimeSize.X + U(10.f), Y + U(22.f), 13.f, St.TextDim);
	Icon(EHudIcon::Calendar, FVector2D(IconX, Y + U(61.f)), 20.f, St.Accent);
	Label(Date, TextX, Y + U(52.f), 13.f, St.TextDim);
	if (Weather)
	{
		Icon(WeatherIcon, FVector2D(IconX, Y + U(91.f)), 26.f, FLinearColor(1.f, 0.8f, 0.25f));
		const FVector2D WSize = Label(WeatherLine, TextX, Y + U(81.f), 14.f, St.Text);
		if (!WindText.IsEmpty())
		{
			const float WindX = TextX + WSize.X + U(18.f);
			Icon(EHudIcon::Wind, FVector2D(WindX + IconW * 0.5f, Y + U(91.f)), 20.f, Wind > 60.f ? St.Warning : St.TextDim);
			Label(WindText, WindX + IconW + Gap * 0.5f, Y + U(81.f), 14.f, Wind > 60.f ? St.Warning : St.Text);
		}
	}
}

void AArgenTruckHUD::DrawNeedsCard()
{
	// Abajo a la izquierda: [Zz] cansancio, [cubiertos] hambre, [gota] sed, con barras.
	// Blancas; naranjas desde el aviso de DA_DriverNeeds; rojas desde NeedDanger.
	const UDriverNeedsComponent* Needs = GetDriverNeeds();
	if (!Needs)
	{
		return;
	}
	const UHudStyle& St = S();
	const float Warning = Needs->GetWarningLevel();
	struct FRow { EHudIcon Icon; const TCHAR* Name; float Value; };
	const FRow Rows[] = {{EHudIcon::Sleep, TEXT("Cansancio"), Needs->GetFatigue()}, {EHudIcon::Food, TEXT("Hambre"), Needs->GetHunger()},
		{EHudIcon::Drop, TEXT("Sed"), Needs->GetThirst()}};
	const float Pad = U(14.f), RowH = U(30.f), BarW = U(150.f);
	const float LabelW = MeasureLabel(TEXT("Cansancio"), 13.f).X;
	const float W = Pad * 2.f + U(22.f) + U(10.f) + LabelW + U(10.f) + BarW + U(10.f) + MeasureLabel(TEXT("100 %"), 12.f).X;
	const float H = Pad * 2.f + RowH * 3.f - U(6.f);
	const float X = U(St.Margin);
	const float Y = Canvas->ClipY - U(St.Margin) - H;
	FillRounded(X, Y, W, H, U(St.CornerRadius), St.Panel);
	float RowY = Y + Pad;
	for (const FRow& Row : Rows)
	{
		const FLinearColor Color = Row.Value >= St.NeedDanger ? St.Danger : Row.Value >= Warning ? St.Warning : St.Text;
		const float CenterY = RowY + RowH * 0.4f;
		Icon(Row.Icon, FVector2D(X + Pad + U(11.f), CenterY), 20.f, Row.Value >= Warning ? Color : St.Accent);
		const float LabelX = X + Pad + U(32.f);
		Label(Row.Name, LabelX, CenterY - MeasureLabel(Row.Name, 13.f).Y * 0.5f, 13.f, St.TextDim);
		const float BarX = LabelX + LabelW + U(10.f);
		Bar(BarX, CenterY - U(4.f), BarW, U(8.f), Row.Value / 100.f, Row.Value >= Warning ? Color : St.Accent);
		Label(FString::Printf(TEXT("%d %%"), FMath::RoundToInt(Row.Value)), BarX + BarW + U(10.f), CenterY - MeasureLabel(TEXT("0"), 12.f).Y * 0.5f, 12.f, Color);
		RowY += RowH;
	}
}

void AArgenTruckHUD::DrawDriveCluster(const ATruckVehicle* Truck)
{
	// Abajo a la derecha: velocidad grande, marcha, barra de rpm, gasoil y testigos encima.
	// Ejemplo: "87 km/h  [6]  ▮▮▮▮▮▮▮▮▯▯  1450 rpm   [surtidor] ▮▮▮▯ 152 L".
	const UChaosWheeledVehicleMovementComponent* Movement = Truck->GetWheeledMovement();
	if (!Movement)
	{
		return;
	}
	const UHudStyle& St = S();
	const float W = U(340.f), H = U(150.f), Pad = U(18.f);
	const float X = Canvas->ClipX - U(St.Margin) - W;
	const float Y = Canvas->ClipY - U(St.Margin) - H;
	FillRounded(X, Y, W, H, U(St.CornerRadius), St.Panel);

	// Velocidad y marcha.
	const int32 Kmh = FMath::Abs(FMath::RoundToInt(Movement->GetForwardSpeed() * 0.036f));
	const FString Speed = FString::FromInt(Kmh);
	const FVector2D SpeedSize = Label(Speed, X + Pad, Y + U(6.f), 58.f, St.Text, 0, true);
	Label(TEXT("km/h"), X + Pad + SpeedSize.X + U(8.f), Y + U(44.f), 14.f, St.TextDim);
	const int32 Gear = Movement->GetCurrentGear();
	const FString GearText = Gear < 0 ? TEXT("R") : Gear == 0 ? TEXT("N") : FString::FromInt(Gear);
	const float GearSize = U(54.f);
	const float GearX = X + W - Pad - GearSize, GearY = Y + U(14.f);
	FillRounded(GearX, GearY, GearSize, GearSize, U(10.f), St.Accent);
	FillRounded(GearX + U(2.5f), GearY + U(2.5f), GearSize - U(5.f), GearSize - U(5.f), U(8.f), FLinearColor(0.02f, 0.03f, 0.04f, 0.95f));
	Label(GearText, GearX + GearSize * 0.5f, GearY + (GearSize - MeasureLabel(GearText, 30.f, true).Y) * 0.5f, 30.f,
		Gear < 0 ? St.Warning : St.Text, 1, true);

	// Rpm: barra de segmentos (verde-celeste, naranja desde RpmWarning, rojo desde RpmDanger) y el número.
	const float Rpm = Truck->GetDisplayedRPM();
	const float MaxRpm = FMath::Max(Movement->GetEngineMaxRotationSpeed(), 1000.f);
	const float RpmFraction = FMath::Clamp(Rpm / MaxRpm, 0.f, 1.f);
	constexpr int32 Segments = 26;
	const float BarY = Y + U(84.f), BarH = U(9.f), BarW = W - Pad * 2.f - U(78.f);
	const float SegW = BarW / Segments;
	for (int32 I = 0; I < Segments; ++I)
	{
		const float At = (I + 0.5f) / Segments;
		const FLinearColor On = At >= St.RpmDanger ? St.Danger : At >= St.RpmWarning ? St.Warning : St.Accent;
		FillRounded(X + Pad + I * SegW, BarY, SegW - U(2.f), BarH, U(2.f), At <= RpmFraction ? On : FLinearColor(1.f, 1.f, 1.f, 0.08f));
	}
	Label(FString::Printf(TEXT("%d rpm"), FMath::RoundToInt(Rpm / 10.f) * 10), X + W - Pad, BarY - U(4.f), 13.f, St.TextDim, 2);

	// Gasoil: surtidor + barra + litros; en reserva naranja; casi vacío, rojo.
	const float Fuel = Truck->GetFuelLiters();
	const float FuelFraction = Fuel / FMath::Max(Truck->GetFuelCapacity(), 1.f);
	const FLinearColor FuelColor = FuelFraction < 0.05f ? St.Danger : Truck->IsFuelInReserve() ? St.Warning : St.Good;
	const float FuelY = Y + U(116.f);
	Icon(EHudIcon::Fuel, FVector2D(X + Pad + U(10.f), FuelY + U(6.f)), 20.f, FuelColor);
	Bar(X + Pad + U(28.f), FuelY + U(2.f), BarW - U(28.f), U(8.f), FuelFraction, FuelColor);
	Label(FString::Printf(TEXT("%d L"), FMath::RoundToInt(Fuel)), X + W - Pad, FuelY - U(4.f), 13.f, Truck->IsFuelInReserve() ? FuelColor : St.TextDim, 2);

	// Testigos (solo los prendidos), en una tira encima del tablero: guiños, luces, balizas, limpia, freno.
	TArray<TPair<EHudIcon, FLinearColor>> Lamps;
	bool bLeft = false, bRight = false;
	if (const UVehicleLightsComponent* Lights = Truck->GetLights())
	{
		const bool bBlink = Lights->IsBlinkOn();
		const bool bHazards = Lights->AreHazardsOn();
		bLeft = bBlink && (bHazards || Lights->GetIndicator() == EIndicatorState::Left);
		bRight = bBlink && (bHazards || Lights->GetIndicator() == EIndicatorState::Right);
		if (Lights->IsHighBeamOn())
		{
			Lamps.Add({EHudIcon::HighBeam, St.HighBeam});
		}
		else if (Lights->GetHeadlightMode() == EHeadlightMode::Low || Lights->GetHeadlightMode() == EHeadlightMode::High)
		{
			Lamps.Add({EHudIcon::LowBeam, St.Good});
		}
		if (bHazards)
		{
			Lamps.Add({EHudIcon::Hazard, St.Danger});
		}
		if (Lights->GetWiperMode() != EWiperMode::Off)
		{
			Lamps.Add({EHudIcon::Wiper, St.Text});
		}
	}
	if (Truck->IsHandbrakeOn())
	{
		Lamps.Add({EHudIcon::Handbrake, St.Danger});
	}
	if (Truck->GetCoupledTrailer())
	{
		Lamps.Add({EHudIcon::Cargo, St.Accent});
	}
	if (Truck->GetEngineState() != ETruckEngineState::Running)
	{
		Lamps.Add({EHudIcon::Engine, Truck->GetEngineState() == ETruckEngineState::Starting ? St.Warning : St.Danger});
	}
	const float StripH = U(36.f), Cell = U(32.f);
	const float StripY = Y - StripH - U(8.f);
	if (Lamps.Num() || bLeft || bRight)
	{
		FillRounded(X, StripY, W, StripH, StripH * 0.5f, St.Panel);
		if (bLeft)
		{
			Icon(EHudIcon::IndicatorLeft, FVector2D(X + Pad + U(8.f), StripY + StripH * 0.5f), 20.f, St.Good);
		}
		if (bRight)
		{
			Icon(EHudIcon::IndicatorRight, FVector2D(X + W - Pad - U(8.f), StripY + StripH * 0.5f), 20.f, St.Good);
		}
		const float StartX = X + W * 0.5f - Cell * Lamps.Num() * 0.5f;
		for (int32 I = 0; I < Lamps.Num(); ++I)
		{
			Icon(Lamps[I].Key, FVector2D(StartX + Cell * (I + 0.5f), StripY + StripH * 0.5f), 22.f, Lamps[I].Value);
		}
	}
}

void AArgenTruckHUD::DrawPrompts(APawn* Pawn)
{
	// Avisos que hacen falta para jugar (con su tecla). Ejemplo: "[F] Subir al camión", "[J] Enganchar".
	const UHudStyle& St = S();
	const float CenterX = Canvas->ClipX * 0.5f, CenterY = Canvas->ClipY * 0.5f;
	if (const AArgenTruckCharacter* Character = Cast<AArgenTruckCharacter>(Pawn))
	{
		// Punto de mira: puntito claro con borde oscuro.
		FillCircle(FVector2D(CenterX, CenterY), U(3.5f), FLinearColor(0.f, 0.f, 0.f, 0.5f), 12);
		FillCircle(FVector2D(CenterX, CenterY), U(2.2f), WithAlpha(St.Text, 0.9f), 12);
		const UInteractionComponent* Interaction = Character->GetInteractionComponent();
		if (Interaction && Interaction->HasFocus())
		{
			Prompt(TEXT("F"), Interaction->GetFocusedText().ToString(), CenterX, CenterY + U(28.f), St.Text);
		}
	}
	else if (const ATruckVehicle* Truck = Cast<ATruckVehicle>(Pawn))
	{
		if (Truck->GetEngineState() == ETruckEngineState::Off)
		{
			Prompt(TEXT("E"), TEXT("Arrancar el motor"), CenterX, Canvas->ClipY - U(St.Margin) - U(40.f), St.Text);
		}
		if (Truck->GetCouplingCandidate())
		{
			Prompt(TEXT("J"), TEXT("Enganchar"), CenterX, CenterY + U(40.f), St.Money);
		}
		else if (Truck->GetCoupledTrailer() && Jobs() && Jobs()->IsJobTrailerParkedInBay())
		{
			Prompt(TEXT("J"), TEXT("Bien estacionado: desenganchar"), CenterX, CenterY + U(40.f), St.Good);
		}
	}

	// Carga de gasoil en curso. Ejemplo: "Cargando gasoil  245 / 400 L  ·  $187.500".
	for (TActorIterator<AFuelPump> It(GetWorld()); It; ++It)
	{
		const ATruckVehicle* Filling = It->GetFillingTruck();
		if (It->IsFilling() && Filling)
		{
			Prompt(FString(), FString::Printf(TEXT("Cargando gasoil  %d / %d L  ·  %s"), FMath::RoundToInt(Filling->GetFuelLiters()),
				FMath::RoundToInt(Filling->GetFuelCapacity()), *UWalletSubsystem::FormatPesos(It->GetCharged()).ToString()),
				CenterX, Canvas->ClipY - U(St.Margin) - U(90.f), St.Money);
		}
	}

	// Cámara libre (Alt): dónde se está. Ejemplo: "Cámara libre · 400 km/h · RN 8, km 112".
	if (const AArgenTruckPlayerController* FreePC = Cast<AArgenTruckPlayerController>(PlayerOwner); FreePC && FreePC->IsFreeCamera())
	{
		FString Line = FString::Printf(TEXT("Cámara libre · %.0f km/h"), FreePC->GetFreeCameraSpeedKmh());
		int32 Km = 0;
		float Meters = 0.f;
		FString Route;
		if (const AGeoReference* Geo = AGeoReference::Get(this); Geo && Geo->FindNearestRouteKm(FreePC->GetFreeCameraLocation(), Route, Km, Meters) && Meters < 3000.f)
		{
			Line += FString::Printf(TEXT(" · %s, km %d"), *Route, Km);
		}
		Prompt(FString(), Line, CenterX, U(St.Margin) + U(28.f), St.Money);
	}

	// Avisos breves (p. ej. "No hay lugar para bajar").
	if (const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner))
	{
		FText Message;
		if (PC->GetActiveMessage(Message))
		{
			Prompt(FString(), Message.ToString(), CenterX, CenterY + U(90.f), St.Money);
		}
	}
}
