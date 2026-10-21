// GasStation.h
// Estación de servicio completa de una marca (D-056/D-058): la malla armada en Blender (playón,
// techo, minimercado con interior, cajones, tótem) y, en sus SOCKETS, los surtidores y la caja que
// ya cobran gasoil y venden (BP_FuelPump_<Marca>, BP_ShopCounter_<Marca>). Se coloca como un solo
// actor y se ve armada en el editor (los surtidores y la caja son "child actors").
// Ejemplo: BP_GasStation_CPF_V1 al borde de la ruta -> 6 islas con surtidor y playero, la caja en
// el minimercado y el precio del gasoil en el tótem.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GasStation.generated.h"

class AFuelPump;
class AShopCounter;
class UMaterialInterface;
class UStaticMeshComponent;

UCLASS(abstract)
class AGasStation : public AActor
{
	GENERATED_BODY()

	/** Toda la estación (opaca) con su colisión y sus sockets (Pump_NN, ShopCounter, ...). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Structure;

	/** Vidrios (transparentes: malla aparte, sin Nanite). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Glass;

protected:
	/** Surtidor de la marca (isla + surtidor + playero). Va en cada socket que empieza con PumpSocketPrefix. */
	UPROPERTY(EditDefaultsOnly, Category="Station")
	TSubclassOf<AFuelPump> PumpClass;

	/** Caja del minimercado (mostrador + vendedor). Va en el socket CounterSocket. */
	UPROPERTY(EditDefaultsOnly, Category="Station")
	TSubclassOf<AShopCounter> CounterClass;

	UPROPERTY(EditDefaultsOnly, Category="Station|Sockets")
	FString PumpSocketPrefix = TEXT("Pump_");

	UPROPERTY(EditDefaultsOnly, Category="Station|Sockets")
	FName CounterSocket = TEXT("ShopCounter");

	/** Dónde queda el vendedor: con este punto se orienta la caja (el vendedor del lado de la pared). */
	UPROPERTY(EditDefaultsOnly, Category="Station|Sockets")
	FName VendorSocket = TEXT("ShopVendor");

	/** Números del cartel de precios: sockets "PriceDigits_<fila>_<cara>". */
	UPROPERTY(EditDefaultsOnly, Category="Station|Sockets")
	FString PriceSocketPrefix = TEXT("PriceDigits_");

	/**
	 * Qué fila del cartel es el gasoil que vende el juego (las otras muestran rayas).
	 * Ejemplo: filas SÚPER, PREMIUM, DIÉSEL, DIÉSEL PREMIUM -> 2.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Station|Precios")
	int32 DieselRow = 2;

	/** Alto de los números del cartel, cm, y su color (el de los LED de la marca). */
	UPROPERTY(EditDefaultsOnly, Category="Station|Precios", meta=(ClampMin="1"))
	float PriceTextSize = 28.f;

	UPROPERTY(EditDefaultsOnly, Category="Station|Precios")
	FColor PriceColor = FColor(255, 180, 40);

	/**
	 * Manchas de aceite y frenadas (D-060), sorteadas por estación (siempre las mismas en el mismo
	 * lugar): pocas, para dar realismo sin cargar. Ejemplo: una o dos manchas junto a cada isla, una
	 * en ~1 de cada 3 cajones, y una o dos frenadas en la entrada.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Station|Manchas")
	TObjectPtr<UMaterialInterface> OilDecal;

	UPROPERTY(EditDefaultsOnly, Category="Station|Manchas")
	TObjectPtr<UMaterialInterface> SkidDecal;

	/** Probabilidad de una mancha en cada cajón (autos y camiones). */
	UPROPERTY(EditDefaultsOnly, Category="Station|Manchas", meta=(ClampMin="0", ClampMax="1"))
	float StallOilChance = 0.35f;

public:
	AGasStation();

	/** Arma surtidores, caja y precios en los sockets (en el editor y al jugar). */
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	/** Un "child actor" (actor real, interactuable) en Transform (relativo a la estación). */
	void AddChildActor(TSubclassOf<AActor> Class, const FTransform& RelativeTransform, FName Name);

	/** Una mancha o frenada proyectada hacia abajo en (X, Y) relativo a la estación. */
	void AddDecal(UMaterialInterface* Material, const FVector& Location, float Yaw, const FVector2D& SizeCm, FName Name);

	/** Precio del litro que muestra el cartel: el del surtidor de la marca. */
	FText PriceText() const;
};
