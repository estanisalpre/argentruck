// GarageTypes.h
// DATOS DE LOS GALPONES (D-071), fuera del código (regla 6):
//   UGarageLayout (DA_GarageLayout): cómo es UN galpón con su lugar, en coordenadas del galpón (cm; +Y = el frente, hacia
//     la calle): el galpón, los pisos (pasto, playón), el alambrado, las cubiertas, tambores, el camión destrozado, las
//     matas; las manchas de aceite; el cartel de venta; y dónde se estaciona todo al empezar una partida (camión en el
//     playón, acoplado adentro, chofer parado). Lo arma setup_garages.py con las mallas del galpón de setup_galpon.py.
//   UGarageCatalog (DA_Garages): TODOS los galpones del mapa (uno por pueblo), con su lugar en el mundo, el pueblo, la
//     provincia, el precio y cuántos camiones suma. Lo llena la etapa "garages" de setup_region.py desde garages.json
//     (build_garages.py). Lo usan "Nueva partida" (la lista de ciudades) y el menú "Garages".
// Ejemplo: Garage_Junin -> Junín, Buenos Aires, $60.000.000, 3 camiones, en (-8.693.425, -26.767.672) cm, girado 135°.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GarageTypes.generated.h"

class UMaterialInterface;
class UStaticMesh;

/** Una malla del lugar repetida en varios lugares (se dibuja como instancias: liviano). */
USTRUCT(BlueprintType)
struct FGaragePart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TObjectPtr<UStaticMesh> Mesh;

	/** Materiales en lugar de los de la malla, por ranura (vacío o nulo = el de la malla). Ejemplo: el piso del playón es
	 *  un cubo con MI_Galpon_Yard; el acoplado abandonado, rojo gastado solo en su ranura de pintura. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TArray<TObjectPtr<UMaterialInterface>> Materials;

	/** Dónde va cada copia, relativo al galpón (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TArray<FTransform> Transforms;

	/** ¿Choca? (las matas de pasto, no) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	bool bCollision = true;

	/** Desde qué distancia deja de dibujarse (m; 0 = siempre). Ejemplo: tambores, 400 m. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	float CullDistanceM = 0.f;
};

/** Una mancha de aceite en el piso. */
USTRUCT(BlueprintType)
struct FGarageDecal
{
	GENERATED_BODY()

	/** Centro (cm, relativo al galpón), giro y tamaño (m). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FVector Location = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	float Yaw = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	float SizeM = 2.f;
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UGarageLayout : public UDataAsset
{
	GENERATED_BODY()

public:
	/** El galpón, los pisos, el alambrado y lo que hay tirado en el playón. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TArray<FGaragePart> Parts;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TObjectPtr<UMaterialInterface> OilDecal;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	TArray<FGarageDecal> Decals;

	/** Entrada de tierra del portón a la calle: malla (un cubo), material, mitad del ancho y dónde está el portón (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Entrada")
	TObjectPtr<UStaticMesh> DrivewayMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Entrada")
	TObjectPtr<UMaterialInterface> DrivewayMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Entrada")
	float GateHalfWidth = 700.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Entrada")
	float GateY = 4500.f;

	/** Cartel de venta: dos postes y la chapa (cubos), sus materiales y dónde va (afuera del alambrado, al lado del portón). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	TObjectPtr<UStaticMesh> SignMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	TObjectPtr<UMaterialInterface> SignBoardMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	TObjectPtr<UMaterialInterface> SignPostMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	FTransform SignTransform;

	/** Chapa del cartel: ancho, espesor y alto (m), y a qué altura está su centro (m). Los postes van debajo de los bordes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	FVector SignBoardSizeM = FVector(3.0, 0.08, 1.5);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	float SignBoardHeightM = 2.1f;

	/** Color de las letras ("SE VENDE" y el precio). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cartel")
	FColor SignTextColor = FColor(170, 20, 20);

	/**
	 * Al empezar una partida en este galpón: el camión en el playón, el acoplado adentro del galpón (desenganchado) y el
	 * chofer parado cerca del camión. Relativos al galpón (cm, giro).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Partida nueva")
	FTransform TruckSpot;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Partida nueva")
	FTransform TrailerSpot;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Partida nueva")
	FTransform PlayerSpot;
};

/** Un galpón del mapa. */
USTRUCT(BlueprintType)
struct FGarageSite
{
	GENERATED_BODY()

	/** Ejemplo: "Garage_Junin". Es el nombre del actor AGarage en el mapa y lo que se guarda en la partida. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FName Id;

	/** Pueblo y provincia. Ejemplo: "Junín", "Buenos Aires". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FString Town;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FString Province;

	/** Región que lo armó (setup_region.py). Ejemplo: "RN188". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FString Region;

	/** Mapa donde está (número de "ArgenTruck.Mapa"; 1 = L_BuenosAires). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	int32 MapIndex = 1;

	/** Precio en pesos y cuántos camiones más se pueden tener con él. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	int64 Price = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	int32 Slots = 3;

	/** Dónde está el galpón en el mundo (cm, giro). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpón")
	FTransform Transform;
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UGarageCatalog : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpones")
	TArray<FGarageSite> Sites;

	/** Cómo es cada galpón (para ubicar el camión, el acoplado y el chofer al empezar). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Galpones")
	TObjectPtr<UGarageLayout> Layout;

	/** El galpón con ese Id, o nulo. */
	const FGarageSite* Find(FName Id) const { return Sites.FindByPredicate([Id](const FGarageSite& S) { return S.Id == Id; }); }
};
