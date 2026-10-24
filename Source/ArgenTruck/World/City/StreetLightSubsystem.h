// StreetLightSubsystem.h
// Prende los FAROLES de las ciudades de noche (D-065). Cada celda de ciudad (ACityProps) le anota sus faroles.
//   - La LÁMPARA de todos los faroles la prende el material (M_CityLamp), con la hora que se le pasa acá a MPC_City.
//   - La LUZ de verdad (un foco hacia abajo, amarillento y tenue) solo la tienen los faroles prendidos más cercanos
//     a la cámara: una pila de focos que se reparte cada cuarto de segundo (como mucho DA_CityLights.MaxLights).
// Ejemplo: 18:35 en una ciudad -> los faroles con retraso de menos de 5 min ya están prendidos; los 40 más cercanos
// alumbran la vereda; a las 6:30 se apagan.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StreetLightSubsystem.generated.h"

class ACityProps;
class UCityLightsSpec;
class USpotLightComponent;

UCLASS()
class ARGENTRUCK_API UStreetLightSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Una celda de ciudad anota (o borra) sus faroles. */
	void Register(ACityProps* Props);
	void Unregister(ACityProps* Props);

	/** ¿Este farol está prendido a esta hora? Ejemplo: IsLampOn(19.6, 3) con OnHour 19,5 -> sí (19:36 > 19:33). */
	bool IsLampOn(float Hour, float DelayMinutes) const;

	/** Cuántos focos están alumbrando ahora (para pruebas). */
	UFUNCTION(BlueprintPure, Category="Faroles")
	int32 GetActiveLightCount() const { return ActiveLights; }

	/** Cuántos faroles hay anotados (para pruebas). */
	UFUNCTION(BlueprintPure, Category="Faroles")
	int32 GetLampCount() const;

	/** El subsistema del mundo (para Python). */
	UFUNCTION(BlueprintPure, Category="Faroles", meta=(WorldContext="WorldContextObject"))
	static UStreetLightSubsystem* Get(const UObject* WorldContextObject);

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	/** Reparte los focos entre los faroles prendidos más cercanos a la cámara. */
	void AssignLights(const FVector& Camera, float Hour);

	/** Crea la pila de focos (en un actor sin nada más) la primera vez. */
	void EnsurePool();

	/** Rearma la grilla de faroles (al anotarse o borrarse una celda de ciudad). */
	void RebuildGrid();

	/** Un farol: dónde está la lámpara y su retraso (min). */
	struct FLamp
	{
		FVector Head;
		float Delay;
	};

	TArray<TWeakObjectPtr<ACityProps>> Sources;

	/**
	 * Faroles agrupados en cuadrados del tamaño del alcance (MaxDistanceM): para repartir los focos solo se miran los 9
	 * cuadrados alrededor de la cámara, no todos los faroles de la provincia (pueden ser cientos de miles).
	 */
	TMap<FIntPoint, TArray<FLamp>> Grid;
	double GridCellCm = 0.0;
	bool bGridDirty = true;

	UPROPERTY(Transient)
	TObjectPtr<UCityLightsSpec> Spec;

	UPROPERTY(Transient)
	TObjectPtr<AActor> PoolActor;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USpotLightComponent>> Pool;

	float AssignTimer = 0.f;
	float Daylight = 0.f;      // 0 = noche, 1 = pleno día
	int32 ActiveLights = 0;
};
