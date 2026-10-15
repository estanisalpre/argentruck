// ClimateMonth.h
// El clima normal de un mes en una región: una fila de DT_Climate_* (Data/Climate), importada
// de SourceArt/Data/Climate/DT_Climate_<Región>.csv. Los números vienen de las normales
// 1991-2020 del Servicio Meteorológico Nacional (ver SourceArt/Data/Climate/README.md).
// Ejemplo (Pampa, enero): máxima media 30,1 °C, mínima 20,2 °C, 7,5 días con lluvia.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "ClimateMonth.generated.h"

USTRUCT(BlueprintType)
struct FClimateMonth : public FTableRowBase
{
	GENERATED_BODY()

	/** Nombre del mes. Ejemplo: "Enero". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	FText Name;

	/** Temperatura máxima y mínima medias del mes, °C. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float TMaxMean = 25.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float TMinMean = 15.f;

	/** Días del mes con lluvia de 1 mm o más. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float RainDays = 6.f;

	/** Lluvia total del mes, mm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float RainMm = 100.f;

	/** Nubosidad media, octas (0 = despejado, 8 = cubierto). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float CloudOktas = 4.f;

	/** Horas de sol en el mes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float SunshineHours = 200.f;

	/** Días con helada (mínima <= 0 °C) y con granizo. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float FrostDays = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float HailDays = 0.f;

	/** Qué parte de la lluvia viene en tormenta (0..1). SUPUESTO DE DISEÑO, no dato del SMN. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Clima")
	float StormShare = 0.3f;
};
