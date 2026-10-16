// FieldZoneMap.cpp
// Descompresión de las corridas y consulta de la zona en un punto.

#include "World/FieldZoneMap.h"

void UFieldZoneMap::PostLoad()
{
	Super::PostLoad();
	Decode();
}

void UFieldZoneMap::Decode()
{
	// Ejemplo de corridas: [3, 255, 3, 40, 1, 2] -> 295 cuadraditos de lote y 2 de yuyos.
	Grid.Reset(Width * Height);
	for (int32 I = 0; I + 1 < Runs.Num(); I += 2)
	{
		for (int32 K = 0; K < Runs[I + 1]; ++K)
		{
			Grid.Add(Runs[I]);
		}
	}
	if (Grid.Num() != Width * Height)
	{
		UE_LOG(LogTemp, Warning, TEXT("%s: %d cuadraditos y se esperaban %d x %d"), *GetName(), Grid.Num(), Width, Height);
		Grid.SetNumZeroed(Width * Height);
	}
}

EFieldZone UFieldZoneMap::Zone(double XCm, double YCm) const
{
	const int32 Col = FMath::FloorToInt32((XCm - OriginCm.X) / PixelCm);
	const int32 Row = FMath::FloorToInt32((YCm - OriginCm.Y) / PixelCm);
	if (Col < 0 || Row < 0 || Col >= Width || Row >= Height || Grid.Num() != Width * Height)
	{
		return EFieldZone::Outside;
	}
	return static_cast<EFieldZone>(Grid[Row * Width + Col]);
}
