// FieldDressing.cpp
// Baldosas alrededor de la cámara: cuáles hacen falta, cuáles sobran y cómo se arma cada una
// (cultivos en sus hileras, yuyos en la zona de camino, grupos de plantas). Las posiciones de
// cultivos y yuyos se calculan en otros hilos (D-060).

#include "World/FieldDressing.h"
#include "World/FieldDressingSpec.h"
#include "World/FieldLots.h"
#include "World/FieldZoneMap.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Scalability.h"

namespace
{
	/** ArgenTruck.Campo 0 = sin plantas (para medir cuánto cuestan), 1 = normal. */
	TAutoConsoleVariable<int32> CVarFieldEnabled(TEXT("ArgenTruck.Campo"), 1,
		TEXT("Campo (cultivos, yuyos y grupos de plantas): 0 = apagado, 1 = prendido."));

	/** ArgenTruck.CampoHISM 1 = componentes jerárquicos (HISM, como antes); 0 = instancias simples
	 *  (ISM: se arman mucho más rápido, sin tirones; Unreal 5 igual las recorta por distancia). */
	TAutoConsoleVariable<int32> CVarFieldHISM(TEXT("ArgenTruck.CampoHISM"), 0,
		TEXT("Plantas en componentes jerárquicos (1) o instancias simples (0, por defecto)."));

	/** Para probar sin tocar el Data Asset: baldosas calculándose a la vez y armadas por cuadro (-1 = las del Spec). */
	TAutoConsoleVariable<int32> CVarFieldJobs(TEXT("ArgenTruck.CampoHilos"), -1,
		TEXT("Baldosas del campo calculándose a la vez (-1 = DA_FieldDressing)."));
	TAutoConsoleVariable<int32> CVarFieldPerFrame(TEXT("ArgenTruck.CampoPorCuadro"), -1,
		TEXT("Baldosas del campo armadas por cuadro (-1 = DA_FieldDressing)."));

	/** ArgenTruck.Calidad N: calidad gráfica general 0 Bajo, 1 Medio, 2 Alto, 3 Épico (se guarda). */
	FAutoConsoleCommand CmdQuality(TEXT("ArgenTruck.Calidad"),
		TEXT("Calidad gráfica: 0 Bajo, 1 Medio, 2 Alto, 3 Épico. Ejemplo: ArgenTruck.Calidad 1"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			if (Args.Num() == 0)
			{
				return;
			}
			const int32 Level = FMath::Clamp(FCString::Atoi(*Args[0]), 0, 3);
			if (UGameUserSettings* Settings = UGameUserSettings::GetGameUserSettings())
			{
				Settings->SetOverallScalabilityLevel(Level);
				Settings->ApplySettings(false);
				Settings->SaveSettings();
			}
			UE_LOG(LogTemp, Log, TEXT("Calidad gráfica: %d"), Level);
		}));

	/** ¿El suelo que tocó el rayo es una construcción? (el actor, o el que lo contiene, dice "NoPlants"). */
	bool IsNoPlants(const AActor* Actor)
	{
		static const FName Tag(TEXT("NoPlants"));
		for (int32 Depth = 0; Actor && Depth < 3; ++Depth)
		{
			if (Actor->ActorHasTag(Tag))
			{
				return true;
			}
			Actor = Actor->GetParentActor() ? Actor->GetParentActor() : Actor->GetOwner();
		}
		return false;
	}
}

AFieldDressing::AFieldDressing()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

double AFieldDressing::TileCm(ELayer Layer) const
{
	const double Base = Spec->TileSizeM * 100.0;
	return Layer == ELayer::Crops ? Base : (Layer == ELayer::Weeds ? Base * 2.0 : Base * 10.0);
}

double AFieldDressing::RadiusCm(ELayer Layer) const
{
	if (Spec->Qualities.IsValidIndex(QualityLevel))
	{
		const FFieldQuality& Q = Spec->Qualities[QualityLevel];
		return (Layer == ELayer::Crops ? Q.CropRadiusM : (Layer == ELayer::Weeds ? Q.WeedRadiusM : Q.ClusterRadiusM)) * 100.0;
	}
	return (Layer == ELayer::Crops ? Spec->CropRadiusM : (Layer == ELayer::Weeds ? Spec->WeedRadiusM : Spec->ClusterRadiusM)) * 100.0;
}

double AFieldDressing::ShadowRadiusCm() const
{
	if (Spec->Qualities.IsValidIndex(QualityLevel))
	{
		return Spec->Qualities[QualityLevel].ShadowRadiusM * 100.0;
	}
	return Spec->bCastShadows ? 1e9 : 0.0;
}

float AFieldDressing::WeedDensity() const
{
	return Spec->Qualities.IsValidIndex(QualityLevel) ? Spec->Qualities[QualityLevel].WeedDensity : 1.f;
}

void AFieldDressing::UpdateQuality()
{
	// Calidad de vegetación de Unreal (0..3; "Cinemática" = 4 cuenta como Épico).
	const int32 Level = Spec->Qualities.Num() > 0
		? FMath::Clamp(Scalability::GetQualityLevels().FoliageQuality, 0, Spec->Qualities.Num() - 1) : -1;
	const bool bWantEnabled = CVarFieldEnabled.GetValueOnGameThread() != 0;
	if (Level != QualityLevel || bWantEnabled != bEnabled)
	{
		ClearAll();
		QualityLevel = Level;
		bEnabled = bWantEnabled;
		LastView = FVector(1e12);   // replanear todo
		if (Level >= 0)
		{
			UE_LOG(LogTemp, Log, TEXT("Campo: calidad %s"), *Spec->Qualities[Level].Name);
		}
	}
}

void AFieldDressing::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Spec || !Camera)
	{
		return;
	}
	// Mapas de zonas en uso (el viejo "Zones" y la lista nueva, sin repetir). Los hilos los leen:
	// si cambian, primero se espera y se borra todo.
	TArray<UFieldZoneMap*> Wanted;
	if (Zones)
	{
		Wanted.AddUnique(Zones);
	}
	for (UFieldZoneMap* Map : ZoneMaps)
	{
		if (Map)
		{
			Wanted.AddUnique(Map);
		}
	}
	if (Wanted != ActiveZones)
	{
		ClearAll();
		ActiveZones = MoveTemp(Wanted);
		LastView = FVector(1e12);
	}
	if (ActiveZones.Num() == 0)
	{
		return;
	}
	UpdateQuality();
	if (!bEnabled)
	{
		return;
	}
	if (KindCumulative.Num() != Spec->Kinds.Num())
	{
		// Pesos acumulados de 0 a 1. Ejemplo: pesos [3, 1] -> [0,75, 1].
		ClearAll();   // los hilos leen estos pesos: no se cambian con baldosas calculándose
		double Total = 0.0;
		for (const FFieldKind& Kind : Spec->Kinds)
		{
			Total += FMath::Max(0.f, Kind.Weight);
		}
		double Sum = 0.0;
		for (const FFieldKind& Kind : Spec->Kinds)
		{
			Sum += FMath::Max(0.f, Kind.Weight);
			KindCumulative.Add(Total > 0.0 ? static_cast<float>(Sum / Total) : 1.f);
		}
	}

	// Replanear cuando la cámara se movió más de 10 m: qué baldosas sobran y cuáles faltan, y qué
	// baldosas proyectan sombra (solo las cercanas).
	const FVector View = Camera->GetCameraLocation();
	if (FVector::Dist2D(View, LastView) > 1000.0)
	{
		const double ReplanStart = FPlatformTime::Seconds();
		int32 Destroyed = 0, ShadowFlips = 0;
		ON_SCOPE_EXIT
		{
			const double Ms = (FPlatformTime::Seconds() - ReplanStart) * 1000.0;
			if (Ms > 8.0)
			{
				UE_LOG(LogTemp, Log, TEXT("Campo: replanear tardó %.1f ms (%d componentes borrados, %d sombras cambiadas)"), Ms, Destroyed, ShadowFlips);
			}
		};
		LastView = View;
		Pending.Reset();
		const double ShadowR = ShadowRadiusCm();
		for (int32 L = 0; L < static_cast<int32>(ELayer::Count); ++L)
		{
			const ELayer Layer = static_cast<ELayer>(L);
			const double T = TileCm(Layer);
			const double R = RadiusCm(Layer);
			// Sobran: más allá del radio, con margen (para no borrar y rearmar en el borde).
			for (auto It = Tiles.CreateIterator(); It; ++It)
			{
				if (It.Key().X != L)
				{
					continue;
				}
				const FVector2D Center((It.Key().Y + 0.5) * T, (It.Key().Z + 0.5) * T);
				const double Dist = FVector2D::Distance(Center, FVector2D(View));
				if (Dist > R + T * 1.2)
				{
					for (UInstancedStaticMeshComponent* Component : It.Value().Components)
					{
						if (Component)
						{
							Component->DestroyComponent();
							++Destroyed;
						}
					}
					It.RemoveCurrent();
					continue;
				}
				// Sombra solo cerca (los grupos de plantas sueltos, nunca: están lejos y son pocos).
				const bool bShadow = Layer != ELayer::Clusters && Dist < ShadowR + T * 0.71;
				for (UInstancedStaticMeshComponent* Component : It.Value().Components)
				{
					if (Component && Component->CastShadow != bShadow)
					{
						Component->SetCastShadow(bShadow);
						++ShadowFlips;
					}
				}
			}
			// Faltan: dentro del radio (y que no se estén calculando ya).
			const int32 CX = FMath::FloorToInt32(View.X / T);
			const int32 CY = FMath::FloorToInt32(View.Y / T);
			const int32 N = FMath::CeilToInt32(R / T) + 1;
			for (int32 DY = -N; DY <= N; ++DY)
			{
				for (int32 DX = -N; DX <= N; ++DX)
				{
					const FIntVector Key(L, CX + DX, CY + DY);
					const FVector2D Center((Key.Y + 0.5) * T, (Key.Z + 0.5) * T);
					if (!Tiles.Contains(Key) && !Jobs.ContainsByPredicate([&Key](const FJob& J) { return J.Key == Key; })
						&& FVector2D::Distance(Center, FVector2D(View)) <= R + T * 0.71)
					{
						Pending.Add(Key);
					}
				}
			}
		}
		// La más cercana al final (se saca con Pop).
		Pending.Sort([this, View](const FIntVector& A, const FIntVector& B)
		{
			const double TA = TileCm(static_cast<ELayer>(A.X)), TB = TileCm(static_cast<ELayer>(B.X));
			const double DA = FVector2D::Distance(FVector2D((A.Y + 0.5) * TA, (A.Z + 0.5) * TA), FVector2D(View));
			const double DB = FVector2D::Distance(FVector2D((B.Y + 0.5) * TB, (B.Z + 0.5) * TB), FVector2D(View));
			return DA > DB;
		});
	}

	// Baldosas calculadas en otros hilos: se crean sus componentes (pocas por cuadro).
	int32 Finished = 0;
	const int32 PerFrame = CVarFieldPerFrame.GetValueOnGameThread() > 0 ? CVarFieldPerFrame.GetValueOnGameThread() : Spec->TilesPerFrame;
	const int32 MaxJobs = CVarFieldJobs.GetValueOnGameThread() > 0 ? CVarFieldJobs.GetValueOnGameThread() : Spec->MaxJobs;
	for (int32 I = 0; I < Jobs.Num() && Finished < PerFrame; )
	{
		if (!Jobs[I].Result.IsCompleted())
		{
			++I;
			continue;
		}
		FPlantSet Plants = MoveTemp(Jobs[I].Result.GetResult());
		const FIntVector Key = Jobs[I].Key;
		const double T0 = FPlatformTime::Seconds();
		Jobs.RemoveAtSwap(I);
		// Si mientras se calculaba la cámara ya se fue lejos, no se arma.
		const double T = TileCm(static_cast<ELayer>(Key.X));
		const FVector2D Center((Key.Y + 0.5) * T, (Key.Z + 0.5) * T);
		if (FVector2D::Distance(Center, FVector2D(View)) <= RadiusCm(static_cast<ELayer>(Key.X)) + T * 1.2)
		{
			FinishTile(Key, Plants);
			++Finished;
			const double Ms = (FPlatformTime::Seconds() - T0) * 1000.0;
			if (Ms > 8.0)
			{
				int32 Count = 0;
				for (const TPair<UStaticMesh*, TArray<FTransform>>& P : Plants) { Count += P.Value.Num(); }
				UE_LOG(LogTemp, Log, TEXT("Campo: armar baldosa capa %d (%d plantas, %d mallas) tardó %.1f ms"), Key.X, Count, Plants.Num(), Ms);
			}
		}
	}

	// Baldosas nuevas: hasta MaxJobs calculándose a la vez.
	while (Jobs.Num() < MaxJobs && Pending.Num() > 0)
	{
		const FIntVector Key = Pending.Pop(EAllowShrinking::No);
		if (!Tiles.Contains(Key))
		{
			const double T0 = FPlatformTime::Seconds();
			StartTile(static_cast<ELayer>(Key.X), FIntPoint(Key.Y, Key.Z));
			const double Ms = (FPlatformTime::Seconds() - T0) * 1000.0;
			if (Ms > 8.0)
			{
				UE_LOG(LogTemp, Log, TEXT("Campo: empezar baldosa capa %d tardó %.1f ms"), Key.X, Ms);
			}
		}
	}
}

void AFieldDressing::StartTile(ELayer Layer, const FIntPoint& Tile)
{
	const FIntVector Key(static_cast<int32>(Layer), Tile.X, Tile.Y);
	if (Layer == ELayer::Clusters)
	{
		// Pocos y lejos: se calculan acá mismo (usan un rayo por planta).
		FPlantSet Plants;
		BuildClusters(Tile, Plants);
		FinishTile(Key, Plants);
		return;
	}
	// En este hilo, solo los rayos al suelo (cada 10 m); el resto, en otro hilo.
	const double T = TileCm(Layer);
	const FVector2D Min(Tile.X * T, Tile.Y * T);
	FHeightGrid Grid = MakeHeightGrid(Min, T);
	FJob& Job = Jobs.AddDefaulted_GetRef();
	Job.Key = Key;
	// Prioridad BAJA: el cálculo nunca le quita el procesador al juego ni al dibujo (con prioridad
	// normal, varias baldosas a la vez dejaban al cuadro esperando: tirones de ~45 ms).
	Job.Result = UE::Tasks::Launch(UE_SOURCE_LOCATION, [this, Layer, Tile, Grid = MoveTemp(Grid)]()
	{
		FPlantSet Plants;
		if (Layer == ELayer::Crops)
		{
			BuildCrops(Tile, Grid, Plants);
		}
		else
		{
			BuildWeeds(Tile, Grid, Plants);
			BuildShoulders(Tile, Grid, Plants);
		}
		return Plants;
	}, LowLevelTasks::ETaskPriority::BackgroundLow);
}

void AFieldDressing::FinishTile(const FIntVector& Key, FPlantSet& Plants)
{
	const ELayer Layer = static_cast<ELayer>(Key.X);
	FTile& Out = Tiles.Add(Key);
	const int32 Cull = static_cast<int32>(RadiusCm(Layer) * 1.05);
	const double T = TileCm(Layer);
	const FVector2D Center((Key.Y + 0.5) * T, (Key.Z + 0.5) * T);
	const bool bShadow = Layer != ELayer::Clusters && FVector2D::Distance(Center, FVector2D(LastView)) < ShadowRadiusCm() + T * 0.71;
	for (TPair<UStaticMesh*, TArray<FTransform>>& Pair : Plants)
	{
		if (!Pair.Key || Pair.Value.Num() == 0)
		{
			continue;
		}
		UInstancedStaticMeshComponent* Component = CVarFieldHISM.GetValueOnGameThread() != 0
			? NewObject<UHierarchicalInstancedStaticMeshComponent>(this) : NewObject<UInstancedStaticMeshComponent>(this);
		Component->SetupAttachment(RootComponent);
		Component->SetMobility(EComponentMobility::Static);
		Component->SetStaticMesh(Pair.Key);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetCanEverAffectNavigation(false);
		Component->SetCastShadow(bShadow);
		Component->bAffectDistanceFieldLighting = false;
		Component->SetVisibleInRayTracing(false);
		Component->SetCullDistances(0, Cull);
		Component->RegisterComponent();
		Component->AddInstances(Pair.Value, false, true);
		Out.Components.Add(Component);
	}
}

void AFieldDressing::ClearAll()
{
	for (FJob& Job : Jobs)
	{
		Job.Result.Wait();   // las de baja prioridad igual terminan
	}
	Jobs.Reset();
	Pending.Reset();
	for (TPair<FIntVector, FTile>& Pair : Tiles)
	{
		for (UInstancedStaticMeshComponent* Component : Pair.Value.Components)
		{
			if (Component)
			{
				Component->DestroyComponent();
			}
		}
	}
	Tiles.Reset();
	KindCumulative.Reset();
}

EFieldZone AFieldDressing::ZoneAt(double X, double Y) const
{
	for (const UFieldZoneMap* Map : ActiveZones)
	{
		const EFieldZone Zone = Map->Zone(X, Y);
		if (Zone != EFieldZone::Outside)
		{
			return Zone;
		}
	}
	return EFieldZone::Outside;
}

int32 AFieldDressing::KindOfLot(uint32 Hash) const
{
	const float Roll = FieldLots::KindRoll(Hash);
	for (int32 K = 0; K < KindCumulative.Num(); ++K)
	{
		if (Roll < KindCumulative[K])
		{
			return K;
		}
	}
	return KindCumulative.Num() > 0 ? KindCumulative.Num() - 1 : INDEX_NONE;
}

const FFieldPlant* AFieldDressing::PickPlant(const TArray<FFieldPlant>& Plants, float Roll) const
{
	float Total = 0.f;
	for (const FFieldPlant& P : Plants)
	{
		Total += P.Mesh ? P.Weight : 0.f;
	}
	float Acc = 0.f;
	for (const FFieldPlant& P : Plants)
	{
		Acc += P.Mesh ? P.Weight : 0.f;
		if (P.Mesh && Roll * Total <= Acc)
		{
			return &P;
		}
	}
	return nullptr;
}

bool AFieldDressing::GroundZ(double X, double Y, double& OutZ) const
{
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(FieldDressingGround), false);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(X, Y, 500000.0), FVector(X, Y, -100000.0),
		FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		// Sobre una construcción (estación de servicio...) no se planta.
		if (IsNoPlants(Hit.GetActor()))
		{
			return false;
		}
		OutZ = Hit.ImpactPoint.Z;
		return true;
	}
	return false;
}

AFieldDressing::FHeightGrid AFieldDressing::MakeHeightGrid(const FVector2D& Min, double Size) const
{
	FHeightGrid Grid;
	Grid.Origin = Min;
	Grid.N = FMath::CeilToInt32(Size / Grid.Step) + 1;
	Grid.Z.SetNum(Grid.N * Grid.N);
	for (int32 J = 0; J < Grid.N; ++J)
	{
		for (int32 I = 0; I < Grid.N; ++I)
		{
			double Z;
			Grid.Z[J * Grid.N + I] = GroundZ(Min.X + I * Grid.Step, Min.Y + J * Grid.Step, Z) ? Z : NAN;
		}
	}
	return Grid;
}

bool AFieldDressing::FHeightGrid::Sample(double X, double Y, double& OutZ) const
{
	// Bilineal entre los 4 altos de alrededor. Ejemplo: a mitad de camino entre 70 m y 71 m -> 70,5 m.
	const double FX = FMath::Clamp((X - Origin.X) / Step, 0.0, N - 1.001);
	const double FY = FMath::Clamp((Y - Origin.Y) / Step, 0.0, N - 1.001);
	const int32 I = FMath::FloorToInt32(FX), J = FMath::FloorToInt32(FY);
	const double A = Z[J * N + I], B = Z[J * N + I + 1], C = Z[(J + 1) * N + I], D = Z[(J + 1) * N + I + 1];
	if (FMath::IsNaN(A) || FMath::IsNaN(B) || FMath::IsNaN(C) || FMath::IsNaN(D))
	{
		return false;
	}
	const double TX = FX - I, TY = FY - J;
	OutZ = FMath::Lerp(FMath::Lerp(A, B, TX), FMath::Lerp(C, D, TX), TY);
	return true;
}

void AFieldDressing::BuildCrops(const FIntPoint& Tile, const FHeightGrid& Grid, FPlantSet& Out) const
{
	// Cada lote con cultivo: hileras cada RowSpacingCm (en coordenadas del MUNDO, así siguen de
	// una baldosa a la otra y coinciden con los surcos del suelo) y tramos de malla a lo largo,
	// corridos un poco en cada hilera para que no se vea una grilla.
	const double T = TileCm(ELayer::Crops);
	const FVector2D Min(Tile.X * T, Tile.Y * T);
	const double Lot = Spec->LotSizeM * 100.0;
	const double Head = Spec->HeadlandM * 100.0;
	const FIntPoint L0 = FieldLots::LotOf(Min.X, Min.Y, Lot);
	const FIntPoint L1 = FieldLots::LotOf(Min.X + T - 1.0, Min.Y + T - 1.0, Lot);
	for (int32 IY = L0.Y; IY <= L1.Y; ++IY)
	{
		for (int32 IX = L0.X; IX <= L1.X; ++IX)
		{
			const uint32 H = FieldLots::Hash(IX, IY);
			const int32 K = KindOfLot(H);
			if (K == INDEX_NONE || !Spec->Kinds[K].Mesh)
			{
				continue;
			}
			const FFieldKind& Kind = Spec->Kinds[K];
			const bool bAlongX = FieldLots::RowsAlongX(H);
			const double X0 = FMath::Max(Min.X, IX * Lot + Head), X1 = FMath::Min(Min.X + T, (IX + 1) * Lot - Head);
			const double Y0 = FMath::Max(Min.Y, IY * Lot + Head), Y1 = FMath::Min(Min.Y + T, (IY + 1) * Lot - Head);
			if (X1 <= X0 || Y1 <= Y0)
			{
				continue;
			}
			// "Across" = de costado a las hileras; "along" = a lo largo.
			const double C0 = bAlongX ? Y0 : X0, C1 = bAlongX ? Y1 : X1;
			const double A0 = bAlongX ? X0 : Y0, A1 = bAlongX ? X1 : Y1;
			const double S = Kind.RowSpacingCm, Len = Kind.StripLengthCm;
			TArray<FTransform>& List = Out.FindOrAdd(Kind.Mesh);
			for (int64 R = FMath::CeilToInt64(C0 / S - 0.5); (R + 0.5) * S < C1; ++R)
			{
				const double C = (R + 0.5) * S;
				const uint32 RH = FieldLots::Pcg(static_cast<uint32>(R) ^ H);
				const double Offset = (RH & 0xFFFFu) / 65536.0 * Len;
				for (int64 J = FMath::CeilToInt64((A0 - Offset) / Len - 0.5); (J + 0.5) * Len + Offset < A1; ++J)
				{
					const double A = (J + 0.5) * Len + Offset;
					const double X = bAlongX ? A : C, Y = bAlongX ? C : A;
					double Z;
					if (ZoneAt(X, Y) != EFieldZone::Lot || !Grid.Sample(X, Y, Z))
					{
						continue;
					}
					const uint32 SH = FieldLots::Pcg(static_cast<uint32>(J) ^ RH);
					const double Yaw = (bAlongX ? 0.0 : 90.0) + ((SH & 1u) ? 180.0 : 0.0);
					const double Tall = 0.9 + 0.2 * ((SH >> 8) & 0xFFu) / 255.0;
					List.Add(FTransform(FRotator(0.0, Yaw, 0.0), FVector(X, Y, Z - 3.0), FVector(1.0, 1.0, Tall)));
				}
			}
		}
	}
}

void AFieldDressing::BuildWeeds(const FIntPoint& Tile, const FHeightGrid& Grid, FPlantSet& Out) const
{
	// Una planta candidata por casillero (de tamaño según la densidad), corrida al azar dentro del
	// casillero. Zona de camino: todas; orilla del lote: la mitad; potreros: unas pocas.
	const float Density = Spec->WeedsPer100M2 * WeedDensity();
	if (Spec->Weeds.Num() == 0 || Density <= 0.f)
	{
		return;
	}
	const double T = TileCm(ELayer::Weeds);
	const FVector2D Min(Tile.X * T, Tile.Y * T);
	const double Cell = FMath::Sqrt(100.0 / Density) * 100.0;
	const int32 N = FMath::Max(1, FMath::FloorToInt32(T / Cell));
	const double Step = T / N;
	const float PastureChance = Spec->PastureWeedsPer100M2 / Spec->WeedsPer100M2;
	const double Lot = Spec->LotSizeM * 100.0;
	FRandomStream Rand(static_cast<int32>(FieldLots::Pcg(static_cast<uint32>(Tile.X) ^ FieldLots::Pcg(static_cast<uint32>(Tile.Y) ^ 0x51ED270Bu))));
	for (int32 J = 0; J < N; ++J)
	{
		for (int32 I = 0; I < N; ++I)
		{
			const double X = Min.X + (I + Rand.FRand()) * Step;
			const double Y = Min.Y + (J + Rand.FRand()) * Step;
			const float Keep = Rand.FRand(), Pick = Rand.FRand(), Size = Rand.FRand(), Yaw = Rand.FRand();
			float Chance = 0.f;
			switch (ZoneAt(X, Y))
			{
			case EFieldZone::Weeds: Chance = 1.f; break;
			case EFieldZone::Margin: Chance = 0.5f; break;
			case EFieldZone::Lot:
			{
				const FIntPoint L = FieldLots::LotOf(X, Y, Lot);
				const int32 K = KindOfLot(FieldLots::Hash(L.X, L.Y));
				Chance = (K != INDEX_NONE && !Spec->Kinds[K].Mesh) ? PastureChance : 0.f;
				break;
			}
			default: break;
			}
			if (Keep >= Chance)
			{
				continue;
			}
			const FFieldPlant* Plant = PickPlant(Spec->Weeds, Pick);
			double Z;
			if (!Plant || !Grid.Sample(X, Y, Z))
			{
				continue;
			}
			const double Scale = FMath::Lerp(Plant->ScaleMin, Plant->ScaleMax, Size);
			Out.FindOrAdd(Plant->Mesh).Add(FTransform(FRotator(0.0, Yaw * 360.0, 0.0), FVector(X, Y, Z - 2.0), FVector(Scale)));
		}
	}
}

void AFieldDressing::BuildShoulders(const FIntPoint& Tile, const FHeightGrid& Grid, FPlantSet& Out) const
{
	// Cada tramo de banquina se recorre desde su punta con un sorteo fijo POR TRAMO: así las plantas son siempre las
	// mismas, sin importar desde qué baldosa se mire; cada baldosa se queda con las que caen adentro.
	// Ejemplo: tramo de 40 m, cada 1 m -> 40 pasos x 2 matas a lo ancho + 1 o 2 grupos de pasto alto.
	if (Spec->ShoulderGrass.Num() == 0 && Spec->ShoulderTall.Num() == 0)
	{
		return;
	}
	const double T = TileCm(ELayer::Weeds);
	const FVector2D Min(Tile.X * T, Tile.Y * T);
	const FBox2D Box(Min, Min + FVector2D(T, T));
	const double Step = FMath::Max(Spec->ShoulderSpacingM, 0.2f) * 100.0 / FMath::Max(WeedDensity(), 0.1f);
	// Alto de una mata: sobre el talud del terraplén (con las alturas del tramo) o, sin ellas, con la grilla de rayos.
	// Ejemplo: calzada a 50,0 m, campo a 48,5 m, mata a 2,4 m del borde -> 50,0 - 2,4 / 3 = 49,2 m.
	const FVector4f* Heights = nullptr;
	double TAlong = 0.0, Lateral = 0.0;
	double Slope = 3.0, Half = 150.0;
	auto Place = [&](const TArray<FFieldPlant>& Plants, float Roll, float Size, float Yaw, double X, double Y)
	{
		const FFieldPlant* Plant = PickPlant(Plants, Roll);
		double Z;
		if (!Plant || !Box.IsInside(FVector2D(X, Y)))
		{
			return;
		}
		if (Heights)
		{
			const double Top = FMath::Lerp(Heights->X, Heights->Y, FMath::Clamp(TAlong, 0.0, 1.0));
			const double FromEdge = FMath::Max(0.0, Half + Lateral * Heights->W);   // cm desde el borde del asfalto
			Z = FMath::Max<double>(Heights->Z, Top - FromEdge / Slope);
		}
		else if (!Grid.Sample(X, Y, Z))
		{
			return;
		}
		const double Scale = FMath::Lerp(Plant->ScaleMin, Plant->ScaleMax, Size);
		Out.FindOrAdd(Plant->Mesh).Add(FTransform(FRotator(0.0, Yaw * 360.0, 0.0), FVector(X, Y, Z - 2.0), FVector(Scale)));
	};
	TArray<int32> Near;
	for (const UFieldZoneMap* Map : ActiveZones)
	{
		Near.Reset();
		Map->ShouldersIn(Min, T, Near);
		Half = Map->ShoulderWidthM * 50.0;   // medio ancho, cm
		Slope = FMath::Max(Map->ShoulderSlope, 0.5f);
		for (const int32 I : Near)
		{
			const FVector4f& S = Map->Shoulders[I];
			Heights = Map->ShoulderZ.IsValidIndex(I) ? &Map->ShoulderZ[I] : nullptr;
			const FVector2D A(S.X, S.Y), B(S.Z, S.W);
			const double Len = FVector2D::Distance(A, B);
			if (Len < 1.0)
			{
				continue;
			}
			const FVector2D Dir = (B - A) / Len, Side(-Dir.Y, Dir.X);
			FRandomStream Rand(static_cast<int32>(FieldLots::Pcg(static_cast<uint32>(I) * 2654435761u ^ 0x5A0BA7u)));
			// Pasto corto: a lo largo cada Step, ShoulderAcross matas repartidas a lo ancho (con un poco de azar).
			if (Spec->ShoulderGrass.Num() > 0)
			{
				const int32 Across = FMath::Max(1, Spec->ShoulderAcross);
				for (double D = Rand.FRand() * Step; D < Len; D += Step)
				{
					for (int32 K = 0; K < Across; ++K)
					{
						const double Off = -Half + (K + 0.15 + 0.7 * Rand.FRand()) * (2.0 * Half / Across);
						const double Along = D + (Rand.FRand() - 0.5) * Step * 0.6;
						const FVector2D P = A + Dir * Along + Side * Off;
						TAlong = Along / Len;
						Lateral = Off;
						Place(Spec->ShoulderGrass, Rand.FRand(), Rand.FRand(), Rand.FRand(), P.X, P.Y);
					}
				}
			}
			// Pasto alto: grupos sueltos (en promedio ShoulderTallGroupsPerKm por km), de ShoulderTallMin a Max matas.
			if (Spec->ShoulderTall.Num() > 0 && Spec->ShoulderTallGroupsPerKm > 0.f)
			{
				FRandomStream Tall(static_cast<int32>(FieldLots::Pcg(static_cast<uint32>(I) ^ 0x7A11u)));
				const double Mean = 100000.0 / Spec->ShoulderTallGroupsPerKm;
				for (double D = -FMath::Loge(FMath::Max(Tall.FRand(), 1e-4f)) * Mean; D < Len; D += -FMath::Loge(FMath::Max(Tall.FRand(), 1e-4f)) * Mean)
				{
					const double COff = (Tall.FRand() * 2.0 - 1.0) * Half * 0.7;
					const FVector2D C = A + Dir * D + Side * COff;
					TAlong = D / Len;
					Lateral = COff;
					const int32 Count = Tall.RandRange(Spec->ShoulderTallMin, FMath::Max(Spec->ShoulderTallMin, Spec->ShoulderTallMax));
					for (int32 K = 0; K < Count; ++K)
					{
						const double R = FMath::Sqrt(Tall.FRand()) * 120.0, Ang = Tall.FRand() * UE_TWO_PI;
						Place(Spec->ShoulderTall, Tall.FRand(), Tall.FRand(), Tall.FRand(), C.X + FMath::Cos(Ang) * R, C.Y + FMath::Sin(Ang) * R);
					}
				}
			}
		}
	}
}

void AFieldDressing::BuildClusters(const FIntPoint& Tile, FPlantSet& Out) const
{
	// Pocos grupos por km² (la pampa es llana y abierta), cada uno con 10 a 15 plantas juntas,
	// en potreros, rastrojos u orillas (no en medio de un sembrado).
	if (Spec->ClusterPlants.Num() == 0 || Spec->ClustersPerKm2 <= 0.f)
	{
		return;
	}
	const double T = TileCm(ELayer::Clusters);
	const FVector2D Min(Tile.X * T, Tile.Y * T);
	const double Lot = Spec->LotSizeM * 100.0;
	FRandomStream Rand(static_cast<int32>(FieldLots::Pcg(static_cast<uint32>(Tile.X) ^ FieldLots::Pcg(static_cast<uint32>(Tile.Y) ^ 0xC1A57E25u))));
	const double Expected = Spec->ClustersPerKm2 * (T / 100000.0) * (T / 100000.0);
	const int32 Count = FMath::FloorToInt32(Expected + Rand.FRand());
	auto Allowed = [this, Lot](double X, double Y)
	{
		const EFieldZone Z = ZoneAt(X, Y);
		if (Z == EFieldZone::Weeds || Z == EFieldZone::Margin)
		{
			return true;
		}
		if (Z != EFieldZone::Lot)
		{
			return false;
		}
		const FIntPoint L = FieldLots::LotOf(X, Y, Lot);
		const int32 K = KindOfLot(FieldLots::Hash(L.X, L.Y));
		return K != INDEX_NONE && !Spec->Kinds[K].Mesh;
	};
	for (int32 G = 0; G < Count; ++G)
	{
		const FVector2D Center(Min.X + Rand.FRand() * T, Min.Y + Rand.FRand() * T);
		const int32 Plants = Rand.RandRange(Spec->ClusterMin, FMath::Max(Spec->ClusterMin, Spec->ClusterMax));
		if (!Allowed(Center.X, Center.Y))
		{
			continue;
		}
		for (int32 P = 0; P < Plants; ++P)
		{
			// Uniforme en el círculo (raíz del radio). Ejemplo: radio 18 m -> casi todas a más de 5 m del centro.
			const double Angle = Rand.FRand() * UE_TWO_PI;
			const double Dist = FMath::Sqrt(Rand.FRand()) * Spec->ClusterSpreadM * 100.0;
			const double X = Center.X + FMath::Cos(Angle) * Dist, Y = Center.Y + FMath::Sin(Angle) * Dist;
			const FFieldPlant* Plant = PickPlant(Spec->ClusterPlants, Rand.FRand());
			const double Scale = Plant ? FMath::Lerp(Plant->ScaleMin, Plant->ScaleMax, Rand.FRand()) : 1.0;
			const double Yaw = Rand.FRand() * 360.0;
			double Z;
			if (!Plant || !Allowed(X, Y) || !GroundZ(X, Y, Z))
			{
				continue;
			}
			Out.FindOrAdd(Plant->Mesh).Add(FTransform(FRotator(0.0, Yaw, 0.0), FVector(X, Y, Z - 5.0), FVector(Scale)));
		}
	}
}

int32 AFieldDressing::GetInstanceCount() const
{
	int32 Total = 0;
	for (const TPair<FIntVector, FTile>& Pair : Tiles)
	{
		for (const UInstancedStaticMeshComponent* Component : Pair.Value.Components)
		{
			Total += Component ? Component->GetInstanceCount() : 0;
		}
	}
	return Total;
}

FString AFieldDressing::GetLayerStats() const
{
	static const TCHAR* Names[] = {TEXT("cultivos"), TEXT("yuyos"), TEXT("grupos")};
	int32 Count[3] = {0, 0, 0}, TilesOf[3] = {0, 0, 0};
	for (const TPair<FIntVector, FTile>& Pair : Tiles)
	{
		const int32 L = FMath::Clamp(Pair.Key.X, 0, 2);
		++TilesOf[L];
		for (const UInstancedStaticMeshComponent* Component : Pair.Value.Components)
		{
			Count[L] += Component ? Component->GetInstanceCount() : 0;
		}
	}
	return FString::Printf(TEXT("%s %d en %d baldosas, %s %d en %d, %s %d en %d"), Names[0], Count[0], TilesOf[0],
		Names[1], Count[1], TilesOf[1], Names[2], Count[2], TilesOf[2]);
}

void AFieldDressing::EndPlay(const EEndPlayReason::Type Reason)
{
	ClearAll();
	Super::EndPlay(Reason);
}
