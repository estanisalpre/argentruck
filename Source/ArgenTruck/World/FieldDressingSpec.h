// FieldDressingSpec.h
// DATOS del campo que se genera al jugar (D-050), en un Data Asset (DA_FieldDressing): qué se
// siembra en los lotes y cuánto, los yuyos de la zona de camino y los grupos de plantas sueltos.
// Ejemplo: Kinds = [maíz (peso 3, hileras cada 70 cm), soja (peso 3), trigo (2), girasol (2),
// colza (0,5), potrero (1,5, sin plantas), rastrojo (1, sin plantas)] -> de cada 13 lotes, unos
// 3 de maíz. El material del suelo toma de acá los mismos pesos, colores y surcos.
// Calidad gráfica (D-060): cuánto se planta, hasta dónde y con qué sombras, en Qualities.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "FieldDressingSpec.generated.h"

class UStaticMesh;

/** Un tipo de lote: un cultivo (con su malla de un tramo de hilera) o un lote sin plantas. */
USTRUCT(BlueprintType)
struct FFieldKind
{
	GENERATED_BODY()

	/** Nombre para el log. Ejemplo: "Maíz". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote")
	FString Name;

	/** Tramo de hilera (eje X, centrado). Vacío = lote sin plantas (potrero, rastrojo). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote")
	TObjectPtr<UStaticMesh> Mesh;

	/** Cuántos lotes de este tipo, en proporción a los demás. Ejemplo: 3. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote", meta=(ClampMin="0"))
	float Weight = 1.f;

	/** Distancia entre tramos de malla, de costado (cm). Ejemplo: maíz 70; trigo 60 (la malla trae 3 hileras). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote", meta=(ClampMin="10"))
	float RowSpacingCm = 70.f;

	/** Hileras que trae cada malla (el surco del suelo va cada RowSpacingCm / RowsPerMesh). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote", meta=(ClampMin="1"))
	int32 RowsPerMesh = 1;

	/** Largo de la malla a lo largo de la hilera (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote", meta=(ClampMin="50"))
	float StripLengthCm = 400.f;

	/** Color del lote visto de lejos (donde ya no hay plantas). Ejemplo: maíz = verde oscuro. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote")
	FLinearColor FarColor = FLinearColor(0.08f, 0.16f, 0.04f);

	/** Suelo: 0 = sembrado (tierra con surcos cerca, FarColor de lejos), 1 = pasto (potrero),
	 *  2 = pasto seco (rastrojo), 3 = barbecho (tierra arada, sin plantas). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lote", meta=(ClampMin="0", ClampMax="3"))
	int32 Ground = 0;
};

/** Una planta suelta (yuyo o integrante de un grupo) con su rango de tamaño. */
USTRUCT(BlueprintType)
struct FFieldPlant
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Planta")
	TObjectPtr<UStaticMesh> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Planta", meta=(ClampMin="0"))
	float Weight = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Planta", meta=(ClampMin="0.05"))
	float ScaleMin = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Planta", meta=(ClampMin="0.05"))
	float ScaleMax = 1.4f;
};

/**
 * Cuánto campo se arma según la CALIDAD GRÁFICA (D-060): Bajo, Medio, Alto, Épico. La elige la
 * calidad de vegetación de Unreal (sg.FoliageQuality, o el comando ArgenTruck.Calidad 0..3).
 * Ejemplo: Bajo = cultivos hasta 90 m, sin sombras, la mitad de los yuyos; Épico = 180 m y sombras a 60 m.
 */
USTRUCT(BlueprintType)
struct FFieldQuality
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad")
	FString Name;

	/** Hasta dónde hay cultivos en 3D (m); más lejos, el suelo pintado con las hileras. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad", meta=(ClampMin="30"))
	float CropRadiusM = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad", meta=(ClampMin="20"))
	float WeedRadiusM = 120.f;

	/** Multiplica la cantidad de yuyos. Ejemplo: 0,5 = la mitad. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad", meta=(ClampMin="0"))
	float WeedDensity = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad", meta=(ClampMin="100"))
	float ClusterRadiusM = 2000.f;

	/** Las plantas proyectan sombra solo hasta acá (m); 0 = nunca. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad", meta=(ClampMin="0"))
	float ShadowRadiusM = 40.f;
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UFieldDressingSpec : public UDataAsset
{
	GENERATED_BODY()

public:
	// --- Lotes ---
	/** Lado de cada lote (m). Ejemplo: 400. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lotes", meta=(ClampMin="50"))
	float LotSizeM = 400.f;

	/** Cabecera sin sembrar en el borde de cada lote (m): el camino interno del tractor. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lotes", meta=(ClampMin="0"))
	float HeadlandM = 4.f;

	/** Tipos de lote (hasta 8: el material del suelo no lee más). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lotes")
	TArray<FFieldKind> Kinds;

	/** Hasta dónde se ven las plantas de los lotes (m); más lejos, solo el color del suelo. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Lotes", meta=(ClampMin="50"))
	float CropRadiusM = 220.f;

	// --- Yuyos (zona de camino, entre la banquina cortada y el alambrado) ---
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Yuyos")
	TArray<FFieldPlant> Weeds;

	/** Yuyos por cada 100 m² de zona de camino. Ejemplo: 6. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Yuyos", meta=(ClampMin="0"))
	float WeedsPer100M2 = 6.f;

	/** Yuyos sueltos en los potreros, por cada 100 m². */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Yuyos", meta=(ClampMin="0"))
	float PastureWeedsPer100M2 = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Yuyos", meta=(ClampMin="20"))
	float WeedRadiusM = 160.f;

	// --- Grupos de plantas (montecitos aislados en el campo) ---
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grupos")
	TArray<FFieldPlant> ClusterPlants;

	/** Grupos por km² de terreno donde pueden ir (potreros, rastrojos, orillas; en la pampa, pocos). Ejemplo: 4. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grupos", meta=(ClampMin="0"))
	float ClustersPerKm2 = 4.f;

	/** Plantas por grupo, de ClusterMin a ClusterMax. Ejemplo: 10 a 15. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grupos", meta=(ClampMin="1"))
	int32 ClusterMin = 10;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grupos", meta=(ClampMin="1"))
	int32 ClusterMax = 15;

	/** Radio de cada grupo (m). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grupos", meta=(ClampMin="1"))
	float ClusterSpreadM = 18.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Grupos", meta=(ClampMin="100"))
	float ClusterRadiusM = 2500.f;

	// --- Cómo se genera ---
	/**
	 * BANQUINA de las rutas (D-067): franja de pasto de 3 m a cada lado del asfalto (los tramos están en las zonas,
	 * UFieldZoneMap::Shoulders). Pasto corto parejo (ShoulderGrass) y, cada tanto, un grupo de pasto alto (ShoulderTall).
	 * Ejemplo: cada 1 m, 2 matas de pasto corto a lo ancho; ~40 grupos de pasto alto por km.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina")
	TArray<FFieldPlant> ShoulderGrass;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina", meta=(ClampMin="0.2"))
	float ShoulderSpacingM = 1.0f;

	/** Matas de pasto corto a lo ancho de la banquina en cada paso. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina", meta=(ClampMin="1", ClampMax="6"))
	int32 ShoulderAcross = 2;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina")
	TArray<FFieldPlant> ShoulderTall;

	/** Grupos de pasto alto por km de banquina, y matas por grupo. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina", meta=(ClampMin="0"))
	float ShoulderTallGroupsPerKm = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina", meta=(ClampMin="1"))
	int32 ShoulderTallMin = 3;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Banquina", meta=(ClampMin="1"))
	int32 ShoulderTallMax = 8;

	/** Lado de cada baldosa que se arma de una vez (m) para lotes y yuyos; los grupos usan 10 veces más. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Generación", meta=(ClampMin="10"))
	float TileSizeM = 50.f;

	/** Baldosas que se arman por cuadro como máximo (para no trabar el juego). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Generación", meta=(ClampMin="1"))
	int32 TilesPerFrame = 4;

	/** Las plantas proyectan sombra (más lindo, más caro). Con Qualities, manda ShadowRadiusM. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Generación")
	bool bCastShadows = true;

	/** Baldosas que se calculan a la vez en otros hilos del procesador (D-060). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Generación", meta=(ClampMin="1"))
	int32 MaxJobs = 6;

	/**
	 * Calidad gráfica: 4 niveles (0 Bajo, 1 Medio, 2 Alto, 3 Épico). Vacío = los radios de arriba.
	 * Con niveles, CropRadiusM / WeedRadiusM / ClusterRadiusM / bCastShadows de arriba no se usan.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Calidad")
	TArray<FFieldQuality> Qualities;
};
