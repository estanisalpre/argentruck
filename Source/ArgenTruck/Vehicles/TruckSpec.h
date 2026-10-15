// TruckSpec.h
// Especificación de un modelo de camión: TODOS sus números de física en un Data Asset
// (masa, motor, caja, suspensión y neumáticos por eje, volante). Un camión nuevo = malla +
// Data Asset + Blueprint hijo de ATruckVehicle, sin código.
// Ejemplo: DA_Truck_Mule tiene MassKg = 8500 y FrontAxle.SpringRate = 5000 N/cm.
//
// Cómo se aplica:
//  - Valores del vehículo (chasis, motor, caja, volante): solos, al crear la física
//    (UTruckMovementComponent) y al manejar (ATruckVehicle).
//  - Valores por eje: Chaos los lee de la CLASE de rueda; se copian a las clases de rueda del
//    camión con Tools/EditorPython/apply_truck_spec.py. Si no coinciden, el camión lo avisa
//    en el log al empezar.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "TruckSpec.generated.h"

class UCurveFloat;

/** Suspensión, neumáticos y frenos de UN eje (se aplica a sus dos lados). */
USTRUCT(BlueprintType)
struct FTruckAxleSpec
{
	GENERATED_BODY()

	/** Rigidez del resorte, N/cm. Ejemplo: 5000 con 27.000 N por rueda => se hunde ~5 cm. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="1"))
	float SpringRate = 3000.f;

	/** Fuerza del resorte independiente del recorrido, N. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="0"))
	float SpringPreload = 0.f;

	/** Amortiguación: 0 = rebota mucho, 1 = vuelve sin rebotar (más lento). */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="0", ClampMax="2"))
	float DampingRatio = 0.5f;

	/** Recorrido hacia arriba (compresión) y hacia abajo (extensión), cm. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(Units="cm", ClampMin="1"))
	float MaxRaise = 10.f;

	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(Units="cm", ClampMin="1"))
	float MaxDrop = 10.f;

	/** Barra estabilizadora (resistencia a inclinarse en curva): 1 = normal, menos = se inclina más. */
	UPROPERTY(EditAnywhere, Category="Suspensión", meta=(ClampMin="0"))
	float RollbarScaling = 0.15f;

	/** Agarre lateral del neumático (cuánta fuerza hace al doblar). */
	UPROPERTY(EditAnywhere, Category="Neumáticos", meta=(ClampMin="0"))
	float CorneringStiffness = 5000.f;

	/** Multiplicador general de fricción del neumático. */
	UPROPERTY(EditAnywhere, Category="Neumáticos", meta=(ClampMin="0"))
	float FrictionMultiplier = 3.f;

	/** Par de freno máximo por rueda, Nm. */
	UPROPERTY(EditAnywhere, Category="Frenos", meta=(ClampMin="0"))
	float MaxBrakeTorque = 8000.f;

	/** Par del freno de mano por rueda, Nm (0 = este eje no tiene freno de mano). */
	UPROPERTY(EditAnywhere, Category="Frenos", meta=(ClampMin="0"))
	float MaxHandbrakeTorque = 0.f;

	/** Ángulo máximo de las ruedas, grados (0 = el eje no dobla). */
	UPROPERTY(EditAnywhere, Category="Dirección", meta=(Units="Degrees", ClampMin="0", ClampMax="60"))
	float MaxSteerAngle = 0.f;
};

/**
 * Volante simulado (teclado): mientras se mantiene A/D el volante gira progresivamente; al
 * soltar vuelve solo al centro, más rápido cuanto más rápido se va (detenido casi no vuelve).
 * Ejemplo: con 720° por lado y 360°/s, ir de centro a tope con A tarda 2 s a baja velocidad.
 */
USTRUCT(BlueprintType)
struct FTruckSteeringSpec
{
	GENERATED_BODY()

	/** Giro del volante de centro a tope, grados. 720 = 2 vueltas por lado (4 de tope a tope). */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(Units="Degrees", ClampMin="90"))
	float SteeringWheelMaxAngle = 720.f;

	/** Velocidad con que gira el volante manteniendo la tecla, detenido o despacio, °/s. */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="1"))
	float TurnRateLowSpeed = 360.f;

	/** Velocidad de giro a alta velocidad (más suave para no volcar), °/s. */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="1"))
	float TurnRateHighSpeed = 90.f;

	/** Desde qué velocidad se usa TurnRateHighSpeed (en el medio se interpola), km/h. */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="1"))
	float HighSpeedKmh = 80.f;

	/** Retorno al centro al soltar, detenido, °/s (un camión quieto casi no se endereza). */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="0"))
	float ReturnRateStopped = 15.f;

	/** Retorno al centro al soltar, andando, °/s. */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="0"))
	float ReturnRateMoving = 240.f;

	/** Velocidad a partir de la cual el retorno es ReturnRateMoving, km/h. */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="1"))
	float ReturnFullSpeedKmh = 40.f;

	/**
	 * Con el motor APAGADO no hay dirección asistida: el volante gira (y vuelve) mucho más lento.
	 * Detenido, °/s. Ejemplo: 5 = un cuarto de vuelta tarda 18 s.
	 */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="0"))
	float EngineOffRateStopped = 5.f;

	/** Con el motor apagado, andando (desde ReturnFullSpeedKmh), °/s. */
	UPROPERTY(EditAnywhere, Category="Volante", meta=(ClampMin="0"))
	float EngineOffRateMoving = 15.f;
};

/**
 * Suspensión de la cabina: la cabina va montada sobre resortes encima del chasis.
 * Al frenar se va hacia adelante, al acelerar hacia atrás y en las curvas hacia afuera; después
 * vuelve meciéndose. Ejemplo: frenando a 0,5 g con PitchPerG = 4 -> la cabina se inclina 2°.
 */
USTRUCT(BlueprintType)
struct FTruckCabSpec
{
	GENERATED_BODY()

	/** Inclinación adelante/atrás por cada g de aceleración o frenado, grados. */
	UPROPERTY(EditAnywhere, Category="Cabina", meta=(Units="Degrees", ClampMin="0"))
	float PitchPerG = 4.f;

	/** Inclinación hacia los costados por cada g de fuerza en curva, grados. */
	UPROPERTY(EditAnywhere, Category="Cabina", meta=(Units="Degrees", ClampMin="0"))
	float RollPerG = 4.f;

	/** Inclinación máxima adelante/atrás y a los costados, grados (tope de la suspensión). */
	UPROPERTY(EditAnywhere, Category="Cabina", meta=(Units="Degrees", ClampMin="0"))
	float MaxPitch = 5.f;

	UPROPERTY(EditAnywhere, Category="Cabina", meta=(Units="Degrees", ClampMin="0"))
	float MaxRoll = 5.f;

	/** Qué tan "blanda" es: oscilaciones por segundo. 1 = lenta y suave, 3 = dura y rápida. */
	UPROPERTY(EditAnywhere, Category="Cabina", meta=(ClampMin="0.1", ClampMax="10"))
	float Frequency = 1.2f;

	/** Cuánto rebota al volver: 0 = se mece mucho, 1 = vuelve sin mecerse. */
	UPROPERTY(EditAnywhere, Category="Cabina", meta=(ClampMin="0", ClampMax="2"))
	float DampingRatio = 0.35f;
};

/**
 * Sonido de motor sintetizado (provisorio, sin grabaciones): un "golpe" por cada explosión.
 * Ejemplo: 6 cilindros a 600 rpm = 30 explosiones por segundo (el "tuc-tuc" del ralentí).
 */
USTRUCT(BlueprintType)
struct FTruckEngineSoundSpec
{
	GENERATED_BODY()

	/** Cilindros del motor (define el ritmo de las explosiones). Un diésel de camión: 6. */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(ClampMin="1", ClampMax="16"))
	int32 Cylinders = 6;

	/** Volumen general (0..1). */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(ClampMin="0", ClampMax="2"))
	float Volume = 0.7f;

	/** Volumen sin acelerar, como fracción del general. Ejemplo: 0,35 = ralentí más bajo. */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(ClampMin="0", ClampMax="1"))
	float IdleVolume = 0.35f;

	/** Timbre sin acelerar (más bajo = más grave y apagado), Hz. */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(ClampMin="50"))
	float DullToneHz = 350.f;

	/** Timbre a fondo (más alto = más áspero y "abierto"), Hz. */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(ClampMin="100"))
	float BrightToneHz = 2200.f;

	/** Volumen del burro de arranque, como fracción del general. */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(ClampMin="0", ClampMax="1"))
	float StarterVolume = 0.5f;

	/** Distancia a la que el motor deja de oírse, cm. Ejemplo: 6000 = 60 m. */
	UPROPERTY(EditAnywhere, Category="Sonido", meta=(Units="cm", ClampMin="100"))
	float FalloffDistance = 6000.f;
};

/** Especificación completa de un modelo de camión (Data Asset DA_Truck_*). */
UCLASS(BlueprintType)
class UTruckSpec : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Masa del camión vacío, kg. La carga se sumará en la Fase 4. */
	UPROPERTY(EditAnywhere, Category="Chasis", meta=(Units="Kilograms", ClampMin="100"))
	float MassKg = 8500.f;

	/** Centro de masa respecto del origen del camión (piso, entre ejes), cm. */
	UPROPERTY(EditAnywhere, Category="Chasis")
	FVector CenterOfMass = FVector(55.f, 0.f, 110.f);

	/** Coeficiente aerodinámico (Cd). Un tractor: ~0,6–0,8. */
	UPROPERTY(EditAnywhere, Category="Chasis", meta=(ClampMin="0"))
	float DragCoefficient = 0.7f;

	/** Par máximo del motor, Nm (se multiplica por la curva). */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="1"))
	float MaxTorque = 2300.f;

	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="100"))
	float MaxRPM = 2200.f;

	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="100"))
	float IdleRPM = 600.f;

	/** Freno motor al soltar el acelerador (0..1). */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="0", ClampMax="1"))
	float EngineBrakeEffect = 0.3f;

	/**
	 * Inercia del motor al subir de vueltas (más alto = sube más lento). Un diésel de camión es
	 * pesado: con el valor de auto de Chaos (5) en punto muerto se acelera tan rápido que, en
	 * cada cambio de marcha, la caja automática pide otra y se queda "cazando" marchas.
	 */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="0.1"))
	float EngineRevUpMOI = 20.f;

	/** Velocidad con que caen las vueltas al soltar el acelerador, rpm/s. */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="1"))
	float EngineRevDownRate = 400.f;

	/** Cuánto tarda el arranque (burro de arranque) hasta quedar en ralentí, s. */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(Units="Seconds", ClampMin="0"))
	float StartDuration = 1.2f;

	/** Vibración de la cámara de cabina durante el arranque, grados (0 = sin vibración). */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(Units="Degrees", ClampMin="0"))
	float StartShakeAngle = 0.6f;

	/** Rapidez de esa vibración, sacudidas por segundo. */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="1"))
	float StartShakeFrequency = 18.f;

	/**
	 * Qué tan rápido responde el acelerador: fracción por segundo. Ejemplo: 2 = de 0 a fondo en
	 * 0,5 s (con W, que es todo o nada, evita el tirón).
	 */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="0.1"))
	float ThrottleRiseRate = 2.f;

	/** Qué tan rápido se suelta el acelerador, fracción por segundo. */
	UPROPERTY(EditAnywhere, Category="Motor", meta=(ClampMin="0.1"))
	float ThrottleFallRate = 4.f;

	/** Curva de par normalizada: X = rpm, Y = fracción de MaxTorque (Curve_Engine_Torque_*). */
	UPROPERTY(EditAnywhere, Category="Motor")
	TObjectPtr<UCurveFloat> TorqueCurve;

	/**
	 * Caja automática (true) o secuencial (false): Shift sube, Ctrl baja (... 1 -> N -> R).
	 * En secuencial, S es solo freno (la reversa se elige con la caja).
	 */
	UPROPERTY(EditAnywhere, Category="Caja")
	bool bAutomatic = true;

	/** Relaciones de cada marcha hacia adelante (1ª primero). */
	UPROPERTY(EditAnywhere, Category="Caja")
	TArray<float> ForwardGearRatios = {12.3f, 8.6f, 6.1f, 4.3f, 3.1f, 2.2f, 1.6f, 1.25f, 1.f};

	UPROPERTY(EditAnywhere, Category="Caja")
	TArray<float> ReverseGearRatios = {11.f};

	/** Relación del diferencial (multiplica a todas las marchas). */
	UPROPERTY(EditAnywhere, Category="Caja", meta=(ClampMin="0.1"))
	float FinalRatio = 3.4f;

	UPROPERTY(EditAnywhere, Category="Caja", meta=(ClampMin="0"))
	float ChangeUpRPM = 1800.f;

	UPROPERTY(EditAnywhere, Category="Caja", meta=(ClampMin="0"))
	float ChangeDownRPM = 1100.f;

	/** Tiempo de cambio de marcha, s. */
	UPROPERTY(EditAnywhere, Category="Caja", meta=(Units="Seconds", ClampMin="0"))
	float GearChangeTime = 0.6f;

	/**
	 * Después de cada cambio, el par sube de a poco durante este tiempo (como soltar el embrague
	 * con suavidad), s. Ejemplo: 0,6 = sin tirón al entrar la marcha. 0 = todo de golpe.
	 */
	UPROPERTY(EditAnywhere, Category="Caja", meta=(Units="Seconds", ClampMin="0"))
	float ShiftTorqueRampTime = 0.6f;

	/** Eje delantero (el que dobla) y trasero (tracción). */
	UPROPERTY(EditAnywhere, Category="Ejes")
	FTruckAxleSpec FrontAxle;

	UPROPERTY(EditAnywhere, Category="Ejes")
	FTruckAxleSpec RearAxle;

	UPROPERTY(EditAnywhere, Category="Volante")
	FTruckSteeringSpec Steering;

	UPROPERTY(EditAnywhere, Category="Cabina")
	FTruckCabSpec Cab;

	UPROPERTY(EditAnywhere, Category="Sonido")
	FTruckEngineSoundSpec EngineSound;
};
