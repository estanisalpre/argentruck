// SaveGameSubsystem.h
// Guarda y carga la partida (UArgenTruckSaveGame) en un único lugar ("Partida").
// El GameMode carga al empezar y guarda cada tanto (autoguardado); el PlayerController guarda
// al salir (cerrar el juego o parar Play); y la caja guarda apenas se cobra un flete. Ejemplo: SaveGame(World) -> "Partida guardada" en el HUD.
// Para empezar de cero: borrar Saved/SaveGames/Partida.sav (con el juego cerrado), o "Nueva partida" en el menú
// (D-069: StartNewGame respalda la anterior en Saved/SaveGames/Respaldos/ y la nueva se aplica al abrir el mapa).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SaveGameSubsystem.generated.h"

/**
 * Lo que eligió el jugador en "Nueva partida" (D-069, D-071). Ejemplo: "Transportes Don Pedro", galpón de Junín,
 * $2.000.000, 650.000 km; y dónde quedan el camión (en el playón), el acoplado (adentro) y el chofer (cm, mundo).
 */
struct FNewGameRequest
{
	FString CompanyName;
	FName HomeGarageId;
	int64 StartMoney = 0;
	double OdometerKm = 0.0;
	FTransform TruckTransform;
	FTransform TrailerTransform;
	FTransform PlayerTransform;
};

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

	/**
	 * Prepara una partida nueva en el mapa MapPath (D-069). La partida que había en ese mapa se copia a
	 * Saved/SaveGames/Respaldos/ y se borra, y este mapa deja de guardar (si no, al cerrarse volvería a escribir la
	 * vieja). Después hay que abrir MapPath: al llegar, LoadGame aplica la nueva (plata, camión, empresa) y la guarda.
	 * Ejemplo: StartNewGame({"Transportes Don Pedro", "Junin", 0, 650000}, "/Game/.../L_BuenosAires").
	 */
	void StartNewGame(const FNewGameRequest& Request, const FString& MapPath);

	/** ¿Hay partida guardada en ese mapa? Ejemplo: HasSaveForMap("/Game/.../L_BuenosAires") -> true si existe el .sav. */
	static bool HasSaveForMap(const FString& MapPath);

	/** Empresa de la partida actual (vacío = partida de antes de "Nueva partida"). */
	const FString& GetCompanyName() const { return CompanyName; }

	/**
	 * ¿Hay una partida en juego? (se cargó una guardada o se empezó una nueva). Sin partida, el menú no deja "Continuar":
	 * solo "Nueva partida".
	 */
	bool HasGame() const { return bHasGame; }

	/** ¿Se está ubicando la partida nueva en su galpón? (la pantalla de carga espera a que termine) */
	bool IsPlacingNewGame() const { return PlaceTimer.IsValid(); }

	/** Segundos de juego del último guardado (-1 = nunca). Para el aviso del HUD. */
	double GetLastSaveTime() const { return LastSaveTime; }

private:
	/**
	 * Archivo de la partida según el mapa (Saved/SaveGames/<Slot>.sav): cada mapa tiene la suya,
	 * porque las posiciones de uno no sirven en otro. El de pruebas conserva el nombre de siempre.
	 * Ejemplo: L_Proto_Depot -> "Partida"; L_Region_RN8 -> "Partida_L_Region_RN8".
	 */
	static FString GetSlotName(const UWorld* World);

	/** Igual, con el nombre corto del mapa. Ejemplo: "L_BuenosAires" -> "Partida_L_BuenosAires". */
	static FString GetSlotNameForMap(const FString& MapName);

	/**
	 * Partida nueva al llegar al mapa: plata, trabajos, galpón de arranque, kilómetros del camión y empresa. El chofer
	 * va al galpón (quieto en el aire) y, cuando el mapa de alrededor terminó de cargar, TryPlaceNewGame pone el camión
	 * en el playón, el acoplado adentro y el chofer parado, y guarda.
	 */
	void ApplyNewGame(UWorld* World, class AArgenTruckPlayerController* PC);

	/** Cada 0,25 s hasta que el suelo del galpón está cargado (o 60 s). */
	void TryPlaceNewGame(TWeakObjectPtr<UWorld> World);

	/** Lo que falta ubicar de la partida nueva y desde cuándo se espera. */
	FNewGameRequest Placing;
	float PlacingWaited = 0.f;
	FTimerHandle PlaceTimer;

	/** Partida nueva pedida (de StartNewGame), esperando que se abra el mapa. */
	TOptional<FNewGameRequest> PendingNewGame;

	/** Empresa de la partida actual y si hay partida (ver HasGame). */
	FString CompanyName;
	bool bHasGame = false;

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
