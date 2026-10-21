// TrafficLaneGraph.cpp
// Cuentas sobre la red de carriles: dónde está un punto de un carril o de un conector, y búsqueda de
// tramos cercanos.

#include "Traffic/TrafficLaneGraph.h"

FString UTrafficLaneGraph::GetSummary() const
{
	double LaneCm = 0.0;
	for (int32 I = 0; I < Lanes.Num(); ++I)
	{
		LaneCm += GetLaneLength(I);
	}
	int32 Signals = 0;
	for (const FTrafficJunction& J : Junctions)
	{
		Signals += J.bSignalCandidate ? 1 : 0;
	}
	return FString::Printf(TEXT("%s: %d tramos, %d carriles (%.0f km), %d conectores, %d cruces (%d nodos para semáforo)"),
		*Region.ToString(), Segments.Num(), Lanes.Num(), LaneCm / 100000.0, Connectors.Num(), Junctions.Num(), Signals);
}

float UTrafficLaneGraph::GetLaneLength(int32 Lane) const
{
	if (!Lanes.IsValidIndex(Lane))
	{
		return 0.f;
	}
	const FTrafficSegment& Seg = Segments[Lanes[Lane].Segment];
	return FMath::Max(Seg.Length() - Seg.TrimStart - Seg.TrimEnd, 1.f);
}

float UTrafficLaneGraph::SegmentS(const FTrafficLane& L, float S) const
{
	// Ejemplo: tramo de 100 m con 10 m de recorte en cada punta; carril al revés, S = 0 -> 90 m del dibujo.
	const FTrafficSegment& Seg = Segments[L.Segment];
	return L.Dir > 0 ? Seg.TrimStart + S : Seg.Length() - Seg.TrimEnd - S;
}

FVector UTrafficLaneGraph::SegmentPoint(const FTrafficSegment& Seg, float SegS, FVector& OutDir) const
{
	const int32 N = Seg.Points.Num();
	if (N < 2)
	{
		OutDir = FVector::ForwardVector;
		return N ? Seg.Points[0] : FVector::ZeroVector;
	}
	SegS = FMath::Clamp(SegS, 0.f, Seg.Length());
	// Búsqueda binaria del tramito que contiene SegS.
	int32 Lo = 0, Hi = N - 1;
	while (Hi - Lo > 1)
	{
		const int32 Mid = (Lo + Hi) / 2;
		(Seg.Dist[Mid] <= SegS ? Lo : Hi) = Mid;
	}
	const float Span = FMath::Max(Seg.Dist[Hi] - Seg.Dist[Lo], 1.f);
	const float T = (SegS - Seg.Dist[Lo]) / Span;
	OutDir = (Seg.Points[Hi] - Seg.Points[Lo]).GetSafeNormal();
	return FMath::Lerp(Seg.Points[Lo], Seg.Points[Hi], T);
}

FVector UTrafficLaneGraph::GetLaneLocation(int32 Lane, float S, FVector* OutDirection) const
{
	if (!Lanes.IsValidIndex(Lane))
	{
		return FVector::ZeroVector;
	}
	const FTrafficLane& L = Lanes[Lane];
	const FTrafficSegment& Seg = Segments[L.Segment];
	FVector Dir;
	const FVector Axis = SegmentPoint(Seg, SegmentS(L, FMath::Clamp(S, 0.f, GetLaneLength(Lane))), Dir);
	// A la derecha del dibujo en Unreal (Y crece al sur): (-Dir.Y, Dir.X). Ejemplo: dibujo hacia el este
	// (1, 0) -> derecha = (0, 1) = sur.
	const FVector Right(-Dir.Y, Dir.X, 0.0);
	if (OutDirection)
	{
		*OutDirection = L.Dir > 0 ? Dir : -Dir;
	}
	return Axis + Right.GetSafeNormal() * L.Offset;
}

FVector UTrafficLaneGraph::GetConnectorLocation(int32 Connector, float T, FVector* OutDirection) const
{
	if (!Connectors.IsValidIndex(Connector))
	{
		return FVector::ZeroVector;
	}
	const FTrafficConnector& C = Connectors[Connector];
	FVector D0, D3;
	const FVector P0 = GetLaneLocation(C.FromLane, GetLaneLength(C.FromLane), &D0);
	const FVector P3 = GetLaneLocation(C.ToLane, 0.f, &D3);
	// Curva de Bézier cúbica: sale en la dirección de llegada y entra en la de salida; las "manijas"
	// miden un tercio de la distancia entre las puntas.
	const float Handle = FVector::Dist(P0, P3) / 3.f;
	const FVector P1 = P0 + D0 * Handle;
	const FVector P2 = P3 - D3 * Handle;
	T = FMath::Clamp(T, 0.f, 1.f);
	const float U = 1.f - T;
	if (OutDirection)
	{
		const FVector Tangent = 3.f * U * U * (P1 - P0) + 6.f * U * T * (P2 - P1) + 3.f * T * T * (P3 - P2);
		*OutDirection = Tangent.IsNearlyZero() ? D0 : Tangent.GetSafeNormal();
	}
	return U * U * U * P0 + 3.f * U * U * T * P1 + 3.f * U * T * T * P2 + T * T * T * P3;
}

float UTrafficLaneGraph::GetConnectorLength(int32 Connector) const
{
	if (ConnectorLengths.IsValidIndex(Connector))
	{
		return ConnectorLengths[Connector];
	}
	float Length = 0.f;
	FVector Prev = GetConnectorLocation(Connector, 0.f);
	for (int32 I = 1; I <= 8; ++I)
	{
		const FVector P = GetConnectorLocation(Connector, I / 8.f);
		Length += FVector::Dist(Prev, P);
		Prev = P;
	}
	return Length;
}

bool UTrafficLaneGraph::CanOvertakeAt(int32 Lane, float S) const
{
	if (!Lanes.IsValidIndex(Lane))
	{
		return false;
	}
	const FTrafficLane& L = Lanes[Lane];
	const float SegS = SegmentS(L, S);
	for (const FVector2f& R : Segments[L.Segment].NoPass)
	{
		if (SegS >= R.X && SegS <= R.Y)
		{
			return false;
		}
	}
	return true;
}

void UTrafficLaneGraph::FindSegmentsNear(const FVector& Location, float Radius, TArray<int32>& OutSegments) const
{
	OutSegments.Reset();
	const int32 X0 = FMath::FloorToInt32((Location.X - Radius) / GridCm), X1 = FMath::FloorToInt32((Location.X + Radius) / GridCm);
	const int32 Y0 = FMath::FloorToInt32((Location.Y - Radius) / GridCm), Y1 = FMath::FloorToInt32((Location.Y + Radius) / GridCm);
	TSet<int32> Seen;
	for (int32 X = X0; X <= X1; ++X)
	{
		for (int32 Y = Y0; Y <= Y1; ++Y)
		{
			if (const TArray<int32>* Cell = Grid.Find(FIntPoint(X, Y)))
			{
				for (int32 S : *Cell)
				{
					bool bAlready = false;
					Seen.Add(S, &bAlready);
					if (!bAlready)
					{
						OutSegments.Add(S);
					}
				}
			}
		}
	}
}

bool UTrafficLaneGraph::FindNearestLane(const FVector& Location, const FVector& Forward, float MaxDistance, int32& OutLane,
	float& OutS, bool bOnlyMain) const
{
	TArray<int32> Near;
	FindSegmentsNear(Location, MaxDistance + 2000.f, Near);
	const FVector2D P(Location);
	const FVector2D Fwd = FVector2D(Forward).GetSafeNormal();
	float Best = MaxDistance;
	OutLane = INDEX_NONE;
	for (int32 SegIndex : Near)
	{
		const FTrafficSegment& Seg = Segments[SegIndex];
		for (int32 I = 0; I + 1 < Seg.Points.Num(); ++I)
		{
			// Proyección sobre este tramito del eje: distancia a lo largo (SegS) y de costado (Lateral,
			// + a la derecha del dibujo, igual que el desplazamiento de los carriles).
			const FVector2D A(Seg.Points[I]), B(Seg.Points[I + 1]);
			const FVector2D AB = B - A;
			const double Len2 = AB.SizeSquared();
			if (Len2 < 1.0)
			{
				continue;
			}
			const double T = FMath::Clamp(FVector2D::DotProduct(P - A, AB) / Len2, 0.0, 1.0);
			const FVector2D Dir = AB / FMath::Sqrt(Len2);
			const FVector2D Right(-Dir.Y, Dir.X);
			const FVector2D Q = A + AB * T;
			const double Lateral = FVector2D::DotProduct(P - Q, Right);
			const double Along = FVector2D::Distance(P, Q);
			const float SegS = Seg.Dist[I] + (Seg.Dist[I + 1] - Seg.Dist[I]) * T;
			for (int32 L : GetSegmentLanes(SegIndex))
			{
				const FTrafficLane& Lane = Lanes[L];
				if (bOnlyMain && !Lane.bMain)
				{
					continue;
				}
				if (!Fwd.IsNearlyZero() && FVector2D::DotProduct(Dir * Lane.Dir, Fwd) < 0.3)
				{
					continue;   // va para el otro lado
				}
				const float D = FMath::Sqrt(FMath::Square(Lateral - Lane.Offset) + FMath::Square(Along));
				if (D < Best)
				{
					Best = D;
					OutLane = L;
					OutS = Lane.Dir > 0 ? SegS - Seg.TrimStart : Seg.Length() - Seg.TrimEnd - SegS;
				}
			}
		}
	}
	if (OutLane != INDEX_NONE)
	{
		OutS = FMath::Clamp(OutS, 0.f, GetLaneLength(OutLane));
		return true;
	}
	return false;
}

const TArray<int32>& UTrafficLaneGraph::GetSegmentLanes(int32 Segment) const
{
	static const TArray<int32> Empty;
	return SegmentLanes.IsValidIndex(Segment) ? SegmentLanes[Segment] : Empty;
}

void UTrafficLaneGraph::PostLoad()
{
	Super::PostLoad();
	RebuildCache();
}

void UTrafficLaneGraph::RebuildCache()
{
	// Cada tramo se anota en las celdas de 200 m por las que pasan sus puntos (los puntos están cada
	// 20 m como máximo, así que no se saltea ninguna celda).
	Grid.Reset();
	SegmentLanes.Reset();
	ConnectorLengths.Reset();
	TArray<float> Lengths;
	Lengths.SetNum(Connectors.Num());
	for (int32 C = 0; C < Connectors.Num(); ++C)
	{
		Lengths[C] = GetConnectorLength(C);
	}
	ConnectorLengths = MoveTemp(Lengths);
	SegmentLanes.SetNum(Segments.Num());
	for (int32 L = 0; L < Lanes.Num(); ++L)
	{
		if (SegmentLanes.IsValidIndex(Lanes[L].Segment))
		{
			SegmentLanes[Lanes[L].Segment].Add(L);
		}
	}
	for (int32 S = 0; S < Segments.Num(); ++S)
	{
		TSet<FIntPoint> Cells;
		for (const FVector& P : Segments[S].Points)
		{
			Cells.Add(FIntPoint(FMath::FloorToInt32(P.X / GridCm), FMath::FloorToInt32(P.Y / GridCm)));
		}
		for (const FIntPoint& C : Cells)
		{
			Grid.FindOrAdd(C).Add(S);
		}
	}
}
