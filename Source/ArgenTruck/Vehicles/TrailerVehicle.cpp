// TrailerVehicle.cpp
// Semirremolque de Chaos: malla con física, animación de ruedas y frenado estando suelto.
// Acoplado (D-057): además crea su tren delantero (ATrailerDolly) y lo une con el plato giratorio.
// Look (D-068): colores de DT_TrailerPaints (materiales dinámicos) y el nombre del dueño en la lona.

#include "Vehicles/TrailerVehicle.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/DataTable.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "PhysicsEngine/PhysicsConstraintComponent.h"
#include "ArgenTruck.h"
#include "Vehicles/TrailerDolly.h"
#include "Vehicles/TrailerPaint.h"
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

	// Carteles del nombre del dueño: centrados en su punto, sin choque ni sombra; ocultos hasta que
	// el modelo diga dónde van (bHasOwnerText) y haya un nombre.
	auto MakeText = [this, VehicleMesh](const TCHAR* Name)
	{
		UTextRenderComponent* Text = CreateDefaultSubobject<UTextRenderComponent>(Name);
		Text->SetupAttachment(VehicleMesh);
		Text->SetHorizontalAlignment(EHTA_Center);
		Text->SetVerticalAlignment(EVRTA_TextCenter);
		Text->SetWorldSize(35.f);
		Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Text->SetCastShadow(false);
		Text->SetVisibility(false);
		return Text;
	};
	OwnerTextLeft = MakeText(TEXT("OwnerTextLeft"));
	OwnerTextRight = MakeText(TEXT("OwnerTextRight"));
	OwnerTextBack = MakeText(TEXT("OwnerTextBack"));
}

void ATrailerVehicle::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyLook();
}

void ATrailerVehicle::SetLook(FName NewPaintId, const FText& NewOwnerText)
{
	PaintId = NewPaintId;
	OwnerText = NewOwnerText;
	ApplyLook();
}

void ATrailerVehicle::ApplyLook()
{
	// Colores: la fila pedida o, si no está, la primera de la tabla.
	const FTrailerPaint* Paint = nullptr;
	if (PaintTable)
	{
		if (!PaintId.IsNone())
		{
			Paint = PaintTable->FindRow<FTrailerPaint>(PaintId, TEXT("TrailerPaint"), false);
		}
		if (!Paint && PaintTable->GetRowNames().Num() > 0)
		{
			Paint = PaintTable->FindRow<FTrailerPaint>(PaintTable->GetRowNames()[0], TEXT("TrailerPaint"));
		}
	}
	// Colores: un material propio por acoplado (dinámico) en las ranuras pintables, solo JUGANDO (en el
	// editor se ven los del material, así el mapa no guarda materiales sueltos). Ejemplo: "M_Tarp" -> lona azul.
	UWorld* World = GetWorld();
	if (Paint && World && World->IsGameWorld())
	{
		auto PaintSlots = [this](UMeshComponent* Target, const TArray<FName>& Slots, const FLinearColor& Color)
		{
			for (const FName& Slot : Slots)
			{
				const int32 Index = Target ? Target->GetMaterialIndex(Slot) : INDEX_NONE;
				if (Index == INDEX_NONE)
				{
					continue;
				}
				// El material pintable de la ranura (o el que tenga) y, sobre él, uno dinámico de esta unidad.
				UMaterialInterface* Current = Target->GetMaterial(Index);
				UMaterialInstanceDynamic* Dynamic = Cast<UMaterialInstanceDynamic>(Current);
				if (!Dynamic)
				{
					const TObjectPtr<UMaterialInterface>* Wanted = PaintMaterials.Find(Slot);
					Dynamic = UMaterialInstanceDynamic::Create(Wanted && *Wanted ? Wanted->Get() : Current, Target);
					Target->SetMaterial(Index, Dynamic);
				}
				if (Dynamic)
				{
					Dynamic->SetVectorParameterValue(PaintParameterName, Color);
				}
			}
		};
		for (UMeshComponent* Target : {Cast<UMeshComponent>(GetMesh()), Dolly.IsValid() ? Cast<UMeshComponent>(Dolly->GetMesh()) : nullptr})
		{
			PaintSlots(Target, BodyPaintSlots, Paint->BodyColor);
			PaintSlots(Target, TarpPaintSlots, Paint->TarpColor);
		}
	}

	// Texto de la lona. Un nombre que no entra se achica (de los dos lados por igual).
	// Ejemplo: "TRANSPORTE ARGENTRUCK" a 35 cm mide ~5 m: entra en el costado (7 m) pero atrás (2,2 m) se achica.
	const bool bShow = bHasOwnerText && !OwnerText.IsEmptyOrWhitespace();
	const FColor TextColor = (Paint ? Paint->TextColor : FLinearColor::White).ToFColor(true);
	for (const TPair<UTextRenderComponent*, float>& Item : {TPair<UTextRenderComponent*, float>(OwnerTextLeft, SideTextMaxWidth),
		     TPair<UTextRenderComponent*, float>(OwnerTextRight, SideTextMaxWidth), TPair<UTextRenderComponent*, float>(OwnerTextBack, BackTextMaxWidth)})
	{
		UTextRenderComponent* Text = Item.Key;
		if (!Text)
		{
			continue;
		}
		Text->SetVisibility(bShow);
		if (!bShow)
		{
			continue;
		}
		Text->SetText(OwnerText);
		Text->SetTextRenderColor(TextColor);
		Text->SetXScale(1.f);
		Text->SetYScale(1.f);
		const float Width = Text->GetTextLocalSize().Y;
		if (Width > Item.Value)
		{
			const float Scale = Item.Value / Width;
			Text->SetXScale(Scale);
			Text->SetYScale(Scale);
		}
	}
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
	ApplyLook();   // ahora también el tren delantero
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
