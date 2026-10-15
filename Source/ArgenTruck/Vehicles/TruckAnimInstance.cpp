// TruckAnimInstance.cpp
// Pose de ruedas, cabina y volante a partir del estado del camión.

#include "Vehicles/TruckAnimInstance.h"
#include "Animation/AnimNodeBase.h"
#include "ChaosVehicleWheel.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Vehicles/TruckVehicle.h"

void FTruckAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	BoneOffsets.Reset();

	const USkeletalMeshComponent* Mesh = InAnimInstance->GetSkelMeshComponent();
	const ATruckVehicle* Truck = Cast<ATruckVehicle>(InAnimInstance->GetOwningActor());
	if (!Mesh || !Truck)
	{
		return;
	}

	// Ruedas: misma convención que Epic (giro = pitch, dirección = yaw, suspensión a lo largo
	// de su eje). Ejemplo: wheel_fl con 20° de dirección y 1,5 vueltas -> Rotator(540, 20, 0).
	if (const UChaosWheeledVehicleMovementComponent* Movement = Truck->GetWheeledMovement())
	{
		for (int32 Index = 0; Index < Movement->WheelSetups.Num() && Index < Movement->Wheels.Num(); ++Index)
		{
			const UChaosVehicleWheel* Wheel = Movement->Wheels[Index];
			const int32 BoneIndex = Mesh->GetBoneIndex(Movement->WheelSetups[Index].BoneName);
			if (Wheel && BoneIndex != INDEX_NONE)
			{
				FTruckBoneOffset& Offset = BoneOffsets.AddDefaulted_GetRef();
				Offset.MeshBoneIndex = BoneIndex;
				Offset.Rotation = FRotator(Wheel->GetRotationAngle(), Wheel->GetSteerAngle(), 0.f).Quaternion();
				Offset.Translation = -Wheel->GetSuspensionAxis() * Wheel->GetSuspensionOffset();
			}
		}
	}

	// Cabina: inclinación de su suspensión.
	const int32 CabBone = Mesh->GetBoneIndex(Truck->GetCabBoneName());
	if (CabBone != INDEX_NONE)
	{
		FTruckBoneOffset& Offset = BoneOffsets.AddDefaulted_GetRef();
		Offset.MeshBoneIndex = CabBone;
		Offset.Rotation = Truck->GetCabRotation().Quaternion();
	}

	// Volante: gira sobre su columna. Ángulo positivo (D, a la derecha) = sentido horario visto
	// por el conductor. Con el eje de columna apuntando hacia el conductor y los ejes de Unreal
	// (mano izquierda), eso corresponde a un giro POSITIVO alrededor del eje (comprobado en el
	// editor: con el signo negativo, D giraba el volante hacia la izquierda).
	const int32 WheelBone = Mesh->GetBoneIndex(Truck->GetSteeringWheelBoneName());
	if (WheelBone != INDEX_NONE)
	{
		FTruckBoneOffset& Offset = BoneOffsets.AddDefaulted_GetRef();
		Offset.MeshBoneIndex = WheelBone;
		Offset.Rotation = FQuat(Truck->GetSteeringWheelAxis().GetSafeNormal(), FMath::DegreesToRadians(Truck->GetSteeringWheelAngle()));
	}
}

bool FTruckAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	Output.Pose.ResetToRefPose();
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();

	// Los desplazamientos son relativos al hueso padre: ruedas y cabina cuelgan de "root";
	// el volante cuelga de la cabina (se inclina con ella).
	for (const FTruckBoneOffset& Offset : BoneOffsets)
	{
		const FCompactPoseBoneIndex Index = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Offset.MeshBoneIndex));
		if (Index != INDEX_NONE)
		{
			FTransform& Local = Output.Pose[Index];
			Local.SetRotation(Offset.Rotation * Local.GetRotation());
			Local.AddToTranslation(Offset.Translation);
		}
	}
	return true;
}
