// TrafficVehicle.cpp
// Caja (o malla) de un vehículo del tránsito, movida por el subsistema. Se recicla (T3): Setup lo rearma
// con otro tipo cuando vuelve a aparecer.

#include "Traffic/TrafficVehicle.h"
#include "Traffic/TrafficTypes.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/IConsoleManager.h"

namespace
{
	TAutoConsoleVariable<int32> CVarTrafficShadows(
		TEXT("ArgenTruck.TransitoSombras"), 1,
		TEXT("Sombras de los vehículos del tránsito: 1 = sí, 0 = no (para medir; vale para los que aparecen después)."));
}

float FTrafficSpeedLimitRow::Get(ETrafficVehicleKind Kind) const
{
	switch (Kind)
	{
	case ETrafficVehicleKind::Moto: return MotoKmh;
	case ETrafficVehicleKind::Pickup: return PickupKmh;
	case ETrafficVehicleKind::Van: return VanKmh;
	case ETrafficVehicleKind::Truck: return TruckKmh;
	case ETrafficVehicleKind::Bus: return BusKmh;
	default: return CarKmh;
	}
}

ATrafficVehicle::ATrafficVehicle()
{
	PrimaryActorTick.bCanEverTick = false;   // lo mueve el subsistema
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	RootComponent = Root;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetMobility(EComponentMobility::Movable);
	// Choca con el jugador y lo demás, pero no simula física (la pone el subsistema donde corresponde).
	Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Body->SetSimulatePhysics(false);
	Body->SetCanEverAffectNavigation(false);
	// Sin avisos de superposición: moverlo cada cuadro los buscaría contra todo lo de alrededor (plantas,
	// alambrados: decenas de miles de instancias) y es caro. El choque (bloqueo) sigue igual.
	Body->SetGenerateOverlapEvents(false);
}

void ATrafficVehicle::Setup(const UTrafficVehicleSpec* Spec, UMaterialInterface* Material)
{
	if (!Spec)
	{
		return;
	}
	Body->SetStaticMesh(Spec->Mesh);
	Body->SetCastShadow(CVarTrafficShadows.GetValueOnGameThread() > 0);
	if (!Spec->bStretchMesh)
	{
		// Modelo de verdad: ya tiene su tamaño y el origen en el piso. El color de la pintura va al
		// material M_TV_Paint por Custom Primitive Data (0..2), sin material dinámico.
		Body->EmptyOverrideMaterials();   // si antes fue una caja de prueba (reciclado), tenía su material
		Body->SetRelativeScale3D(FVector::OneVector);
		Body->SetRelativeLocation(FVector::ZeroVector);
		Body->SetCustomPrimitiveDataVector3(0, FVector(Spec->Color.R, Spec->Color.G, Spec->Color.B));
		SetupWheels(Spec);
		return;
	}
	SetupWheels(nullptr);
	// Cubo de 1 m (el básico del motor) estirado al tamaño; el piso del vehículo en el origen del actor.
	const FVector SizeCm = Spec->SizeM * 100.0;
	Body->SetRelativeScale3D(SizeCm / 100.0);
	Body->SetRelativeLocation(FVector(0.0, 0.0, SizeCm.Z * 0.5));
	if (Material)
	{
		if (!ColorMaterial || ColorMaterial->Parent != Material)
		{
			ColorMaterial = UMaterialInstanceDynamic::Create(Material, this);
		}
		ColorMaterial->SetVectorParameterValue(TEXT("Color"), Spec->Color);
		Body->SetMaterial(0, ColorMaterial);
	}
}

void ATrafficVehicle::SetupWheels(const UTrafficVehicleSpec* Spec)
{
	const int32 Count = Spec && Spec->WheelMesh ? Spec->WheelOffsets.Num() : 0;
	while (Wheels.Num() < Count)
	{
		UStaticMeshComponent* Wheel = NewObject<UStaticMeshComponent>(this);
		Wheel->SetupAttachment(Body);
		Wheel->SetMobility(EComponentMobility::Movable);
		Wheel->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // choca la carrocería (caja simple)
		Wheel->SetGenerateOverlapEvents(false);
		Wheel->SetCanEverAffectNavigation(false);
		Wheel->RegisterComponent();
		Wheels.Add(Wheel);
	}
	for (int32 I = 0; I < Wheels.Num(); ++I)
	{
		UStaticMeshComponent* Wheel = Wheels[I];
		const bool bUsed = I < Count;
		Wheel->SetVisibility(bUsed);
		if (!bUsed)
		{
			continue;
		}
		const FVector& Offset = Spec->WheelOffsets[I];
		Wheel->SetStaticMesh(Spec->WheelMesh);
		Wheel->SetCastShadow(CVarTrafficShadows.GetValueOnGameThread() > 0);
		Wheel->SetRelativeLocation(Offset);
		// La malla es una rueda IZQUIERDA: las del lado derecho (Y > 0 en Unreal) se espejan.
		Wheel->SetRelativeScale3D(FVector(1.0, Offset.Y > 0.0 ? -1.0 : 1.0, 1.0));
	}
	WheelRadius = Spec ? Spec->WheelRadius : 35.f;
	WheelAngle = 0.f;
}

void ATrafficVehicle::MoveTo(const FVector& Location, const FVector& Direction, float Distance)
{
	// TeleportPhysics: lo que tenga física alrededor no recibe un "golpe" por el salto de cada cuadro.
	SetActorLocationAndRotation(Location, Direction.Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
	if (Distance != 0.f && Wheels.Num())
	{
		// Rodar: ángulo = distancia / radio. Hacia adelante, la parte de arriba de la rueda va para adelante.
		WheelAngle = FMath::Fmod(WheelAngle - FMath::RadiansToDegrees(Distance / FMath::Max(WheelRadius, 1.f)), 360.f);
		for (UStaticMeshComponent* Wheel : Wheels)
		{
			if (Wheel->IsVisible())
			{
				Wheel->SetRelativeRotation(FRotator(WheelAngle, 0.0, 0.0));
			}
		}
	}
}
