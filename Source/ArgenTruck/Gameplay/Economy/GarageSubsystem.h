// GarageSubsystem.h
// LOS GALPONES DEL JUGADOR (D-071): cuál es el de arranque (el de la ciudad que eligió en "Nueva partida", regalo) y
// cuáles compró. Vive toda la partida (subsistema de la GameInstance) y se guarda con ella.
// Comprar: se paga el precio con la billetera; cada galpón suma lugar para 3 camiones más. No se venden (pedido del
// usuario) y se pueden comprar todos los que se quiera.
// Ejemplo: arranca en Junín -> {Junín}; compra el de Lincoln por $25.000.000 -> {Junín, Lincoln}, lugar para 6 camiones.
// Los galpones del mapa (AGarage) escuchan OnGaragesChanged para sacar el cartel de venta al comprarlos.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GarageSubsystem.generated.h"

UCLASS()
class ARGENTRUCK_API UGarageSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** El subsistema desde cualquier lugar con mundo (Blueprint, Python). */
	UFUNCTION(BlueprintPure, Category="Garages", meta=(WorldContext="WorldContextObject"))
	static UGarageSubsystem* Get(const UObject* WorldContextObject);

	/** ¿Ese galpón es del jugador? Ejemplo: IsOwned("Garage_Junin"). */
	UFUNCTION(BlueprintPure, Category="Garages")
	bool IsOwned(FName GarageId) const { return Owned.Contains(GarageId); }

	/** Los galpones del jugador, en el orden en que los tuvo (el primero, el de arranque). */
	UFUNCTION(BlueprintPure, Category="Garages")
	const TArray<FName>& GetOwnedGarages() const { return Owned; }

	/** El galpón de arranque (el regalo de "Nueva partida"). */
	UFUNCTION(BlueprintPure, Category="Garages")
	FName GetHomeGarage() const { return Home; }

	/**
	 * Compra un galpón: si alcanza la plata, la descuenta y lo suma. Devuelve false si ya era suyo o no alcanza.
	 * Ejemplo: Buy("Garage_Lincoln", 25000000) con $30.000.000 -> true, quedan $5.000.000.
	 */
	UFUNCTION(BlueprintCallable, Category="Garages")
	bool Buy(FName GarageId, int64 Price);

	/** Partida nueva: solo el de arranque. */
	void ResetForNewGame(FName HomeGarage);

	/** Al cargar la partida. */
	void Restore(const TArray<FName>& OwnedGarages, FName HomeGarage);

	/** Cambió la lista (se compró uno, partida nueva o cargada). */
	FSimpleMulticastDelegate OnGaragesChanged;

	/** Sube con cada cambio (el menú rearma la lista cuando cambia). */
	int32 GetVersion() const { return Version; }

private:
	void Changed();

	TArray<FName> Owned;
	FName Home;
	int32 Version = 0;
};
