// MenuCameraRig.h
// CÁMARA DEL MENÚ (D-064): da vueltas despacio alrededor del camión del jugador (como el garaje de ETS2),
// también con el juego en pausa. La crea UFrontEndComponent al abrir el menú y la usa de vista.
// Ejemplo: Setup(camión, 14 m, 3,2 m, 90 s) -> una vuelta completa cada minuto y medio, a 14 m.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MenuCameraRig.generated.h"

class UCameraComponent;

UCLASS(NotPlaceable)
class ARGENTRUCK_API AMenuCameraRig : public AActor
{
	GENERATED_BODY()

public:
	AMenuCameraRig();

	virtual void Tick(float DeltaSeconds) override;

	/** A quién mira y cómo gira. Si Target es nulo, se queda donde está. */
	void Setup(AActor* InTarget, float DistanceM, float HeightM, float OrbitSeconds);

private:
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UCameraComponent> Camera;

	TWeakObjectPtr<AActor> Target;
	float Distance = 1400.f;
	float Height = 320.f;
	float DegreesPerSecond = 4.f;
	float Angle = 200.f;   // de 3/4 de adelante, como una foto de catálogo

	/** Pone la cámara en su lugar del círculo, mirando al centro del camión. */
	void Place();
};
