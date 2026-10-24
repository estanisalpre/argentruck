// SFrontEndWidget.cpp
// Pantalla inicial, menú y pantalla de carga hechos con Slate (ver SFrontEndWidget.h).

#include "UI/Menu/SFrontEndWidget.h"
#include "UI/Menu/FrontEndComponent.h"
#include "UI/Menu/MenuStyle.h"
#include "Gameplay/Economy/GarageSubsystem.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/Texture2D.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "ArgenTruckMenu"

namespace
{
	/** Tipografía del motor (Roboto) en puntos. Ejemplo: Font("Bold", 48) para el título. */
	FSlateFontInfo Font(const ANSICHAR* Typeface, int32 Size)
	{
		return FCoreStyle::GetDefaultFontStyle(Typeface, Size);
	}

	/** Botón con fondo redondeado: normal, con el mouse encima y apretado. */
	FButtonStyle MakeButton(const FLinearColor& Normal, const FLinearColor& Hovered, const FLinearColor& Pressed, float Radius, const FMargin& Padding)
	{
		FButtonStyle Style;
		Style.SetNormal(FSlateRoundedBoxBrush(Normal, Radius));
		Style.SetHovered(FSlateRoundedBoxBrush(Hovered, Radius));
		Style.SetPressed(FSlateRoundedBoxBrush(Pressed, Radius));
		Style.SetDisabled(FSlateRoundedBoxBrush(Normal * FLinearColor(1.f, 1.f, 1.f, 0.4f), Radius));
		Style.SetNormalPadding(Padding);
		Style.SetPressedPadding(Padding + FMargin(0.f, 1.f, 0.f, -1.f));
		return Style;
	}

	/** Banda oscura semitransparente (para "degradados" escalonados detrás del texto). */
	TSharedRef<SWidget> Shade(const FSlateBrush* Brush, float Alpha)
	{
		return SNew(SBorder).BorderImage(Brush).BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, Alpha)).Padding(0.f);
	}
}

FLinearColor SFrontEndWidget::Accent() const { const UFrontEndComponent* O = Owner.Get(); return O && O->GetStyle() ? O->GetStyle()->Accent : FLinearColor(0.33f, 0.66f, 0.92f); }
FLinearColor SFrontEndWidget::TextColor() const { const UFrontEndComponent* O = Owner.Get(); return O && O->GetStyle() ? O->GetStyle()->Text : FLinearColor(0.95f, 0.96f, 0.97f); }
FLinearColor SFrontEndWidget::TextDim() const { const UFrontEndComponent* O = Owner.Get(); return O && O->GetStyle() ? O->GetStyle()->TextDim : FLinearColor(0.6f, 0.65f, 0.7f); }
FLinearColor SFrontEndWidget::PanelColor() const { const UFrontEndComponent* O = Owner.Get(); return O && O->GetStyle() ? O->GetStyle()->Panel : FLinearColor(0.01f, 0.015f, 0.02f, 0.82f); }
FLinearColor SFrontEndWidget::DangerColor() const { const UFrontEndComponent* O = Owner.Get(); return O && O->GetStyle() ? O->GetStyle()->Danger : FLinearColor(1.f, 0.36f, 0.3f); }

void SFrontEndWidget::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	const FLinearColor Acc = Accent();
	PrimaryButton = MakeButton(Acc, Acc * FLinearColor(1.15f, 1.15f, 1.15f, 1.f), Acc * FLinearColor(0.85f, 0.85f, 0.85f, 1.f), 10.f, FMargin(28.f, 14.f));
	NavButton = MakeButton(FLinearColor(1.f, 1.f, 1.f, 0.f), FLinearColor(1.f, 1.f, 1.f, 0.08f), FLinearColor(1.f, 1.f, 1.f, 0.14f), 8.f, FMargin(18.f, 10.f));
	GhostButton = MakeButton(FLinearColor(1.f, 1.f, 1.f, 0.06f), FLinearColor(1.f, 1.f, 1.f, 0.14f), FLinearColor(1.f, 1.f, 1.f, 0.2f), 8.f, FMargin(16.f, 8.f));
	CityButton = MakeButton(FLinearColor(1.f, 1.f, 1.f, 0.05f), FLinearColor(1.f, 1.f, 1.f, 0.11f), FLinearColor(1.f, 1.f, 1.f, 0.16f), 10.f, FMargin(18.f, 12.f));
	PanelBrush = FSlateRoundedBoxBrush(FLinearColor::White, 14.f);
	WhiteBrush = FSlateColorBrush(FLinearColor::White);
	// Sin imagen todavía no se dibujan (si no, se vería un rectángulo blanco).
	ImageBrushA.DrawAs = ESlateBrushDrawType::NoDrawType;
	ImageBrushB.DrawAs = ESlateBrushDrawType::NoDrawType;

	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SWidgetSwitcher)
			.WidgetIndex_Lambda([Weak]()
			{
				const UFrontEndComponent* O = Weak.Get();
				return O ? static_cast<int32>(O->GetState()) : 3;
			})
			+ SWidgetSwitcher::Slot()[BuildSplash()]
			+ SWidgetSwitcher::Slot()[BuildMenu()]
			+ SWidgetSwitcher::Slot()[BuildLoading()]
			+ SWidgetSwitcher::Slot()[SNullWidget::NullWidget]
			+ SWidgetSwitcher::Slot()[BuildNewGame()]
			+ SWidgetSwitcher::Slot()[BuildIntro()]
		]
		// Capa del fundido a negro (no tapa el mouse).
		+ SOverlay::Slot()
		[
			SNew(SBorder)
			.BorderImage(&WhiteBrush)
			.Visibility(EVisibility::HitTestInvisible)
			.BorderBackgroundColor_Lambda([Weak]()
			{
				const UFrontEndComponent* O = Weak.Get();
				return FLinearColor(0.f, 0.f, 0.f, O ? O->GetFade() : 0.f);
			})
		]
	];
}

TSharedRef<SWidget> SFrontEndWidget::BuildProgressBar(float Width, float Height)
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	return SNew(SBox).WidthOverride(Width).HeightOverride(Height)
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(FLinearColor(1.f, 1.f, 1.f, 0.12f))
		]
		+ SOverlay::Slot().HAlign(HAlign_Left)
		[
			SNew(SBox)
			.HeightOverride(Height)
			.WidthOverride_Lambda([Weak, Width, Height]()
			{
				const UFrontEndComponent* O = Weak.Get();
				return FOptionalSize(FMath::Max(Height, Width * (O ? O->GetProgress() : 0.f)));
			})
			[
				SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(Accent())
			]
		]
	];
}

// --- Pantalla inicial ----------------------------------------------------------------------------------

TSharedRef<SWidget> SFrontEndWidget::BuildSplash()
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	const UFrontEndComponent* O = Owner.Get();
	const UMenuStyle* Style = O ? O->GetStyle() : nullptr;
	const FText Title = Style ? Style->GameTitle : FText::FromString(TEXT("CAMIONERO ARGENTINO"));
	const FText Subtitle = Style ? Style->Subtitle : FText::GetEmpty();
	const FText Licenses = Style ? Style->Licenses : FText::GetEmpty();
	return SNew(SBorder).BorderImage(&WhiteBrush).BorderBackgroundColor(FLinearColor(0.008f, 0.01f, 0.014f, 1.f)).Padding(0.f)
	[
		SNew(SOverlay)
		// Título al medio.
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0.f, 0.f, 0.f, 180.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock).Text(Title).Font(Font("Bold", 56)).ColorAndOpacity(TextColor())
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 10.f, 0.f, 0.f)
			[
				SNew(SBox).WidthOverride(140.f).HeightOverride(4.f)[SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(Accent())]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 14.f, 0.f, 0.f)
			[
				SNew(STextBlock).Text(Subtitle).Font(Font("Light", 22)).ColorAndOpacity(Accent())
			]
		]
		// Abajo: licencias, qué se está cargando y la barra.
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(80.f, 0.f, 80.f, 56.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(SBox).MaxDesiredWidth(1100.f)
				[
					SNew(STextBlock).Text(Licenses).Font(Font("Regular", 11)).ColorAndOpacity(TextDim())
					.Justification(ETextJustify::Center).AutoWrapText(true).LineHeightPercentage(1.15f)
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 38.f, 0.f, 10.f)
			[
				SNew(STextBlock).Font(Font("Regular", 13)).ColorAndOpacity(TextColor())
				.Text_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C ? C->GetStatusText() : FText::GetEmpty(); })
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				BuildProgressBar(520.f, 6.f)
			]
		]
	];
}

// --- Menú ----------------------------------------------------------------------------------------------

TSharedRef<SWidget> SFrontEndWidget::BuildNavButton(const FText& Label, int32 SectionIndex)
{
	return SNew(SButton)
		.ButtonStyle(&NavButton)
		.Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, SectionIndex]() { Section = Section == SectionIndex ? -1 : SectionIndex; return FReply::Handled(); })
		[
			SNew(SHorizontalBox)
			// Marca del acento en la sección abierta.
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 14.f, 0.f)
			[
				SNew(SBox).WidthOverride(4.f).HeightOverride(22.f)
				[
					SNew(SBorder).BorderImage(&PanelBrush)
					.BorderBackgroundColor_Lambda([this, SectionIndex]() { return Section == SectionIndex ? Accent() : FLinearColor(1.f, 1.f, 1.f, 0.f); })
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Text(Label).Font(Font("Regular", 17))
				.ColorAndOpacity_Lambda([this, SectionIndex]() { return FSlateColor(Section == SectionIndex ? TextColor() : TextColor() * FLinearColor(1.f, 1.f, 1.f, 0.82f)); })
			]
		];
}

TSharedRef<SWidget> SFrontEndWidget::BuildComingSoon(const FText& Title, const FText& Body)
{
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(STextBlock).Text(Title).Font(Font("Bold", 28)).ColorAndOpacity(TextColor())
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 14.f, 0.f, 0.f)
		[
			SNew(STextBlock).Text(Body).Font(Font("Regular", 15)).ColorAndOpacity(TextDim()).AutoWrapText(true).LineHeightPercentage(1.2f)
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0.f, 26.f, 0.f, 0.f)
		[
			SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(Accent() * FLinearColor(1.f, 1.f, 1.f, 0.18f)).Padding(FMargin(14.f, 6.f))
			[
				SNew(STextBlock).Text(LOCTEXT("Soon", "PRÓXIMAMENTE")).Font(Font("Bold", 12)).ColorAndOpacity(Accent())
			]
		];
}

TSharedRef<SWidget> SFrontEndWidget::BuildSectionPanel()
{
	return SNew(SWidgetSwitcher)
		.WidgetIndex_Lambda([this]() { return FMath::Max(Section, 0); })
		+ SWidgetSwitcher::Slot()[BuildComingSoon(LOCTEXT("BankTitle", "Banco"),
			LOCTEXT("BankBody", "Acá vas a pedir préstamos para comprar tu primer camión o agrandar la flota, y seguir las cuotas, los intereses y los movimientos de tu cuenta."))]
		+ SWidgetSwitcher::Slot()[BuildGaragesPage()]
		+ SWidgetSwitcher::Slot()[BuildComingSoon(LOCTEXT("TrucksTitle", "Camiones"),
			LOCTEXT("TrucksBody", "Acá vas a administrar tus camiones: estado, kilómetros, mantenimiento, configuración y venta."))]
		+ SWidgetSwitcher::Slot()[BuildComingSoon(LOCTEXT("TrailersTitle", "Semis y acoplados"),
			LOCTEXT("TrailersBody", "Acá vas a administrar tus semirremolques y acoplados: cerealeros, tolvas, sider, tanques y más."))]
		+ SWidgetSwitcher::Slot()[BuildSavesPage()]
		+ SWidgetSwitcher::Slot()[BuildComingSoon(LOCTEXT("ReplaysTitle", "Repeticiones"),
			LOCTEXT("ReplaysBody", "Acá vas a ver las grabaciones de tus viajes, con distintas cámaras, para revivirlos o compartirlos."))]
		+ SWidgetSwitcher::Slot()[BuildSettingsPage()];
}

TSharedRef<SWidget> SFrontEndWidget::BuildMenu()
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	const UFrontEndComponent* O = Owner.Get();
	const FText Version = O && O->GetStyle() ? O->GetStyle()->VersionText : FText::GetEmpty();
	auto InfoLine = [this](TFunction<FText()> Get, int32 Size, bool bBold, bool bDim)
	{
		return SNew(STextBlock).Font(Font(bBold ? "Bold" : "Regular", Size)).ColorAndOpacity(bDim ? TextDim() : TextColor())
			.Text_Lambda([Get]() { return Get(); });
	};
	return SNew(SOverlay)
		// Sombra a la izquierda para que se lea el menú sobre el camión (bandas que se aclaran).
		+ SOverlay::Slot().HAlign(HAlign_Left)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(460.f)[Shade(&WhiteBrush, 0.62f)]]
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(70.f)[Shade(&WhiteBrush, 0.42f)]]
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(60.f)[Shade(&WhiteBrush, 0.24f)]]
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(50.f)[Shade(&WhiteBrush, 0.1f)]]
		]
		// Columna: logo, "Continuar", secciones, salir.
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(56.f, 60.f, 0.f, 44.f)
		[
			SNew(SBox).WidthOverride(380.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(LOCTEXT("Logo1", "CAMIONERO")).Font(Font("Bold", 40)).ColorAndOpacity(TextColor())]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, -8.f, 0.f, 0.f)[SNew(STextBlock).Text(LOCTEXT("Logo2", "ARGENTINO")).Font(Font("Bold", 40)).ColorAndOpacity(Accent())]
				+ SVerticalBox::Slot().AutoHeight().Padding(2.f, 4.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(LOCTEXT("Tagline", "Simulador de vida camionera")).Font(Font("Light", 14)).ColorAndOpacity(TextDim())
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 44.f, 0.f, 10.f)
				[
					// "Continuar": la partida guardada. Sin partida, apagado (solo se puede empezar una nueva).
					SNew(SButton)
					.ButtonStyle(&PrimaryButton)
					.Cursor(EMouseCursor::Hand)
					.HAlign(HAlign_Left)
					.IsEnabled_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C && C->CanContinue(); })
					.OnClicked_Lambda([Weak]() { if (UFrontEndComponent* C = Weak.Get()) { C->GoDriving(); } return FReply::Handled(); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(STextBlock).Text(LOCTEXT("Continue", "Continuar")).Font(Font("Bold", 22)).ColorAndOpacity(FLinearColor(0.02f, 0.03f, 0.05f))
						]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(STextBlock).Font(Font("Regular", 12)).ColorAndOpacity(FLinearColor(0.02f, 0.03f, 0.05f, 0.75f))
							.Text_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C ? C->GetPlaceText() : FText::GetEmpty(); })
						]
					]
				]
				// Nueva partida (D-069): siempre se puede empezar de nuevo (la actual queda de respaldo).
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 22.f)
				[
					SNew(SButton)
					.ButtonStyle(&GhostButton)
					.Cursor(EMouseCursor::Hand)
					.HAlign(HAlign_Left)
					.Visibility_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C && C->GetNewGameSpec() ? EVisibility::Visible : EVisibility::Collapsed; })
					.OnClicked_Lambda([Weak]() { if (UFrontEndComponent* C = Weak.Get()) { C->OpenNewGame(); } return FReply::Handled(); })
					[
						SNew(STextBlock).Text(LOCTEXT("NewGame", "Nueva partida")).Font(Font("Bold", 16)).ColorAndOpacity(TextColor())
					]
				]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Bank", "Banco"), 0)]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Garages", "Garages"), 1)]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Trucks", "Camiones"), 2)]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Trailers", "Semis y acoplados"), 3)]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Saves", "Partidas guardadas"), 4)]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Replays", "Repeticiones"), 5)]
				+ SVerticalBox::Slot().AutoHeight()[BuildNavButton(LOCTEXT("Settings", "Configuración"), 6)]
				+ SVerticalBox::Slot().FillHeight(1.f)[SNew(SSpacer)]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SButton)
					.ButtonStyle(&NavButton)
					.Cursor(EMouseCursor::Hand)
					.OnClicked_Lambda([Weak]() { if (UFrontEndComponent* C = Weak.Get()) { C->QuitGame(); } return FReply::Handled(); })
					[
						SNew(STextBlock).Text(LOCTEXT("Quit", "Salir del juego")).Font(Font("Regular", 17)).ColorAndOpacity(DangerColor())
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(18.f, 14.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(Version).Font(Font("Regular", 10)).ColorAndOpacity(TextDim() * FLinearColor(1.f, 1.f, 1.f, 0.7f))
				]
			]
		]
		// Panel de la sección elegida, a la derecha.
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Fill).Padding(0.f, 60.f, 56.f, 60.f)
		[
			SNew(SBox).WidthOverride(780.f)
			.Visibility_Lambda([this]() { return Section >= 0 ? EVisibility::Visible : EVisibility::Collapsed; })
			[
				SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(PanelColor()).Padding(FMargin(40.f, 34.f))
				[
					BuildSectionPanel()
				]
			]
		]
		// Abajo a la derecha (sin sección abierta): plata, fecha y lugar.
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 56.f, 48.f)
		[
			SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(PanelColor()).Padding(FMargin(26.f, 18.f))
			.Visibility_Lambda([this]() { return Section < 0 ? EVisibility::Visible : EVisibility::Collapsed; })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f)
				[
					SNew(STextBlock).Font(Font("Bold", 13)).ColorAndOpacity(Accent())
					.Text_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C ? C->GetCompanyText() : FText::GetEmpty(); })
					.Visibility_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C && !C->GetCompanyText().IsEmpty() ? EVisibility::Visible : EVisibility::Collapsed; })
				]
				+ SVerticalBox::Slot().AutoHeight()[InfoLine([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C ? C->GetMoneyText() : FText::GetEmpty(); }, 24, true, false)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 4.f, 0.f, 0.f)[InfoLine([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C ? C->GetDateText() : FText::GetEmpty(); }, 13, false, true)]
			]
		];
}

// --- Pantalla de carga ---------------------------------------------------------------------------------

TSharedRef<SWidget> SFrontEndWidget::BuildLoading()
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	auto ImageLayer = [this, Weak](FSlateBrush* Brush, bool bCurrent)
	{
		return SNew(SScaleBox).Stretch(EStretch::ScaleToFill)
		[
			SNew(SImage).Image(Brush)
			.ColorAndOpacity_Lambda([Weak, bCurrent]()
			{
				const UFrontEndComponent* C = Weak.Get();
				const float Blend = C ? C->GetImageBlend() : 1.f;
				return FSlateColor(FLinearColor(1.f, 1.f, 1.f, bCurrent ? Blend : 1.f));
			})
			.RenderTransformPivot(FVector2D(0.5f, 0.5f))
			.RenderTransform_Lambda([Weak, bCurrent]()
			{
				const UFrontEndComponent* C = Weak.Get();
				const float Zoom = C ? C->GetImageZoom() : 1.f;
				return TOptional<FSlateRenderTransform>(FSlateRenderTransform(bCurrent ? Zoom : 1.08f));
			})
		];
	};
	return SNew(SBorder).BorderImage(&WhiteBrush).BorderBackgroundColor(FLinearColor::Black).Padding(0.f)
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[ImageLayer(&ImageBrushA, false)]
		+ SOverlay::Slot()[ImageLayer(&ImageBrushB, true)]
		// Oscurecido abajo (bandas) para leer la barra y el dato.
		+ SOverlay::Slot().VAlign(VAlign_Bottom)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[SNew(SBox).HeightOverride(60.f)[Shade(&WhiteBrush, 0.15f)]]
			+ SVerticalBox::Slot().AutoHeight()[SNew(SBox).HeightOverride(60.f)[Shade(&WhiteBrush, 0.35f)]]
			+ SVerticalBox::Slot().AutoHeight()[SNew(SBox).HeightOverride(200.f)[Shade(&WhiteBrush, 0.6f)]]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(56.f, 44.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(STextBlock).Text(LOCTEXT("LoadLogo1", "CAMIONERO ")).Font(Font("Bold", 20)).ColorAndOpacity(TextColor())]
			+ SHorizontalBox::Slot().AutoWidth()[SNew(STextBlock).Text(LOCTEXT("LoadLogo2", "ARGENTINO")).Font(Font("Bold", 20)).ColorAndOpacity(Accent())]
		]
		// Abajo a la izquierda: qué se carga y la barra.
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(56.f, 0.f, 0.f, 56.f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 12.f)
			[
				SNew(STextBlock).Font(Font("Regular", 15)).ColorAndOpacity(TextColor())
				.Text_Lambda([Weak]() { const UFrontEndComponent* C = Weak.Get(); return C ? C->GetStatusText() : FText::GetEmpty(); })
			]
			+ SVerticalBox::Slot().AutoHeight()[BuildProgressBar(620.f, 8.f)]
		]
		// Abajo a la derecha: el dato curioso o el consejo.
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 56.f, 48.f)
		[
			SNew(SBox).WidthOverride(560.f)
			[
				SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(PanelColor()).Padding(FMargin(26.f, 22.f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(STextBlock).Font(Font("Bold", 12)).ColorAndOpacity(Accent())
						.Text_Lambda([Weak]()
						{
							const UFrontEndComponent* C = Weak.Get();
							const FLoadingTipRow* Tip = C ? C->GetTip() : nullptr;
							return Tip && Tip->Kind == TEXT("Consejo") ? LOCTEXT("TipHeader", "CONSEJO") : LOCTEXT("FactHeader", "¿SABÍAS QUE...?");
						})
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 10.f, 0.f, 0.f)
					[
						SNew(STextBlock).Font(Font("Regular", 16)).ColorAndOpacity(TextColor()).AutoWrapText(true).LineHeightPercentage(1.15f)
						.Text_Lambda([Weak]()
						{
							const UFrontEndComponent* C = Weak.Get();
							const FLoadingTipRow* Tip = C ? C->GetTip() : nullptr;
							return Tip ? Tip->Text : FText::GetEmpty();
						})
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 14.f, 0.f, 0.f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
						[
							SNew(STextBlock).Font(Font("Regular", 10)).ColorAndOpacity(TextDim()).AutoWrapText(true)
							.Text_Lambda([Weak]()
							{
								const UFrontEndComponent* C = Weak.Get();
								const FLoadingTipRow* Tip = C ? C->GetTip() : nullptr;
								return Tip && !Tip->Source.IsEmpty() ? FText::Format(LOCTEXT("Source", "Fuente: {0}"), FText::FromString(Tip->Source)) : FText::GetEmpty();
							})
						]
						+ SHorizontalBox::Slot().AutoWidth().Padding(14.f, 0.f, 0.f, 0.f)
						[
							SNew(SButton)
							.ButtonStyle(&GhostButton)
							.Cursor(EMouseCursor::Hand)
							.OnClicked_Lambda([Weak]() { if (UFrontEndComponent* C = Weak.Get()) { C->NextTip(); } return FReply::Handled(); })
							[
								SNew(STextBlock).Text(LOCTEXT("NextTip", "Otro dato  ›")).Font(Font("Bold", 12)).ColorAndOpacity(TextColor())
							]
						]
					]
				]
			]
		]
	];
}

// --- Cada cuadro y teclado -----------------------------------------------------------------------------

void SFrontEndWidget::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	// Las dos imágenes de la pantalla de carga (la anterior y la actual) siguen a las del componente.
	const UFrontEndComponent* O = Owner.Get();
	if (!O)
	{
		return;
	}
	auto Assign = [](FSlateBrush& Brush, UTexture2D* Texture)
	{
		if (Texture && Brush.GetResourceObject() != Texture)
		{
			Brush.DrawAs = ESlateBrushDrawType::Image;
			Brush.SetResourceObject(Texture);
			Brush.ImageSize = FVector2D(Texture->GetSizeX(), Texture->GetSizeY());
		}
	};
	Assign(ImageBrushA, O->GetLoadingImage(-1));
	Assign(ImageBrushB, O->GetLoadingImage(0));
	// Garages: se rearma la lista cuando el jugador compró uno o empezó otra partida.
	if (const UGarageSubsystem* Garages = UGarageSubsystem::Get(O); Garages && Garages->GetVersion() != GarageListVersion)
	{
		GarageListVersion = Garages->GetVersion();
		RebuildGarageList();
	}
}

FReply SFrontEndWidget::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	// ESC (o F10 en el editor): con una sección abierta, la cierra; si no, vuelve a manejar. En Nueva partida vuelve al
	// menú; en la cinemática, ESC, Espacio o Enter la saltean.
	UFrontEndComponent* Comp = Owner.Get();
	if (Comp && Comp->GetState() == EFrontEndState::Intro)
	{
		const FKey Key = InKeyEvent.GetKey();
		if (Key == EKeys::Escape || Key == EKeys::SpaceBar || Key == EKeys::Enter || Key == EKeys::F10)
		{
			Comp->SkipIntro();
		}
		return FReply::Handled();
	}
	if (Comp && Comp->GetState() == EFrontEndState::NewGame && (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::F10))
	{
		Comp->CancelNewGame();
		return FReply::Handled();
	}
	if (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::F10)
	{
		UFrontEndComponent* O = Owner.Get();
		if (O && O->GetState() == EFrontEndState::Menu)
		{
			if (Section >= 0)
			{
				Section = -1;
			}
			else
			{
				O->ToggleMenu();
			}
		}
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

#undef LOCTEXT_NAMESPACE
