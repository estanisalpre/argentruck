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
	constexpr float ApproachCm = 6000.f;      // a 60 m de un cruce empieza a decidir
	constexpr float WatchCm = 20000.f;        // los que vienen a menos de 200 m cuentan para los demás
	constexpr float YieldWindowS = 5.f;       // cede a quien tiene prioridad y llega en menos de 5 s
	constexpr float DeadlockS = 4.f;          // esperando más que esto, ya no cede "al de la derecha"
	constexpr float UrbanCrossKmh = 30.f;     // art. 51: encrucijada urbana sin semáforo
	constexpr float YieldEntryKmh = 25.f;     // el que cede llega despacio, para mirar
	constexpr float BigSpeed = 1e9f;

	TAutoConsoleVariable<int32> CVarTrafficJunctions(
		TEXT("ArgenTruck.TransitoCruces"), 1,
		TEXT("Reglas de los cruces (ceder el paso, prioridad): 1 = sí (normal), 0 = no (para comparar en pruebas)."));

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
	const float Target = FMath::Min(A.CachedTarget, A.JunctionCap);   // el cruce que viene puede pedir menos
	const float BrakeNeeded = FMath::Max(A.CachedBrake, A.JunctionBrake);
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
	A.LeaderId = INDEX_NONE;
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
			A.LeaderId = O.Agent;
			break;
		}
	}
}

void UTrafficSubsystem::BuildJunctionUsers()
{
	JunctionUsers.Reset();
	const ATrafficNetwork* Net = Network.Get();
	if (!Net)
	{
		return;
	}
	for (const FTrafficAgent& A : Agents)
	{
		if (!Net->Graphs.IsValidIndex(A.Graph) || !Net->Graphs[A.Graph])
		{
			continue;
		}
		const UTrafficLaneGraph& G = *Net->Graphs[A.Graph];
		int32 C = INDEX_NONE;
		float Eta = 0.f;
		bool bInside = false;
		if (A.Connector != INDEX_NONE)
		{
			C = A.Connector;
			bInside = true;
		}
		else if (A.Plan.Num())
		{
			C = A.Plan[0];
			const float D = G.GetLaneLength(A.Lane) - A.S;
			if (D > WatchCm)
			{
				continue;
			}
			Eta = D / FMath::Max(A.Speed, 100.f);
			bInside = A.CommitConnector == C;
		}
		if (C == INDEX_NONE || G.Connectors[C].Junction == INDEX_NONE)
		{
			continue;
		}
		const FTrafficConnector& Conn = G.Connectors[C];
		JunctionUsers.FindOrAdd(FIntPoint(A.Graph, Conn.Junction)).Add(
			{A.Id, C, bInside ? 0.f : Eta, bInside, A.bYielding, Conn.Priority, Conn.Turn, G.ConnectorHeadingDeg(C)});
	}
}

void UTrafficSubsystem::JunctionDecision(FTrafficAgent& A, int32 GraphIndex, const UTrafficLaneGraph& G, float DeltaTime)
{
	A.JunctionCap = BigSpeed;
	A.JunctionBrake = 0.f;
	A.bYielding = false;
	if (CVarTrafficJunctions.GetValueOnGameThread() <= 0 || A.Connector != INDEX_NONE || A.Plan.IsEmpty())
	{
		A.JunctionWait = 0.f;
		return;   // ya está cruzando (o no hay cruce adelante)
	}
	const int32 C = A.Plan[0];
	if (A.CommitConnector != INDEX_NONE && A.CommitConnector != C)
	{
		A.CommitConnector = INDEX_NONE;   // ese cruce ya quedó atrás
	}
	const FTrafficConnector& Conn = G.Connectors[C];
	if (Conn.Junction == INDEX_NONE)
	{
		return;
	}
	const FTrafficJunction& J = G.Junctions[Conn.Junction];
	const float D = G.GetLaneLength(A.Lane) - A.S;   // del centro del vehículo a la entrada del cruce
	if ((J.Kind != ETrafficJunctionKind::Cross && J.Kind != ETrafficJunctionKind::Roundabout) || D > ApproachCm)
	{
		return;
	}
	const float HalfLength = A.Spec->SizeM.X * 50.f;
	const float Comfort = A.Spec->ComfortDecel * 100.f;

	// 1. Velocidad para entrar: en un pueblo, 30 (cruce sin semáforo, art. 51); si cede el paso, 25.
	// Ejemplo: viene a 60 por una avenida, a 40 m del cruce -> ya empieza a frenar para entrar a 30.
	float Entry = BigSpeed;
	const ETrafficRoadCategory Cat = G.Segments[G.Lanes[A.Lane].Segment].Category;
	if (Cat == ETrafficRoadCategory::UrbanStreet || Cat == ETrafficRoadCategory::UrbanAvenue || Cat == ETrafficRoadCategory::RouteUrban)
	{
		Entry = UrbanCrossKmh / 3.6f * 100.f;
	}
	if (Conn.Priority != ETrafficPriority::Major)
	{
		Entry = FMath::Min(Entry, YieldEntryKmh / 3.6f * 100.f);
	}
	if (Entry < BigSpeed)
	{
		const float ToEntry = FMath::Max(D - HalfLength, 0.f);
		A.JunctionCap = FMath::Sqrt(FMath::Square(Entry) + 2.f * Comfort * ToEntry);
		if (A.Speed > Entry)
		{
			A.JunctionBrake = (FMath::Square(A.Speed) - FMath::Square(Entry)) / (2.f * FMath::Max(ToEntry, 100.f));
		}
	}
	// ¿Hay alguien adelante antes de la línea (es el segundo de la fila) o a la salida, sin lugar para él?
	// "No bloquear el cruce": entra solo si al otro lado le queda lugar para todo su largo.
	// Ejemplo: auto de 4,3 m, curva de 12 m y el de adelante parado a 14 m -> no entra, espera en la línea.
	const float ToLine = FMath::Max(D - HalfLength, 0.f);
	const float Room = ToLine + G.GetConnectorLength(C) + A.Spec->SizeM.X * 100.f + 300.f;
	const bool bQueued = A.LeaderGap >= 0.f && A.LeaderGap < ToLine;
	const bool bNoExitRoom = A.LeaderGap >= 0.f && A.LeaderGap < Room && A.LeaderSpeed < 200.f;
	if (A.CommitConnector == C)
	{
		// Ya decidió cruzar: no se frena en el medio... salvo que esté parado sin haber entrado (quedó
		// detrás de alguien): ahí suelta el compromiso, si no los demás lo esperan para siempre.
		if (A.Speed < 50.f && A.WaitTime > 3.f)
		{
			A.CommitConnector = INDEX_NONE;
		}
		else
		{
			return;
		}
	}

	// 2. ¿Alguien que se pisa con su camino está adentro, o llega con prioridad?
	auto Rank = [](ETrafficPriority P) { return P == ETrafficPriority::Major ? 2 : P == ETrafficPriority::Right ? 1 : 0; };
	const float MyHeading = G.ConnectorHeadingDeg(C);
	auto HasPriority = [&](const FJunctionUser& U)
	{
		if (Rank(U.Priority) != Rank(Conn.Priority))
		{
			return Rank(U.Priority) > Rank(Conn.Priority);   // la ruta sobre la calle
		}
		if (Conn.Priority == ETrafficPriority::Major)
		{
			return Conn.Turn == 2 && U.Turn != 2;   // el que dobla a la izquierda cede al que viene de frente
		}
		if (A.JunctionWait > DeadlockS)
		{
			return false;   // se esperan en ronda: pasa el que más esperó
		}
		// Entre iguales, el que viene por la derecha: su rumbo es el mío + 90° (va hacia mi izquierda).
		const float Rel = FRotator::NormalizeAxis(U.HeadingDeg - MyHeading);
		return Rel > 45.f && Rel < 135.f;
	};
	bool bYield = false;
	if (const TArray<FJunctionUser>* Users = JunctionUsers.Find(FIntPoint(GraphIndex, Conn.Junction)))
	{
		for (const FJunctionUser& U : *Users)
		{
			if (U.AgentId == A.Id || !G.ConnectorsConflict(C, U.Connector))
			{
				continue;
			}
			if (U.bInside || (!U.bYielding && U.Eta < YieldWindowS && HasPriority(U)))
			{
				bYield = true;
				A.BlockedBy = FString::Printf(TEXT("#%d %s conector %d (%.1f s)"), U.AgentId, U.bInside ? TEXT("adentro") : TEXT("con prioridad"),
					U.Connector, U.Eta);
				A.BlockedById = U.AgentId;
				break;
			}
		}
	}
	// 3. El jugador (o cualquier cosa de verdad) en el cruce o llegando: el que no tiene paso lo espera.
	if (!bYield && Conn.Priority != ETrafficPriority::Major)
	{
		for (const FObstacle& O : Obstacles)
		{
			if (O.Agent != INDEX_NONE)
			{
				continue;
			}
			const FVector ToJ = J.Location - O.Center;
			const float Dist = ToJ.Size2D();
			const float Closing = FVector2D::DotProduct(FVector2D(O.Velocity), FVector2D(ToJ).GetSafeNormal());
			if (Dist < 1500.f + O.Radius || (Closing > 300.f && Dist / Closing < YieldWindowS && Dist < 15000.f))
			{
				bYield = true;
				A.BlockedBy = TEXT("algo de verdad (jugador)");
				break;
			}
		}
	}
	if (bYield)
	{
		// Cede: línea de pare en la punta de su carril (para el modelo de seguir, es "alguien parado ahí").
		A.bYielding = true;
		A.JunctionWait += DeltaTime;
		const float StopGap = FMath::Max(D - HalfLength - 150.f, 0.f);
		if (A.LeaderGap < 0.f || StopGap < A.LeaderGap)
		{
			A.LeaderGap = StopGap;
			A.LeaderSpeed = 0.f;
			A.bLeaderIsPlayer = false;
		}
		return;
	}
	A.JunctionWait = 0.f;
	// 4. Libre: se compromete cuando ya no le daría para frenar cómodo (o está por entrar), si es el primero
	//    de la fila y del otro lado hay lugar.
	const float StopDistance = FMath::Square(A.Speed) / (2.f * Comfort);
	if (bNoExitRoom && !bQueued)
	{
		// Sin lugar a la salida: espera en la línea (no es "ceder el paso": no frena a los demás).
		const float StopGap = FMath::Max(ToLine - 150.f, 0.f);
		if (StopGap < A.LeaderGap)
		{
			A.LeaderGap = StopGap;
			A.LeaderSpeed = 0.f;
			A.bLeaderIsPlayer = false;
		}
		return;
	}
	if (!bQueued && D - HalfLength <= StopDistance + 500.f)
	{
		A.CommitConnector = C;
		// Anotarlo YA: si otro decide en este mismo cuadro, tiene que verlo adentro (si no, entran los dos).
		JunctionUsers.FindOrAdd(FIntPoint(GraphIndex, Conn.Junction)).Add(
			{A.Id, C, 0.f, true, false, Conn.Priority, Conn.Turn, MyHeading});
	}
}

namespace
{
	/** Estado de un vehículo en una línea (para pruebas). Ejemplo: "#12 carril 840 s 56 0 km/h hueco 3.0 cede". */
	FString DescribeAgent(const FTrafficAgent& A)
	{
		return FString::Printf(TEXT("#%d %s %d s %.0f %.0f km/h hueco %.1f%s%s%s"), A.Id,
			A.Connector != INDEX_NONE ? TEXT("conector") : TEXT("carril"), A.Connector != INDEX_NONE ? A.Connector : A.Lane,
			A.Connector != INDEX_NONE ? A.ConnS / 100.f : A.S / 100.f, A.Speed * 0.036f, A.LeaderGap / 100.f,
			A.bYielding ? TEXT(" cede") : TEXT(""), A.CommitConnector != INDEX_NONE ? TEXT(" comprometido") : TEXT(""),
			A.Plan.Num() ? *FString::Printf(TEXT(" sigue por %d"), A.Plan[0]) : TEXT(""));
	}
}

FString UTrafficSubsystem::GetOverlapReport() const
{
	TArray<FString> Lines;
	CountOverlaps(&Lines);
	return FString::Join(Lines, TEXT("\n"));
}

int32 UTrafficSubsystem::CountOverlaps(TArray<FString>* OutLines) const
{
	// Dos cajas giradas (vistas desde arriba) se tocan si no hay un eje que las separe (los 4 ejes de las dos).
	struct FBox2 { FVector2D C, X, Y; FVector2D H; float Z; const FTrafficAgent* A; };
	TArray<FBox2> Boxes;
	for (const FTrafficAgent& A : Agents)
	{
		if (const ATrafficVehicle* Actor = A.Actor.Get())
		{
			const FVector2D X = FVector2D(Actor->GetActorForwardVector()).GetSafeNormal();
			Boxes.Add({FVector2D(Actor->GetActorLocation()), X, FVector2D(-X.Y, X.X),
				FVector2D(A.Spec->SizeM.X, A.Spec->SizeM.Y) * 50.0 * 0.9, static_cast<float>(Actor->GetActorLocation().Z), &A});
		}
	}

	auto Project = [](const FBox2& B, const FVector2D& Axis)
	{
		return FMath::Abs(FVector2D::DotProduct(B.X, Axis)) * B.H.X + FMath::Abs(FVector2D::DotProduct(B.Y, Axis)) * B.H.Y;
	};
	int32 Count = 0;
	for (int32 I = 0; I < Boxes.Num(); ++I)
	{
		for (int32 K = I + 1; K < Boxes.Num(); ++K)
		{
			const FBox2& P = Boxes[I];
			const FBox2& Q = Boxes[K];
			if (FMath::Abs(P.Z - Q.Z) > 300.f || FVector2D::Distance(P.C, Q.C) > P.H.Size() + Q.H.Size())
			{
				continue;
			}
			bool bSeparated = false;
			for (const FVector2D& Axis : {P.X, P.Y, Q.X, Q.Y})
			{
				if (FMath::Abs(FVector2D::DotProduct(Q.C - P.C, Axis)) > Project(P, Axis) + Project(Q, Axis))
				{
					bSeparated = true;
					break;
				}
			}
			if (!bSeparated)
			{
				++Count;
				if (OutLines)
				{
					OutLines->Add(DescribeAgent(*P.A) + TEXT("  <->  ") + DescribeAgent(*Q.A));
				}
			}
		}
	}
	return Count;
}

FString UTrafficSubsystem::GetStuckReport(float Seconds) const
{
	TArray<FString> Lines;
	for (const FTrafficAgent& A : Agents)
	{
		if (A.Connector != INDEX_NONE && A.Speed < 50.f && A.WaitTime > 5.f)
		{
			Lines.Add(TEXT("(parado DENTRO del cruce) ") + DescribeAgent(A) + FString::Printf(TEXT(" espera %.0f s detrás de #%d a %.1f m%s"),
				A.WaitTime, A.LeaderId, A.LeaderGap / 100.f, A.bLeaderIsPlayer ? TEXT(" (algo de verdad)") : TEXT("")));
		}
		if (A.CommitConnector != INDEX_NONE && A.Connector == INDEX_NONE && A.Speed < 50.f)
		{
			Lines.Add(TEXT("(comprometido y parado) ") + DescribeAgent(A) + FString::Printf(TEXT(" espera %.0f s, adelante a %.1f m%s"),
				A.WaitTime, A.LeaderGap / 100.f, A.bLeaderIsPlayer ? TEXT(" (algo de verdad)") : TEXT("")));
		}
		if (A.WaitTime > Seconds || A.JunctionWait > Seconds)
		{
			Lines.Add(DescribeAgent(A) + FString::Printf(TEXT(" espera %.0f s (cruce %.0f s)%s cede a %s"), A.WaitTime, A.JunctionWait,
				A.bLeaderIsPlayer ? TEXT(" detrás de algo de verdad") : TEXT(""), *A.BlockedBy));
			if (const FTrafficAgent* B = Agents.FindByPredicate([&](const FTrafficAgent& X) { return X.Id == A.BlockedById; }))
			{
				Lines.Add(TEXT("     el que bloquea: ") + DescribeAgent(*B) + FString::Printf(TEXT(" objetivo %.0f km/h, espera %.0f s, adelante #%d")
					, B->TargetSpeed * 0.036f, B->WaitTime, B->LeaderId));
			}
		}
	}
	return FString::Join(Lines, TEXT("\n"));
}

int32 UTrafficSubsystem::GetStuckCount(float Seconds) const
{
	int32 Count = 0;
	for (const FTrafficAgent& A : Agents)
	{
		Count += (A.WaitTime > Seconds || A.JunctionWait > Seconds) ? 1 : 0;
	}
	return Count;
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
	// ...pero a una velocidad con la que pueda frenar antes del que tenga adelante (si aparece detrás de uno
	// parado, arranca despacio). Ejemplo: 10 m libres -> como mucho ~31 km/h.
	FindLeader(A, A.Id, G, Location, Dir);
	if (A.LeaderGap >= 0.f)
	{
		const float Free = FMath::Max(A.LeaderGap - A.Spec->MinGapM * 100.f, 0.f);
		A.Speed = FMath::Min(A.Speed, FMath::Sqrt(2.f * A.Spec->ComfortDecel * 100.f * Free) + A.LeaderSpeed);
	}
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
		// Uno cada 40 m adelante, en el mismo carril (si el carril se termina, sigue por el más derecho), y
		// nunca encima de otro vehículo o del jugador.
		BuildObstacles();
		int32 Added = 0;
		S += DistanceM * 100.f;
		for (int32 K = 0; K < Count; ++K)
		{
			while (S > G->GetLaneLength(Lane) && G->Lanes[Lane].Next.Num())
			{
				S -= G->GetLaneLength(Lane);
				Lane = G->Connectors[G->Lanes[Lane].Next[0]].ToLane;
			}
			const UTrafficVehicleSpec* Spec = PickSpec(TypeFilter);
			const FVector P = G->GetLaneLocation(Lane, FMath::Min(S, G->GetLaneLength(Lane)));
			bool bClear = Spec != nullptr;
			for (const FObstacle& O : Obstacles)
			{
				bClear &= FVector::Dist2D(O.Center, P) > O.Radius + Spec->SizeM.X * 50.f + 300.f;
			}
			if (bClear && S <= G->GetLaneLength(Lane) && AddAgent(GI, Lane, S, Spec))
			{
				++Added;
				BuildObstacles();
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

void UTrafficSubsystem::PrewarmPopulation()
{
	FVector Focus, Forward;
	if (GetNetwork() && GetSettings() && GetFocus(Focus, Forward))
	{
		if (!bLimitsReady)
		{
			CacheLimits();
		}
		BuildObstacles();
		UpdatePopulation(Focus, Forward, true, 6);
	}
}

void UTrafficSubsystem::UpdatePopulation(const FVector& Focus, const FVector& Forward, bool bAllowInView, int32 MaxAdds)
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
	for (int32 Try = 0; Try < MaxAdds * 4 && Added < MaxAdds && StatNear < StatTarget && Agents.Num() < Settings->MaxVehicles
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
		if ((!bAllowInView && Dist < SpawnMin) || Dist < 3000.f || Dist > SpawnMax)
		{
			continue;
		}
		const bool bAhead = FVector2D::DotProduct(FVector2D(P - Focus).GetSafeNormal(), Fwd) > 0.2f;
		if (!bAllowInView && bAhead && Dist < VisibleMin)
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
		StatInView += (!bAllowInView && bAhead && Dist < VisibleMin) ? 1 : 0;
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
				: FString()) + (A.bYielding ? TEXT(" cede") : TEXT("")));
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
	BuildJunctionUsers();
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
		JunctionDecision(A, A.Graph, G, DeltaTime);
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
			if (A.bYielding)
			{
				Text += TEXT("\ncede el paso");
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
