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
#include "Vehicles/CabSuspension.h"
#include "Vehicles/VehicleSpec.h"
#include "TruckVehicle.generated.h"

class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;
class UInputAction;
class UChaosWheeledVehicleMovementComponent;
class UTruckSpec;
class UTruckEngineSoundComponent;
class ATrailerVehicle;
class UPhysicsConstraintComponent;
class UVehicleLightsComponent;
struct FInputActionValue;
struct FInputActionValue;

/** Estado del motor. Ejemplo: Off -> (E) -> Starting 1,2 s -> Running -> (E) -> Off. */
UENUM(BlueprintType)
enum class ETruckEngineState : uint8
{
	Off,
	Starting,
	Running
};

/**
 * Camión base. La raíz es la malla esquelética del vehículo (heredada de AWheeledVehiclePawn);
 * puerta, asiento, bajada y cámaras cuelgan de ella y viajan con el camión.
 * Ejemplo: otro modelo de camión solo cambia, en su BP, la malla, las ruedas y la posición
 * de DoorInteraction / DriverSeat / ExitPoint.
 */
UCLASS(abstract)
class ATruckVehicle : public AWheeledVehiclePawn, public IInteractable, public IVehicleSpecProvider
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

	/** Sonido del motor (sintetizado). Ubicarlo donde está el motor en el BP del camión. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UTruckEngineSoundComponent> EngineSound;

	/** Luces y limpiaparabrisas (cuáles y dónde: Data Asset DA_Lights_* en el BP). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UVehicleLightsComponent> Lights;

	/**
	 * Quinta rueda: punto sobre el plato donde se apoya el perno rey del semi (posición en el BP).
	 * Ejemplo en la mula: (-145, 0, 120), 40 cm delante del eje trasero.
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> FifthWheel;

protected:
	/**
	 * Especificación del modelo (masa, motor, caja, ejes, volante). Ver UTruckSpec.
	 * Ejemplo: BP_TruckMule usa DA_Truck_Mule.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Truck")
	TObjectPtr<UTruckSpec> Spec;

	/** Hueso de la cabina (se inclina con su suspensión; el asiento va montado en él). */
	UPROPERTY(EditDefaultsOnly, Category="Truck|Visual")
	FName CabBoneName = TEXT("cab");

	/** Hueso del volante de la cabina (gira según el volante simulado). */
	UPROPERTY(EditDefaultsOnly, Category="Truck|Visual")
	FName SteeringWheelBoneName = TEXT("steering_wheel");

	/**
	 * Eje de la columna de dirección, en el espacio de la cabina, apuntando HACIA el conductor.
	 * Ejemplo: (-0.5, 0, 0.87) = columna inclinada 60° sobre la horizontal (volante "acostado").
	 */
	UPROPERTY(EditDefaultsOnly, Category="Truck|Visual")
	FVector SteeringWheelAxis = FVector(-0.5f, 0.f, 0.866f);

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

	/** Arrancar / apagar el motor (E). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> EngineAction;

	/** Caja secuencial: subir marcha (Shift) y bajar marcha (Ctrl). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> ShiftUpAction;

	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> ShiftDownAction;

	/** Enganchar / desenganchar el semirremolque (J). */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> CoupleAction;

	/** Luces: L (apagadas/posición/bajas/altas), K (altas mientras se aprieta / señas), B (balizas),
	 *  P (limpiaparabrisas). Los guiños (´ y +) los toma el PlayerController por carácter. */
	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> LightsAction;

	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> HighBeamAction;

	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> HazardsAction;

	UPROPERTY(EditAnywhere, Category="Input")
	TObjectPtr<UInputAction> WipersAction;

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

	// IVehicleSpecProvider
	virtual const UVehicleSpec* GetVehicleSpec() const override;

	/** Ángulo actual del volante, grados (negativo = izquierda). Ejemplo: -180 = media vuelta. */
	UFUNCTION(BlueprintPure, Category="Truck|Steering")
	float GetSteeringWheelAngle() const { return SteeringWheelAngle; }

	/** Motor: E alterna. Arrancar tarda Spec->StartDuration (con vibración en la cabina). */
	UFUNCTION(BlueprintCallable, Category="Truck|Engine")
	void ToggleEngine();

	UFUNCTION(BlueprintCallable, Category="Truck|Engine")
	void StartEngine();

	/** Apaga el motor: sin aceleración y sin dirección asistida (volante duro). */
	UFUNCTION(BlueprintCallable, Category="Truck|Engine")
	void StopEngine();

	UFUNCTION(BlueprintPure, Category="Truck|Engine")
	ETruckEngineState GetEngineState() const { return EngineState; }

	/** Rpm para mostrar: 0 apagado, subiendo al arrancar, las de Chaos en marcha. */
	UFUNCTION(BlueprintPure, Category="Truck|Engine")
	float GetDisplayedRPM() const;

	/** Gasoil en el tanque, litros. */
	UFUNCTION(BlueprintPure, Category="Truck|Fuel")
	float GetFuelLiters() const { return FuelLiters; }

	/** Capacidad del tanque, litros (del Spec). */
	UFUNCTION(BlueprintPure, Category="Truck|Fuel")
	float GetFuelCapacity() const;

	/** ¿Está en reserva? (menos de Spec->Fuel.ReserveFraction del tanque) */
	UFUNCTION(BlueprintPure, Category="Truck|Fuel")
	bool IsFuelInReserve() const;

	/** Consumo de este momento, litros por hora (0 con el motor apagado). Para el HUD y pruebas. */
	UFUNCTION(BlueprintPure, Category="Truck|Fuel")
	float GetFuelFlowLitersPerHour() const { return FuelFlowLitersPerHour; }

	/** Carga gasoil hasta llenar. Devuelve lo que entró. Ejemplo: tanque 390/400, AddFuel(50) -> 10. */
	UFUNCTION(BlueprintCallable, Category="Truck|Fuel")
	float AddFuel(float Liters);

	/** Pone el tanque en un valor (al cargar la partida o en pruebas). */
	UFUNCTION(BlueprintCallable, Category="Truck|Fuel")
	void SetFuelLiters(float Liters);

	/**
	 * Cuentakilómetros: lo que anduvo el camión en toda su vida (D-069). Suma lo que avanza cada cuadro, en cualquier
	 * sentido. Ejemplo: un camión usado arranca en 650.000 y después de 12 km de viaje marca 650.012.
	 */
	UFUNCTION(BlueprintPure, Category="Truck")
	double GetOdometerKm() const { return OdometerKm; }

	/** Pone el cuentakilómetros (al cargar la partida o en una partida nueva). */
	UFUNCTION(BlueprintCallable, Category="Truck")
	void SetOdometerKm(double Km) { OdometerKm = FMath::Max(Km, 0.0); }

	/** Caja secuencial: sube/baja una marcha (... 2 -> 1 -> N -> R). Sin efecto en automática. */
	UFUNCTION(BlueprintCallable, Category="Truck|Gearbox")
	void ShiftUp();

	UFUNCTION(BlueprintCallable, Category="Truck|Gearbox")
	void ShiftDown();

	/** Luces del camión (para el HUD y los guiños desde el PlayerController). */
	UVehicleLightsComponent* GetLights() const { return Lights; }

	/** J: engancha el semi que esté en posición o, si ya hay uno, lo desengancha (detenido). */
	UFUNCTION(BlueprintCallable, Category="Truck|Coupling")
	void ToggleCoupling();

	/**
	 * Une el semi a la quinta rueda con una articulación física: gira libre a los costados, con
	 * límites de cabeceo/inclinación (Spec->Coupling). El perno rey "busca" la quinta rueda.
	 */
	UFUNCTION(BlueprintCallable, Category="Truck|Coupling")
	bool CoupleTrailer(ATrailerVehicle* Trailer);

	/**
	 * Suelta el semi (si el camión va a menos de MaxUncoupleSpeedKmh, salvo bForce). Queda frenado
	 * y en sus patas. bForce lo usa la "tijera" (se suelta solo, a cualquier velocidad).
	 * bQuiet = sin mensaje en pantalla (p. ej. al cargar la partida).
	 */
	UFUNCTION(BlueprintCallable, Category="Truck|Coupling")
	bool UncoupleTrailer(bool bForce = false, bool bQuiet = false);

	/**
	 * Pone el semi/acoplado derecho detrás del camión, con su punto de enganche en el perno (o la
	 * quinta rueda). No lo engancha. Ejemplo: al cargar la partida, antes de volver a engancharlo.
	 */
	UFUNCTION(BlueprintCallable, Category="Truck|Coupling")
	void PlaceTrailerBehind(ATrailerVehicle* Trailer) const;

	/** El acoplado (o semi) propio del camión, si lo tiene (ver StartingTrailer). */
	UFUNCTION(BlueprintPure, Category="Truck|Coupling")
	ATrailerVehicle* GetStartingTrailer() const { return StartingTrailer; }

	UFUNCTION(BlueprintPure, Category="Truck|Coupling")
	ATrailerVehicle* GetCoupledTrailer() const { return CoupledTrailer.Get(); }

	/**
	 * Reacomoda el camión (tecla ENTER): lo pone derecho sobre el piso donde está, mirando hacia
	 * donde apuntaba, y quieto. Si lleva el semi enganchado, lo alinea detrás. Para cuando se
	 * vuelca o queda trabado. Ejemplo: volcado de costado en la banquina -> aparece parado ahí.
	 */
	UFUNCTION(BlueprintCallable, Category="Truck")
	void ResetUpright();

	/**
	 * Acoplado o semi propio de este camión (colocado en el mapa): al empezar una partida nueva
	 * aparece enganchado y derecho detrás. La partida guarda dónde quedó. Ejemplo: el 1114 de
	 * Junín con su acoplado (D-057).
	 */
	UPROPERTY(EditInstanceOnly, Category="Truck|Coupling")
	TObjectPtr<ATrailerVehicle> StartingTrailer;

	/** Semi que se puede enganchar ahora (quinta rueda cerca del perno rey), o nulo. Lo usa el HUD. */
	UFUNCTION(BlueprintPure, Category="Truck|Coupling")
	ATrailerVehicle* GetCouplingCandidate() const { return CouplingCandidate.Get(); }

	/** Datos para la animación (UTruckAnimInstance). */
	FORCEINLINE FName GetCabBoneName() const { return CabBoneName; }
	FORCEINLINE FName GetSteeringWheelBoneName() const { return SteeringWheelBoneName; }
	FORCEINLINE FVector GetSteeringWheelAxis() const { return SteeringWheelAxis; }

	/** Inclinación actual de la cabina (pitch = adelante/atrás, roll = costado), grados. */
	UFUNCTION(BlueprintPure, Category="Truck|Cab")
	FRotator GetCabRotation() const { return CabSuspension.GetRotation(); }

	/** Cada cuadro: volante simulado (con conductor) y suspensión de la cabina (siempre). */
	virtual void Tick(float DeltaSeconds) override;

	/** Pasa de cabina a exterior o al revés. Ejemplo: en cabina, C → vista de afuera. */
	UFUNCTION(BlueprintCallable, Category="Truck|Camera")
	void ToggleCamera();

	/** Deja activa la cámara de cabina (se usa al subir y al bajar, así siempre se entra en cabina). */
	UFUNCTION(BlueprintCallable, Category="Truck|Camera")
	void UseCabinCamera();

	/** Freno de mano puesto (tecla Espacio apretada). Para el testigo del HUD. */
	UFUNCTION(BlueprintPure, Category="Truck|Driving")
	bool IsHandbrakeOn() const { return bHandbrakeHeld; }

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

	/**
	 * Motor: aplica el acelerador solo si está en marcha y avanza el arranque. Mientras arranca,
	 * si se ve desde la cabina, la cámara vibra (en tercera persona, no).
	 */
	void UpdateEngine(float DeltaSeconds);

	/** Freno, marcha atrás y volante para las luces; y las luces del semi enganchado. */
	void UpdateLights();

	/** Le da o le quita el par al motor de Chaos según el estado (apagado = 0 Nm). */
	void ApplyEngineTorque();

	/** Lo que pide el pie en el acelerador (se aplica en UpdateEngine). */
	float ThrottleInput = 0.f;

	ETruckEngineState EngineState = ETruckEngineState::Off;

	/** Segundos desde que empezó el arranque. */
	float StartElapsed = 0.f;

	/** Gasoil en el tanque, litros (-1 = todavía no se inicializó con el Spec). */
	float FuelLiters = -1.f;
	float FuelFlowLitersPerHour = 0.f;

	/** Kilómetros del camión (ver GetOdometerKm). */
	double OdometerKm = 0.0;

	/** Consume gasoil según la potencia; sin gasoil apaga el motor. */
	void UpdateFuel(float DeltaSeconds);

	/**
	 * Par progresivo después de cada cambio: al entrar una marcha el par sube de 15 % a 100 % en
	 * Spec->ShiftTorqueRampTime (como soltar el embrague con suavidad). Devuelve la fracción
	 * actual. Ejemplo: 0,3 s después de pasar a 3ª, con 0,6 s de rampa, ~55 %.
	 */
	float UpdateShiftTorqueRamp(float DeltaSeconds);

	int32 LastGear = 0;
	float ShiftRampElapsed = 100.f;
	float AppliedTorqueFactor = -1.f;

	/** Ángulo actual del volante, grados. */
	float SteeringWheelAngle = 0.f;

	/**
	 * Suspensión de la cabina: mide la aceleración del chasis (cambio de velocidad) y la pasa
	 * al simulador. Ejemplo: frenar de 60 a 0 en 4 s ≈ -0,42 g -> la cabina se va adelante.
	 */
	void UpdateCab(float DeltaSeconds);

	FCabSuspension CabSuspension;
	FVector LastVelocity = FVector::ZeroVector;
	FVector SmoothedAcceleration = FVector::ZeroVector;
	bool bHasLastVelocity = false;

	/** Deja el camión quieto y frenado (sin conductor). */
	void ApplyParkedState();

	/**
	 * Enganche, cada cuadro: con conductor busca el semi enganchable (para el cartel "[J]");
	 * enganchado, le pasa el freno al semi (frena con el camión).
	 */
	void UpdateCoupling();

	/** Semi suelto cuyo perno rey está cerca de la quinta rueda, alineado y a la altura justa. */
	ATrailerVehicle* FindCouplingCandidate() const;

	/**
	 * Cámara exterior: con semi enganchado se aleja y apunta al centro del conjunto (Spec->Camera),
	 * con transición suave; sin semi vuelve a su posición del BP.
	 */
	void UpdateExteriorCamera(float DeltaSeconds);

	/** Posición y largo del brazo de la cámara exterior según el BP (se toman al empezar). */
	FVector BaseArmRelativeLocation = FVector::ZeroVector;
	float BaseArmLength = 0.f;
	bool bArmBaseCaptured = false;

	/** 0 = encuadre de camión solo, 1 = encuadre del conjunto con semi. */
	float CameraCouplingAlpha = 0.f;
	FVector LastTrailerCenter = FVector::ZeroVector;

	/** Muestra un aviso en pantalla a través del PlayerController (si hay conductor). */
	void ShowDriverMessage(const FText& Message) const;

	TWeakObjectPtr<ATrailerVehicle> CoupledTrailer;
	TWeakObjectPtr<ATrailerVehicle> CouplingCandidate;

	UPROPERTY(Transient)
	TObjectPtr<UPhysicsConstraintComponent> CouplingConstraint;

	/** Pedal de freno y freno de mano actuales (se copian al semi enganchado). */
	float BrakeInputValue = 0.f;
	bool bHandbrakeHeld = false;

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
