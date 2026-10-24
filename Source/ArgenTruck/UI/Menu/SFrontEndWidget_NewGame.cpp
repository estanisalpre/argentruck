// SFrontEndWidget_NewGame.cpp
// PANTALLA DE NUEVA PARTIDA Y CINEMÁTICA (D-069), con Slate (ver SFrontEndWidget.h).
//   Nueva partida: a la izquierda, sobre el camión de fondo, un formulario:
//     1. Nombre de la empresa (se escribe; obligatorio). Ejemplo: "Transportes Don Pedro".
//     2. Ciudad de origen: las de Buenos Aires con galpón (DA_Garages), con buscador. Ese galpón es el regalo: ahí se
//        arranca (D-071).
//     3. Tu camión: el de arranque (nombre, descripción, kilómetros: usado).
//     Abajo: "Volver" y "Continuar" (apagado hasta que haya un nombre). Si ya hay partida, avisa que queda de respaldo.
//   Cinemática: pantalla negra con el texto de DA_NewGame ("Aquí va el video") y una barra; Espacio la saltea.
// Todo el texto y los datos salen de DA_NewGame (UNewGameSpec).

#include "UI/Menu/SFrontEndWidget.h"
#include "Core/NewGameSpec.h"
#include "World/Garage/GarageTypes.h"
#include "Framework/Application/SlateApplication.h"
#include "Styling/CoreStyle.h"
#include "UI/Menu/FrontEndComponent.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "ArgenTruckMenu"

namespace
{
	FSlateFontInfo NgFont(const ANSICHAR* Typeface, int32 Size)
	{
		return FCoreStyle::GetDefaultFontStyle(Typeface, Size);
	}

	/** Número con punto de miles. Ejemplo: 650000 -> "650.000". */
	FString Thousands(int64 Value)
	{
		FString Digits = FString::Printf(TEXT("%lld"), Value);
		for (int32 I = Digits.Len() - 3; I > 0; I -= 3)
		{
			Digits.InsertAt(I, TEXT('.'));
		}
		return Digits;
	}
}

void SFrontEndWidget::FocusNewGame()
{
	if (NameBox.IsValid())
	{
		FSlateApplication::Get().SetKeyboardFocus(NameBox, EFocusCause::SetDirectly);
	}
}

bool SFrontEndWidget::CanConfirmNewGame() const
{
	const UFrontEndComponent* O = Owner.Get();
	const UNewGameSpec* Spec = O ? O->GetNewGameSpec() : nullptr;
	return Spec && !SelectedGarage.IsNone() && !CompanyText.ToString().TrimStartAndEnd().IsEmpty();
}

void SFrontEndWidget::RebuildCityList()
{
	const UFrontEndComponent* O = Owner.Get();
	if (!O || !CityList.IsValid())
	{
		return;
	}
	// Las ciudades de Buenos Aires con galpón, filtradas por lo escrito en "Buscar". Ejemplo: "per" -> Pergamino.
	CityList->ClearChildren();
	const FString Filter = CityFilter.ToString().TrimStartAndEnd();
	int32 Shown = 0;
	for (const FGarageSite* Site : O->GetStartSites())
	{
		if (!Filter.IsEmpty() && !Site->Town.Contains(Filter, ESearchCase::IgnoreCase))
		{
			continue;
		}
		const FName Id = Site->Id;
		++Shown;
		CityList->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, 6.f)
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SButton)
				.ButtonStyle(&CityButton)
				.Cursor(EMouseCursor::Hand)
				.OnClicked_Lambda([this, Id]() { SelectedGarage = Id; return FReply::Handled(); })
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(STextBlock).Text(FText::FromString(Site->Town)).Font(NgFont("Bold", 16)).ColorAndOpacity(TextColor())
						]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(STextBlock).Text(FText::FromString(Site->Province)).Font(NgFont("Regular", 11)).ColorAndOpacity(TextDim())
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(STextBlock).Font(NgFont("Bold", 11)).ColorAndOpacity(Accent())
						.Text_Lambda([this, Id]() { return SelectedGarage == Id ? LOCTEXT("CityChosen", "ELEGIDA") : FText::GetEmpty(); })
					]
				]
			]
			// Borde celeste en la elegida (no tapa el mouse).
			+ SOverlay::Slot()
			[
				SNew(SBorder)
				.BorderImage(&CityOutline)
				.Visibility_Lambda([this, Id]() { return SelectedGarage == Id ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			]
		];
	}
	if (Shown == 0)
	{
		CityList->AddSlot().AutoHeight().Padding(4.f, 6.f)
		[
			SNew(STextBlock).Text(LOCTEXT("NoCity", "No hay ninguna ciudad con ese nombre.")).Font(NgFont("Regular", 13)).ColorAndOpacity(TextDim())
		];
	}
}

TSharedRef<SWidget> SFrontEndWidget::BuildFieldLabel(const FText& Label)
{
	return SNew(STextBlock).Text(Label).Font(NgFont("Bold", 12)).ColorAndOpacity(TextDim());
}

TSharedRef<SWidget> SFrontEndWidget::BuildNewGame()
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	const UFrontEndComponent* O = Owner.Get();
	const UNewGameSpec* Spec = O ? O->GetNewGameSpec() : nullptr;
	if (!Spec)
	{
		return SNullWidget::NullWidget;   // sin DA_NewGame no hay botón de Nueva partida
	}
	const int32 MaxChars = Spec->CompanyNameMaxChars;

	// Caja de texto del nombre: fondo apenas claro, borde celeste al escribir.
	TextBoxStyle = FCoreStyle::Get().GetWidgetStyle<FEditableTextBoxStyle>("NormalEditableTextBox");
	TextBoxStyle.SetBackgroundImageNormal(FSlateRoundedBoxBrush(FLinearColor(1.f, 1.f, 1.f, 0.06f), 10.f, FLinearColor(1.f, 1.f, 1.f, 0.16f), 1.f));
	TextBoxStyle.SetBackgroundImageHovered(FSlateRoundedBoxBrush(FLinearColor(1.f, 1.f, 1.f, 0.09f), 10.f, FLinearColor(1.f, 1.f, 1.f, 0.3f), 1.f));
	TextBoxStyle.SetBackgroundImageFocused(FSlateRoundedBoxBrush(FLinearColor(1.f, 1.f, 1.f, 0.09f), 10.f, Accent(), 1.5f));
	TextBoxStyle.SetBackgroundImageReadOnly(FSlateRoundedBoxBrush(FLinearColor(1.f, 1.f, 1.f, 0.03f), 10.f));
	TextBoxStyle.SetForegroundColor(FSlateColor(TextColor()));
	TextBoxStyle.SetFocusedForegroundColor(FSlateColor(TextColor()));
	TextBoxStyle.SetPadding(FMargin(16.f, 12.f));
	CityOutline = FSlateRoundedBoxBrush(FLinearColor::Transparent, 10.f, Accent(), 1.5f);

	// Ciudad marcada al empezar: la de DA_NewGame (Junín) o la primera de la lista.
	const TArray<const FGarageSite*> Sites = O->GetStartSites();
	const FGarageSite* const* Default = Sites.FindByPredicate([Spec](const FGarageSite* S) { return S->Town == Spec->DefaultTown; });
	SelectedGarage = Default ? (*Default)->Id : (Sites.Num() ? Sites[0]->Id : NAME_None);
	CityList = SNew(SVerticalBox);
	RebuildCityList();

	const FText TruckKm = FText::Format(LOCTEXT("TruckKm", "{0} km  ·  Usado"), FText::FromString(Thousands(Spec->TruckOdometerKm)));
	return SNew(SOverlay)
		// Sombra a la izquierda (como en el menú), más ancha: el formulario.
		+ SOverlay::Slot().HAlign(HAlign_Left)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(700.f)[SNew(SBorder).BorderImage(&WhiteBrush).BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.7f))]]
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(80.f)[SNew(SBorder).BorderImage(&WhiteBrush).BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.45f))]]
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(60.f)[SNew(SBorder).BorderImage(&WhiteBrush).BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.22f))]]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(64.f, 56.f, 0.f, 44.f)
		[
			SNew(SBox).WidthOverride(600.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(STextBlock).Text(LOCTEXT("NgHeader", "NUEVA PARTIDA")).Font(NgFont("Bold", 13)).ColorAndOpacity(Accent())
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 6.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(LOCTEXT("NgTitle", "Tu empresa")).Font(NgFont("Bold", 36)).ColorAndOpacity(TextColor())
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 6.f, 0.f, 0.f)
				[
					SNew(STextBlock).Text(LOCTEXT("NgSub", "Empezás con un camión usado y un garage de regalo en tu ciudad."))
					.Font(NgFont("Regular", 14)).ColorAndOpacity(TextDim()).AutoWrapText(true)
				]
				// El resto puede no entrar en pantallas chicas: se desplaza.
				+ SVerticalBox::Slot().FillHeight(1.f).Padding(0.f, 26.f, 0.f, 0.f)
				[
					SNew(SScrollBox)
					+ SScrollBox::Slot()
					[
						SNew(SVerticalBox)
						// 1. Nombre de la empresa.
						+ SVerticalBox::Slot().AutoHeight()[BuildFieldLabel(LOCTEXT("NgName", "NOMBRE DE LA EMPRESA"))]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 8.f, 0.f, 0.f)
						[
							SAssignNew(NameBox, SEditableTextBox)
							.Style(&TextBoxStyle)
							.Font(NgFont("Regular", 18))
							.HintText(LOCTEXT("NgNameHint", "Ej.: Transportes Don Pedro"))
							.Text_Lambda([this]() { return CompanyText; })
							.OnTextChanged_Lambda([this, MaxChars](const FText& NewText)
							{
								// Hasta MaxChars letras. Ejemplo: con 40, la letra 41 no entra.
								const FString Value = NewText.ToString();
								CompanyText = Value.Len() > MaxChars ? FText::FromString(Value.Left(MaxChars)) : NewText;
							})
							.OnTextCommitted_Lambda([this](const FText& NewText, ETextCommit::Type Commit)
							{
								// Enter en el nombre = Continuar (si se puede).
								UFrontEndComponent* C = Owner.Get();
								if (Commit == ETextCommit::OnEnter && C && CanConfirmNewGame())
								{
									C->ConfirmNewGame(CompanyText.ToString(), SelectedGarage);
								}
							})
						]
						// 2. Ciudad de origen.
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 26.f, 0.f, 8.f)[BuildFieldLabel(LOCTEXT("NgCity", "CIUDAD DE ORIGEN  ·  GALPÓN DE REGALO"))]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 8.f)
						[
							SNew(SEditableTextBox)
							.Style(&TextBoxStyle)
							.Font(NgFont("Regular", 14))
							.HintText(LOCTEXT("NgCitySearch", "Buscar ciudad..."))
							.OnTextChanged_Lambda([this](const FText& NewText) { CityFilter = NewText; RebuildCityList(); })
						]
						// Lista con su propia barra (son casi cien ciudades).
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SBox).MaxDesiredHeight(300.f)
							[
								SNew(SScrollBox)
								+ SScrollBox::Slot()[CityList.ToSharedRef()]
							]
						]
						// 3. El camión.
						+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 20.f, 0.f, 8.f)[BuildFieldLabel(LOCTEXT("NgTruck", "TU CAMIÓN"))]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SBorder).BorderImage(&PanelBrush).BorderBackgroundColor(FLinearColor(1.f, 1.f, 1.f, 0.05f)).Padding(FMargin(20.f, 16.f))
							[
								SNew(SVerticalBox)
								+ SVerticalBox::Slot().AutoHeight()
								[
									SNew(STextBlock).Text(Spec->TruckName).Font(NgFont("Bold", 20)).ColorAndOpacity(TextColor())
								]
								+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 4.f, 0.f, 0.f)
								[
									SNew(STextBlock).Text(Spec->TruckDescription).Font(NgFont("Regular", 14)).ColorAndOpacity(TextDim()).AutoWrapText(true)
								]
								+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 8.f, 0.f, 0.f)
								[
									SNew(STextBlock).Text(TruckKm).Font(NgFont("Bold", 14)).ColorAndOpacity(Accent())
								]
							]
						]
					]
				]
				// Aviso: la partida actual no se pierde.
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 14.f, 0.f, 0.f)
				[
					SNew(STextBlock).Font(NgFont("Regular", 12)).ColorAndOpacity(TextDim()).AutoWrapText(true)
					.Text(LOCTEXT("NgBackup", "Tu partida actual no se pierde: queda guardada como respaldo."))
					.Visibility_Lambda([this, Weak]()
					{
						const UFrontEndComponent* C = Weak.Get();
						return C && C->HasSaveToReplace(SelectedGarage) ? EVisibility::Visible : EVisibility::Collapsed;
					})
				]
				// Volver / Continuar.
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 18.f, 0.f, 0.f)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(SButton)
						.ButtonStyle(&GhostButton)
						.Cursor(EMouseCursor::Hand)
						.OnClicked_Lambda([Weak]() { if (UFrontEndComponent* C = Weak.Get()) { C->CancelNewGame(); } return FReply::Handled(); })
						[
							SNew(STextBlock).Text(LOCTEXT("NgBack", "Volver")).Font(NgFont("Bold", 15)).ColorAndOpacity(TextColor())
						]
					]
					+ SHorizontalBox::Slot().FillWidth(1.f)[SNew(SSpacer)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(SButton)
						.ButtonStyle(&PrimaryButton)
						.Cursor(EMouseCursor::Hand)
						.IsEnabled_Lambda([this]() { return CanConfirmNewGame(); })
						.OnClicked_Lambda([this, Weak]()
						{
							if (UFrontEndComponent* C = Weak.Get())
							{
								C->ConfirmNewGame(CompanyText.ToString(), SelectedGarage);
							}
							return FReply::Handled();
						})
						[
							SNew(STextBlock).Text(LOCTEXT("NgGo", "Continuar")).Font(NgFont("Bold", 20)).ColorAndOpacity(FLinearColor(0.02f, 0.03f, 0.05f))
						]
					]
				]
			]
		];
}

TSharedRef<SWidget> SFrontEndWidget::BuildIntro()
{
	TWeakObjectPtr<UFrontEndComponent> Weak = Owner;
	const UFrontEndComponent* O = Owner.Get();
	const UNewGameSpec* Spec = O ? O->GetNewGameSpec() : nullptr;
	const FText Text = Spec ? Spec->IntroText : FText::GetEmpty();
	return SNew(SBorder).BorderImage(&WhiteBrush).BorderBackgroundColor(FLinearColor::Black).Padding(0.f)
	[
		SNew(SOverlay)
		// Por ahora, en lugar del video: el texto al medio y cuánto falta.
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock).Text(Text).Font(NgFont("Bold", 40)).ColorAndOpacity(TextColor() * FLinearColor(1.f, 1.f, 1.f, 0.85f))
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 26.f, 0.f, 0.f)
			[
				BuildProgressBar(360.f, 4.f)
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 56.f, 44.f)
		[
			SNew(STextBlock).Text(LOCTEXT("IntroSkip", "Espacio: saltear")).Font(NgFont("Regular", 13)).ColorAndOpacity(TextDim())
		]
	];
}

#undef LOCTEXT_NAMESPACE
