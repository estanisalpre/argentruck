// TruckAnimInstance.cpp
// Pose de ruedas, cabina, volante y lanza del acoplado a partir del estado del vehículo.

#include "Vehicles/TruckAnimInstance.h"
#include "Animation/AnimNodeBase.h"
#include "ChaosVehicleWheel.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Vehicles/TruckVehicle.h"
#include "Vehicles/TrailerDolly.h"
#include "Vehicles/TrailerVehicle.h"

void FTruckAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	BoneOffsets.Reset();

	// Sirve para cualquier vehículo de Chaos (camión, semi, ...): las ruedas siempre; la cabina
	// y el volante, solo si el dueño es un camión (ATruckVehicle).
	const USkeletalMeshComponent* Mesh = InAnimInstance->GetSkelMeshComponent();
	const AWheeledVehiclePawn* Vehicle = Cast<AWheeledVehiclePawn>(InAnimInstance->GetOwningActor());
	if (!Mesh || !Vehicle)
	{
		return;
	}

	// Ruedas: misma convención que Epic (giro = pitch, dirección = yaw, suspensión a lo largo
	// de su eje). Ejemplo: wheel_fl con 20° de dirección y 1,5 vueltas -> Rotator(540, 20, 0).
	if (const UChaosWheeledVehicleMovementComponent* Movement = Cast<UChaosWheeledVehicleMovementComponent>(Vehicle->GetVehicleMovementComponent()))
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

	// Tren delantero del acoplado: la lanza gira en su bisagra (cabeceo) para llegar al perno.
	if (const ATrailerDolly* Dolly = Cast<ATrailerDolly>(Vehicle))
	{
		const int32 DrawbarBone = Mesh->GetBoneIndex(Dolly->GetDrawbarBoneName());
		if (DrawbarBone != INDEX_NONE)
		{
			FTruckBoneOffset& Offset = BoneOffsets.AddDefaulted_GetRef();
			Offset.MeshBoneIndex = DrawbarBone;
			Offset.Rotation = FRotator(Dolly->GetDrawbarPitch(), 0.f, 0.f).Quaternion();
		}
		return;
	}

	// Semi: patas de apoyo (suben al enganchar).
	if (const ATrailerVehicle* Trailer = Cast<ATrailerVehicle>(Vehicle))
	{
		const int32 LegsBone = Mesh->GetBoneIndex(Trailer->GetLegsBoneName());
		if (LegsBone != INDEX_NONE)
		{
			FTruckBoneOffset& Offset = BoneOffsets.AddDefaulted_GetRef();
			Offset.MeshBoneIndex = LegsBone;
			Offset.Translation = FVector(0.f, 0.f, Trailer->GetLegsOffset());
		}
		return;
	}

	const ATruckVehicle* Truck = Cast<ATruckVehicle>(Vehicle);
	if (!Truck)
	{
		return;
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
