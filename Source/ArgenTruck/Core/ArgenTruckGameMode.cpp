// ArgenTruckGameMode.cpp
// Reglas de la partida: HUD y ciclo de guardado (cargar al empezar, autoguardar).

#include "Core/ArgenTruckGameMode.h"
#include "Core/SaveGameSubsystem.h"
#include "Engine/GameInstance.h"
#include "TimerManager.h"
#include "UI/ArgenTruckHUD.h"

AArgenTruckGameMode::AArgenTruckGameMode()
{
	// HUD provisional en C++ (punto de mira, "[F] ...", avisos, trabajo y plata).
	HUDClass = AArgenTruckHUD::StaticClass();
}

void AArgenTruckGameMode::BeginPlay()
{
	Super::BeginPlay();
	// Al cuadro siguiente: para entonces ya aparecieron el jugador y los semis del tablero.
	GetWorldTimerManager().SetTimerForNextTick(this, &AArgenTruckGameMode::LoadSavedGame);
}

void AArgenTruckGameMode::LoadSavedGame()
{
	if (USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		Saves->LoadGame(GetWorld());
	}
	if (AutosaveIntervalSeconds > 0.f)
	{
		GetWorldTimerManager().SetTimer(AutosaveTimer, this, &AArgenTruckGameMode::Autosave, AutosaveIntervalSeconds, true);
	}
}

void AArgenTruckGameMode::Autosave()
{
	if (USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		Saves->SaveGame(GetWorld());
	}
}

void AArgenTruckGameMode::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(AutosaveTimer);
	Super::EndPlay(EndPlayReason);
}
