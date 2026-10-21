// TrafficNetwork.h
// LA RED DEL TRÁNSITO del mapa (Fase 8, T0; D-062): junta las redes de carriles de todas las regiones
// (UTrafficLaneGraph, una por región) en un actor siempre cargado ("TrafficNetwork_Province"; lo pone la
// etapa "traffic" de setup_region.py). El tránsito (UTrafficSubsystem, T1+) anda por ella, con los datos de
// Settings (DA_Traffic).
// Por ahora sirve para REVISAR los carriles: con el comando ArgenTruck.TransitoDebug 1 dibuja, alrededor
// de la cámara (también en el editor, sin jugar):
//   carriles con flechas de sentido: verde = ruta, celeste = autovía/autopista, amarillo = ruta en pueblo,
//     naranja = avenida, gris = calle; ROJO donde no se puede adelantar (doble mano);
//   conectores de los cruces: verde = tiene paso, rojo = cede, violeta = prioridad de la derecha;
//   cruces: texto con el tipo y "SEMÁFORO (futuro)" en los cruces de rutas.
// Ejemplo: ArgenTruck.TransitoDebug 1 + ArgenTruck.TransitoDebugRadio 500 -> todo a 500 m.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TrafficNetwork.generated.h"

class UTrafficLaneGraph;
class UTrafficSettings;

UCLASS()
class ARGENTRUCK_API ATrafficNetwork : public AActor
{
	GENERATED_BODY()

public:
	ATrafficNetwork();

	/** Redes de carriles de las regiones del mapa. Ejemplo: [RN188, RN7, RN8...]. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tránsito")
	TArray<TObjectPtr<UTrafficLaneGraph>> Graphs;

	/** Datos del tránsito (DA_Traffic: velocidades, tipos de vehículo, conductores). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Tránsito")
	TObjectPtr<UTrafficSettings> Settings;

	/** La red de un mapa (o nula si no tiene). */
	static ATrafficNetwork* Get(const UObject* WorldContextObject);

	virtual void Tick(float DeltaSeconds) override;

	/** También en el editor (para revisar los carriles sin jugar). */
	virtual bool ShouldTickIfViewportsOnly() const override { return true; }

	/** Resumen para pruebas: una línea por región. */
	UFUNCTION(BlueprintPure, Category="Tránsito")
	FString GetSummary() const;

	/**
	 * Dibuja la red alrededor de un punto durante unos segundos (para revisar desde un script en el
	 * editor, donde este actor no se actualiza solo). Ejemplo: DrawDebugAt(cruce, 250, 30).
	 */
	UFUNCTION(BlueprintCallable, Category="Tránsito")
	void DrawDebugAt(FVector Center, float RadiusM = 250.f, float Seconds = 30.f) const;

private:
	/** Dibuja la red alrededor de un punto (comando ArgenTruck.TransitoDebug); Seconds < 0 = un cuadro. */
	void DrawDebug(const FVector& Center, float Radius, float Seconds = -1.f) const;
};
