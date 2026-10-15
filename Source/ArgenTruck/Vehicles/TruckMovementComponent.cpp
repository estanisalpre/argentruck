// TruckMovementComponent.cpp
// Aplicación del Data Asset del vehículo (UVehicleSpec: UTruckSpec o UTrailerSpec) a Chaos.

#include "Vehicles/TruckMovementComponent.h"
#include "ArgenTruck.h"
#include "ChaosVehicleWheel.h"
#include "Vehicles/TruckSpec.h"
#include "Vehicles/VehicleSpec.h"

void UTruckMovementComponent::OnCreatePhysicsState()
{
	// El dueño (camión, semi, ...) entrega su Data Asset por la interfaz IVehicleSpecProvider.
	const IVehicleSpecProvider* Provider = Cast<IVehicleSpecProvider>(GetOwner());
	const UVehicleSpec* Spec = Provider ? Provider->GetVehicleSpec() : nullptr;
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

void UTruckMovementComponent::ApplySpec(const UVehicleSpec& VehicleSpec)
{
	// Común a todo vehículo: masa y centro de masa fijos (no los calcula Chaos desde la caja de
	// colisión) y aerodinámica.
	Mass = VehicleSpec.MassKg;
	bEnableCenterOfMassOverride = true;
	CenterOfMassOverride = VehicleSpec.CenterOfMass;
	DragCoefficient = VehicleSpec.DragCoefficient;

	const UTruckSpec* TruckSpec = Cast<UTruckSpec>(&VehicleSpec);
	if (!TruckSpec)
	{
		// Sin motor (p. ej. un semirremolque): no empuja, y acepta el freno aunque nadie lo
		// "maneje" (se lo manda el tractor al que está enganchado).
		EngineSetup.MaxTorque = 0.f;
		bReverseAsBrake = false;
		bRequiresControllerForInputs = false;
		return;
	}
	const UTruckSpec& Spec = *TruckSpec;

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

void UTruckMovementComponent::WarnIfWheelsDifferFromSpec(const UVehicleSpec& Spec) const
{
	for (const FChaosWheelSetup& Setup : WheelSetups)
	{
		const UChaosVehicleWheel* Wheel = Setup.WheelClass ? Setup.WheelClass.GetDefaultObject() : nullptr;
		if (!Wheel)
		{
			continue;
		}

		// Qué eje del Spec le toca. Ejemplo: tractor -> la que dobla usa FrontAxle; semi -> Axle.
		const FTruckAxleSpec& Axle = Spec.GetAxleSpecForWheel(Wheel->bAffectedBySteering);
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
