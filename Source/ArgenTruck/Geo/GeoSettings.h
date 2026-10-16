// GeoSettings.h
// Configuración geográfica del juego: qué Data Asset tiene el mapa de la Argentina (tecla M).
// Se edita en Configuración del proyecto > Juego > Mapa de la Argentina (queda en DefaultGame.ini,
// sección [/Script/ArgenTruck.GeoSettings]), así el C++ no lleva rutas de contenido escritas.
// Ejemplo: CountryMap = /Game/ArgenTruck/Data/Geo/DA_CountryMap.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GeoSettings.generated.h"

class UCountryMapData;

UCLASS(Config=Game, DefaultConfig, meta=(DisplayName="Mapa de la Argentina"))
class UGeoSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGeoSettings* Get() { return GetDefault<UGeoSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** Datos del mapa (DA_CountryMap). */
	UPROPERTY(Config, EditAnywhere, Category="Mapa")
	TSoftObjectPtr<UCountryMapData> CountryMap;

	/** Zoom máximo del mapa (veces sobre "todo el país"). Ejemplo: 40 = se ve un partido entero. */
	UPROPERTY(Config, EditAnywhere, Category="Mapa", meta=(ClampMin="1"))
	float MaxZoom = 40.f;
};
