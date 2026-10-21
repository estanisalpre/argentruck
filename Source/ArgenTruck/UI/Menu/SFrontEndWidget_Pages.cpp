// SFrontEndWidget_Pages.cpp
// Secciones del menú con contenido propio: Partidas guardadas y Configuración (D-064).
// (Primera parte: todavía como "Próximamente"; se completan en las partes B y C.)

#include "UI/Menu/SFrontEndWidget.h"

#define LOCTEXT_NAMESPACE "ArgenTruckMenu"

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
