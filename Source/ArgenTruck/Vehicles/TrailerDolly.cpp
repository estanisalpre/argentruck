// TrailerDolly.cpp
// Tren delantero del acoplado: física de Chaos (un eje con frenos), frenado estando suelto y
// ángulo de la lanza (solo visual: el enganche deja subir y bajar la punta, ver D-057).

#include "Vehicles/TrailerDolly.h"
#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Vehicles/TrailerSpec.h"
#include "Vehicles/TruckAnimInstance.h"
#include "Vehicles/TruckMovementComponent.h"

ATrailerDolly::ATrailerDolly(const FObjectInitializer& ObjectInitializer)
	// Mismo componente de movimiento que camiones y semis: aplica el Data Asset (sin motor).
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UTruckMovementComponent>(AWheeledVehiclePawn::VehicleMovementComponentName))
{
	AutoPossessAI = EAutoPossessAI::Disabled;
	PrimaryActorTick.bCanEverTick = true;

	USkeletalMeshComponent* VehicleMesh = GetMesh();
	VehicleMesh->BodyInstance.bSimulatePhysics = true;   // sin esto Chaos no simula (D-016)
	VehicleMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	VehicleMesh->SetAnimInstanceClass(UTruckAnimInstance::StaticClass());

	DrawbarEye = CreateDefaultSubobject<USceneComponent>(TEXT("DrawbarEye"));
	DrawbarEye->SetupAttachment(VehicleMesh);
}

const UVehicleSpec* ATrailerDolly::GetVehicleSpec() const
{
	return Spec;
}

void ATrailerDolly::BeginPlay()
{
	Super::BeginPlay();
	SetHitch(nullptr);
	DrawbarPitch = DrawbarRestPitch;
}

void ATrailerDolly::SetHitch(USceneComponent* Hitch)
{
	HitchPoint = Hitch;
	// Suelto = frenado (frenos de resorte sin el aire del camión), igual que la caja.
	if (UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent())
	{
		Movement->SetParked(Hitch == nullptr);
		Movement->SetHandbrakeInput(Hitch == nullptr);
		Movement->SetBrakeInput(0.f);
	}
}

void ATrailerDolly::SetBrakes(float Brake, bool bHandbrake)
{
	if (UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent())
	{
		Movement->SetBrakeInput(Brake);
		Movement->SetHandbrakeInput(bHandbrake);
	}
}

void ATrailerDolly::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Ángulo que tiene que tener la lanza: enganchada, el que lleva la punta a la altura del
	// perno; suelta, el de reposo. Ejemplo: perno 12 cm más arriba que el ojo con la lanza
	// horizontal y lanza de 2 m -> sube unos 3,4°.
	float Target = DrawbarRestPitch;
	const int32 Bone = GetMesh()->GetBoneIndex(DrawbarBoneName);
	const USkeletalMesh* Asset = GetMesh()->GetSkeletalMeshAsset();
	if (USceneComponent* Hitch = HitchPoint.Get(); Hitch && Asset && Bone != INDEX_NONE)
	{
		// Bisagra en su posición de REPOSO (sin el giro que ya tiene la lanza en la animación).
		const FTransform HingeRef = FAnimationRuntime::GetComponentSpaceTransformRefPose(Asset->GetRefSkeleton(), Bone);
		const FTransform Hinge = HingeRef * GetMesh()->GetComponentTransform();
		const FVector EyeLocal = Hinge.InverseTransformPosition(DrawbarEye->GetComponentLocation());
		const FVector HitchLocal = Hinge.InverseTransformPosition(Hitch->GetComponentLocation());
		const float EyeAngle = FMath::RadiansToDegrees(FMath::Atan2(EyeLocal.Z, EyeLocal.X));
		const float HitchAngle = FMath::RadiansToDegrees(FMath::Atan2(HitchLocal.Z, FMath::Max(HitchLocal.Size2D(), 1.f)));
		Target = HitchAngle - EyeAngle;
	}
	Target = FMath::Clamp(Target, -DrawbarMaxPitch, DrawbarMaxPitch);
	DrawbarPitch = HitchPoint.IsValid() ? Target : FMath::FInterpConstantTo(DrawbarPitch, Target, DeltaSeconds, DrawbarPitchSpeed);
}
