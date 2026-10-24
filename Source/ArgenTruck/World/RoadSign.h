// RoadSign.h
// CARTEL DE DESTINOS al costado de la ruta (D-069), como los verdes de Vialidad: chapa verde con borde blanco sobre
// dos postes galvanizados y, en cada renglón, una flecha, el nombre de la ciudad y los km que faltan.
// Sirve para todo: "próximas 3 ciudades" en la ruta, y antes de una rotonda o un cruce, hacia dónde lleva cada salida.
// Ejemplo (el de la foto del usuario):
//   ALBERDI     1  ->
//   <- G.ALVEAR 17
//   <- OBERA    25
// El modelo (chapa de 1 a 4 renglones, flecha) sale de Tools/Blender/make_road_sign.py; las medidas, la letra y los
// colores van en un URoadSignStyle (DA_RoadSignStyle). El texto es dinámico: lo pondrá el pipeline desde el grafo.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "RoadSign.generated.h"

class UFont;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
class UTextRenderComponent;

/** Hacia dónde apunta la flecha de un renglón (como la ve el que maneja). */
UENUM(BlueprintType)
enum class ERoadSignArrow : uint8
{
	None,           // sin flecha (p. ej. "próximas ciudades" por la misma ruta)
	Left,           // doblar a la izquierda (flecha a la izquierda del nombre)
	Right,          // doblar a la derecha (flecha a la derecha de los km)
	Straight,       // seguir derecho (flecha hacia arriba, a la izquierda)
	StraightLeft,   // en diagonal: salida a la izquierda más adelante (rotonda)
	StraightRight,  // en diagonal: salida a la derecha más adelante
};

/** Un renglón del cartel. Ejemplo: {"G.ALVEAR", 17, Left}. */
USTRUCT(BlueprintType)
struct FRoadSignRow
{
	GENERATED_BODY()

	/** Ciudad o pueblo (se escribe en mayúsculas). Ejemplo: "Junín". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sign")
	FText Place;

	/** Km que faltan; menos de 0 = sin número. Ejemplo: 17. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sign")
	int32 DistanceKm = -1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Sign")
	ERoadSignArrow Arrow = ERoadSignArrow::None;
};

/**
 * Modelo, letra y medidas de un tipo de cartel (cm, en el espacio del actor: +X = hacia el que lo lee, Z = arriba).
 * Las "y" se escriben con POSITIVO = a la derecha del que lee (mirando el cartel desde +X, su derecha es -Y del actor:
 * ARoadSign las invierte). Las medidas salen de RoadSign_points.json (Blender) y las pone setup_road_signs.py.
 */
UCLASS(BlueprintType)
class URoadSignStyle : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Chapa con postes según los renglones: [0] = 1 renglón ... [3] = 4 renglones. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Model")
	TArray<TObjectPtr<UStaticMesh>> PanelMeshes;

	/** Flecha blanca (apunta a la derecha del que lee). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Model")
	TObjectPtr<UStaticMesh> ArrowMesh;

	/** Letra (fuente "offline": F_RoadSign) y su material (vacío = el de texto de Unreal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Text")
	TObjectPtr<UFont> Font;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Text")
	TObjectPtr<UMaterialInterface> TextMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Text")
	FLinearColor TextColor = FLinearColor::White;

	/** Alto de las MAYÚSCULAS, cm. Ejemplo: 20. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Text", meta=(Units="cm"))
	float LetterHeight = 20.f;

	/** De la fuente: alto de la mayúscula y desde arriba de la línea hasta la mayúscula (fracciones de la línea). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Text")
	float CapRatio = 0.58f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Text")
	float CapTopRatio = 0.18f;

	/** Piso de la chapa (z del borde de abajo), alto de cada renglón y margen arriba/abajo, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float PanelBottomZ = 120.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float RowSpacing = 42.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float PanelPadding = 14.f;

	/** Cara de la chapa (x), un poco adelante para el texto y la flecha, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float FaceX = 0.f;

	/** Centro de las flechas (izquierda y derecha) y dónde empieza el nombre / termina el número, cm (y). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float ArrowLeftY = -105.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float ArrowRightY = 105.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float NameLeftY = -82.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float NameLeftNoArrowY = -112.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float KmRightY = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float KmRightNoArrowY = 112.f;

	/** Lugar libre entre el nombre y el número, cm: un nombre largo se angosta para no pisarlo. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float NameKmGap = 25.f;

	/** Ancho del número reservado (2 cifras), cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Layout", meta=(Units="cm"))
	float KmReservedWidth = 45.f;
};

UCLASS()
class ARoadSign : public AActor
{
	GENERATED_BODY()

public:
	ARoadSign();

	/** Cuántos renglones entran como mucho (modelos de 1 a 4). */
	static constexpr int32 MaxRows = 4;

	/** Cambia los renglones y rehace el cartel. Ejemplo: SetRows({{"JUNÍN", 45, Straight}}). */
	UFUNCTION(BlueprintCallable, Category="Sign")
	void SetRows(const TArray<FRoadSignRow>& NewRows);

	const TArray<FRoadSignRow>& GetRows() const { return Rows; }

protected:
	virtual void OnConstruction(const FTransform& Transform) override;

	/** Modelo, letra y medidas (DA_RoadSignStyle; lo pone BP_RoadSign). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Sign")
	TObjectPtr<URoadSignStyle> Style;

	/** Renglones de arriba hacia abajo (1 a 4). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Sign")
	TArray<FRoadSignRow> Rows;

private:
	/** Elige la chapa, ubica flechas y textos y oculta lo que sobra. */
	void Rebuild();

	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UStaticMeshComponent> Panel;

	/** Por renglón: nombre, número y flecha (MaxRows de cada uno, creados de entrada). */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TArray<TObjectPtr<UTextRenderComponent>> NameTexts;

	UPROPERTY(VisibleAnywhere, Category="Components")
	TArray<TObjectPtr<UTextRenderComponent>> KmTexts;

	UPROPERTY(VisibleAnywhere, Category="Components")
	TArray<TObjectPtr<UStaticMeshComponent>> Arrows;
};
