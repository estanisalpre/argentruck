// TrafficSubsystem.cpp
// Movimiento del tránsito por los carriles (T1: velocidad de la vía, curvas y elección en los cruces;
// T2: seguir y frenar detrás del de adelante, incluido el jugador) y los comandos de consola para probarlo.

#include "Traffic/TrafficSubsystem.h"
#include "Traffic/TrafficNetwork.h"
#include "Traffic/TrafficTypes.h"
#include "Traffic/TrafficVehicle.h"
#include "DrawDebugHelpers.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Camera/PlayerCameraManager.h"
#include "World/DayNightCycle.h"

namespace
{
	/** Importancia de cada clase de calle (igual que build_lanes.py). Ejemplo: trunk 6, residential 1. */
	int32 RoadRank(FName Class)
	{
		FString Name = Class.ToString();
		const bool bLink = Name.RemoveFromEnd(TEXT("_link"));
		static const TMap<FString, int32> Ranks = {{TEXT("motorway"), 7}, {TEXT("trunk"), 6}, {TEXT("primary"), 5},
			{TEXT("secondary"), 4}, {TEXT("tertiary"), 3}, {TEXT("unclassified"), 2}, {TEXT("residential"), 1}};
		const int32* R = Ranks.Find(Name);
		return (R ? *R : 0) - (bLink ? 1 : 0);
	}

	constexpr float SampleStepCm = 1000.f;    // mira adelante cada 10 m
	constexpr int32 CurveWindow = 3;          // la curva se mide entre muestras separadas 30 m
	constexpr float MinSpacingCm = 4000.f;    // al poner vehículos de prueba, al menos 40 m entre ellos
	constexpr float LeaderStepCm = 200.f;     // busca al de adelante cada 2 m por su camino (y después afina)
	constexpr float SideMarginCm = 30.f;      // margen de costado: pasa a más de 30 cm de algo = no lo toca
	constexpr float BridgeCm = 400.f;         // a más de 4 m de altura del camino (puente) no cuenta
	constexpr float SpawnClearCm = 6000.f;    // al aparecer: nada (vehículo, jugador) a menos de 60 m
	constexpr float PopulationStepS = 0.25f;  // aparecer/desaparecer cada 0,25 s
	constexpr int32 PoolMax = 120;            // actores guardados para reciclar, como mucho

	TAutoConsoleVariable<int32> CVarTrafficLog(
		TEXT("ArgenTruck.TransitoLog"), 0,
		TEXT("1 = escribe en el log cada 5 s el resumen del tránsito (cuántos, cuánto tarda). Para medir."));

	TAutoConsoleVariable<int32> CVarTraffic(
		TEXT("ArgenTruck.Transito"), 1,
		TEXT("Tránsito automático alrededor del jugador: 1 = sí (normal), 0 = no (se van los que puso; para medir)."));
}

UTrafficSubsystem* UTrafficSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UTrafficSubsystem>() : nullptr;
}

bool UTrafficSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UTrafficSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UTrafficSubsystem, STATGROUP_Tickables);
}

void UTrafficSubsystem::Deinitialize()
{
	ClearAll();
	Super::Deinitialize();
}

ATrafficNetwork* UTrafficSubsystem::GetNetwork()
{
	if (!Network.IsValid())
	{
		Network = ATrafficNetwork::Get(GetWorld());
	}
	return Network.Get();
}

const UTrafficSettings* UTrafficSubsystem::GetSettings()
{
	const ATrafficNetwork* Net = GetNetwork();
	return Net ? Net->Settings.Get() : nullptr;
}

const UTrafficVehicleSpec* UTrafficSubsystem::PickSpec(const FString& Filter) const
{
	const ATrafficNetwork* Net = Network.Get();
	const UTrafficSettings* Settings = Net ? Net->Settings.Get() : nullptr;
	if (!Settings)
	{
		return nullptr;
	}
	TArray<const UTrafficVehicleSpec*> Options;
	float Total = 0.f;
	for (const UTrafficVehicleSpec* Spec : Settings->Vehicles)
	{
		if (Spec && (Filter.IsEmpty() || Spec->GetName().Contains(Filter)))
		{
			Options.Add(Spec);
			Total += Filter.IsEmpty() ? Spec->Weight : 1.f;
		}
	}
	float Roll = Random.FRand() * Total;
	for (const UTrafficVehicleSpec* Spec : Options)
	{
		Roll -= Filter.IsEmpty() ? Spec->Weight : 1.f;
		if (Roll <= 0.f)
		{
			return Spec;
		}
	}
	return Options.Num() ? Options.Last() : nullptr;
}

void UTrafficSubsystem::CacheLimits()
{
	// La tabla se lee una vez (buscar la fila por nombre en cada cuenta era caro). Sin fila: 60 km/h.
	const UTrafficSettings* Settings = GetSettings();
	for (int32 Cat = 0; Cat < 6; ++Cat)
	{
		const FTrafficSpeedLimitRow* Row = nullptr;
		if (Settings && Settings->SpeedLimits)
		{
			const FString Name = StaticEnum<ETrafficRoadCategory>()->GetNameStringByValue(Cat);
			Row = Settings->SpeedLimits->FindRow<FTrafficSpeedLimitRow>(FName(*Name), TEXT("Tránsito"));
		}
		for (int32 Kind = 0; Kind < 6; ++Kind)
		{
			LimitKmh[Cat][Kind] = Row ? Row->Get(static_cast<ETrafficVehicleKind>(Kind)) : 60.f;
		}
	}
	bLimitsReady = Settings != nullptr;
}

float UTrafficSubsystem::SpeedLimit(const FTrafficAgent& A, const UTrafficLaneGraph& G, int32 Lane) const
{
	const FTrafficSegment& Seg = G.Segments[G.Lanes[Lane].Segment];
	float Kmh = LimitKmh[FMath::Clamp(static_cast<int32>(Seg.Category), 0, 5)][FMath::Clamp(static_cast<int32>(A.Spec->Kind), 0, 5)];
	// El cartel (OSM) manda; a camiones y micros no les sube su máxima. Ejemplo: cartel 100 en una ruta ->
	// autos 100, camiones 80.
	if (Seg.MaxSpeedKmh > 0.f)
	{
		const bool bHeavy = A.Spec->Kind == ETrafficVehicleKind::Truck || A.Spec->Kind == ETrafficVehicleKind::Bus;
		Kmh = bHeavy ? FMath::Min(Kmh, Seg.MaxSpeedKmh) : Seg.MaxSpeedKmh;
	}
	Kmh = FMath::Min(Kmh * A.SpeedFactor, A.Spec->MaxSpeedKmh);
	return Kmh / 3.6f * 100.f;
}

void UTrafficSubsystem::ExtendPlan(FTrafficAgent& A, const UTrafficLaneGraph& G, int32 Count) const
{
	while (A.Plan.Num() < Count)
	{
		const int32 From = A.Plan.Num() ? G.Connectors[A.Plan.Last()].ToLane
			: A.Connector != INDEX_NONE ? G.Connectors[A.Connector].ToLane : A.Lane;
		const TArray<int32>& Next = G.Lanes[From].Next;
		if (Next.IsEmpty())
		{
			return;
		}
		// Por dónde sigue: casi siempre derecho; doblar o bajar a una calle menos importante, menos
		// seguido; hacia carriles fuera de la red principal, casi nunca. Ejemplo: en la RN 188, al pasar
		// un cruce con una calle de tierra, sigue por la ruta 9 de cada 10 veces.
		const int32 FromRank = RoadRank(G.Segments[G.Lanes[From].Segment].RoadClass);
		TArray<float> Weights;
		float Total = 0.f;
		for (int32 C : Next)
		{
			const FTrafficConnector& Conn = G.Connectors[C];
			float W = Conn.Turn == 0 ? 1.f : Conn.Turn == 3 ? 0.02f : 0.3f;
			const FTrafficLane& To = G.Lanes[Conn.ToLane];
			if (!To.bMain)
			{
				W *= 0.01f;
			}
			if (RoadRank(G.Segments[To.Segment].RoadClass) < FromRank)
			{
				W *= 0.35f;
			}
			Weights.Add(W);
			Total += W;
		}
		float Roll = Random.FRand() * Total;
		int32 Pick = Next.Last();
		for (int32 I = 0; I < Next.Num(); ++I)
		{
			Roll -= Weights[I];
			if (Roll <= 0.f)
			{
				Pick = Next[I];
				break;
			}
		}
		A.Plan.Add(Pick);
	}
}

bool UTrafficSubsystem::SampleAhead(const FTrafficAgent& A, const UTrafficLaneGraph& G, float Ahead, FVector& OutLocation,
	FVector& OutDirection, int32* OutLane) const
{
	float Remaining = Ahead;
	int32 Lane = A.Lane;
	float S = A.S;
	int32 PlanIndex = 0;
	if (A.Connector != INDEX_NONE)
	{
		const float Left = A.ConnLength - A.ConnS;
		if (Remaining <= Left)
		{
			OutLocation = G.GetConnectorLocation(A.Connector, (A.ConnS + Remaining) / A.ConnLength, &OutDirection);
			if (OutLane) { *OutLane = G.Connectors[A.Connector].ToLane; }
			return true;
		}
		Remaining -= Left;
		Lane = G.Connectors[A.Connector].ToLane;
		S = 0.f;
	}
	while (true)
	{
		const float LaneLength = G.GetLaneLength(Lane);
		const float Left = LaneLength - S;
		if (OutLane) { *OutLane = Lane; }
		if (Remaining <= Left)
		{
			OutLocation = G.GetLaneLocation(Lane, S + Remaining, &OutDirection);
			return true;
		}
		Remaining -= Left;
		if (!A.Plan.IsValidIndex(PlanIndex))
		{
			OutLocation = G.GetLaneLocation(Lane, LaneLength, &OutDirection);
			return false;
		}
		const int32 C = A.Plan[PlanIndex++];
		const float ConnLength = G.GetConnectorLength(C);
		if (Remaining <= ConnLength)
		{
			OutLocation = G.GetConnectorLocation(C, Remaining / FMath::Max(ConnLength, 1.f), &OutDirection);
			if (OutLane) { *OutLane = G.Connectors[C].ToLane; }
			return true;
		}
		Remaining -= ConnLength;
		Lane = G.Connectors[C].ToLane;
		S = 0.f;
	}
}

float UTrafficSubsystem::DesiredSpeed(FTrafficAgent& A, const UTrafficLaneGraph& G, bool& bOutCurve, float& OutBrake) const
{
	bOutCurve = false;
	OutBrake = 0.f;
	// Frenada que hace falta para estar a V en D cm: (v² - V²) / 2D. Ejemplo: de 60 a 40 km/h en 30 m ->
	// 2,6 m/s². El modelo IDM frena suave cuando va apenas pasado del objetivo; esto asegura llegar a tiempo.
	auto Need = [&](float V, float D)
	{
		if (A.Speed > V)
		{
			OutBrake = FMath::Max(OutBrake, (FMath::Square(A.Speed) - FMath::Square(V)) / (2.f * FMath::Max(D, 100.f)));
		}
	};
	const ATrafficNetwork* Net = Network.Get();
	const float LookAhead = (Net && Net->Settings ? Net->Settings->LookAheadM : 160.f) * 100.f;
	const float Brake = A.Spec->ComfortDecel * 100.f;
	const float Lateral = A.Spec->LateralAccel * 100.f;
	ExtendPlan(A, G, 4);

	const int32 CurrentLane = A.Connector != INDEX_NONE ? G.Connectors[A.Connector].ToLane : A.Lane;
	float Target = SpeedLimit(A, G, CurrentLane);
	// Mirar adelante cada 10 m: la velocidad permitida "ahora" es la que deja frenar a tiempo (frenada
	// normal) hasta lo que pide cada punto: v² = v_punto² + 2 · frenada · distancia.
	// Ejemplo: curva de 80 m de radio (auto: ~51 km/h) a 100 m -> ahora puede ir hasta ~96 km/h.
	TArray<FVector, TInlineAllocator<24>> Dirs;
	const int32 Steps = FMath::CeilToInt32(LookAhead / SampleStepCm);
	for (int32 K = 0; K <= Steps; ++K)
	{
		const float D = K * SampleStepCm;
		FVector Location, Dir;
		int32 Lane = CurrentLane;
		const bool bOk = SampleAhead(A, G, D, Location, Dir, &Lane);
		if (!bOk)
		{
			// El camino se termina: si es el borde de la región, sigue de largo (sale del mapa); si no
			// (calle sin salida), frena para quedar ahí.
			const FTrafficSegment& Seg = G.Segments[G.Lanes[Lane].Segment];
			const int32 EndJunction = G.Lanes[Lane].Dir > 0 ? Seg.ToJunction : Seg.FromJunction;
			const bool bBoundary = G.Junctions.IsValidIndex(EndJunction) && G.Junctions[EndJunction].Kind == ETrafficJunctionKind::Boundary;
			if (!bBoundary)
			{
				Target = FMath::Min(Target, FMath::Sqrt(2.f * Brake * FMath::Max(D - SampleStepCm, 0.f)));
				Need(0.f, D - SampleStepCm);
			}
			break;
		}
		if (K > 0 && Lane != CurrentLane)
		{
			const float LaneLimit = SpeedLimit(A, G, Lane);
			Target = FMath::Min(Target, FMath::Sqrt(FMath::Square(LaneLimit) + 2.f * Brake * D));
			Need(LaneLimit, D);
		}
		Dirs.Add(Dir);
		if (Dirs.Num() > CurveWindow)
		{
			const FVector2D D0 = FVector2D(Dirs[Dirs.Num() - 1 - CurveWindow]).GetSafeNormal();
			const FVector2D D1 = FVector2D(Dir).GetSafeNormal();
			const float Angle = FMath::Acos(FMath::Clamp(FVector2D::DotProduct(D0, D1), -1.f, 1.f));
			if (Angle > 0.01f)
			{
				// Radio = largo / ángulo; velocidad de la curva = raíz(aceleración de costado x radio).
				const float Radius = CurveWindow * SampleStepCm / Angle;
				const float CurveSpeed = FMath::Sqrt(Lateral * Radius);
				const float Allowed = FMath::Sqrt(FMath::Square(CurveSpeed) + 2.f * Brake * FMath::Max(D - CurveWindow * SampleStepCm, 0.f));
				if (Allowed < Target)
				{
					Target = Allowed;
					bOutCurve = true;
				}
				Need(CurveSpeed, D - CurveWindow * SampleStepCm);
			}
		}
	}
	return Target;
}

bool UTrafficSubsystem::Advance(FTrafficAgent& A, const UTrafficLaneGraph& G, float DeltaTime)
{
	// Mirar adelante (curvas, máximas, fin del camino) cuesta: 5 veces por segundo alcanza (2,5 si está
	// lejos del jugador). Entre medio, la frenada pendiente se recalcula con la velocidad de ahora.
	A.ThinkTimer -= DeltaTime;
	if (A.ThinkTimer <= 0.f)
	{
		bool bCurve = false;
		A.CachedTarget = DesiredSpeed(A, G, bCurve, A.CachedBrake);
		A.ThinkTimer = A.LeaderTick == 0 ? 0.2f : 0.4f;
	}
	const float Target = A.CachedTarget;
	const float BrakeNeeded = A.CachedBrake;
	A.TargetSpeed = Target;
	// Acelerar o frenar con el modelo IDM (Intelligent Driver Model):
	//   aceleración = máx · [1 - (v / objetivo)^4 - (distancia deseada / distancia real)²]
	// La primera parte acelera fuerte lejos del objetivo y suave cerca ("ruta libre"); la segunda frena si
	// el de adelante está más cerca de lo que quiere: distancia deseada = mínima quieto + v · tiempo de
	// seguimiento + un extra si se le está acercando rápido.
	// Ejemplo: auto a 90 km/h (25 m/s) detrás de un camión a 80 (22,2 m/s) -> quiere 3 + 37,5 + 9 = ~50 m.
	const float AMax = A.Spec->MaxAccel * 100.f;
	const float Comfort = A.Spec->ComfortDecel * 100.f;
	const float Free = Target > 1.f ? 1.f - FMath::Pow(A.Speed / Target, 4.f) : -10.f;
	float Interaction = 0.f;
	if (A.LeaderGap >= 0.f)
	{
		const float Closing = A.Speed - A.LeaderSpeed;
		const float Desired = A.Spec->MinGapM * 100.f
			+ FMath::Max(0.f, A.Speed * A.Spec->TimeHeadway + A.Speed * Closing / (2.f * FMath::Sqrt(AMax * Comfort)));
		Interaction = FMath::Square(Desired / FMath::Max(A.LeaderGap, 10.f));
	}
	float Accel = AMax * (Free - Interaction);
	if (BrakeNeeded > 0.2f * Comfort)
	{
		Accel = FMath::Min(Accel, -BrakeNeeded);   // una curva o una máxima menor que se viene: frenar ya lo necesario
	}
	Accel = FMath::Clamp(Accel, -A.Spec->MaxDecel * 100.f, AMax);
	A.Speed = FMath::Max(0.f, A.Speed + Accel * DeltaTime);
	A.WaitTime = (A.Speed < 50.f && A.LeaderGap >= 0.f) ? A.WaitTime + DeltaTime : 0.f;
	float Move = A.Speed * DeltaTime;

	// Avanzar, pasando de carril a conector y de conector a carril las veces que haga falta.
	while (Move > 0.f)
	{
		if (A.Connector != INDEX_NONE)
		{
			const float Left = A.ConnLength - A.ConnS;
			if (Move < Left)
			{
				A.ConnS += Move;
				break;
			}
			Move -= Left;
			A.Lane = G.Connectors[A.Connector].ToLane;
			A.S = 0.f;
			A.Connector = INDEX_NONE;
			continue;
		}
		const float Left = G.GetLaneLength(A.Lane) - A.S;
		if (Move < Left)
		{
			A.S += Move;
			break;
		}
		ExtendPlan(A, G, 1);
		if (A.Plan.IsEmpty())
		{
			return false;   // fin del camino (borde de la región o sin salida): se saca
		}
		Move -= Left;
		A.Connector = A.Plan[0];
		A.Plan.RemoveAt(0);
		A.ConnS = 0.f;
		A.ConnLength = FMath::Max(G.GetConnectorLength(A.Connector), 1.f);
	}
	// Parado al final de una calle sin salida: se saca (en la T3 se encarga la aparición y desaparición).
	if (A.Connector == INDEX_NONE && A.Speed < 10.f && G.GetLaneLength(A.Lane) - A.S < 300.f)
	{
		ExtendPlan(A, G, 1);
		if (A.Plan.IsEmpty())
		{
			return false;
		}
	}
	return true;
}

void UTrafficSubsystem::BuildObstacles()
{
	Obstacles.Reset();
	// Los vehículos del tránsito: su caja (tamaño del tipo), donde quedaron el cuadro anterior.
	for (const FTrafficAgent& A : Agents)
	{
		if (const ATrafficVehicle* Actor = A.Actor.Get())
		{
			FObstacle& O = Obstacles.AddDefaulted_GetRef();
			const FVector Fwd = Actor->GetActorForwardVector();
			O.Center = Actor->GetActorLocation() + FVector(0.0, 0.0, A.Spec->SizeM.Z * 50.0);
			O.Forward = FVector2D(Fwd).GetSafeNormal();
			O.Half = FVector2D(A.Spec->SizeM.X, A.Spec->SizeM.Y) * 50.0;
			O.Velocity = Fwd * A.Speed;
			O.Radius = O.Half.Size();
			O.Agent = A.Id;
		}
	}
	// Todo lo "de verdad" que se mueve (Pawn): el camión del jugador, el acoplado y su tren delantero, el chofer
	// a pie, semis estacionados. Caja girada con el tamaño de sus partes (colisión y mallas).
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const APawn* Pawn = *It;
		const FBox Local = Pawn->CalculateComponentsBoundingBoxInLocalSpace(false, true);
		if (!Local.IsValid)
		{
			continue;
		}
		const FTransform T = Pawn->GetActorTransform();
		FObstacle& O = Obstacles.AddDefaulted_GetRef();
		const FVector Extent = Local.GetExtent() * T.GetScale3D();
		O.Center = T.TransformPosition(Local.GetCenter());
		O.Forward = FVector2D(T.GetUnitAxis(EAxis::X)).GetSafeNormal();
		O.Half = FVector2D(Extent.X, Extent.Y);
		O.Velocity = Pawn->GetVelocity();
		O.Radius = O.Half.Size();
	}
}

void UTrafficSubsystem::FindLeader(FTrafficAgent& A, int32 Self, const UTrafficLaneGraph& G, const FVector& Location,
	const FVector& Direction) const
{
	A.LeaderGap = -1.f;
	A.LeaderSpeed = 0.f;
	A.bLeaderIsPlayer = false;
	const float HalfLength = A.Spec->SizeM.X * 50.f;
	const float HalfWidth = A.Spec->SizeM.Y * 50.f + SideMarginCm;
	// Hasta dónde mira: 5 s de marcha + 30 m (entre 40 y 200 m). Ejemplo: a 100 km/h, 170 m.
	const float Look = FMath::Clamp(A.Speed * 5.f + 3000.f, 4000.f, 20000.f);
	const FVector2D Pos(Location);
	const FVector2D Fwd = FVector2D(Direction).GetSafeNormal();
	float Best = TNumericLimits<float>::Max();

	// ¿El vehículo, con el paragolpes delantero en el punto del camino a D (desde su centro), toca O?
	auto Touches = [&](const FObstacle& O, float D, FVector& OutDir) -> int32   // 1 sí, 0 no, -1 fin del camino
	{
		FVector P;
		if (!SampleAhead(A, G, D, P, OutDir))
		{
			return -1;
		}
		if (FMath::Abs(P.Z - O.Center.Z) > BridgeCm)
		{
			return 0;
		}
		const FVector2D Q = FVector2D(P) - FVector2D(O.Center);
		const FVector2D Right(-O.Forward.Y, O.Forward.X);
		const float DX = FMath::Max(FMath::Abs(FVector2D::DotProduct(Q, O.Forward)) - O.Half.X, 0.f);
		const float DY = FMath::Max(FMath::Abs(FVector2D::DotProduct(Q, Right)) - O.Half.Y, 0.f);
		return DX * DX + DY * DY <= HalfWidth * HalfWidth ? 1 : 0;
	};

	for (const FObstacle& O : Obstacles)
	{
		if (O.Agent == Self)
		{
			continue;
		}
		const FVector2D ToO = FVector2D(O.Center) - Pos;
		const float Dist = ToO.Size();
		if (Dist - O.Radius > Look + HalfLength || FVector2D::DotProduct(ToO, Fwd) < -O.Radius)
		{
			continue;   // lejos o atrás
		}
		// Recorre el camino cada 2 m solo cerca del obstáculo; al tocarlo, afina a ~25 cm.
		const float From = FMath::Max(0.f, Dist - O.Radius - HalfLength - 1000.f);
		const float To = FMath::Min(Look + HalfLength, Dist + O.Radius + 1000.f);
		for (float D = From; D <= To && D - HalfLength < Best; D += LeaderStepCm)
		{
			FVector PDir;
			const int32 Hit = Touches(O, D, PDir);
			if (Hit < 0)
			{
				break;
			}
			if (Hit == 0)
			{
				continue;
			}
			const FVector2D PD = FVector2D(PDir).GetSafeNormal();
			if (O.Agent != INDEX_NONE && FVector2D::DotProduct(PD, O.Forward) < 0.3f)
			{
				break;   // otro del tránsito que cruza o viene de frente: lo resuelven los cruces (T5)
			}
			float Lo = FMath::Max(D - LeaderStepCm, From), Hi = D;
			for (int32 K = 0; K < 3; ++K)
			{
				const float Mid = (Lo + Hi) * 0.5f;
				FVector MidDir;
				(Touches(O, Mid, MidDir) == 1 ? Hi : Lo) = Mid;
			}
			Best = Hi - HalfLength;
			A.LeaderGap = FMath::Max(Best, 0.f);
			A.LeaderSpeed = FMath::Max(0.f, static_cast<float>(FVector2D::DotProduct(FVector2D(O.Velocity), PD)));
			A.bLeaderIsPlayer = O.Agent == INDEX_NONE;
			break;
		}
	}
}

bool UTrafficSubsystem::AddAgent(int32 Graph, int32 Lane, float S, const UTrafficVehicleSpec* Spec)
{
	ATrafficNetwork* Net = GetNetwork();
	const UTrafficSettings* Settings = GetSettings();
	if (!Net || !Settings || !Spec || !Net->Graphs.IsValidIndex(Graph) || Agents.Num() >= Settings->MaxVehicles)
	{
		return false;
	}
	const UTrafficLaneGraph& G = *Net->Graphs[Graph];
	FTrafficAgent A;
	A.Id = NextId++;
	A.Graph = Graph;
	A.Lane = Lane;
	A.S = S;
	A.Spec = Spec;
	A.SpeedFactor = Random.FRandRange(Settings->DriverSpeedMin, Settings->DriverSpeedMax);
	bool bCurve = false;
	float Brake = 0.f;
	A.Speed = DesiredSpeed(A, G, bCurve, Brake);   // aparece ya andando
	FVector Dir;
	const FVector Location = G.GetLaneLocation(Lane, S, &Dir);
	// Reciclar un actor guardado (oculto) o crear uno nuevo.
	ATrafficVehicle* Actor = nullptr;
	while (!Actor && Pool.Num())
	{
		Actor = Pool.Pop();
	}
	if (Actor)
	{
		Actor->SetActorHiddenInGame(false);
		Actor->SetActorEnableCollision(true);
		Actor->MoveTo(Location, Dir);
	}
	else
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Actor = GetWorld()->SpawnActor<ATrafficVehicle>(ATrafficVehicle::StaticClass(), Location, Dir.Rotation(), Params);
		if (!Actor)
		{
			return false;
		}
	}
	Actor->Setup(Spec, Settings->TestMaterial);
	A.Actor = Actor;
	Agents.Add(MoveTemp(A));
	return true;
}

void UTrafficSubsystem::RemoveAgent(int32 Index)
{
	// El actor se guarda oculto y sin colisión para el próximo que aparezca (crear y destruir actores
	// andando causa tirones).
	if (ATrafficVehicle* Actor = Agents[Index].Actor.Get())
	{
		if (Pool.Num() < PoolMax)
		{
			Actor->SetActorHiddenInGame(true);
			Actor->SetActorEnableCollision(false);
			Pool.Add(Actor);
		}
		else
		{
			Actor->Destroy();
		}
	}
	Agents.RemoveAtSwap(Index);
}

void UTrafficSubsystem::ClearAll()
{
	while (Agents.Num())
	{
		RemoveAgent(Agents.Num() - 1);
	}
}

int32 UTrafficSubsystem::SpawnTestVehicles(FVector Center, int32 Count, float RadiusM)
{
	ATrafficNetwork* Net = GetNetwork();
	if (!Net)
	{
		UE_LOG(LogTemp, Warning, TEXT("Tránsito: el mapa no tiene red (TrafficNetwork)"));
		return 0;
	}
	// Carriles de la red principal que pasan cerca.
	TArray<TPair<int32, int32>> LaneOptions;
	TArray<int32> Near;
	for (int32 GI = 0; GI < Net->Graphs.Num(); ++GI)
	{
		const UTrafficLaneGraph* G = Net->Graphs[GI];
		if (!G)
		{
			continue;
		}
		G->FindSegmentsNear(Center, RadiusM * 100.f, Near);
		for (int32 Seg : Near)
		{
			for (int32 L : G->GetSegmentLanes(Seg))
			{
				if (G->Lanes[L].bMain)
				{
					LaneOptions.Add({GI, L});
				}
			}
		}
	}
	int32 Added = 0;
	for (int32 Try = 0; Try < Count * 20 && Added < Count && LaneOptions.Num(); ++Try)
	{
		const TPair<int32, int32> Pick = LaneOptions[Random.RandRange(0, LaneOptions.Num() - 1)];
		const UTrafficLaneGraph& G = *Net->Graphs[Pick.Key];
		const float S = Random.FRand() * G.GetLaneLength(Pick.Value);
		const FVector P = G.GetLaneLocation(Pick.Value, S);
		if (FVector::Dist2D(P, Center) > RadiusM * 100.f)
		{
			continue;
		}
		bool bFree = true;
		for (const FTrafficAgent& Other : Agents)
		{
			if (Other.Actor.IsValid() && FVector::Dist(Other.Actor->GetActorLocation(), P) < MinSpacingCm)
			{
				bFree = false;
				break;
			}
		}
		if (bFree && AddAgent(Pick.Key, Pick.Value, S, PickSpec(TEXT(""))))
		{
			++Added;
		}
	}
	UE_LOG(LogTemp, Log, TEXT("Tránsito: %d vehículos de prueba (hay %d)"), Added, Agents.Num());
	return Added;
}

int32 UTrafficSubsystem::SpawnAhead(FVector Location, FVector Forward, int32 Count, float DistanceM, const FString& TypeFilter)
{
	ATrafficNetwork* Net = GetNetwork();
	if (!Net)
	{
		return 0;
	}
	for (int32 GI = 0; GI < Net->Graphs.Num(); ++GI)
	{
		const UTrafficLaneGraph* G = Net->Graphs[GI];
		int32 Lane;
		float S;
		if (!G || !G->FindNearestLane(Location, Forward, 3000.f, Lane, S))
		{
			continue;
		}
		// Uno cada 40 m adelante, en el mismo carril (si el carril se termina, sigue por el más derecho).
		int32 Added = 0;
		S += DistanceM * 100.f;
		for (int32 K = 0; K < Count; ++K)
		{
			while (S > G->GetLaneLength(Lane) && G->Lanes[Lane].Next.Num())
			{
				S -= G->GetLaneLength(Lane);
				Lane = G->Connectors[G->Lanes[Lane].Next[0]].ToLane;
			}
			if (S <= G->GetLaneLength(Lane) && AddAgent(GI, Lane, S, PickSpec(TypeFilter)))
			{
				++Added;
			}
			S += MinSpacingCm;
		}
		UE_LOG(LogTemp, Log, TEXT("Tránsito: %d adelante (hay %d)"), Added, Agents.Num());
		return Added;
	}
	UE_LOG(LogTemp, Warning, TEXT("Tránsito: no hay un carril a menos de 30 m"));
	return 0;
}

bool UTrafficSubsystem::GetLanePointAhead(FVector Location, FVector Forward, float DistanceM, FVector& OutLocation, FRotator& OutRotation)
{
	ATrafficNetwork* Net = GetNetwork();
	if (!Net)
	{
		return false;
	}
	for (const UTrafficLaneGraph* G : Net->Graphs)
	{
		int32 Lane;
		float S;
		if (G && G->FindNearestLane(Location, Forward, 3000.f, Lane, S))
		{
			S += DistanceM * 100.f;
			while (S > G->GetLaneLength(Lane) && G->Lanes[Lane].Next.Num())
			{
				S -= G->GetLaneLength(Lane);
				Lane = G->Connectors[G->Lanes[Lane].Next[0]].ToLane;
			}
			FVector Dir;
			OutLocation = G->GetLaneLocation(Lane, S, &Dir);
			OutRotation = Dir.Rotation();
			return true;
		}
	}
	return false;
}

void UTrafficSubsystem::SetTestFocus(FVector Location, FVector Forward)
{
	bTestFocus = true;
	TestFocus = Location;
	TestForward = Forward.GetSafeNormal2D();
}

bool UTrafficSubsystem::GetFocus(FVector& OutLocation, FVector& OutForward) const
{
	if (bTestFocus)
	{
		OutLocation = TestFocus;
		OutForward = TestForward;
		return true;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return false;
	}
	OutLocation = Pawn->GetActorLocation();
	// Hacia donde mira la cámara (la de la cabina o la de afuera), no hacia donde apunta el camión.
	OutForward = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraRotation().Vector() : Pawn->GetActorForwardVector();
	return true;
}

const UTrafficVehicleSpec* UTrafficSubsystem::PickSpecFor(const FTrafficSegment& Seg) const
{
	const ATrafficNetwork* Net = Network.Get();
	const UTrafficSettings* Settings = Net ? Net->Settings.Get() : nullptr;
	if (!Settings)
	{
		return nullptr;
	}
	const bool bTown = Seg.Category == ETrafficRoadCategory::RouteUrban || Seg.Category == ETrafficRoadCategory::UrbanAvenue
		|| Seg.Category == ETrafficRoadCategory::UrbanStreet;
	const float* TruckFactor = Settings->RouteTruckFactor.Find(Seg.Ref);
	auto WeightOf = [&](const UTrafficVehicleSpec* Spec)
	{
		float W = bTown ? Spec->WeightTown : Spec->Weight;
		if (!bTown && TruckFactor && Spec->Kind == ETrafficVehicleKind::Truck)
		{
			W *= *TruckFactor;   // Ejemplo: en la RN 8, el doble de camiones
		}
		return W;
	};
	float Total = 0.f;
	for (const UTrafficVehicleSpec* Spec : Settings->Vehicles)
	{
		Total += Spec ? WeightOf(Spec) : 0.f;
	}
	float Roll = Random.FRand() * Total;
	for (const UTrafficVehicleSpec* Spec : Settings->Vehicles)
	{
		if (Spec && (Roll -= WeightOf(Spec)) <= 0.f)
		{
			return Spec;
		}
	}
	return nullptr;
}

void UTrafficSubsystem::RefreshCandidates(const FVector& Focus)
{
	Candidates.Reset();
	CandidateTotal = 0.f;
	CandidateCenter = Focus;
	CandidateTime = GetWorld()->GetTimeSeconds();
	const ATrafficNetwork* Net = Network.Get();
	const UTrafficSettings* Settings = Net ? Net->Settings.Get() : nullptr;
	if (!Settings)
	{
		return;
	}
	const float Radius = Settings->SpawnMaxM * 100.f;
	TArray<int32> Near;
	for (int32 GI = 0; GI < Net->Graphs.Num(); ++GI)
	{
		const UTrafficLaneGraph* G = Net->Graphs[GI];
		if (!G)
		{
			continue;
		}
		G->FindSegmentsNear(Focus, Radius, Near);
		for (int32 SegIndex : Near)
		{
			const FTrafficSegment& Seg = G->Segments[SegIndex];
			const float* Density = Settings->DensityPerKm.Find(Seg.Category);
			if (!Density || *Density <= 0.f || Seg.Points.IsEmpty())
			{
				continue;
			}
			// Parte del tramo que queda dentro del círculo (por sus puntos, cada 20 m como mucho).
			int32 Inside = 0;
			for (const FVector& P : Seg.Points)
			{
				Inside += FVector::DistSquared2D(P, Focus) < Radius * Radius ? 1 : 0;
			}
			const float* RouteMult = Settings->RouteDensity.Find(Seg.Ref);
			const float PerLane = Seg.Length() / 100000.f * Inside / Seg.Points.Num() * *Density * (RouteMult ? *RouteMult : 1.f);
			for (int32 L : G->GetSegmentLanes(SegIndex))
			{
				if (G->Lanes[L].bMain && PerLane > 0.f)
				{
					Candidates.Add({GI, L, PerLane});
					CandidateTotal += PerLane;
				}
			}
		}
	}
}

void UTrafficSubsystem::UpdatePopulation(const FVector& Focus, const FVector& Forward)
{
	ATrafficNetwork* Net = GetNetwork();
	const UTrafficSettings* Settings = GetSettings();
	if (!Net || !Settings)
	{
		return;
	}
	// 1. Los que quedaron lejos se van (y los que salieron del mapa ya se fueron solos).
	const float Despawn = Settings->DespawnM * 100.f;
	for (int32 I = Agents.Num() - 1; I >= 0; --I)
	{
		const ATrafficVehicle* Actor = Agents[I].Actor.Get();
		if (Actor && FVector::DistSquared2D(Actor->GetActorLocation(), Focus) > Despawn * Despawn)
		{
			RemoveAgent(I);
			++StatDespawned;
		}
	}
	// 2. ¿Cuántos tendría que haber? Lo que piden los carriles cercanos x la hora del reloj.
	if (FVector::Dist2D(Focus, CandidateCenter) > 20000.f || GetWorld()->GetTimeSeconds() - CandidateTime > 5.0)
	{
		RefreshCandidates(Focus);
	}
	float HourFactor = 1.f;
	if (const ADayNightCycle* Clock = ADayNightCycle::Get(GetWorld()); Clock && Settings->HourFactor.Num() == 24)
	{
		HourFactor = Settings->HourFactor[FMath::Clamp(FMath::FloorToInt32(Clock->GetHour()), 0, 23)];
	}
	const float SpawnMin = Settings->SpawnMinM * 100.f, SpawnMax = Settings->SpawnMaxM * 100.f;
	const float VisibleMin = Settings->VisibleSpawnMinM * 100.f;
	StatTarget = CandidateTotal * HourFactor;
	StatNear = 0;
	for (const FTrafficAgent& A : Agents)
	{
		StatNear += A.Actor.IsValid() && FVector::DistSquared2D(A.Actor->GetActorLocation(), Focus) < SpawnMax * SpawnMax ? 1 : 0;
	}
	// 2b. Sobran (bajó la hora, o se entró a una zona con menos tránsito): se va de a uno alguno que no se
	//     ve (atrás o lejos), puesto por la aparición automática.
	if (StatNear > StatTarget * 1.25f + 2.f)
	{
		const FVector2D Fwd2 = FVector2D(Forward).GetSafeNormal();
		for (int32 I = Agents.Num() - 1; I >= 0; --I)
		{
			const ATrafficVehicle* Actor = Agents[I].Actor.Get();
			if (!Agents[I].bAuto || !Actor)
			{
				continue;
			}
			const FVector To = Actor->GetActorLocation() - Focus;
			const bool bAhead = FVector2D::DotProduct(FVector2D(To).GetSafeNormal(), Fwd2) > 0.2f;
			if (To.Size2D() > SpawnMin && (!bAhead || To.Size2D() > VisibleMin))
			{
				RemoveAgent(I);
				++StatDespawned;
				--StatNear;
				break;
			}
		}
	}
	// 3. Faltan: aparecen de a poco (hasta 2 por vez), en un carril sorteado por su peso, en el anillo de
	//    500 m a 1,8 km, nunca a la vista (adelante, no más cerca de 1,3 km) ni encima de otro.
	const FVector2D Fwd = FVector2D(Forward).GetSafeNormal();
	int32 Added = 0;
	for (int32 Try = 0; Try < 8 && Added < 2 && StatNear < StatTarget && Agents.Num() < Settings->MaxVehicles
		&& CandidateTotal > 0.f; ++Try)
	{
		float Roll = Random.FRand() * CandidateTotal;
		const FCandidate* Pick = &Candidates.Last();
		for (const FCandidate& C : Candidates)
		{
			if ((Roll -= C.Weight) <= 0.f)
			{
				Pick = &C;
				break;
			}
		}
		const UTrafficLaneGraph& G = *Net->Graphs[Pick->Graph];
		const float S = Random.FRand() * G.GetLaneLength(Pick->Lane);
		const FVector P = G.GetLaneLocation(Pick->Lane, S);
		const float Dist = FVector::Dist2D(P, Focus);
		if (Dist < SpawnMin || Dist > SpawnMax)
		{
			continue;
		}
		const bool bAhead = FVector2D::DotProduct(FVector2D(P - Focus).GetSafeNormal(), Fwd) > 0.2f;
		if (bAhead && Dist < VisibleMin)
		{
			continue;   // se vería aparecer
		}
		bool bClear = true;
		for (const FObstacle& O : Obstacles)
		{
			if (FVector::DistSquared(O.Center, P) < FMath::Square(SpawnClearCm + O.Radius))
			{
				bClear = false;
				break;
			}
		}
		if (!bClear || !AddAgent(Pick->Graph, Pick->Lane, S, PickSpecFor(G.Segments[G.Lanes[Pick->Lane].Segment])))
		{
			continue;
		}
		Agents.Last().bAuto = true;
		++Added;
		++StatNear;
		StatMinSpawnDist = StatSpawned == 0 ? Dist : FMath::Min(StatMinSpawnDist, Dist);
		++StatSpawned;
		StatInView += (bAhead && Dist < VisibleMin) ? 1 : 0;
	}
}

FString UTrafficSubsystem::GetStats() const
{
	return FString::Printf(TEXT("objetivo %.1f, cerca %d, en total %d, aparecieron %d (más cerca %.0f m, a la vista %d), se fueron %d, guardados %d, tiempo %.2f ms por cuadro"),
		StatTarget, StatNear, Agents.Num(), StatSpawned, StatMinSpawnDist / 100.f, StatInView, StatDespawned, Pool.Num(), StatTickMs);
}

FString UTrafficSubsystem::GetReport() const
{
	TArray<FString> Lines;
	const ATrafficNetwork* Net = Network.Get();
	for (const FTrafficAgent& A : Agents)
	{
		if (!Net || !Net->Graphs.IsValidIndex(A.Graph))
		{
			continue;
		}
		const UTrafficLaneGraph& G = *Net->Graphs[A.Graph];
		const int32 Lane = A.Connector != INDEX_NONE ? G.Connectors[A.Connector].ToLane : A.Lane;
		const FTrafficSegment& Seg = G.Segments[G.Lanes[Lane].Segment];
		Lines.Add(FString::Printf(TEXT("%d %s %s %s %s límite %.0f objetivo %.0f va a %.0f km/h%s"), A.Id, *A.Spec->GetName(),
			*StaticEnum<ETrafficRoadCategory>()->GetNameStringByValue(static_cast<int64>(Seg.Category)),
			*Seg.Ref.ToString(), *Seg.RoadClass.ToString(), SpeedLimit(A, G, Lane) * 0.036f, A.TargetSpeed * 0.036f,
			A.Speed * 0.036f, A.Connector != INDEX_NONE ? TEXT(" (en un cruce)") : TEXT(""))
			+ (A.LeaderGap >= 0.f ? FString::Printf(TEXT(" hueco %.1f m%s"), A.LeaderGap / 100.f, A.bLeaderIsPlayer ? TEXT(" (jugador)") : TEXT(""))
				: FString()));
	}
	return FString::Join(Lines, TEXT("\n"));
}

void UTrafficSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	ATrafficNetwork* Net = GetNetwork();
	if (!Net)
	{
		return;
	}
	const double StartTime = FPlatformTime::Seconds();
	DeltaTime = FMath::Min(DeltaTime, 0.1f);
	if (!bLimitsReady)
	{
		CacheLimits();
	}
	FVector Focus, FocusForward;
	const bool bHasFocus = GetFocus(Focus, FocusForward);
	BuildObstacles();
	// Aparecer y desaparecer (T3), cada 0,25 s. Apagado: se van los que puso la aparición automática.
	if (CVarTraffic.GetValueOnGameThread() > 0)
	{
		PopulationTimer += DeltaTime;
		if (PopulationTimer >= PopulationStepS && bHasFocus)
		{
			PopulationTimer = 0.f;
			UpdatePopulation(Focus, FocusForward);
		}
	}
	else
	{
		for (int32 I = Agents.Num() - 1; I >= 0; --I)
		{
			if (Agents[I].bAuto)
			{
				RemoveAgent(I);
			}
		}
	}
	static IConsoleVariable* DebugVar = IConsoleManager::Get().FindConsoleVariable(TEXT("ArgenTruck.TransitoDebug"));
	const bool bDebug = DebugVar && DebugVar->GetInt() > 0;
	for (int32 I = Agents.Num() - 1; I >= 0; --I)
	{
		FTrafficAgent& A = Agents[I];
		if (!Net->Graphs.IsValidIndex(A.Graph) || !Net->Graphs[A.Graph] || !A.Actor.IsValid())
		{
			RemoveAgent(I);
			continue;
		}
		const UTrafficLaneGraph& G = *Net->Graphs[A.Graph];
		// Buscar al de adelante: cada cuadro cerca del jugador (a menos de 600 m); lejos, cada 3 cuadros.
		const bool bNear = !bHasFocus || FVector::DistSquared2D(A.Actor->GetActorLocation(), Focus) < FMath::Square(60000.f);
		A.LeaderTick = bNear ? 0 : static_cast<uint8>((A.LeaderTick % 3) + 1);
		if (A.LeaderTick <= 1)
		{
			FVector Dir;
			const FVector Here = A.Connector != INDEX_NONE ? G.GetConnectorLocation(A.Connector, A.ConnS / A.ConnLength, &Dir)
				: G.GetLaneLocation(A.Lane, A.S, &Dir);
			FindLeader(A, A.Id, G, Here, Dir);
		}
		if (!Advance(A, G, DeltaTime))
		{
			RemoveAgent(I);
			continue;
		}
		FVector Dir;
		const FVector Location = A.Connector != INDEX_NONE ? G.GetConnectorLocation(A.Connector, A.ConnS / A.ConnLength, &Dir)
			: G.GetLaneLocation(A.Lane, A.S, &Dir);
		A.Actor->MoveTo(Location, Dir, A.Speed * DeltaTime);
		if (bDebug)
		{
			FString Text = FString::Printf(TEXT("%.0f / %.0f km/h"), A.Speed * 0.036f, A.TargetSpeed * 0.036f);
			if (A.LeaderGap >= 0.f)
			{
				Text += FString::Printf(TEXT("\n%.0f m%s"), A.LeaderGap / 100.f, A.bLeaderIsPlayer ? TEXT(" (vos)") : TEXT(""));
			}
			if (A.WaitTime > 1.f)
			{
				Text += FString::Printf(TEXT("\nesperando %.0f s"), A.WaitTime);
			}
			DrawDebugString(GetWorld(), Location + FVector(0.0, 0.0, A.Spec->SizeM.Z * 100.0 + 150.0), Text, nullptr,
				A.LeaderGap >= 0.f ? FColor::Yellow : FColor::White, 0.f, true);
		}
	}
	// Cuánto tarda el tránsito por cuadro (promedio suave, para pruebas).
	StatTickMs = StatTickMs * 0.95 + (FPlatformTime::Seconds() - StartTime) * 1000.0 * 0.05;
	static double LastLog = 0.0;
	if (CVarTrafficLog.GetValueOnGameThread() > 0 && FPlatformTime::Seconds() - LastLog > 5.0)
	{
		LastLog = FPlatformTime::Seconds();
		UE_LOG(LogTemp, Log, TEXT("TRANSITOLOG %s"), *GetStats());
	}
}

// --- Comandos de consola (jugando) -----------------------------------------------------------------
namespace
{
	/** El mundo que se está jugando (Play en el editor o juego), aunque el comando venga del editor. */
	UWorld* FindGameWorld(UWorld* World)
	{
		if (World && World->IsGameWorld())
		{
			return World;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (Context.World() && Context.World()->IsGameWorld())
			{
				return Context.World();
			}
		}
		return nullptr;
	}

	/** Dónde está el jugador y hacia dónde mira (el camión si está manejando). */
	bool PlayerView(UWorld* World, FVector& OutLocation, FVector& OutForward)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		if (!Pawn)
		{
			return false;
		}
		OutLocation = Pawn->GetActorLocation();
		OutForward = Pawn->GetActorForwardVector();
		return true;
	}

	FAutoConsoleCommandWithWorldAndArgs GTrafficAhead(
		TEXT("ArgenTruck.TransitoAca"),
		TEXT("Pone vehículos del tránsito adelante tuyo, en tu carril (uno cada 40 m). Ejemplo: ArgenTruck.TransitoAca 3 Truck"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* InWorld)
		{
			UWorld* World = FindGameWorld(InWorld);
			UTrafficSubsystem* Traffic = UTrafficSubsystem::Get(World);
			FVector Location, Forward;
			if (!Traffic || !PlayerView(World, Location, Forward))
			{
				UE_LOG(LogTemp, Warning, TEXT("Uso (jugando): ArgenTruck.TransitoAca [cantidad] [tipo]"));
				return;
			}
			const int32 Count = Args.Num() > 0 ? FMath::Max(1, FCString::Atoi(*Args[0])) : 1;
			Traffic->SpawnAhead(Location, Forward, Count, 60.f, Args.Num() > 1 ? Args[1] : FString());
		}));

	FAutoConsoleCommandWithWorldAndArgs GTrafficTest(
		TEXT("ArgenTruck.TransitoPrueba"),
		TEXT("Pone vehículos del tránsito al azar alrededor tuyo (hasta 500 m). Ejemplo: ArgenTruck.TransitoPrueba 20"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* InWorld)
		{
			UWorld* World = FindGameWorld(InWorld);
			UTrafficSubsystem* Traffic = UTrafficSubsystem::Get(World);
			FVector Location, Forward;
			if (!Traffic || !PlayerView(World, Location, Forward))
			{
				UE_LOG(LogTemp, Warning, TEXT("Uso (jugando): ArgenTruck.TransitoPrueba [cantidad]"));
				return;
			}
			Traffic->SpawnTestVehicles(Location, Args.Num() > 0 ? FMath::Max(1, FCString::Atoi(*Args[0])) : 10, 500.f);
		}));

	FAutoConsoleCommandWithWorld GTrafficClear(
		TEXT("ArgenTruck.TransitoBorrar"),
		TEXT("Saca todos los vehículos del tránsito."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* InWorld)
		{
			if (UTrafficSubsystem* Traffic = UTrafficSubsystem::Get(FindGameWorld(InWorld)))
			{
				Traffic->ClearAll();
			}
		}));

	FAutoConsoleCommandWithWorld GTrafficInfo(
		TEXT("ArgenTruck.TransitoInfo"),
		TEXT("Escribe en el log cada vehículo del tránsito: vía, límite, objetivo y velocidad."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* InWorld)
		{
			if (const UTrafficSubsystem* Traffic = UTrafficSubsystem::Get(FindGameWorld(InWorld)))
			{
				UE_LOG(LogTemp, Log, TEXT("Tránsito (%d):\n%s"), Traffic->GetVehicleCount(), *Traffic->GetReport());
			}
		}));
}
