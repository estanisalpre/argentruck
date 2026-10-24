// ArgenTruckGameMode.h
// Reglas de la partida: HUD, y el ciclo de guardado (D-027): al empezar carga la partida
// guardada y la guarda cada AutosaveIntervalSeconds. (Al salir guarda el PlayerController.)
// El personaje y el controlador se asignan en BP_ArgenTruckGameMode.
// Opciones del mapa (ArgenTruck.Mapa, D-065): "?Inicio=Ciudad" = aparecer en el PlayerStart con la etiqueta "Ciudad";
// "?SinPartida" = este mapa ni carga ni guarda (el de prueba de la ciudad).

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

	/** Con "?Inicio=<etiqueta>", el PlayerStart con esa etiqueta; si no, el de siempre. */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

private:
	/**
	 * Carga la partida cuando el jugador ya tiene su personaje (se reintenta cada 0,1 s). Sin
	 * jugador ("Simulate in Editor"), después de 5 s se deja de intentar.
	 */
	void LoadSavedGame();

	FTimerHandle LoadTimer;
	float LoadWaited = 0.f;

	/** Autoguardado. */
	void Autosave();

	FTimerHandle AutosaveTimer;
};
