// CabSuspension.h
// Simulador de la suspensión de la cabina: un resorte con amortiguador por eje (adelante/atrás
// y costados). Es C++ puro, sin mundo ni actores: se puede probar solo.
// Ejemplo: al frenar fuerte (aceleración -4,9 m/s² = -0,5 g) con PitchPerG = 4, la cabina
// busca -2° de inclinación (nariz abajo), llega meciéndose y al soltar el freno vuelve a 0.

#pragma once

#include "CoreMinimal.h"

struct FTruckCabSpec;

struct FCabSuspension
{
	/** Inclinación actual: X = adelante/atrás (pitch, + = nariz arriba), Y = costado (roll), grados. */
	FVector2D Angle = FVector2D::ZeroVector;

	/** Velocidad de inclinación, grados/s. */
	FVector2D AngularVelocity = FVector2D::ZeroVector;

	/**
	 * Avanza la simulación.
	 * LocalAcceleration: aceleración del chasis en sus propios ejes, cm/s² (X adelante, Y derecha).
	 * Ejemplo: doblando a la izquierda la aceleración apunta a la izquierda (Y < 0) y la cabina
	 * se inclina hacia la derecha (hacia afuera de la curva).
	 */
	void Update(const FVector& LocalAcceleration, float DeltaSeconds, const FTruckCabSpec& Spec);

	/** Inclinación como rotación (para el hueso de la cabina). */
	FRotator GetRotation() const { return FRotator(Angle.X, 0.f, Angle.Y); }
};
