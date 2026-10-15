// ArgenTruckHUD.cpp
// Dibujo del HUD provisional: qué se muestra según se esté a pie o en el camión.

#include "UI/ArgenTruckHUD.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Characters/ArgenTruckCharacter.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Interaction/InteractionComponent.h"
#include "Vehicles/TruckVehicle.h"

void AArgenTruckHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}

	const float CenterX = Canvas->ClipX * 0.5f;
	const float CenterY = Canvas->ClipY * 0.5f;
	APawn* Pawn = GetOwningPawn();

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
		else if (Truck->GetCoupledTrailer())
		{
			DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "Coupled", "Semi enganchado   [J] Desenganchar (detenido)"),
				Canvas->ClipY - 180.f, FLinearColor(0.7f, 0.9f, 1.f, 0.8f));
		}

		DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "VehicleHelp", "[E] Motor   [W/S] Acelerar / Frenar   [A/D] Doblar   [Shift/Ctrl] Marchas   [Espacio] Freno de mano   [J] Enganche   [F] Bajar   [C] Cámara"),
			Canvas->ClipY - 60.f, FLinearColor(1.f, 1.f, 1.f, 0.7f));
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

void AArgenTruckHUD::DrawCenteredText(const FText& Text, float Y, const FLinearColor& Color)
{
	UFont* Font = GEngine->GetMediumFont();
	const FString String = Text.ToString();
	float Width = 0.f;
	float Height = 0.f;
	GetTextSize(String, Width, Height, Font);
	DrawText(String, Color, (Canvas->ClipX - Width) * 0.5f, Y, Font);
}
