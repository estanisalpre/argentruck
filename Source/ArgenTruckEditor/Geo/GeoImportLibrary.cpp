// GeoImportLibrary.cpp
// Lectura de los JSON del pipeline geográfico y armado de mallas de rutas.

#include "Geo/GeoImportLibrary.h"
#include "AssetCompilingManager.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "EngineUtils.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Geo/CountryMapData.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "StaticMeshAttributes.h"
#include "UObject/Package.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "ImageUtils.h"
#include "WorldPartition/WorldPartition.h"
#include "World/FieldZoneMap.h"
#include "World/City/CityProps.h"
#include "World/City/CityTypes.h"
#include "Traffic/TrafficLaneGraph.h"

namespace
{
	TSharedPtr<FJsonObject> LoadJson(const FString& File)
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *File))
		{
			UE_LOG(LogTemp, Error, TEXT("No se pudo leer %s"), *File);
			return nullptr;
		}
		TSharedPtr<FJsonObject> Root;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
		{
			UE_LOG(LogTemp, Error, TEXT("JSON inválido: %s"), *File);
			return nullptr;
		}
		return Root;
	}

	/** [lon, lat] (o [x, y]) -> FVector2D. */
	FVector2D Point2(const TArray<TSharedPtr<FJsonValue>>& P)
	{
		return FVector2D(P[0]->AsNumber(), P[1]->AsNumber());
	}

	FVector2D Point2(const TSharedPtr<FJsonValue>& Value)
	{
		return Point2(Value->AsArray());
	}

	/** [[lon, lat], ...] -> FMapPolyline. */
	FMapPolyline Polyline(const TArray<TSharedPtr<FJsonValue>>& Points)
	{
		FMapPolyline Out;
		Out.Points.Reserve(Points.Num());
		for (const TSharedPtr<FJsonValue>& P : Points)
		{
			Out.Points.Add(Point2(P));
		}
		return Out;
	}

	/** Grupos de triángulos (= materiales) de cada malla de ruta. */
	enum ERoadGroup : int32 { GroupPaved = 0, GroupUnpaved, GroupWhite, GroupYellow, GroupEmbankment, GroupConcrete, GroupStreet, GroupCount };
	const TCHAR* const GroupSlots[GroupCount] = {TEXT("Paved"), TEXT("Unpaved"), TEXT("WhitePaint"), TEXT("YellowPaint"),
		TEXT("Embankment"), TEXT("Concrete"), TEXT("Street")};

	/** Lo que se acumula en una celda: por grupo, vértices (relativos al centro), normales e índices. */
	struct FCellMesh
	{
		TArray<FVector3f> Vertices[GroupCount];
		TArray<FVector3f> Normals[GroupCount];
		TArray<int32> Indices[GroupCount];
	};

	/**
	 * Eje de un tramo en cm de Unreal, con la distancia acumulada, la normal "a la derecha del
	 * dibujo" (con el inglete de las esquinas ya aplicado), la altura de la calzada (Z) y la del
	 * campo (Ground) en cada punto.
	 */
	struct FRoadLine
	{
		TArray<FVector2D> Points;
		TArray<FVector2D> Normals;
		TArray<double> Z;
		TArray<double> Ground;
		TArray<double> Dist;

		double Length() const { return Dist.Last(); }

		/** Todo a la distancia S. Ejemplo: S = 1500 cm -> 15 m después del inicio. */
		void Sample(double S, FVector2D& OutPoint, FVector2D& OutNormal, double& OutZ, double& OutGround) const
		{
			int32 I = 0;
			while (I + 2 < Dist.Num() && Dist[I + 1] < S)
			{
				++I;
			}
			const double Span = FMath::Max(Dist[I + 1] - Dist[I], 1e-6);
			const double T = FMath::Clamp((S - Dist[I]) / Span, 0.0, 1.0);
			OutPoint = FMath::Lerp(Points[I], Points[I + 1], T);
			OutNormal = FMath::Lerp(Normals[I], Normals[I + 1], T);
			OutZ = FMath::Lerp(Z[I], Z[I + 1], T);
			OutGround = FMath::Lerp(Ground[I], Ground[I + 1], T);
		}
	};

	/**
	 * Malla con cualquier cantidad de grupos (= materiales) y la UV de cada vértice (las manzanas de ciudad: las
	 * baldosas giradas para ir paralelas al cordón). Ejemplo: 10 grupos (calle, cordón, 5 veredas, lote, pasto, cazuela).
	 */
	struct FGroupedMesh
	{
		TArray<TArray<FVector3f>> Vertices;
		TArray<TArray<FVector3f>> Normals;
		TArray<TArray<FVector2f>> UVs;
		TArray<TArray<int32>> Indices;

		void SetNum(int32 Groups)
		{
			Vertices.SetNum(Groups);
			Normals.SetNum(Groups);
			UVs.SetNum(Groups);
			Indices.SetNum(Groups);
		}
	};

	/**
	 * Guarda un UStaticMesh (un grupo de triángulos por material), con colisión "compleja como
	 * simple" (el camión pisa los triángulos). Ejemplo: SM_City_-10_0 con calle, cordón y veredas.
	 */
	UStaticMesh* WriteGroupedMesh(const FString& PackageFolder, const FString& Name, const FGroupedMesh& Cell,
		UMaterialInterface* const* Materials, const TCHAR* const* Slots)
	{
		const int32 NumGroups = Cell.Vertices.Num();
		UPackage* Package = CreatePackage(*(PackageFolder / Name));
		UStaticMesh* Mesh = NewObject<UStaticMesh>(Package, *Name, RF_Public | RF_Standalone);
		for (int32 Group = 0; Group < NumGroups; ++Group)
		{
			Mesh->GetStaticMaterials().Add(FStaticMaterial(Materials[Group], Slots[Group], Slots[Group]));
		}
		FStaticMeshSourceModel& Source = Mesh->AddSourceModel();
		Source.BuildSettings.bRecomputeNormals = false;
		Source.BuildSettings.bRecomputeTangents = true;
		Source.BuildSettings.bGenerateLightmapUVs = false;
		// Sin campo de distancia: en mallas de km cuadrados pesa 2-3 MB cada una (más de 1 GB en
		// una región) y tarda segundos por malla; afuera la luz casi no lo usa (D-047).
		Source.BuildSettings.DistanceFieldResolutionScale = 0.f;

		FMeshDescription* Description = Mesh->CreateMeshDescription(0);
		FStaticMeshAttributes Attributes(*Description);
		Attributes.Register();
		TVertexAttributesRef<FVector3f> Positions = Attributes.GetVertexPositions();
		TVertexInstanceAttributesRef<FVector3f> Normals = Attributes.GetVertexInstanceNormals();
		TVertexInstanceAttributesRef<FVector2f> UVs = Attributes.GetVertexInstanceUVs();
		UVs.SetNumChannels(1);
		TPolygonGroupAttributesRef<FName> SlotNames = Attributes.GetPolygonGroupMaterialSlotNames();
		for (int32 Group = 0; Group < NumGroups; ++Group)
		{
			const FPolygonGroupID GroupId = Description->CreatePolygonGroup();
			SlotNames[GroupId] = Slots[Group];
			const TArray<FVector3f>& V = Cell.Vertices[Group];
			TArray<FVertexInstanceID> Instances;
			Instances.Reserve(V.Num());
			for (int32 Index = 0; Index < V.Num(); ++Index)
			{
				const FVertexID Vertex = Description->CreateVertex();
				Positions[Vertex] = V[Index];
				const FVertexInstanceID Instance = Description->CreateVertexInstance(Vertex);
				Normals[Instance] = Cell.Normals[Group].IsValidIndex(Index) ? Cell.Normals[Group][Index] : FVector3f::UpVector;
				UVs.Set(Instance, 0, Cell.UVs[Group].IsValidIndex(Index) ? Cell.UVs[Group][Index] : FVector2f(V[Index].X, V[Index].Y) / 100.f);
				Instances.Add(Instance);
			}
			const TArray<int32>& I = Cell.Indices[Group];
			for (int32 T = 0; T + 2 < I.Num(); T += 3)
			{
				Description->CreateTriangle(GroupId, {Instances[I[T]], Instances[I[T + 1]], Instances[I[T + 2]]});
			}
		}
		Mesh->CommitMeshDescription(0);
		// Nanite: cientos de mallas grandes (terreno, rutas) sin Nanite saturan las sombras
		// virtuales ("Nanite page marking queue overflow"). Ver D-043.
		Mesh->GetNaniteSettings().bEnabled = true;
		// La colisión "compleja" de una malla Nanite sale de su malla de respaldo (fallback), que
		// por defecto se SIMPLIFICA: en una rampa de viaducto eso dejó una joroba de 1,7 m que
		// volcaba el camión (D-046). Respaldo con el 100 % de los triángulos = colisión exacta.
		Mesh->GetNaniteSettings().FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
		Mesh->GetNaniteSettings().FallbackPercentTriangles = 1.0f;
		Mesh->CreateBodySetup();
		Mesh->GetBodySetup()->CollisionTraceFlag = CTF_UseComplexAsSimple;
		Mesh->Build(true);
		Mesh->PostEditChange();
		FAssetRegistryModule::AssetCreated(Mesh);
		Package->MarkPackageDirty();
		return Mesh;
	}

	/**
	 * Lo mismo para las mallas de siempre (rutas, terreno, pueblos): UV = posición / UVScaleCm.
	 * Ejemplo: SM_Road_-12_3 con asfalto, pintura, taludes.
	 */
	UStaticMesh* WriteMesh(const FString& PackageFolder, const FString& Name, const FCellMesh& Cell, int32 NumGroups,
		UMaterialInterface* const* Materials, const TCHAR* const* Slots, float UVScaleCm)
	{
		FGroupedMesh Grouped;
		Grouped.SetNum(NumGroups);
		for (int32 Group = 0; Group < NumGroups; ++Group)
		{
			Grouped.Vertices[Group] = Cell.Vertices[Group];
			Grouped.Normals[Group] = Cell.Normals[Group];
			Grouped.Indices[Group] = Cell.Indices[Group];
			for (const FVector3f& V : Cell.Vertices[Group])
			{
				Grouped.UVs[Group].Add(FVector2f(V.X, V.Y) / UVScaleCm);
			}
		}
		return WriteGroupedMesh(PackageFolder, Name, Grouped, Materials, Slots);
	}

	/** Une intervalos [a, b] que se pisan. Ejemplo: [0,5] [3,9] [12,14] -> [0,9] [12,14]. */
	TArray<FVector2D> MergeIntervals(TArray<FVector2D> In)
	{
		In.Sort([](const FVector2D& A, const FVector2D& B) { return A.X < B.X; });
		TArray<FVector2D> Out;
		for (const FVector2D& R : In)
		{
			if (!Out.IsEmpty() && R.X <= Out.Last().Y)
			{
				Out.Last().Y = FMath::Max(Out.Last().Y, R.Y);
			}
			else
			{
				Out.Add(R);
			}
		}
		return Out;
	}
}

bool UGeoImportLibrary::ImportCountryMap(const FString& JsonFile, UCountryMapData* Target)
{
	const TSharedPtr<FJsonObject> Root = LoadJson(JsonFile);
	if (!Root || !Target)
	{
		return false;
	}
	Target->Modify();
	Target->Country.Reset();
	for (const TSharedPtr<FJsonValue>& Ring : Root->GetArrayField(TEXT("country")))
	{
		Target->Country.Add(Polyline(Ring->AsArray()));
	}
	Target->LandTriangles.Reset();
	for (const TSharedPtr<FJsonValue>& P : Root->GetArrayField(TEXT("land_triangles")))
	{
		Target->LandTriangles.Add(Point2(P));
	}
	Target->Provinces.Reset();
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("provinces")))
	{
		const TSharedPtr<FJsonObject> Obj = Value->AsObject();
		FMapProvince& Province = Target->Provinces.AddDefaulted_GetRef();
		Province.Name = Obj->GetStringField(TEXT("name"));
		Province.Iso = Obj->GetStringField(TEXT("iso"));
		Province.Label = Point2(Obj->GetArrayField(TEXT("label")));
		for (const TSharedPtr<FJsonValue>& Ring : Obj->GetArrayField(TEXT("rings")))
		{
			Province.Rings.Add(Polyline(Ring->AsArray()));
		}
	}
	Target->Routes.Reset();
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("routes")))
	{
		const TSharedPtr<FJsonObject> Obj = Value->AsObject();
		FMapRoute& Route = Target->Routes.AddDefaulted_GetRef();
		Route.Ref = Obj->GetStringField(TEXT("ref"));
		for (const TSharedPtr<FJsonValue>& Line : Obj->GetArrayField(TEXT("polylines")))
		{
			Route.Lines.Add(Polyline(Line->AsArray()));
		}
	}
	Target->Cities.Reset();
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("cities")))
	{
		const TSharedPtr<FJsonObject> Obj = Value->AsObject();
		FMapCity& City = Target->Cities.AddDefaulted_GetRef();
		City.Name = Obj->GetStringField(TEXT("name"));
		City.LonLat = Point2(Obj->GetArrayField(TEXT("lonlat")));
		City.Population = static_cast<int32>(Obj->GetNumberField(TEXT("population")));
		City.bCity = Obj->GetStringField(TEXT("place")) == TEXT("city");
		City.bCapital = Obj->GetBoolField(TEXT("capital"));
	}
	Target->Labels.Reset();
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("labels")))
	{
		const TSharedPtr<FJsonObject> Obj = Value->AsObject();
		FMapLabel& Label = Target->Labels.AddDefaulted_GetRef();
		Label.Name = Obj->GetStringField(TEXT("name"));
		Label.LonLat = Point2(Obj->GetArrayField(TEXT("lonlat")));
	}
	TArray<FString> Attribution;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("attribution")))
	{
		Attribution.Add(Value->AsString());
	}
	Target->Attribution = FString::Join(Attribution, TEXT("  -  "));
	Target->MarkPackageDirty();
	UE_LOG(LogTemp, Log, TEXT("Mapa de la Argentina: %d provincias, %d rutas, %d ciudades, %d triángulos de tierra"),
		Target->Provinces.Num(), Target->Routes.Num(), Target->Cities.Num(), Target->LandTriangles.Num() / 3);
	return true;
}

TArray<UStaticMesh*> UGeoImportLibrary::BuildRoadMeshes(const FString& RoadsJsonFile, const FString& PackageFolder,
	const TMap<FString, FRoadClassProfile>& Profiles, const FRoadMarkingStyle& Style, const FRoadStructureStyle& Structures,
	UMaterialInterface* PavedMaterial, UMaterialInterface* UnpavedMaterial, UMaterialInterface* WhitePaint,
	UMaterialInterface* YellowPaint, UMaterialInterface* EmbankmentMaterial, UMaterialInterface* ConcreteMaterial,
	UMaterialInterface* StreetMaterial, float CellSizeM, TArray<FVector>& OutLocations)
{
	TArray<UStaticMesh*> Meshes;
	OutLocations.Reset();
	const TSharedPtr<FJsonObject> Root = LoadJson(RoadsJsonFile);
	if (!Root)
	{
		return Meshes;
	}
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;   // cm
	const FRoadClassProfile Fallback;
	TMap<FIntPoint, FCellMesh> Cells;
	double TotalKm = 0.0;
	double PaintKm = 0.0;
	int32 Pillars = 0;
	const TArray<TSharedPtr<FJsonValue>>& Edges = Root->GetArrayField(TEXT("edges"));

	// Cuántos tramos llegan a cada nodo: 3 o más = cruce (ahí no se pinta).
	TMap<FString, int32> Degree;
	for (const TSharedPtr<FJsonValue>& EdgeValue : Edges)
	{
		Degree.FindOrAdd(EdgeValue->AsObject()->GetStringField(TEXT("from")))++;
		Degree.FindOrAdd(EdgeValue->AsObject()->GetStringField(TEXT("to")))++;
	}

	// Un cuadrilátero 3D (A0-A1 al principio, B0-B1 al final) en la celda de su centro, mirando
	// hacia Facing (arriba, afuera...). Vértices relativos al centro de la celda (precisión: lejos
	// del origen los números en cm son enormes).
	auto AddQuad = [&](const FVector& A0, const FVector& A1, const FVector& B0, const FVector& B1, int32 Group, const FVector& Facing)
	{
		const FVector Mid = (A0 + A1 + B0 + B1) * 0.25;
		const FIntPoint Key(FMath::FloorToInt(Mid.X / Cell), FMath::FloorToInt(Mid.Y / Cell));
		const FVector Center((Key.X + 0.5) * Cell, (Key.Y + 0.5) * Cell, 0.0);
		FCellMesh& Mesh = Cells.FindOrAdd(Key);
		TArray<FVector3f>& V = Mesh.Vertices[Group];
		const int32 Base = V.Num();
		for (const FVector& P : {A0, A1, B0, B1})
		{
			V.Add(FVector3f(P - Center));
		}
		// En los números de Unreal, la cara de adelante es la que da producto vectorial opuesto a
		// hacia donde mira (probado con la calzada: al revés, no se ve desde arriba y se atraviesa).
		FVector3f Normal = FVector3f(Facing).GetSafeNormal();
		auto AddTri = [&](int32 A, int32 B, int32 C)
		{
			const FVector3f Cross = FVector3f::CrossProduct(V[Base + B] - V[Base + A], V[Base + C] - V[Base + A]);
			if (FVector3f::DotProduct(Cross, FVector3f(Facing)) <= 0.f)
			{
				Mesh.Indices[Group].Append({Base + A, Base + B, Base + C});
				Normal = (-Cross).GetSafeNormal();
			}
			else
			{
				Mesh.Indices[Group].Append({Base + A, Base + C, Base + B});
				Normal = Cross.GetSafeNormal();
			}
		};
		AddTri(0, 1, 2);
		AddTri(2, 1, 3);
		for (int32 K = 0; K < 4; ++K)
		{
			Mesh.Normals[Group].Add(Normal);
		}
	};

	// Caja vertical (pilar): base en Bottom, alto Height, lado Size, girada según Dir.
	auto AddPillar = [&](const FVector& Bottom, double Height, double Size, const FVector2D& Dir)
	{
		const FVector Along(Dir.X * Size * 0.5, Dir.Y * Size * 0.5, 0.0);
		const FVector Across(-Dir.Y * Size * 0.5, Dir.X * Size * 0.5, 0.0);
		const FVector Up(0.0, 0.0, Height);
		const FVector Corners[4] = {Bottom - Along - Across, Bottom + Along - Across, Bottom + Along + Across, Bottom - Along + Across};
		for (int32 K = 0; K < 4; ++K)
		{
			const FVector& P0 = Corners[K];
			const FVector& P1 = Corners[(K + 1) % 4];
			const FVector Out = ((P0 + P1) * 0.5 - Bottom).GetSafeNormal2D();
			AddQuad(P0, P0 + Up, P1, P1 + Up, GroupConcrete, Out);
		}
		++Pillars;
	};

	// Tira sobre la calzada entre las distancias S0 y S1, corrida Offset (cm, + = derecha del
	// dibujo), a Lift sobre la calzada. Ejemplo: borde derecho continuo de 15 cm a 5,5 m del eje.
	auto AddStrip = [&](const FRoadLine& Line, double S0, double S1, double Offset, double Width, int32 Group, double Lift)
	{
		if (S1 - S0 < 1.0)
		{
			return;
		}
		TArray<double> Stops = {S0};
		for (double D : Line.Dist)
		{
			if (D > S0 && D < S1)
			{
				Stops.Add(D);
			}
		}
		Stops.Add(S1);
		FVector2D PA, NA;
		double ZA, GA;
		Line.Sample(Stops[0], PA, NA, ZA, GA);
		for (int32 I = 1; I < Stops.Num(); ++I)
		{
			FVector2D PB, NB;
			double ZB, GB;
			Line.Sample(Stops[I], PB, NB, ZB, GB);
			const FVector2D A0 = PA + NA * (Offset - Width * 0.5), A1 = PA + NA * (Offset + Width * 0.5);
			const FVector2D B0 = PB + NB * (Offset - Width * 0.5), B1 = PB + NB * (Offset + Width * 0.5);
			AddQuad(FVector(A0, ZA + Lift), FVector(A1, ZA + Lift), FVector(B0, ZB + Lift), FVector(B1, ZB + Lift), Group, FVector::UpVector);
			PA = PB;
			NA = NB;
			ZA = ZB;
		}
		if (Group == GroupWhite || Group == GroupYellow)
		{
			PaintKm += (S1 - S0) / 100000.0;
		}
	};

	// Línea discontinua (trazos de DashM cada DashM + GapM) dentro de los intervalos permitidos.
	auto AddDashed = [&](const FRoadLine& Line, const TArray<FVector2D>& Allowed, double Offset, double Width, int32 Group, double Lift)
	{
		const double Dash = Style.DashM * 100.0;
		const double Module = (Style.DashM + Style.GapM) * 100.0;
		for (const FVector2D& Range : Allowed)
		{
			for (double S = FMath::CeilToDouble(Range.X / Module) * Module; S < Range.Y; S += Module)
			{
				AddStrip(Line, S, FMath::Min(S + Dash, Range.Y), Offset, Width, Group, Lift);
			}
		}
	};

	for (const TSharedPtr<FJsonValue>& EdgeValue : Edges)
	{
		const TSharedPtr<FJsonObject> Edge = EdgeValue->AsObject();
		FString Class = Edge->GetStringField(TEXT("highway"));
		Class.RemoveFromEnd(TEXT("_link"));
		const FRoadClassProfile* Found = Profiles.Find(Class);
		const FRoadClassProfile& Profile = Found ? *Found : (Profiles.Contains(TEXT("default")) ? Profiles[TEXT("default")] : Fallback);
		const FString Surface = Edge->GetStringField(TEXT("surface"));
		const bool bPaved = !(Surface == TEXT("unpaved") || Surface == TEXT("dirt") || Surface == TEXT("gravel")
			|| Surface == TEXT("ground") || Surface == TEXT("compacted") || Surface == TEXT("earth") || Surface == TEXT("sand"));
		const int32 Lanes = FMath::Max(1, static_cast<int32>(Edge->GetNumberField(TEXT("lanes"))));
		const double LaneW = Profile.LaneWidthM * 100.0;
		const double Extra = Profile.ExtraWidthM * 100.0;
		const double Width = Lanes * LaneW + Extra;
		const double ClassLift = Profile.HeightM * 100.0;   // separa las calzadas que se cruzan a nivel
		const bool bOneway = Edge->GetBoolField(TEXT("oneway"));
		const bool bReversed = Edge->GetBoolField(TEXT("reversed"));
		const bool bBridge = Edge->GetBoolField(TEXT("bridge"));
		FString BridgeKind;
		Edge->TryGetStringField(TEXT("bridge_kind"), BridgeKind);
		const bool bDeck = bBridge;   // tablero de puente (viaducto o sobre agua)

		// Eje en cm de Unreal (X = este, Y = sur), con altura de calzada y de campo por punto (si
		// build_terrain.py las calculó; si no, plano). Puntos cada 50 m como máximo.
		FRoadLine Line;
		const TArray<TSharedPtr<FJsonValue>>& Xy = Edge->GetArrayField(TEXT("xy"));
		const TArray<TSharedPtr<FJsonValue>>* ZValues = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* GValues = nullptr;
		const bool bHasZ = Edge->TryGetArrayField(TEXT("z"), ZValues) && Edge->TryGetArrayField(TEXT("zg"), GValues)
			&& ZValues->Num() == Xy.Num() && GValues->Num() == Xy.Num();
		for (int32 Index = 0; Index < Xy.Num(); ++Index)
		{
			const FVector2D P = Point2(Xy[Index]);
			const FVector2D Unreal(P.X * 100.0, -P.Y * 100.0);
			const double Z = (bHasZ ? (*ZValues)[Index]->AsNumber() * 100.0 : 0.0) + ClassLift;
			const double G = bHasZ ? (*GValues)[Index]->AsNumber() * 100.0 : 0.0;
			if (Index > 0)
			{
				const FVector2D Prev = Line.Points.Last();
				const double PrevZ = Line.Z.Last(), PrevG = Line.Ground.Last();
				const int32 Steps = FMath::CeilToInt(FVector2D::Distance(Prev, Unreal) / 5000.0);
				for (int32 Step = 1; Step < Steps; ++Step)
				{
					const double T = Step / static_cast<double>(Steps);
					Line.Points.Add(FMath::Lerp(Prev, Unreal, T));
					Line.Z.Add(FMath::Lerp(PrevZ, Z, T));
					Line.Ground.Add(FMath::Lerp(PrevG, G, T));
				}
			}
			if (Line.Points.IsEmpty() || FVector2D::Distance(Line.Points.Last(), Unreal) > 1.0)
			{
				Line.Points.Add(Unreal);
				Line.Z.Add(Z);
				Line.Ground.Add(G);
			}
		}
		if (Line.Points.Num() < 2)
		{
			continue;
		}
		TotalKm += Edge->GetNumberField(TEXT("length_m")) / 1000.0;

		// Normales con inglete (sin pasarse del doble en curvas muy cerradas) y distancias.
		const int32 N = Line.Points.Num();
		for (int32 Index = 0; Index < N; ++Index)
		{
			const FVector2D DirIn = (Line.Points[Index] - Line.Points[FMath::Max(Index - 1, 0)]).GetSafeNormal();
			const FVector2D DirOut = (Line.Points[FMath::Min(Index + 1, N - 1)] - Line.Points[Index]).GetSafeNormal();
			FVector2D Dir = (DirIn + DirOut).GetSafeNormal();
			if (Dir.IsNearlyZero())
			{
				Dir = DirOut.IsNearlyZero() ? DirIn : DirOut;
			}
			const FVector2D Normal(-Dir.Y, Dir.X);
			const FVector2D RefOut = DirOut.IsNearlyZero() ? DirIn : DirOut;
			const double Miter = FMath::Clamp(1.0 / FMath::Max(FVector2D::DotProduct(Normal, FVector2D(-RefOut.Y, RefOut.X)), 0.5), 1.0, 2.0);
			Line.Normals.Add(Normal * Miter);
			Line.Dist.Add(Index == 0 ? 0.0 : Line.Dist.Last() + FVector2D::Distance(Line.Points[Index - 1], Line.Points[Index]));
		}

		// --- Calzada, y debajo: taludes del terraplén o el tablero del puente ---
		const double Slope = Structures.SlopeRatio;
		const double Deck = Structures.DeckThicknessM * 100.0;
		for (int32 Index = 0; Index + 1 < N; ++Index)
		{
			const FVector2D& PA = Line.Points[Index];
			const FVector2D& PB = Line.Points[Index + 1];
			const FVector2D& NA = Line.Normals[Index];
			const FVector2D& NB = Line.Normals[Index + 1];
			const double ZA = Line.Z[Index], ZB = Line.Z[Index + 1];
			const FVector RA(PA + NA * Width * 0.5, ZA), LA(PA - NA * Width * 0.5, ZA);
			const FVector RB(PB + NB * Width * 0.5, ZB), LB(PB - NB * Width * 0.5, ZB);
			AddQuad(RA, LA, RB, LB, !bPaved ? GroupUnpaved : (Profile.bStreet ? GroupStreet : GroupPaved), FVector::UpVector);
			if (!bHasZ)
			{
				continue;
			}
			for (const double Side : {1.0, -1.0})
			{
				const FVector2D OutA = NA.GetSafeNormal() * Side;
				const FVector2D OutB = NB.GetSafeNormal() * Side;
				const FVector TopA(PA + NA * Width * 0.5 * Side, ZA);
				const FVector TopB(PB + NB * Width * 0.5 * Side, ZB);
				if (bDeck)
				{
					// Costado del tablero (vertical, hacia afuera) y su panza (hacia abajo).
					AddQuad(TopA, TopA - FVector(0, 0, Deck), TopB, TopB - FVector(0, 0, Deck), GroupConcrete, FVector(OutA, 0.0));
					continue;
				}
				// Talud: desde el borde de la calzada hasta el campo (y 30 cm bajo tierra), con
				// SlopeRatio de ancho por metro de alto. Ejemplo: terraplén de 0,8 m -> 2,4 m de talud.
				const double HA = FMath::Max(ZA - Line.Ground[Index], 0.0);
				const double HB = FMath::Max(ZB - Line.Ground[Index + 1], 0.0);
				const FVector FootA(PA + NA * Width * 0.5 * Side + OutA * (HA * Slope + 30.0), Line.Ground[Index] - 30.0);
				const FVector FootB(PB + NB * Width * 0.5 * Side + OutB * (HB * Slope + 30.0), Line.Ground[Index + 1] - 30.0);
				AddQuad(TopA, FootA, TopB, FootB, GroupEmbankment, FVector(OutA * 0.3, 1.0));
			}
			if (bDeck)
			{
				AddQuad(RA - FVector(0, 0, Deck), LA - FVector(0, 0, Deck), RB - FVector(0, 0, Deck), LB - FVector(0, 0, Deck),
					GroupConcrete, -FVector::UpVector);
			}
		}

		if (bDeck && bHasZ)
		{
			// Barandas de hormigón a los dos lados (cara de adentro, techo, cara de afuera).
			const double BarrierW = Structures.BarrierWidthM * 100.0;
			const double BarrierH = Structures.BarrierHeightM * 100.0;
			for (const double Side : {1.0, -1.0})
			{
				const double Outer = Side * Width * 0.5;
				const double Inner = Side * (Width * 0.5 - BarrierW);
				AddStrip(Line, 0.0, Line.Length(), (Outer + Inner) * 0.5, BarrierW, GroupConcrete, BarrierH);
				for (int32 Index = 0; Index + 1 < N; ++Index)
				{
					const FVector2D& NA = Line.Normals[Index];
					const FVector2D& NB = Line.Normals[Index + 1];
					for (const double Offset : {Inner, Outer})
					{
						const FVector A(Line.Points[Index] + NA * Offset, Line.Z[Index]);
						const FVector B(Line.Points[Index + 1] + NB * Offset, Line.Z[Index + 1]);
						const double Facing = (Offset == Outer ? 1.0 : -1.0) * Side;
						AddQuad(A, A + FVector(0, 0, BarrierH), B, B + FVector(0, 0, BarrierH), GroupConcrete, FVector(NA.GetSafeNormal() * Facing, 0.0));
					}
				}
			}
			// Pilares en el eje cada PillarSpacingM donde el tablero queda alto sobre el campo.
			const double Spacing = Structures.PillarSpacingM * 100.0;
			for (double S = Spacing * 0.5; S < Line.Length(); S += Spacing)
			{
				FVector2D P, Nrm;
				double Z, G;
				Line.Sample(S, P, Nrm, Z, G);
				const double Bottom = Z - Deck;
				if (Bottom - G > Structures.PillarMinClearanceM * 100.0)
				{
					AddPillar(FVector(P, G - 100.0), Bottom - (G - 100.0), Structures.PillarSizeM * 100.0, FVector2D(-Nrm.Y, Nrm.X).GetSafeNormal());
				}
			}
		}

		if (!bPaved || !Profile.bMarkings || Profile.bStreet)
		{
			continue;
		}

		// --- Demarcación (Manual de Señalamiento Horizontal de la DNV) ---
		const double Paint = Style.PaintHeightM * 100.0;
		const double Edge_W = Profile.EdgeLineM * 100.0;
		const double Lane_W = Profile.LaneLineM * 100.0;
		// Sin pintura cerca de los cruces (nodos con 3 tramos o más).
		const double Clear = Style.JunctionClearM * 100.0;
		const double S0 = Degree.FindRef(Edge->GetStringField(TEXT("from"))) >= 3 ? Clear : 0.0;
		const double S1 = Line.Length() - (Degree.FindRef(Edge->GetStringField(TEXT("to"))) >= 3 ? Clear : 0.0);
		if (S1 - S0 < 100.0)
		{
			continue;
		}
		// "Derecha" del que circula: la del dibujo, o la otra si la mano única va al revés. En los
		// puentes, las barandas ocupan el borde: las líneas de borde se corren hacia adentro.
		const double Side = bReversed ? -1.0 : 1.0;
		const double Inset = (bDeck && bHasZ) ? Structures.BarrierWidthM * 100.0 : 0.0;

		if (bOneway)
		{
			// Calzada de mano única (autopista, autovía, ramas): banquina izquierda chica, derecha
			// grande. Bordes continuos; entre carriles, trazos blancos.
			// Ejemplo: autopista de 3 carriles -> borde izq. blanco, 2 líneas de carril, borde der. blanco.
			const double LeftShoulder = FMath::Max(Extra * 0.25, Inset);
			const double RightShoulder = FMath::Max(Extra * 0.75, Inset);
			const double LeftEdge = -Width * 0.5 + LeftShoulder;
			AddStrip(Line, S0, S1, Side * (LeftEdge + Edge_W * 0.5), Edge_W, Profile.bLeftEdgeYellow ? GroupYellow : GroupWhite, Paint);
			AddStrip(Line, S0, S1, Side * (Width * 0.5 - RightShoulder - Edge_W * 0.5), Edge_W, GroupWhite, Paint);
			for (int32 K = 1; K < Lanes; ++K)
			{
				AddDashed(Line, {FVector2D(S0, S1)}, Side * (LeftEdge + K * LaneW), Lane_W, GroupWhite, Paint);
			}
			continue;
		}

		// Doble mano: bordes blancos continuos; eje AMARILLO discontinuo donde se puede pasar y doble
		// amarilla continua donde no (curvas cerradas, puentes), extendida antes y después. Amarillo
		// = separa sentidos opuestos (así se distingue de una autopista, donde el blanco cortado
		// separa carriles del mismo sentido). Ejemplo: RN 188 de 2 carriles -> amarilla cortada al medio.
		const double Shoulder = FMath::Max(Extra * 0.5, Inset);
		const double EdgeOffset = Width * 0.5 - Shoulder - Edge_W * 0.5;
		AddStrip(Line, S0, S1, EdgeOffset, Edge_W, GroupWhite, Paint);
		AddStrip(Line, S0, S1, -EdgeOffset, Edge_W, GroupWhite, Paint);

		TArray<FVector2D> NoPass;
		const double Extend = Style.NoPassingExtendM * 100.0;
		if (bBridge)
		{
			NoPass.Add(FVector2D(0.0, Line.Length()));
		}
		for (int32 Index = 1; Index + 1 < N; ++Index)
		{
			// Radio de la curva en este punto: largo / ángulo girado. Ejemplo: 20 m girando 3° -> 382 m.
			const FVector2D In = Line.Points[Index] - Line.Points[Index - 1];
			const FVector2D Out = Line.Points[Index + 1] - Line.Points[Index];
			const double Angle = FMath::Acos(FMath::Clamp(FVector2D::DotProduct(In.GetSafeNormal(), Out.GetSafeNormal()), -1.0, 1.0));
			const double Spacing = (In.Size() + Out.Size()) * 0.5;
			if (Angle > 1e-4 && Spacing / Angle < Style.NoPassingRadiusM * 100.0)
			{
				NoPass.Add(FVector2D(Line.Dist[Index] - Extend, Line.Dist[Index] + Extend));
			}
		}
		NoPass = MergeIntervals(NoPass);
		TArray<FVector2D> Pass;
		double Cursor = S0;
		for (const FVector2D& R : NoPass)
		{
			const double A = FMath::Max(R.X, S0);
			const double B = FMath::Min(R.Y, S1);
			if (B <= A)
			{
				continue;
			}
			if (A > Cursor)
			{
				Pass.Add(FVector2D(Cursor, A));
			}
			const double Half = (Style.DoubleLineGapM * 100.0 + Lane_W) * 0.5;
			AddStrip(Line, A, B, Half, Lane_W, GroupYellow, Paint);
			AddStrip(Line, A, B, -Half, Lane_W, GroupYellow, Paint);
			Cursor = FMath::Max(Cursor, B);
		}
		if (Cursor < S1)
		{
			Pass.Add(FVector2D(Cursor, S1));
		}
		AddDashed(Line, Pass, 0.0, Lane_W, GroupYellow, Paint);
		// Rutas de 4 carriles o más sin separador: líneas de carril blancas a cada lado del eje.
		for (int32 K = 1; K < Lanes / 2; ++K)
		{
			AddDashed(Line, {FVector2D(S0, S1)}, K * LaneW, Lane_W, GroupWhite, Paint);
			AddDashed(Line, {FVector2D(S0, S1)}, -K * LaneW, Lane_W, GroupWhite, Paint);
		}
	}

	UMaterialInterface* const GroupMaterials[GroupCount] = {PavedMaterial, UnpavedMaterial, WhitePaint, YellowPaint, EmbankmentMaterial,
		ConcreteMaterial, StreetMaterial};
	for (const TPair<FIntPoint, FCellMesh>& Pair : Cells)
	{
		Meshes.Add(WriteMesh(PackageFolder, FString::Printf(TEXT("SM_Road_%d_%d"), Pair.Key.X, Pair.Key.Y), Pair.Value,
			GroupCount, GroupMaterials, GroupSlots, 400.f));
		OutLocations.Add(FVector((Pair.Key.X + 0.5) * Cell, (Pair.Key.Y + 0.5) * Cell, 0.0));
	}
	UE_LOG(LogTemp, Log, TEXT("Rutas: %.1f km en %d mallas de %.0f m; %.1f km de líneas pintadas; %d pilares"),
		TotalKm, Meshes.Num(), CellSizeM, PaintKm, Pillars);
	return Meshes;
}

TArray<UStaticMesh*> UGeoImportLibrary::BuildTerrainMeshes(const FString& TerrainJsonFile, const FString& PackageFolder,
	UMaterialInterface* Material, float HorizonCellM, float HorizonSpacingM, float HorizonDropM, TArray<FVector>& OutLocations)
{
	TArray<UStaticMesh*> Meshes;
	OutLocations.Reset();
	const TSharedPtr<FJsonObject> Header = LoadJson(TerrainJsonFile);
	if (!Header)
	{
		return Meshes;
	}
	// Grilla de alturas (metros de la región: x este, y norte), en enteros de 16 bits.
	const double X0 = Header->GetNumberField(TEXT("x0"));
	const double Y0 = Header->GetNumberField(TEXT("y0"));
	const double Spacing = Header->GetNumberField(TEXT("spacing_m"));
	const int32 NX = static_cast<int32>(Header->GetNumberField(TEXT("nx")));
	const int32 NY = static_cast<int32>(Header->GetNumberField(TEXT("ny")));
	const double BaseM = Header->GetNumberField(TEXT("base_m"));
	const double ScaleM = Header->GetNumberField(TEXT("scale_m"));
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *(FPaths::GetPath(TerrainJsonFile) / Header->GetStringField(TEXT("file"))))
		|| Bytes.Num() != NX * NY * 2)
	{
		UE_LOG(LogTemp, Error, TEXT("Terreno: falta el archivo de alturas o no tiene %d x %d puntos"), NX, NY);
		return Meshes;
	}
	const uint16* Heights = reinterpret_cast<const uint16*>(Bytes.GetData());

	// Alto (cm) en un punto (metros de la región), bilineal. Ejemplo: (0, 0) -> el mojón de inicio.
	auto HeightAt = [&](double X, double Y)
	{
		const double FX = FMath::Clamp((X - X0) / Spacing, 0.0, NX - 1.001);
		const double FY = FMath::Clamp((Y - Y0) / Spacing, 0.0, NY - 1.001);
		const int32 IX = FMath::FloorToInt(FX), IY = FMath::FloorToInt(FY);
		const double TX = FX - IX, TY = FY - IY;
		auto H = [&](int32 I, int32 J) { return BaseM + Heights[J * NX + I] * ScaleM; };
		const double A = FMath::Lerp(H(IX, IY), H(IX + 1, IY), TX);
		const double B = FMath::Lerp(H(IX, IY + 1), H(IX + 1, IY + 1), TX);
		return FMath::Lerp(A, B, TY) * 100.0;
	};

	// Una celda cuadrada de Size metros con un punto cada Step metros (Drop: hundida, en cm).
	auto BuildCell = [&](const FString& Name, double CX0, double CY0, double Size, double Step, double Drop)
	{
		const int32 Count = FMath::RoundToInt(Size / Step);
		const FVector Center((CX0 + Size * 0.5) * 100.0, -(CY0 + Size * 0.5) * 100.0, 0.0);
		FCellMesh Mesh;
		TArray<FVector3f>& V = Mesh.Vertices[0];
		for (int32 J = 0; J <= Count; ++J)
		{
			for (int32 I = 0; I <= Count; ++I)
			{
				const double X = CX0 + I * Step, Y = CY0 + J * Step;
				V.Add(FVector3f(FVector(X * 100.0, -Y * 100.0, HeightAt(X, Y) - Drop) - Center));
				// Normal por diferencias centrales (en Unreal la Y va al sur).
				const double DX = (HeightAt(X + Step, Y) - HeightAt(X - Step, Y)) / (2.0 * Step * 100.0);
				const double DY = (HeightAt(X, Y + Step) - HeightAt(X, Y - Step)) / (2.0 * Step * 100.0);
				Mesh.Normals[0].Add(FVector3f(FVector(-DX, DY, 1.0).GetSafeNormal()));
			}
		}
		const int32 Row = Count + 1;
		for (int32 J = 0; J < Count; ++J)
		{
			for (int32 I = 0; I < Count; ++I)
			{
				const int32 A = J * Row + I, B = A + 1, C = A + Row, D = C + 1;
				// Mismo criterio que las rutas: la cara de adelante da producto vectorial hacia abajo.
				for (const FIntVector& Tri : {FIntVector(A, B, C), FIntVector(C, B, D)})
				{
					const FVector3f Cross = FVector3f::CrossProduct(V[Tri.Y] - V[Tri.X], V[Tri.Z] - V[Tri.X]);
					if (Cross.Z <= 0.f)
					{
						Mesh.Indices[0].Append({Tri.X, Tri.Y, Tri.Z});
					}
					else
					{
						Mesh.Indices[0].Append({Tri.X, Tri.Z, Tri.Y});
					}
				}
			}
		}
		const TCHAR* const Slots[1] = {TEXT("Ground")};
		UMaterialInterface* const Materials[1] = {Material};
		Meshes.Add(WriteMesh(PackageFolder, Name, Mesh, 1, Materials, Slots, 400.f));
		OutLocations.Add(Center);
	};

	// Detalle: las celdas de la cabecera (cerca de las rutas).
	const double DetailCell = Header->GetNumberField(TEXT("detail_cell_m"));
	for (const TSharedPtr<FJsonValue>& Value : Header->GetArrayField(TEXT("detail_cells")))
	{
		const TArray<TSharedPtr<FJsonValue>>& Key = Value->AsArray();
		const int32 KX = static_cast<int32>(Key[0]->AsNumber()), KY = static_cast<int32>(Key[1]->AsNumber());
		BuildCell(FString::Printf(TEXT("SM_Terrain_%d_%d"), KX, KY), KX * DetailCell, KY * DetailCell, DetailCell, Spacing, 0.0);
	}
	const int32 DetailCount = Meshes.Num();
	// Horizonte: celdas grandes y hundidas (abajo del detalle). En un marco común (provincia,
	// D-051) vienen en la cabecera ("horizon_cells", grilla global): solo las de esta región.
	// Si no, todo el rectángulo.
	const TArray<TSharedPtr<FJsonValue>>* HorizonCells = nullptr;
	if (Header->TryGetArrayField(TEXT("horizon_cells"), HorizonCells))
	{
		const double HCell = Header->GetNumberField(TEXT("horizon_cell_m"));
		for (const TSharedPtr<FJsonValue>& Value : *HorizonCells)
		{
			const TArray<TSharedPtr<FJsonValue>>& Key = Value->AsArray();
			const int32 KX = static_cast<int32>(Key[0]->AsNumber()), KY = static_cast<int32>(Key[1]->AsNumber());
			BuildCell(FString::Printf(TEXT("SM_Horizon_%d_%d"), KX, KY), KX * HCell, KY * HCell, HCell, HorizonSpacingM, HorizonDropM * 100.0);
		}
	}
	else
	{
		const double XEnd = X0 + (NX - 1) * Spacing, YEnd = Y0 + (NY - 1) * Spacing;
		int32 HK = 0;
		for (double Y = Y0; Y < YEnd; Y += HorizonCellM)
		{
			for (double X = X0; X < XEnd; X += HorizonCellM)
			{
				BuildCell(FString::Printf(TEXT("SM_Horizon_%03d"), HK++), X, Y, HorizonCellM, HorizonSpacingM, HorizonDropM * 100.0);
			}
		}
	}
	UE_LOG(LogTemp, Log, TEXT("Terreno: %d celdas de detalle (%.0f m, cada %.0f m) y %d de horizonte (%.0f m, cada %.0f m)"),
		DetailCount, DetailCell, Spacing, Meshes.Num() - DetailCount, HorizonCellM, HorizonSpacingM);
	return Meshes;
}

TArray<UStaticMesh*> UGeoImportLibrary::BuildTownMeshes(const FString& TownsJsonFile, const FString& PackageFolder,
	UMaterialInterface* SidewalkMaterial, UMaterialInterface* WallMaterial, UMaterialInterface* RoofMaterial,
	float CellSizeM, TArray<FVector>& OutLocations)
{
	TArray<UStaticMesh*> Meshes;
	OutLocations.Reset();
	const TSharedPtr<FJsonObject> Root = LoadJson(TownsJsonFile);
	if (!Root)
	{
		return Meshes;
	}
	enum : int32 { Sidewalk = 0, Wall = 1, Roof = 2, Count = 3 };
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;
	const double Curb = Root->GetNumberField(TEXT("curb_m")) * 100.0;
	TMap<FIntPoint, FCellMesh> Cells;

	// Región (m, x este, y norte) -> Unreal (cm, Y al sur).
	auto ToUnreal = [](double X, double Y, double Z) { return FVector(X * 100.0, -Y * 100.0, Z * 100.0); };
	auto CellOf = [&](const FVector& P) { return FIntPoint(FMath::FloorToInt(P.X / Cell), FMath::FloorToInt(P.Y / Cell)); };
	// Triángulo mirando hacia Facing (mismo criterio que las rutas: la cara de adelante da
	// producto vectorial opuesto a hacia donde mira), en la celda Key.
	auto AddTri = [&](const FIntPoint& Key, const FVector& P0, const FVector& P1, const FVector& P2, int32 Group, const FVector& Facing)
	{
		const FVector Center((Key.X + 0.5) * Cell, (Key.Y + 0.5) * Cell, 0.0);
		FCellMesh& Mesh = Cells.FindOrAdd(Key);
		TArray<FVector3f>& V = Mesh.Vertices[Group];
		const int32 Base = V.Num();
		V.Add(FVector3f(P0 - Center));
		V.Add(FVector3f(P1 - Center));
		V.Add(FVector3f(P2 - Center));
		const FVector3f Cross = FVector3f::CrossProduct(V[Base + 1] - V[Base], V[Base + 2] - V[Base]);
		const bool bKeep = FVector3f::DotProduct(Cross, FVector3f(Facing)) <= 0.f;
		Mesh.Indices[Group].Append(bKeep ? TArray<int32>{Base, Base + 1, Base + 2} : TArray<int32>{Base, Base + 2, Base + 1});
		const FVector3f Normal = (bKeep ? -Cross : Cross).GetSafeNormal();
		Mesh.Normals[Group].Append({Normal, Normal, Normal});
	};
	// Pared vertical de A a B (en el piso), de Z0 a Z1, mirando hacia afuera del polígono.
	auto AddWall = [&](const FIntPoint& Key, const FVector2D& A, const FVector2D& B, double Z0, double Z1, int32 Group, bool bCCW)
	{
		const FVector2D Edge = B - A;
		// Afuera, en metros de la región (x este, y norte): a la derecha del lado si el anillo
		// va antihorario. En Unreal la Y se invierte.
		const FVector2D Out = bCCW ? FVector2D(Edge.Y, -Edge.X) : FVector2D(-Edge.Y, Edge.X);
		const FVector Facing(Out.X, -Out.Y, 0.0);
		const FVector A0 = ToUnreal(A.X, A.Y, Z0), A1 = ToUnreal(A.X, A.Y, Z1);
		const FVector B0 = ToUnreal(B.X, B.Y, Z0), B1 = ToUnreal(B.X, B.Y, Z1);
		AddTri(Key, A0, A1, B0, Group, Facing);
		AddTri(Key, B0, A1, B1, Group, Facing);
	};
	auto IsCCW = [](const TArray<FVector2D>& Ring)
	{
		double Area = 0.0;
		for (int32 I = 0; I < Ring.Num(); ++I)
		{
			const FVector2D& P = Ring[I];
			const FVector2D& Q = Ring[(I + 1) % Ring.Num()];
			Area += P.X * Q.Y - Q.X * P.Y;
		}
		return Area > 0.0;
	};

	// --- Manzanas: vereda (techo) y cordón alrededor ---
	int32 BlockCount = 0;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("blocks")))
	{
		const TSharedPtr<FJsonObject> Block = Value->AsObject();
		TArray<FVector> Pts;
		for (const TSharedPtr<FJsonValue>& P : Block->GetArrayField(TEXT("pts")))
		{
			const TArray<TSharedPtr<FJsonValue>>& C = P->AsArray();
			Pts.Add(ToUnreal(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber()));
		}
		if (Pts.Num() < 3)
		{
			continue;
		}
		FVector Mid = FVector::ZeroVector;
		for (const FVector& P : Pts)
		{
			Mid += P;
		}
		const FIntPoint Key = CellOf(Mid / Pts.Num());
		const TArray<TSharedPtr<FJsonValue>>& Tris = Block->GetArrayField(TEXT("tris"));
		for (int32 T = 0; T + 2 < Tris.Num(); T += 3)
		{
			AddTri(Key, Pts[static_cast<int32>(Tris[T]->AsNumber())], Pts[static_cast<int32>(Tris[T + 1]->AsNumber())],
				Pts[static_cast<int32>(Tris[T + 2]->AsNumber())], Sidewalk, FVector::UpVector);
		}
		// Cordón: el anillo de afuera (los primeros "ring" puntos), del borde de la vereda hasta 30
		// cm bajo la calle.
		const int32 RingCount = FMath::Min(static_cast<int32>(Block->GetNumberField(TEXT("ring"))), Pts.Num());
		TArray<FVector2D> Ring;
		for (int32 I = 0; I < RingCount; ++I)
		{
			Ring.Add(FVector2D(Pts[I].X / 100.0, -Pts[I].Y / 100.0));
		}
		const bool bCCW = IsCCW(Ring);
		for (int32 I = 0; I < RingCount; ++I)
		{
			const int32 J = (I + 1) % RingCount;
			const double Z = FMath::Min(Pts[I].Z, Pts[J].Z) / 100.0;
			AddWall(Key, Ring[I], Ring[J], Z - Curb / 100.0 - 0.3, Z, Sidewalk, bCCW);
		}
		++BlockCount;
	}

	// --- Edificios de OSM: paredes y techo plano ---
	int32 BuildingCount = 0;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("buildings")))
	{
		const TSharedPtr<FJsonObject> Building = Value->AsObject();
		const double Z0 = Building->GetNumberField(TEXT("z"));
		const double Z1 = Z0 + Building->GetNumberField(TEXT("h"));
		TArray<FVector2D> Ring;
		for (const TSharedPtr<FJsonValue>& P : Building->GetArrayField(TEXT("pts")))
		{
			Ring.Add(Point2(P));
		}
		if (Ring.Num() < 3)
		{
			continue;
		}
		const FIntPoint Key = CellOf(ToUnreal(Ring[0].X, Ring[0].Y, Z0));
		const bool bCCW = IsCCW(Ring);
		for (int32 I = 0; I < Ring.Num(); ++I)
		{
			AddWall(Key, Ring[I], Ring[(I + 1) % Ring.Num()], Z0 - 1.0, Z1, Wall, bCCW);
		}
		const TArray<TSharedPtr<FJsonValue>>& Tris = Building->GetArrayField(TEXT("tris"));
		for (int32 T = 0; T + 2 < Tris.Num(); T += 3)
		{
			const FVector2D& A = Ring[static_cast<int32>(Tris[T]->AsNumber())];
			const FVector2D& B = Ring[static_cast<int32>(Tris[T + 1]->AsNumber())];
			const FVector2D& C = Ring[static_cast<int32>(Tris[T + 2]->AsNumber())];
			AddTri(Key, ToUnreal(A.X, A.Y, Z1), ToUnreal(B.X, B.Y, Z1), ToUnreal(C.X, C.Y, Z1), Roof, FVector::UpVector);
		}
		++BuildingCount;
	}

	const TCHAR* const Slots[Count] = {TEXT("Sidewalk"), TEXT("Wall"), TEXT("Roof")};
	UMaterialInterface* const Materials[Count] = {SidewalkMaterial, WallMaterial, RoofMaterial};
	for (const TPair<FIntPoint, FCellMesh>& Pair : Cells)
	{
		Meshes.Add(WriteMesh(PackageFolder, FString::Printf(TEXT("SM_Town_%d_%d"), Pair.Key.X, Pair.Key.Y), Pair.Value,
			Count, Materials, Slots, 400.f));
		OutLocations.Add(FVector((Pair.Key.X + 0.5) * Cell, (Pair.Key.Y + 0.5) * Cell, 0.0));
	}
	UE_LOG(LogTemp, Log, TEXT("Pueblos: %d manzanas y %d edificios en %d mallas"), BlockCount, BuildingCount, Meshes.Num());
	return Meshes;
}

int32 UGeoImportLibrary::SpawnHouseInstances(UObject* WorldContextObject, const FString& TownsJsonFile, const FString& PackageFolder,
	UMaterialInterface* Material, float CellSizeM, const FString& FolderPath)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const TSharedPtr<FJsonObject> Root = LoadJson(TownsJsonFile);
	if (!World || !Root)
	{
		return 0;
	}
	// Caja de 1 m de lado con la base en el piso (el centro abajo): se escala a frente x fondo x alto.
	FCellMesh Box;
	const FVector Corners[8] = {{-50, -50, 0}, {50, -50, 0}, {50, 50, 0}, {-50, 50, 0}, {-50, -50, 100}, {50, -50, 100}, {50, 50, 100}, {-50, 50, 100}};
	auto Face = [&](int32 A, int32 B, int32 C, int32 D, const FVector& Facing)
	{
		for (const FIntVector& Tri : {FIntVector(A, B, C), FIntVector(A, C, D)})
		{
			TArray<FVector3f>& V = Box.Vertices[0];
			const int32 Base = V.Num();
			V.Append({FVector3f(Corners[Tri.X]), FVector3f(Corners[Tri.Y]), FVector3f(Corners[Tri.Z])});
			const FVector3f Cross = FVector3f::CrossProduct(V[Base + 1] - V[Base], V[Base + 2] - V[Base]);
			const bool bKeep = FVector3f::DotProduct(Cross, FVector3f(Facing)) <= 0.f;
			Box.Indices[0].Append(bKeep ? TArray<int32>{Base, Base + 1, Base + 2} : TArray<int32>{Base, Base + 2, Base + 1});
			const FVector3f N = FVector3f(Facing);
			Box.Normals[0].Append({N, N, N});
		}
	};
	Face(4, 5, 6, 7, FVector::UpVector);
	Face(0, 1, 5, 4, -FVector::RightVector);
	Face(1, 2, 6, 5, FVector::ForwardVector);
	Face(2, 3, 7, 6, FVector::RightVector);
	Face(3, 0, 4, 7, -FVector::ForwardVector);
	const TCHAR* const Slots[1] = {TEXT("House")};
	UMaterialInterface* const Materials[1] = {Material};
	UStaticMesh* BoxMesh = WriteMesh(PackageFolder, TEXT("SM_HouseBox"), Box, 1, Materials, Slots, 300.f);

	// Casas por celda: [x, y, z, giro, frente, fondo, alto] (metros, giro antihorario desde el este).
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;
	TMap<FIntPoint, TArray<FTransform>> ByCell;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("houses")))
	{
		const TArray<TSharedPtr<FJsonValue>>& H = Value->AsArray();
		const FVector Location(H[0]->AsNumber() * 100.0, -H[1]->AsNumber() * 100.0, H[2]->AsNumber() * 100.0 - 100.0);
		// En Unreal la Y va al sur: el giro antihorario de la región es horario acá.
		const FRotator Rotation(0.0, -H[3]->AsNumber(), 0.0);
		const FVector Scale(H[4]->AsNumber(), H[5]->AsNumber(), H[6]->AsNumber() + 1.0);   // +1 m enterrado
		ByCell.FindOrAdd(FIntPoint(FMath::FloorToInt(Location.X / Cell), FMath::FloorToInt(Location.Y / Cell)))
			.Add(FTransform(Rotation, Location, Scale));
	}
	int32 Total = 0;
	for (TPair<FIntPoint, TArray<FTransform>>& Pair : ByCell)
	{
		const FVector Center((Pair.Key.X + 0.5) * Cell, (Pair.Key.Y + 0.5) * Cell, 0.0);
		AActor* Actor = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(Center));
		UInstancedStaticMeshComponent* Instances = NewObject<UInstancedStaticMeshComponent>(Actor, TEXT("Houses"));
		Instances->SetMobility(EComponentMobility::Static);
		Instances->SetStaticMesh(BoxMesh);
		Instances->SetVisibleInRayTracing(false);
		Actor->SetRootComponent(Instances);
		Actor->AddInstanceComponent(Instances);
		Instances->RegisterComponent();
		Actor->SetActorLocation(Center);
		for (FTransform& T : Pair.Value)
		{
			T.SetLocation(T.GetLocation() - Center);
		}
		Instances->AddInstances(Pair.Value, false);
		Actor->SetActorLabel(FString::Printf(TEXT("Houses_%d_%d"), Pair.Key.X, Pair.Key.Y));
		Actor->SetFolderPath(FName(*FolderPath));
		Total += Pair.Value.Num();
	}
	UE_LOG(LogTemp, Log, TEXT("Casas generadas: %d en %d celdas"), Total, ByCell.Num());
	return Total;
}

bool UGeoImportLibrary::ImportFieldZones(const FString& ZonesPngFile, const FString& MetaJsonFile, UFieldZoneMap* Target)
{
	const TSharedPtr<FJsonObject> Meta = LoadJson(MetaJsonFile);
	FImage Image;
	if (!Target || !Meta || !FImageUtils::LoadImage(*ZonesPngFile, Image))
	{
		UE_LOG(LogTemp, Error, TEXT("No se pudo leer el mapa de zonas %s"), *ZonesPngFile);
		return false;
	}
	// Los valores del PNG son códigos (zona x 60), no colores: se leen tal cual, sin pasar de
	// sRGB a lineal (si no, el 180 de "lote" llega como 116 y se lee "orilla").
	Image.GammaSpace = EGammaSpace::Linear;
	FImage Gray;
	Image.CopyTo(Gray, ERawImageFormat::G8, EGammaSpace::Linear);
	const TSharedPtr<FJsonObject> Zones = Meta->GetObjectField(TEXT("zones"));
	const double PixelM = Zones->GetNumberField(TEXT("px_m"));
	Target->Modify();
	// Columna 0 = oeste (x0); fila 0 = norte (y1) = la Y más chica de Unreal (Y = -y).
	Target->OriginCm = FVector2D(Meta->GetNumberField(TEXT("x0")) * 100.0, -Meta->GetNumberField(TEXT("y1")) * 100.0);
	Target->PixelCm = PixelM * 100.0;
	Target->Width = Gray.SizeX;
	Target->Height = Gray.SizeY;
	// Corridas de (zona, cantidad <= 255). El PNG trae zona x "scale" (50; 60 en los primeros, que
	// no tenían "afuera"): se redondea. Ejemplo: 150 / 50 -> 3 (lote).
	double Scale = 60.0;
	Zones->TryGetNumberField(TEXT("scale"), Scale);
	Target->Runs.Reset();
	const TArrayView64<uint8> Pixels = Gray.AsG8();
	uint8 Current = 255;
	int32 Count = 0;
	for (int64 I = 0; I < Pixels.Num(); ++I)
	{
		const uint8 Zone = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt32(Pixels[I] / Scale), 0, 5));
		if (Zone == Current && Count < 255)
		{
			++Count;
			continue;
		}
		if (Count > 0)
		{
			Target->Runs.Append({Current, static_cast<uint8>(Count)});
		}
		Current = Zone;
		Count = 1;
	}
	if (Count > 0)
	{
		Target->Runs.Append({Current, static_cast<uint8>(Count)});
	}
	Target->Decode();
	Target->MarkPackageDirty();
	UE_LOG(LogTemp, Log, TEXT("Zonas del campo: %d x %d cuadraditos de %.0f m, %d bytes de corridas"), Target->Width, Target->Height, PixelM, Target->Runs.Num());
	return true;
}

int32 UGeoImportLibrary::RemoveInstancesInBoxes(UObject* WorldContextObject, const FString& FolderPrefix, const TArray<FTransform>& Boxes,
	FVector2D HalfExtent)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (!World || Boxes.IsEmpty())
	{
		return 0;
	}
	// ¿El punto (mundo) cae adentro de algún rectángulo? Se pasa al marco de cada uno (sin mirar la altura).
	auto Inside = [&Boxes, HalfExtent](const FVector& P)
	{
		for (const FTransform& Box : Boxes)
		{
			const FVector L = Box.InverseTransformPositionNoScale(P);
			if (FMath::Abs(L.X) <= HalfExtent.X && FMath::Abs(L.Y) <= HalfExtent.Y)
			{
				return true;
			}
		}
		return false;
	};
	int32 Removed = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (!It->GetFolderPath().ToString().StartsWith(FolderPrefix))
		{
			continue;
		}
		TInlineComponentArray<UInstancedStaticMeshComponent*> Isms(*It);
		for (UInstancedStaticMeshComponent* Ism : Isms)
		{
			const UStaticMesh* Mesh = Ism->GetStaticMesh();
			const double Length = Mesh ? Mesh->GetBoundingBox().Max.X : 0.0;   // un paño va de su origen hacia su +X
			TArray<int32> Out;
			for (int32 I = 0; I < Ism->GetInstanceCount(); ++I)
			{
				FTransform T;
				Ism->GetInstanceTransform(I, T, true);
				const FVector End = T.TransformPosition(FVector(Length, 0.0, 0.0));
				if (Inside(T.GetLocation()) || Inside(End) || Inside((T.GetLocation() + End) * 0.5))
				{
					Out.Add(I);
				}
			}
			if (Out.Num())
			{
				It->Modify();
				Ism->Modify();
				Ism->RemoveInstances(Out);
				Removed += Out.Num();
			}
		}
	}
	return Removed;
}

int32 UGeoImportLibrary::SpawnFenceInstances(UObject* WorldContextObject, const FString& FencesJsonFile, UStaticMesh* PanelMesh,
	UStaticMesh* PostMesh, float PanelLengthM, float CellSizeM, float CullDistanceM, const FString& FolderPath)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const TSharedPtr<FJsonObject> Root = LoadJson(FencesJsonFile);
	if (!World || !Root || !PanelMesh || !PostMesh)
	{
		return 0;
	}
	const double Panel = FMath::Max(PanelLengthM, 1.f) * 100.0;
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;
	// El terreno y las rutas recién cargados (World Partition) pueden seguir compilándose en segundo
	// plano: sin terminar, todavía no tienen colisión y los rayos no encuentran el suelo (salían
	// 0 paños en varias regiones, al azar). Se espera a que terminen y se les arma la física.
	// Ejemplo: RN 188 -> antes 0 paños, con esto los ~30.000 de siempre.
	FAssetCompilingManager::Get().FinishAllCompilation();
	int32 Rebuilt = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		TInlineComponentArray<UPrimitiveComponent*> Prims(*It);
		for (UPrimitiveComponent* Prim : Prims)
		{
			if (Prim->IsRegistered() && Prim->IsCollisionEnabled() && !Prim->IsPhysicsStateCreated())
			{
				Prim->RecreatePhysicsState();
				++Rebuilt;
			}
		}
	}
	int32 Missed = 0;
	auto Ground = [World, &Missed](const FVector2D& P, double& OutZ)
	{
		FHitResult Hit;
		if (World->LineTraceSingleByObjectType(Hit, FVector(P, 500000.0), FVector(P, -100000.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			OutZ = Hit.ImpactPoint.Z;
			return true;
		}
		++Missed;
		return false;
	};
	TMap<FIntPoint, TPair<TArray<FTransform>, TArray<FTransform>>> ByCell;   // paños y postes
	int32 Panels = 0;
	for (const TSharedPtr<FJsonValue>& LineValue : Root->GetArrayField(TEXT("lines")))
	{
		// Polilínea en Unreal (cm) y su largo acumulado.
		TArray<FVector2D> Pts;
		for (const TSharedPtr<FJsonValue>& P : LineValue->AsArray())
		{
			const TArray<TSharedPtr<FJsonValue>>& XY = P->AsArray();
			Pts.Add(FVector2D(XY[0]->AsNumber() * 100.0, -XY[1]->AsNumber() * 100.0));
		}
		TArray<double> Dist = {0.0};
		for (int32 I = 1; I < Pts.Num(); ++I)
		{
			Dist.Add(Dist.Last() + FVector2D::Distance(Pts[I - 1], Pts[I]));
		}
		if (Pts.Num() < 2 || Dist.Last() < Panel * 0.5)
		{
			continue;
		}
		// Paños iguales. Ejemplo: 100 m -> 8 paños de 12,5 m.
		const int32 N = FMath::Max(1, FMath::RoundToInt32(Dist.Last() / Panel));
		TArray<FVector> Posts;
		int32 Seg = 0;
		for (int32 K = 0; K <= N; ++K)
		{
			const double S = Dist.Last() * K / N;
			while (Seg + 2 < Pts.Num() && Dist[Seg + 1] < S)
			{
				++Seg;
			}
			const double T = (S - Dist[Seg]) / FMath::Max(Dist[Seg + 1] - Dist[Seg], 1.0);
			const FVector2D P = FMath::Lerp(Pts[Seg], Pts[Seg + 1], FMath::Clamp(T, 0.0, 1.0));
			double Z;
			Posts.Add(FVector(P, Ground(P, Z) ? Z : NAN));
		}
		for (int32 K = 0; K < N; ++K)
		{
			const FVector A = Posts[K], B = Posts[K + 1];
			if (FMath::IsNaN(A.Z) || FMath::IsNaN(B.Z))
			{
				continue;
			}
			const FVector Dir = B - A;
			const FIntPoint Key(FMath::FloorToInt32(A.X / Cell), FMath::FloorToInt32(A.Y / Cell));
			ByCell.FindOrAdd(Key).Key.Add(FTransform(FRotationMatrix::MakeFromX(Dir).Rotator(), A, FVector(Dir.Size() / Panel, 1.0, 1.0)));
			++Panels;
		}
		if (!FMath::IsNaN(Posts.Last().Z))
		{
			const FVector P = Posts.Last();
			ByCell.FindOrAdd(FIntPoint(FMath::FloorToInt32(P.X / Cell), FMath::FloorToInt32(P.Y / Cell))).Value.Add(FTransform(P));
		}
	}
	for (TPair<FIntPoint, TPair<TArray<FTransform>, TArray<FTransform>>>& Pair : ByCell)
	{
		const FVector Center((Pair.Key.X + 0.5) * Cell, (Pair.Key.Y + 0.5) * Cell, 0.0);
		AActor* Actor = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(Center));
		USceneComponent* SceneRoot = NewObject<USceneComponent>(Actor, TEXT("Root"));
		SceneRoot->SetMobility(EComponentMobility::Static);
		Actor->SetRootComponent(SceneRoot);
		Actor->AddInstanceComponent(SceneRoot);
		SceneRoot->RegisterComponent();
		Actor->SetActorLocation(Center);
		for (int32 Which = 0; Which < 2; ++Which)
		{
			TArray<FTransform>& List = Which == 0 ? Pair.Value.Key : Pair.Value.Value;
			if (List.Num() == 0)
			{
				continue;
			}
			UInstancedStaticMeshComponent* Instances = NewObject<UInstancedStaticMeshComponent>(Actor, Which == 0 ? TEXT("Panels") : TEXT("Posts"));
			Instances->SetMobility(EComponentMobility::Static);
			Instances->SetStaticMesh(Which == 0 ? PanelMesh : PostMesh);
			Instances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Instances->SetVisibleInRayTracing(false);
			Instances->bAffectDistanceFieldLighting = false;
			Instances->SetCullDistances(0, static_cast<int32>(CullDistanceM * 100.f));
			Instances->SetupAttachment(SceneRoot);
			Actor->AddInstanceComponent(Instances);
			Instances->RegisterComponent();
			for (FTransform& T : List)
			{
				T.SetLocation(T.GetLocation() - Center);
			}
			Instances->AddInstances(List, false);
		}
		Actor->SetActorLabel(FString::Printf(TEXT("Fences_%d_%d"), Pair.Key.X, Pair.Key.Y));
		Actor->SetFolderPath(FName(*FolderPath));
	}
	UE_LOG(LogTemp, Log, TEXT("Alambrados: %d paños en %d celdas (%d postes sin suelo; física rehecha en %d piezas)"), Panels, ByCell.Num(), Missed, Rebuilt);
	return Panels;
}

TArray<UStaticMesh*> UGeoImportLibrary::BuildWaterMeshes(const FString& WaterJsonFile, const FString& PackageFolder,
	UMaterialInterface* LakeMaterial, UMaterialInterface* RiverMaterial, float CellSizeM, TArray<FVector>& OutLocations)
{
	TArray<UStaticMesh*> Meshes;
	const TSharedPtr<FJsonObject> Root = LoadJson(WaterJsonFile);
	if (!Root)
	{
		return Meshes;
	}
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;
	TMap<FIntPoint, FCellMesh> Cells;
	auto CellOf = [Cell](const FVector& P) { return FIntPoint(FMath::FloorToInt32(P.X / Cell), FMath::FloorToInt32(P.Y / Cell)); };
	auto CenterOf = [Cell](const FIntPoint& K) { return FVector((K.X + 0.5) * Cell, (K.Y + 0.5) * Cell, 0.0); };
	// Un triángulo (en cm del mundo) en la celda de su centro, mirando hacia arriba.
	auto AddTri = [&](int32 Group, FVector A, FVector B, FVector C)
	{
		if (FVector::CrossProduct(B - A, C - A).Z > 0.0)
		{
			Swap(B, C);   // en Unreal (Y al sur) el orden de las caras se invierte
		}
		const FIntPoint K = CellOf((A + B + C) / 3.0);
		FCellMesh& M = Cells.FindOrAdd(K);
		const FVector Center = CenterOf(K);
		for (const FVector& P : {A, B, C})
		{
			M.Indices[Group].Add(M.Vertices[Group].Num());
			M.Vertices[Group].Add(FVector3f(P - Center));
			M.Normals[Group].Add(FVector3f::UpVector);
		}
	};
	int32 Lakes = 0, Rivers = 0;
	// Lagunas y lagos: puntos [x, y] (m de la región) y triángulos; todo a la altura del agua.
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("lakes")))
	{
		const TSharedPtr<FJsonObject> Lake = Value->AsObject();
		const double Z = Lake->GetNumberField(TEXT("z")) * 100.0;
		TArray<FVector> Pts;
		for (const TSharedPtr<FJsonValue>& P : Lake->GetArrayField(TEXT("pts")))
		{
			const TArray<TSharedPtr<FJsonValue>>& XY = P->AsArray();
			Pts.Add(FVector(XY[0]->AsNumber() * 100.0, -XY[1]->AsNumber() * 100.0, Z));
		}
		const TArray<TSharedPtr<FJsonValue>>& Tris = Lake->GetArrayField(TEXT("tris"));
		for (int32 I = 0; I + 2 < Tris.Num(); I += 3)
		{
			AddTri(0, Pts[static_cast<int32>(Tris[I]->AsNumber())], Pts[static_cast<int32>(Tris[I + 1]->AsNumber())], Pts[static_cast<int32>(Tris[I + 2]->AsNumber())]);
		}
		++Lakes;
	}
	// Ríos y arroyos: cinta de su ancho a lo largo del eje, a la altura del agua de cada punto.
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("rivers")))
	{
		const TSharedPtr<FJsonObject> River = Value->AsObject();
		const double Half = River->GetNumberField(TEXT("width_m")) * 50.0;
		const TArray<TSharedPtr<FJsonValue>>& XY = River->GetArrayField(TEXT("xy"));
		const TArray<TSharedPtr<FJsonValue>>& Zs = River->GetArrayField(TEXT("z"));
		TArray<FVector> Axis;
		for (int32 I = 0; I < XY.Num(); ++I)
		{
			const TArray<TSharedPtr<FJsonValue>>& Q = XY[I]->AsArray();
			Axis.Add(FVector(Q[0]->AsNumber() * 100.0, -Q[1]->AsNumber() * 100.0, Zs[I]->AsNumber() * 100.0));
		}
		for (int32 I = 0; I + 1 < Axis.Num(); ++I)
		{
			const FVector D = (Axis[I + 1] - Axis[I]).GetSafeNormal2D();
			const FVector N(-D.Y * Half, D.X * Half, 0.0);
			AddTri(1, Axis[I] - N, Axis[I] + N, Axis[I + 1] + N);
			AddTri(1, Axis[I] - N, Axis[I + 1] + N, Axis[I + 1] - N);
		}
		++Rivers;
	}
	const TCHAR* Slots[GroupCount] = {TEXT("Lake"), TEXT("River")};
	UMaterialInterface* Materials[GroupCount] = {LakeMaterial, RiverMaterial};
	for (TPair<FIntPoint, FCellMesh>& Pair : Cells)
	{
		Meshes.Add(WriteMesh(PackageFolder, FString::Printf(TEXT("SM_Water_%d_%d"), Pair.Key.X, Pair.Key.Y), Pair.Value, 2, Materials, Slots, 1000.f));
		OutLocations.Add(CenterOf(Pair.Key));
	}
	UE_LOG(LogTemp, Log, TEXT("Agua: %d lagunas y lagos, %d ríos y arroyos, en %d mallas"), Lakes, Rivers, Meshes.Num());
	return Meshes;
}

int32 UGeoImportLibrary::ConfigureWorldPartitionStreaming(UObject* WorldContextObject, float CellSizeM, float LoadingRangeM)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	UWorldPartition* Partition = World ? World->GetWorldPartition() : nullptr;
	if (!Partition)
	{
		return 0;
	}
	// El "RuntimeHash" del World Partition (propiedad privada: por reflexión).
	const FObjectProperty* HashProp = FindFProperty<FObjectProperty>(UWorldPartition::StaticClass(), TEXT("RuntimeHash"));
	UObject* Hash = HashProp ? HashProp->GetObjectPropertyValue_InContainer(Partition) : nullptr;
	if (!Hash)
	{
		return 0;
	}
	Partition->Modify();
	Hash->Modify();
	const int64 CellCm = static_cast<int64>(CellSizeM * 100.0);
	const int64 RangeCm = static_cast<int64>(LoadingRangeM * 100.0);
	// Pone un número en una propiedad de cualquier tipo numérico. Ejemplo: "CellSize" (uint32) = 400000.
	auto SetNumber = [](UStruct* Type, void* Container, const TCHAR* Name, int64 Value)
	{
		if (FNumericProperty* Prop = FindFProperty<FNumericProperty>(Type, Name))
		{
			void* Ptr = Prop->ContainerPtrToValuePtr<void>(Container);
			if (Prop->IsFloatingPoint())
			{
				Prop->SetFloatingPointPropertyValue(Ptr, static_cast<double>(Value));
			}
			else
			{
				Prop->SetIntPropertyValue(Ptr, Value);
			}
			return true;
		}
		return false;
	};
	int32 Changed = 0;
	// Runtime Hash Set (mapas nuevos de UE 5.8): RuntimePartitions[i].MainLayer (objeto).
	if (FArrayProperty* Parts = FindFProperty<FArrayProperty>(Hash->GetClass(), TEXT("RuntimePartitions")))
	{
		FScriptArrayHelper Array(Parts, Parts->ContainerPtrToValuePtr<void>(Hash));
		const FStructProperty* Inner = CastField<FStructProperty>(Parts->Inner);
		for (int32 I = 0; Inner && I < Array.Num(); ++I)
		{
			if (const FObjectProperty* LayerProp = FindFProperty<FObjectProperty>(Inner->Struct, TEXT("MainLayer")))
			{
				if (UObject* Layer = LayerProp->GetObjectPropertyValue_InContainer(Array.GetRawPtr(I)))
				{
					Layer->Modify();
					const bool bCell = SetNumber(Layer->GetClass(), Layer, TEXT("CellSize"), CellCm);
					const bool bRange = SetNumber(Layer->GetClass(), Layer, TEXT("LoadingRange"), RangeCm);
					Changed += (bCell || bRange) ? 1 : 0;
					UE_LOG(LogTemp, Log, TEXT("World Partition: %s celda %s, radio %s"), *Layer->GetName(),
						bCell ? TEXT("cambiada") : TEXT("-"), bRange ? TEXT("cambiado") : TEXT("-"));
				}
			}
		}
	}
	// Spatial Hash (mapas viejos): Grids[i].CellSize / LoadingRange.
	if (FArrayProperty* Grids = FindFProperty<FArrayProperty>(Hash->GetClass(), TEXT("Grids")))
	{
		FScriptArrayHelper Array(Grids, Grids->ContainerPtrToValuePtr<void>(Hash));
		const FStructProperty* Inner = CastField<FStructProperty>(Grids->Inner);
		for (int32 I = 0; Inner && I < Array.Num(); ++I)
		{
			const bool bCell = SetNumber(Inner->Struct, Array.GetRawPtr(I), TEXT("CellSize"), CellCm);
			const bool bRange = SetNumber(Inner->Struct, Array.GetRawPtr(I), TEXT("LoadingRange"), RangeCm);
			Changed += (bCell || bRange) ? 1 : 0;
		}
	}
	World->GetWorldSettings()->MarkPackageDirty();
	Hash->MarkPackageDirty();
	UE_LOG(LogTemp, Log, TEXT("World Partition (%s): %d grillas con celdas de %.0f m y carga a %.0f m"),
		*Hash->GetClass()->GetName(), Changed, CellSizeM, LoadingRangeM);
	return Changed;
}

bool UGeoImportLibrary::ImportTrafficLanes(const FString& LanesJsonFile, UTrafficLaneGraph* Target)
{
	const TSharedPtr<FJsonObject> Root = LoadJson(LanesJsonFile);
	if (!Root || !Target)
	{
		return false;
	}
	// Del marco (m; x este, y norte) a Unreal (cm; X este, Y sur).
	auto ToUnreal = [](const TArray<TSharedPtr<FJsonValue>>& P)
	{
		return FVector(P[0]->AsNumber() * 100.0, -P[1]->AsNumber() * 100.0, P[2]->AsNumber() * 100.0);
	};
	auto Category = [](const FString& Name)
	{
		if (Name == TEXT("semi_motorway")) return ETrafficRoadCategory::SemiMotorway;
		if (Name == TEXT("motorway")) return ETrafficRoadCategory::Motorway;
		if (Name == TEXT("route_urban")) return ETrafficRoadCategory::RouteUrban;
		if (Name == TEXT("urban_avenue")) return ETrafficRoadCategory::UrbanAvenue;
		if (Name == TEXT("urban_street")) return ETrafficRoadCategory::UrbanStreet;
		return ETrafficRoadCategory::Rural;
	};
	auto Priority = [](const FString& Name)
	{
		if (Name == TEXT("minor")) return ETrafficPriority::Minor;
		if (Name == TEXT("right")) return ETrafficPriority::Right;
		return ETrafficPriority::Major;
	};

	Target->Region = FName(Root->GetStringField(TEXT("region")));
	Target->Segments.Reset();
	Target->Lanes.Reset();
	Target->Connectors.Reset();
	Target->Junctions.Reset();

	// 1. Cruces (primero: los tramos guardan en qué cruce empiezan y terminan, por el nodo de OSM).
	TMap<FString, int32> JunctionOfNode;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("junctions")))
	{
		const TSharedPtr<FJsonObject>& J = Value->AsObject();
		FTrafficJunction& Out = Target->Junctions.AddDefaulted_GetRef();
		double Z = 0.0;
		J->TryGetNumberField(TEXT("z"), Z);
		Out.Location = FVector(J->GetNumberField(TEXT("x")) * 100.0, -J->GetNumberField(TEXT("y")) * 100.0, Z * 100.0);
		const FString Kind = J->GetStringField(TEXT("kind"));
		Out.Kind = Kind == TEXT("roundabout") ? ETrafficJunctionKind::Roundabout : Kind == TEXT("end") ? ETrafficJunctionKind::End
			: Kind == TEXT("boundary") ? ETrafficJunctionKind::Boundary : ETrafficJunctionKind::Cross;
		const FString Control = J->GetStringField(TEXT("control"));
		Out.Control = Control == TEXT("signal") ? ETrafficControl::Signal : Control == TEXT("priority") ? ETrafficControl::Priority : ETrafficControl::None;
		Out.bSignalCandidate = J->GetBoolField(TEXT("signal_candidate"));
		Out.Group = static_cast<int32>(J->GetNumberField(TEXT("group")));
		for (const TSharedPtr<FJsonValue>& A : J->GetArrayField(TEXT("approaches")))
		{
			const TSharedPtr<FJsonObject>& AO = A->AsObject();
			FTrafficApproach& Approach = Out.Approaches.AddDefaulted_GetRef();
			Approach.Segment = static_cast<int32>(AO->GetNumberField(TEXT("segment")));
			Approach.Dir = static_cast<int8>(AO->GetNumberField(TEXT("dir")));
			Approach.HeadingDeg = AO->GetNumberField(TEXT("heading_deg"));
			Approach.Rank = static_cast<int32>(AO->GetNumberField(TEXT("rank")));
			Approach.Priority = Priority(AO->GetStringField(TEXT("priority")));
			for (const TSharedPtr<FJsonValue>& L : AO->GetArrayField(TEXT("lanes")))
			{
				Approach.Lanes.Add(static_cast<int32>(L->AsNumber()));
			}
		}
		for (const TSharedPtr<FJsonValue>& C : J->GetArrayField(TEXT("connectors")))
		{
			Out.Connectors.Add(static_cast<int32>(C->AsNumber()));
		}
		JunctionOfNode.Add(J->GetStringField(TEXT("node")), Target->Junctions.Num() - 1);
	}

	// 2. Tramos.
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("segments")))
	{
		const TSharedPtr<FJsonObject>& S = Value->AsObject();
		FTrafficSegment& Out = Target->Segments.AddDefaulted_GetRef();
		for (const TSharedPtr<FJsonValue>& P : S->GetArrayField(TEXT("pts")))
		{
			const FVector Point = ToUnreal(P->AsArray());
			Out.Dist.Add(Out.Points.Num() ? Out.Dist.Last() + FVector::Dist2D(Out.Points.Last(), Point) : 0.f);
			Out.Points.Add(Point);
		}
		Out.Category = Category(S->GetStringField(TEXT("category")));
		Out.RoadClass = FName(S->GetStringField(TEXT("class")));
		Out.Ref = FName(S->GetStringField(TEXT("ref")));
		Out.MaxSpeedKmh = S->GetNumberField(TEXT("maxspeed_kmh"));
		Out.LaneWidth = S->GetNumberField(TEXT("lane_width_m")) * 100.f;
		Out.HalfWidth = S->GetNumberField(TEXT("half_width_m")) * 100.f;
		Out.TrimStart = S->GetNumberField(TEXT("trim_start_m")) * 100.f;
		Out.TrimEnd = S->GetNumberField(TEXT("trim_end_m")) * 100.f;
		for (const TSharedPtr<FJsonValue>& R : S->GetArrayField(TEXT("no_pass")))
		{
			const TArray<TSharedPtr<FJsonValue>>& AB = R->AsArray();
			Out.NoPass.Add(FVector2f(AB[0]->AsNumber() * 100.f, AB[1]->AsNumber() * 100.f));
		}
		if (const int32* J = JunctionOfNode.Find(S->GetStringField(TEXT("from"))))
		{
			Out.FromJunction = *J;
		}
		if (const int32* J = JunctionOfNode.Find(S->GetStringField(TEXT("to"))))
		{
			Out.ToJunction = *J;
		}
		Out.bOneway = S->GetBoolField(TEXT("oneway"));
		Out.bBridge = S->GetBoolField(TEXT("bridge"));
		Out.bRoundabout = S->GetBoolField(TEXT("roundabout"));
	}

	// 3. Carriles: [tramo, sentido, índice, desplazamiento m, en la red principal].
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("lanes")))
	{
		const TArray<TSharedPtr<FJsonValue>>& L = Value->AsArray();
		FTrafficLane& Out = Target->Lanes.AddDefaulted_GetRef();
		Out.Segment = static_cast<int32>(L[0]->AsNumber());
		Out.Dir = static_cast<int8>(L[1]->AsNumber());
		Out.Index = static_cast<uint8>(L[2]->AsNumber());
		Out.Offset = L[3]->AsNumber() * 100.f;
		Out.bMain = L.Num() > 4 ? L[4]->AsNumber() > 0.5 : true;
	}

	// 4. Conectores: [carril que llega, carril que sale, cruce, giro]; la prioridad sale del brazo de llegada.
	TMap<int32, ETrafficPriority> LanePriority;
	for (const FTrafficJunction& J : Target->Junctions)
	{
		for (const FTrafficApproach& A : J.Approaches)
		{
			for (int32 L : A.Lanes)
			{
				LanePriority.Add(L, A.Priority);
			}
		}
	}
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("connectors")))
	{
		const TArray<TSharedPtr<FJsonValue>>& C = Value->AsArray();
		FTrafficConnector& Out = Target->Connectors.AddDefaulted_GetRef();
		Out.FromLane = static_cast<int32>(C[0]->AsNumber());
		Out.ToLane = static_cast<int32>(C[1]->AsNumber());
		Out.Junction = static_cast<int32>(C[2]->AsNumber());
		Out.Turn = static_cast<uint8>(C[3]->AsNumber());
		if (const ETrafficPriority* P = LanePriority.Find(Out.FromLane))
		{
			Out.Priority = *P;
		}
		if (Target->Lanes.IsValidIndex(Out.FromLane))
		{
			Target->Lanes[Out.FromLane].Next.Add(Target->Connectors.Num() - 1);
		}
	}

	Target->RebuildCache();
	Target->MarkPackageDirty();
	UE_LOG(LogTemp, Log, TEXT("Tránsito: %s"), *Target->GetSummary());
	return true;
}


// --- Ciudades (D-065): piso de las manzanas y lo que va arriba ------------------------------------------------------

TArray<UStaticMesh*> UGeoImportLibrary::BuildCityMeshes(const FString& CityJsonFile, const FString& PackageFolder,
	const TArray<UMaterialInterface*>& GroupMaterials, float CellSizeM, TArray<FVector>& OutLocations)
{
	TArray<UStaticMesh*> Meshes;
	OutLocations.Reset();
	const TSharedPtr<FJsonObject> Root = LoadJson(CityJsonFile);
	if (!Root)
	{
		return Meshes;
	}
	TArray<FString> Groups;
	for (const TSharedPtr<FJsonValue>& G : Root->GetArrayField(TEXT("groups")))
	{
		Groups.Add(G->AsString());
	}
	const int32 NumGroups = Groups.Num();
	if (GroupMaterials.Num() != NumGroups)
	{
		UE_LOG(LogTemp, Error, TEXT("BuildCityMeshes: %d materiales para %d grupos"), GroupMaterials.Num(), NumGroups);
		return Meshes;
	}
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;
	TMap<FIntPoint, FGroupedMesh> Cells;
	auto CellOf = [&](const FVector& P) { return FIntPoint(FMath::FloorToInt(P.X / Cell), FMath::FloorToInt(P.Y / Cell)); };
	auto CellCenter = [&](const FIntPoint& Key) { return FVector((Key.X + 0.5) * Cell, (Key.Y + 0.5) * Cell, 0.0); };
	auto MeshOf = [&](const FIntPoint& Key) -> FGroupedMesh&
	{
		FGroupedMesh* Found = Cells.Find(Key);
		if (!Found)
		{
			Found = &Cells.Add(Key);
			Found->SetNum(NumGroups);
		}
		return *Found;
	};
	// Región (m, x este, y norte) -> Unreal (cm, Y al sur).
	auto ToUnreal = [](double X, double Y, double Z) { return FVector(X * 100.0, -Y * 100.0, Z * 100.0); };

	// --- Superficies planas (triángulos ya hechos por el pipeline) ---
	int32 Surfaces = 0;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("surfaces")))
	{
		const TSharedPtr<FJsonObject> S = Value->AsObject();
		const int32 Group = Groups.IndexOfByKey(S->GetStringField(TEXT("group")));
		if (Group == INDEX_NONE)
		{
			continue;
		}
		const double Z = S->GetNumberField(TEXT("z"));
		// Baldosas paralelas al cordón: la UV (en metros) gira con la manzana. Ejemplo: manzana a 30° -> UV girada 30°.
		// Veredas y cazuelas: UV en metros (M_CitySidewalk); calle, cordón y pasto: de a 4 m, como las rutas (M_Region_*).
		const double Angle = FMath::DegreesToRadians(S->GetNumberField(TEXT("uv_angle")));
		const double UvM = Groups[Group].StartsWith(TEXT("sidewalk")) || Groups[Group] == TEXT("pit") ? 1.0 : 4.0;
		const double C = FMath::Cos(Angle) / UvM, Sn = FMath::Sin(Angle) / UvM;
		TArray<FVector> Pts;
		TArray<FVector2f> Uv;
		FVector Mid = FVector::ZeroVector;
		for (const TSharedPtr<FJsonValue>& P : S->GetArrayField(TEXT("pts")))
		{
			const FVector2D Q = Point2(P);
			Pts.Add(ToUnreal(Q.X, Q.Y, Z));
			Uv.Add(FVector2f(static_cast<float>(Q.X * C + Q.Y * Sn), static_cast<float>(-(-Q.X * Sn + Q.Y * C))));
			Mid += Pts.Last();
		}
		if (Pts.Num() < 3)
		{
			continue;
		}
		const FIntPoint Key = CellOf(Mid / Pts.Num());
		const FVector Center = CellCenter(Key);
		FGroupedMesh& Mesh = MeshOf(Key);
		const int32 Base = Mesh.Vertices[Group].Num();
		for (int32 I = 0; I < Pts.Num(); ++I)
		{
			Mesh.Vertices[Group].Add(FVector3f(Pts[I] - Center));
			Mesh.Normals[Group].Add(FVector3f::UpVector);
			Mesh.UVs[Group].Add(Uv[I]);
		}
		const TArray<TSharedPtr<FJsonValue>>& Tris = S->GetArrayField(TEXT("tris"));
		for (int32 T = 0; T + 2 < Tris.Num(); T += 3)
		{
			const int32 A = static_cast<int32>(Tris[T]->AsNumber());
			const int32 B = static_cast<int32>(Tris[T + 1]->AsNumber());
			const int32 D = static_cast<int32>(Tris[T + 2]->AsNumber());
			// Que mire hacia arriba (en Unreal la Y se invierte, así que el orden del pipeline puede quedar al revés).
			const FVector Cross = FVector::CrossProduct(Pts[B] - Pts[A], Pts[D] - Pts[A]);
			Mesh.Indices[Group].Append(Cross.Z <= 0.0 ? TArray<int32>{Base + A, Base + B, Base + D} : TArray<int32>{Base + A, Base + D, Base + B});
		}
		++Surfaces;
	}

	// --- Paredes verticales: la cara del cordón (mira a la calle) y el borde de las cazuelas (mira adentro) ---
	int32 Walls = 0;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("walls")))
	{
		const TSharedPtr<FJsonObject> W = Value->AsObject();
		const int32 Group = Groups.IndexOfByKey(W->GetStringField(TEXT("group")));
		if (Group == INDEX_NONE)
		{
			continue;
		}
		TArray<FVector2D> Ring;
		for (const TSharedPtr<FJsonValue>& P : W->GetArrayField(TEXT("ring")))
		{
			Ring.Add(Point2(P));
		}
		if (Ring.Num() < 3)
		{
			continue;
		}
		double Area = 0.0;
		for (int32 I = 0; I < Ring.Num(); ++I)
		{
			Area += Ring[I].X * Ring[(I + 1) % Ring.Num()].Y - Ring[(I + 1) % Ring.Num()].X * Ring[I].Y;
		}
		const bool bOut = W->GetStringField(TEXT("facing")) == TEXT("out");
		const double Z0 = W->GetNumberField(TEXT("z0")), Z1 = W->GetNumberField(TEXT("z1"));
		const FIntPoint Key = CellOf(ToUnreal(Ring[0].X, Ring[0].Y, Z0));
		const FVector Center = CellCenter(Key);
		FGroupedMesh& Mesh = MeshOf(Key);
		double Along = 0.0;
		for (int32 I = 0; I < Ring.Num(); ++I)
		{
			const FVector2D& A = Ring[I];
			const FVector2D& B = Ring[(I + 1) % Ring.Num()];
			const FVector2D Edge = B - A;
			// Afuera del anillo (x este, y norte): a la derecha si va antihorario. "in" = al revés.
			FVector2D Out = Area > 0.0 ? FVector2D(Edge.Y, -Edge.X) : FVector2D(-Edge.Y, Edge.X);
			Out = (bOut ? Out : -Out).GetSafeNormal();
			const FVector3f N(Out.X, -Out.Y, 0.f);
			const FVector Corners[4] = {ToUnreal(A.X, A.Y, Z0), ToUnreal(B.X, B.Y, Z0), ToUnreal(B.X, B.Y, Z1), ToUnreal(A.X, A.Y, Z1)};
			const double Len = Edge.Size();
			const FVector2f Uvs[4] = {FVector2f(Along, Z0) / 4.f, FVector2f(Along + Len, Z0) / 4.f, FVector2f(Along + Len, Z1) / 4.f, FVector2f(Along, Z1) / 4.f};
			Along += Len;
			const int32 Base = Mesh.Vertices[Group].Num();
			for (int32 K = 0; K < 4; ++K)
			{
				Mesh.Vertices[Group].Add(FVector3f(Corners[K] - Center));
				Mesh.Normals[Group].Add(N);
				Mesh.UVs[Group].Add(Uvs[K]);
			}
			const FVector Cross = FVector::CrossProduct(Corners[1] - Corners[0], Corners[2] - Corners[0]);
			const bool bKeep = FVector::DotProduct(Cross, FVector(N)) <= 0.0;
			Mesh.Indices[Group].Append(bKeep ? TArray<int32>{Base, Base + 1, Base + 2, Base, Base + 2, Base + 3}
				: TArray<int32>{Base, Base + 2, Base + 1, Base, Base + 3, Base + 2});
		}
		++Walls;
	}

	TArray<const TCHAR*> Slots;
	for (const FString& G : Groups)
	{
		Slots.Add(*G);
	}
	for (const TPair<FIntPoint, FGroupedMesh>& Pair : Cells)
	{
		Meshes.Add(WriteGroupedMesh(PackageFolder, FString::Printf(TEXT("SM_City_%d_%d"), Pair.Key.X, Pair.Key.Y), Pair.Value,
			GroupMaterials.GetData(), Slots.GetData()));
		OutLocations.Add(CellCenter(Pair.Key));
	}
	UE_LOG(LogTemp, Log, TEXT("Ciudad: %d superficies y %d paredes en %d mallas"), Surfaces, Walls, Meshes.Num());
	return Meshes;
}

int32 UGeoImportLibrary::SpawnCityProps(UObject* WorldContextObject, const FString& CityJsonFile, UCityCatalog* Catalog,
	UCityLightsSpec* LightsSpec, float CellSizeM, const FString& FolderPath)
{
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const TSharedPtr<FJsonObject> Root = LoadJson(CityJsonFile);
	if (!World || !Root || !Catalog)
	{
		return 0;
	}
	const double Cell = FMath::Max(CellSizeM, 100.f) * 100.0;
	// Una instancia: dónde va y sus números propios (color de pared, cuánto se repinta, lo clara que era la pared;
	// en los faroles, el retraso). Por celda y por modelo.
	struct FInstance
	{
		FTransform Transform;
		TArray<float> Data;
	};
	struct FCellProps
	{
		TMap<FName, TArray<FInstance>> ByModel;
		TArray<FVector> LampHeads;
		TArray<float> LampDelays;
	};
	TMap<FIntPoint, FCellProps> Cells;
	auto Place = [&](const TSharedPtr<FJsonObject>& O, double Scale, double ScaleX) -> FTransform
	{
		const FVector Location(O->GetNumberField(TEXT("x")) * 100.0, -O->GetNumberField(TEXT("y")) * 100.0, O->GetNumberField(TEXT("z")) * 100.0);
		return FTransform(FRotator(0.0, O->GetNumberField(TEXT("yaw")), 0.0), Location, FVector(Scale * ScaleX, Scale, Scale));
	};
	auto CellOf = [&](const FVector& P) { return FIntPoint(FMath::FloorToInt(P.X / Cell), FMath::FloorToInt(P.Y / Cell)); };
	int32 Missing = 0;

	// Casas, edificios y muros: 7 números (R, G, B, cuánto se repinta, lo clara que era la pared, luz en las ventanas
	// 0/1 y hora en que la apaga). Ejemplo: {0.9, 0.7, 0.5, 1, 0.5, 1, 23.5} = pared crema, ventanas prendidas hasta las 23:30.
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("props")))
	{
		const TSharedPtr<FJsonObject> O = Value->AsObject();
		const FName Model(*O->GetStringField(TEXT("m")));
		const FCityModel* Entry = Catalog->Models.Find(Model);
		if (!Entry || !Entry->Mesh)
		{
			++Missing;
			continue;
		}
		const double Sx = O->HasField(TEXT("sx")) ? O->GetNumberField(TEXT("sx")) : 1.0;
		FInstance Inst{Place(O, 1.0, Sx), {}};
		const TArray<TSharedPtr<FJsonValue>>& Color = O->GetArrayField(TEXT("c"));
		Inst.Data = {static_cast<float>(Color[0]->AsNumber()), static_cast<float>(Color[1]->AsNumber()), static_cast<float>(Color[2]->AsNumber()),
			static_cast<float>(O->GetNumberField(TEXT("a"))), Entry->WallLum,
			O->HasField(TEXT("w")) ? static_cast<float>(O->GetNumberField(TEXT("w"))) : 0.f,
			O->HasField(TEXT("off")) ? static_cast<float>(O->GetNumberField(TEXT("off"))) : 0.f};
		Cells.FindOrAdd(CellOf(Inst.Transform.GetLocation())).ByModel.FindOrAdd(Model).Add(Inst);
	}
	// Faroles: 1 número (retraso en minutos, como la fotocélula) y la lámpara anotada para la luz.
	const FName LampModel(TEXT("STREETLIGHT"));
	const FCityModel* Lamp = Catalog->Models.Find(LampModel);
	FRandomStream Rng(1914);
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("lamps")))
	{
		if (!Lamp || !Lamp->Mesh)
		{
			++Missing;
			continue;
		}
		const TSharedPtr<FJsonObject> O = Value->AsObject();
		const float Delay = Rng.FRandRange(0.f, LightsSpec ? LightsSpec->SpreadMinutes : 10.f);
		FInstance Inst{Place(O, 1.0, 1.0), {Delay}};
		FCellProps& CellProps = Cells.FindOrAdd(CellOf(Inst.Transform.GetLocation()));
		CellProps.ByModel.FindOrAdd(LampModel).Add(Inst);
		CellProps.LampHeads.Add(Inst.Transform.TransformPosition(Lamp->LightOffset));
		CellProps.LampDelays.Add(Delay);
	}
	// Árboles: con su escala.
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("trees")))
	{
		const TSharedPtr<FJsonObject> O = Value->AsObject();
		const FName Model(*O->GetStringField(TEXT("m")));
		const FCityModel* Entry = Catalog->Models.Find(Model);
		if (!Entry || !Entry->Mesh)
		{
			++Missing;
			continue;
		}
		FInstance Inst{Place(O, O->GetNumberField(TEXT("s")), 1.0), {}};
		Cells.FindOrAdd(CellOf(Inst.Transform.GetLocation())).ByModel.FindOrAdd(Model).Add(Inst);
	}

	int32 Total = 0;
	for (TPair<FIntPoint, FCellProps>& Pair : Cells)
	{
		const FVector Center((Pair.Key.X + 0.5) * Cell, (Pair.Key.Y + 0.5) * Cell, 0.0);
		ACityProps* Actor = World->SpawnActor<ACityProps>(ACityProps::StaticClass(), FTransform(Center));
		if (!Actor)
		{
			continue;
		}
		Actor->LightsSpec = LightsSpec;
		Actor->LampHeads = Pair.Value.LampHeads;
		Actor->LampDelays = Pair.Value.LampDelays;
		for (TPair<FName, TArray<FInstance>>& ModelPair : Pair.Value.ByModel)
		{
			const FCityModel& Entry = Catalog->Models[ModelPair.Key];
			UHierarchicalInstancedStaticMeshComponent* Instances = NewObject<UHierarchicalInstancedStaticMeshComponent>(Actor, ModelPair.Key);
			Instances->SetMobility(EComponentMobility::Static);
			Instances->SetStaticMesh(Entry.Mesh);
			Instances->SetVisibleInRayTracing(false);
			const int32 NumData = ModelPair.Value.IsEmpty() ? 0 : ModelPair.Value[0].Data.Num();
			Instances->NumCustomDataFloats = NumData;
			// Distancia de corte por tipo (DA_CityCatalog): se desvanece en el último 20 %. Ejemplo: árboles 350 m.
			const float CullM = Entry.Kind == TEXT("tree") ? Catalog->TreeCullDistanceM
				: Entry.Kind == TEXT("lamp") ? Catalog->LampCullDistanceM : Catalog->BuildingCullDistanceM;
			if (CullM > 0.f)
			{
				Instances->SetCullDistances(static_cast<int32>(CullM * 80.f), static_cast<int32>(CullM * 100.f));
			}
			Instances->SetupAttachment(Actor->GetRootComponent());
			Actor->AddInstanceComponent(Instances);
			Instances->RegisterComponent();
			for (FInstance& Inst : ModelPair.Value)
			{
				Inst.Transform.SetLocation(Inst.Transform.GetLocation() - Center);
				const int32 Index = Instances->AddInstance(Inst.Transform, false);
				if (NumData > 0)
				{
					Instances->SetCustomData(Index, Inst.Data, false);
				}
				++Total;
			}
		}
		Actor->SetActorLabel(FString::Printf(TEXT("CityProps_%d_%d"), Pair.Key.X, Pair.Key.Y));
		Actor->SetFolderPath(FName(*FolderPath));
	}
	UE_LOG(LogTemp, Log, TEXT("Ciudad: %d instancias en %d celdas (%d sin modelo en el catálogo)"), Total, Cells.Num(), Missing);
	return Total;
}

int32 UGeoImportLibrary::ImportRoadside(const FString& RoadsideJsonFile, UFieldZoneMap* Target)
{
	const TSharedPtr<FJsonObject> Root = LoadJson(RoadsideJsonFile);
	if (!Root || !Target)
	{
		return 0;
	}
	// Región (m, x este, y norte) -> Unreal (cm, Y al sur). Ejemplo: [100, 50, 130, 52] -> (10000, -5000, 13000, -5200).
	Target->Modify();
	Target->Shoulders.Reset();
	Target->ShoulderZ.Reset();
	Target->ShoulderWidthM = Root->HasField(TEXT("width_m")) ? Root->GetNumberField(TEXT("width_m")) : 3.0;
	Target->ShoulderSlope = Root->HasField(TEXT("slope_ratio")) ? Root->GetNumberField(TEXT("slope_ratio")) : 3.0;
	for (const TSharedPtr<FJsonValue>& Value : Root->GetArrayField(TEXT("segments")))
	{
		const TArray<TSharedPtr<FJsonValue>>& S = Value->AsArray();
		Target->Shoulders.Add(FVector4f(S[0]->AsNumber() * 100.0, -S[1]->AsNumber() * 100.0, S[2]->AsNumber() * 100.0, -S[3]->AsNumber() * 100.0));
		// Alturas (cm) y lado del campo. En Unreal la Y se invierte: lo que era "izquierda" queda a la derecha.
		if (S.Num() >= 9)
		{
			Target->ShoulderZ.Add(FVector4f(S[4]->AsNumber() * 100.0, S[5]->AsNumber() * 100.0,
				(S[6]->AsNumber() + S[7]->AsNumber()) * 50.0, -S[8]->AsNumber()));
		}
	}
	if (Target->ShoulderZ.Num() != Target->Shoulders.Num())
	{
		Target->ShoulderZ.Reset();
	}
	Target->IndexShoulders();
	Target->MarkPackageDirty();
	UE_LOG(LogTemp, Log, TEXT("Banquinas: %d tramos de %.1f m de ancho"), Target->Shoulders.Num(), Target->ShoulderWidthM);
	return Target->Shoulders.Num();
}
