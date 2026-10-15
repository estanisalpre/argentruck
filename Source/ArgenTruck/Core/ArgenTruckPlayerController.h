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
class AJobBoard;
class AShopCounter;

UCLASS(abstract)
class AArgenTruckPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	/**
	 * Sube al personaje actual al camión. Devuelve false si no se pudo (p. ej. no se está a pie).
	 * Ejemplo: lo llama el camión cuando el jugador aprieta F mirando la puerta.
	 */
	UFUNCTION(BlueprintCallable, Category="Vehicle")
	bool EnterVehicle(ATruckVehicle* Vehicle);

	/**
	 * Baja al conductor. Devuelve false y avisa en pantalla si no se puede:
	 * camión en movimiento, o sin lugar libre / sin piso en el punto de bajada.
	 */
	bool ExitVehicle();

	/** Camión que se está manejando ahora (o nulo si se va a pie). */
	ATruckVehicle* GetCurrentVehicle() const { return CurrentVehicle; }

	/** Muestra un aviso breve en pantalla. Ejemplo: "No hay lugar para bajar". */
	void ShowMessage(const FText& Message, float Seconds = 2.5f);

	/** Aviso vigente para el HUD; devuelve false si no hay ninguno. */
	bool GetActiveMessage(FText& OutMessage) const;

	/**
	 * Abre el menú del tablero de trabajos: el HUD muestra los contratos y las teclas 1, 2, 3...
	 * eligen uno; Retroceso (Backspace) cierra. Se cierra solo si el jugador se aleja.
	 */
	void OpenJobBoard(AJobBoard* Board);
	void CloseJobBoard();

	/**
	 * Tabla con la carta de porte (TAB, a pie o al volante): la saca o la guarda (el HUD la anima
	 * entrando desde la izquierda). Sin trabajo se ve la tabla sola; con trabajo, la carta de
	 * porte. Con la tabla afuera, el mouse no gira la cámara: la rueda acerca la hoja y el mouse
	 * la mueve para leer otra parte.
	 */
	UFUNCTION(BlueprintCallable, Category="Jobs")
	void ToggleClipboard();

	/** ¿Está afuera la tabla? Lo usa el HUD. */
	UFUNCTION(BlueprintPure, Category="Jobs")
	bool IsClipboardOpen() const { return bClipboardOpen; }

	/** Aumento pedido para la hoja (1 = sin zoom). Ejemplo: 2 pasos de rueda de 4 -> 1,4. */
	float GetClipboardZoom() const { return 1.f + ClipboardZoomStep / static_cast<float>(FMath::Max(ZoomSteps, 1)) * (ClipboardMaxZoom - 1.f); }

	/** Qué parte de la hoja acercada se mira: -1..1 en X e Y (0, 0 = el centro; Y 1 = arriba). */
	FVector2D GetClipboardPan() const { return ClipboardPan; }

	/** Rueda del mouse: con la tabla afuera acerca la hoja; si no, zoom chico de la cámara. */
	UFUNCTION(BlueprintCallable, Category="Camera")
	void ZoomStep(int32 Delta);

	/** Tablero abierto ahora (o nulo). Lo usa el HUD. */
	AJobBoard* GetOpenJobBoard() const { return OpenBoard.Get(); }

	/**
	 * Acepta la opción N del tablero abierto (1 = la primera). Avisa si ya hay un trabajo en
	 * curso. Ejemplo: SelectJobOffer(2) acepta el segundo contrato de la lista.
	 */
	void SelectJobOffer(int32 OptionNumber);

	/**
	 * Menú del minimercado: el HUD muestra los productos, 1..5 compra uno (se consume en el acto),
	 * Retroceso cierra. Ejemplo: BuyShopItem(1) compra el primero de la lista.
	 */
	UFUNCTION(BlueprintCallable, Category="Shop")
	void OpenShop(AShopCounter* Shop);
	void CloseShop();
	AShopCounter* GetOpenShop() const { return OpenShopCounter.Get(); }
	/** Devuelve true si compró. Productos con límite (p. ej. 3 cafés) avisan al pasarse. */
	UFUNCTION(BlueprintCallable, Category="Shop")
	bool BuyShopItem(int32 OptionNumber);

	/**
	 * Dormir en la cucheta (tecla H, al volante): camión detenido y cansancio >= 80 %. Apaga el
	 * motor, pasan 8 horas y el cansancio baja 50 puntos. Devuelve false (y avisa) si no se puede.
	 */
	UFUNCTION(BlueprintCallable, Category="Sleep")
	bool SleepInBunk();

	/**
	 * Empieza a dormir (pantalla negra "Durmiendo...", sin control) y al terminar aplica la
	 * noche (cucheta u hotel) y descuenta las horas del plazo del trabajo. Lo usan SleepInBunk y
	 * el hotel, que antes comprueban el cansancio. Devuelve false si ya estaba durmiendo.
	 */
	bool StartSleep(bool bHotel);

	/** Para el HUD: ¿durmiendo?, ¿en el hotel? y avance (0..1). */
	UFUNCTION(BlueprintPure, Category="Sleep")
	bool IsSleeping() const { return bSleeping; }
	bool IsSleepingAtHotel() const { return bSleepingAtHotel; }
	float GetSleepProgress() const;

	/** El chofer: el personaje a pie, o el que va sentado en el camión. */
	AArgenTruckCharacter* GetDriver() const;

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

	/** Al salir (cerrar el juego o parar Play): último guardado de la partida. */
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/**
	 * Guiños con ´ (izquierdo) y + (derecho), reconocidos por el CARÁCTER que escriben (su nombre
	 * cambia según la distribución del teclado; la ´ es "tecla muerta"). Con
	 * ArgenTruck.MostrarTeclas 1 se ve en pantalla el nombre de cada tecla apretada.
	 */
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;

	/** Cada cuadro: cierra el tablero si el jugador se alejó o subió a un vehículo. */
	virtual void PlayerTick(float DeltaTime) override;

	/** Zoom de la cámara con la rueda: aumento máximo (x1,5 = "un poco", para ver algo en detalle). */
	UPROPERTY(EditDefaultsOnly, Category="Camera", meta=(ClampMin="1", ClampMax="3"))
	float WorldMaxZoom = 1.5f;

	/** Aumento máximo de la hoja de la tabla. */
	UPROPERTY(EditDefaultsOnly, Category="Camera", meta=(ClampMin="1", ClampMax="3"))
	float ClipboardMaxZoom = 1.8f;

	/** Pasos de rueda desde sin zoom hasta el máximo (cámara y tabla). */
	UPROPERTY(EditDefaultsOnly, Category="Camera", meta=(ClampMin="1"))
	int32 ZoomSteps = 4;

	/** Cuánto se mueve la hoja acercada por cada unidad de movimiento del mouse. */
	UPROPERTY(EditDefaultsOnly, Category="Camera", meta=(ClampMin="0"))
	float ClipboardPanSpeed = 0.01f;

	/** Distancia máxima al tablero para mantener el menú abierto, cm. */
	UPROPERTY(EditDefaultsOnly, Category="Jobs", meta=(Units="cm"))
	float JobBoardMaxDistance = 400.f;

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

	/** Teclas de los menús (tablero, minimercado). Provisorio: teclas fijas, sin Input Action. */
	void OnMenuOption(int32 OptionNumber);
	void OnMenuOption1() { OnMenuOption(1); }
	void OnMenuOption2() { OnMenuOption(2); }
	void OnMenuOption3() { OnMenuOption(3); }
	void OnMenuOption4() { OnMenuOption(4); }
	void OnMenuOption5() { OnMenuOption(5); }
	void OnMenuClose() { CloseJobBoard(); CloseShop(); if (bClipboardOpen) { ToggleClipboard(); } }
	void OnWheelUp() { ZoomStep(1); }
	void OnWheelDown() { ZoomStep(-1); }

	/** El zoom de la cámara (se crea al primer uso de la rueda). */
	UPROPERTY(Transient)
	TObjectPtr<class UZoomCameraModifier> ZoomModifier;
	void OnSleepKey() { SleepInBunk(); }

	/** Despierta: aplica la noche, devuelve el control y avisa. */
	void WakeUp();

	bool bClipboardOpen = false;
	int32 ClipboardZoomStep = 0;
	FVector2D ClipboardPan = FVector2D::ZeroVector;

	bool bSleeping = false;
	bool bSleepingAtHotel = false;
	float SleepElapsed = 0.f;
	float SleepScreenSeconds = 4.f;

	TWeakObjectPtr<AJobBoard> OpenBoard;
	TWeakObjectPtr<AShopCounter> OpenShopCounter;

	FText ActiveMessage;
	double MessageEndTime = 0.0;
};
