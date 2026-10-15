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
			// Ejemplo: "62 km/h   1480 rpm   Marcha 6   Volante -90°". Marcha 0 = punto muerto,
			// -1 = reversa; volante negativo = a la izquierda.
			const float SpeedKmh = Movement->GetForwardSpeed() * 0.036f;
			const FText Telemetry = FText::Format(NSLOCTEXT("ArgenTruckHUD", "Telemetry", "{0} km/h   {1} rpm   Marcha {2}   Volante {3}°"),
				FText::AsNumber(FMath::RoundToInt(SpeedKmh)),
				FText::AsNumber(FMath::RoundToInt(Movement->GetEngineRotationSpeed())),
				FText::AsNumber(Movement->GetCurrentGear()),
				FText::AsNumber(FMath::RoundToInt(Truck->GetSteeringWheelAngle())));
			DrawCenteredText(Telemetry, Canvas->ClipY - 100.f, FLinearColor::White);
		}
		DrawCenteredText(NSLOCTEXT("ArgenTruckHUD", "VehicleHelp", "[W/S] Acelerar / Frenar    [A/D] Doblar    [Espacio] Freno de mano    [F] Bajar    [C] Cámara"),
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
