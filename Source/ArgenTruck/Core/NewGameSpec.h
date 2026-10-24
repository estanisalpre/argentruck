// NewGameSpec.h
// DATOS DE LA "NUEVA PARTIDA" (D-069), fuera del código (regla 6). Los lee la pantalla de Nueva partida del menú:
//   - las ciudades de origen (dónde está el garage de regalo). Hoy solo Junín se puede elegir; el resto se ve como
//     "Próximamente" hasta que el mapa las tenga listas;
//   - el camión con el que se empieza (nombre, descripción y kilómetros: usado, 650.000 km);
//   - la plata inicial;
//   - la cinemática: por ahora un texto ("Aquí va el video") durante IntroSeconds.
// Ejemplo: el jugador escribe "Transportes Don Pedro", elige Junín y aprieta Continuar -> 10 s de cinemática ->
// aparece en Junín con el camión de 650.000 km y la partida guardada con el nombre de su empresa.
// Lo arma Tools/EditorPython/setup_new_game.py (DA_NewGame, y lo pone en DA_MenuStyle).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NewGameSpec.generated.h"

/** Una ciudad donde se puede empezar (con su garage de regalo). */
USTRUCT(BlueprintType)
struct FStartCity
{
	GENERATED_BODY()

	/** Identificador que se guarda en la partida. Ejemplo: "Junin". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	FName Id;

	/** Nombre que se ve. Ejemplo: "Junín". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	FText Name;

	/** Provincia. Ejemplo: "Buenos Aires". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	FText Province;

	/** false = se ve en la lista como "Próximamente" y no se puede elegir. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	bool bAvailable = false;

	/** Mapa donde está (número de la lista de ArgenTruck.Mapa en DefaultGame.ini). Ejemplo: 1 = L_BuenosAires. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad", meta=(ClampMin="1"))
	int32 MapIndex = 1;

	/**
	 * PlayerStart donde aparece el chofer (su etiqueta). Vacío = el arranque normal del mapa (en L_BuenosAires, en
	 * Junín). Cuando esté el galpón, su PlayerStart. Ejemplo: "Garage_Junin".
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudad")
	FString StartTag;
};

UCLASS(BlueprintType)
class ARGENTRUCK_API UNewGameSpec : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Ciudades de origen, en el orden en que se ven. La primera que se pueda elegir viene marcada. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ciudades")
	TArray<FStartCity> Cities;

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
