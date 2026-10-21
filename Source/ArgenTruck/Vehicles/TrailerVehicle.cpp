// TrailerVehicle.cpp
// Semirremolque de Chaos: malla con física, animación de ruedas y frenado estando suelto.
// Acoplado (D-057): además crea su tren delantero (ATrailerDolly) y lo une con el plato giratorio.

#include "Vehicles/TrailerVehicle.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "PhysicsEngine/PhysicsConstraintComponent.h"
#include "ArgenTruck.h"
#include "Vehicles/TrailerDolly.h"
#include "Vehicles/TrailerSpec.h"
#include "Vehicles/TruckAnimInstance.h"
#include "Vehicles/TruckMovementComponent.h"
#include "Vehicles/Lights/VehicleLightsComponent.h"

ATrailerVehicle::ATrailerVehicle(const FObjectInitializer& ObjectInitializer)
	// Mismo componente de movimiento que los camiones: aplica el Data Asset (sin motor).
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UTruckMovementComponent>(AWheeledVehiclePawn::VehicleMovementComponentName))
{
	// Luces: sin corriente hasta que lo engancha un camión (las maneja el camión).
	Lights = CreateDefaultSubobject<UVehicleLightsComponent>(TEXT("Lights"));

	// Nadie lo "maneja": sin IA automática.
	AutoPossessAI = EAutoPossessAI::Disabled;

	// Cada cuadro: mueve las patas si están subiendo o bajando.
	PrimaryActorTick.bCanEverTick = true;

	USkeletalMeshComponent* VehicleMesh = GetMesh();
	// AWheeledVehiclePawn crea la malla sin física: sin esto Chaos no simula (ver D-016).
	VehicleMesh->BodyInstance.bSimulatePhysics = true;
	// Ruedas animadas (giro, suspensión) sin Animation Blueprint.
	VehicleMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	VehicleMesh->SetAnimInstanceClass(UTruckAnimInstance::StaticClass());

	KingpinPoint = CreateDefaultSubobject<USceneComponent>(TEXT("KingpinPoint"));
	KingpinPoint->SetupAttachment(VehicleMesh);
}

const UVehicleSpec* ATrailerVehicle::GetVehicleSpec() const
{
	return Spec;
}

FVector ATrailerVehicle::GetCargoCenterOfMass() const
{
	return Spec ? Spec->CargoCenterOfMass : FVector::ZeroVector;
}

void ATrailerVehicle::SetCargo(FName ContractId, float WeightKg)
{
	JobContractId = ContractId;
	CargoMassKg = FMath::Max(WeightKg, 0.f);

	// Los componentes (y la física) se crean apenas aparece el actor, aun en aparición diferida:
	// se actualizan masa y centro de masa del cuerpo ya creado (rearmar toda la física de Chaos
	// dejaba la suspensión duplicada y las ruedas frenadas).
	if (UTruckMovementComponent* Movement = Cast<UTruckMovementComponent>(GetVehicleMovementComponent()))
	{
		Movement->RefreshMass();
	}
}

void ATrailerVehicle::BeginPlay()
{
	Super::BeginPlay();

	SpawnDolly();
	SetCoupled(false);
	LegsRetractAlpha = 0.f;
}

void ATrailerVehicle::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (TurntableJoint)
	{
		TurntableJoint->BreakConstraint();
		TurntableJoint->DestroyComponent();
		TurntableJoint = nullptr;
	}
	if (ATrailerDolly* D = Dolly.Get())
	{
		D->Destroy();
	}
	Super::EndPlay(EndPlayReason);
}

void ATrailerVehicle::SpawnDolly()
{
	if (!DollyClass || Dolly.IsValid())
	{
		return;
	}
	// Mismo origen que la caja: el tren delantero aparece justo debajo del plato.
	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ATrailerDolly* NewDolly = GetWorld()->SpawnActor<ATrailerDolly>(DollyClass, GetActorTransform(), Params);
	if (!NewDolly)
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("%s: no se pudo crear el tren delantero"), *GetName());
		return;
	}
	Dolly = NewDolly;
	CreateTurntableJoint();
}

void ATrailerVehicle::CreateTurntableJoint()
{
	ATrailerDolly* D = Dolly.Get();
	if (!D)
	{
		return;
	}
	// Articulación en el centro del plato con su eje X hacia ARRIBA (el de la caja): el "twist"
	// (giro alrededor de X) es el giro en planta, limitado a TurntableMaxYaw; cabeceo e
	// inclinación casi trabados (un plato de bolas no se inclina).
	const FRotator JointRotation = FRotationMatrix::MakeFromXZ(GetActorUpVector(), GetActorForwardVector()).Rotator();
	TurntableJoint = NewObject<UPhysicsConstraintComponent>(this, TEXT("TurntableJoint"));
	TurntableJoint->RegisterComponent();
	TurntableJoint->SetWorldLocationAndRotation(KingpinPoint->GetComponentLocation(), JointRotation);
	TurntableJoint->SetDisableCollision(true);   // caja y tren delantero se tocan en el plato
	TurntableJoint->SetLinearXLimit(LCM_Locked, 0.f);
	TurntableJoint->SetLinearYLimit(LCM_Locked, 0.f);
	TurntableJoint->SetLinearZLimit(LCM_Locked, 0.f);
	TurntableJoint->SetAngularTwistLimit(ACM_Limited, TurntableMaxYaw);
	TurntableJoint->SetAngularSwing1Limit(ACM_Limited, TurntablePlay);
	TurntableJoint->SetAngularSwing2Limit(ACM_Limited, TurntablePlay);
	TurntableJoint->SetConstrainedComponents(GetMesh(), NAME_None, D->GetMesh(), NAME_None);
}

USceneComponent* ATrailerVehicle::GetCouplingPoint() const
{
	if (const ATrailerDolly* D = Dolly.Get())
	{
		return D->GetDrawbarEye();
	}
	return KingpinPoint;
}

UPrimitiveComponent* ATrailerVehicle::GetCouplingMesh() const
{
	if (const ATrailerDolly* D = Dolly.Get())
	{
		return D->GetMesh();
	}
	return GetMesh();
}

float ATrailerVehicle::GetCouplingYaw() const
{
	if (const ATrailerDolly* D = Dolly.Get())
	{
		return D->GetActorRotation().Yaw;
	}
	return GetActorRotation().Yaw;
}

void ATrailerVehicle::PlaceCouplingPointAt(const FVector& HitchLocation, float Yaw)
{
	// Dónde está el punto de enganche respecto del vehículo con el tren delantero DERECHO.
	// Ejemplo (acoplado): el ojo de la lanza, 2,6 m delante del plato y a 70 cm del piso.
	FVector Local = FVector::ZeroVector;
	if (const ATrailerDolly* D = Dolly.Get())
	{
		Local = D->GetActorTransform().InverseTransformPosition(D->GetDrawbarEye()->GetComponentLocation());
	}
	else
	{
		Local = GetActorTransform().InverseTransformPosition(KingpinPoint->GetComponentLocation());
	}
	const FRotator Rotation(0.f, Yaw, 0.f);
	TeleportWithDolly(FTransform(Rotation, HitchLocation - Rotation.RotateVector(Local)));
}

void ATrailerVehicle::TeleportWithDolly(const FTransform& NewTransform)
{
	auto Move = [&NewTransform](AActor* Actor)
	{
		Actor->SetActorTransform(NewTransform, false, nullptr, ETeleportType::TeleportPhysics);
		if (UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Actor->GetRootComponent()))
		{
			Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Body->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		}
	};
	// Caja y tren delantero comparten el origen: derechos, quedan en el mismo lugar y el plato
	// sigue armado tal como se creó.
	Move(this);
	if (ATrailerDolly* D = Dolly.Get())
	{
		Move(D);
	}
}

void ATrailerVehicle::SetBrakes(float Brake, bool bHandbrake)
{
	if (UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent())
	{
		Movement->SetBrakeInput(Brake);
		Movement->SetHandbrakeInput(bHandbrake);
	}
	if (ATrailerDolly* D = Dolly.Get())
	{
		D->SetBrakes(Brake, bHandbrake);
	}
}

void ATrailerVehicle::SetCoupled(bool bNewCoupled, USceneComponent* Hitch)
{
	bCoupled = bNewCoupled;

	// Acoplado: la lanza apunta al perno del camión (o cae, suelta) y el tren delantero frena igual.
	if (ATrailerDolly* D = Dolly.Get())
	{
		D->SetHitch(bCoupled ? Hitch : nullptr);
	}

	// Suelto = frenado: un semi sin el aire del tractor tiene los frenos de resorte aplicados.
	if (UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent())
	{
		Movement->SetParked(!bCoupled);
		Movement->SetHandbrakeInput(!bCoupled);
		Movement->SetBrakeInput(0.f);
	}

	// Luces: con corriente solo enganchado (el camión les copia el estado en cada cuadro).
	if (Lights)
	{
		Lights->SetPowered(bCoupled);
	}

	// Patas: enganchado no tocan el piso (sin colisión); suelto vuelven a apoyar.
	if (FBodyInstance* Body = LegsShapeIndex >= 0 ? GetMesh()->GetBodyInstance(TEXT("root")) : nullptr)
	{
		Body->SetShapeCollisionEnabled(LegsShapeIndex, bCoupled ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	}
}

void ATrailerVehicle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Target = bCoupled ? 1.f : 0.f;
	LegsRetractAlpha = FMath::FInterpConstantTo(LegsRetractAlpha, Target, DeltaSeconds, 1.f / FMath::Max(LegsMoveTime, 0.1f));
}
