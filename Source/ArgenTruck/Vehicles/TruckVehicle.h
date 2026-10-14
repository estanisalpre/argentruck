// TruckVehicle.h
// Camión manejable por el jugador. En la Fase 1 es un pawn quieto hecho de cajas: solo sirve
// para subir y bajar. En la Fase 2 pasa a heredar de AWheeledVehiclePawn (Chaos Vehicles).
// Ejemplo: el jugador mira la puerta (DoorInteraction) y aprieta F → queda sentado en
// DriverSeat viendo por CabinCamera; C alterna con la cámara exterior; F de nuevo lo baja
// en ExitPoint.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Interaction/Interactable.h"
#include "TruckVehicle.generated.h"

class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;
class UInputAction;
struct FInputActionValue;

/**
 * Camión base. Define los puntos que usa la entrada/salida; la forma, medidas y posiciones
 * de cada punto se configuran en el Blueprint hijo (p. ej. BP_TruckProto), no acá.
 * Ejemplo: otro modelo de camión con la puerta más alta solo mueve DoorInteraction en su BP.
 */
UCLASS(abstract)
class ATruckVehicle : public APawn, public IInteractable
{
	GENERATED_BODY()

	/** Origen del camión: a nivel del piso, en el centro. Todo lo demás cuelga de acá. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	/**
	 * Zona de la puerta del conductor. Es invisible y no frena al jugador; solo la detecta
	 * el rayo de interacción (canal Visibility). Ejemplo: mirar la puerta desde 2 m la "enfoca".
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UBoxComponent> DoorInteraction;

	/** Dónde queda el conductor mientras maneja (el personaje se engancha a este punto). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> DriverSeat;

	/**
	 * Dónde quedan los PIES del personaje al bajar, al lado de la puerta, a nivel del piso.
	 * Antes de usarlo se comprueba que haya lugar y piso (ver AArgenTruckPlayerController).
	 * Su rotación indica hacia dónde mira el personaje al bajar.
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> ExitPoint;

	/** Cámara de cabina (primera persona). Es la activa al subir (D-011). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UCameraComponent> CabinCamera;

	/** Brazo de la cámara exterior: la mantiene detrás y arriba del camión. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USpringArmComponent> ExteriorSpringArm;

	/** Cámara exterior (tercera persona). Arranca apagada; la C alterna con la de cabina. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UCameraComponent> ExteriorCamera;

protected:
	/** Texto que se muestra al mirar la puerta. Ejemplo: "[F] Subir al camión". */
	UPROPERTY(EditDefaultsOnly, Category="Truck|Entry")
	FText EnterText;

	/** Velocidad máxima a la que se permite bajar, en km/h. Ejemplo: 5 = casi detenido. */
	UPROPERTY(EditDefaultsOnly, Category="Truck|Entry", meta=(Units="km/h", ClampMin="0"))
	float MaxExitSpeedKmh = 5.f;

	/** Mirar con el mouse dentro del camión (misma acción que a pie). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> MouseLookAction;

	/** Mirar con el stick derecho dentro del camión. */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> LookAction;

	/** Bajar del camión (F). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> ExitAction;

	/** Alternar cámara de cabina / exterior (C). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> ToggleCameraAction;

public:
	/** Crea los componentes. Sus posiciones reales se cargan en el Blueprint hijo. */
	ATruckVehicle();

	FORCEINLINE UBoxComponent* GetDoorInteraction() const { return DoorInteraction; }
	FORCEINLINE USceneComponent* GetDriverSeat() const { return DriverSeat; }
	FORCEINLINE USceneComponent* GetExitPoint() const { return ExitPoint; }
	FORCEINLINE UCameraComponent* GetCabinCamera() const { return CabinCamera; }
	FORCEINLINE UCameraComponent* GetExteriorCamera() const { return ExteriorCamera; }

	/** Pasa de cabina a exterior o al revés. Ejemplo: en cabina, C → vista de afuera. */
	UFUNCTION(BlueprintCallable, Category="Truck|Camera")
	void ToggleCamera();

	/** Deja activa la cámara de cabina (se usa al subir y al bajar, así siempre se entra en cabina). */
	UFUNCTION(BlueprintCallable, Category="Truck|Camera")
	void UseCabinCamera();

	/** true si va lo bastante despacio para bajarse. Ejemplo: a 3 km/h sí, a 40 km/h no. */
	UFUNCTION(BlueprintPure, Category="Truck|Entry")
	bool IsSlowEnoughToExit() const;

	// --- IInteractable: la puerta del conductor ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;

protected:
	/** Conecta mirar, bajar y cambiar cámara mientras el jugador maneja el camión. */
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

private:
	/** Mouse/stick: X gira la mirada, Y la sube o baja. */
	void Look(const FInputActionValue& Value);

	/** F en el camión: le pide al PlayerController bajar al conductor. */
	void RequestExit();
};
