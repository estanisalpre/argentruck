// ArgenTruckSaveGame.h
// Lo que se guarda de una partida (archivo Saved/SaveGames/Partida.sav): la plata, dónde quedó
// el camión, dónde estaba el jugador (a pie o al volante) y el trabajo en curso.
// Ejemplo: se cierra el juego con $1.050.000, el semi de cemento enganchado a mitad de camino
// y 12 minutos de plazo -> al volver, todo aparece igual.
// Si se agregan campos, subir Version (para saber de qué versión es un archivo viejo).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "ArgenTruckSaveGame.generated.h"

UCLASS()
class UArgenTruckSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Versión del formato. 1 = plata, camión, jugador y trabajo (Fase 5.0). */
	UPROPERTY()
	int32 Version = 1;

	// --- Plata ---
	UPROPERTY()
	int64 Money = 0;

	// --- Camión ---
	UPROPERTY()
	bool bHasTruck = false;

	/** Nombre del camión en el mapa (para encontrarlo si algún día hay varios). */
	UPROPERTY()
	FName TruckName;

	UPROPERTY()
	FTransform TruckTransform;

	// --- Jugador ---
	/** true = estaba al volante; false = a pie en PlayerTransform. */
	UPROPERTY()
	bool bPlayerInTruck = false;

	UPROPERTY()
	FTransform PlayerTransform;

	UPROPERTY()
	FRotator PlayerControlRotation = FRotator::ZeroRotator;

	// --- Trabajo en curso ---
	UPROPERTY()
	bool bHasJob = false;

	/** Fila de DT_Contracts. Ejemplo: "Cemento". */
	UPROPERTY()
	FName JobContractId;

	UPROPERTY()
	EJobStage JobStage = EJobStage::None;

	/** Plazo que quedaba (s; negativo = demorado). Entregado: el que quedaba al entregar. */
	UPROPERTY()
	double JobSecondsLeft = 0.0;

	/** Dársena asignada por Seguridad (vacío = todavía no). Ejemplo: "Puerta A5". */
	UPROPERTY()
	FString AssignedBayLabel;

	UPROPERTY()
	FTransform TrailerTransform;

	UPROPERTY()
	bool bTrailerCoupled = false;
};
