// DeliveryBay.h
// Dársena de descarga: un lugar del acopio donde se estaciona el semi para entregarlo.
// En el piso NO hay marcas: el jugador la encuentra por el cartel de la puerta del galpón
// (p. ej. "A5") que le dijo el de seguridad. Un rectángulo invisible (Area) comprueba si el
// semi quedó entero adentro y detenido; recién ahí se ve un brillo verde difuminado en el piso
// y el HUD muestra "[J] Desenganchar".
// Ejemplo: Seguridad asigna "Puerta A5" -> el jugador estaciona de culata entre dos semis ->
// brillo verde -> J -> carga entregada.
// La forma del brillo y su material se asignan en el Blueprint hijo (BP_DeliveryBay).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DeliveryBay.generated.h"

class ATrailerVehicle;
class UBoxComponent;
class UStaticMeshComponent;

UCLASS(abstract)
class ADeliveryBay : public AActor
{
	GENERATED_BODY()

	/** Raíz en el piso, en el centro de la dársena; su eje X apunta a lo largo del semi. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	/** Rectángulo (invisible en el juego) donde tiene que quedar el semi entero. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UBoxComponent> Area;

	/** Brillo verde en el piso: solo se ve con el semi bien estacionado. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Glow;

protected:
	/** Destino al que pertenece (igual a DestinationZone del contrato). Ejemplo: "Acopio_Dock". */
	UPROPERTY(EditAnywhere, Category="Delivery")
	FName ZoneId;

	/** Nombre que dice Seguridad y que figura en la puerta. Ejemplo: "Puerta A5". */
	UPROPERTY(EditAnywhere, Category="Delivery")
	FText BayLabel;

	/** Ocupada por otro semi: Seguridad no la asigna. */
	UPROPERTY(EditAnywhere, Category="Delivery")
	bool bOccupied = false;

	/** Velocidad máxima del semi para contar como "estacionado", km/h. */
	UPROPERTY(EditAnywhere, Category="Delivery", meta=(ClampMin="0"))
	float MaxParkedSpeedKmh = 1.f;

public:
	ADeliveryBay();

	virtual void Tick(float DeltaSeconds) override;

	/**
	 * ¿El semi está entero dentro del rectángulo y detenido? Se miran las 4 esquinas de su
	 * planta (de la malla). Ejemplo: corrido 1 m de costado o torcido 10° -> false.
	 */
	UFUNCTION(BlueprintCallable, Category="Delivery")
	bool IsTrailerParked(const ATrailerVehicle* Trailer) const;

	FName GetZoneId() const { return ZoneId; }
	const FText& GetBayLabel() const { return BayLabel; }
	bool IsOccupied() const { return bOccupied; }

	/** Marca la dársena ocupada (p. ej. al dejar ahí un semi entregado). */
	void SetOccupied(bool bNewOccupied) { bOccupied = bNewOccupied; }
};
