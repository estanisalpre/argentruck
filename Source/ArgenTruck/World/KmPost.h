// KmPost.h
// MOJÓN (poste kilométrico) al costado de la ruta, como los de Vialidad Nacional: placa blanca
// con una banda negra arriba que dice la ruta ("RN 188", en blanco) y el km grande en negro
// ("201"), sobre un poste. Se lee de los dos lados. D-047.
// Ejemplo: RouteRef = "RN 8", Km = 112 -> placa "RN 8 / 112" a 1,5 m de la banquina derecha.
// Los coloca setup_region.py (uno cada 1 km exacto, de kmposts.json); la malla y los materiales
// se le pasan desde ahí (sin rutas de contenido en C++).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "KmPost.generated.h"

class UStaticMeshComponent;
class UTextRenderComponent;
class UStaticMesh;
class UMaterialInterface;

UCLASS()
class AKmPost : public AActor
{
	GENERATED_BODY()

public:
	AKmPost();

	/** Rearma la placa con los datos de abajo (también al cambiarlos en el editor). */
	virtual void OnConstruction(const FTransform& Transform) override;

	/** Rearma la placa después de cambiar los datos por código (Python no puede rehacer la construcción). */
	UFUNCTION(BlueprintCallable, Category="Mojón")
	void Rebuild() { OnConstruction(GetActorTransform()); }

	/** Ruta. Ejemplo: "RN 188". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mojón")
	FString RouteRef = TEXT("RN 8");

	/** Kilómetro. Ejemplo: 201. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Mojón")
	int32 Km = 0;

	/** Cubo de 1 m (centrado) para poste y placa; y sus materiales. */
	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	TObjectPtr<UStaticMesh> BoxMesh;

	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	TObjectPtr<UMaterialInterface> PostMaterial;

	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	TObjectPtr<UMaterialInterface> PlateMaterial;

	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	TObjectPtr<UMaterialInterface> BandMaterial;

	/** Medidas (cm): placa (ancho x alto), banda negra, poste y altura del borde de arriba. */
	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	FVector2D PlateSizeCm = FVector2D(45.0, 55.0);

	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	float BandHeightCm = 17.f;

	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	float PostWidthCm = 7.f;

	UPROPERTY(EditAnywhere, Category="Mojón|Aspecto")
	float TopHeightCm = 140.f;

private:
	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UStaticMeshComponent> Post;

	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UStaticMeshComponent> Plate;

	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UStaticMeshComponent> Band;

	/** Textos de adelante y de atrás (ruta y km). */
	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UTextRenderComponent> RouteFront;

	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UTextRenderComponent> KmFront;

	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UTextRenderComponent> RouteBack;

	UPROPERTY(VisibleAnywhere, Category="Mojón")
	TObjectPtr<UTextRenderComponent> KmBack;
};
