// ArgenTruckGameMode.h
// Reglas de la partida: HUD, y el ciclo de guardado (D-027): al empezar carga la partida
// guardada y la guarda cada AutosaveIntervalSeconds. (Al salir guarda el PlayerController.)
// El personaje y el controlador se asignan en BP_ArgenTruckGameMode.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ArgenTruckGameMode.generated.h"

UCLASS(abstract)
class AArgenTruckGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AArgenTruckGameMode();

protected:
	/** Cada cuántos segundos se guarda solo (0 = nunca). Ejemplo: 60 = una vez por minuto. */
	UPROPERTY(EditDefaultsOnly, Category="Save", meta=(Units="s", ClampMin="0"))
	float AutosaveIntervalSeconds = 60.f;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Carga la partida (un cuadro después de empezar: ya existen el jugador y los semis). */
	void LoadSavedGame();

	/** Autoguardado. */
	void Autosave();

	FTimerHandle AutosaveTimer;
};
