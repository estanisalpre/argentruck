// TruckVehicle.cpp
// Camión con física de Chaos: componentes de entrada/salida y cámaras, interacción con la
// puerta y controles de manejo. Las medidas, la masa, el motor y las ruedas NO están acá:
// se configuran en el Blueprint hijo (BP_TruckMule) con Tools/EditorPython/setup_truck_mule.py.

#include "Vehicles/TruckVehicle.h"
#include "Camera/CameraComponent.h"
#include "ChaosVehicleWheel.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"
#include "ArgenTruck.h"
#include "HAL/IConsoleManager.h"
#include "TimerManager.h"
#include "Vehicles/TruckMovementComponent.h"
#include "Vehicles/TruckSpec.h"
#include "Vehicles/TruckAnimInstance.h"
#include "Vehicles/TruckEngineSoundComponent.h"
#include "Vehicles/TrailerVehicle.h"
#include "Core/WorldGround.h"
#include "Vehicles/Lights/VehicleLightsComponent.h"
#include "EngineUtils.h"
#include "Curves/CurveFloat.h"
#include "Engine/GameInstance.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "PhysicsEngine/PhysicsConstraintComponent.h"

// Diagnóstico de manejo en el log (ver ATruckVehicle::LogDiagnostics). Encendido mientras
// se ajusta la física de la Fase 2; se apaga escribiendo "argentruck.TruckDiagnostics 0".
static TAutoConsoleVariable<int32> CVarTruckDiagnostics(
	TEXT("argentruck.TruckDiagnostics"), 1,
	TEXT("1 = escribe en el log, cada 1 s mientras se maneja, el estado del camión y sus ruedas."));

ATruckVehicle::ATruckVehicle(const FObjectInitializer& ObjectInitializer)
	// El movimiento usa UTruckMovementComponent: aplica el Data Asset (UTruckSpec) a Chaos.
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UTruckMovementComponent>(AWheeledVehiclePawn::VehicleMovementComponentName))
{
	// Cada cuadro: volante simulado (con conductor) y suspensión de la cabina.
	PrimaryActorTick.bCanEverTick = true;

	// Un APawn colocado en el mapa recibe por defecto un controlador de IA al empezar.
	// El camión solo lo maneja el jugador: sin IA automática.
	AutoPossessAI = EAutoPossessAI::Disabled;

	// El mouse mueve la cámara, NO el camión. Ejemplo: mirar a la izquierda en cabina no
	// hace girar el vehículo.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	EnterText = NSLOCTEXT("TruckVehicle", "EnterText", "Subir al camión");

	// Todo cuelga de la malla del vehículo (la raíz, que simula física): viaja con el camión.
	USkeletalMeshComponent* VehicleMesh = GetMesh();

	// AWheeledVehiclePawn crea la malla SIN física (en la plantilla de Epic se tilda a mano en
	// el BP). Sin esto Chaos no simula: el camión queda congelado, 0 rpm y ruedas sin contacto.
	VehicleMesh->BodyInstance.bSimulatePhysics = true;

	// Animación propia en C++ (ruedas, cabina, volante): no hace falta Animation Blueprint.
	VehicleMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	VehicleMesh->SetAnimInstanceClass(UTruckAnimInstance::StaticClass());

	// Puerta: solo responde a trazas de Visibility (el rayo de interacción).
	// No bloquea el paso: ejemplo, el jugador puede pararse "dentro" de la zona sin chocar.
	DoorInteraction = CreateDefaultSubobject<UBoxComponent>(TEXT("DoorInteraction"));
	DoorInteraction->SetupAttachment(VehicleMesh);
	DoorInteraction->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	DoorInteraction->SetCollisionResponseToAllChannels(ECR_Ignore);
	DoorInteraction->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	DoorInteraction->SetGenerateOverlapEvents(false);

	DriverSeat = CreateDefaultSubobject<USceneComponent>(TEXT("DriverSeat"));
	DriverSeat->SetupAttachment(VehicleMesh);

	ExitPoint = CreateDefaultSubobject<USceneComponent>(TEXT("ExitPoint"));
	ExitPoint->SetupAttachment(VehicleMesh);

	// Cámara de cabina: activa por defecto, así al subir se ve desde el asiento.
	// Sigue la rotación del controlador para poder mirar alrededor con el mouse.
	CabinCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("CabinCamera"));
	CabinCamera->SetupAttachment(DriverSeat);
	CabinCamera->bUsePawnControlRotation = true;
	CabinCamera->SetAutoActivate(true);

	// Cámara exterior en un brazo que gira con el mouse alrededor del camión.
	// El brazo se acorta solo si algo se interpone (p. ej. una pared detrás).
	ExteriorSpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ExteriorSpringArm"));
	ExteriorSpringArm->SetupAttachment(VehicleMesh);
	ExteriorSpringArm->bUsePawnControlRotation = true;

	// Sonido del motor: cuelga de la malla (viaja con el camión); su posición va en el BP.
	FifthWheel = CreateDefaultSubobject<USceneComponent>(TEXT("FifthWheel"));
	FifthWheel->SetupAttachment(VehicleMesh);

	EngineSound = CreateDefaultSubobject<UTruckEngineSoundComponent>(TEXT("EngineSound"));
	EngineSound->SetupAttachment(VehicleMesh);
	EngineSound->SetAutoActivate(false);

	Lights = CreateDefaultSubobject<UVehicleLightsComponent>(TEXT("Lights"));

	ExteriorCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ExteriorCamera"));
	ExteriorCamera->SetupAttachment(ExteriorSpringArm, USpringArmComponent::SocketName);
	ExteriorCamera->bUsePawnControlRotation = false;
	ExteriorCamera->SetAutoActivate(false);
}

void ATruckVehicle::BeginPlay()
{
	Super::BeginPlay();

	// Tanque de una partida nueva (si se carga una partida guardada, después se pisa).
	if (FuelLiters < 0.f)
	{
		FuelLiters = Spec ? FMath::Min(Spec->Fuel.StartingLiters, Spec->Fuel.TankLiters) : 0.f;
	}

	// Arranca estacionado y con el motor apagado: sin esto, un camión en pendiente se iría solo.
	ApplyParkedState();
	EngineState = ETruckEngineState::Off;
	ApplyEngineTorque();

	// Sonido: se configura con el Spec y queda generando (en silencio mientras esté apagado).
	if (Spec)
	{
		EngineSound->Configure(Spec->EngineSound);
	}
	EngineSound->Start();

	// El asiento (y con él la cámara de cabina y el conductor) va montado en la cabina, así se
	// inclina con su suspensión. Si el modelo no tiene hueso de cabina, queda en el chasis.
	if (GetMesh()->GetBoneIndex(CabBoneName) != INDEX_NONE)
	{
		DriverSeat->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepWorldTransform, CabBoneName);
	}

	// Partida nueva con acoplado propio: aparece enganchado y derecho detrás (al cuadro siguiente,
	// cuando el acoplado ya creó su tren delantero). Si después se carga una partida, la carga lo
	// desengancha y lo deja donde había quedado.
	if (StartingTrailer)
	{
		GetWorldTimerManager().SetTimerForNextTick([this]()
		{
			ATrailerVehicle* Trailer = StartingTrailer;
			if (Trailer && !CoupledTrailer.IsValid() && !Trailer->IsCoupled())
			{
				PlaceTrailerBehind(Trailer);
				CoupleTrailer(Trailer);
			}
		});
	}

	// Los primeros segundos muestran si el camión se asienta bien sobre la suspensión.
	if (CVarTruckDiagnostics.GetValueOnGameThread() != 0)
	{
		UnattendedDiagnosticsCount = 0;
		GetWorldTimerManager().SetTimer(DiagnosticsTimer, this, &ATruckVehicle::LogDiagnostics, 0.25f, true, 0.f);
	}
}

const UVehicleSpec* ATruckVehicle::GetVehicleSpec() const
{
	return Spec;
}

UChaosWheeledVehicleMovementComponent* ATruckVehicle::GetWheeledMovement() const
{
	return Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
}

void ATruckVehicle::ToggleCamera()
{
	// La vista del jugador sale de la primera cámara ACTIVA del pawn: con prender una y
	// apagar la otra alcanza.
	if (CabinCamera->IsActive())
	{
		CabinCamera->Deactivate();
		ExteriorCamera->Activate();
	}
	else
	{
		UseCabinCamera();
	}
}

void ATruckVehicle::UseCabinCamera()
{
	ExteriorCamera->Deactivate();
	CabinCamera->Activate();
}

bool ATruckVehicle::IsSlowEnoughToExit() const
{
	// Unreal mide en cm/s. 1 km/h = 100000 cm / 3600 s ≈ 27,78 cm/s.
	const float SpeedKmh = GetVelocity().Size() * 0.036f;
	return SpeedKmh <= MaxExitSpeedKmh;
}

bool ATruckVehicle::CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const
{
	// Solo la puerta, y solo si ningún JUGADOR lo está manejando.
	// Ojo: no alcanza con "GetController() == nullptr"; un pawn puede tener un controlador
	// de IA y eso no cuenta como ocupado.
	return HitComponent == DoorInteraction && !IsPlayerControlled();
}

FText ATruckVehicle::GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const
{
	return EnterText;
}

void ATruckVehicle::Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent)
{
	// Subir es tarea del PlayerController: él cambia de pawn y de controles.
	if (AArgenTruckPlayerController* PC = InstigatorPawn ? Cast<AArgenTruckPlayerController>(InstigatorPawn->GetController()) : nullptr)
	{
		PC->EnterVehicle(this);
	}
}

void ATruckVehicle::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);

	if (UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent())
	{
		Movement->SetParked(false);
		Movement->SetHandbrakeInput(false);
	}
	if (ATrailerVehicle* Trailer = CoupledTrailer.Get())
	{
		if (UChaosVehicleMovementComponent* TrailerMovement = Trailer->GetVehicleMovementComponent())
		{
			TrailerMovement->SetParked(false);
		}
	}

	if (CVarTruckDiagnostics.GetValueOnGameThread() != 0)
	{
		GetWorldTimerManager().SetTimer(DiagnosticsTimer, this, &ATruckVehicle::LogDiagnostics, 1.f, true, 0.2f);
	}
}

void ATruckVehicle::UnPossessed()
{
	// Primero se estaciona y después se suelta el control.
	ApplyParkedState();
	SteeringInput = 0.f;  // el volante queda donde estaba (como en un camión real)
	GetWorldTimerManager().ClearTimer(DiagnosticsTimer);
	Super::UnPossessed();
}

void ATruckVehicle::ApplyParkedState()
{
	if (UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent())
	{
		Movement->SetThrottleInput(0.f);
		Movement->SetBrakeInput(0.f);
		Movement->SetSteeringInput(0.f);
		Movement->SetHandbrakeInput(true);
		// Sin conductor, Chaos NO procesa pedales ni freno de mano (exige un controlador).
		// "Parked" sí se aplica siempre: frena todas las ruedas hasta que alguien suba.
		Movement->SetParked(true);
	}
	// El semi enganchado también queda frenado.
	if (ATrailerVehicle* Trailer = CoupledTrailer.Get())
	{
		if (UChaosVehicleMovementComponent* TrailerMovement = Trailer->GetVehicleMovementComponent())
		{
			TrailerMovement->SetParked(true);
		}
	}
	BrakeInputValue = 0.f;
	bHandbrakeHeld = false;
}

void ATruckVehicle::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		Input->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Look);
		Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Look);
		Input->BindAction(ToggleCameraAction, ETriggerEvent::Started, this, &ATruckVehicle::ToggleCamera);
		Input->BindAction(ExitAction, ETriggerEvent::Started, this, &ATruckVehicle::RequestExit);

		// Pedales y volante: "Triggered" mientras se mantiene, "Completed" al soltar (vuelve a 0).
		Input->BindAction(ThrottleAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Throttle);
		Input->BindAction(ThrottleAction, ETriggerEvent::Completed, this, &ATruckVehicle::Throttle);
		Input->BindAction(BrakeAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Brake);
		Input->BindAction(BrakeAction, ETriggerEvent::Completed, this, &ATruckVehicle::Brake);
		Input->BindAction(SteeringAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Steering);
		Input->BindAction(SteeringAction, ETriggerEvent::Completed, this, &ATruckVehicle::Steering);
		Input->BindAction(HandbrakeAction, ETriggerEvent::Started, this, &ATruckVehicle::HandbrakeOn);
		Input->BindAction(HandbrakeAction, ETriggerEvent::Completed, this, &ATruckVehicle::HandbrakeOff);
		Input->BindAction(EngineAction, ETriggerEvent::Started, this, &ATruckVehicle::ToggleEngine);
		Input->BindAction(ShiftUpAction, ETriggerEvent::Started, this, &ATruckVehicle::ShiftUp);
		Input->BindAction(ShiftDownAction, ETriggerEvent::Started, this, &ATruckVehicle::ShiftDown);
		Input->BindAction(CoupleAction, ETriggerEvent::Started, this, &ATruckVehicle::ToggleCoupling);

		// Luces. K: Started = la aprieta, Completed = la suelta (altas momentáneas / señas).
		Input->BindActionValueLambda(LightsAction, ETriggerEvent::Started, [this](const FInputActionValue&) { Lights->CycleHeadlights(); });
		Input->BindActionValueLambda(HighBeamAction, ETriggerEvent::Started, [this](const FInputActionValue&) { Lights->SetHighBeamHeld(true); });
		Input->BindActionValueLambda(HighBeamAction, ETriggerEvent::Completed, [this](const FInputActionValue&) { Lights->SetHighBeamHeld(false); });
		Input->BindActionValueLambda(HazardsAction, ETriggerEvent::Started, [this](const FInputActionValue&) { Lights->ToggleHazards(); });
		Input->BindActionValueLambda(WipersAction, ETriggerEvent::Started, [this](const FInputActionValue&) { Lights->CycleWipers(); });
	}
}

void ATruckVehicle::Look(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void ATruckVehicle::Throttle(const FInputActionValue& Value)
{
	// Al soltar la tecla llega Completed con valor 0. Se aplica en UpdateEngine (si el motor
	// está apagado, el acelerador no hace nada).
	ThrottleInput = Value.Get<float>();
}

void ATruckVehicle::Brake(const FInputActionValue& Value)
{
	BrakeInputValue = Value.Get<float>();
	GetVehicleMovementComponent()->SetBrakeInput(BrakeInputValue);
}

void ATruckVehicle::Steering(const FInputActionValue& Value)
{
	// Ejemplo: A = -1 (izquierda), D = 1 (derecha), stick a medias = 0,5. Al soltar llega 0.
	SteeringInput = Value.Get<float>();
}

void ATruckVehicle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsPlayerControlled())
	{
		UpdateSteering(DeltaSeconds);
	}
	UpdateEngine(DeltaSeconds);
	// Cuentakilómetros: velocidad x tiempo. Ejemplo: 25 m/s durante 1/60 s = 0,42 m = 0,00042 km.
	OdometerKm += GetVelocity().Size() * DeltaSeconds / 100000.0;
	UpdateCoupling();
	UpdateLights();
	UpdateExteriorCamera(DeltaSeconds);
	UpdateCab(DeltaSeconds);
}

void ATruckVehicle::ToggleEngine()
{
	if (EngineState == ETruckEngineState::Running)
	{
		StopEngine();
	}
	else if (EngineState == ETruckEngineState::Off)
	{
		StartEngine();
	}
	// Arrancando: se ignora (hay que esperar a que termine).
}

void ATruckVehicle::StartEngine()
{
	if (EngineState == ETruckEngineState::Off && FuelLiters <= 0.f)
	{
		ShowDriverMessage(NSLOCTEXT("TruckVehicle", "NoFuelStart", "Sin gasoil: el motor no arranca"));
		return;
	}
	if (EngineState == ETruckEngineState::Off)
	{
		EngineState = ETruckEngineState::Starting;
		StartElapsed = 0.f;
	}
}

void ATruckVehicle::StopEngine()
{
	EngineState = ETruckEngineState::Off;
	CabinCamera->ClearAdditiveOffset();
	ApplyEngineTorque();
}

void ATruckVehicle::ApplyEngineTorque()
{
	// Apagado o arrancando = el motor no empuja. En marcha = el par del Spec.
	if (UChaosWheeledVehicleMovementComponent* Movement = GetWheeledMovement())
	{
		const bool bRunning = EngineState == ETruckEngineState::Running && Spec;
		const float Factor = bRunning ? FMath::Max(AppliedTorqueFactor, 0.15f) : 0.f;
		Movement->SetMaxEngineTorque(bRunning ? Spec->MaxTorque * Factor : 0.f);
	}
}

float ATruckVehicle::GetDisplayedRPM() const
{
	const UChaosWheeledVehicleMovementComponent* Movement = GetWheeledMovement();
	switch (EngineState)
	{
	case ETruckEngineState::Running:
		return Movement ? Movement->GetEngineRotationSpeed() : 0.f;
	case ETruckEngineState::Starting:
	{
		// Sube de 0 al ralentí durante el arranque. Ejemplo: a mitad del arranque, ~300 rpm.
		const float Duration = Spec ? FMath::Max(Spec->StartDuration, KINDA_SMALL_NUMBER) : 1.f;
		const float Idle = Spec ? Spec->IdleRPM : 600.f;
		return Idle * FMath::Clamp(StartElapsed / Duration, 0.f, 1.f);
	}
	default:
		return 0.f;
	}
}

void ATruckVehicle::UpdateEngine(float DeltaSeconds)
{
	// Acelerador: solo con el motor en marcha y con conductor (sin conductor no se toca, así
	// las pruebas automáticas pueden mandar los pedales directo a Chaos).
	UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent();
	const bool bRunning = EngineState == ETruckEngineState::Running;
	if (IsPlayerControlled())
	{
		Movement->SetThrottleInput(bRunning ? ThrottleInput : 0.f);
	}

	UpdateFuel(DeltaSeconds);
	if (EngineState != ETruckEngineState::Running && bRunning)
	{
		return;  // se quedó sin gasoil en este cuadro
	}

	// Par progresivo después de cada cambio (sin tirón al entrar la marcha).
	if (bRunning)
	{
		const float Factor = UpdateShiftTorqueRamp(DeltaSeconds);
		if (FMath::Abs(Factor - AppliedTorqueFactor) > 0.01f || (Factor >= 1.f && AppliedTorqueFactor < 1.f))
		{
			AppliedTorqueFactor = Factor;
			ApplyEngineTorque();
		}
	}

	// Sonido: rpm, cuánto se acelera y estado. Sin conductor (pruebas automáticas) se usa lo
	// que tenga Chaos como acelerador.
	const float Load = IsPlayerControlled() ? (bRunning ? ThrottleInput : 0.f) : Movement->GetThrottleInput();
	EngineSound->SetEngineState(GetDisplayedRPM(), Load, bRunning, EngineState == ETruckEngineState::Starting);

	if (EngineState != ETruckEngineState::Starting)
	{
		return;
	}

	StartElapsed += DeltaSeconds;
	const float Duration = Spec ? Spec->StartDuration : 1.2f;

	// Vibración del arranque, solo si se está mirando desde la cabina. Sube y baja con una
	// curva suave (seno) para no empezar ni cortar de golpe.
	CabinCamera->ClearAdditiveOffset();
	if (IsPlayerControlled() && CabinCamera->IsActive() && Duration > 0.f && StartElapsed < Duration)
	{
		const float Envelope = FMath::Sin(PI * StartElapsed / Duration);
		const float Angle = (Spec ? Spec->StartShakeAngle : 0.6f) * Envelope;
		const float T = StartElapsed * (Spec ? Spec->StartShakeFrequency : 18.f);
		const FRotator Shake(FMath::PerlinNoise1D(T) * Angle, FMath::PerlinNoise1D(T + 37.f) * Angle * 0.5f,
			FMath::PerlinNoise1D(T + 71.f) * Angle * 0.3f);
		const FVector Bounce(0.f, 0.f, FMath::PerlinNoise1D(T + 13.f) * 0.4f * Envelope);
		CabinCamera->AddAdditiveOffset(FTransform(Shake, Bounce), 0.f);
	}

	if (StartElapsed >= Duration)
	{
		EngineState = ETruckEngineState::Running;
		CabinCamera->ClearAdditiveOffset();
		ApplyEngineTorque();
	}
}

void ATruckVehicle::UpdateFuel(float DeltaSeconds)
{
	FuelFlowLitersPerHour = 0.f;
	if (EngineState != ETruckEngineState::Running || !Spec)
	{
		return;
	}
	const FTruckFuelSpec& Fuel = Spec->Fuel;
	UChaosWheeledVehicleMovementComponent* Movement = GetWheeledMovement();
	if (!Movement)
	{
		return;
	}

	// Potencia = par x velocidad angular. Par = acelerador x par máximo x curva(rpm).
	// Ejemplo: 1500 rpm, medio acelerador, curva 1 -> 0,5 x 2300 Nm x 157 rad/s = ~180 kW.
	const float Rpm = Movement->GetEngineRotationSpeed();
	const float CurveFactor = Spec->TorqueCurve ? Spec->TorqueCurve->GetFloatValue(Rpm) : 1.f;
	const float TorqueNm = Movement->GetThrottleInput() * Spec->MaxTorque * CurveFactor * FMath::Max(AppliedTorqueFactor, 0.15f);
	const float PowerKW = FMath::Max(TorqueNm * Rpm * 2.f * PI / 60.f / 1000.f, 0.f);
	FuelFlowLitersPerHour = (Fuel.IdleLitersPerHour + PowerKW * Fuel.LitersPerKWh) * Fuel.ConsumptionScale;

	FuelLiters = FMath::Max(FuelLiters - FuelFlowLitersPerHour * DeltaSeconds / 3600.f, 0.f);
	if (FuelLiters <= 0.f)
	{
		UE_LOG(LogArgenTruck, Log, TEXT("%s se quedó sin gasoil"), *GetName());
		StopEngine();
		ShowDriverMessage(NSLOCTEXT("TruckVehicle", "OutOfFuel", "¡Te quedaste sin gasoil! El motor se apagó"));
	}
}

float ATruckVehicle::GetFuelCapacity() const
{
	return Spec ? Spec->Fuel.TankLiters : 0.f;
}

bool ATruckVehicle::IsFuelInReserve() const
{
	return Spec && FuelLiters < Spec->Fuel.TankLiters * Spec->Fuel.ReserveFraction;
}

float ATruckVehicle::AddFuel(float Liters)
{
	const float Before = FMath::Max(FuelLiters, 0.f);
	FuelLiters = FMath::Clamp(Before + FMath::Max(Liters, 0.f), 0.f, GetFuelCapacity());
	return FuelLiters - Before;
}

void ATruckVehicle::SetFuelLiters(float Liters)
{
	FuelLiters = FMath::Clamp(Liters, 0.f, GetFuelCapacity());
}

float ATruckVehicle::UpdateShiftTorqueRamp(float DeltaSeconds)
{
	const UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent();
	const int32 Gear = Movement ? Movement->GetCurrentGear() : 0;
	if (Gear != LastGear)
	{
		// Entró una marcha (no punto muerto): empieza la rampa. Ejemplo: N -> 1, 2 -> 3, N -> R.
		if (Gear != 0)
		{
			ShiftRampElapsed = 0.f;
		}
		LastGear = Gear;
	}
	ShiftRampElapsed += DeltaSeconds;

	const float RampTime = Spec ? Spec->ShiftTorqueRampTime : 0.6f;
	if (RampTime <= KINDA_SMALL_NUMBER)
	{
		return 1.f;
	}
	const float Alpha = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(ShiftRampElapsed / RampTime, 0.f, 1.f));
	return FMath::Lerp(0.15f, 1.f, Alpha);
}

void ATruckVehicle::ShiftUp()
{
	UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent();
	if (Movement && !Movement->GetUseAutoGears())
	{
		// -1 = R, 0 = N, 1..N = marchas. Ejemplo: en N, Shift pone 1ª.
		const int32 TopGear = Spec ? Spec->ForwardGearRatios.Num() : 1;
		Movement->SetTargetGear(FMath::Min(Movement->GetTargetGear() + 1, TopGear), false);
	}
}

void ATruckVehicle::ShiftDown()
{
	UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent();
	if (Movement && !Movement->GetUseAutoGears())
	{
		// Ejemplo: en 1ª, Ctrl pone N; en N, Ctrl pone R.
		Movement->SetTargetGear(FMath::Max(Movement->GetTargetGear() - 1, -1), false);
	}
}

void ATruckVehicle::UpdateCab(float DeltaSeconds)
{
	if (DeltaSeconds <= KINDA_SMALL_NUMBER)
	{
		return;
	}

	// Aceleración del chasis = cambio de velocidad / tiempo, en los ejes del camión.
	const FVector Velocity = GetVelocity();
	const FVector WorldAcceleration = bHasLastVelocity ? (Velocity - LastVelocity) / DeltaSeconds : FVector::ZeroVector;
	LastVelocity = Velocity;
	bHasLastVelocity = true;

	// Se suaviza (la física tiene pequeños saltos de un cuadro a otro que harían temblar la cabina).
	const FVector LocalAcceleration = GetActorRotation().UnrotateVector(WorldAcceleration);
	SmoothedAcceleration = FMath::Lerp(SmoothedAcceleration, LocalAcceleration, FMath::Clamp(DeltaSeconds * 10.f, 0.f, 1.f));

	static const FTruckCabSpec DefaultCab;
	CabSuspension.Update(SmoothedAcceleration, DeltaSeconds, Spec ? Spec->Cab : DefaultCab);
}

void ATruckVehicle::UpdateSteering(float DeltaSeconds)
{
	UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent();
	if (!Movement)
	{
		return;
	}

	static const FTruckSteeringSpec DefaultSteering;
	const FTruckSteeringSpec& S = Spec ? Spec->Steering : DefaultSteering;
	const float SpeedKmh = FMath::Abs(Movement->GetForwardSpeed()) * 0.036f;

	// Sin motor no hay dirección asistida: gira y vuelve muy lento (volante "duro").
	// Ejemplo: 5°/s detenido, 15°/s andando.
	const bool bPowerSteering = EngineState == ETruckEngineState::Running;
	const float MovingAlpha = FMath::Clamp(SpeedKmh / S.ReturnFullSpeedKmh, 0.f, 1.f);
	const float EngineOffRate = FMath::Lerp(S.EngineOffRateStopped, S.EngineOffRateMoving, MovingAlpha);

	if (FMath::Abs(SteeringInput) > KINDA_SMALL_NUMBER)
	{
		// Girando: más lento cuanto más rápido se va. Ejemplo: 360°/s detenido, 90°/s a 80 km/h.
		const float Alpha = FMath::Clamp(SpeedKmh / S.HighSpeedKmh, 0.f, 1.f);
		const float Rate = bPowerSteering ? FMath::Lerp(S.TurnRateLowSpeed, S.TurnRateHighSpeed, Alpha) : EngineOffRate;
		SteeringWheelAngle += SteeringInput * Rate * DeltaSeconds;
	}
	else
	{
		// Soltado: vuelve al centro. Ejemplo: 15°/s detenido, 240°/s desde 40 km/h.
		const float Rate = bPowerSteering ? FMath::Lerp(S.ReturnRateStopped, S.ReturnRateMoving, MovingAlpha) : EngineOffRate;
		SteeringWheelAngle = FMath::FInterpConstantTo(SteeringWheelAngle, 0.f, DeltaSeconds, Rate);
	}

	SteeringWheelAngle = FMath::Clamp(SteeringWheelAngle, -S.SteeringWheelMaxAngle, S.SteeringWheelMaxAngle);

	// Las ruedas siguen al volante: volante a tope = ruedas a su ángulo máximo.
	Movement->SetSteeringInput(SteeringWheelAngle / S.SteeringWheelMaxAngle);
}

void ATruckVehicle::HandbrakeOn()
{
	bHandbrakeHeld = true;
	GetVehicleMovementComponent()->SetHandbrakeInput(true);
}

void ATruckVehicle::HandbrakeOff()
{
	bHandbrakeHeld = false;
	GetVehicleMovementComponent()->SetHandbrakeInput(false);
}

void ATruckVehicle::RequestExit()
{
	if (AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(GetController()))
	{
		PC->ExitVehicle();
	}
}

void ATruckVehicle::LogDiagnostics()
{
	UChaosWheeledVehicleMovementComponent* Movement = GetWheeledMovement();
	if (!Movement)
	{
		UE_LOG(LogArgenTruck, Warning, TEXT("Camión %s: sin componente de movimiento de Chaos"), *GetName());
		return;
	}

	// Sin conductor solo se registran los primeros 5 s (20 x 0,25 s).
	if (!IsPlayerControlled() && ++UnattendedDiagnosticsCount > 20)
	{
		GetWorldTimerManager().ClearTimer(DiagnosticsTimer);
		return;
	}

	const USkeletalMeshComponent* VehicleMesh = GetMesh();
	UE_LOG(LogArgenTruck, Log, TEXT("Camión t=%.2f: pos %s, vel %s cm/s, giro %s grados/s, rot %s, centro de masa %s"),
		GetWorld()->GetTimeSeconds(), *GetActorLocation().ToCompactString(),
		*VehicleMesh->GetPhysicsLinearVelocity().ToCompactString(),
		*VehicleMesh->GetPhysicsAngularVelocityInDegrees().ToCompactString(),
		*GetActorRotation().ToCompactString(), *VehicleMesh->GetCenterOfMass().ToCompactString());

	UE_LOG(LogArgenTruck, Log, TEXT("Camión: motor %s, %.1f km/h, marcha %d, %.0f rpm, acelerador %.2f, freno %.2f, volante %.0f°, física %d, masa %.0f kg"),
		*UEnum::GetValueAsString(EngineState), Movement->GetForwardSpeed() * 0.036f, Movement->GetCurrentGear(), GetDisplayedRPM(),
		Movement->GetThrottleInput(), Movement->GetBrakeInput(), SteeringWheelAngle,
		GetMesh()->IsSimulatingPhysics() ? 1 : 0, GetMesh()->GetMass());

	// Por rueda: ¿toca el piso? ¿cuánta fuerza hace el resorte? ¿dónde toca?
	// Ejemplo sano: contacto 1 en las 4 ruedas y resortes con fuerzas de miles de N.
	for (int32 Index = 0; Index < Movement->WheelSetups.Num() && Index < Movement->Wheels.Num(); ++Index)
	{
		const FWheelStatus& Status = Movement->GetWheelState(Index);
		const UChaosVehicleWheel* Wheel = Movement->Wheels[Index];
		UE_LOG(LogArgenTruck, Log, TEXT("  rueda %s: contacto %d, aire %d, resorte %.0f N, compresión %.1f cm, toca en %s, hueso en %s"),
			*Movement->WheelSetups[Index].BoneName.ToString(), Status.bInContact ? 1 : 0, (Wheel && Wheel->IsInAir()) ? 1 : 0,
			Status.SpringForce, Wheel ? Wheel->GetSuspensionOffset() : 0.f,
			*Status.HitLocation.ToCompactString(),
			*GetMesh()->GetBoneLocation(Movement->WheelSetups[Index].BoneName).ToCompactString());
	}
}

// --- Enganche del semirremolque -----------------------------------------------------------

void ATruckVehicle::UpdateCoupling()
{
	CouplingCandidate = (IsPlayerControlled() && !CoupledTrailer.IsValid()) ? FindCouplingCandidate() : nullptr;

	// Enganchado: el semi frena con el camión (pedal y freno de mano).
	if (ATrailerVehicle* Trailer = CoupledTrailer.Get())
	{
		// "Tijera": demasiado doblado -> se suelta solo (a cualquier velocidad).
		static const FTruckCouplingSpec DefaultCoupling;
		const FTruckCouplingSpec& C = Spec ? Spec->Coupling : DefaultCoupling;
		// Ángulo entre el camión y lo que va enganchado: el semi, o la LANZA del acoplado.
		const float Articulation = FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, Trailer->GetCouplingYaw()));
		if (Articulation > C.JackknifeAngle)
		{
			UE_LOG(LogArgenTruck, Log, TEXT("Tijera: %.0f° > %.0f°, se desengancha %s"), Articulation, C.JackknifeAngle, *GetNameSafe(Trailer));
			const FText Kind = Trailer->GetKindName();
			UncoupleTrailer(true, true);
			ShowDriverMessage(FText::Format(NSLOCTEXT("TruckVehicle", "Jackknife", "¡Demasiado doblado: se desenganchó el {0}!"), Kind));
			return;
		}

		if (IsPlayerControlled())
		{
			Trailer->SetBrakes(BrakeInputValue, bHandbrakeHeld);   // caja y, en el acoplado, el tren delantero
		}
	}
}

ATrailerVehicle* ATruckVehicle::FindCouplingCandidate() const
{
	static const FTruckCouplingSpec DefaultCoupling;
	const FTruckCouplingSpec& C = Spec ? Spec->Coupling : DefaultCoupling;
	const FVector FifthWheelLocation = FifthWheel->GetComponentLocation();

	ATrailerVehicle* Best = nullptr;
	float BestDistance = C.CouplingDistance;
	for (TActorIterator<ATrailerVehicle> It(GetWorld()); It; ++It)
	{
		ATrailerVehicle* Trailer = *It;
		if (!Trailer || Trailer->IsCoupled())
		{
			continue;
		}
		// En planta, cerca; en altura, el perno rey (o el ojo de la lanza) a la altura del enganche
		// del camión, o un poco más arriba; y los dos apuntando más o menos para el mismo lado.
		// Ejemplo: perno rey 20 cm detrás y 8 cm arriba, semi girado 10° -> enganchable.
		const USceneComponent* Point = Trailer->GetCouplingPoint();
		if (!Point)
		{
			continue;
		}
		const FVector Kingpin = Point->GetComponentLocation();
		const float Distance = FVector::Dist2D(Kingpin, FifthWheelLocation);
		const float Height = Kingpin.Z - FifthWheelLocation.Z;
		const float Angle = FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, Trailer->GetCouplingYaw()));
		if (Distance <= BestDistance && Height >= -C.CouplingHeightBelow && Height <= C.CouplingHeightTolerance && Angle <= C.CouplingMaxAngle)
		{
			Best = Trailer;
			BestDistance = Distance;
		}
	}
	return Best;
}

void ATruckVehicle::ToggleCoupling()
{
	if (CoupledTrailer.IsValid())
	{
		UncoupleTrailer();
	}
	else if (ATrailerVehicle* Candidate = FindCouplingCandidate())
	{
		// Los semis de la playa son de un contrato: solo se engancha el del trabajo aceptado.
		const UJobSubsystem* Jobs = GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr;
		if (Jobs && !Jobs->CanCoupleTrailer(Candidate))
		{
			ShowDriverMessage(FText::Format(NSLOCTEXT("TruckVehicle", "NotYourTrailer", "Ese {0} es de otro trabajo"), Candidate->GetKindName()));
			return;
		}
		CoupleTrailer(Candidate);
	}
	else
	{
		ShowDriverMessage(NSLOCTEXT("TruckVehicle", "NoTrailer", "No hay nada en posición para enganchar"));
	}
}

bool ATruckVehicle::CoupleTrailer(ATrailerVehicle* Trailer)
{
	if (!Trailer || CoupledTrailer.IsValid() || Trailer->IsCoupled())
	{
		return false;
	}

	static const FTruckCouplingSpec DefaultCoupling;
	const FTruckCouplingSpec& C = Spec ? Spec->Coupling : DefaultCoupling;

	// La articulación se ubica en la quinta rueda, con su eje X apuntando hacia ARRIBA: así el
	// "twist" (giro alrededor de X) es el giro del semi a los costados (libre) y los dos
	// "swing" son cabeceo e inclinación (limitados).
	const FRotator JointRotation(90.f, GetActorRotation().Yaw, 0.f);
	CouplingConstraint = NewObject<UPhysicsConstraintComponent>(this, TEXT("CouplingConstraint"));
	CouplingConstraint->RegisterComponent();
	// El punto de unión puede quedar unos cm sobre la quinta rueda (CoupledKingpinLift): levanta
	// el frente del semi para que quede nivelado.
	CouplingConstraint->SetWorldLocationAndRotation(
		FifthWheel->GetComponentLocation() + FVector(0.f, 0.f, C.CoupledKingpinLift), JointRotation);
	// Camión y semi SÍ chocan entre sí: doblándolo demasiado, el semi pega contra la cabina.
	CouplingConstraint->SetDisableCollision(false);
	// X es la vertical: trabada en la quinta rueda; con lanza, juego para que la punta suba o baje.
	if (C.HitchVerticalPlay > 0.f)
	{
		CouplingConstraint->SetLinearXLimit(LCM_Limited, C.HitchVerticalPlay);
	}
	else
	{
		CouplingConstraint->SetLinearXLimit(LCM_Locked, 0.f);
	}
	CouplingConstraint->SetLinearYLimit(LCM_Locked, 0.f);
	CouplingConstraint->SetLinearZLimit(LCM_Locked, 0.f);
	CouplingConstraint->SetAngularTwistLimit(ACM_Free, 0.f);
	CouplingConstraint->SetAngularSwing1Limit(ACM_Limited, C.ArticulationMaxPitch);
	CouplingConstraint->SetAngularSwing2Limit(ACM_Limited, C.ArticulationMaxRoll);
	// Del lado del acoplado se une el TREN DELANTERO (la lanza), no la caja.
	UPrimitiveComponent* TrailerBody = Trailer->GetCouplingMesh();
	CouplingConstraint->SetConstrainedComponents(GetMesh(), NAME_None, TrailerBody, NAME_None);

	// Del lado del semi, el punto de unión es su PERNO REY (o el ojo de la lanza), no donde quedó
	// el semi: la física lo lleva hasta la quinta rueda. Ejemplo: si el perno rey estaba 8 cm más
	// alto, el semi baja.
	const FTransform JointOnTrailer = FTransform(JointRotation, Trailer->GetCouplingPoint()->GetComponentLocation())
		.GetRelativeTransform(TrailerBody->GetComponentTransform());
	CouplingConstraint->SetConstraintReferenceFrame(EConstraintFrame::Frame2, JointOnTrailer);

	CoupledTrailer = Trailer;
	Trailer->SetCoupled(true, FifthWheel);
	if (UJobSubsystem* Jobs = GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr)
	{
		Jobs->OnTrailerCoupled(Trailer);  // si es el semi del trabajo: "Llevá la carga a ..."
	}
	ShowDriverMessage(FText::Format(NSLOCTEXT("TruckVehicle", "Coupled", "Enganchado el {0}"), Trailer->GetKindName()));
	UE_LOG(LogArgenTruck, Log, TEXT("Enganchado %s"), *GetNameSafe(Trailer));
	return true;
}

bool ATruckVehicle::UncoupleTrailer(bool bForce, bool bQuiet)
{
	ATrailerVehicle* Trailer = CoupledTrailer.Get();
	if (!Trailer)
	{
		return false;
	}

	static const FTruckCouplingSpec DefaultCoupling;
	const FTruckCouplingSpec& C = Spec ? Spec->Coupling : DefaultCoupling;
	if (!bForce && GetVelocity().Size() * 0.036f > C.MaxUncoupleSpeedKmh)
	{
		ShowDriverMessage(NSLOCTEXT("TruckVehicle", "UncoupleTooFast", "Detené el camión para desenganchar"));
		return false;
	}

	if (CouplingConstraint)
	{
		CouplingConstraint->BreakConstraint();
		CouplingConstraint->DestroyComponent();
		CouplingConstraint = nullptr;
	}
	Trailer->SetCoupled(false);
	CoupledTrailer = nullptr;
	UJobSubsystem* Jobs = GetGameInstance() ? GetGameInstance()->GetSubsystem<UJobSubsystem>() : nullptr;
	if (Jobs && Jobs->OnTrailerUncoupled(Trailer) && !bQuiet)
	{
		// Ejemplo: "Carga entregada en Acopio del Sur. Falta cobrar".
		ShowDriverMessage(FText::Format(NSLOCTEXT("TruckVehicle", "Delivered", "Carga entregada en {0}. Falta cobrar"),
			Jobs->GetActiveJob().Contract.DestinationLabel));
		UE_LOG(LogArgenTruck, Log, TEXT("Desenganchado %s (entregado)"), *GetNameSafe(Trailer));
		return true;
	}
	if (!bQuiet)
	{
		ShowDriverMessage(FText::Format(NSLOCTEXT("TruckVehicle", "Uncoupled", "Desenganchado el {0}"), Trailer->GetKindName()));
	}
	UE_LOG(LogArgenTruck, Log, TEXT("Desenganchado %s"), *GetNameSafe(Trailer));
	return true;
}

void ATruckVehicle::ShowDriverMessage(const FText& Message) const
{
	if (AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(GetController()))
	{
		PC->ShowMessage(Message);
	}
}

void ATruckVehicle::UpdateExteriorCamera(float DeltaSeconds)
{
	// Posición original del brazo (la del BP), tomada una sola vez.
	if (!bArmBaseCaptured)
	{
		BaseArmRelativeLocation = ExteriorSpringArm->GetRelativeLocation();
		BaseArmLength = ExteriorSpringArm->TargetArmLength;
		bArmBaseCaptured = true;
	}

	static const FTruckCameraSpec DefaultCamera;
	const FTruckCameraSpec& Cam = Spec ? Spec->Camera : DefaultCamera;
	const ATrailerVehicle* Trailer = CoupledTrailer.Get();

	// Transición suave entre "camión solo" (0) y "conjunto" (1).
	CameraCouplingAlpha = FMath::FInterpConstantTo(CameraCouplingAlpha, Trailer ? 1.f : 0.f, DeltaSeconds, Cam.TransitionSpeed);
	const float Blend = FMath::SmoothStep(0.f, 1.f, CameraCouplingAlpha);

	// Centro de giro: entre el camión y el centro del semi, un poco más alto.
	// Ejemplo: con 0,5, la cámara gira alrededor de un punto a mitad de camino del conjunto.
	const FVector BasePivot = GetMesh()->GetComponentTransform().TransformPosition(BaseArmRelativeLocation);
	if (Trailer)
	{
		LastTrailerCenter = Trailer->GetMesh()->Bounds.Origin;
	}
	FVector CoupledPivot = FMath::Lerp(BasePivot, LastTrailerCenter, Cam.CoupledPivotBlend);
	CoupledPivot.Z = BasePivot.Z + Cam.CoupledPivotHeightExtra;
	ExteriorSpringArm->SetWorldLocation(Blend > 0.f ? FMath::Lerp(BasePivot, CoupledPivot, Blend) : BasePivot);
	ExteriorSpringArm->TargetArmLength = BaseArmLength + Cam.CoupledArmExtra * Blend;

	// Con semi, el brazo no se acorta por chocar contra el propio semi (que queda "en el medio").
	ExteriorSpringArm->bDoCollisionTest = Blend < 0.01f;
}

void ATruckVehicle::UpdateLights()
{
	// Freno (con el pedal, aunque las luces estén apagadas) y marcha atrás (con la R puesta).
	UChaosVehicleMovementComponent* Movement = GetVehicleMovementComponent();
	Lights->SetBraking(BrakeInputValue > 0.05f || (!IsPlayerControlled() && Movement && Movement->GetBrakeInput() > 0.05f));
	Lights->SetReversing(Movement && Movement->GetCurrentGear() < 0);
	Lights->NotifySteeringAngle(SteeringWheelAngle);

	// El semi enganchado recibe la corriente y repite las luces del camión (en sincronía).
	if (ATrailerVehicle* Trailer = CoupledTrailer.Get())
	{
		if (UVehicleLightsComponent* TrailerLights = Trailer->GetLights())
		{
			TrailerLights->SetPowered(true);
			TrailerLights->CopyStateFrom(*Lights);
		}
	}
}

void ATruckVehicle::ResetUpright()
{
	// Hacia dónde apuntaba, en planta (aunque esté volcado). Ejemplo: de costado con la trompa
	// al norte -> rumbo norte. Si quedó con la trompa para arriba, se usa su costado.
	FVector Forward = GetActorForwardVector();
	Forward.Z = 0.0;
	if (Forward.SizeSquared() < 0.01)
	{
		Forward = FVector::CrossProduct(GetActorRightVector(), FVector::UpVector);
		Forward.Z = 0.0;
	}
	const FRotator Upright(0.0, Forward.Rotation().Yaw, 0.0);

	// Piso debajo (sin contar el camión ni el semi): se apoya 60 cm arriba y cae solo. Si no hay
	// piso debajo (quedó bajo tierra o cayendo al vacío), se busca desde arriba (D-044).
	ATrailerVehicle* Trailer = CoupledTrailer.Get();
	FVector Location = GetActorLocation();
	double GroundZ = 0.0;
	if (WorldGround::FindGround(GetWorld(), Location, {this, Trailer}, GroundZ))
	{
		Location.Z = GroundZ + 60.0;
	}

	auto Freeze = [](AActor* Actor)
	{
		if (UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Actor->GetRootComponent()))
		{
			Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Body->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		}
	};
	// Solo se teletransporta y se frena: NO ResetVehicle() de Chaos, que rehace la física del
	// vehículo (duplica la suspensión y deja las ruedas frenadas, D-024).
	SetActorLocationAndRotation(Location, Upright, false, nullptr, ETeleportType::TeleportPhysics);
	Freeze(this);
	CabSuspension = FCabSuspension();   // la cabina, quieta (sin el bamboleo del vuelco)

	// El semi (o el acoplado, con su tren delantero), derecho detrás: su punto de enganche justo
	// en la quinta rueda (o el perno).
	if (Trailer)
	{
		PlaceTrailerBehind(Trailer);
	}
	UE_LOG(LogArgenTruck, Log, TEXT("Camión reacomodado en %s (rumbo %.0f°)%s"), *Location.ToCompactString(), Upright.Yaw,
		Trailer ? TEXT(" con lo enganchado") : TEXT(""));
}

void ATruckVehicle::PlaceTrailerBehind(ATrailerVehicle* Trailer) const
{
	if (!Trailer)
	{
		return;
	}
	const FVector Hitch = FifthWheel ? FifthWheel->GetComponentLocation() : GetActorLocation();
	Trailer->PlaceCouplingPointAt(Hitch, GetActorRotation().Yaw);
}
