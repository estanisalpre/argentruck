// TrafficNetwork.cpp
// Red del tránsito del mapa y su dibujo de depuración (ArgenTruck.TransitoDebug 1).

#include "Traffic/TrafficNetwork.h"
#include "Traffic/TrafficLaneGraph.h"
#include "Traffic/TrafficTypes.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

namespace
{
	TAutoConsoleVariable<int32> CVarTrafficDebug(
		TEXT("ArgenTruck.TransitoDebug"), 0,
		TEXT("Dibuja la red del tránsito alrededor de la cámara: 1 = carriles, cruces y conectores; 0 = nada."));

	TAutoConsoleVariable<float> CVarTrafficDebugRadius(
		TEXT("ArgenTruck.TransitoDebugRadio"), 300.f,
		TEXT("Hasta dónde se dibuja la red del tránsito (m). Ejemplo: ArgenTruck.TransitoDebugRadio 500"));

	/** Color de un carril según el tipo de vía. */
	FColor CategoryColor(ETrafficRoadCategory Category)
	{
		switch (Category)
		{
		case ETrafficRoadCategory::Rural: return FColor(40, 220, 60);
		case ETrafficRoadCategory::SemiMotorway:
		case ETrafficRoadCategory::Motorway: return FColor(40, 200, 255);
		case ETrafficRoadCategory::RouteUrban: return FColor(255, 230, 40);
		case ETrafficRoadCategory::UrbanAvenue: return FColor(255, 140, 20);
		default: return FColor(170, 170, 170);
		}
	}

	FColor PriorityColor(ETrafficPriority Priority)
	{
		switch (Priority)
		{
		case ETrafficPriority::Major: return FColor(40, 255, 40);
		case ETrafficPriority::Minor: return FColor(255, 40, 40);
		default: return FColor(200, 60, 255);
		}
	}

	const TCHAR* KindText(ETrafficJunctionKind Kind)
	{
		switch (Kind)
		{
		case ETrafficJunctionKind::Cross: return TEXT("cruce");
		case ETrafficJunctionKind::Roundabout: return TEXT("rotonda");
		case ETrafficJunctionKind::End: return TEXT("sin salida");
		default: return TEXT("borde (entra/sale)");
		}
	}
}

ATrafficNetwork::ATrafficNetwork()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

ATrafficNetwork* ATrafficNetwork::Get(const UObject* WorldContextObject)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (World)
	{
		for (TActorIterator<ATrafficNetwork> It(World); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}

FString ATrafficNetwork::GetSummary() const
{
	TArray<FString> Lines;
	for (const UTrafficLaneGraph* Graph : Graphs)
	{
		if (Graph)
		{
			Lines.Add(Graph->GetSummary());
		}
	}
	return FString::Join(Lines, TEXT("\n"));
}

void ATrafficNetwork::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UWorld* World = GetWorld();
	if (CVarTrafficDebug.GetValueOnGameThread() <= 0 || !World)
	{
		return;
	}
	if (World->ViewLocationsRenderedLastFrame.IsEmpty())
	{
		return;
	}
	DrawDebug(World->ViewLocationsRenderedLastFrame[0], CVarTrafficDebugRadius.GetValueOnGameThread() * 100.f);
}

void ATrafficNetwork::DrawDebugAt(FVector Center, float RadiusM, float Seconds) const
{
	DrawDebug(Center, RadiusM * 100.f, Seconds);
}

void ATrafficNetwork::DrawDebug(const FVector& Center, float Radius, float Seconds) const
{
	UWorld* World = GetWorld();
	const FVector Up(0.0, 0.0, 40.0);   // apenas sobre la calzada
	TArray<int32> Near;
	for (const UTrafficLaneGraph* Graph : Graphs)
	{
		if (!Graph)
		{
			continue;
		}
		Graph->FindSegmentsNear(Center, Radius, Near);
		TSet<int32> Junctions;
		for (int32 SegIndex : Near)
		{
			const FTrafficSegment& Seg = Graph->Segments[SegIndex];
			Junctions.Add(Seg.FromJunction);
			Junctions.Add(Seg.ToJunction);
		}
		// Carriles de los tramos cercanos: línea cada ~10 m, roja donde no se adelanta, y una flecha
		// de sentido cada ~50 m.
		for (int32 SegIndex : Near)
		{
			for (int32 L : Graph->GetSegmentLanes(SegIndex))
			{
				const FTrafficLane& Lane = Graph->Lanes[L];
				const FTrafficSegment& Seg = Graph->Segments[Lane.Segment];
				const float Length = Graph->GetLaneLength(L);
				const int32 Steps = FMath::Clamp(FMath::CeilToInt32(Length / 1000.f), 1, 400);
				const FColor Base = Lane.bMain ? CategoryColor(Seg.Category) : FColor(90, 60, 40);
				FVector Prev = Graph->GetLaneLocation(L, 0.f) + Up;
				for (int32 K = 1; K <= Steps; ++K)
				{
					const float S = Length * K / Steps;
					const FVector P = Graph->GetLaneLocation(L, S) + Up;
					if (FVector::DistSquared2D(P, Center) < Radius * Radius)
					{
						const bool bNoPass = !Seg.bOneway && !Graph->CanOvertakeAt(L, S);
						DrawDebugLine(World, Prev, P, bNoPass ? FColor(255, 30, 30) : Base, false, Seconds, 0, 12.f);
					}
					Prev = P;
				}
				for (float S = 1500.f; S < Length; S += 5000.f)
				{
					FVector Dir;
					const FVector P = Graph->GetLaneLocation(L, S, &Dir) + Up;
					if (FVector::DistSquared2D(P, Center) < Radius * Radius)
					{
						DrawDebugDirectionalArrow(World, P - Dir * 250.f, P + Dir * 250.f, 300.f, Base, false, Seconds, 0, 12.f);
					}
				}
			}
		}
		// Cruces: conectores (color de la prioridad) y un cartel.
		for (int32 J : Junctions)
		{
			if (!Graph->Junctions.IsValidIndex(J))
			{
				continue;
			}
			const FTrafficJunction& Junction = Graph->Junctions[J];
			if (FVector::DistSquared2D(Junction.Location, Center) > Radius * Radius)
			{
				continue;
			}
			for (int32 C : Junction.Connectors)
			{
				const FColor Color = PriorityColor(Graph->Connectors[C].Priority);
				FVector Prev = Graph->GetConnectorLocation(C, 0.f) + Up;
				for (int32 K = 1; K <= 8; ++K)
				{
					const FVector P = Graph->GetConnectorLocation(C, K / 8.f) + Up;
					DrawDebugLine(World, Prev, P, Color, false, Seconds, 0, 8.f);
					Prev = P;
				}
			}
			FString Text = FString::Printf(TEXT("%s #%d (grupo %d)"), KindText(Junction.Kind), J, Junction.Group);
			if (Junction.bSignalCandidate)
			{
				Text += TEXT("\nSEMÁFORO (futuro)");
			}
			DrawDebugString(World, Junction.Location + FVector(0.0, 0.0, 600.0), Text, nullptr,
				Junction.bSignalCandidate ? FColor(255, 220, 0) : FColor::White, FMath::Max(Seconds, 0.f), true, 1.2f);
		}
		// Los conectores de las continuaciones (sin cruce) son cortos: se ven como parte del carril.
	}
}
