// HudStyle.h
// ESTILO DEL HUD DEL JUGADOR (DA_HUDStyle): tipografía, colores y tamaños, fuera del código (regla 6).
// Lo usa AArgenTruckHUD (BP_ArgenTruckHUD lo tiene asignado; lo arma Tools/EditorPython/setup_hud.py).
// Todas las medidas están pensadas para una pantalla de 1080 px de alto y se escalan solas.
// Ejemplo: Scale 1,1 -> todo el HUD un 10 % más grande; Accent celeste -> el borde de la marcha y los íconos.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "HudStyle.generated.h"

UCLASS(BlueprintType)
class ARGENTRUCK_API UHudStyle : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Tipografía (una fuente compuesta del motor, con variantes "Regular", "Bold" y "Light"). Ejemplo: Roboto. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Texto")
	TObjectPtr<UObject> Font;

	/** Tamaño general (1 = normal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tamaño", meta=(ClampMin="0.5", ClampMax="2"))
	float Scale = 1.f;

	/** Distancia de los paneles al borde de la pantalla (px a 1080). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tamaño")
	float Margin = 24.f;

	/** Redondeo de las esquinas de los paneles (px a 1080). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tamaño")
	float CornerRadius = 12.f;

	/** Fondo de los paneles (oscuro y semitransparente). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Panel = FLinearColor(0.012f, 0.015f, 0.02f, 0.62f);

	/** Color de acento (celeste). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Accent = FLinearColor(0.33f, 0.66f, 0.92f, 1.f);

	/** Texto principal y secundario. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Text = FLinearColor(0.95f, 0.96f, 0.97f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor TextDim = FLinearColor(0.62f, 0.66f, 0.7f, 1.f);

	/** Estados: bien (verde), atención (naranja), peligro (rojo). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Good = FLinearColor(0.36f, 0.85f, 0.5f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Warning = FLinearColor(1.f, 0.62f, 0.18f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Danger = FLinearColor(1.f, 0.3f, 0.26f, 1.f);

	/** Dinero (dorado). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Money = FLinearColor(1.f, 0.78f, 0.25f, 1.f);

	/** Luces altas (azul, como el testigo del tablero). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor HighBeam = FLinearColor(0.3f, 0.55f, 1.f, 1.f);

	/** Desde qué porcentaje una necesidad (cansancio, hambre, sed) se pinta de ROJO (el naranja empieza en
	 *  el aviso de DA_DriverNeeds). Ejemplo: 90. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Necesidades")
	float NeedDanger = 90.f;

	/** Desde qué parte de las rpm máximas la barra va en naranja y en rojo. Ejemplo: 0,75 y 0,9. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tablero")
	float RpmWarning = 0.75f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tablero")
	float RpmDanger = 0.9f;
};
