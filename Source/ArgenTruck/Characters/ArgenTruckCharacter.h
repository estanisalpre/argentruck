// ArgenTruckCharacter.h
// Personaje del camionero cuando anda a pie, siempre en primera persona (decisión D-011).
// Ejemplo: W/A/S/D camina, el mouse mira y gira el cuerpo.
// La cámara va a la altura de los ojos y el jugador no ve su propio cuerpo.
// Lleva una LINTERNA (E, a pie): alumbra hacia donde se mira, de día o de noche (D-038).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ArgenTruckCharacter.generated.h"

class UCameraComponent;
class UInteractionComponent;
class UDriverNeedsComponent;
class USpotLightComponent;
class UInputAction;
struct FInputActionValue;

/**
 * Camionero a pie en primera persona.
 * El mouse rota el "controlador": el giro horizontal gira todo el cuerpo y la cámara
 * además sube y baja la mirada.
 * Ejemplo: mover el mouse a la derecha gira al personaje; moverlo hacia arriba mira al cielo
 * sin inclinar el cuerpo.
 */
UCLASS(abstract)
class AArgenTruckCharacter : public ACharacter
{
	GENERATED_BODY()

	/** Cámara de los ojos. Altura ajustable en BP_DriverCharacter */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCameraComponent> FirstPersonCamera;

	/** Detecta qué objeto usable está mirando el jugador (p. ej. la puerta del camión). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UInteractionComponent> InteractionComponent;

	/** Cansancio, hambre y sed del chofer (siguen corriendo al volante). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UDriverNeedsComponent> Needs;

	/**
	 * Linterna de mano: un foco pegado a la cámara (un poco a la derecha y abajo, como en la mano),
	 * así apunta siempre a donde se mira. Arranca apagada. Intensidad, cono y color se ajustan en
	 * BP_DriverCharacter (componente Flashlight).
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USpotLightComponent> Flashlight;

protected:
	/** Acción de movimiento (W/A/S/D) o stick izquierdo */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> MoveAction;

	/** Acción de mirar con joystick (stick derecho) */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> LookAction;

	/** Acción de mirar con joystick (mouse) */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> MouseLookAction;

	/** Acción de interactuar (F): usa lo que se está mirando. Ejemplo: subir al camión. */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> InteractAction;

	/** Prender / apagar la linterna (E, solo a pie: en el camión la E es el motor). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> FlashlightAction;

	/**
	 * Fuerza de la linterna a pleno sol, fracción de la de noche. El mundo usa un sol de 10 lux
	 * (no físico, D-035): a plena intensidad, de día la linterna pintaría el piso más que el sol.
	 * Ejemplo: 0,05 -> de día se nota en la sombra y adentro de un galpón; de noche, pleno.
	 */
	UPROPERTY(EditAnywhere, Category="Flashlight", meta=(ClampMin="0", ClampMax="1"))
	float FlashlightDaylightFactor = 0.05f;

public:
	/** Crea la cámara y configura el movimiento para primera persona */
	AArgenTruckCharacter();

	/** Devuelve la cámara de los ojos (entrada/salida del camión). */
	FORCEINLINE UCameraComponent* GetFirstPersonCamera() const { return FirstPersonCamera; }

	/** Devuelve el detector de interacción (el HUD lo usa para mostrar "[F] ..."). */
	FORCEINLINE UInteractionComponent* GetInteractionComponent() const { return InteractionComponent; }

	/** Necesidades del chofer (HUD, minimercado, guardado). */
	FORCEINLINE UDriverNeedsComponent* GetNeeds() const { return Needs; }

	/** Prende o apaga la linterna. Ejemplo: al subir al camión se apaga sola. */
	UFUNCTION(BlueprintCallable, Category="Flashlight")
	void SetFlashlightOn(bool bOn);

	UFUNCTION(BlueprintPure, Category="Flashlight")
	bool IsFlashlightOn() const { return bFlashlightOn; }

	/** Con la linterna prendida, ajusta su fuerza a la luz del día. */
	virtual void Tick(float DeltaSeconds) override;

protected:
	/** Conecta cada acción de input con su función.*/
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

	/** Recibe W/A/S/D como un vector 2D (X = costado, Y = adelante) y lo pasa a DoMove. */
	void Move(const FInputActionValue& Value);

	/** Recibe el movimiento del mouse/stick como vector 2D (X = giro, Y = mirada arriba/abajo). */
	void Look(const FInputActionValue& Value);

	/** Al apretar F: usa el objeto enfocado, si hay alguno. */
	void Interact();

	/** Al apretar E: prende o apaga la linterna. */
	void ToggleFlashlight() { SetFlashlightOn(!bFlashlightOn); }

	virtual void BeginPlay() override;

private:
	bool bFlashlightOn = false;

	/** Intensidad de noche (la del componente en el BP); de día se multiplica por el factor. */
	float FlashlightNightIntensity = 0.f;

public:
	/** Mueve al personaje relativo a donde mira. */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoMove(float Right, float Forward);

	/** Gira la mirada. */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoLook(float Yaw, float Pitch);
};