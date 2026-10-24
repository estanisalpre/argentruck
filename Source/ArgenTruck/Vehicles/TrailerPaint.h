// TrailerPaint.h
// Colores de un semi o acoplado: una fila de DT_TrailerPaints (SourceArt/Data/Vehicles/DT_TrailerPaints.csv, D-068).
// Un mismo modelo sale en muchas combinaciones: al empezar, el vehículo crea un material dinámico en las
// ranuras pintables (barandas, parantes, lona) y les pone estos colores (parámetro "PaintColor").
// Ejemplo: la fila "RojoLonaAzul" -> barandas rojas, lona azul y letras blancas en la lona.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "TrailerPaint.generated.h"

/** Una combinación de colores. Los colores son LINEALES (como los de un material). */
USTRUCT(BlueprintType)
struct FTrailerPaint : public FTableRowBase
{
	GENERATED_BODY()

	/** Nombre para mostrar. Ejemplo: "Rojo con lona azul". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paint")
	FText DisplayName;

	/** Barandas y paneles (los parantes y herrajes salen un poco más oscuros). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paint")
	FLinearColor BodyColor = FLinearColor(0.42f, 0.03f, 0.02f);

	/** Lona. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paint")
	FLinearColor TarpColor = FLinearColor(0.02f, 0.06f, 0.30f);

	/** Letras del nombre del dueño sobre la lona (que se lean: claras sobre lona oscura y al revés). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Paint")
	FLinearColor TextColor = FLinearColor::White;
};
