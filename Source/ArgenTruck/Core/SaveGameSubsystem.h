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

	/**
	 * Anota dónde está el jugador (lo llama el PlayerController en cada cuadro). Al salir del
	 * juego el personaje ya está desarmado (su posición da 0,0,0), así que se guarda esto.
	 */
	void RememberPlayer(const class AArgenTruckPlayerController* PC);

	/**
	 * Empieza un mapa nuevo: se olvida lo anotado del mapa anterior (el subsistema dura todo el juego, también al
	 * viajar con ArgenTruck.Mapa). bAllowSaving = false: este mapa no guarda (el de prueba de la ciudad).
	 */
	void BeginWorld(bool bAllowSaving);

	/** ¿Ya está el jugador con su personaje? (la carga espera a esto) */
	static bool IsPlayerReady(UWorld* World);

	/** Segundos de juego del último guardado (-1 = nunca). Para el aviso del HUD. */
	double GetLastSaveTime() const { return LastSaveTime; }

private:
	/**
	 * Archivo de la partida según el mapa (Saved/SaveGames/<Slot>.sav): cada mapa tiene la suya,
	 * porque las posiciones de uno no sirven en otro. El de pruebas conserva el nombre de siempre.
	 * Ejemplo: L_Proto_Depot -> "Partida"; L_Region_RN8 -> "Partida_L_Region_RN8".
	 */
	static FString GetSlotName(const UWorld* World);

	double LastSaveTime = -1.0;

	/**
	 * Último lugar conocido del jugador (de un guardado con personaje, o de la carga). Al salir
	 * del juego el personaje puede ya no estar: entonces se guarda este.
	 */
	bool bHasLastPlayerState = false;
	bool bLastPlayerInTruck = false;
	FTransform LastPlayerTransform;
	FRotator LastPlayerControlRotation = FRotator::ZeroRotator;

	/** No se guarda hasta haber intentado cargar: si no, se pisaría la partida con el mapa recién abierto. */
	bool bLoadAttempted = false;

	/** Este mapa guarda (false con "?SinPartida"). */
	bool bSavingAllowed = true;
};
