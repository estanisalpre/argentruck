// SaveGameSubsystem.h
// Guarda y carga la partida (UArgenTruckSaveGame) en un único lugar ("Partida").
// El GameMode carga al empezar y guarda cada tanto (autoguardado); el PlayerController guarda
// al salir (cerrar el juego o parar Play); y la caja guarda apenas se cobra un flete. Ejemplo: SaveGame(World) -> "Partida guardada" en el HUD.
// Para empezar de cero: borrar Saved/SaveGames/Partida.sav (con el juego cerrado).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SaveGameSubsystem.generated.h"

UCLASS()
class USaveGameSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/**
	 * Junta el estado actual del mundo y lo escribe en disco. Devuelve false si no guardó
	 * (sin jugador, o todavía no se intentó cargar). PC: el jugador; si es nulo, se busca en
	 * el mundo (al salir conviene pasarlo: el mundo ya lo puede haber soltado).
	 */
	bool SaveGame(UWorld* World, class AArgenTruckPlayerController* PC = nullptr);

	/**
	 * Si hay partida guardada, la aplica al mundo recién empezado: plata, camión, jugador y
	 * trabajo. Devuelve false si no había nada que cargar.
	 */
	bool LoadGame(UWorld* World);

	/** Segundos de juego del último guardado (-1 = nunca). Para el aviso del HUD. */
	double GetLastSaveTime() const { return LastSaveTime; }

private:
	/** Nombre del archivo (Saved/SaveGames/<Slot>.sav). */
	static const FString SlotName;

	double LastSaveTime = -1.0;

	/** No se guarda hasta haber intentado cargar: si no, se pisaría la partida con el mapa recién abierto. */
	bool bLoadAttempted = false;
};
