// TruckAnimInstance.h
// Animación de cualquier camión SIN Animation Blueprint: mueve los huesos de las ruedas (giro,
// dirección y suspensión que calcula Chaos), el de la cabina (su suspensión) y el del volante.
// ATruckVehicle la asigna sola a su malla; un camión nuevo solo necesita huesos con esos nombres.
// Ejemplo: andando a 30 km/h y doblando, wheel_fl gira sobre su eje, dobla con el volante y
// sube/baja con la suspensión; "cab" se inclina y "steering_wheel" gira como el volante simulado.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "TruckAnimInstance.generated.h"

/** Un hueso a mover este cuadro: rotación y desplazamiento que se suman a su pose de reposo. */
struct FTruckBoneOffset
{
	int32 MeshBoneIndex = INDEX_NONE;
	FQuat Rotation = FQuat::Identity;
	FVector Translation = FVector::ZeroVector;
};

/**
 * Parte de la animación que corre en paralelo (fuera del hilo del juego). PreUpdate copia los
 * datos del camión (hilo del juego) y Evaluate arma la pose a partir de esa copia.
 */
USTRUCT()
struct FTruckAnimInstanceProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FTruckAnimInstanceProxy() = default;
	FTruckAnimInstanceProxy(UAnimInstance* InAnimInstance) : FAnimInstanceProxy(InAnimInstance) {}

protected:
	/** Hilo del juego: lee ruedas (Chaos), cabina y volante del ATruckVehicle dueño. */
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;

	/** Arma la pose: reposo + los desplazamientos copiados en PreUpdate. */
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	TArray<FTruckBoneOffset> BoneOffsets;
};

UCLASS(Transient)
class UTruckAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return &Proxy; }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override {}

private:
	UPROPERTY(Transient)
	FTruckAnimInstanceProxy Proxy;
};
