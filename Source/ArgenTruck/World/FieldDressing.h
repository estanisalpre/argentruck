// FieldDressing.h
// CAMPO VIVO alrededor del jugador (D-050, D-060): cultivos en hileras, yuyos en la zona de camino
// y grupos de plantas sueltos, generados MIENTRAS SE JUEGA en baldosas alrededor de la cámara
// (como el pasto de un Landscape). Lo lejano se borra y lo nuevo se arma de a poco, siempre
// igual (sorteo fijo por baldosa): pasar dos veces por el mismo lugar muestra las mismas plantas.
// Así no hay que guardar millones de plantas para 1.400 km de rutas.
// Ejemplo: vas por la RN 188 a 90 km/h -> cada ~4 s entra una baldosa de 100 m adelante y se borra
// una de atrás. En la BANQUINA de las rutas (3 m a cada lado del asfalto) pone pasto corto parejo y grupos de pasto
// alto (D-067).
// Qué hay en cada lugar lo dicen los mapas de zonas (UFieldZoneMap, uno por región: UN solo
// generador para toda la provincia) y el cultivo de cada lote, FieldLots.h (la misma cuenta que el
// material del suelo). Datos en UFieldDressingSpec, con niveles de calidad gráfica.
// Rendimiento (D-060): las posiciones se calculan en OTROS HILOS del procesador (en el principal
// quedan los rayos al suelo y crear los componentes); solo las baldosas cercanas proyectan sombra.
// Donde el suelo es una CONSTRUCCIÓN (un actor con la etiqueta "NoPlants", p. ej. una estación de
// servicio) no se planta nada.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Tasks/Task.h"
#include "FieldDressing.generated.h"

class UFieldDressingSpec;
class UFieldZoneMap;
class UInstancedStaticMeshComponent;
class UStaticMesh;
struct FFieldPlant;
enum class EFieldZone : uint8;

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

	/** Zonas del suelo (una región). Se mantiene por compatibilidad: ver ZoneMaps. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Campo")
	TObjectPtr<UFieldZoneMap> Zones;

	/**
	 * Zonas del suelo de TODAS las regiones (un solo generador para la provincia, D-060). En cada
	 * punto manda la primera que no dice "afuera". Ejemplo: [RN188, RN7, RN8...].
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Campo")
	TArray<TObjectPtr<UFieldZoneMap>> ZoneMaps;

	/** Plantas que hay ahora (para pruebas). */
	UFUNCTION(BlueprintPure, Category="Campo")
	int32 GetInstanceCount() const;

	/** Resumen para pruebas. Ejemplo: "cultivos 52000 en 61 baldosas, yuyos 3100 en 30, grupos 140 en 80". */
	UFUNCTION(BlueprintPure, Category="Campo")
	FString GetLayerStats() const;

	/** Baldosas que faltan armar (0 = ya está todo alrededor de la cámara). */
	UFUNCTION(BlueprintPure, Category="Campo")
	int32 GetPendingTiles() const { return Pending.Num() + Jobs.Num(); }

	/** Nivel de calidad en uso (0 Bajo .. 3 Épico; -1 = sin niveles en el Spec). */
	UFUNCTION(BlueprintPure, Category="Campo")
	int32 GetQualityLevel() const { return QualityLevel; }

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** Capas: cada una con su tamaño de baldosa y su radio. */
	enum class ELayer : uint8 { Crops, Weeds, Clusters, Count };

	struct FTile
	{
		TArray<TObjectPtr<UInstancedStaticMeshComponent>> Components;
	};

	/** Plantas calculadas para una baldosa: una lista de posiciones por malla. */
	using FPlantSet = TMap<UStaticMesh*, TArray<FTransform>>;

	/** Grilla de altos cada 10 m de una baldosa (rayos), para no tirar un rayo por planta. */
	struct FHeightGrid
	{
		FVector2D Origin;
		double Step = 1000.0;
		int32 N = 0;
		TArray<double> Z;   // NaN = sin suelo (o una construcción: no se planta)
		bool Sample(double X, double Y, double& OutZ) const;
	};

	/** Una baldosa calculándose en otro hilo. */
	struct FJob
	{
		FIntVector Key;
		UE::Tasks::TTask<FPlantSet> Result;
	};

	double TileCm(ELayer Layer) const;
	double RadiusCm(ELayer Layer) const;
	double ShadowRadiusCm() const;
	float WeedDensity() const;

	/** Lee la calidad gráfica; si cambió, borra todo para rearmarlo con los valores nuevos. */
	void UpdateQuality();

	/** Empieza a calcular una baldosa (cultivos y yuyos: en otro hilo; grupos: acá mismo). */
	void StartTile(ELayer Layer, const FIntPoint& Tile);

	/** Crea los componentes de una baldosa ya calculada. */
	void FinishTile(const FIntVector& Key, FPlantSet& Plants);

	/** Borra todas las baldosas (y espera las que se estaban calculando). */
	void ClearAll();

	// Cálculo de plantas: no tocan el mundo (sirven en otro hilo); usan la grilla de altos ya hecha.
	void BuildCrops(const FIntPoint& Tile, const FHeightGrid& Grid, FPlantSet& Out) const;
	void BuildWeeds(const FIntPoint& Tile, const FHeightGrid& Grid, FPlantSet& Out) const;
	/** Pasto de la banquina de las rutas en una baldosa de yuyos (D-067). */
	void BuildShoulders(const FIntPoint& Tile, const FHeightGrid& Grid, FPlantSet& Out) const;
	void BuildClusters(const FIntPoint& Tile, FPlantSet& Out) const;

	/** Zona en un punto, mirando todos los mapas de zonas. */
	EFieldZone ZoneAt(double X, double Y) const;

	/** Alto del suelo (cm) bajo un punto: rayo hacia abajo contra lo estático. false = no hay suelo
	 *  o el suelo es una construcción ("NoPlants"). */
	bool GroundZ(double X, double Y, double& OutZ) const;

	FHeightGrid MakeHeightGrid(const FVector2D& Min, double Size) const;

	/** Tipo de lote sorteado (índice en Spec->Kinds) o INDEX_NONE. */
	int32 KindOfLot(uint32 Hash) const;

	const FFieldPlant* PickPlant(const TArray<FFieldPlant>& Plants, float Roll) const;

	TMap<FIntVector, FTile> Tiles;      // (capa, x, y) -> componentes
	TArray<FIntVector> Pending;         // baldosas por empezar, la más cercana al final
	TArray<FJob> Jobs;                  // baldosas calculándose en otros hilos
	TArray<float> KindCumulative;       // pesos acumulados de Spec->Kinds (0..1)
	TArray<UFieldZoneMap*> ActiveZones; // Zones + ZoneMaps, sin repetir
	FVector LastView = FVector(1e12);
	int32 QualityLevel = -2;
	bool bEnabled = true;
};
