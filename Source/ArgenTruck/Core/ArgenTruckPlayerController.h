// ArgenTruckPlayerController.h
// Controlador del jugador: carga los controles (Input Mapping Contexts) y maneja el cambio
// entre ir a pie y estar en el camión: quién recibe el input, qué cámara se ve y dónde queda
// el personaje.
// Ejemplo: EnterVehicle(Camion) esconde al personaje, lo sienta en el camión, pasa a
// controlar el camión y cambia los controles de "a pie" a "vehículo".

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "ArgenTruckPlayerController.generated.h"

class UInputMappingContext;
class AArgenTruckCharacter;
class ATruckVehicle;

UCLASS(abstract)
class AArgenTruckPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	/**
	 * Sube al personaje actual al camión. Devuelve false si no se pudo (p. ej. no se está a pie).
	 * Ejemplo: lo llama el camión cuando el jugador aprieta F mirando la puerta.
	 */
	bool EnterVehicle(ATruckVehicle* Vehicle);

	/**
	 * Baja al conductor. Devuelve false y avisa en pantalla si no se puede:
	 * camión en movimiento, o sin lugar libre / sin piso en el punto de bajada.
	 */
	bool ExitVehicle();

	/** Muestra un aviso breve en pantalla. Ejemplo: "No hay lugar para bajar". */
	void ShowMessage(const FText& Message, float Seconds = 2.5f);

	/** Aviso vigente para el HUD; devuelve false si no hay ninguno. */
	bool GetActiveMessage(FText& OutMessage) const;

protected:
	/** Controles a pie. Ejemplo: IMC_OnFoot (caminar, F) + IMC_MouseLook (mirar). */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<TObjectPtr<UInputMappingContext>> OnFootMappingContexts;

	/** Controles en el camión. Ejemplo: IMC_Vehicle (F bajar, C cámara) + IMC_MouseLook. */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<TObjectPtr<UInputMappingContext>> VehicleMappingContexts;

	/** Cuánto más abajo de los pies se busca piso al bajar, en cm. Evita bajar "al vacío". */
	UPROPERTY(EditDefaultsOnly, Category="Vehicle", meta=(Units="cm", ClampMin="0"))
	float ExitGroundCheckDistance = 50.f;

	virtual void SetupInputComponent() override;

private:
	/** Quita un juego de controles y pone otro. Ejemplo: de "a pie" a "vehículo". */
	void SwapMappingContexts(const TArray<TObjectPtr<UInputMappingContext>>& ToRemove,
		const TArray<TObjectPtr<UInputMappingContext>>& ToAdd);

	/**
	 * Calcula dónde poner al personaje al bajar y comprueba que sea seguro: la cápsula entra
	 * sin chocar con nada y hay piso debajo. Devuelve el centro de la cápsula.
	 */
	bool FindSafeExitLocation(const ATruckVehicle* Vehicle, const AArgenTruckCharacter* Driver, FVector& OutLocation) const;

	/** Personaje que quedó sentado mientras se maneja (para devolverle el control al bajar). */
	UPROPERTY(Transient)
	TObjectPtr<AArgenTruckCharacter> SeatedCharacter;

	/** Camión que se está manejando (nulo si se va a pie). */
	UPROPERTY(Transient)
	TObjectPtr<ATruckVehicle> CurrentVehicle;

	FText ActiveMessage;
	double MessageEndTime = 0.0;
};
