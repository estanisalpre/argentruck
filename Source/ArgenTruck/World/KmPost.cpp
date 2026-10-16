// KmPost.cpp
// Armado del mojón: poste, placa, banda y los cuatro textos (ruta y km, de los dos lados).
// Ejes: la placa mira hacia +X (adelante del actor); el cubo del motor mide 1 m y está centrado.

#include "World/KmPost.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
	UStaticMeshComponent* MakeBox(AActor* Owner, USceneComponent* Parent, const TCHAR* Name)
	{
		UStaticMeshComponent* Box = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Box->SetupAttachment(Parent);
		Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // no traba al camión
		Box->SetMobility(EComponentMobility::Static);
		return Box;
	}

	UTextRenderComponent* MakeText(AActor* Owner, USceneComponent* Parent, const TCHAR* Name)
	{
		UTextRenderComponent* Text = Owner->CreateDefaultSubobject<UTextRenderComponent>(Name);
		Text->SetupAttachment(Parent);
		Text->SetHorizontalAlignment(EHTA_Center);
		Text->SetVerticalAlignment(EVRTA_TextCenter);
		Text->SetMobility(EComponentMobility::Static);
		return Text;
	}
}

AKmPost::AKmPost()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Root->SetMobility(EComponentMobility::Static);
	Post = MakeBox(this, Root, TEXT("Post"));
	Plate = MakeBox(this, Root, TEXT("Plate"));
	Band = MakeBox(this, Root, TEXT("Band"));
	RouteFront = MakeText(this, Root, TEXT("RouteFront"));
	KmFront = MakeText(this, Root, TEXT("KmFront"));
	RouteBack = MakeText(this, Root, TEXT("RouteBack"));
	KmBack = MakeText(this, Root, TEXT("KmBack"));
}

void AKmPost::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	const double W = PlateSizeCm.X, H = PlateSizeCm.Y, T = 2.0;   // espesor de la placa: 2 cm
	const double Top = TopHeightCm;
	const double PlateCenterZ = Top - H * 0.5;

	for (UStaticMeshComponent* Box : {Post.Get(), Plate.Get(), Band.Get()})
	{
		Box->SetStaticMesh(BoxMesh);
	}
	// Poste debajo de la placa (así no tapa ninguna de las dos caras), desde 30 cm bajo tierra.
	const double PostTop = Top - H + 2.0;
	Post->SetRelativeLocation(FVector(0.0, 0.0, (PostTop - 30.0) * 0.5));
	Post->SetRelativeScale3D(FVector(PostWidthCm, PostWidthCm, PostTop + 30.0) / 100.0);
	Post->SetMaterial(0, PostMaterial);
	// Placa blanca y la banda negra de arriba (apenas más gruesa, así se ve de los dos lados).
	Plate->SetRelativeLocation(FVector(0.0, 0.0, PlateCenterZ));
	Plate->SetRelativeScale3D(FVector(T, W, H) / 100.0);
	Plate->SetMaterial(0, PlateMaterial);
	Band->SetRelativeLocation(FVector(0.0, 0.0, Top - BandHeightCm * 0.5));
	Band->SetRelativeScale3D(FVector(T + 0.4, W, BandHeightCm) / 100.0);
	Band->SetMaterial(0, BandMaterial);

	// Textos: ruta en blanco sobre la banda, km en negro grande abajo. Adelante (+X) y atrás (-X).
	const FText Route = FText::FromString(RouteRef);
	const FText Number = FText::AsNumber(Km, &FNumberFormattingOptions::DefaultNoGrouping());
	const double KmZ = (Top - BandHeightCm - (Top - H)) * 0.5 + (Top - H);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const double X = (T * 0.5 + 0.6) * (Side == 0 ? 1.0 : -1.0);
		const FRotator Facing(0.0, Side == 0 ? 0.0 : 180.0, 0.0);
		UTextRenderComponent* RouteText = Side == 0 ? RouteFront : RouteBack;
		UTextRenderComponent* KmText = Side == 0 ? KmFront : KmBack;
		RouteText->SetText(Route);
		RouteText->SetTextRenderColor(FColor::White);
		RouteText->SetWorldSize(BandHeightCm * 0.7);
		RouteText->SetRelativeLocationAndRotation(FVector(X, 0.0, Top - BandHeightCm * 0.5), Facing);
		KmText->SetText(Number);
		KmText->SetTextRenderColor(FColor(10, 10, 10));
		KmText->SetWorldSize((H - BandHeightCm) * 0.62);
		KmText->SetRelativeLocationAndRotation(FVector(X, 0.0, KmZ), Facing);
	}
}
