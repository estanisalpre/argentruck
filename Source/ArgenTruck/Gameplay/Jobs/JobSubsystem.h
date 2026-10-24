// JobSubsystem.h
// Lleva el trabajo (contrato) que el jugador tiene en curso y en qué etapa está. Vive mientras
// dura la partida (subsistema de la GameInstance), así no depende de ningún actor del mapa.
// Ejemplo: en el tablero se acepta "Cemento en bolsas" -> AcceptContract() -> etapa "Buscá el
// semi" (PickUp) -> se engancha ese semi -> "Llevá la carga" (InTransit) -> Seguridad asigna
// dársena -> se estaciona y se desengancha ahí -> entregado (Delivered) -> se cobra en la caja
// (CompleteJob) y el trabajo se cierra.
// El trabajo sigue "en curso" hasta cobrarlo: no se puede tomar otro antes.
// Al aceptarlo se EMITE su carta de porte (FWaybill, se ve con TAB); al cobrar, se la entrega
// y desaparece. Ver D-036.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Gameplay/Jobs/CargoContract.h"
#include "JobSubsystem.generated.h"

class ADeliveryBay;
class ATrailerVehicle;

/** Etapas de un trabajo. */
UENUM(BlueprintType)
enum class EJobStage : uint8
{
	None,       // sin trabajo
	PickUp,     // aceptado: ir a buscar el semi (ya cargado) y engancharlo
	InTransit,  // enganchado: llevar al destino, pedir dársena en la garita y estacionar
	Delivered   // entregado en la dársena; falta cobrar en la caja
};

/**
 * Lo que se "escribe a mano" en la carta de porte del trabajo (el resto sale del contrato).
 * Ejemplo: N° 17, emitida "15/01/2026 14:20", entregar "hasta 15/01/2026 18:30", recibida
 * "15/01/2026 18:05 - Puerta A5".
 */
USTRUCT(BlueprintType)
struct FWaybill
{
	GENERATED_BODY()

	/** Número correlativo del talonario (0 = sin emitir). Ejemplo: 17 -> "0001-00000017". */
	UPROPERTY(BlueprintReadOnly, Category="Carta de porte")
	int32 Number = 0;

	/** Fecha y hora de emisión (reloj del juego). Ejemplo: "15/01/2026 14:20". */
	UPROPERTY(BlueprintReadOnly, Category="Carta de porte")
	FString Issued;

	/** Hasta cuándo hay que entregar. Ejemplo: "15/01/2026 18:30". */
	UPROPERTY(BlueprintReadOnly, Category="Carta de porte")
	FString Deadline;

	/** Sello de recepción (vacío hasta entregar). Ejemplo: "15/01/2026 18:05 - Puerta A5". */
	UPROPERTY(BlueprintReadOnly, Category="Carta de porte")
	FString Received;
};

/** El trabajo en curso: qué contrato, en qué etapa y cuándo se aceptó. */
USTRUCT(BlueprintType)
struct FActiveJob
{
	GENERATED_BODY()

	/** Nombre de la fila en DT_Contracts. Ejemplo: "YerbaMate". */
	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	FName ContractId;

	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	FCargoContract Contract;

	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	EJobStage Stage = EJobStage::None;

	/** Momento en que se aceptó (segundos de juego), para calcular el plazo. */
	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	double AcceptedTimeSeconds = 0.0;

	/** El semi (ya cargado) de este trabajo, estacionado en la playa. */
	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	TWeakObjectPtr<ATrailerVehicle> Trailer;

	/** Dársena que asignó Seguridad en el destino (vacía hasta hablar con la garita). */
	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	TWeakObjectPtr<ADeliveryBay> AssignedBay;

	/** Momento de la entrega (segundos de juego): ahí se congela el plazo. */
	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	double DeliveredTimeSeconds = 0.0;

	/** Su carta de porte (se emite al aceptar). */
	UPROPERTY(BlueprintReadOnly, Category="Trabajo")
	FWaybill Waybill;
};

UCLASS()
class UJobSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** El subsistema desde cualquier lugar con mundo (Blueprint, Python). */
	UFUNCTION(BlueprintPure, Category="Jobs", meta=(WorldContext="WorldContextObject"))
	static UJobSubsystem* Get(const UObject* WorldContextObject);

	/** Etapa del trabajo en curso (None = sin trabajo). */
	UFUNCTION(BlueprintPure, Category="Jobs")
	EJobStage GetStage() const { return ActiveJob.Stage; }

	/**
	 * Toma un contrato. Devuelve false si ya hay uno en curso (se hace de a uno).
	 * Ejemplo: AcceptContract("Cemento", Fila, Semi, 120.0) -> etapa PickUp (buscar ese semi).
	 */
	UFUNCTION(BlueprintCallable, Category="Jobs")
	bool AcceptContract(FName ContractId, const FCargoContract& Contract, ATrailerVehicle* Trailer, double NowSeconds);

	/**
	 * Avisos del camión al enganchar/desenganchar. Enganchar el semi del trabajo -> "Llevá la
	 * carga"; soltarlo antes de entregar -> vuelve a "Buscá el semi".
	 */
	void OnTrailerCoupled(ATrailerVehicle* Trailer);

	/**
	 * Desenganchado. Si es el semi del trabajo y quedó bien estacionado en la dársena asignada,
	 * se ENTREGA (devuelve true). Si se soltó en otro lado, hay que volver a buscarlo.
	 */
	bool OnTrailerUncoupled(ATrailerVehicle* Trailer);

	/**
	 * Vuelve a poner un trabajo guardado (al cargar la partida). El plazo sigue desde lo que
	 * quedaba. Ejemplo: Cemento, en viaje, quedaban 12 min -> sigue en viaje con 12 min.
	 */
	void RestoreJob(FName ContractId, const FCargoContract& Contract, ATrailerVehicle* Trailer, EJobStage Stage,
		double SecondsLeft, ADeliveryBay* Bay, double NowSeconds, const FWaybill& Waybill);

	/**
	 * Último número de carta de porte usado (se guarda en la partida, así no se repiten).
	 * Ejemplo: 16 -> la próxima que se emita es la 17.
	 */
	int32 GetLastWaybillNumber() const { return LastWaybillNumber; }
	void SetLastWaybillNumber(int32 Number) { LastWaybillNumber = FMath::Max(Number, 0); }

	/**
	 * Partida nueva (D-069): sin trabajo en curso y las cartas de porte desde el número 1. (El subsistema dura todo el
	 * juego: si no, un trabajo de la partida anterior seguiría "en curso".)
	 */
	void ResetForNewGame() { ActiveJob = FActiveJob(); LastWaybillNumber = 0; }

	/**
	 * Pasa tiempo de golpe (p. ej. al dormir): el plazo del trabajo se consume. Un trabajo ya
	 * entregado no cambia (su plazo quedó congelado). Ejemplo: dormir 8 h = 2880 s reales.
	 */
	void AdvanceTime(double RealSeconds);

	/** Seguridad asigna la dársena donde descargar. Ejemplo: AssignBay(PuertaA5). */
	UFUNCTION(BlueprintCallable, Category="Jobs")
	void AssignBay(ADeliveryBay* Bay);

	/**
	 * Cobra el trabajo entregado y lo cierra: suma el pago a la billetera, retira el semi
	 * descargado (libera la dársena) y deja todo listo para tomar otro. Devuelve lo pagado.
	 * Descuento: LatePenaltyPerMinute por minuto (o fracción) de demora, sin bajar de 0.
	 * Ejemplo: $1.050.000, 3 min tarde, 2 %/min -> -6 % -> $987.000.
	 */
	UFUNCTION(BlueprintCallable, Category="Jobs")
	int64 CompleteJob(int32& OutLateMinutes, int32& OutDiscountPercent);

	/** ¿El semi del trabajo está enganchado y bien estacionado en su dársena? (brillo verde, "[J]") */
	bool IsJobTrailerParkedInBay() const;

	/** ¿Se puede enganchar este semi? Los libres, sí; los de un trabajo, solo el del trabajo actual. */
	bool CanCoupleTrailer(const ATrailerVehicle* Trailer) const;

	UFUNCTION(BlueprintPure, Category="Jobs")
	bool HasActiveJob() const { return ActiveJob.Stage != EJobStage::None; }

	UFUNCTION(BlueprintPure, Category="Jobs")
	const FActiveJob& GetActiveJob() const { return ActiveJob; }

	/** Segundos que quedan del plazo (negativo = demorado); entregado, queda fijo. Ejemplo: 90 = faltan 1:30. */
	UFUNCTION(BlueprintPure, Category="Jobs")
	double GetSecondsLeft(double NowSeconds) const;

private:
	/**
	 * Llena la carta de porte del trabajo: número nuevo, fecha y hora de emisión (reloj del juego)
	 * y plazo de entrega pasado a hora del reloj. Ejemplo: 14:20 con 25 min de plazo y el reloj
	 * x10 -> "hasta 18:30".
	 */
	void IssueWaybill(double SecondsLeft);

	FActiveJob ActiveJob;

	int32 LastWaybillNumber = 0;
};
