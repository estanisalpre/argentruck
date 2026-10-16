// FieldDressing.h
// CAMPO VIVO alrededor del jugador (D-050): cultivos en hileras, yuyos en la zona de camino y
// grupos de plantas sueltos, generados MIENTRAS SE JUEGA en baldosas alrededor de la cámara
// (como el pasto de un Landscape). Lo lejano se borra y lo nuevo se arma de a poco, siempre
// igual (sorteo fijo por baldosa): pasar dos veces por el mismo lugar muestra las mismas plantas.
// Así no hay que guardar millones de plantas para 1.400 km de rutas.
// Ejemplo: vas por la RN 188 a 90 km/h -> cada ~2 s entra una baldosa de 50 m adelante (unos
// 600 tramos de maíz) y se borra una de atrás.
// Qué hay en cada lugar lo dice el mapa de zonas (UFieldZoneMap) y el cultivo de cada lote,
// FieldLots.h (la misma cuenta que el material del suelo). Datos en UFieldDressingSpec.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FieldDressing.generated.h"

class UFieldDressingSpec;
class UFieldZoneMap;
class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;
struct FFieldPlant;

UCLASS()
class ARGENTRUCK_API AFieldDressing : public AActor
{
	GENERATED_BODY()

public:
	AFieldDressing();

	virtual void Tick(float DeltaSeconds) override;

	/** Qué se siembra y cuánto (DA_FieldDressing). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Campo")
	TObjectPtr<UFieldDressingSpec> Spec;

	/** Zonas del suelo de esta región (Regions/<id>/DA_FieldZones). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Campo")
	TObjectPtr<UFieldZoneMap> Zones;

	/** Plantas que hay ahora (para pruebas). */
	UFUNCTION(BlueprintPure, Category="Campo")
	int32 GetInstanceCount() const;

	/** Resumen para pruebas. Ejemplo: "cultivos 52000 en 61 baldosas, yuyos 3100 en 30, grupos 140 en 80". */
	UFUNCTION(BlueprintPure, Category="Campo")
	FString GetLayerStats() const;

	/** Baldosas que faltan armar (0 = ya está todo alrededor de la cámara). */
	UFUNCTION(BlueprintPure, Category="Campo")
	int32 GetPendingTiles() const { return Pending.Num(); }

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** Capas: cada una con su tamaño de baldosa y su radio. */
	enum class ELayer : uint8 { Crops, Weeds, Clusters, Count };

	struct FTile
	{
		TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Components;
	};

	double TileCm(ELayer Layer) const;
	double RadiusCm(ELayer Layer) const;

	/** Arma una baldosa: calcula las plantas y crea un componente por malla. */
	void BuildTile(ELayer Layer, const FIntPoint& Tile);
	void BuildCrops(const FIntPoint& Tile, TMap<UStaticMesh*, TArray<FTransform>>& Out) const;
	void BuildWeeds(const FIntPoint& Tile, TMap<UStaticMesh*, TArray<FTransform>>& Out) const;
	void BuildClusters(const FIntPoint& Tile, TMap<UStaticMesh*, TArray<FTransform>>& Out) const;

	/** Alto del suelo (cm) bajo un punto: rayo hacia abajo contra lo estático. false = no hay suelo. */
	bool GroundZ(double X, double Y, double& OutZ) const;

	/** Grilla de altos cada 10 m de una baldosa (rayos), para no tirar un rayo por planta. */
	struct FHeightGrid
	{
		FVector2D Origin;
		double Step = 1000.0;
		int32 N = 0;
		TArray<double> Z;   // NaN = sin suelo
		bool Sample(double X, double Y, double& OutZ) const;
	};
	FHeightGrid MakeHeightGrid(const FVector2D& Min, double Size) const;

	/** Tipo de lote sorteado (índice en Spec->Kinds) o INDEX_NONE. */
	int32 KindOfLot(uint32 Hash) const;

	const FFieldPlant* PickPlant(const TArray<FFieldPlant>& Plants, float Roll) const;

	TMap<FIntVector, FTile> Tiles;      // (capa, x, y) -> componentes
	TArray<FIntVector> Pending;         // baldosas por armar, la más cercana primero
	TArray<float> KindCumulative;       // pesos acumulados de Spec->Kinds (0..1)
	FVector LastView = FVector(1e12);
};
