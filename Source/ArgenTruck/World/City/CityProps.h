// CityProps.h
// Lo que va ARRIBA de las manzanas de una celda (D-065): casas, edificios, muros, faroles y árboles, como instancias
// (una malla repetida por modelo: liviano aunque sean miles). Lo arma en el editor UGeoImportLibrary::SpawnCityProps
// desde city.json; las instancias quedan guardadas en el mapa.
// Cada casa lleva 7 números propios (Per Instance Custom Data) que lee M_CityBuilding: color de la pared (R, G, B),
// cuánto se repinta (0 = sus colores), lo clara que era la pared, luz en las ventanas (0/1) y a qué hora la apaga. Cada farol lleva 1: su retraso (minutos).
// Jugando, se anota en UStreetLightSubsystem para que sus faroles tengan luz de noche.
// Ejemplo: celda (−1, 0) -> CityProps_-1_0 con 36 casas, 24 faroles y 40 árboles.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CityProps.generated.h"

class UCityLightsSpec;

UCLASS()
class ARGENTRUCK_API ACityProps : public AActor
{
	GENERATED_BODY()

public:
	ACityProps();

	/** Dónde está la lámpara de cada farol (cm, mundo) y su retraso en minutos (como la fotocélula). */
	UPROPERTY(VisibleAnywhere, Category="Faroles")
	TArray<FVector> LampHeads;

	UPROPERTY(VisibleAnywhere, Category="Faroles")
	TArray<float> LampDelays;

	/** Horario y luz de los faroles (DA_CityLights). */
	UPROPERTY(EditAnywhere, Category="Faroles")
	TObjectPtr<UCityLightsSpec> LightsSpec;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
};
