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
	// Un poco después: tienen que existir el personaje del jugador y los semis del tablero.
	GetWorldTimerManager().SetTimer(LoadTimer, this, &AArgenTruckGameMode::LoadSavedGame, 0.1f, true);
}

void AArgenTruckGameMode::LoadSavedGame()
{
	LoadWaited += 0.1f;
	if (!USaveGameSubsystem::IsPlayerReady(GetWorld()))
	{
		if (LoadWaited >= 5.f)
		{
			GetWorldTimerManager().ClearTimer(LoadTimer);  // sin jugador: no se carga ni se guarda
		}
		return;
	}
	GetWorldTimerManager().ClearTimer(LoadTimer);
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
