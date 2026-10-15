// ArgenTruckCharacter.cpp
// Implementación del camionero a pie en primera persona: crea la cámara de los ojos,
// configura el movimiento y conecta el input (caminar y mirar).

#include "Characters/ArgenTruckCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "EnhancedInputComponent.h"
#include "InputActionValue.h"
#include "Interaction/InteractionComponent.h"
#include "Gameplay/Needs/DriverNeedsComponent.h"
#include "ArgenTruck.h"

AArgenTruckCharacter::AArgenTruckCharacter()
{
	// Cápsula d ecolisión: 42 cm de radio / 80 cm de media altura (=> 1,92m en total)
	GetCapsuleComponent()->InitCapsuleSize(42.f, 80.0f);

	// El giro horizontal del mouse gira todo el cuerpo; inclinación solo la cámara.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = true;
	bUseControllerRotationRoll = false;

	// En primera persona el cuerpo NO se orienta hacia donde camina:
	GetCharacterMovement()->bOrientRotationToMovement = true;

	// Valores de movimiento por defecto. Se ajustan en BP_DriverCharacter sin recompilar.
	GetCharacterMovement()->MaxWalkSpeed = 500.f;
	GetCharacterMovement()->MinAnalogWalkSpeed = 20.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 2000.f;
	GetCharacterMovement()->BrakingDecelerationFalling = 1500.0f;

	// Cámara de los ojos, pegada a la cápsula
	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	FirstPersonCamera->SetRelativeLocation(FVector(10.f, 0.f, 70.f));
	FirstPersonCamera->bUsePawnControlRotation = true;


	// El jugador no ve su propio cuerpo; los demás jugadores/cámaras si.
	GetMesh()->SetOwnerNoSee(true);

	// Detector de objetos usables (rayo desde los ojos; alcance ajustable en el BP).
	InteractionComponent = CreateDefaultSubobject<UInteractionComponent>(TEXT("InteractionComponent"));

	// Necesidades del chofer (cansancio, hambre, sed). Los números van en DA_DriverNeeds.
	Needs = CreateDefaultSubobject<UDriverNeedsComponent>(TEXT("Needs"));

	// Nota: la malla y el Animation Blueprint se asignan en BP_DriverCharacter
	// para no escribir rutas de contenido en C++.
}

void AArgenTruckCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		// Caminar
		EnhancedInputComponent->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AArgenTruckCharacter::Move);
		EnhancedInputComponent->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &AArgenTruckCharacter::Look);

		// Mirar
		EnhancedInputComponent->BindAction(LookAction, ETriggerEvent::Triggered, this, &AArgenTruckCharacter::Look);

		// Interactuar (F): Started = una sola vez por pulsación.
		EnhancedInputComponent->BindAction(InteractAction, ETriggerEvent::Started, this, &AArgenTruckCharacter::Interact);
	}
	else
	{
		UE_LOG(LogArgenTruck, Error, TEXT("'%s': no se encontró un Enhanced Input Component. El personaje necesita Enhanced Input."), *GetNameSafe(this));
	}
}

void AArgenTruckCharacter::Move(const FInputActionValue& Value)
{
	// Ejemplo: W = (0,1), D = (1,0), W+D = (0.7, 0.7)
	const FVector2D MovementVector = Value.Get<FVector2D>();
	DoMove(MovementVector.X, MovementVector.Y);
}

void AArgenTruckCharacter::Look(const FInputActionValue& Value)
{
	// Ejemplo: mover el mouse a la derecha da X > 0.
	const FVector2D LookAxisVector = Value.Get<FVector2D>();
	DoLook(LookAxisVector.X, LookAxisVector.Y);
}

void AArgenTruckCharacter::DoMove(float Right, float Forward)
{
	if (GetController() != nullptr)
	{
		// Solo importa el giro horizontal: mirar al piso no hace caminar más lento.
		const FRotator YawRotation(0, GetController()->GetControlRotation().Yaw, 0);

		const FVector ForwardDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);
		const FVector RightDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

		AddMovementInput(ForwardDirection, Forward);
		AddMovementInput(RightDirection, Right);
	}
}

void AArgenTruckCharacter::DoLook(float Yaw, float Pitch)
{
	if (GetController() != nullptr)
	{
		AddControllerYawInput(Yaw);
		AddControllerPitchInput(Pitch);
	}
}

void AArgenTruckCharacter::Interact()
{
	InteractionComponent->TryInteract();
}
