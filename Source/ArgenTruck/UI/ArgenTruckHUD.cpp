// ArgenTruckHUD.cpp
// Dibujo del HUD provisional: qué se muestra según se esté a pie o en el camión, el trabajo en
// curso (con flecha al objetivo) y la plata.

#include "UI/ArgenTruckHUD.h"
#include "UI/HudStyle.h"
#include "UI/Menu/FrontEndComponent.h"
#include "Vehicles/TrailerVehicle.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Characters/ArgenTruckCharacter.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Interaction/InteractionComponent.h"
#include "Vehicles/TruckVehicle.h"
#include "Gameplay/Jobs/JobBoard.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "Gameplay/Jobs/GateGuard.h"
#include "Gameplay/Jobs/PayDesk.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Economy/FuelPump.h"
#include "Gameplay/Economy/ShopCounter.h"
#include "Gameplay/Needs/DriverNeedsComponent.h"
#include "World/DayNightCycle.h"
#include "World/WeatherSystem.h"
#include "Vehicles/Lights/VehicleLightsComponent.h"
#include "Core/SaveGameSubsystem.h"
#include "Gameplay/Jobs/DeliveryBay.h"
#include "Camera/PlayerCameraManager.h"
#include "Geo/GeoReference.h"

namespace
{
	/** ArgenTruck.HudDev 1: HUD de desarrollo (todo en texto, con la ayuda de teclas) en vez del del jugador. */
	TAutoConsoleVariable<int32> CVarHudDev(TEXT("ArgenTruck.HudDev"), 0,
		TEXT("HUD de desarrollo (datos en texto y teclas): 1 = sí, 0 = HUD del jugador (normal)"));
}

void AArgenTruckHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}

	const float CenterY = Canvas->ClipY * 0.5f;
	APawn* Pawn = GetOwningPawn();
	// Escala: todo está pensado a 1080 px de alto. Ejemplo: en 1440p, x1,33.
	UiScale = Canvas->ClipY / 1080.f * S().Scale;

	// Ojos que se cierran por cansancio: primero, así el resto del HUD queda encima.
	DrawEyesClosed();

	// Durmiendo: pantalla negra con el avance de la noche, y nada más.
	// Ejemplo: "Durmiendo en la cucheta...  5 h".
	if (const AArgenTruckPlayerController* SleepPC = Cast<AArgenTruckPlayerController>(PlayerOwner); SleepPC && SleepPC->IsSleeping())
	{
		DrawRect(FLinearColor::Black, 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
		const UDriverNeedsComponent* Needs = GetDriverNeeds();
		const float Hours = (Needs ? Needs->GetSleepHours() : 8.f) * SleepPC->GetSleepProgress();
		DrawCenteredText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "Sleeping", "Durmiendo {0}...   {1} h"),
			SleepPC->IsSleepingAtHotel() ? NSLOCTEXT("ArgenTruckHUD", "SleepHotel", "en el hotel") : NSLOCTEXT("ArgenTruckHUD", "SleepBunk", "en la cucheta"),
			FText::AsNumber(FMath::FloorToInt(Hours))), CenterY, FLinearColor(1.f, 1.f, 1.f, 0.8f));
		return;
	}

	// Con el menú, la pantalla inicial o la de carga encima, no se dibuja nada del HUD.
	const AArgenTruckPlayerController* OwnerPC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	if (OwnerPC && OwnerPC->FrontEnd && OwnerPC->FrontEnd->IsCoveringGame())
	{
		return;
	}
	// El HUD de desarrollo (ArgenTruck.HudDev 1) reemplaza al del jugador; el del jugador se oculta con F1.
	if (CVarHudDev.GetValueOnGameThread() > 0)
	{
		DrawDevHud(Pawn);
	}
	else if (!OwnerPC || OwnerPC->IsPlayerHudVisible())
	{
		DrawPlayerHud(Pawn);
	}

	// En los dos modos: menús (tablero de trabajos y minimercado).
	DrawJobBoardMenu();
	DrawShopMenu();

	// Tabla con la carta de porte (TAB): lo último, así queda encima de todo.
	DrawClipboard();

	// Mapa de la Argentina (M): encima de todo.
	DrawCountryMap();

	// Cuadros por segundo (también sobre el mapa y la tabla).
	DrawFps();
}

void AArgenTruckHUD::DrawDevHud(APawn* Pawn)
{
	const float CenterX = Canvas->ClipX * 0.5f;
	const float CenterY = Canvas->ClipY * 0.5f;

	// A pie: punto de mira (para apuntar a la puerta) y, si hay algo usable, "[F] ...".
	if (const AArgenTruckCharacter* Character = Cast<AArgenTruckCharacter>(Pawn))
	{
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.8f), CenterX - 2.f, CenterY - 2.f, 4.f, 4.f);

		const UInteractionComponent* Interaction = Character->GetInteractionComponent();
		if (Interaction && Interaction->HasFocus())
		{
			const FText Prompt = FText::Format(NSLOCTEXT("ArgenTruckHUD", "InteractPrompt", "[F] {0}"), Interaction->GetFocusedText());
			DrawCenteredText(Prompt, CenterY + 24.f, FLinearColor::White);
		}
	}
	// En el camión: datos de manejo (para medir y probar) y recordatorio de teclas.
	else if (const ATruckVehicle* Truck = Cast<ATruckVehicle>(Pawn))
	{
		if (const UChaosWheeledVehicleMovementComponent* Movement = Truck->GetWheeledMovement())
		{
			// Ejemplo: "62 km/h   1480 rpm   Marcha 6   Volante -90°". Marcha R = reversa,
			// N = punto muerto (también mientras se hace un cambio); volante negativo = izquierda.
			const float SpeedKmh = Movement->GetForwardSpeed() * 0.036f;
			const int32 Gear = Movement->GetCurrentGear();
			const FText GearText = Gear < 0 ? NSLOCTEXT("ArgenTruckHUD", "GearR", "R")
				: Gear == 0 ? NSLOCTEXT("ArgenTruckHUD", "GearN", "N") : FText::AsNumber(Gear);
			const FText Telemetry = FText::Format(NSLOCTEXT("ArgenTruckHUD", "Telemetry", "{0} km/h   {1} rpm   Marcha {2}   Volante {3}°"),
				FText::AsNumber(FMath::RoundToInt(SpeedKmh)),
				FText::AsNumber(FMath::RoundToInt(Truck->GetDisplayedRPM())),
				GearText,
				FText::AsNumber(FMath::RoundToInt(Truck->GetSteeringWheelAngle())));
			DrawCenteredText(Telemetry, Canvas->ClipY - 100.f, FLinearColor::White);

			// Gasoil. Ejemplo: "Gasoil 152 / 400 L   (46 L/h)"; en reserva, naranja y "RESERVA".
			const bool bReserve = Truck->IsFuelInReserve();
			const FText Fuel = FText::Format(NSLOCTEXT("ArgenTruckHUD", "Fuel", "Gasoil {0} / {1} L   ({2} L/h){3}"),
				FText::AsNumber(FMath::RoundToInt(Truck->GetFuelLiters())), FText::AsNumber(FMath::RoundToInt(Truck->GetFuelCapacity())),
				FText::AsNumber(FMath::RoundToInt(Truck->GetFuelFlowLitersPerHour())),
				bReserve ? NSLOCTEXT("ArgenTruckHUD", "FuelReserve", "   RESERVA") : FText::GetEmpty());
			DrawCenteredText(Fuel, Canvas->ClipY - 80.f, bReserve ? FLinearColor(1.f, 0.55f, 0.1f) : FLinearColor(1.f, 1.f, 1.f, 0.8f));

			// Estado del motor cuando no está en marcha. Ejemplo: "Motor apagado - [E] Arrancar".
			if (Truck->GetEngineState() == ETruckEngineState::Off)
			{
				DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "EngineOff", "Motor apagado - [E] Arrancar"),
					Canvas->ClipY - 140.f, FLinearColor(1.f, 0.6f, 0.2f));
			}
			else if (Truck->GetEngineState() == ETruckEngineState::Starting)
			{
				DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "EngineStarting", "Arrancando..."),
					Canvas->ClipY - 140.f, FLinearColor(1.f, 0.85f, 0.2f));
			}
		}
		// Enganche: cartel amarillo cuando la quinta rueda está bajo el perno rey de un semi.
		if (Truck->GetCouplingCandidate())
		{
			DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "CouplePrompt", "[J] Enganchar"), CenterY + 40.f, FLinearColor(1.f, 0.85f, 0.f));
		}
		else if (Truck->GetCoupledTrailer() && Jobs() && Jobs()->IsJobTrailerParkedInBay())
		{
			// Semi del trabajo bien estacionado en su dársena (el piso brilla en verde).
			DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "ParkedOk", "Bien estacionado   [J] Desenganchar"), CenterY + 40.f, FLinearColor(0.3f, 1.f, 0.4f));
		}
		else if (Truck->GetCoupledTrailer())
		{
			DrawCenteredText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "Coupled", "Enganchado el {0}   [J] Desenganchar (detenido)"),
				Truck->GetCoupledTrailer()->GetKindName()),
				Canvas->ClipY - 180.f, FLinearColor(0.7f, 0.9f, 1.f, 0.8f));
		}

		// Tablero de luces. Ejemplo: "<<   Luces: Bajas   ALTAS   Limpia: Lento" (las flechas titilan
		// con el guiño; las altas, en celeste como el testigo azul del tablero).
		if (const UVehicleLightsComponent* TruckLights = Truck->GetLights())
		{
			const bool bBlink = TruckLights->IsBlinkOn();
			const EIndicatorState Side = TruckLights->GetIndicator();
			const bool bHazards = TruckLights->AreHazardsOn();
			FString Line;
			Line += (bBlink && (bHazards || Side == EIndicatorState::Left)) ? TEXT("<<   ") : TEXT("       ");
			Line += FText::Format(NSLOCTEXT("ArgenTruckHUD", "LightsLine", "Luces: {0}"),
				UVehicleLightsComponent::GetHeadlightText(TruckLights->GetHeadlightMode())).ToString();
			if (TruckLights->IsHighBeamOn())
			{
				Line += TEXT("   ALTAS");
			}
			if (bHazards)
			{
				Line += NSLOCTEXT("ArgenTruckHUD", "Hazards", "   BALIZAS").ToString();
			}
			Line += FText::Format(NSLOCTEXT("ArgenTruckHUD", "WipersLine", "   Limpia: {0}"),
				UVehicleLightsComponent::GetWiperText(TruckLights->GetWiperMode())).ToString();
			Line += (bBlink && (bHazards || Side == EIndicatorState::Right)) ? TEXT("   >>") : TEXT("       ");
			const FLinearColor Color = TruckLights->IsHighBeamOn() ? FLinearColor(0.45f, 0.75f, 1.f) : FLinearColor(1.f, 1.f, 1.f, 0.8f);
			DrawCenteredText(FText::FromString(Line), Canvas->ClipY - 120.f, Color);
		}

		DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "VehicleHelp", "[E] Motor   [W/S] Acelerar / Frenar   [A/D] Doblar   [Shift/Ctrl] Marchas   [Espacio] Freno de mano   [J] Enganche   [H] Dormir   [F] Bajar   [C] Cámara"),
			Canvas->ClipY - 60.f, FLinearColor(1.f, 1.f, 1.f, 0.7f));
		DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "LightsHelp", "[L] Luces   [K] Altas / señas   [´ / +] Guiños   [B] Balizas   [P] Limpiaparabrisas   [TAB] Carta de porte"),
			Canvas->ClipY - 40.f, FLinearColor(1.f, 1.f, 1.f, 0.6f));
	}

	// Cámara libre (Alt): velocidad, dónde se está y las teclas. Ejemplo:
	// "CÁMARA LIBRE  -  400 km/h  -  RN 8, km 112".
	if (const AArgenTruckPlayerController* FreePC = Cast<AArgenTruckPlayerController>(PlayerOwner); FreePC && FreePC->IsFreeCamera())
	{
		// Debajo de 10 km/h con un decimal (la rueda baja hasta 1 km/h). Ejemplo: "2.6 km/h".
		const float FreeKmh = FreePC->GetFreeCameraSpeedKmh();
		FString Line = FreeKmh < 10.f ? FString::Printf(TEXT("CÁMARA LIBRE  -  %.1f km/h"), FreeKmh)
		                              : FString::Printf(TEXT("CÁMARA LIBRE  -  %.0f km/h"), FreeKmh);
		int32 Km = 0;
		float Meters = 0.f;
		FString Route;
		if (const AGeoReference* Geo = AGeoReference::Get(this); Geo && Geo->FindNearestRouteKm(FreePC->GetFreeCameraLocation(), Route, Km, Meters) && Meters < 3000.f)
		{
			Line += FString::Printf(TEXT("  -  %s, km %d"), *Route, Km);
		}
		DrawCenteredText(FText::FromString(Line), 70.f, FLinearColor(1.f, 0.85f, 0.2f));
		DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "FreeCamHelp",
			"Teclado numérico: [8/2] Subir/Bajar  [5/0] Adelante/Atrás  [4/6] Izquierda/Derecha  [Rueda] Velocidad  [9] Traer el camión acá  [Alt] Salir"),
			Canvas->ClipY - 34.f, FLinearColor(1.f, 1.f, 1.f, 0.85f));
	}

	DrawJobInfo();
	DrawNeeds();

	// Carga de gasoil en curso (se ve a pie, al lado del surtidor).
	// Ejemplo: "Cargando gasoil: 245 / 400 L   +125 L   $187.500".
	for (TActorIterator<AFuelPump> It(GetWorld()); It; ++It)
	{
		const ATruckVehicle* Filling = It->GetFillingTruck();
		if (It->IsFilling() && Filling)
		{
			DrawCenteredText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "Refueling", "Cargando gasoil: {0} / {1} L   +{2} L   {3}"),
				FText::AsNumber(FMath::RoundToInt(Filling->GetFuelLiters())), FText::AsNumber(FMath::RoundToInt(Filling->GetFuelCapacity())),
				FText::AsNumber(FMath::RoundToInt(It->GetFilledLiters())), UWalletSubsystem::FormatPesos(It->GetCharged())),
				Canvas->ClipY - 120.f, FLinearColor(1.f, 0.85f, 0.2f));
		}
	}

	// Avisos breves (p. ej. "No hay lugar para bajar"), en amarillo.
	if (const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner))
	{
		FText Message;
		if (PC->GetActiveMessage(Message))
		{
			DrawCenteredText(Message, CenterY + 60.f, FLinearColor(1.f, 0.85f, 0.2f));
		}
	}
}

namespace
{
	/** ArgenTruck.FPS 0/1: muestra u oculta el contador de cuadros por segundo del HUD. */
	TAutoConsoleVariable<int32> CVarShowFps(TEXT("ArgenTruck.FPS"), 1,
		TEXT("Muestra los cuadros por segundo abajo a la derecha (1 = sí, 0 = no)"));
}

void AArgenTruckHUD::DrawFps()
{
	// Se mide igual aunque esté oculto, así al prenderlo ya muestra un número real.
	// Ejemplo: 29 cuadros en 0,5 s -> 58 FPS; si uno tardó 31 ms -> "peor 31 ms" (un tirón).
	const double Now = FPlatformTime::Seconds();
	if (FpsLastFrame > 0.0)
	{
		FpsWorstFrame = FMath::Max(FpsWorstFrame, Now - FpsLastFrame);
		++FpsFrames;
	}
	else
	{
		FpsWindowStart = Now;
	}
	FpsLastFrame = Now;
	if (Now - FpsWindowStart >= 0.5 && FpsFrames > 0)
	{
		FpsShown = static_cast<float>(FpsFrames / (Now - FpsWindowStart));
		FpsWorstMsShown = static_cast<float>(FpsWorstFrame * 1000.0);
		FpsWindowStart = Now;
		FpsFrames = 0;
		FpsWorstFrame = 0.0;
	}

	if (CVarShowFps.GetValueOnGameThread() == 0 || FpsShown <= 0.f)
	{
		return;
	}
	// Color según lo jugable: 45 o más verde, 30 a 45 blanco, 20 a 30 amarillo, menos de 20 rojo.
	const FLinearColor Color = FpsShown >= 45.f ? FLinearColor(0.4f, 1.f, 0.5f)
		: FpsShown >= 30.f ? FLinearColor::White
		: FpsShown >= 20.f ? FLinearColor(1.f, 0.85f, 0.2f) : FLinearColor(1.f, 0.3f, 0.25f);
	FNumberFormattingOptions OneDecimal;
	OneDecimal.SetMinimumFractionalDigits(1).SetMaximumFractionalDigits(1);
	const FString Line = FText::Format(NSLOCTEXT("ArgenTruckHUD", "Fps", "{0} FPS   {1} ms   peor {2} ms"),
		FText::AsNumber(FMath::RoundToInt(FpsShown)), FText::AsNumber(1000.f / FpsShown, &OneDecimal),
		FText::AsNumber(FMath::RoundToInt(FpsWorstMsShown))).ToString();
	UFont* Font = GEngine->GetSmallFont();
	float Width = 0.f, Height = 0.f;
	GetTextSize(Line, Width, Height, Font);
	if (CVarHudDev.GetValueOnGameThread() > 0)
	{
		// HUD de desarrollo: abajo a la derecha, como siempre.
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.35f), Canvas->ClipX - Width - 38.f, Canvas->ClipY - Height - 34.f, Width + 16.f, Height + 8.f);
		DrawText(Line, Color, Canvas->ClipX - Width - 30.f, Canvas->ClipY - Height - 30.f, Font);
		return;
	}
	// HUD del jugador: abajo a la derecha va el tablero; los cuadros por segundo, chiquitos arriba al medio.
	const float X = (Canvas->ClipX - Width) * 0.5f;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.3f), X - 8.f, 6.f, Width + 16.f, Height + 6.f);
	DrawText(Line, Color, X, 9.f, Font);
}

void AArgenTruckHUD::DrawCenteredText(const FText& Text, float Y, const FLinearColor& Color)
{
	UFont* Font = GEngine->GetMediumFont();
	const FString String = Text.ToString();
	float Width = 0.f;
	float Height = 0.f;
	GetTextSize(String, Width, Height, Font);
	DrawText(String, Color, (Canvas->ClipX - Width) * 0.5f, Y, Font);
}

namespace
{
	/** Minutos y segundos. Ejemplo: 95 -> "1:35"; negativo -> "-0:20" (demorado). */
	FString FormatClock(double Seconds)
	{
		const int32 Total = FMath::Abs(FMath::RoundToInt(Seconds));
		return FString::Printf(TEXT("%s%d:%02d"), Seconds < 0 ? TEXT("-") : TEXT(""), Total / 60, Total % 60);
	}
}

const UJobSubsystem* AArgenTruckHUD::Jobs() const
{
	return GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr;
}

void AArgenTruckHUD::DrawTargetArrow(const FVector& Target, const FText& Label, float X, float Y)
{
	// Dirección respecto de hacia dónde mira la cámara: flecha para arriba = adelante.
	// Ejemplo: el objetivo queda a la derecha -> la flecha apunta a la derecha.
	const APlayerCameraManager* Camera = PlayerOwner ? PlayerOwner->PlayerCameraManager.Get() : nullptr;
	if (!Camera)
	{
		return;
	}
	const FVector From = Camera->GetCameraLocation();
	const float TargetYaw = (Target - From).Rotation().Yaw;
	const float Angle = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(Camera->GetCameraRotation().Yaw, TargetYaw));
	const FVector2D Center(X + 14.f, Y + 12.f);
	const FVector2D Dir(FMath::Sin(Angle), -FMath::Cos(Angle));   // pantalla: Y crece hacia abajo
	const FVector2D Side(-Dir.Y, Dir.X);
	const FVector2D Tip = Center + Dir * 12.f;
	const FVector2D Tail = Center - Dir * 12.f;
	const FLinearColor Color(1.f, 0.85f, 0.2f);
	DrawLine(Tail.X, Tail.Y, Tip.X, Tip.Y, Color, 3.f);
	DrawLine(Tip.X, Tip.Y, (Tip - Dir * 7.f + Side * 6.f).X, (Tip - Dir * 7.f + Side * 6.f).Y, Color, 3.f);
	DrawLine(Tip.X, Tip.Y, (Tip - Dir * 7.f - Side * 6.f).X, (Tip - Dir * 7.f - Side * 6.f).Y, Color, 3.f);

	// Distancia en planta. Ejemplo: 850 m -> "850 m"; 2.840 m -> "2,8 km".
	const float Meters = FVector::Dist2D(From, Target) / 100.f;
	FNumberFormattingOptions OneDecimal;
	OneDecimal.SetMaximumFractionalDigits(1).SetMinimumFractionalDigits(1);
	const FText Distance = Meters < 1000.f
		? FText::Format(NSLOCTEXT("ArgenTruckHUD", "DistM", "{0} m"), FText::AsNumber(FMath::RoundToInt(Meters)))
		: FText::Format(NSLOCTEXT("ArgenTruckHUD", "DistKm", "{0} km"), FText::AsNumber(Meters / 1000.f, &OneDecimal));
	DrawText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "TargetLine", "{0}: {1}"), Label, Distance).ToString(),
		Color, X + 36.f, Y, GEngine->GetMediumFont());
}

void AArgenTruckHUD::DrawJobInfo()
{
	const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	const UJobSubsystem* Jobs = this->Jobs();
	if (!PC || !Jobs)
	{
		return;
	}

	// Plata, arriba a la derecha. Ejemplo: "$2.100.000".
	if (const UWalletSubsystem* Wallet = GetGameInstance()->GetSubsystem<UWalletSubsystem>())
	{
		const FString Money = UWalletSubsystem::FormatPesos(Wallet->GetMoney()).ToString();
		float Width = 0.f, Height = 0.f;
		GetTextSize(Money, Width, Height, GEngine->GetMediumFont());
		DrawText(Money, FLinearColor(0.4f, 1.f, 0.5f), Canvas->ClipX - Width - 30.f, 30.f, GEngine->GetMediumFont());
	}

	// Fecha y reloj debajo de la plata, alineados a la derecha. Ejemplo:
	//   "Jueves 15 de enero de 2026  -  Verano"
	//   "19:40  -  Atardecer  -  Nublado  -  27 °C"
	if (const ADayNightCycle* Clock = ADayNightCycle::Get(this))
	{
		const FString DateLine = FText::Format(NSLOCTEXT("ArgenTruckHUD", "DateLine", "{0}  -  {1}"), Clock->GetDateText(),
			ADayNightCycle::GetSeasonText(Clock->GetSeason())).ToString();
		FText TimeLine = FText::Format(NSLOCTEXT("ArgenTruckHUD", "TimeLine", "{0}  -  {1}"), Clock->GetClockText(),
			ADayNightCycle::GetPhaseText(Clock->GetPhase()));
		if (const AWeatherSystem* Weather = AWeatherSystem::Get(this))
		{
			TimeLine = FText::Format(NSLOCTEXT("ArgenTruckHUD", "TimeWeatherLine", "{0}  -  {1}  -  {2} °C"), TimeLine,
				AWeatherSystem::GetWeatherText(Weather->GetWeather()), FText::AsNumber(FMath::RoundToInt(Weather->GetTemperature())));
			// Viento fuerte (más de 30 km/h). Ejemplo: "...  -  Viento 65 km/h".
			if (Weather->GetWindKmh() > 30.f)
			{
				TimeLine = FText::Format(NSLOCTEXT("ArgenTruckHUD", "Wind", "{0}  -  Viento {1} km/h"), TimeLine,
					FText::AsNumber(FMath::RoundToInt(Weather->GetWindKmh())));
			}
		}
		float Y = 56.f;
		for (const FString& Line : {DateLine, TimeLine.ToString()})
		{
			float Width = 0.f, Height = 0.f;
			GetTextSize(Line, Width, Height, GEngine->GetMediumFont());
			DrawText(Line, FLinearColor(1.f, 1.f, 1.f, 0.85f), Canvas->ClipX - Width - 30.f, Y, GEngine->GetMediumFont());
			Y += 24.f;
		}
	}

	// "Partida guardada" debajo del reloj, durante 2 s después de cada guardado.
	if (const USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		const double SavedAt = Saves->GetLastSaveTime();
		if (SavedAt >= 0.0 && GetWorld()->GetTimeSeconds() - SavedAt < 2.0)
		{
			const FString Saved = NSLOCTEXT("ArgenTruckHUD", "Saved", "Partida guardada").ToString();
			float Width = 0.f, Height = 0.f;
			GetTextSize(Saved, Width, Height, GEngine->GetMediumFont());
			DrawText(Saved, FLinearColor(1.f, 1.f, 1.f, 0.6f), Canvas->ClipX - Width - 30.f, 106.f, GEngine->GetMediumFont());
		}
	}
	UFont* Font = GEngine->GetMediumFont();
	const double Now = GetWorld()->GetTimeSeconds();

	// Objetivo del trabajo en curso, arriba a la izquierda.
	// Ejemplo: "Trabajo: Cemento en bolsas (26 t) - Buscá el semi y engancharlo - quedan 18:40",
	// y debajo, flecha + distancia al objetivo ("Tu semi: 45 m").
	if (Jobs->HasActiveJob())
	{
		const FActiveJob& Job = Jobs->GetActiveJob();
		FText Step;
		if (Job.Stage == EJobStage::PickUp)
		{
			const ATrailerVehicle* Trailer = Job.Trailer.Get();
			const FText Kind = Trailer ? Trailer->GetKindName() : NSLOCTEXT("ArgenTruckHUD", "KindDefault", "semi");
			Step = FText::Format(NSLOCTEXT("ArgenTruckHUD", "StepPickUp", "Buscá el {0} y engancharlo"), Kind);
			if (Trailer)
			{
				DrawTargetArrow(Trailer->GetActorLocation(), FText::Format(NSLOCTEXT("ArgenTruckHUD", "TargetTrailer", "Tu {0}"), Kind), 30.f, 58.f);
			}
		}
		else if (Job.Stage == EJobStage::InTransit && !Job.AssignedBay.IsValid())
		{
			// Hacia la garita del destino (la dársena la dice Seguridad; esa se busca a ojo).
			Step = FText::Format(NSLOCTEXT("ArgenTruckHUD", "StepDeliver", "Llevá la carga a {0} y presentate en la garita"), Job.Contract.DestinationLabel);
			for (TActorIterator<AGateGuard> It(GetWorld()); It; ++It)
			{
				if (It->GetZoneId() == Job.Contract.DestinationZone)
				{
					DrawTargetArrow(It->GetActorLocation(), FText::Format(NSLOCTEXT("ArgenTruckHUD", "TargetGate", "Garita de {0}"), Job.Contract.DestinationLabel), 30.f, 58.f);
					break;
				}
			}
		}
		else if (Job.Stage == EJobStage::InTransit)
		{
			const FText Kind = Job.Trailer.IsValid() ? Job.Trailer->GetKindName() : NSLOCTEXT("ArgenTruckHUD", "KindDefault", "semi");
			Step = FText::Format(NSLOCTEXT("ArgenTruckHUD", "StepPark", "Estacioná el {1} en la {0} y desenganchá (J)"), Job.AssignedBay->GetBayLabel(), Kind);
		}
		else
		{
			// Entregado: a cobrar en la caja del destino.
			Step = FText::Format(NSLOCTEXT("ArgenTruckHUD", "StepDelivered", "Carga entregada - cobrá en la caja de {0}"), Job.Contract.DestinationLabel);
			for (TActorIterator<APayDesk> It(GetWorld()); It; ++It)
			{
				if (It->GetZoneId() == Job.Contract.DestinationZone)
				{
					DrawTargetArrow(It->GetActorLocation(), NSLOCTEXT("ArgenTruckHUD", "TargetPay", "Caja"), 30.f, 58.f);
					break;
				}
			}
		}
		const double Left = Jobs->GetSecondsLeft(Now);
		const FText Line = FText::Format(NSLOCTEXT("ArgenTruckHUD", "JobLine", "Trabajo: {0} ({1} t)  -  {2}  -  {3} {4}"),
			Job.Contract.Cargo, FText::AsNumber(FMath::RoundToInt(Job.Contract.WeightKg / 1000.f)), Step,
			Left >= 0 ? NSLOCTEXT("ArgenTruckHUD", "TimeLeft", "quedan") : NSLOCTEXT("ArgenTruckHUD", "TimeLate", "demorado"),
			FText::FromString(FormatClock(Left)));
		DrawText(Line.ToString(), Left >= 0 ? FLinearColor(0.85f, 0.95f, 1.f) : FLinearColor(1.f, 0.5f, 0.4f), 30.f, 30.f, Font);
	}
}

void AArgenTruckHUD::DrawJobBoardMenu()
{
	const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	if (!PC)
	{
		return;
	}
	UFont* Font = GEngine->GetMediumFont();
	// Menú del tablero de trabajos, al centro.
	const AJobBoard* Board = PC->GetOpenJobBoard();
	if (!Board)
	{
		return;
	}
	TArray<FName> Ids;
	TArray<FCargoContract> Offers;
	Board->GetOffers(Ids, Offers);

	const float Width = 760.f;
	const float LineHeight = 26.f;
	const float Height = 90.f + LineHeight * 2.f * Offers.Num();
	const float Left = (Canvas->ClipX - Width) * 0.5f;
	const float Top = (Canvas->ClipY - Height) * 0.5f;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.75f), Left, Top, Width, Height);
	DrawText(NSLOCTEXT("ArgenTruckHUD", "BoardTitle", "TRABAJOS DISPONIBLES").ToString(), FLinearColor(1.f, 0.85f, 0.2f), Left + 20.f, Top + 15.f, Font);

	// Ejemplo de opción:
	//   1) Cemento en bolsas - 26.000 kg - $1.050.000 - 25 min
	//      Depósito Central -> Acopio del Sur
	float Y = Top + 50.f;
	for (int32 Index = 0; Index < Offers.Num(); ++Index)
	{
		const FCargoContract& C = Offers[Index];
		DrawText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "Offer", "{0}) {1}  -  {2} kg  -  {3}  -  {4} min"),
			FText::AsNumber(Index + 1), C.Cargo, FText::AsNumber(FMath::RoundToInt(C.WeightKg)), UWalletSubsystem::FormatPesos(C.PayARS),
			FText::AsNumber(FMath::RoundToInt(C.TimeLimitMinutes))).ToString(), FLinearColor::White, Left + 20.f, Y, Font);
		DrawText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "OfferRoute", "     {0}  ->  {1}"), C.OriginLabel, C.DestinationLabel).ToString(),
			FLinearColor(0.7f, 0.7f, 0.7f), Left + 20.f, Y + LineHeight, Font);
		Y += LineHeight * 2.f;
	}
	DrawText(NSLOCTEXT("ArgenTruckHUD", "BoardHelp", "[1-3] Aceptar     [Retroceso] Cerrar").ToString(), FLinearColor(1.f, 1.f, 1.f, 0.6f), Left + 20.f, Y + 6.f, Font);
}

const UDriverNeedsComponent* AArgenTruckHUD::GetDriverNeeds() const
{
	const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	const AArgenTruckCharacter* Driver = PC ? PC->GetDriver() : nullptr;
	return Driver ? Driver->GetNeeds() : nullptr;
}

void AArgenTruckHUD::DrawEyesClosed()
{
	// Negro sobre toda la pantalla, tan opaco como cerrados estén los ojos.
	// Ejemplo: parpadeo -> 0..0,85 en 0,6 s; microsueño -> negro total 1 a 2,5 s.
	const UDriverNeedsComponent* Needs = GetDriverNeeds();
	if (Needs && Needs->GetEyesClosed() > 0.f)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, Needs->GetEyesClosed()), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	}
}

void AArgenTruckHUD::DrawNeeds()
{
	// Tres barras abajo a la izquierda: "Cansancio [####----] 45 %". Blanca, naranja desde el
	// aviso (75 %), roja al límite (95 %).
	const UDriverNeedsComponent* Needs = GetDriverNeeds();
	if (!Needs)
	{
		return;
	}
	UFont* Font = GEngine->GetSmallFont();
	const float Warning = Needs->GetWarningLevel();
	const TPair<FText, float> Rows[] = {
		{NSLOCTEXT("ArgenTruckHUD", "NeedFatigue", "Cansancio"), Needs->GetFatigue()},
		{NSLOCTEXT("ArgenTruckHUD", "NeedHunger", "Hambre"), Needs->GetHunger()},
		{NSLOCTEXT("ArgenTruckHUD", "NeedThirst", "Sed"), Needs->GetThirst()},
	};
	float Y = Canvas->ClipY - 150.f;
	for (const TPair<FText, float>& Row : Rows)
	{
		const float Value = Row.Value;
		const FLinearColor Color = Value >= 95.f ? FLinearColor(1.f, 0.25f, 0.2f)
			: Value >= Warning ? FLinearColor(1.f, 0.6f, 0.15f) : FLinearColor(0.9f, 0.9f, 0.9f);
		DrawText(Row.Key.ToString(), Color, 30.f, Y, Font);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.5f), 110.f, Y + 3.f, 120.f, 10.f);
		DrawRect(Color, 110.f, Y + 3.f, 120.f * Value / 100.f, 10.f);
		DrawText(FString::Printf(TEXT("%d %%"), FMath::RoundToInt(Value)), Color, 240.f, Y, Font);
		Y += 20.f;
	}
}

void AArgenTruckHUD::DrawShopMenu()
{
	// Ejemplo de renglón: "1) Agua mineral 500 ml  -  $1.200   (sed -35)".
	const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	const AShopCounter* Shop = PC ? PC->GetOpenShop() : nullptr;
	if (!Shop)
	{
		return;
	}
	TArray<FShopItem> Items;
	Shop->GetItems(Items);
	UFont* Font = GEngine->GetMediumFont();
	const float Width = 760.f;
	const float LineHeight = 28.f;
	const float Height = 90.f + LineHeight * Items.Num();
	const float Left = (Canvas->ClipX - Width) * 0.5f;
	const float Top = (Canvas->ClipY - Height) * 0.5f;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.75f), Left, Top, Width, Height);
	DrawText(NSLOCTEXT("ArgenTruckHUD", "ShopTitle", "MINIMERCADO").ToString(), FLinearColor(1.f, 0.85f, 0.2f), Left + 20.f, Top + 15.f, Font);
	float Y = Top + 50.f;
	for (int32 Index = 0; Index < Items.Num(); ++Index)
	{
		const FShopItem& Item = Items[Index];
		// Efectos legibles. Ejemplo: "(sed -35, cansancio -12)".
		TArray<FString> Effects;
		if (Item.Thirst != 0.f) { Effects.Add(FString::Printf(TEXT("sed %+d"), FMath::RoundToInt(Item.Thirst))); }
		if (Item.Hunger != 0.f) { Effects.Add(FString::Printf(TEXT("hambre %+d"), FMath::RoundToInt(Item.Hunger))); }
		if (Item.Fatigue != 0.f) { Effects.Add(FString::Printf(TEXT("cansancio %+d"), FMath::RoundToInt(Item.Fatigue))); }
		DrawText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "ShopItem", "{0}) {1}  -  {2}   ({3})"), FText::AsNumber(Index + 1), Item.Name,
			UWalletSubsystem::FormatPesos(Item.PriceARS), FText::FromString(FString::Join(Effects, TEXT(", ")))).ToString(),
			FLinearColor::White, Left + 20.f, Y, Font);
		Y += LineHeight;
	}
	DrawText(FText::Format(NSLOCTEXT("ArgenTruckHUD", "ShopHelp", "[1-{0}] Comprar     [Retroceso] Cerrar"), FText::AsNumber(Items.Num())).ToString(),
		FLinearColor(1.f, 1.f, 1.f, 0.6f), Left + 20.f, Y + 6.f, Font);
}

