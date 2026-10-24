// FieldZoneMap.cpp
// Descompresión de las corridas y consulta de la zona en un punto.

#include "World/FieldZoneMap.h"

void UFieldZoneMap::PostLoad()
{
	Super::PostLoad();
	Decode();
	IndexShoulders();
}

void UFieldZoneMap::IndexShoulders()
{
	// Cada tramo, en todos los cuadrados de 100 m que toca su caja. Ejemplo: tramo de 30 m -> 1 o 2 cuadrados.
	ShoulderCells.Reset();
	for (int32 I = 0; I < Shoulders.Num(); ++I)
	{
		const FVector4f& S = Shoulders[I];
		const int32 X0 = FMath::FloorToInt32(FMath::Min(S.X, S.Z) / ShoulderCellCm), X1 = FMath::FloorToInt32(FMath::Max(S.X, S.Z) / ShoulderCellCm);
		const int32 Y0 = FMath::FloorToInt32(FMath::Min(S.Y, S.W) / ShoulderCellCm), Y1 = FMath::FloorToInt32(FMath::Max(S.Y, S.W) / ShoulderCellCm);
		for (int32 X = X0; X <= X1; ++X)
		{
			for (int32 Y = Y0; Y <= Y1; ++Y)
			{
				ShoulderCells.FindOrAdd(FIntPoint(X, Y)).Add(I);
			}
		}
	}
}

void UFieldZoneMap::ShouldersIn(const FVector2D& Min, double Size, TArray<int32>& Out) const
{
	const int32 X0 = FMath::FloorToInt32(Min.X / ShoulderCellCm), X1 = FMath::FloorToInt32((Min.X + Size) / ShoulderCellCm);
	const int32 Y0 = FMath::FloorToInt32(Min.Y / ShoulderCellCm), Y1 = FMath::FloorToInt32((Min.Y + Size) / ShoulderCellCm);
	for (int32 X = X0; X <= X1; ++X)
	{
		for (int32 Y = Y0; Y <= Y1; ++Y)
		{
			if (const TArray<int32>* Cell = ShoulderCells.Find(FIntPoint(X, Y)))
			{
				for (const int32 I : *Cell)
				{
					Out.AddUnique(I);
				}
			}
		}
	}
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
