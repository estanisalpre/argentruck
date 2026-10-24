// RoadSign.cpp
// Arma el cartel de destinos: la chapa según cuántos renglones hay, y en cada renglón flecha, ciudad y km.

#include "World/RoadSign.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
	/**
	 * Ángulo de la flecha como la ve el que maneja (0 = derecha, 90 = arriba) y de qué lado va.
	 * Ejemplo: Left -> 180°, a la izquierda del nombre; StraightRight -> 45°, a la derecha del número.
	 */
	float ArrowAngle(ERoadSignArrow Arrow)
	{
		switch (Arrow)
		{
		case ERoadSignArrow::Right: return 0.f;
		case ERoadSignArrow::StraightRight: return 45.f;
		case ERoadSignArrow::Straight: return 90.f;
		case ERoadSignArrow::StraightLeft: return 135.f;
		case ERoadSignArrow::Left: return 180.f;
		default: return 0.f;
		}
	}

	bool ArrowOnLeft(ERoadSignArrow Arrow)
	{
		return Arrow == ERoadSignArrow::Left || Arrow == ERoadSignArrow::Straight || Arrow == ERoadSignArrow::StraightLeft;
	}

	bool ArrowOnRight(ERoadSignArrow Arrow)
	{
		return Arrow == ERoadSignArrow::Right || Arrow == ERoadSignArrow::StraightRight;
	}
}

ARoadSign::ARoadSign()
{
	PrimaryActorTick.bCanEverTick = false;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	SetRootComponent(Root);

	Panel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Panel"));
	Panel->SetupAttachment(Root);
	Panel->SetMobility(EComponentMobility::Static);

	// Lo de cada renglón se crea de entrada (4 de cada uno) y se oculta lo que no se usa.
	for (int32 Index = 0; Index < MaxRows; ++Index)
	{
		auto MakeText = [this, Root](const FString& Name)
		{
			UTextRenderComponent* Text = CreateDefaultSubobject<UTextRenderComponent>(*Name);
			Text->SetupAttachment(Root);
			Text->SetMobility(EComponentMobility::Static);
			Text->SetVerticalAlignment(EVRTA_TextTop);
			Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Text->SetCastShadow(false);
			return Text;
		};
		NameTexts.Add(MakeText(FString::Printf(TEXT("Name%d"), Index)));
		KmTexts.Add(MakeText(FString::Printf(TEXT("Km%d"), Index)));

		UStaticMeshComponent* Arrow = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Arrow%d"), Index));
		Arrow->SetupAttachment(Root);
		Arrow->SetMobility(EComponentMobility::Static);
		Arrow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Arrow->SetCastShadow(false);
		Arrows.Add(Arrow);
	}
}

void ARoadSign::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Rebuild();
}

void ARoadSign::SetRows(const TArray<FRoadSignRow>& NewRows)
{
	Rows = NewRows;
	Rebuild();
}

void ARoadSign::Rebuild()
{
	const int32 Count = Style ? FMath::Clamp(Rows.Num(), 0, MaxRows) : 0;
	Panel->SetStaticMesh(Count > 0 && Style->PanelMeshes.IsValidIndex(Count - 1) ? Style->PanelMeshes[Count - 1].Get() : nullptr);

	// Renglones de arriba hacia abajo. Ejemplo (3 renglones de 42 cm, margen 14, chapa desde 120 cm):
	// la chapa mide 154 cm y el de arriba está centrado en 120 + 154 - 14 - 21 = 239 cm.
	float TopRowZ = 0.f, WorldSize = 1.f, CapOffset = 0.f;
	if (Count > 0)
	{
		const float PanelHeight = Count * Style->RowSpacing + 2.f * Style->PanelPadding;
		TopRowZ = Style->PanelBottomZ + PanelHeight - Style->PanelPadding - Style->RowSpacing * 0.5f;
		// Tamaño del texto = alto de la línea; las mayúsculas miden LetterHeight y quedan centradas en el renglón.
		WorldSize = Style->LetterHeight / FMath::Max(0.05f, Style->CapRatio);
		CapOffset = (Style->CapTopRatio + Style->CapRatio * 0.5f) * WorldSize;
	}

	for (int32 Index = 0; Index < MaxRows; ++Index)
	{
		UTextRenderComponent* Name = NameTexts.IsValidIndex(Index) ? NameTexts[Index].Get() : nullptr;
		UTextRenderComponent* Km = KmTexts.IsValidIndex(Index) ? KmTexts[Index].Get() : nullptr;
		UStaticMeshComponent* Arrow = Arrows.IsValidIndex(Index) ? Arrows[Index].Get() : nullptr;
		if (!Name || !Km || !Arrow)
		{
			continue;
		}
		const bool bUsed = Index < Count;
		Name->SetVisibility(bUsed);
		Km->SetVisibility(bUsed && Rows[FMath::Min(Index, Rows.Num() - 1)].DistanceKm >= 0);
		Arrow->SetVisibility(bUsed && Rows[FMath::Min(Index, Rows.Num() - 1)].Arrow != ERoadSignArrow::None);
		if (!bUsed)
		{
			continue;
		}
		const FRoadSignRow& Row = Rows[Index];
		const float Z = TopRowZ - Index * Style->RowSpacing;
		const float TextX = Style->FaceX + 0.4f;   // apenas adelante de la chapa (sin parpadeo)

		// Las y del estilo son "a la derecha del que lee" = -Y del actor (lo mira desde +X).
		auto ToY = [](float RightOfReader) { return -RightOfReader; };

		// Flecha: la malla apunta a la derecha del que lee; se gira sobre el eje que mira al conductor (girar -A sobre
		// +X lleva la derecha del que lee, -Y, hacia arriba). Ejemplo: Straight -> 90°, apunta hacia arriba.
		Arrow->SetStaticMesh(Style->ArrowMesh);
		const float ArrowY = ArrowOnRight(Row.Arrow) ? Style->ArrowRightY : Style->ArrowLeftY;
		Arrow->SetRelativeLocationAndRotation(FVector(Style->FaceX + 0.3f, ToY(ArrowY), Z),
			FQuat(FVector::ForwardVector, -FMath::DegreesToRadians(ArrowAngle(Row.Arrow))));

		auto Setup = [this, WorldSize](UTextRenderComponent* Text, const FText& Value, EHorizTextAligment Align)
		{
			if (Style->Font)
			{
				Text->SetFont(Style->Font);
			}
			if (Style->TextMaterial)
			{
				Text->SetTextMaterial(Style->TextMaterial);
			}
			Text->SetTextRenderColor(Style->TextColor.ToFColor(true));
			Text->SetWorldSize(WorldSize);
			Text->SetHorizontalAlignment(Align);
			Text->SetText(Value);
			Text->SetXScale(1.f);
			Text->SetYScale(1.f);
		};

		// Número: alineado a la derecha (antes de la flecha si va a la derecha).
		const float KmRight = ArrowOnRight(Row.Arrow) ? Style->KmRightY : Style->KmRightNoArrowY;
		if (Row.DistanceKm >= 0)
		{
			Setup(Km, FText::AsNumber(Row.DistanceKm, &FNumberFormattingOptions::DefaultNoGrouping()), EHTA_Right);
			Km->SetRelativeLocation(FVector(TextX, ToY(KmRight), Z + CapOffset));
		}

		// Nombre: desde la izquierda (después de la flecha si va a la izquierda); si es largo se angosta para no
		// pisar el número. Ejemplo: "SAN ANTONIO DE ARECO" en un cartel de 2,6 m entra angostado.
		const float NameLeft = ArrowOnLeft(Row.Arrow) ? Style->NameLeftY : Style->NameLeftNoArrowY;
		Setup(Name, Row.Place.ToUpper(), EHTA_Left);
		Name->SetRelativeLocation(FVector(TextX, ToY(NameLeft), Z + CapOffset));
		const float MaxWidth = KmRight - (Row.DistanceKm >= 0 ? Style->KmReservedWidth + Style->NameKmGap : 0.f) - NameLeft;
		const float Width = Name->GetTextLocalSize().Y;
		if (Width > MaxWidth && MaxWidth > 1.f)
		{
			Name->SetXScale(MaxWidth / Width);
		}
	}
}
