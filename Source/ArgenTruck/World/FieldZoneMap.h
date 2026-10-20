// FieldZoneMap.h
// MAPA DE ZONAS del campo de una región (D-050): qué hay en cada cuadradito de 10 m del suelo
// (banquina cortada, yuyos, orilla del lote, lote, pueblo). Lo arma build_fields.py
// (fieldzones.png) y lo importa UGeoImportLibrary::ImportFieldZones a un Data Asset
// (Regions/<id>/DA_FieldZones), comprimido por corridas (el campo es casi todo "lote").
// Ejemplo: Zone(-885000, 76000) -> EFieldZone::Weeds (estás en la zona de camino de la RN 188).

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

private:
	TArray<uint8> Grid;
};
