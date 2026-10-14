// TruckVehicle.cpp
// Componentes del camión (puerta, asiento, bajada, cámaras), interacción con la puerta y
// controles mientras se está sentado: mirar, C para la cámara y F para bajar.
// Las medidas no están acá: se ajustan en el Blueprint hijo (BP_TruckProto).

#include "Vehicles/TruckVehicle.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Core/ArgenTruckPlayerController.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"

ATruckVehicle::ATruckVehicle()
{
	// Un camión estacionado no necesita ejecutar lógica en cada frame.
	PrimaryActorTick.bCanEverTick = false;

	// El mouse mueve la cámara, NO el camión. Ejemplo: mirar a la izquierda en cabina no
	// hace girar el vehículo (APawn por defecto sí giraría con el controlador).
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	// Un APawn colocado en el mapa recibe por defecto un controlador de IA al empezar.
	// El camión solo lo maneja el jugador: sin IA automática.
	AutoPossessAI = EAutoPossessAI::Disabled;

	EnterText = NSLOCTEXT("TruckVehicle", "EnterText", "Subir al camión");

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	// Puerta: solo responde a trazas de Visibility (el rayo de interacción).
	// No bloquea el paso: ejemplo, el jugador puede pararse "dentro" de la zona sin chocar.
	DoorInteraction = CreateDefaultSubobject<UBoxComponent>(TEXT("DoorInteraction"));
	DoorInteraction->SetupAttachment(Root);
	DoorInteraction->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	DoorInteraction->SetCollisionResponseToAllChannels(ECR_Ignore);
	DoorInteraction->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	DoorInteraction->SetGenerateOverlapEvents(false);

	DriverSeat = CreateDefaultSubobject<USceneComponent>(TEXT("DriverSeat"));
	DriverSeat->SetupAttachment(Root);

	ExitPoint = CreateDefaultSubobject<USceneComponent>(TEXT("ExitPoint"));
	ExitPoint->SetupAttachment(Root);

	// Cámara de cabina: activa por defecto, así al subir se ve desde el asiento.
	// Sigue la rotación del controlador para poder mirar alrededor con el mouse.
	CabinCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("CabinCamera"));
	CabinCamera->SetupAttachment(DriverSeat);
	CabinCamera->bUsePawnControlRotation = true;
	CabinCamera->SetAutoActivate(true);

	// Cámara exterior en un brazo que gira con el mouse alrededor del camión.
	// El brazo se acorta solo si algo se interpone (p. ej. una pared detrás).
	ExteriorSpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ExteriorSpringArm"));
	ExteriorSpringArm->SetupAttachment(Root);
	ExteriorSpringArm->bUsePawnControlRotation = true;

	ExteriorCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ExteriorCamera"));
	ExteriorCamera->SetupAttachment(ExteriorSpringArm, USpringArmComponent::SocketName);
	ExteriorCamera->bUsePawnControlRotation = false;
	ExteriorCamera->SetAutoActivate(false);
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
	// de IA (ver AutoPossessAI en el constructor) y eso no cuenta como ocupado.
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

void ATruckVehicle::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		Input->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Look);
		Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &ATruckVehicle::Look);
		Input->BindAction(ToggleCameraAction, ETriggerEvent::Started, this, &ATruckVehicle::ToggleCamera);
		Input->BindAction(ExitAction, ETriggerEvent::Started, this, &ATruckVehicle::RequestExit);
	}
}

void ATruckVehicle::Look(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void ATruckVehicle::RequestExit()
{
	if (AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(GetController()))
	{
		PC->ExitVehicle();
	}
}
