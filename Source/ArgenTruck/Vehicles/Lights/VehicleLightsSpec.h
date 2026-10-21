// VehicleLightsSpec.h
// Las luces (y limpiaparabrisas) de un vehículo, como DATOS (Data Asset DA_Lights_*): qué luces
// tiene, dónde van, de qué color, cuánto brillan y si proyectan luz de verdad (faros con perfil
// IES). Sirve para cualquier camión o semi: uno nuevo solo necesita su propio Data Asset.
// Ejemplo: DA_Lights_TruckMule tiene 2 bajas, 2 altas, guiños adelante/atrás/costados, 5 luces
// de gálibo en el techo, calaveras con freno, marcha atrás y 2 escobillas.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VehicleLightsSpec.generated.h"

class UMaterialInterface;
class UMaterialParameterCollection;
class UStaticMesh;
class UTextureLightProfile;

/** Para qué sirve cada luz. */
UENUM(BlueprintType)
enum class EVehicleLampFunction : uint8
{
	Position,        // luz de posición (adelante, blanca)
	LowBeam,         // baja
	HighBeam,        // alta
	TailBrake,       // atrás, roja: tenue con las luces prendidas, fuerte al frenar
	Reverse,         // marcha atrás (blanca)
	IndicatorLeft,   // guiño izquierdo (también balizas)
	IndicatorRight,  // guiño derecho (también balizas)
	SideMarker,      // laterales (ámbar), con las luces de posición
	Clearance        // gálibo (techo/esquinas), con las luces de posición
};

/** Luz de verdad que acompaña al vidrio (o ninguna: solo el vidrio brilla). */
UENUM(BlueprintType)
enum class EVehicleLightKind : uint8
{
	None,
	Point,
	Spot
};

/** Una luz del vehículo. Posiciones en el espacio de la malla, cm (X adelante, Y derecha, Z arriba). */
USTRUCT(BlueprintType)
struct FVehicleLampDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Luz")
	EVehicleLampFunction Function = EVehicleLampFunction::Position;

	/** Hueso al que va pegada (para que se mueva con él). Ejemplo: "cab" (suspensión de cabina). None = la malla. */
	UPROPERTY(EditAnywhere, Category="Luz")
	FName Bone;

	/** Centro del vidrio de la luz, cm. */
	UPROPERTY(EditAnywhere, Category="Luz")
	FVector Location = FVector::ZeroVector;

	/** Hacia dónde mira (su +X). Ejemplo: adelante (0,0,0); atrás yaw 180; costado izquierdo yaw -90. */
	UPROPERTY(EditAnywhere, Category="Luz")
	FRotator Rotation = FRotator::ZeroRotator;

	/** Tamaño del vidrio, cm (X = espesor, Y = ancho, Z = alto). */
	UPROPERTY(EditAnywhere, Category="Luz")
	FVector Size = FVector(2.f, 10.f, 10.f);

	/**
	 * Forma propia de este vidrio (vacío = la del Spec, LampMesh). Misma convención que el cubo de
	 * Unreal: 100 cm de lado centrado. Ejemplo: SM_LampRound para los faros redondos del 1114.
	 */
	UPROPERTY(EditAnywhere, Category="Luz")
	TObjectPtr<UStaticMesh> Mesh;

	/** Color de la luz (y del vidrio). Ejemplo: guiño ámbar (1, 0,45, 0,02). */
	UPROPERTY(EditAnywhere, Category="Luz")
	FLinearColor Color = FLinearColor::White;

	/** Brillo del vidrio encendido (emisivo). */
	UPROPERTY(EditAnywhere, Category="Luz", meta=(ClampMin="0"))
	float LensEmissive = 40.f;

	/** Luz de verdad: ninguna, puntual o foco (faros, marcha atrás). */
	UPROPERTY(EditAnywhere, Category="Luz proyectada")
	EVehicleLightKind LightKind = EVehicleLightKind::None;

	/** Intensidad, candelas. Ejemplo: baja 8000, alta 40000, guiño 150. */
	UPROPERTY(EditAnywhere, Category="Luz proyectada", meta=(ClampMin="0"))
	float Intensity = 1000.f;

	/** Hasta dónde llega, cm. */
	UPROPERTY(EditAnywhere, Category="Luz proyectada", meta=(ClampMin="0"))
	float AttenuationRadius = 1000.f;

	/** Ángulos del foco (interior: pleno; exterior: hasta donde llega), grados. */
	UPROPERTY(EditAnywhere, Category="Luz proyectada")
	float InnerCone = 20.f;

	UPROPERTY(EditAnywhere, Category="Luz proyectada")
	float OuterCone = 40.f;

	/** Inclinación del haz respecto del vidrio (negativo = hacia abajo). Ejemplo: baja -3°. */
	UPROPERTY(EditAnywhere, Category="Luz proyectada")
	float AimPitch = 0.f;

	/** Perfil IES (forma real del haz). Ejemplo: /Engine/EngineLightProfiles/NarrowComplex_IES. */
	UPROPERTY(EditAnywhere, Category="Luz proyectada")
	TObjectPtr<UTextureLightProfile> Profile;

	UPROPERTY(EditAnywhere, Category="Luz proyectada")
	bool bCastShadows = false;
};

/** Un limpiaparabrisas: escobilla que gira sobre el vidrio alrededor de su eje. */
USTRUCT(BlueprintType)
struct FVehicleWiperDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category="Limpiaparabrisas")
	FName Bone;

	/** Eje de giro, cm (espacio de la malla), sobre el vidrio. */
	UPROPERTY(EditAnywhere, Category="Limpiaparabrisas")
	FVector Pivot = FVector::ZeroVector;

	/** Largo de brazo + escobilla, cm. */
	UPROPERTY(EditAnywhere, Category="Limpiaparabrisas", meta=(ClampMin="1"))
	float Length = 80.f;

	/**
	 * Ángulo en reposo y cuánto barre, grados, en el plano del vidrio (que mira a +X): 0 =
	 * apuntando a +Y (derecha), 90 = hacia arriba. Ejemplo: reposo 5, barre 95.
	 */
	UPROPERTY(EditAnywhere, Category="Limpiaparabrisas")
	float RestAngle = 5.f;

	UPROPERTY(EditAnywhere, Category="Limpiaparabrisas")
	float SweepAngle = 95.f;
};

UCLASS(BlueprintType)
class UVehicleLightsSpec : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, Category="Luces")
	TArray<FVehicleLampDef> Lamps;

	UPROPERTY(EditAnywhere, Category="Limpiaparabrisas")
	TArray<FVehicleWiperDef> Wipers;

	/** Forma y material de los vidrios de las luces (M_VehicleLamp: parámetros LensColor y Emissive). */
	UPROPERTY(EditAnywhere, Category="Aspecto")
	TObjectPtr<UStaticMesh> LampMesh;

	UPROPERTY(EditAnywhere, Category="Aspecto")
	TObjectPtr<UMaterialInterface> LampMaterial;

	/** Forma y material de las escobillas. */
	UPROPERTY(EditAnywhere, Category="Aspecto")
	TObjectPtr<UStaticMesh> WiperMesh;

	UPROPERTY(EditAnywhere, Category="Aspecto")
	TObjectPtr<UMaterialInterface> WiperMaterial;

	/** Parámetros globales (MPC_Weather): "WipeTime" = cuándo pasó la escobilla (borra las gotas). */
	UPROPERTY(EditAnywhere, Category="Aspecto")
	TObjectPtr<UMaterialParameterCollection> WetParams;

	/**
	 * De día con sol pleno, cuánto queda de la luz PROYECTADA (faros, focos) y del brillo de los
	 * vidrios (0..1). El mundo usa una escala de luz no física (sol de 10 lux): sin esto, un faro
	 * real iluminaría el piso más que el sol. Al atardecer y de noche, siempre 100 %.
	 * Ejemplo: 0,008 -> de día los faros casi no se notan en el piso; 0,4 -> los vidrios se ven prendidos.
	 */
	UPROPERTY(EditAnywhere, Category="Luz de día", meta=(ClampMin="0", ClampMax="1"))
	float DaylightLightFactor = 0.008f;

	UPROPERTY(EditAnywhere, Category="Luz de día", meta=(ClampMin="0", ClampMax="1"))
	float DaylightLensFactor = 0.4f;

	/** Destellos de guiño por segundo. Reglamento: 60 a 120 por minuto -> 1,45 = 87/min. */
	UPROPERTY(EditAnywhere, Category="Tiempos", meta=(ClampMin="0.5"))
	float IndicatorHz = 1.45f;

	/** Cuánto queda la alta prendida con un toque de K (señas de luces), s. */
	UPROPERTY(EditAnywhere, Category="Tiempos", meta=(ClampMin="0.05"))
	float FlashSeconds = 0.3f;

	/** Guiño que se apaga solo: después de girar el volante más de esto, al volver a menos de CancelBelow. */
	UPROPERTY(EditAnywhere, Category="Tiempos")
	float SelfCancelAfterDegrees = 90.f;

	UPROPERTY(EditAnywhere, Category="Tiempos")
	float SelfCancelBelowDegrees = 25.f;

	/** Limpiaparabrisas: pausa del intermitente y duración de un ida-y-vuelta (lento / rápido), s. */
	UPROPERTY(EditAnywhere, Category="Tiempos", meta=(ClampMin="1"))
	float WiperIntermittentSeconds = 5.f;

	UPROPERTY(EditAnywhere, Category="Tiempos", meta=(ClampMin="0.3"))
	float WiperSlowCycleSeconds = 1.6f;

	UPROPERTY(EditAnywhere, Category="Tiempos", meta=(ClampMin="0.3"))
	float WiperFastCycleSeconds = 0.95f;
};
