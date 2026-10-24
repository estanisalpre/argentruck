// MapTravelSubsystem.h
// VIAJAR ENTRE MAPAS con un comando, para probar (D-065): "ArgenTruck.Mapa 2" lleva al mapa de prueba (la manzana de
// ciudad) y "ArgenTruck.Mapa 1" devuelve a la provincia, al lugar donde quedó el camión (al salir de un mapa se guarda
// su partida, y al volver se carga). Entre uno y otro, fundido y pantalla de carga (UFrontEndComponent).
// La lista de mapas está en DefaultGame.ini, sección [/Script/ArgenTruck.MapTravelSettings] (no hay rutas en el código).
// Opciones de cada mapa: "?Inicio=<etiqueta>" = aparecer en el PlayerStart con esa etiqueta; "?SinPartida" = ese mapa ni
// carga ni guarda partida (el de prueba: así no se toca ninguna).
// Ejemplo: +Maps=(Name="Prueba: ciudad",Map="/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot",Options="?Inicio=Ciudad?SinPartida")

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "MapTravelSubsystem.generated.h"

/** Un mapa al que se puede viajar con ArgenTruck.Mapa. */
USTRUCT()
struct FMapTravelEntry
{
	GENERATED_BODY()

	/** Nombre para el log. Ejemplo: "Buenos Aires". */
	UPROPERTY(Config, EditAnywhere, Category="Mapas")
	FString Name;

	/** Ruta del mapa. Ejemplo: "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires". */
	UPROPERTY(Config, EditAnywhere, Category="Mapas")
	FString Map;

	/** Opciones al abrirlo. Ejemplo: "?Inicio=Ciudad?SinPartida". */
	UPROPERTY(Config, EditAnywhere, Category="Mapas")
	FString Options;
};

UCLASS(Config=Game, DefaultConfig, meta=(DisplayName="Viaje entre mapas"))
class ARGENTRUCK_API UMapTravelSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** Los mapas, en orden: el primero es "ArgenTruck.Mapa 1". */
	UPROPERTY(Config, EditAnywhere, Category="Mapas")
	TArray<FMapTravelEntry> Maps;
};

UCLASS()
class ARGENTRUCK_API UMapTravelSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/**
	 * Viaja al mapa número Index (desde 1) de la lista. Con menú: fundido y pantalla de carga; sin menú (pruebas), directo.
	 * Devuelve false si no existe. Ejemplo: TravelTo(World, 2) -> mapa de prueba, junto a la manzana.
	 * ExtraOptions se suma a las del mapa. Ejemplo: "?Inicio=Garage_Junin" (Nueva partida, D-069).
	 */
	bool TravelTo(UWorld* World, int32 Index, const FString& ExtraOptions = FString());

	/** Ruta del mapa número Index (desde 1), o vacío. Ejemplo: 1 -> "/Game/ArgenTruck/Maps/Provinces/L_BuenosAires". */
	static FString GetMapPath(int32 Index);

	/** Abre el mapa ya (lo llama la pantalla de carga cuando terminó de oscurecer). */
	void OpenNow(UWorld* World);

	/** ¿Se llegó a este mapa viajando? Lo pregunta el menú al empezar (una sola vez): si es así, va directo a la carga. */
	bool ConsumeArrival();

private:
	FMapTravelEntry Pending;
	bool bArriving = false;
};
