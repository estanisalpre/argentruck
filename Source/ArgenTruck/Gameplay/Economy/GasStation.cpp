// GasStation.cpp
// Arma la estación a partir de los sockets de su malla: surtidores, caja y números del cartel.

#include "Gameplay/Economy/GasStation.h"
#include "Components/ChildActorComponent.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshSocket.h"
#include "Gameplay/Economy/FuelPump.h"
#include "Gameplay/Economy/ShopCounter.h"

AGasStation::AGasStation()
{
	PrimaryActorTick.bCanEverTick = false;
	Tags.Add(TEXT("NoPlants"));   // el campo no planta cultivos ni yuyos sobre la estación (D-060)

	Structure = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Structure"));
	SetRootComponent(Structure);
	Structure->SetMobility(EComponentMobility::Static);

	Glass = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Glass"));
	Glass->SetupAttachment(Structure);
	Glass->SetMobility(EComponentMobility::Static);
	Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // la colisión de los vidrios va en la estructura
	Glass->SetCastShadow(false);
}

void AGasStation::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	const UStaticMesh* Mesh = Structure->GetStaticMesh();
	if (!Mesh)
	{
		return;
	}

	// Lo que se crea acá se marca como del "construction script": Unreal lo borra y lo vuelve a
	// crear cada vez que la estación se mueve o cambia (no se acumulan surtidores).
	const FText Price = PriceText();
	int32 PumpCount = 0;
	for (const UStaticMeshSocket* Socket : Mesh->Sockets)
	{
		if (!Socket)
		{
			continue;
		}
		const FString Name = Socket->SocketName.ToString();
		const FTransform Relative(Socket->RelativeRotation, Socket->RelativeLocation);

		// Surtidores: la isla va a lo largo de X (igual que en Blender).
		if (PumpClass && Name.StartsWith(PumpSocketPrefix))
		{
			AddChildActor(PumpClass, Relative, *FString::Printf(TEXT("Pump_%02d"), ++PumpCount));
		}
		// Números del cartel: "PriceDigits_<fila>_<cara>". La fila del gasoil muestra el precio.
		else if (Name.StartsWith(PriceSocketPrefix))
		{
			TArray<FString> Parts;
			Name.RightChop(PriceSocketPrefix.Len()).ParseIntoArray(Parts, TEXT("_"));
			const int32 Row = Parts.Num() > 0 ? FCString::Atoi(*Parts[0]) : -1;
			UTextRenderComponent* Text = NewObject<UTextRenderComponent>(this, *(TEXT("Price_") + Name));
			Text->CreationMethod = EComponentCreationMethod::UserConstructionScript;
			Text->SetupAttachment(Structure);
			Text->SetRelativeTransform(Relative);
			Text->SetHorizontalAlignment(EHTA_Center);
			Text->SetVerticalAlignment(EVRTA_TextCenter);
			Text->SetWorldSize(PriceTextSize);
			Text->SetTextRenderColor(PriceColor);
			Text->SetText(Row == DieselRow ? Price : FText::FromString(TEXT("- - -")));
			Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Text->RegisterComponent();
		}
	}

	// Manchas de aceite y frenadas, sorteadas con la posición de la estación (siempre iguales ahí).
	const FVector Here = GetActorLocation();
	FRandomStream Rand(static_cast<int32>(GetTypeHash(FIntVector(FMath::RoundToInt(Here.X / 100.0), FMath::RoundToInt(Here.Y / 100.0), 7))));
	int32 DecalCount = 0;
	auto DecalName = [&DecalCount]() { return FName(*FString::Printf(TEXT("Decal_%02d"), DecalCount++)); };
	for (const UStaticMeshSocket* Socket : Mesh->Sockets)
	{
		if (!Socket)
		{
			continue;
		}
		const FString Name = Socket->SocketName.ToString();
		const FVector P = Socket->RelativeLocation;
		if (OilDecal && Name.StartsWith(PumpSocketPrefix))
		{
			// Junto a la isla (la isla va a lo largo de X): en el carril de un lado o del otro.
			const int32 N = Rand.RandRange(1, 2);
			for (int32 K = 0; K < N; ++K)
			{
				const FVector At = P + FVector(Rand.FRandRange(-400.f, 400.f), (Rand.FRand() < 0.5f ? -1.f : 1.f) * Rand.FRandRange(150.f, 260.f), 0.f);
				const float Size = Rand.FRandRange(80.f, 180.f);
				AddDecal(OilDecal, At, Rand.FRandRange(0.f, 360.f), FVector2D(Size, Size * Rand.FRandRange(0.6f, 1.f)), DecalName());
			}
		}
		else if (OilDecal && (Name.StartsWith(TEXT("CarStall_")) || Name.StartsWith(TEXT("TruckStall_"))) && Rand.FRand() < StallOilChance)
		{
			const float Size = Rand.FRandRange(70.f, 150.f);
			AddDecal(OilDecal, P + FVector(Rand.FRandRange(-80.f, 80.f), Rand.FRandRange(-80.f, 80.f), 0.f), Rand.FRandRange(0.f, 360.f),
				FVector2D(Size, Size * 0.8f), DecalName());
		}
	}
	if (SkidDecal)
	{
		// En la entrada: entre el frente del lote y los surtidores (en la malla, el lote va hacia -Y).
		const FBox Bounds = Mesh->GetBoundingBox();
		const int32 N = Rand.RandRange(1, 2);
		for (int32 K = 0; K < N; ++K)
		{
			const FVector At(Rand.FRandRange(Bounds.Min.X * 0.6, Bounds.Max.X * 0.6), Rand.FRandRange(-900.f, -300.f), 0.f);
			AddDecal(SkidDecal, At, Rand.FRandRange(-25.f, 25.f), FVector2D(Rand.FRandRange(600.f, 1200.f), 190.f), DecalName());
		}
	}

	// Caja: en su socket, girada para que el vendedor (a +Y del mostrador, como lo pone
	// AShopCounter) quede del lado donde está el socket del vendedor.
	const UStaticMeshSocket* Counter = Mesh->FindSocket(CounterSocket);
	if (CounterClass && Counter)
	{
		const UStaticMeshSocket* Vendor = Mesh->FindSocket(VendorSocket);
		FRotator Rotation = Counter->RelativeRotation;
		if (Vendor)
		{
			const FVector ToVendor = Vendor->RelativeLocation - Counter->RelativeLocation;
			if (ToVendor.SizeSquared2D() > 1.f)
			{
				Rotation = FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(ToVendor.Y, ToVendor.X)) - 90.f, 0.f);
			}
		}
		AddChildActor(CounterClass, FTransform(Rotation, Counter->RelativeLocation), TEXT("ShopCounter"));
	}
}

void AGasStation::AddChildActor(TSubclassOf<AActor> Class, const FTransform& RelativeTransform, FName Name)
{
	UChildActorComponent* Child = NewObject<UChildActorComponent>(this, Name);
	Child->CreationMethod = EComponentCreationMethod::UserConstructionScript;
	Child->SetupAttachment(Structure);
	Child->SetRelativeTransform(RelativeTransform);
	Child->SetChildActorClass(Class);
	Child->RegisterComponent();
}

void AGasStation::AddDecal(UMaterialInterface* Material, const FVector& Location, float Yaw, const FVector2D& SizeCm, FName Name)
{
	// El decal proyecta a lo largo de su X: girado 90° hacia abajo, su Y y Z quedan en el piso.
	// DecalSize = (medio espesor de la proyección, medio largo, medio ancho), cm.
	UDecalComponent* Decal = NewObject<UDecalComponent>(this, Name);
	Decal->CreationMethod = EComponentCreationMethod::UserConstructionScript;
	Decal->SetupAttachment(Structure);
	Decal->SetDecalMaterial(Material);
	Decal->DecalSize = FVector(60.f, SizeCm.X * 0.5f, SizeCm.Y * 0.5f);
	Decal->SetRelativeLocationAndRotation(Location + FVector(0.f, 0.f, 20.f), FRotator(-90.f, Yaw, 0.f));
	Decal->SetFadeScreenSize(0.004f);   // de lejos no se dibuja (casi nada de costo)
	Decal->RegisterComponent();
}

FText AGasStation::PriceText() const
{
	const AFuelPump* Pump = PumpClass ? PumpClass->GetDefaultObject<AFuelPump>() : nullptr;
	if (!Pump)
	{
		return FText::FromString(TEXT("- - -"));
	}
	// Ejemplo: 1500 -> "$ 1.500" (punto de miles, como en Argentina).
	FString Digits = FString::Printf(TEXT("%lld"), Pump->GetPricePerLiter());
	for (int32 i = Digits.Len() - 3; i > 0; i -= 3)
	{
		Digits.InsertAt(i, TEXT("."));
	}
	return FText::FromString(TEXT("$ ") + Digits);
}
