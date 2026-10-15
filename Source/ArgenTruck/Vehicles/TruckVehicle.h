// TruckVehicle.h
// Camión manejable por el jugador, con física de Chaos Vehicles (Fase 2).
// La malla esquelética (con un hueso por rueda), las ruedas, la masa, el motor y la caja se
// configuran en el Blueprint hijo (p. ej. BP_TruckMule); acá solo está la lógica.
// Ejemplo: el jugador mira la puerta (DoorInteraction) y aprieta F → queda sentado en
// DriverSeat viendo por CabinCamera; W acelera, S frena (y da marcha atrás detenido),
// A/D doblan, Espacio es el freno de mano; C alterna con la cámara exterior; F lo baja.

#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "Interaction/Interactable.h"
#include "TruckVehicle.generated.h"

class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;
class UInputAction;
class UChaosWheeledVehicleMovementComponent;
class UTruckSpec;
struct FInputActionValue;

/**
 * Camión base. La raíz es la malla esquelética del vehículo (heredada de AWheeledVehiclePawn);
 * puerta, asiento, bajada y cámaras cuelgan de ella y viajan con el camión.
 * Ejemplo: otro modelo de camión solo cambia, en su BP, la malla, las ruedas y la posición
 * de DoorInteraction / DriverSeat / ExitPoint.
 */
UCLASS(abstract)
class ATruckVehicle : public AWheeledVehiclePawn, public IInteractable
{
	GENERATED_BODY()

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
	 * Dónde quedan aproximadamente los PIES del personaje al bajar, al lado de la puerta.
	 * Antes de usarlo se busca el piso real y se comprueba que haya lugar (ver
	 * AArgenTruckPlayerController). Su rotación indica hacia dónde mira el personaje al bajar.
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
	/**
	 * Especificación del modelo (masa, motor, caja, ejes, volante). Ver UTruckSpec.
	 * Ejemplo: BP_TruckMule usa DA_Truck_Mule.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Truck")
	TObjectPtr<UTruckSpec> Spec;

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

	/** Acelerador, de 0 a 1 (W o gatillo derecho). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> ThrottleAction;

	/** Freno, de 0 a 1 (S o gatillo izquierdo). Detenido, con caja automática, da marcha atrás. */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> BrakeAction;

	/** Dirección, de -1 (izquierda) a 1 (derecha) (A/D o stick izquierdo). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> SteeringAction;

	/** Freno de mano mientras se mantiene apretado (Espacio). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> HandbrakeAction;

public:
	/** Crea los componentes. Sus posiciones reales y la física se cargan en el Blueprint hijo. */
	ATruckVehicle(const FObjectInitializer& ObjectInitializer);

	FORCEINLINE UBoxComponent* GetDoorInteraction() const { return DoorInteraction; }
	FORCEINLINE USceneComponent* GetDriverSeat() const { return DriverSeat; }
	FORCEINLINE USceneComponent* GetExitPoint() const { return ExitPoint; }
	FORCEINLINE UCameraComponent* GetCabinCamera() const { return CabinCamera; }
	FORCEINLINE UCameraComponent* GetExteriorCamera() const { return ExteriorCamera; }

	/** Movimiento con ruedas de Chaos (velocidad, RPM, marcha). Lo usa el HUD. */
	UChaosWheeledVehicleMovementComponent* GetWheeledMovement() const;

	/** Especificación del modelo (puede ser nula si el BP no la asignó). */
	FORCEINLINE const UTruckSpec* GetSpec() const { return Spec; }

	/** Ángulo actual del volante, grados (negativo = izquierda). Ejemplo: -180 = media vuelta. */
	UFUNCTION(BlueprintPure, Category="Truck|Steering")
	float GetSteeringWheelAngle() const { return SteeringWheelAngle; }

	/** Avanza el volante simulado (ver UpdateSteering) mientras hay conductor. */
	virtual void Tick(float DeltaSeconds) override;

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
	virtual void BeginPlay() override;

	/** Conecta mirar, manejar, bajar y cambiar cámara mientras el jugador maneja el camión. */
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	/** Al subir el conductor: se quita el modo estacionado y se suelta el freno de mano. */
	virtual void PossessedBy(AController* NewController) override;

	/** Al bajar el conductor: pedales en cero y freno de mano puesto (el camión no se va solo). */
	virtual void UnPossessed() override;

private:
	/** Mouse/stick: X gira la mirada, Y la sube o baja. */
	void Look(const FInputActionValue& Value);

	/** Pedales: copian el valor de la tecla/eje al movimiento de Chaos.
	 *  Steering solo guarda hacia dónde se empuja el volante (lo aplica UpdateSteering). */
	void Throttle(const FInputActionValue& Value);
	void Brake(const FInputActionValue& Value);
	void Steering(const FInputActionValue& Value);
	void HandbrakeOn();
	void HandbrakeOff();

	/**
	 * Volante simulado: mientras se mantiene A/D el volante gira progresivamente (más lento a
	 * alta velocidad); al soltar vuelve solo al centro (más rápido cuanto más rápido se va,
	 * casi nada detenido). Las ruedas siguen al volante. Valores en Spec->Steering.
	 * Ejemplo: a 10 km/h, mantener D 1 s gira el volante 360° a la derecha.
	 */
	void UpdateSteering(float DeltaSeconds);

	/** Hacia dónde se empuja el volante: -1 (A), 0 (nada), 1 (D) o intermedio con joystick. */
	float SteeringInput = 0.f;

	/** Ángulo actual del volante, grados. */
	float SteeringWheelAngle = 0.f;

	/** Deja el camión quieto y frenado (sin conductor). */
	void ApplyParkedState();

	/** F en el camión: le pide al PlayerController bajar al conductor. */
	void RequestExit();

	/**
	 * Diagnóstico en el Output Log: los primeros 5 s de juego cada 0,25 s (aunque nadie maneje)
	 * y, con conductor, 1 vez por segundo. Muestra posición, velocidad, giro, marcha, rpm,
	 * pedales y, por rueda, contacto, fuerza del resorte, compresión y si está en el aire.
	 * Se activa/desactiva con la variable de consola argentruck.TruckDiagnostics (1/0).
	 * Ejemplo de línea: "rueda wheel_rl: contacto 1, resorte 21000 N".
	 */
	void LogDiagnostics();

	FTimerHandle DiagnosticsTimer;

	/** Cuántas veces se registró sin conductor (se corta a los 5 s para no llenar el log). */
	int32 UnattendedDiagnosticsCount = 0;
};
