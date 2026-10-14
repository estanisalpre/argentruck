// ArgenTruckGameMode.cpp
// Reglas de la partida. Por ahora solo define el HUD; el personaje y el controlador se
// asignan en BP_ArgenTruckGameMode.

#include "Core/ArgenTruckGameMode.h"
#include "UI/ArgenTruckHUD.h"

AArgenTruckGameMode::AArgenTruckGameMode()
{
	// HUD provisional en C++ (punto de mira, "[F] ..." y avisos).
	HUDClass = AArgenTruckHUD::StaticClass();
}
