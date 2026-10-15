// ZoomCameraModifier.h
// Zoom chico de la cámara con la rueda del mouse, para mirar algo en detalle: sirve igual a pie,
// en la cabina o en la cámara de afuera, porque no toca ninguna cámara: achica el campo de
// visión (FOV) de la que esté activa, después de que esa cámara lo calculó.
// Ejemplo: 4 pasos hasta x1,5 -> FOV 90° pasa a ~67° a fondo; un paso de rueda = x1,125.
// Lo crea y lo maneja AArgenTruckPlayerController (la rueda); ver D-037.

#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraModifier.h"
#include "ZoomCameraModifier.generated.h"

UCLASS()
class UZoomCameraModifier : public UCameraModifier
{
	GENERATED_BODY()

public:
	/**
	 * Acerca (+) o aleja (-) de a pasos, sin pasarse de 0 (sin zoom) ni de Steps (a fondo).
	 * Ejemplo: AddSteps(1) dos veces con Steps = 4 -> mitad del zoom máximo.
	 */
	void AddSteps(int32 Delta) { TargetStep = FMath::Clamp(TargetStep + Delta, 0, FMath::Max(Steps, 1)); }

	/** Aumento máximo. Ejemplo: 1,5 = se ve 1,5 veces más grande. */
	float MaxMagnification = 1.5f;

	/** Cantidad de pasos de rueda entre sin zoom y a fondo. */
	int32 Steps = 4;

	/** Rapidez con que el zoom llega al paso pedido (más alto = más seco). */
	float InterpSpeed = 10.f;

	/** Aumento actual (1 = sin zoom). */
	float GetMagnification() const { return 1.f + Current * (MaxMagnification - 1.f); }

	virtual bool ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV) override;

private:
	int32 TargetStep = 0;

	/** Zoom suavizado, 0..1 (0 = sin zoom). */
	float Current = 0.f;
};
