// MenuStyle.h
// DATOS DEL MENÚ PRINCIPAL Y DE LAS PANTALLAS DE CARGA (D-064), fuera del código (regla 6):
//   UMenuStyle (DA_MenuStyle): imágenes de la pantalla de carga, datos curiosos y consejos (DT_LoadingTips),
//     texto de licencias de la pantalla inicial, colores y tiempos mínimos.
//   NewGame: los datos de la pantalla de Nueva partida (DA_NewGame, ver Core/NewGameSpec.h).
//   FLoadingTipRow: una fila de DT_LoadingTips. Ejemplo: Kind "Dato", Text "La Ruta Nacional 40 es la más
//     larga del país...", Source "Wikipedia; diario Río Negro".
// Lo arma Tools/EditorPython/setup_menu.py; lo usa UFrontEndComponent.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/DataTable.h"
#include "MenuStyle.generated.h"

class UNewGameSpec;
class UTexture2D;

/** Un dato curioso o un consejo de la pantalla de carga. */
USTRUCT(BlueprintType)
struct FLoadingTipRow : public FTableRowBase
{
	GENERATED_BODY()

	/** "Dato" (¿Sabías que...?) o "Consejo". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Consejo")
	FString Kind = TEXT("Dato");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Consejo")
	FText Text;

	/** De dónde sale el dato (se muestra chiquito). Vacío en los consejos del juego. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Consejo")
	FString Source;
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UMenuStyle : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Imágenes que pasan en la pantalla de carga (por ahora capturas del juego). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Carga")
	TArray<TSoftObjectPtr<UTexture2D>> LoadingImages;

	/** Datos curiosos y consejos (filas FLoadingTipRow). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Carga")
	TObjectPtr<UDataTable> Tips;

	/** Cada cuántos segundos cambia la imagen de la pantalla de carga. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Carga", meta=(ClampMin="2"))
	float ImageSeconds = 6.f;

	/** Cada cuántos segundos cambia solo el dato curioso (además del botón "Otro dato"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Carga", meta=(ClampMin="3"))
	float TipSeconds = 9.f;

	/** Mínimo de la pantalla de carga al ir a pasear (para leer un dato). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Carga", meta=(ClampMin="0"))
	float MinLoadingSeconds = 5.f;

	/** Pantalla inicial: título, subtítulo y licencias (una por línea). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Inicio")
	FText GameTitle = FText::FromString(TEXT("CAMIONERO ARGENTINO"));

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Inicio")
	FText Subtitle = FText::FromString(TEXT("Simulador de vida camionera"));

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Inicio", meta=(MultiLine="true"))
	FText Licenses;

	/** Mínimo de la pantalla inicial (para leer las licencias), aunque todo cargue antes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Inicio", meta=(ClampMin="0"))
	float MinSplashSeconds = 4.f;

	/** Datos de "Nueva partida": ciudades, camión de arranque, plata y cinemática (DA_NewGame, D-069). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Menú")
	TObjectPtr<UNewGameSpec> NewGame;

	/** Versión que se ve abajo en el menú. Ejemplo: "Fase 8 · versión de desarrollo". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Menú")
	FText VersionText = FText::FromString(TEXT("Versión de desarrollo"));

	/** Cámara del menú: distancia al camión (m), altura (m) y vuelta completa en segundos. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Menú")
	float OrbitDistanceM = 14.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Menú")
	float OrbitHeightM = 3.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Menú", meta=(ClampMin="10"))
	float OrbitSeconds = 90.f;

	/** Colores: acento (celeste), fondo de los paneles, texto y peligro (salir, borrar). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Accent = FLinearColor(0.33f, 0.66f, 0.92f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Panel = FLinearColor(0.012f, 0.016f, 0.022f, 0.82f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Text = FLinearColor(0.95f, 0.96f, 0.97f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor TextDim = FLinearColor(0.6f, 0.65f, 0.7f, 1.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Colores")
	FLinearColor Danger = FLinearColor(1.f, 0.36f, 0.3f, 1.f);
};
