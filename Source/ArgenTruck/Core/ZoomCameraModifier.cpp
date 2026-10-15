// ZoomCameraModifier.cpp
// Aplica el zoom de la rueda al campo de visión de la cámara activa.

#include "Core/ZoomCameraModifier.h"
#include "Camera/CameraTypes.h"

bool UZoomCameraModifier::ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV)
{
	// Se acerca suave al paso pedido. Ejemplo: de 0 a 0,5 en ~0,3 s.
	const float Target = TargetStep / static_cast<float>(FMath::Max(Steps, 1));
	Current = FMath::FInterpTo(Current, Target, DeltaTime, InterpSpeed);

	// Aumento M = la mitad del ángulo se achica en tangente. Ejemplo: 90° con x1,5 -> 67,4°.
	const float Magnification = GetMagnification();
	if (Magnification > 1.001f)
	{
		const float HalfTan = FMath::Tan(FMath::DegreesToRadians(InOutPOV.FOV * 0.5f)) / Magnification;
		InOutPOV.FOV = FMath::RadiansToDegrees(2.f * FMath::Atan(HalfTan));
	}
	return false;  // que sigan los demás modificadores
}
