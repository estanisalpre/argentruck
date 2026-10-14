// ArgenTruckHUD.h
// HUD provisional dibujado con Canvas (sin widgets): punto de mira, cartel de interacción,
// ayuda de teclas en el camión y avisos breves.
// Ejemplo: mirando la puerta del camión se ve "[F] Subir al camión" debajo del punto de mira.
// Se reemplazará por widgets (WBP_) cuando la interfaz crezca.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "ArgenTruckHUD.generated.h"

UCLASS()
class AArgenTruckHUD : public AHUD
{
	GENERATED_BODY()

public:
	/** Se llama una vez por frame para dibujar sobre la imagen del juego. */
	virtual void DrawHUD() override;

private:
	/** Escribe un texto centrado horizontalmente a la altura Y (en píxeles). */
	void DrawCenteredText(const FText& Text, float Y, const FLinearColor& Color);
};
