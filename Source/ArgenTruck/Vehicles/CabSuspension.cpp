// CabSuspension.cpp
// Resorte-amortiguador de segundo orden para la inclinación de la cabina.

#include "Vehicles/CabSuspension.h"
#include "Vehicles/TruckSpec.h"

void FCabSuspension::Update(const FVector& LocalAcceleration, float DeltaSeconds, const FTruckCabSpec& Spec)
{
	if (DeltaSeconds <= 0.f)
	{
		return;
	}

	constexpr float Gravity = 980.665f;  // cm/s²

	// Hacia dónde quiere ir la cabina (ángulo de equilibrio para esta aceleración).
	// Frenar (X < 0) -> nariz abajo (pitch < 0). Curva a la izquierda (Y < 0) -> se inclina a
	// la derecha (roll > 0).
	const FVector2D Target(
		FMath::Clamp(LocalAcceleration.X / Gravity * Spec.PitchPerG, -Spec.MaxPitch, Spec.MaxPitch),
		FMath::Clamp(-LocalAcceleration.Y / Gravity * Spec.RollPerG, -Spec.MaxRoll, Spec.MaxRoll));

	// Resorte + amortiguador: aceleración = w² (objetivo - ángulo) - 2·z·w·velocidad.
	// Se divide en pasos chicos para que sea estable aunque baje el framerate.
	const float Omega = 2.f * PI * Spec.Frequency;
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(DeltaSeconds / 0.005f), 1, 20);
	const float Dt = DeltaSeconds / Steps;
	for (int32 Step = 0; Step < Steps; ++Step)
	{
		const FVector2D Accel = (Target - Angle) * (Omega * Omega) - AngularVelocity * (2.f * Spec.DampingRatio * Omega);
		AngularVelocity += Accel * Dt;
		Angle += AngularVelocity * Dt;
	}

	// Tope físico: no pasa del máximo (y no "rebota" contra el tope).
	if (FMath::Abs(Angle.X) > Spec.MaxPitch)
	{
		Angle.X = FMath::Sign(Angle.X) * Spec.MaxPitch;
		AngularVelocity.X = 0.f;
	}
	if (FMath::Abs(Angle.Y) > Spec.MaxRoll)
	{
		Angle.Y = FMath::Sign(Angle.Y) * Spec.MaxRoll;
		AngularVelocity.Y = 0.f;
	}
}
