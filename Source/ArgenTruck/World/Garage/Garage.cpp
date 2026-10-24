// Garage.cpp
// Arma el galpón con su lugar (DA_GarageLayout), el cartel de venta y la compra con F.

#include "World/Garage/Garage.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Core/SaveGameSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Gameplay/Economy/GarageSubsystem.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "World/Garage/GarageTypes.h"

#define LOCTEXT_NAMESPACE "Garage"

AGarage::AGarage()
{
	PrimaryActorTick.bCanEverTick = false;
	Tags.Add(TEXT("NoPlants"));   // el campo no planta cultivos ni yuyos sobre el lugar (D-060)
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	SetRootComponent(Root);
}

void AGarage::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SignParts.Reset();
	SignBoard = nullptr;
	if (!Layout)
	{
		return;
	}
	// Lo que se crea acá es del "construction script": Unreal lo borra y lo vuelve a crear si el galpón cambia.
	auto Prepare = [this](UPrimitiveComponent* C)
	{
		C->CreationMethod = EComponentCreationMethod::UserConstructionScript;
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Static);
	};

	// 1. Las partes (galpón, pisos, alambrado, cubiertas...): una malla con todas sus copias.
	for (int32 I = 0; I < Layout->Parts.Num(); ++I)
	{
		const FGaragePart& Part = Layout->Parts[I];
		if (!Part.Mesh || Part.Transforms.IsEmpty())
		{
			continue;
		}
		UInstancedStaticMeshComponent* Ism = NewObject<UInstancedStaticMeshComponent>(this, *FString::Printf(TEXT("Part_%02d"), I));
		Prepare(Ism);
		Ism->SetStaticMesh(Part.Mesh);
		for (int32 Slot = 0; Slot < Part.Materials.Num(); ++Slot)
		{
			if (Part.Materials[Slot])
			{
				Ism->SetMaterial(Slot, Part.Materials[Slot]);
			}
		}
		Ism->SetCollisionEnabled(Part.bCollision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		if (!Part.bCollision)
		{
			Ism->SetCollisionResponseToAllChannels(ECR_Ignore);
		}
		if (Part.CullDistanceM > 0.f)
		{
			Ism->SetCullDistances(0, FMath::RoundToInt32(Part.CullDistanceM * 100.f));
		}
		Ism->bVisibleInRayTracing = false;
		Ism->RegisterComponent();
		Ism->AddInstances(Part.Transforms, false);
	}

	// 2. Manchas de aceite (el decal proyecta a lo largo de su X: girado 90° hacia abajo).
	for (int32 I = 0; Layout->OilDecal && I < Layout->Decals.Num(); ++I)
	{
		const FGarageDecal& D = Layout->Decals[I];
		UDecalComponent* Decal = NewObject<UDecalComponent>(this, *FString::Printf(TEXT("Oil_%02d"), I));
		Decal->CreationMethod = EComponentCreationMethod::UserConstructionScript;
		Decal->SetupAttachment(Root);
		Decal->SetDecalMaterial(Layout->OilDecal);
		Decal->DecalSize = FVector(60.f, D.SizeM * 50.f, D.SizeM * 35.f);
		Decal->SetRelativeLocationAndRotation(D.Location + FVector(0.f, 0.f, 20.f), FRotator(-90.f, D.Yaw, 0.f));
		Decal->SetFadeScreenSize(0.004f);
		Decal->RegisterComponent();
	}

	// 3. Entrada de tierra del portón a la calle: una losa inclinada (sube o baja hasta el alto de la calle).
	// Ejemplo: 6,5 m de largo y la calle 30 cm más alta -> sube 2,6°.
	if (Layout->DrivewayMesh && DrivewayLengthM > 0.f)
	{
		const float Length = DrivewayLengthM * 100.f;
		const float Pitch = FMath::RadiansToDegrees(FMath::Atan2(DrivewayDropM * 100.f, Length));
		UStaticMeshComponent* Drive = NewObject<UStaticMeshComponent>(this, TEXT("Driveway"));
		Prepare(Drive);
		Drive->SetStaticMesh(Layout->DrivewayMesh);
		if (Layout->DrivewayMaterial)
		{
			Drive->SetMaterial(0, Layout->DrivewayMaterial);
		}
		// El cubo mide 1 m: escala = medidas en m. Gira alrededor de X; en Unreal un giro positivo sobre X BAJA el +Y,
		// por eso -Pitch para que suba hacia la calle. El centro, a mitad de la subida (y medio metro abajo: 1 m de espesor).
		const FVector Center(0.f, Layout->GateY + Length * 0.5f, DrivewayDropM * 50.f - 50.f);
		Drive->SetRelativeTransform(FTransform(FRotator(0.f, 0.f, -Pitch), Center,
			FVector(Layout->GateHalfWidth * 2.f / 100.f, Length / 100.f / FMath::Cos(FMath::DegreesToRadians(Pitch)), 1.f)));
		Drive->bVisibleInRayTracing = false;
		Drive->RegisterComponent();
	}

	// 4. Cartel de venta: dos postes, la chapa y las letras (al frente, mirando a la calle = +Y del cartel).
	if (Layout->SignMesh)
	{
		const FVector Board = Layout->SignBoardSizeM * 100.f;
		const float Height = Layout->SignBoardHeightM * 100.f;
		auto Cube = [this, &Prepare](const TCHAR* Name, const FVector& Center, const FVector& SizeCm, UMaterialInterface* Material)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, Name);
			Prepare(C);
			C->SetStaticMesh(Layout->SignMesh);
			if (Material)
			{
				C->SetMaterial(0, Material);
			}
			C->SetRelativeTransform(FTransform(FQuat::Identity, Center, SizeCm / 100.f) * Layout->SignTransform);
			C->RegisterComponent();
			SignParts.Add(C);
			return C;
		};
		const float PostH = Height - Board.Z * 0.5f + 10.f;
		Cube(TEXT("SignPostL"), FVector(-Board.X * 0.42f, 0.f, PostH * 0.5f), FVector(10.f, 10.f, PostH), Layout->SignPostMaterial);
		Cube(TEXT("SignPostR"), FVector(Board.X * 0.42f, 0.f, PostH * 0.5f), FVector(10.f, 10.f, PostH), Layout->SignPostMaterial);
		SignBoard = Cube(TEXT("SignBoard"), FVector(0.f, -Board.Y * 0.5f - 6.f, Height), Board, Layout->SignBoardMaterial);

		// Letras: el texto se lee desde su +X; girado 90°, desde +Y (la calle). Ejemplo: "SE VENDE" / "$ 25.000.000".
		auto Text = [this](const TCHAR* Name, const FText& Value, float SizeCm, const FVector& At)
		{
			UTextRenderComponent* T = NewObject<UTextRenderComponent>(this, Name);
			T->CreationMethod = EComponentCreationMethod::UserConstructionScript;
			T->SetupAttachment(Root);
			T->SetRelativeTransform(FTransform(FRotator(0.f, 90.f, 0.f), At) * Layout->SignTransform);
			T->SetHorizontalAlignment(EHTA_Center);
			T->SetVerticalAlignment(EVRTA_TextCenter);
			T->SetWorldSize(SizeCm);
			T->SetTextRenderColor(Layout->SignTextColor);
			T->SetText(Value);
			T->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			T->RegisterComponent();
			SignParts.Add(T);
		};
		const float Front = 1.f;   // apenas delante de la chapa
		Text(TEXT("SignTitle"), LOCTEXT("ForSale", "SE VENDE"), Board.Z * 0.3f, FVector(0.f, Front, Height + Board.Z * 0.22f));
		Text(TEXT("SignPrice"), UWalletSubsystem::FormatPesos(Price), Board.Z * 0.2f, FVector(0.f, Front, Height - Board.Z * 0.08f));
		Text(TEXT("SignInfo"), FText::Format(LOCTEXT("SignInfo", "Galpón · {0} camiones"), FText::AsNumber(Slots)), Board.Z * 0.11f,
			FVector(0.f, Front, Height - Board.Z * 0.33f));
	}
}

void AGarage::BeginPlay()
{
	Super::BeginPlay();
	if (UGarageSubsystem* Garages = UGarageSubsystem::Get(this))
	{
		ChangedHandle = Garages->OnGaragesChanged.AddUObject(this, &AGarage::RefreshSign);
	}
	RefreshSign();
}

void AGarage::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UGarageSubsystem* Garages = UGarageSubsystem::Get(this))
	{
		Garages->OnGaragesChanged.Remove(ChangedHandle);
	}
	Super::EndPlay(Reason);
}

bool AGarage::IsOwnedByPlayer() const
{
	const UGarageSubsystem* Garages = UGarageSubsystem::Get(this);
	return Garages && Garages->IsOwned(GarageId);
}

void AGarage::RefreshSign()
{
	// Del jugador: sin cartel (ni se puede mirar para comprar).
	const bool bForSale = !IsOwnedByPlayer();
	for (USceneComponent* Part : SignParts)
	{
		if (Part)
		{
			Part->SetVisibility(bForSale);
		}
		if (UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Part))
		{
			Mesh->SetCollisionEnabled(bForSale ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		}
	}
}

bool AGarage::TryBuy(APlayerController* PC)
{
	UGarageSubsystem* Garages = UGarageSubsystem::Get(this);
	UWalletSubsystem* Wallet = UWalletSubsystem::Get(this);
	AArgenTruckPlayerController* Player = Cast<AArgenTruckPlayerController>(PC);
	if (!Garages || !Wallet || IsOwnedByPlayer())
	{
		return false;
	}
	if (Wallet->GetMoney() < Price)
	{
		// Ejemplo: "Te faltan $ 3.000.000 para comprar este galpón".
		if (Player)
		{
			Player->ShowMessage(FText::Format(LOCTEXT("NotEnough", "Te faltan {0} para comprar este galpón"),
				UWalletSubsystem::FormatPesos(Price - Wallet->GetMoney())), 3.5f);
		}
		return false;
	}
	if (!Garages->Buy(GarageId, Price))
	{
		return false;
	}
	if (Player)
	{
		Player->ShowMessage(FText::Format(LOCTEXT("Bought", "¡Compraste el galpón de {0}! Lugar para {1} camiones más"),
			FText::FromString(TownName), FText::AsNumber(Slots)), 4.f);
	}
	// Se guarda enseguida (una compra no se pierde aunque se cierre el juego).
	if (USaveGameSubsystem* Saves = GetGameInstance() ? GetGameInstance()->GetSubsystem<USaveGameSubsystem>() : nullptr)
	{
		Saves->SaveGame(GetWorld(), Player);
	}
	return true;
}

bool AGarage::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	return SignBoard && HitComponent == SignBoard && !IsOwnedByPlayer();
}

FText AGarage::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return FText::Format(LOCTEXT("Buy", "Comprar el galpón de {0} ({1})"), FText::FromString(TownName), UWalletSubsystem::FormatPesos(Price));
}

void AGarage::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	TryBuy(InstigatorPawn ? Cast<APlayerController>(InstigatorPawn->GetController()) : nullptr);
}

#undef LOCTEXT_NAMESPACE
