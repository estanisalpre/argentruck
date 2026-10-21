// TruckSpec.h
// Especificación de un modelo de camión (tractor): TODOS sus números en un Data Asset
// (masa y centro de masa -heredados de UVehicleSpec-, motor, caja, ejes, volante, cabina,
// sonido). Un camión nuevo = malla +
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
#include "Vehicles/VehicleSpec.h"
#include "TruckSpec.generated.h"

class UCurveFloat;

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

/**
 * Combustible (gasoil). El consumo sale de la potencia que entrega el motor:
 *   litros/hora = ralentí + potencia (kW) x litros por kWh.
 * Ejemplo: a 1500 rpm con medio acelerador (~180 kW) -> 2,5 + 180 x 0,24 = ~46 L/h. Con carga
 * se acelera más (y en marchas más bajas), así que gasta más sin reglas aparte.
 */
USTRUCT(BlueprintType)
struct FTruckFuelSpec
{
	GENERATED_BODY()

	/** Capacidad del tanque, litros. Tractores de ruta: 300 a 700 L. */
	UPROPERTY(EditAnywhere, Category="Combustible", meta=(ClampMin="1"))
	float TankLiters = 400.f;

	/** Litros con que arranca una partida nueva. */
	UPROPERTY(EditAnywhere, Category="Combustible", meta=(ClampMin="0"))
	float StartingLiters = 150.f;

	/** Consumo en ralentí (motor en marcha, sin acelerar), litros por hora. */
	UPROPERTY(EditAnywhere, Category="Combustible", meta=(ClampMin="0"))
	float IdleLitersPerHour = 2.5f;

	/** Litros por kWh entregado. Diésel moderno: ~200 g/kWh / 0,84 kg/L = ~0,24. */
	UPROPERTY(EditAnywhere, Category="Combustible", meta=(ClampMin="0"))
	float LitersPerKWh = 0.24f;

	/** Multiplica todo el consumo (pruebas o dificultad). 1 = real. Ejemplo: 20 = 20 veces más. */
	UPROPERTY(EditAnywhere, Category="Combustible", meta=(ClampMin="0"))
	float ConsumptionScale = 1.f;

	/** Debajo de esta fracción del tanque, el HUD avisa "Reserva". Ejemplo: 0,1 = 10 %. */
	UPROPERTY(EditAnywhere, Category="Combustible", meta=(ClampMin="0", ClampMax="1"))
	float ReserveFraction = 0.1f;
};

/**
 * Enganche de semirremolque (quinta rueda). Ejemplo: con 35 cm, el cartel "[J] Enganchar"
 * aparece cuando el perno rey del semi está a menos de 35 cm (en planta) de la quinta rueda.
 */
USTRUCT(BlueprintType)
struct FTruckCouplingSpec
{
	GENERATED_BODY()

	/** Distancia horizontal máxima entre quinta rueda y perno rey para poder enganchar, cm. */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="cm", ClampMin="1"))
	float CouplingDistance = 35.f;

	/** Cuánto más alto puede estar el perno rey que la quinta rueda (el semi baja al enganchar), cm. */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="cm", ClampMin="0"))
	float CouplingHeightTolerance = 30.f;

	/** Ángulo máximo entre camión y semi para poder enganchar, grados. */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="Degrees", ClampMin="0", ClampMax="90"))
	float CouplingMaxAngle = 20.f;

	/** Velocidad máxima para desenganchar, km/h (hay que estar casi detenido). */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(ClampMin="0"))
	float MaxUncoupleSpeedKmh = 3.f;

	/** Cuánto puede cabecear el semi respecto del camión (subidas, lomos de burro), grados. */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="Degrees", ClampMin="0", ClampMax="45"))
	float ArticulationMaxPitch = 10.f;

	/** Cuánto puede inclinarse de costado respecto del camión, grados. */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="Degrees", ClampMin="0", ClampMax="45"))
	float ArticulationMaxRoll = 4.f;

	/**
	 * "Tijera": si el ángulo entre camión y semi supera este valor, el semi se desengancha solo.
	 * Ejemplo: 100 = doblándolo más de 100° (marcha atrás muy cerrada) se suelta.
	 */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="Degrees", ClampMin="30", ClampMax="180"))
	float JackknifeAngle = 100.f;

	/**
	 * Cuánto se levanta el frente del semi al engancharlo, cm (el punto de unión queda esa
	 * altura por encima de la quinta rueda). Sirve para que el semi quede nivelado y no
	 * "mirando el piso". Ejemplo: 10 = el frente sube 10 cm.
	 */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="cm"))
	float CoupledKingpinLift = 0.f;

	/** Cuánto más BAJO que el perno puede estar el punto del semi/acoplado para enganchar, cm. */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="cm", ClampMin="0"))
	float CouplingHeightBelow = 10.f;

	/**
	 * Juego vertical del enganche, cm (0 = trabado, como la quinta rueda). Con lanza de acoplado
	 * (D-057), la punta sube y baja con la altura del perno: la lanza se articula en el tren
	 * delantero y no carga peso. Ejemplo: 40 = la punta puede quedar hasta 40 cm más arriba o abajo.
	 */
	UPROPERTY(EditAnywhere, Category="Enganche", meta=(Units="cm", ClampMin="0"))
	float HitchVerticalPlay = 0.f;
};

/**
 * Cámara exterior con semi enganchado: se aleja y apunta al centro del conjunto.
 * Ejemplo: con CoupledArmExtra = 1300, el brazo de 14 m pasa a 27 m al enganchar.
 */
USTRUCT(BlueprintType)
struct FTruckCameraSpec
{
	GENERATED_BODY()

	/** Cuánto se alarga el brazo de la cámara exterior con semi, cm. */
	UPROPERTY(EditAnywhere, Category="Cámara", meta=(Units="cm", ClampMin="0"))
	float CoupledArmExtra = 1300.f;

	/** Hacia dónde apunta: 0 = centro del camión, 1 = centro del semi, 0,5 = a mitad. */
	UPROPERTY(EditAnywhere, Category="Cámara", meta=(ClampMin="0", ClampMax="1"))
	float CoupledPivotBlend = 0.5f;

	/** Cuánto más alto mira la cámara con semi (para ver por encima de la caja), cm. */
	UPROPERTY(EditAnywhere, Category="Cámara", meta=(Units="cm"))
	float CoupledPivotHeightExtra = 150.f;

	/** Rapidez de la transición al enganchar/desenganchar (1 = tarda 1 s). */
	UPROPERTY(EditAnywhere, Category="Cámara", meta=(ClampMin="0.1"))
	float TransitionSpeed = 1.f;
};

/** Especificación completa de un modelo de camión (Data Asset DA_Truck_*). */
UCLASS(BlueprintType)
class UTruckSpec : public UVehicleSpec
{
	GENERATED_BODY()

public:
	/** Eje delantero (el que dobla) o trasero. */
	virtual const FTruckAxleSpec& GetAxleSpecForWheel(bool bSteeringWheel) const override
	{
		return bSteeringWheel ? FrontAxle : RearAxle;
	}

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

	UPROPERTY(EditAnywhere, Category="Enganche")
	FTruckCouplingSpec Coupling;

	UPROPERTY(EditAnywhere, Category="Combustible")
	FTruckFuelSpec Fuel;

	UPROPERTY(EditAnywhere, Category="Cámara")
	FTruckCameraSpec Camera;
};
