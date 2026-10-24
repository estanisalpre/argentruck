// NewGameSpec.h
// DATOS DE LA "NUEVA PARTIDA" (D-069, D-071), fuera del código (regla 6). Los lee la pantalla de Nueva partida del menú:
//   - las ciudades de origen: las de StartProvince que tienen galpón en DA_Garages (el galpón es el regalo: ahí se
//     arranca, con el camión en el playón y el acoplado adentro);
//   - el camión con el que se empieza (nombre, descripción y kilómetros: usado, 650.000 km);
//   - la plata inicial ($2.000.000: el galpón y el camión ya están; alcanza para gasoil y salir a buscar trabajo);
//   - la cinemática: por ahora un texto ("Aquí va el video") durante IntroSeconds.
// Ejemplo: el jugador escribe "Transportes Don Pedro", elige Junín y aprieta Continuar -> 10 s de cinemática ->
// aparece parado en el galpón de Junín, con el camión de 650.000 km en el playón y $2.000.000.
// Lo arma Tools/EditorPython/setup_new_game.py (DA_NewGame, y lo pone en DA_MenuStyle).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NewGameSpec.generated.h"

class UGarageCatalog;

UCLASS(BlueprintType)
class ARGENTRUCK_API UNewGameSpec : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Todos los galpones del mapa (DA_Garages): las ciudades de origen son las que tienen uno. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudades")
	TObjectPtr<UGarageCatalog> Garages;

	/** Provincia de las ciudades que se pueden elegir. Ejemplo: "Buenos Aires". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudades")
	FString StartProvince = TEXT("Buenos Aires");

	/** Ciudad marcada al abrir la pantalla (si tiene galpón). Ejemplo: "Junín". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudades")
	FString DefaultTown = TEXT("Junín");

	/** Largo máximo del nombre de la empresa (letras). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Empresa", meta=(ClampMin="8"))
	int32 CompanyNameMaxChars = 40;

	/** Camión de arranque: nombre y descripción que se ven. Ejemplo: "Camión 619", "Caja cerealera y acoplado cerealero". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Camión")
	FText TruckName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Camión", meta=(MultiLine="true"))
	FText TruckDescription;

	/** Kilómetros que ya tiene el camión (usado). Ejemplo: 650000. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Camión", meta=(ClampMin="0"))
	int32 TruckOdometerKm = 650000;

	/** Plata con la que se empieza, en pesos. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Partida", meta=(ClampMin="0"))
	int64 StartMoney = 0;

	/** Cinemática: cuánto dura (s) y el texto que se ve mientras no haya video. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cinemática", meta=(ClampMin="1"))
	float IntroSeconds = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Cinemática")
	FText IntroText;
};
