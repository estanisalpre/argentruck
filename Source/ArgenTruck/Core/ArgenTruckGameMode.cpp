// ArgenTruckGameMode.cpp
// Reglas de la partida: HUD y ciclo de guardado (cargar al empezar, autoguardar).

#include "Core/ArgenTruckGameMode.h"
#include "Core/SaveGameSubsystem.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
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
	// Mapa nuevo: el guardado se olvida del jugador del mapa anterior (el subsistema dura todo el juego). Con
	// "?SinPartida" este mapa no guarda (ni carga, ver LoadSavedGame).
	if (USaveGameSubsystem* Saves = GetGameInstance()->GetSubsystem<USaveGameSubsystem>())
	{
		Saves->BeginWorld(!UGameplayStatics::HasOption(OptionsString, TEXT("SinPartida")));
	}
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
	if (UGameplayStatics::HasOption(OptionsString, TEXT("SinPartida")))
	{
		return;   // mapa de prueba: ni carga ni autoguardado
	}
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

AActor* AArgenTruckGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	// Ejemplo: "?Inicio=Ciudad" -> el PlayerStart "Ciudad" de L_Proto_Depot, al lado de la manzana de prueba.
	const FString Tag = UGameplayStatics::ParseOption(OptionsString, TEXT("Inicio"));
	if (!Tag.IsEmpty())
	{
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			if (It->PlayerStartTag == FName(*Tag))
			{
				return *It;
			}
		}
	}
	return Super::ChoosePlayerStart_Implementation(Player);
}
