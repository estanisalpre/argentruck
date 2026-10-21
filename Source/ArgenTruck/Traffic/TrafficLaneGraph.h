// TrafficLaneGraph.h
// RED DE CARRILES del tránsito de una región (Fase 8, T0; D-062, docs/TRAFFIC.md). La arma
// Tools/GeoPipeline/build_lanes.py (lanes.json) y la importa UGeoImportLibrary::ImportTrafficLanes a un
// Data Asset (Regions/<id>/Traffic/DA_TrafficLanes). Por acá anda el tránsito:
//   tramo (segment)   eje de una calle o ruta con alturas, categoría legal (art. 51), dónde no se adelanta;
//   carril (lane)     tramo + sentido + desplazamiento lateral; s = distancia desde donde empieza el carril;
//   conector          de un carril que llega a uno que sale en un cruce (la curva se calcula acá);
//   cruce (junction)  con su control (hoy prioridad; SEMÁFORO a futuro) y sus brazos de llegada.
// Ejemplo: GetLaneLocation(12, 5000) -> el punto a 50 m del comienzo del carril 12 y hacia dónde mira.
// Todo en cm de Unreal (X este, Y sur, Z arriba). En Argentina se circula por la derecha: carril 0 =
// el de la derecha.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "TrafficLaneGraph.generated.h"

/** Tipo de vía para la velocidad máxima (art. 51 de la Ley 24.449; los km/h van en una Data Table). */
UENUM(BlueprintType)
enum class ETrafficRoadCategory : uint8
{
	Rural,          // ruta o camino fuera de pueblos: autos 110, camiones 80
	SemiMotorway,   // autovía (calzadas separadas): autos 120
	Motorway,       // autopista: autos 130
	RouteUrban,     // ruta que cruza un pueblo: 60
	UrbanAvenue,    // avenida: 60
	UrbanStreet     // calle: 40
};

/** Qué es un cruce. */
UENUM(BlueprintType)
enum class ETrafficJunctionKind : uint8
{
	Cross,       // cruce de 3 o más tramos
	Roundabout,  // punto de una rotonda
	End,         // calle sin salida (se puede dar la vuelta)
	Boundary     // la región se corta acá: el tránsito entra y sale del mapa
};

/** Quién ordena el cruce. Signal todavía no se usa: el campo está para los semáforos futuros. */
UENUM(BlueprintType)
enum class ETrafficControl : uint8
{
	None,
	Priority,   // cartel / regla: ceden los de la calle menos importante, o el de la izquierda (art. 41)
	Signal      // semáforo (futuro)
};

/** Prioridad de un brazo de llegada a un cruce. */
UENUM(BlueprintType)
enum class ETrafficPriority : uint8
{
	Major,   // tiene paso (la ruta o la calle más importante)
	Minor,   // cede el paso
	Right    // todos iguales: pasa el que viene por la derecha (art. 41)
};

/** Un tramo de calle o ruta (ver arriba). */
USTRUCT()
struct FTrafficSegment
{
	GENERATED_BODY()

	/** Eje con la altura de la calzada (cm). */
	UPROPERTY() TArray<FVector> Points;
	/** Distancia acumulada a cada punto (cm). */
	UPROPERTY() TArray<float> Dist;
	UPROPERTY() ETrafficRoadCategory Category = ETrafficRoadCategory::Rural;
	/** Clase de OSM. Ejemplo: "trunk". */
	UPROPERTY() FName RoadClass;
	/** Número de ruta. Ejemplo: "RN188" (vacío en calles). */
	UPROPERTY() FName Ref;
	/** Velocidad máxima del cartel (OSM), km/h; 0 = la de la categoría. */
	UPROPERTY() float MaxSpeedKmh = 0.f;
	UPROPERTY() float LaneWidth = 350.f;
	UPROPERTY() float HalfWidth = 500.f;
	/** Recorte de cada punta para el cruce (cm): ahí el carril termina y sigue el conector. */
	UPROPERTY() float TrimStart = 0.f;
	UPROPERTY() float TrimEnd = 0.f;
	/** Tramos donde NO se adelanta: (desde, hasta) en cm a lo largo del dibujo. */
	UPROPERTY() TArray<FVector2f> NoPass;
	UPROPERTY() int32 FromJunction = INDEX_NONE;
	UPROPERTY() int32 ToJunction = INDEX_NONE;
	UPROPERTY() bool bOneway = false;
	UPROPERTY() bool bBridge = false;
	UPROPERTY() bool bRoundabout = false;

	float Length() const { return Dist.Num() ? Dist.Last() : 0.f; }
};

/** Un carril: tramo + sentido + desplazamiento lateral. */
USTRUCT()
struct FTrafficLane
{
	GENERATED_BODY()

	UPROPERTY() int32 Segment = INDEX_NONE;
	/** 1 = en el sentido del dibujo del tramo; -1 = al revés. */
	UPROPERTY() int8 Dir = 1;
	/** 0 = el de la derecha. */
	UPROPERTY() uint8 Index = 0;
	/** Desplazamiento desde el eje (cm), + = a la derecha del sentido del DIBUJO. */
	UPROPERTY() float Offset = 0.f;
	/** En la red principal (de acá se llega a todos lados): el tránsito aparece solo en esos. */
	UPROPERTY() bool bMain = true;
	/** Conectores que salen del final de este carril. */
	UPROPERTY() TArray<int32> Next;
};

/** Paso de un carril que llega a uno que sale, en un cruce o donde un tramo sigue en otro. */
USTRUCT()
struct FTrafficConnector
{
	GENERATED_BODY()

	UPROPERTY() int32 FromLane = INDEX_NONE;
	UPROPERTY() int32 ToLane = INDEX_NONE;
	/** Cruce (INDEX_NONE = solo continuación, sin cruce). */
	UPROPERTY() int32 Junction = INDEX_NONE;
	/** 0 recto, 1 derecha, 2 izquierda, 3 vuelta en U. */
	UPROPERTY() uint8 Turn = 0;
	/** Prioridad del brazo por el que llega. */
	UPROPERTY() ETrafficPriority Priority = ETrafficPriority::Major;
};

/** Un brazo de llegada a un cruce: lo que un semáforo futuro agrupa en fases. */
USTRUCT()
struct FTrafficApproach
{
	GENERATED_BODY()

	UPROPERTY() int32 Segment = INDEX_NONE;
	UPROPERTY() int8 Dir = 1;
	/** Rumbo de marcha al llegar, grados (0 = este, 90 = norte). */
	UPROPERTY() float HeadingDeg = 0.f;
	UPROPERTY() int32 Rank = 0;
	UPROPERTY() ETrafficPriority Priority = ETrafficPriority::Major;
	/** Carriles de llegada, de derecha a izquierda. */
	UPROPERTY() TArray<int32> Lanes;
};

/** Un cruce. */
USTRUCT()
struct FTrafficJunction
{
	GENERATED_BODY()

	UPROPERTY() FVector Location = FVector::ZeroVector;
	UPROPERTY() ETrafficJunctionKind Kind = ETrafficJunctionKind::Cross;
	UPROPERTY() ETrafficControl Control = ETrafficControl::Priority;
	/** Cruce de dos rutas con número distinto: ahí irá un semáforo. */
	UPROPERTY() bool bSignalCandidate = false;
	/** Cruce físico: los nodos de un mismo cruce (autovías) comparten grupo; el semáforo maneja el grupo. */
	UPROPERTY() int32 Group = INDEX_NONE;
	UPROPERTY() TArray<FTrafficApproach> Approaches;
	UPROPERTY() TArray<int32> Connectors;
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UTrafficLaneGraph : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Región. Ejemplo: "RN188". */
	UPROPERTY(VisibleAnywhere, Category="Tránsito")
	FName Region;

	UPROPERTY() TArray<FTrafficSegment> Segments;
	UPROPERTY() TArray<FTrafficLane> Lanes;
	UPROPERTY() TArray<FTrafficConnector> Connectors;
	UPROPERTY() TArray<FTrafficJunction> Junctions;

	/** Resumen para pruebas. Ejemplo: "RN188: 8354 tramos, 16644 carriles (1836 km), 31024 conectores, 4370 cruces". */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	FString GetSummary() const;

	/** Largo útil del carril (cm): el tramo sin los recortes de los cruces. */
	float GetLaneLength(int32 Lane) const;

	/** Punto del carril a S cm de su comienzo (en su sentido de marcha) y hacia dónde va. */
	FVector GetLaneLocation(int32 Lane, float S, FVector* OutDirection = nullptr) const;

	/**
	 * Punto del conector (curva de un carril al otro) para T de 0 a 1. Curva suave que sale en la
	 * dirección del carril que llega y entra en la del que sale. Ejemplo: T = 0,5 -> el medio del giro.
	 */
	FVector GetConnectorLocation(int32 Connector, float T, FVector* OutDirection = nullptr) const;

	/** Largo aproximado del conector (cm). */
	float GetConnectorLength(int32 Connector) const;

	/**
	 * ¿Dos conectores del mismo cruce se pisan? Sí si sus curvas se cruzan o si terminan en el mismo carril
	 * (se juntan). Los que salen del mismo carril, no (van en fila: eso lo resuelve seguir al de adelante).
	 * Ejemplo: en un cruce en "+", el que sigue derecho por la ruta y el que cruza desde la calle -> sí.
	 */
	bool ConnectorsConflict(int32 A, int32 B) const;

	/** Rumbo del conector al empezar (grados, 0 = este, 90 = norte, como el pipeline). */
	float ConnectorHeadingDeg(int32 Connector) const;

	/** ¿Se puede adelantar en este punto del carril? (curvas, puentes y cerca de cruces: no). */
	bool CanOvertakeAt(int32 Lane, float S) const;

	/**
	 * Carril más cercano a un punto (a menos de MaxDistance cm de su línea), y a qué distancia S de su
	 * comienzo queda. Si Forward no es cero, solo carriles que van más o menos para ese lado.
	 * Ejemplo: el camión del jugador en la RN 188 hacia el oeste -> el carril de su mano, S = 1234 m.
	 */
	bool FindNearestLane(const FVector& Location, const FVector& Forward, float MaxDistance, int32& OutLane, float& OutS,
		bool bOnlyMain = true) const;

	/** Carriles de un tramo (de los dos sentidos). */
	const TArray<int32>& GetSegmentLanes(int32 Segment) const;

	/** Tramos que pasan a menos de Radius cm de un punto (usa una grilla armada al cargar). */
	void FindSegmentsNear(const FVector& Location, float Radius, TArray<int32>& OutSegments) const;

	virtual void PostLoad() override;

	/** Rearma lo que se calcula al cargar (grilla de búsqueda). Llamar después de importar. */
	void RebuildCache();

private:
	/** Distancia a lo largo del DIBUJO del tramo para un punto del carril. */
	float SegmentS(const FTrafficLane& L, float S) const;

	/** Punto del eje del tramo a SegS cm, y su dirección (según el dibujo). */
	FVector SegmentPoint(const FTrafficSegment& Seg, float SegS, FVector& OutDir) const;

	static constexpr float GridCm = 20000.f;   // celdas de 200 m
	TMap<FIntPoint, TArray<int32>> Grid;
	TArray<TArray<int32>> SegmentLanes;
	TArray<float> ConnectorLengths;   // calculados al cargar (medir la curva cada vez era caro)
	mutable TMap<uint64, bool> ConflictCache;   // conflictos ya calculados (par de conectores)
};
