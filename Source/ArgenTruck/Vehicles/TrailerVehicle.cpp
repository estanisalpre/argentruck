// TrailerVehicle.cpp
// Semirremolque de Chaos: malla con física, animación de ruedas y frenado estando suelto.

#include "Vehicles/TrailerVehicle.h"
#include "Components/SkeletalMeshComponent.h"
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

	SetCoupled(false);
	LegsRetractAlpha = 0.f;
}

void ATrailerVehicle::SetCoupled(bool bNewCoupled)
{
	bCoupled = bNewCoupled;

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
	if (FBodyInstance* Body = GetMesh()->GetBodyInstance(TEXT("root")))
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
