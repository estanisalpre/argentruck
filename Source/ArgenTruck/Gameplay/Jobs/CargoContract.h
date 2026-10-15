// CargoContract.h
// Un contrato de transporte: qué se lleva, cuánto pesa, de dónde a dónde, cuánto se paga y en
// cuánto tiempo. Cada fila de la tabla DT_Contracts (Data/Cargo) es uno; se cargan desde
// SourceArt/Data/Jobs/DT_Contracts.csv, así se cambian sin tocar código.
// Ejemplo: "Yerba mate en bolsas, 24.000 kg, Depósito Central -> Acopio del Sur, $1.150.000,
// 25 minutos".
// Los valores en pesos son PROVISORIOS (de prueba), no tarifas reales.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "CargoContract.generated.h"

class ATrailerVehicle;

USTRUCT(BlueprintType)
struct FCargoContract : public FTableRowBase
{
	GENERATED_BODY()

	/** Mercadería, como la ve el jugador. Ejemplo: "Yerba mate en bolsas". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato")
	FText Cargo;

	/** Peso de la carga, kg (se suma al semi al cargar). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato", meta=(Units="Kilograms", ClampMin="0"))
	float WeightKg = 0.f;

	/** Zona de carga (Id de un AJobZone en el mapa) y su nombre para mostrar. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato")
	FName OriginZone;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato")
	FText OriginLabel;

	/** Zona de descarga (Id de un AJobZone) y su nombre para mostrar. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato")
	FName DestinationZone;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato")
	FText DestinationLabel;

	/** Pago por entregar a tiempo, en pesos. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato", meta=(ClampMin="0"))
	int64 PayARS = 0;

	/** Plazo desde que se acepta hasta entregar, minutos de juego. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato", meta=(ClampMin="1"))
	float TimeLimitMinutes = 20.f;

	/**
	 * Semi que lleva esta carga (ya cargado, espera en la playa). Ejemplo: BP_TrailerMule (furgón);
	 * más adelante, un semi tolva para granos.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato")
	TSoftClassPtr<ATrailerVehicle> TrailerClass;

	/** Descuento por cada minuto de demora, fracción del pago. Ejemplo: 0,02 = 2 % por minuto. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Contrato", meta=(ClampMin="0", ClampMax="1"))
	float LatePenaltyPerMinute = 0.02f;
};
