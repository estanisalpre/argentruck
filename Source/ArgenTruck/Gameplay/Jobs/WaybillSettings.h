// WaybillSettings.h
// Datos del TRANSPORTISTA para la carta de porte: el jugador es un fletero dueño de su camión.
// Se editan en Configuración del proyecto > Juego > Carta de porte (quedan en DefaultGame.ini,
// sección [/Script/ArgenTruck.WaybillSettings]), así no hay datos escritos en el código.
// Ejemplo: Transportista "Transportes La Ruta Larga", chofer "Ramón A. Funes", tractor "AG 482 KD".
// Todo es FICTICIO (nombres, CUIT, DNI y patentes inventados). Ver D-036.
// Más adelante (nueva partida, varios camiones) estos datos saldrán de la partida del jugador.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "WaybillSettings.generated.h"

UCLASS(Config=Game, DefaultConfig, meta=(DisplayName="Carta de porte"))
class UWaybillSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	/** Los datos actuales (nunca nulo). Ejemplo: UWaybillSettings::Get()->DriverName. */
	static const UWaybillSettings* Get() { return GetDefault<UWaybillSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** Nombre del transportista (la empresa del jugador). */
	UPROPERTY(Config, EditAnywhere, Category="Transportista")
	FString CarrierName = TEXT("Transportes La Ruta Larga");

	/** CUIT del transportista (ficticio). */
	UPROPERTY(Config, EditAnywhere, Category="Transportista")
	FString CarrierCUIT = TEXT("20-28000417-0");

	UPROPERTY(Config, EditAnywhere, Category="Transportista")
	FString DriverName = TEXT("Ramón A. Funes");

	/** DNI del chofer (ficticio). */
	UPROPERTY(Config, EditAnywhere, Category="Transportista")
	FString DriverDNI = TEXT("28.000.417");

	/** Patente (dominio) del tractor, formato Mercosur. */
	UPROPERTY(Config, EditAnywhere, Category="Transportista")
	FString TractorPlate = TEXT("AG 482 KD");

	/** Punto de emisión del talonario: va adelante del número. Ejemplo: 1 -> "0001-00000017". */
	UPROPERTY(Config, EditAnywhere, Category="Transportista", meta=(ClampMin="1", ClampMax="9999"))
	int32 PointOfIssue = 1;
};
