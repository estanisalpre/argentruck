// WalletSubsystem.h
// La plata del jugador, en pesos. Vive mientras dura la partida (subsistema de la GameInstance):
// se mantiene al cambiar de mapa, pero todavía NO se guarda al cerrar el juego (eso llega con el
// guardado de partida). Ejemplo: cobrar un flete de $1.050.000 -> AddMoney(1050000).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "WalletSubsystem.generated.h"

UCLASS()
class UWalletSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** La billetera desde cualquier lugar con mundo (Blueprint, Python). Ejemplo: Get(this)->GetMoney(). */
	UFUNCTION(BlueprintPure, Category="Economy", meta=(WorldContext="WorldContextObject"))
	static UWalletSubsystem* Get(const UObject* WorldContextObject);

	/** Plata actual. Ejemplo: 2100000 = $2.100.000. */
	UFUNCTION(BlueprintPure, Category="Economy")
	int64 GetMoney() const { return Money; }

	/** Suma (o resta, si es negativo) plata. Ejemplo: AddMoney(-50000) paga un gasto. */
	UFUNCTION(BlueprintCallable, Category="Economy")
	void AddMoney(int64 Amount);

	/** Pone la plata en un valor exacto (al cargar la partida). Ejemplo: SetMoney(2100000). */
	void SetMoney(int64 Amount) { Money = Amount; }

	/** Pesos con separador de miles. Ejemplo: 1150000 -> "$1.150.000"; -500 -> "-$500". */
	static FText FormatPesos(int64 Amount);

private:
	int64 Money = 0;
};
