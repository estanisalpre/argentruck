// SignFontLibrary.h
// Arma la fuente de los CARTELES DE RUTA (D-069) para el texto en el mundo (UTextRenderComponent), desde las letras
// que dibuja Tools/UI/make_sign_font.py (T_SignFont.png + SignFont.json). Python no puede hacerlo: la lista de
// texturas de una fuente no se puede tocar desde Python.
// Ejemplo (Python): unreal.SignFontLibrary.build_offline_font("/Game/ArgenTruck/World/Signs/F_RoadSign", textura,
//                   ".../SourceArt/Fonts/Barlow/SignFont.json") -> fuente con las 191 letras de Latin-1.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SignFontLibrary.generated.h"

class UFont;
class UTexture2D;

UCLASS()
class USignFontLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Crea (o rehace) una fuente "offline" con UNA textura de letras y la tabla de un JSON:
	 * {"ascent_px", "descent_px", "chars": {"65": [u, v, ancho, alto], ...}} (códigos Latin-1, 0..255).
	 * Devuelve la fuente (sin guardar: la guarda el script) o nulo si algo falla (el motivo va al log).
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Signs")
	static UFont* BuildOfflineFont(const FString& FontAssetPath, UTexture2D* Atlas, const FString& MetricsJsonPath);
};
