// DriverNeedsComponent.h
// Necesidades del chofer: cansancio, hambre y sed (0 = bien, 100 = al límite). Va en el
// personaje y sigue funcionando cuando está al volante (el personaje viaja sentado en la cabina).
// Suben con el tiempo (más rápido manejando) y producen efectos: parpadeos y microsueños.
// Ejemplo: tomar un agua -> ChangeNeeds(0, 0, -35) -> la sed baja 35 puntos.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DriverNeedsComponent.generated.h"

class UDriverNeedsSpec;

UCLASS(ClassGroup=(ArgenTruck), meta=(BlueprintSpawnableComponent))
class UDriverNeedsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDriverNeedsComponent();

	/** Números de las necesidades (DA_DriverNeeds). Sin Spec, no cambian. */
	UPROPERTY(EditAnywhere, Category="Needs")
	TObjectPtr<UDriverNeedsSpec> Spec;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintPure, Category="Needs")
	float GetFatigue() const { return Fatigue; }

	UFUNCTION(BlueprintPure, Category="Needs")
	float GetHunger() const { return Hunger; }

	UFUNCTION(BlueprintPure, Category="Needs")
	float GetThirst() const { return Thirst; }

	/** Suma (o resta, si es negativo) a cada necesidad, sin salir de 0..100. Ejemplo: café -> (-12, 0, -5). */
	UFUNCTION(BlueprintCallable, Category="Needs")
	void ChangeNeeds(float FatigueDelta, float HungerDelta, float ThirstDelta);

	/** Pone los tres valores (al cargar la partida o en pruebas). */
	UFUNCTION(BlueprintCallable, Category="Needs")
	void SetNeeds(float NewFatigue, float NewHunger, float NewThirst);

	/** Qué tan cerrados están los ojos ahora: 0 = abiertos, 1 = pantalla negra. Para el HUD. */
	UFUNCTION(BlueprintPure, Category="Needs")
	float GetEyesClosed() const { return EyesClosed; }

	/** ¿Está en un microsueño ahora? */
	UFUNCTION(BlueprintPure, Category="Needs")
	bool IsMicrosleeping() const { return EffectKind == EEffect::Microsleep && EffectElapsed < EffectDuration; }

	/** Nivel de aviso del Spec (para pintar las barras). */
	float GetWarningLevel() const;

	/** ¿Está tan cansado como para dormir? (Spec->SleepMinFatigue) */
	UFUNCTION(BlueprintPure, Category="Needs")
	bool IsTiredEnoughToSleep() const;

	/** Durmiendo: las necesidades no suben solas y no hay parpadeos (lo maneja el PlayerController). */
	void SetAsleep(bool bNewAsleep);
	bool IsAsleep() const { return bAsleep; }

	/**
	 * Aplica una noche de sueño. Cucheta: el cansancio baja Spec->BunkFatigueRecovery y el hambre
	 * y la sed suben un poco. Hotel: todo a 0 (descanso completo y desayuno). En los dos casos se
	 * reinician los límites "por descanso" (p. ej. los 3 cafés).
	 * Ejemplo: cucheta con 90/40/40 -> 40/56/64.
	 */
	UFUNCTION(BlueprintCallable, Category="Needs")
	void ApplySleep(bool bHotel);

	/** Horas de juego que dura una noche y su equivalente en segundos reales (para los plazos). */
	float GetSleepHours() const;
	float GetSleepRealSeconds() const;
	float GetSleepScreenSeconds() const;

	/** Cuántos de un producto se consumieron desde el último descanso. Ejemplo: "Cafe" -> 2. */
	UFUNCTION(BlueprintPure, Category="Needs")
	int32 GetConsumedSinceRest(FName ItemId) const { return ConsumedSinceRest.FindRef(ItemId); }
	void NoteConsumed(FName ItemId) { ConsumedSinceRest.FindOrAdd(ItemId)++; }
	const TMap<FName, int32>& GetConsumedSinceRestMap() const { return ConsumedSinceRest; }
	void SetConsumedSinceRest(const TMap<FName, int32>& Counts) { ConsumedSinceRest = Counts; }

protected:
	virtual void BeginPlay() override;

private:
	float Fatigue = -1.f;   // -1 = todavía sin valores (se ponen los de partida nueva en BeginPlay)
	float Hunger = 0.f;
	float Thirst = 0.f;

	/** Efecto de cansancio en curso: parpadeo o microsueño. */
	enum class EEffect : uint8 { None, Blink, Microsleep };
	EEffect EffectKind = EEffect::None;
	float EffectElapsed = 0.f;
	float EffectDuration = 0.f;
	/** Segundos hasta el próximo efecto. */
	float NextEffectIn = 0.f;
	float EyesClosed = 0.f;

	bool bAsleep = false;

	/** Consumos con límite desde el último descanso. Ejemplo: {"Cafe": 2}. */
	TMap<FName, int32> ConsumedSinceRest;

	/** Segundos de juego por segundo real: los del reloj del día, o los del Spec si no hay reloj. */
	float GetTimeScale() const;

	/** ¿El chofer está manejando? (sentado en un camión que se mueve) */
	bool IsDriving() const;

	/** Parpadeos y microsueños según el cansancio. */
	void UpdateEffects(float DeltaTime);
};
