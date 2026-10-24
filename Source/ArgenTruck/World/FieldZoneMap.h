// FieldZoneMap.h
// MAPA DE ZONAS del campo de una región (D-050): qué hay en cada cuadradito de 10 m del suelo
// (banquina cortada, yuyos, orilla del lote, lote, pueblo). Lo arma build_fields.py
// (fieldzones.png) y lo importa UGeoImportLibrary::ImportFieldZones a un Data Asset
// (Regions/<id>/DA_FieldZones), comprimido por corridas (el campo es casi todo "lote").
// Ejemplo: Zone(-885000, 76000) -> EFieldZone::Weeds (estás en la zona de camino de la RN 188).
// También guarda la BANQUINA de las rutas (D-067): la línea del medio de la franja de pasto de 3 m a cada lado del
// asfalto (build_roadside.py -> roadside.json -> UGeoImportLibrary::ImportRoadside), para que el generador del campo
// plante ahí el pasto corto y las matas de pasto alto. Ejemplo: RN 188 -> ~40.000 tramos.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "FieldZoneMap.generated.h"

UENUM(BlueprintType)
enum class EFieldZone : uint8
{
	Road = 0,     // calzada o banquina con el pasto cortado
	Weeds = 1,    // zona de camino: yuyos y pasto largo hasta el alambrado
	Margin = 2,   // orilla del lote, junto al alambrado (sin sembrar)
	Lot = 3,      // lote (cultivo, potrero o rastrojo)
	Town = 4,     // pueblo
	Outside = 5   // fuera del mapa o de las celdas de detalle de la región (horizonte, otra región)
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UFieldZoneMap : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Zona en un punto del mundo (cm). */
	EFieldZone Zone(double XCm, double YCm) const;

	/** Rearma la grilla en memoria desde las corridas (al cargar, o después de importar). */
	void Decode();

	virtual void PostLoad() override;

	/** Esquina NOROESTE del mapa en Unreal (cm): X mínima, Y mínima (en Unreal la Y crece al sur). */
	UPROPERTY(VisibleAnywhere, Category="Zonas")
	FVector2D OriginCm = FVector2D::ZeroVector;

	/** Tamaño de cada cuadradito (cm). Ejemplo: 1000 = 10 m. */
	UPROPERTY(VisibleAnywhere, Category="Zonas")
	float PixelCm = 1000.f;

	UPROPERTY(VisibleAnywhere, Category="Zonas")
	int32 Width = 0;

	UPROPERTY(VisibleAnywhere, Category="Zonas")
	int32 Height = 0;

	/** Corridas, fila por fila desde el norte: pares (zona, cuántos seguidos, hasta 255). */
	UPROPERTY()
	TArray<uint8> Runs;

	/** Banquinas: tramos (X0, Y0, X1, Y1) en cm de Unreal, sobre la línea del medio de la franja de pasto. */
	UPROPERTY()
	TArray<FVector4f> Shoulders;

	/**
	 * Alturas de cada tramo de banquina (cm): calzada en las dos puntas, campo (promedio) y hacia qué lado está el campo
	 * (+1 izquierda del tramo, -1 derecha). Con esto cada mata va sobre el talud del terraplén (1:3), no enterrada.
	 * Vacío = tramos viejos sin alturas (se usa el rayo al suelo).
	 */
	UPROPERTY()
	TArray<FVector4f> ShoulderZ;

	/** Pendiente del talud (horizontal por cada 1 de alto). Ejemplo: 3 = 1:3. */
	UPROPERTY(VisibleAnywhere, Category="Banquina")
	float ShoulderSlope = 3.f;

	/** Ancho de la banquina (m) con que se armaron los tramos. */
	UPROPERTY(VisibleAnywhere, Category="Banquina")
	float ShoulderWidthM = 3.f;

	/** Índices de los tramos de banquina que tocan un cuadrado (Min, Min + Size), sin repetir. */
	void ShouldersIn(const FVector2D& Min, double Size, TArray<int32>& Out) const;

	/** Rearma el índice de los tramos de banquina (al cargar, o después de importarlos). */
	void IndexShoulders();

private:
	TArray<uint8> Grid;

	/** Tramos de banquina por cuadrado de ShoulderCellCm: así cada baldosa mira solo los de cerca. */
	TMap<FIntPoint, TArray<int32>> ShoulderCells;
	static constexpr double ShoulderCellCm = 10000.0;
};
