// SFrontEndWidget.h
// LO QUE SE VE del menú principal, la pantalla inicial y la pantalla de carga (D-064), hecho con Slate en C++
// (sin Blueprints). Lee todo de UFrontEndComponent (estado, barra, imágenes, datos curiosos) y le avisa los
// botones. Diseñado a 1080 px de alto: Slate lo escala solo a otras resoluciones.
//   Pantalla inicial: título, subtítulo, licencias y barra de carga.
//   Menú: a la izquierda el logo, "Continuar" y las secciones; a la derecha, el panel de la sección elegida;
//     abajo a la derecha, la plata, la fecha y dónde está el camión.
//   Nueva partida (D-069): a la izquierda el nombre de la empresa, la ciudad de origen y el camión de arranque; el
//     camión de fondo. Cinemática: pantalla negra con el texto de DA_NewGame y una barra (hasta que haya video).
//   Pantalla de carga: imágenes a pantalla completa que pasan con fundido y un acercamiento lento, la barra y una
//     tarjeta con un dato curioso de rutas argentinas o un consejo (botón "Otro dato").
// Las secciones nuevas (Partidas guardadas, Configuración) se arman en SFrontEndWidget_Pages.cpp.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Styling/SlateTypes.h"

class UFrontEndComponent;
class SEditableTextBox;
class SVerticalBox;
class SWidgetSwitcher;

class SFrontEndWidget : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SFrontEndWidget) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UFrontEndComponent>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

	/** Cierra el panel de la sección abierta (vuelve a ver el camión entero). */
	void CloseSection() { Section = -1; }

	/** Abre una sección (-1 = ninguna). Ejemplo: SetSection(6) -> Configuración. */
	void SetSection(int32 Index) { Section = Index; }

	/** Nueva partida: pone el cursor en el nombre de la empresa. */
	void FocusNewGame();

private:
	TWeakObjectPtr<UFrontEndComponent> Owner;

	/** Sección abierta a la derecha (-1 = ninguna). Ver BuildSectionPanel. */
	int32 Section = -1;

	// Estilos (tienen que vivir lo mismo que el widget).
	FButtonStyle PrimaryButton;
	FButtonStyle NavButton;
	FButtonStyle GhostButton;
	FSlateBrush PanelBrush;
	FSlateBrush WhiteBrush;
	FSlateBrush ImageBrushA;
	FSlateBrush ImageBrushB;
	FButtonStyle CityButton;
	FSlateBrush CityOutline;
	FEditableTextBoxStyle TextBoxStyle;

	// Nueva partida: lo que va escribiendo/eligiendo el jugador.
	TSharedPtr<SEditableTextBox> NameBox;
	FText CompanyText;
	FName SelectedGarage;              // galpón de la ciudad elegida. Ejemplo: "Garage_Junin"
	TSharedPtr<SVerticalBox> CityList;
	FText CityFilter;                  // lo escrito en "Buscar ciudad"

	/** Rearma la lista de ciudades con el filtro de "Buscar ciudad". */
	void RebuildCityList();

	/** Menú "Garages" (D-071): los galpones del jugador; se rearma cuando cambian. */
	TSharedPtr<SVerticalBox> GarageList;
	int32 GarageListVersion = -1;
	void RebuildGarageList();
	TSharedRef<SWidget> BuildGaragesPage();

	TSharedRef<SWidget> BuildSplash();
	TSharedRef<SWidget> BuildMenu();
	TSharedRef<SWidget> BuildLoading();

	/** Nueva partida y cinemática (SFrontEndWidget_NewGame.cpp). */
	TSharedRef<SWidget> BuildNewGame();
	TSharedRef<SWidget> BuildIntro();

	/** Un título chico de sección del formulario. Ejemplo: "CIUDAD DE ORIGEN". */
	TSharedRef<SWidget> BuildFieldLabel(const FText& Label);

	/** ¿Se puede apretar "Continuar"? (hay nombre y la ciudad elegida está disponible) */
	bool CanConfirmNewGame() const;

	/** Barra de progreso redondeada de Width px. */
	TSharedRef<SWidget> BuildProgressBar(float Width, float Height);

	/** Un botón de la columna de secciones. */
	TSharedRef<SWidget> BuildNavButton(const FText& Label, int32 SectionIndex);

	/** El panel de la derecha con todas las secciones (se ve la elegida). */
	TSharedRef<SWidget> BuildSectionPanel();

	/** Sección que todavía no está: título, para qué va a servir y "Próximamente". */
	TSharedRef<SWidget> BuildComingSoon(const FText& Title, const FText& Body);

	/** Partidas guardadas y Configuración (SFrontEndWidget_Pages.cpp). */
	TSharedRef<SWidget> BuildSavesPage();
	TSharedRef<SWidget> BuildSettingsPage();

	/** Colores del estilo (o por defecto, sin DA_MenuStyle). */
	FLinearColor Accent() const;
	FLinearColor TextColor() const;
	FLinearColor TextDim() const;
	FLinearColor PanelColor() const;
	FLinearColor DangerColor() const;
};
