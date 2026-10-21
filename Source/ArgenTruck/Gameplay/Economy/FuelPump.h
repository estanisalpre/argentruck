// FuelPump.h
// Surtidor de una estación de servicio, con su playero (como en Argentina: no es autoservicio).
// El jugador estaciona el camión al lado, apaga el motor, se baja y le habla al playero (F):
// le llena el tanque de a poco y le va cobrando de la billetera.
// Ejemplo: tanque 120/400 L, $1.500 el litro -> "Playero: ¿Lleno? Dale" -> 280 L en ~2 min
// -> "Listo, 280 L. Son $420.000".
// Se corta si el camión se mueve o se arranca, o si no alcanza la plata.
// Forma (isla, surtidor y playero provisorios) en el Blueprint hijo (BP_FuelPump).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/Interactable.h"
#include "FuelPump.generated.h"

class AArgenTruckPlayerController;
class ATruckVehicle;
class UStaticMeshComponent;

UCLASS(abstract)
class AFuelPump : public AActor, public IInteractable
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> Root;

	/** Isla de cemento donde está el surtidor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Island;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Dispenser;

	/** El playero (cuerpo y cabeza provisorios). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> AttendantBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> AttendantHead;

protected:
	/** Precio del litro de gasoil, pesos. VALOR DE PRUEBA, no un precio real. */
	UPROPERTY(EditAnywhere, Category="Fuel", meta=(ClampMin="1"))
	int64 PricePerLiter = 1500;

	/** Litros por segundo que carga (un pico de camión real: ~1,3 L/s). */
	UPROPERTY(EditAnywhere, Category="Fuel", meta=(ClampMin="0.1"))
	float FillRateLitersPerSecond = 2.5f;

	/** El camión tiene que estar a esta distancia del surtidor (cm, en planta). */
	UPROPERTY(EditAnywhere, Category="Fuel", meta=(ClampMin="0"))
	float MaxTruckDistance = 1200.f;

	/** Texto al mirarlo. Ejemplo: "[F] Hablar con el playero". */
	UPROPERTY(EditAnywhere, Category="Fuel")
	FText InteractText;

public:
	AFuelPump();

	/** Precio del litro (lo muestra el cartel de la estación, AGasStation). */
	int64 GetPricePerLiter() const { return PricePerLiter; }

	virtual void Tick(float DeltaSeconds) override;

	/**
	 * Empieza a llenar el tanque de ese camión. Devuelve false (y el motivo) si no se puede:
	 * lejos, motor en marcha, tanque lleno o sin plata. Lo usa el playero y las pruebas.
	 */
	UFUNCTION(BlueprintCallable, Category="Fuel")
	bool StartFilling(ATruckVehicle* Truck, FText& OutReason);

	/** ¿Está cargando ahora? Para el HUD. */
	bool IsFilling() const { return FillingTruck.IsValid(); }

	/** Lo cargado en esta carga: litros y pesos. */
	float GetFilledLiters() const { return FilledLiters; }
	int64 GetCharged() const { return Charged; }
	ATruckVehicle* GetFillingTruck() const { return FillingTruck.Get(); }

	// --- IInteractable ---
	virtual bool CanInteract_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) const override;
	virtual FText GetInteractionText_Implementation(UPrimitiveComponent* HitComponent) const override;
	virtual void Interact_Implementation(APawn* InstigatorPawn, UPrimitiveComponent* HitComponent) override;

private:
	TWeakObjectPtr<ATruckVehicle> FillingTruck;
	TWeakObjectPtr<AArgenTruckPlayerController> Customer;
	float FilledLiters = 0.f;
	int64 Charged = 0;

	/** Termina la carga y avisa cuánto fue. Ejemplo: "Playero: Listo, 280 L. Son $420.000". */
	void FinishFilling(const FText& Reason);

	/** Camión más cercano dentro de MaxTruckDistance (o nulo). */
	ATruckVehicle* FindNearbyTruck() const;
};
