// SFrontEndWidget_Pages.cpp
// Secciones del menú con contenido propio: Garages (D-071), Partidas guardadas y Configuración (D-064).
// Garages: los galpones del jugador (el de arranque y los que compró), con cuántos camiones entran en cada uno. No se
// venden; para comprar otro se va hasta el galpón y se usa el cartel de venta (F).
// (Partidas guardadas y Configuración: todavía "Próximamente"; se completan en las partes B y C del menú.)

#include "UI/Menu/SFrontEndWidget.h"
#include "Gameplay/Economy/GarageSubsystem.h"
#include "Styling/CoreStyle.h"
#include "UI/Menu/FrontEndComponent.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "World/Garage/GarageTypes.h"

#define LOCTEXT_NAMESPACE "ArgenTruckMenu"

namespace
{
	FSlateFontInfo PageFont(const ANSICHAR* Typeface, int32 Size)
	{
		return FCoreStyle::GetDefaultFontStyle(Typeface, Size);
	}
}

TSharedRef<SWidget> SFrontEndWidget::BuildGaragesPage()
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	GarageList = SNew(SVerticalBox);
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(STextBlock).Text(LOCTEXT("GarageTitle", "Garages")).Font(PageFont("Bold", 28)).ColorAndOpacity(TextColor())
		]
		// Resumen. Ejemplo: "2 galpones · lugar para 6 camiones".
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 8.f, 0.f, 0.f)
		[
			SNew(STextBlock).Font(PageFont("Regular", 15)).ColorAndOpacity(TextDim())
			.Text_Lambda([Weak]()
			{
				const UFrontEndComponent* C = Weak.Get();
				const UGarageSubsystem* Garages = C ? UGarageSubsystem::Get(C) : nullptr;
				const UGarageCatalog* Catalog = C ? C->GetGarageCatalog() : nullptr;
				if (!Garages || Garages->GetOwnedGarages().IsEmpty())
				{
					return LOCTEXT("GarageNone", "Todavía no tenés galpones: empezá una nueva partida.");
				}
				int32 Slots = 0;
				for (const FName Id : Garages->GetOwnedGarages())
				{
					const FGarageSite* Site = Catalog ? Catalog->Find(Id) : nullptr;
					Slots += Site ? Site->Slots : 0;
				}
				return FText::Format(LOCTEXT("GarageSummary", "{0} {0}|plural(one=galpón,other=galpones)  ·  lugar para {1} camiones"),
					FText::AsNumber(Garages->GetOwnedGarages().Num()), FText::AsNumber(Slots));
			})
		]
		+ SVerticalBox::Slot().FillHeight(1.f).Padding(0.f, 22.f, 0.f, 0.f)
		[
			SNew(SScrollBox)
			+ SScrollBox::Slot()[GarageList.ToSharedRef()]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 16.f, 0.f, 0.f)
		[
			SNew(STextBlock).Font(PageFont("Regular", 13)).ColorAndOpacity(TextDim()).AutoWrapText(true)
			.Text(LOCTEXT("GarageHint", "Cada pueblo tiene un galpón. Para comprar otro, andá hasta su entrada y usá el cartel SE VENDE (F): "
				"suma lugar para 3 camiones más. Los galpones no se venden."))
		];
}

void SFrontEndWidget::RebuildGarageList()
{
	const UFrontEndComponent* O = Owner.Get();
	const UGarageSubsystem* Garages = O ? UGarageSubsystem::Get(O) : nullptr;
	const UGarageCatalog* Catalog = O ? O->GetGarageCatalog() : nullptr;
	if (!GarageList.IsValid() || !Garages)
	{
		return;
	}
	// Una tarjeta por galpón. Ejemplo: "Junín  ·  GALPÓN INICIAL" / "Buenos Aires  ·  3 camiones".
	GarageList->ClearChildren();
	for (const FName Id : Garages->GetOwnedGarages())
	{
		const FGarageSite* Site = Catalog ? Catalog->Find(Id) : nullptr;
		const bool bHome = Id == Garages->GetHomeGarage();
		GarageList->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, 10.f)
		[
			SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(FLinearColor(1.f, 1.f, 1.f, 0.05f)).Padding(FMargin(22.f, 16.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(STextBlock).Text(FText::FromString(Site ? Site->Town : Id.ToString())).Font(PageFont("Bold", 20)).ColorAndOpacity(TextColor())
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(14.f, 0.f, 0.f, 0.f)
					[
						SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(Accent() * FLinearColor(1.f, 1.f, 1.f, 0.18f)).Padding(FMargin(10.f, 3.f))
						.Visibility(bHome ? EVisibility::Visible : EVisibility::Collapsed)
						[
							SNew(STextBlock).Text(LOCTEXT("GarageHome", "GALPÓN INICIAL")).Font(PageFont("Bold", 10)).ColorAndOpacity(Accent())
						]
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 4.f, 0.f, 0.f)
				[
					SNew(STextBlock).Font(PageFont("Regular", 13)).ColorAndOpacity(TextDim())
					.Text(FText::Format(LOCTEXT("GarageLine", "{0}  ·  lugar para {1} camiones"),
						FText::FromString(Site ? Site->Province : FString()), FText::AsNumber(Site ? Site->Slots : 0)))
				]
			]
		];
	}
}

TSharedRef<SWidget> SFrontEndWidget::BuildSavesPage()
{
	return BuildComingSoon(LOCTEXT("SavesTitle", "Partidas guardadas"),
		LOCTEXT("SavesBody", "Acá vas a ver tus partidas guardadas, cargar la que quieras, empezar una nueva o borrar las que ya no uses."));
}

TSharedRef<SWidget> SFrontEndWidget::BuildSettingsPage()
{
	return BuildComingSoon(LOCTEXT("SettingsTitle", "Configuración"),
		LOCTEXT("SettingsBody", "Generales, Gráficos, Sonido y Conducción (teclado y ratón; mando y volante más adelante)."));
}

#undef LOCTEXT_NAMESPACE
