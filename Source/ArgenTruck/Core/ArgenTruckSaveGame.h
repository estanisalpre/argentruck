// ArgenTruckSaveGame.h
// Lo que se guarda de una partida (archivo Saved/SaveGames/Partida.sav): la empresa del jugador, la plata, dónde
// quedó el camión (gasoil y kilómetros), dónde estaba el jugador (a pie o al volante) y el trabajo en curso.
// Ejemplo: se cierra el juego con $1.050.000, el semi de cemento enganchado a mitad de camino
// y 12 minutos de plazo -> al volver, todo aparece igual.
// Si se agregan campos, subir Version (para saber de qué versión es un archivo viejo).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "World/WeatherSpec.h"
#include "ArgenTruckSaveGame.generated.h"

UCLASS()
class UArgenTruckSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Versión del formato. 1 = plata, camión, jugador y trabajo (5.0); 2 = + gasoil (5.1);
	 *  3 = + necesidades del chofer (5.2); 4 = + consumos con límite desde el último descanso;
	 *  5 = + día y hora del reloj (5.4); 6 = + clima (Fase 6); 7 = + carta de porte (D-036);
	 *  8 = + acoplado propio del camión (D-057); 9 = + empresa, ciudad de origen y kilómetros del camión (D-069);
	 *  10 = + galpones del jugador (D-071). */
	UPROPERTY()
	int32 Version = 10;

	// --- Empresa (Nueva partida, D-069) ---
	/** Nombre de la empresa del jugador (vacío = partida de antes de "Nueva partida"). Ejemplo: "Transportes Don Pedro". */
	UPROPERTY()
	FString CompanyName;

	/** Galpón de arranque (el de la ciudad de origen, de regalo) y todos los del jugador (D-071). Ejemplo: "Garage_Junin". */
	UPROPERTY()
	FName HomeGarageId;

	UPROPERTY()
	TArray<FName> OwnedGarages;

	// --- Clima ---
	/** false = archivo viejo: el clima se sortea como en una partida nueva. */
	UPROPERTY()
	bool bHasWeather = false;

	UPROPERTY()
	EWeatherKind Weather = EWeatherKind::Sunny;

	/** Variación de temperatura del día, °C. */
	UPROPERTY()
	float WeatherDailyAnomaly = 0.f;

	// --- Reloj ---
	/** Día de la partida (0 = archivo viejo, sin reloj: queda la hora de partida nueva). */
	UPROPERTY()
	int32 ClockDay = 0;

	/** Hora del día (0..24). */
	UPROPERTY()
	float ClockHour = 0.f;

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

	/** Gasoil en el tanque, litros (-1 = archivo viejo, sin el dato: queda el de partida nueva). */
	UPROPERTY()
	float TruckFuelLiters = -1.f;

	/** Kilómetros del camión (-1 = archivo viejo: queda el que trae el camión). Ejemplo: 650012,4. */
	UPROPERTY()
	double TruckOdometerKm = -1.0;

	// --- Jugador ---
	/** true = estaba al volante; false = a pie en PlayerTransform. */
	UPROPERTY()
	bool bPlayerInTruck = false;

	UPROPERTY()
	FTransform PlayerTransform;

	UPROPERTY()
	FRotator PlayerControlRotation = FRotator::ZeroRotator;

	/** Cansancio, hambre y sed del chofer, % (-1 = archivo viejo: quedan los de partida nueva). */
	UPROPERTY()
	float DriverFatigue = -1.f;

	UPROPERTY()
	float DriverHunger = -1.f;

	UPROPERTY()
	float DriverThirst = -1.f;

	/** Productos con límite consumidos desde el último descanso. Ejemplo: {"Cafe": 2}. */
	UPROPERTY()
	TMap<FName, int32> ConsumedSinceRest;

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

	/** Carta de porte del trabajo (Number 0 = archivo viejo: se emite una al cargar). */
	UPROPERTY()
	FWaybill JobWaybill;

	/** Último número de carta de porte usado, para que no se repitan entre viajes. */
	UPROPERTY()
	int32 LastWaybillNumber = 0;

	// --- Acoplado propio del camión (ATruckVehicle::StartingTrailer, D-057) ---
	/** false = no tenía o archivo viejo: aparece enganchado detrás del camión. */
	UPROPERTY()
	bool bHasOwnTrailer = false;

	/** Dónde quedó (si estaba suelto) y si iba enganchado. */
	UPROPERTY()
	FTransform OwnTrailerTransform;

	UPROPERTY()
	bool bOwnTrailerCoupled = false;
};
