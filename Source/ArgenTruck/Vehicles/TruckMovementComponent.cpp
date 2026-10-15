// TruckMovementComponent.cpp
// Aplicación del Data Asset UTruckSpec a la simulación de Chaos.

#include "Vehicles/TruckMovementComponent.h"
#include "ArgenTruck.h"
#include "ChaosVehicleWheel.h"
#include "Vehicles/TruckSpec.h"
#include "Vehicles/TruckVehicle.h"

void UTruckMovementComponent::OnCreatePhysicsState()
{
	const ATruckVehicle* Truck = Cast<ATruckVehicle>(GetOwner());
	const UTruckSpec* Spec = Truck ? Truck->GetSpec() : nullptr;
	if (Spec)
	{
		ApplySpec(*Spec);
	}

	Super::OnCreatePhysicsState();

	// Solo en el juego (no en el editor ni en las vistas previas de assets).
	if (Spec && GetWorld() && GetWorld()->IsGameWorld())
	{
		WarnIfWheelsDifferFromSpec(*Spec);
	}
}

void UTruckMovementComponent::ApplySpec(const UTruckSpec& Spec)
{
	// Chasis: masa y centro de masa fijos (no los calcula Chaos desde la caja de colisión).
	Mass = Spec.MassKg;
	bEnableCenterOfMassOverride = true;
	CenterOfMassOverride = Spec.CenterOfMass;
	DragCoefficient = Spec.DragCoefficient;

	// Motor.
	EngineSetup.MaxTorque = Spec.MaxTorque;
	EngineSetup.MaxRPM = Spec.MaxRPM;
	EngineSetup.EngineIdleRPM = Spec.IdleRPM;
	EngineSetup.EngineBrakeEffect = Spec.EngineBrakeEffect;
	EngineSetup.EngineRevUpMOI = Spec.EngineRevUpMOI;
	EngineSetup.EngineRevDownRate = Spec.EngineRevDownRate;
	if (Spec.TorqueCurve)
	{
		EngineSetup.TorqueCurve.ExternalCurve = Spec.TorqueCurve;
	}

	// Caja.
	TransmissionSetup.bUseAutomaticGears = Spec.bAutomatic;
	TransmissionSetup.ForwardGearRatios = Spec.ForwardGearRatios;
	TransmissionSetup.ReverseGearRatios = Spec.ReverseGearRatios;
	TransmissionSetup.FinalRatio = Spec.FinalRatio;
	TransmissionSetup.ChangeUpRPM = Spec.ChangeUpRPM;
	TransmissionSetup.ChangeDownRPM = Spec.ChangeDownRPM;
	TransmissionSetup.GearChangeTime = Spec.GearChangeTime;

	// Automática: S frena y, detenido, da marcha atrás. Secuencial: S es SOLO freno (la reversa
	// se elige con la caja, Ctrl hasta R).
	bReverseAsBrake = Spec.bAutomatic;

	// La suavidad de la dirección la da el volante simulado (ATruckVehicle): Chaos tiene que
	// seguirlo sin agregar su propio retraso.
	SteeringInputRate.RiseRate = 100.f;
	SteeringInputRate.FallRate = 100.f;

	// Acelerador progresivo (evita el tirón con la W, que es todo o nada).
	ThrottleInputRate.RiseRate = Spec.ThrottleRiseRate;
	ThrottleInputRate.FallRate = Spec.ThrottleFallRate;
}

void UTruckMovementComponent::WarnIfWheelsDifferFromSpec(const UTruckSpec& Spec) const
{
	for (const FChaosWheelSetup& Setup : WheelSetups)
	{
		const UChaosVehicleWheel* Wheel = Setup.WheelClass ? Setup.WheelClass.GetDefaultObject() : nullptr;
		if (!Wheel)
		{
			continue;
		}

		// Eje delantero = el que dobla. Ejemplo: wheel_fl y wheel_fr.
		const FTruckAxleSpec& Axle = Wheel->bAffectedBySteering ? Spec.FrontAxle : Spec.RearAxle;
		const bool bDiffers =
			!FMath::IsNearlyEqual(Wheel->SpringRate, Axle.SpringRate, 0.5f)
			|| !FMath::IsNearlyEqual(Wheel->SuspensionDampingRatio, Axle.DampingRatio, 0.01f)
			|| !FMath::IsNearlyEqual(Wheel->RollbarScaling, Axle.RollbarScaling, 0.01f)
			|| !FMath::IsNearlyEqual(Wheel->MaxSteerAngle, Axle.MaxSteerAngle, 0.1f)
			|| !FMath::IsNearlyEqual(Wheel->MaxBrakeTorque, Axle.MaxBrakeTorque, 1.f);
		if (bDiffers)
		{
			UE_LOG(LogArgenTruck, Warning,
				TEXT("Rueda %s (%s) no coincide con %s (p. ej. resorte %.0f vs %.0f N/cm). Correr Tools/EditorPython/apply_truck_spec.py"),
				*Setup.BoneName.ToString(), *GetNameSafe(Setup.WheelClass), *Spec.GetName(), Wheel->SpringRate, Axle.SpringRate);
		}
	}
}
