// TrafficVehicle.h
// LO QUE SE VE de un vehículo del tránsito (Fase 8; D-062). No piensa: lo mueve UTrafficSubsystem
// cada cuadro (sin física: va donde dice su carril). En la T1 es una caja del tamaño y color de su
// tipo (UTrafficVehicleSpec); más adelante, el modelo de Blender con ruedas y luces.
// Ejemplo: un DA_TV_TestTruck -> caja roja de 12 x 2,5 x 3,5 m que choca con el camión del jugador.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TrafficVehicle.generated.h"

class UStaticMeshComponent;
class UTrafficVehicleSpec;
class UMaterialInterface;
class UMaterialInstanceDynamic;

UCLASS()
class ARGENTRUCK_API ATrafficVehicle : public AActor
{
	GENERATED_BODY()

public:
	ATrafficVehicle();

	/** Arma la caja (o la malla) con el tamaño y color del tipo. */
	void Setup(const UTrafficVehicleSpec* Spec, UMaterialInterface* Material);

	/**
	 * Lo pone en un punto del camino (Location = piso, en el medio del vehículo) mirando a Direction.
	 * Distance = cuánto avanzó (cm): las ruedas giran lo justo. Ejemplo: 50 cm con ruedas de 38,5 -> 74°.
	 */
	void MoveTo(const FVector& Location, const FVector& Direction, float Distance = 0.f);

private:
	/** Crea o ajusta las ruedas del tipo (nullptr = sin ruedas: las cajas). */
	void SetupWheels(const UTrafficVehicleSpec* Spec);

	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UStaticMeshComponent> Body;

	/** Material con el color (uno por actor; se reusa al reciclarlo). Solo en las cajas. */
	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> ColorMaterial;

	/** Ruedas (se crean la primera vez que hacen falta; se reusan al reciclar). */
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels;

	float WheelRadius = 35.f;
	float WheelAngle = 0.f;   // grados girados
};
