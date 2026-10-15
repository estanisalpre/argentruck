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

// Diagnóstico de manejo en el log (ver ATruckVehicle::LogDiagnostics). Encendido mientras
// se ajusta la física de la Fase 2; se apaga escribiendo "argentruck.TruckDiagnostics 0".
static TAutoConsoleVariable<int32> CVarTruckDiagnostics(
	TEXT("argentruck.TruckDiagnostics"), 1,
	TEXT("1 = escribe en el log, cada 1 s mientras se maneja, el estado del camión y sus ruedas."));

ATruckVehicle::ATruckVehicle(const FObjectInitializer& ObjectInitializer)
	// El movimiento usa UTruckMovementComponent: aplica el Data Asset (UTruckSpec) a Chaos.
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UTruckMovementComponent>(AWheeledVehiclePawn::VehicleMovementComponentName))
{
	// El tick solo corre con conductor (volante simulado): se activa en PossessedBy.
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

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

	ExteriorCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ExteriorCamera"));
	ExteriorCamera->SetupAttachment(ExteriorSpringArm, USpringArmComponent::SocketName);
	ExteriorCamera->bUsePawnControlRotation = false;
	ExteriorCamera->SetAutoActivate(false);
}

void ATruckVehicle::BeginPlay()
{
	Super::BeginPlay();

	// Arranca estacionado: sin esto, un camión en pendiente se iría solo.
	ApplyParkedState();

	// Los primeros segundos muestran si el camión se asienta bien sobre la suspensión.
	if (CVarTruckDiagnostics.GetValueOnGameThread() != 0)
	{
		UnattendedDiagnosticsCount = 0;
		GetWorldTimerManager().SetTimer(DiagnosticsTimer, this, &ATruckVehicle::LogDiagnostics, 0.25f, true, 0.f);
	}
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
	SetActorTickEnabled(true);

	if (CVarTruckDiagnostics.GetValueOnGameThread() != 0)
	{
		GetWorldTimerManager().SetTimer(DiagnosticsTimer, this, &ATruckVehicle::LogDiagnostics, 1.f, true, 0.2f);
	}
}

void ATruckVehicle::UnPossessed()
{
	// Primero se estaciona y después se suelta el control.
	ApplyParkedState();
	SteeringInput = 0.f;
	SetActorTickEnabled(false);  // el volante queda donde estaba (como en un camión real)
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
	// Al soltar la tecla llega Completed con valor 0: el acelerador vuelve a cero.
	GetVehicleMovementComponent()->SetThrottleInput(Value.Get<float>());
}

void ATruckVehicle::Brake(const FInputActionValue& Value)
{
	GetVehicleMovementComponent()->SetBrakeInput(Value.Get<float>());
}

void ATruckVehicle::Steering(const FInputActionValue& Value)
{
	// Ejemplo: A = -1 (izquierda), D = 1 (derecha), stick a medias = 0,5. Al soltar llega 0.
	SteeringInput = Value.Get<float>();
}

void ATruckVehicle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateSteering(DeltaSeconds);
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

	if (FMath::Abs(SteeringInput) > KINDA_SMALL_NUMBER)
	{
		// Girando: más lento cuanto más rápido se va. Ejemplo: 360°/s detenido, 90°/s a 80 km/h.
		const float Alpha = FMath::Clamp(SpeedKmh / S.HighSpeedKmh, 0.f, 1.f);
		const float Rate = FMath::Lerp(S.TurnRateLowSpeed, S.TurnRateHighSpeed, Alpha);
		SteeringWheelAngle += SteeringInput * Rate * DeltaSeconds;
	}
	else
	{
		// Soltado: vuelve al centro. Ejemplo: 15°/s detenido, 240°/s desde 40 km/h.
		const float Alpha = FMath::Clamp(SpeedKmh / S.ReturnFullSpeedKmh, 0.f, 1.f);
		const float Rate = FMath::Lerp(S.ReturnRateStopped, S.ReturnRateMoving, Alpha);
		SteeringWheelAngle = FMath::FInterpConstantTo(SteeringWheelAngle, 0.f, DeltaSeconds, Rate);
	}

	SteeringWheelAngle = FMath::Clamp(SteeringWheelAngle, -S.SteeringWheelMaxAngle, S.SteeringWheelMaxAngle);

	// Las ruedas siguen al volante: volante a tope = ruedas a su ángulo máximo.
	Movement->SetSteeringInput(SteeringWheelAngle / S.SteeringWheelMaxAngle);
}

void ATruckVehicle::HandbrakeOn()
{
	GetVehicleMovementComponent()->SetHandbrakeInput(true);
}

void ATruckVehicle::HandbrakeOff()
{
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

	UE_LOG(LogArgenTruck, Log, TEXT("Camión: %.1f km/h, marcha %d, %.0f rpm, acelerador %.2f, freno %.2f, volante %.0f°, física %d, masa %.0f kg"),
		Movement->GetForwardSpeed() * 0.036f, Movement->GetCurrentGear(), Movement->GetEngineRotationSpeed(),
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
