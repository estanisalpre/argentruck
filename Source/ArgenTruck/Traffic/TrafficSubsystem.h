// TrafficSubsystem.h
// EL CEREBRO DEL TRÁNSITO (Fase 8; D-062, docs/TRAFFIC.md). Un subsistema del mundo (solo jugando) que
// lleva la lista de vehículos ("agentes": datos simples, no actores) y los mueve por la red de carriles
// (ATrafficNetwork) sin física. Cada uno tiene su actor visible (ATrafficVehicle).
// T1: cada vehículo sigue su carril a la velocidad que le toca:
//   máxima legal de la vía para su tipo (DT_SpeedLimits, art. 51) x su "perfil" de conductor, o el cartel
//   de OSM; frena ANTES de las curvas (mira ~160 m adelante) y en los cruces elige por dónde seguir (casi
//   siempre derecho por la ruta).
// T2: SIGUE AL DE ADELANTE y frena (modelo IDM): mira su camino hasta ~200 m y el primer obstáculo que
//   lo toca es su "líder": otro vehículo del tránsito que va para el mismo lado, o un vehículo o persona
//   de verdad (el camión del jugador, el acoplado, el chofer a pie) en cualquier posición. Deja ~1,5 s de
//   distancia andando y 3 m quieto: se DETIENE DETRÁS del camión parado y arranca cuando arranca. Lo que
//   está a más de 4 m de altura de su camino (un puente) no cuenta.
// T3: APARECEN Y DESAPARECEN SOLOS alrededor del jugador: tantos como pide DA_Traffic (por km de carril
//   según el tipo de vía, la hora del reloj y la ruta: RN 7/8/9 más cargadas y con más camiones), entre 500 m
//   y 1,8 km, nunca a la vista (adelante, no más cerca de 1,3 km); se van más allá de 2,3 km. Los actores se
//   reciclan (no se crean ni se destruyen andando). ArgenTruck.Transito 0 lo apaga (para medir).
// T5: CRUCES. Antes de un cruce cada uno mira quién está adentro o llegando por un camino que se pisa con el
//   suyo: si alguien ya está cruzando, espera; si llega alguien con PRIORIDAD (la ruta sobre la calle; entre
//   iguales, el que viene por la DERECHA, art. 41; el que dobla a la izquierda cede al que viene de frente), le
//   cede el paso y frena en la punta de su carril. Cuando ya no le da para frenar cómodo, "se compromete" y cruza.
//   El que cede llega despacio (25 km/h, para mirar); en cruces de pueblo sin semáforo, nadie a más de 30 (art. 51).
//   El jugador también cuenta: el que no tiene paso lo espera. Si varios se esperan en ronda, pasa el que más esperó.
// Comandos (jugando): ArgenTruck.TransitoAca [cantidad] [tipo] (adelante tuyo, en tu carril),
//   ArgenTruck.TransitoPrueba [cantidad] (alrededor, hasta 500 m), ArgenTruck.TransitoBorrar,
//   ArgenTruck.TransitoInfo (velocidades al log). Con ArgenTruck.TransitoDebug 1 cada uno muestra
//   "velocidad / objetivo km/h".
// Ejemplo: un auto en la RN 188 rural va a ~110 x 0,98 = 108 km/h; antes de la curva de entrada a un
// pueblo baja a ~60 y en el pueblo sigue a 60.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Traffic/TrafficLaneGraph.h"
#include "TrafficSubsystem.generated.h"

class ATrafficNetwork;
class ATrafficVehicle;
class UTrafficSettings;
class UTrafficVehicleSpec;

/** Un vehículo del tránsito (lo que piensa; lo que se ve es su ATrafficVehicle). */
struct FTrafficAgent
{
	int32 Id = 0;
	int32 Graph = INDEX_NONE;          // índice en ATrafficNetwork::Graphs (la región)
	int32 Lane = INDEX_NONE;           // carril actual (si está en un conector: el que acaba de dejar)
	float S = 0.f;                     // cm desde el comienzo del carril
	int32 Connector = INDEX_NONE;      // conector en el que está (cruzando), o INDEX_NONE
	float ConnS = 0.f;                 // cm recorridos del conector
	float ConnLength = 1.f;
	TArray<int32> Plan;                // próximos conectores elegidos (para mirar adelante)
	float Speed = 0.f;                 // cm/s
	float TargetSpeed = 0.f;           // cm/s, lo que quiere ahora (para el dibujo de depuración)
	float SpeedFactor = 1.f;           // perfil del conductor
	float LeaderGap = -1.f;            // cm hasta el de adelante (paragolpes a paragolpes); -1 = libre
	float LeaderSpeed = 0.f;           // cm/s del de adelante, a lo largo del camino
	bool bLeaderIsPlayer = false;      // el de adelante es el jugador (o algo de verdad, no del tránsito)
	int32 LeaderId = INDEX_NONE;       // número del de adelante (si es del tránsito; para las pruebas)
	float WaitTime = 0.f;              // s parado detrás de alguien (para la bocina, más adelante)
	bool bAuto = false;                // lo puso la aparición automática (T3), no un comando de prueba
	float ThinkTimer = 0.f;            // s hasta volver a mirar curvas y máximas que vienen (no cada cuadro)
	float CachedTarget = 0.f;          // lo que quiere ir (de la última mirada)
	float CachedBrake = 0.f;           // frenada que hacía falta (de la última mirada)
	uint8 LeaderTick = 0;              // los lejanos buscan al de adelante cada 3 cuadros
	int32 CommitConnector = INDEX_NONE; // conector del cruce que decidió cruzar (ya no frena por los demás)
	bool bYielding = false;            // está cediendo el paso (para los demás y para el dibujo)
	float JunctionWait = 0.f;          // s esperando en la punta de un cruce
	FString BlockedBy;                 // a quién le cede el paso (para las pruebas)
	int32 BlockedById = INDEX_NONE;
	float JunctionCap = 1e9f;          // velocidad permitida ahora por el cruce que viene (cm/s)
	float JunctionBrake = 0.f;         // frenada que hace falta para llegar al cruce a esa velocidad (cm/s²)
	const UTrafficVehicleSpec* Spec = nullptr;
	TWeakObjectPtr<ATrafficVehicle> Actor;
};

UCLASS()
class ARGENTRUCK_API UTrafficSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** El subsistema desde cualquier lugar con mundo (Blueprint, Python). */
	UFUNCTION(BlueprintPure, Category="Tránsito", meta=(WorldContext="WorldContextObject"))
	static UTrafficSubsystem* Get(const UObject* WorldContextObject);

	/**
	 * Pone vehículos en carriles al azar alrededor de un punto (para probar). Devuelve cuántos puso.
	 * Ejemplo: SpawnTestVehicles(junín, 10, 500) -> 10 vehículos a menos de 500 m.
	 */
	UFUNCTION(BlueprintCallable, Category="Tránsito")
	int32 SpawnTestVehicles(FVector Center, int32 Count, float RadiusM = 500.f);

	/**
	 * Pone vehículos adelante de un punto, en el carril que va para Forward (uno cada 40 m).
	 * TypeFilter elige el tipo por el nombre del Data Asset (vacío = al azar). Ejemplo: "Truck".
	 */
	UFUNCTION(BlueprintCallable, Category="Tránsito")
	int32 SpawnAhead(FVector Location, FVector Forward, int32 Count = 1, float DistanceM = 60.f, const FString& TypeFilter = TEXT(""));

	/**
	 * Punto del carril que va para Forward, DistanceM más adelante de Location, y hacia dónde mira (para
	 * pruebas: poner el camión del jugador en un carril). false = no hay carril a menos de 30 m.
	 */
	UFUNCTION(BlueprintCallable, Category="Tránsito")
	bool GetLanePointAhead(FVector Location, FVector Forward, float DistanceM, FVector& OutLocation, FRotator& OutRotation);

	/**
	 * Para pruebas sin jugador (Simulate): el tránsito aparece alrededor de este punto, mirando a Forward,
	 * en vez de alrededor del jugador. ClearTestFocus vuelve al jugador.
	 */
	UFUNCTION(BlueprintCallable, Category="Tránsito")
	void SetTestFocus(FVector Location, FVector Forward);

	UFUNCTION(BlueprintCallable, Category="Tránsito")
	void ClearTestFocus() { bTestFocus = false; }

	/**
	 * Resumen de la aparición para pruebas. Ejemplo: "objetivo 34, cerca 33, aparecieron 51 (más cerca 512 m,
	 * a la vista 0), se fueron 18, tiempo 0,41 ms por cuadro".
	 */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	FString GetStats() const;

	/** Pares de vehículos que se están pisando (sus cajas se tocan). Para pruebas: tiene que dar 0. */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	int32 GetOverlapCount() const { return CountOverlaps(nullptr); }

	/** Los pares que se pisan, con el estado de cada uno (para encontrar el porqué en una prueba). */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	FString GetOverlapReport() const;

	/** Los trabados, con su estado (para pruebas). */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	FString GetStuckReport(float Seconds = 30.f) const;

	/** Vehículos parados detrás de alguien (o en un cruce) hace más de Seconds. Para pruebas (trabas). */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	int32 GetStuckCount(float Seconds = 30.f) const;

	/**
	 * Llena YA el tránsito alrededor del jugador (la pantalla de carga lo tapa: pueden aparecer a la vista).
	 * Se llama cada cuadro mientras carga. Ejemplo: en 2 s la RN 188 ya tiene sus autos y camiones.
	 */
	void PrewarmPopulation();

	/** Cuánto del tránsito que tiene que haber ya está (0..1; 1 si no hace falta ninguno). */
	float GetPopulationFill() const { return StatTarget < 1.f ? 1.f : FMath::Clamp(StatNear / StatTarget, 0.f, 1.f); }

	/** Saca todos los vehículos. */
	UFUNCTION(BlueprintCallable, Category="Tránsito")
	void ClearAll();

	UFUNCTION(BlueprintPure, Category="Tránsito")
	int32 GetVehicleCount() const { return Agents.Num(); }

	/**
	 * Una línea por vehículo, para pruebas. Ejemplo:
	 * "3 DA_TV_TestCar Rural RN188 límite 110 objetivo 104 va a 103 km/h curva no".
	 */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	FString GetReport() const;

	// UTickableWorldSubsystem
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;

private:
	/** La red y los datos del mapa (los busca una vez). */
	ATrafficNetwork* GetNetwork();
	const UTrafficSettings* GetSettings();

	/** Agrega un vehículo en un carril. */
	bool AddAgent(int32 Graph, int32 Lane, float S, const UTrafficVehicleSpec* Spec);

	/** Tipo al azar según el peso de cada uno (o el que coincide con el filtro). */
	const UTrafficVehicleSpec* PickSpec(const FString& Filter) const;

	/** Máxima (cm/s) para este vehículo en este carril: tabla del art. 51 o el cartel de OSM, x su perfil. */
	float SpeedLimit(const FTrafficAgent& A, const UTrafficLaneGraph& G, int32 Lane) const;

	/** Elige los próximos conectores hasta tener Count planeados. */
	void ExtendPlan(FTrafficAgent& A, const UTrafficLaneGraph& G, int32 Count) const;

	/** Punto y dirección a Ahead cm por delante, siguiendo el plan. false = el camino se termina antes. */
	bool SampleAhead(const FTrafficAgent& A, const UTrafficLaneGraph& G, float Ahead, FVector& OutLocation,
		FVector& OutDirection, int32* OutLane = nullptr) const;

	/**
	 * Lo que quiere ir ahora (cm/s): máxima, curvas que vienen y fin del camino. OutBrake = frenada que
	 * hace falta YA (cm/s²) para llegar a tiempo a lo que viene (0 = ninguna).
	 */
	float DesiredSpeed(FTrafficAgent& A, const UTrafficLaneGraph& G, bool& bOutCurve, float& OutBrake) const;

	/** Algo que el tránsito no tiene que chocar, visto desde arriba (caja girada). */
	struct FObstacle
	{
		FVector Center;          // centro (cm)
		FVector2D Forward;       // hacia dónde mira
		FVector2D Half;          // medio largo y medio ancho (cm)
		FVector Velocity;        // cm/s
		float Radius = 0.f;      // radio que la contiene (para descartar rápido)
		int32 Agent = INDEX_NONE;   // vehículo del tránsito, o INDEX_NONE = de verdad (jugador)
	};

	/** Arma la lista de obstáculos del cuadro: los vehículos del tránsito y los Pawn (jugador, camión, acoplado). */
	void BuildObstacles();

	/** Busca el primer obstáculo en el camino de un vehículo: distancia (paragolpes) y su velocidad. */
	void FindLeader(FTrafficAgent& A, int32 Self, const UTrafficLaneGraph& G, const FVector& Location, const FVector& Direction) const;

	/** Cuenta los pares que se pisan; con OutLines, además los describe. */
	int32 CountOverlaps(TArray<FString>* OutLines) const;

	/** Quien usa un cruce en este cuadro: está adentro (o comprometido) o llegando. */
	struct FJunctionUser
	{
		int32 AgentId;
		int32 Connector;
		float Eta;              // s hasta llegar (0 = adentro)
		bool bInside;
		bool bYielding;
		ETrafficPriority Priority;
		uint8 Turn;
		float HeadingDeg;
	};

	/** Arma, para cada cruce, quién está adentro o llegando (cada cuadro). */
	void BuildJunctionUsers();

	/** ¿Puede entrar al cruce que viene o cede el paso? Ajusta la velocidad de entrada y la línea de pare. */
	void JunctionDecision(FTrafficAgent& A, int32 GraphIndex, const UTrafficLaneGraph& G, float DeltaTime);

	/** Avanza un cuadro. false = salió del mapa (borde) o se quedó sin camino: se saca. */
	bool Advance(FTrafficAgent& A, const UTrafficLaneGraph& G, float DeltaTime);

	void RemoveAgent(int32 Index);

	/** Dónde mira el jugador (o el foco de prueba). false = no hay jugador. */
	bool GetFocus(FVector& OutLocation, FVector& OutForward) const;

	/** Aparecer y desaparecer (cada 0,25 s): mantiene cerca del jugador la cantidad que corresponde.
	 *  bAllowInView = también a la vista y más cerca (solo con la pantalla de carga encima). */
	void UpdatePopulation(const FVector& Focus, const FVector& Forward, bool bAllowInView = false, int32 MaxAdds = 2);

	/** Rearma la lista de carriles donde puede aparecer alguien, alrededor de Focus. */
	void RefreshCandidates(const FVector& Focus);

	/** Tipo al azar según la vía: en pueblos (WeightTown) o en ruta (Weight, con más camiones en algunas rutas). */
	const UTrafficVehicleSpec* PickSpecFor(const FTrafficSegment& Seg) const;

	TWeakObjectPtr<ATrafficNetwork> Network;

	/** Velocidad máxima (km/h) por [categoría de vía][tipo de vehículo], copiada de DT_SpeedLimits al empezar. */
	float LimitKmh[6][6] = {};
	bool bLimitsReady = false;
	void CacheLimits();
	TArray<FTrafficAgent> Agents;
	TArray<FObstacle> Obstacles;
	TMap<FIntPoint, TArray<FJunctionUser>> JunctionUsers;   // (región, cruce) -> quién lo usa

	/** Actores guardados para volver a usar (ocultos, sin colisión). */
	UPROPERTY()
	TArray<TObjectPtr<ATrafficVehicle>> Pool;

	/** Un carril donde puede aparecer alguien: su peso = km de carril cerca x vehículos por km. */
	struct FCandidate
	{
		int32 Graph;
		int32 Lane;
		float Weight;
	};
	TArray<FCandidate> Candidates;
	float CandidateTotal = 0.f;      // suma de pesos = cuántos vehículos tendría que haber (a la hora pico)
	FVector CandidateCenter = FVector(1e12);
	double CandidateTime = 0.0;
	float PopulationTimer = 0.f;

	bool bTestFocus = false;
	FVector TestFocus = FVector::ZeroVector;
	FVector TestForward = FVector::ForwardVector;

	// Estadísticas (para pruebas): cuántos aparecieron y desaparecieron, el más cercano y si alguno a la vista.
	int32 StatSpawned = 0;
	int32 StatDespawned = 0;
	int32 StatInView = 0;
	float StatMinSpawnDist = 0.f;
	float StatTarget = 0.f;
	int32 StatNear = 0;
	double StatTickMs = 0.0;
	int32 NextId = 1;
	mutable FRandomStream Random{12345};   // sorteos (tipo, perfil, por dónde sigue)
};
