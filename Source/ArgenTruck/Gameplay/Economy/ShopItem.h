// ShopItem.h
// Un producto del minimercado: nombre, precio y cuánto calma cada necesidad. Cada fila de
// DT_ShopItems (Data/Shop) es uno; se cargan desde SourceArt/Data/Shop/DT_ShopItems.csv.
// Ejemplo: "Agua mineral 500 ml", $1.200, sed -35. Precios PROVISORIOS (de prueba), no reales.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "ShopItem.generated.h"

USTRUCT(BlueprintType)
struct FShopItem : public FTableRowBase
{
	GENERATED_BODY()

	/** Lo que se ve en el menú. Ejemplo: "Sándwich de milanesa". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Producto")
	FText Name;

	/** Precio en pesos. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Producto")
	int64 PriceARS = 0;

	/** Cambio en cada necesidad, puntos de % (negativo = la calma). Ejemplo: sed -35. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Producto")
	float Fatigue = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Producto")
	float Hunger = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Producto")
	float Thirst = 0.f;

	/**
	 * Cuántos se pueden consumir entre un descanso y otro (0 = sin límite). Ejemplo: café 3 -> el
	 * cuarto no se vende hasta dormir (si no, con café nunca haría falta dormir).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Producto")
	int32 MaxPerRest = 0;
};
