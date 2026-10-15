// VehicleLightsComponent.h
// Luces y limpiaparabrisas de cualquier vehículo, armados con su Data Asset (UVehicleLightsSpec).
// Al empezar crea, para cada luz, su vidrio (que brilla) y, si corresponde, la luz de verdad
// (faros con perfil IES, marcha atrás...). Después maneja:
//  - Faros: apagadas -> posición -> bajas -> altas (CycleHeadlights); altas momentáneas mientras
//    se tiene apretado y "señas de luces" con un toque (SetHighBeamHeld).
//  - Guiños (~87 por minuto) que se apagan solos al enderezar el volante después de doblar, y
//    balizas (los dos guiños).
//  - Freno (aunque las luces estén apagadas) y marcha atrás: los pone el vehículo cada cuadro.
//  - Limpiaparabrisas: apagado -> intermitente (cada 5 s) -> lento -> rápido; al pasar, la
//    escobilla borra las gotas del parabrisas.
// Un semi enganchado copia el estado del camión (CopyStateFrom): le llega la corriente por el
// cable; suelto, todo apagado (SetPowered(false)).

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Vehicles/Lights/VehicleLightsSpec.h"
#include "VehicleLightsComponent.generated.h"

class ULocalLightComponent;
class UMaterialInstanceDynamic;
class USceneComponent;
class UStaticMeshComponent;

/** Posición de la llave de luces. */
UENUM(BlueprintType)
enum class EHeadlightMode : uint8
{
	Off,
	Position,
	Low,
	High
};

UENUM(BlueprintType)
enum class EIndicatorState : uint8
{
	None,
	Left,
	Right
};

UENUM(BlueprintType)
enum class EWiperMode : uint8
{
	Off,
	Intermittent,
	Slow,
	Fast
};

UCLASS(ClassGroup=(ArgenTruck), meta=(BlueprintSpawnableComponent))
class UVehicleLightsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UVehicleLightsComponent();

	/** Qué luces tiene este vehículo y dónde (DA_Lights_*). */
	UPROPERTY(EditAnywhere, Category="Lights")
	TObjectPtr<UVehicleLightsSpec> Spec;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// --- Mandos (los usa el vehículo con las teclas) ---

	/** L: apagadas -> posición -> bajas -> altas -> apagadas. */
	UFUNCTION(BlueprintCallable, Category="Lights")
	void CycleHeadlights();

	/** Pone la llave de luces en una posición (Blueprint, pruebas). */
	UFUNCTION(BlueprintCallable, Category="Lights")
	void SetHeadlightMode(EHeadlightMode NewMode);

	/** K: apretada = altas mientras se tenga; soltada rápido = un destello ("señas de luces"). */
	UFUNCTION(BlueprintCallable, Category="Lights")
	void SetHighBeamHeld(bool bHeld);

	/** ´ / +: guiño izquierdo / derecho (apretar de nuevo lo apaga). */
	UFUNCTION(BlueprintCallable, Category="Lights")
	void ToggleIndicator(EIndicatorState Side);

	/** B: balizas. */
	UFUNCTION(BlueprintCallable, Category="Lights")
	void ToggleHazards();

	/** P: apagado -> intermitente -> lento -> rápido -> apagado. */
	UFUNCTION(BlueprintCallable, Category="Lights")
	void CycleWipers();

	/** Estado que pone el vehículo en cada cuadro. */
	void SetBraking(bool bInBraking) { bBraking = bInBraking; }
	void SetReversing(bool bInReversing) { bReversing = bInReversing; }

	/** Ángulo del volante (grados, negativo = izquierda), para apagar solo el guiño. */
	void NotifySteeringAngle(float Degrees);

	/** Con corriente o sin (un semi suelto no tiene). */
	void SetPowered(bool bInPowered) { bPowered = bInPowered; }

	/** Copia luces, guiños (en sincronía), freno y marcha atrás de otro vehículo (el tractor). */
	void CopyStateFrom(const UVehicleLightsComponent& Source);

	// --- Para el HUD ---
	UFUNCTION(BlueprintPure, Category="Lights")
	EHeadlightMode GetHeadlightMode() const { return Mode; }

	UFUNCTION(BlueprintPure, Category="Lights")
	bool IsHighBeamOn() const;

	UFUNCTION(BlueprintPure, Category="Lights")
	EIndicatorState GetIndicator() const { return Indicator; }

	UFUNCTION(BlueprintPure, Category="Lights")
	bool AreHazardsOn() const { return bHazards; }

	/** ¿El guiño (o las balizas) está en la parte "prendida" del parpadeo? */
	UFUNCTION(BlueprintPure, Category="Lights")
	bool IsBlinkOn() const;

	UFUNCTION(BlueprintPure, Category="Lights")
	EWiperMode GetWiperMode() const { return WiperMode; }

	static FText GetHeadlightText(EHeadlightMode InMode);
	static FText GetWiperText(EWiperMode InMode);

protected:
	virtual void BeginPlay() override;

private:
	/** Una luz armada: su vidrio, su material y (si tiene) la luz de verdad. */
	struct FLampInstance
	{
		const FVehicleLampDef* Def = nullptr;
		TObjectPtr<UStaticMeshComponent> Lens;
		TObjectPtr<UMaterialInstanceDynamic> Material;
		TObjectPtr<ULocalLightComponent> Light;
		float Level = -1.f;   // último nivel aplicado (para no tocar nada si no cambió)
	};
	TArray<FLampInstance> Lamps;

	/** Cuánto de día es (0 noche .. 1 sol pleno) en la última actualización. */
	float LastDaylight = -1.f;

	/** 0 de noche, 1 con sol pleno (del reloj del día y las nubes). */
	float GetDaylight() const;

	/** Escobillas y su eje (el componente al que van pegadas). */
	struct FWiperInstance
	{
		const FVehicleWiperDef* Def = nullptr;
		TObjectPtr<UStaticMeshComponent> Blade;
	};
	TArray<FWiperInstance> WiperBlades;

	/** Raíces que siguen a cada hueso (su transformación = la de la malla al empezar). */
	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USceneComponent>> BoneRoots;

	/** Componentes creados (para que no se borren). */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UObject>> Created;

	EHeadlightMode Mode = EHeadlightMode::Off;
	bool bHighHeld = false;
	double HighHeldSince = 0.0;
	double FlashUntil = 0.0;
	EIndicatorState Indicator = EIndicatorState::None;
	bool bHazards = false;
	double BlinkStart = 0.0;
	bool bIndicatorArmed = false;
	bool bBraking = false;
	bool bReversing = false;
	bool bPowered = true;

	EWiperMode WiperMode = EWiperMode::Off;
	float WiperPhase = 0.f;        // 0..1 del ida-y-vuelta en curso
	bool bWiperMoving = false;
	float WiperWait = 0.f;         // espera del intermitente

	USceneComponent* GetBoneRoot(FName Bone);
	void BuildLamps();
	void BuildWipers();
	float GetLampLevel(EVehicleLampFunction Function) const;
	void UpdateLamps();
	void UpdateWipers(float DeltaTime);
	double Now() const;
};
