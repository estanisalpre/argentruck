// DriverNeedsSpec.h
// Números de las necesidades del chofer (Data Asset DA_DriverNeeds): qué tan rápido suben el
// cansancio, el hambre y la sed, y desde cuándo aparecen los efectos (parpadeos, microsueños).
// Las velocidades van "por hora de juego". Ejemplo: SedPorHora 20 -> de 0 a 100 % en 5 horas.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DriverNeedsSpec.generated.h"

UCLASS(BlueprintType)
class UDriverNeedsSpec : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/**
	 * Segundos de juego por segundo real, SOLO si el mapa no tiene reloj del día
	 * (ADayNightCycle). Con reloj, manda el TimeScale del reloj. Ejemplo: 10 -> 1 min = 10 min.
	 */
	UPROPERTY(EditAnywhere, Category="Tiempo", meta=(ClampMin="0.1"))
	float GameSecondsPerRealSecond = 10.f;

	/**
	 * Cansancio que suma cada hora despierto, %. Con 3,33 y x1,5 manejando = 5 %/h: con la escala
	 * de 10, 100 % en 2 horas reales manejando (~3 h a pie o detenido). Pedido del usuario.
	 */
	UPROPERTY(EditAnywhere, Category="Velocidades", meta=(ClampMin="0"))
	float FatiguePerHour = 3.333f;

	/** Manejando (camión a más de 5 km/h) el cansancio sube esto más. Ejemplo: 1,5 = 50 % más. */
	UPROPERTY(EditAnywhere, Category="Velocidades", meta=(ClampMin="1"))
	float DrivingFatigueMultiplier = 1.5f;

	/** Hambre por hora, %. 12,5 = 8 horas hasta el 100 %. */
	UPROPERTY(EditAnywhere, Category="Velocidades", meta=(ClampMin="0"))
	float HungerPerHour = 12.5f;

	/** Sed por hora, %. 20 = 5 horas hasta el 100 %. */
	UPROPERTY(EditAnywhere, Category="Velocidades", meta=(ClampMin="0"))
	float ThirstPerHour = 20.f;

	/** Con hambre o sed al 100 %, el cansancio sube esto más. Ejemplo: 2 = el doble. */
	UPROPERTY(EditAnywhere, Category="Velocidades", meta=(ClampMin="1"))
	float StarvingFatigueMultiplier = 2.f;

	/** Valores de una partida nueva, %. */
	UPROPERTY(EditAnywhere, Category="Inicio", meta=(ClampMin="0", ClampMax="100"))
	float StartingFatigue = 10.f;

	UPROPERTY(EditAnywhere, Category="Inicio", meta=(ClampMin="0", ClampMax="100"))
	float StartingHunger = 20.f;

	UPROPERTY(EditAnywhere, Category="Inicio", meta=(ClampMin="0", ClampMax="100"))
	float StartingThirst = 20.f;

	/** Horas de juego que se duerme (cucheta u hotel). */
	UPROPERTY(EditAnywhere, Category="Dormir", meta=(ClampMin="1"))
	float SleepHours = 8.f;

	/** Cansancio mínimo para poder dormir, %. Ejemplo: 80 -> con 60 % "no estás tan cansado". */
	UPROPERTY(EditAnywhere, Category="Dormir", meta=(ClampMin="0", ClampMax="100"))
	float SleepMinFatigue = 80.f;

	/** Cuánto baja el cansancio una noche en la cucheta, puntos. Ejemplo: 50 -> de 80 % a 30 %. */
	UPROPERTY(EditAnywhere, Category="Dormir", meta=(ClampMin="0", ClampMax="100"))
	float BunkFatigueRecovery = 50.f;

	/** Hambre y sed por hora mientras se duerme en la cucheta, % (más lento que despierto). */
	UPROPERTY(EditAnywhere, Category="Dormir", meta=(ClampMin="0"))
	float SleepHungerPerHour = 2.f;

	UPROPERTY(EditAnywhere, Category="Dormir", meta=(ClampMin="0"))
	float SleepThirstPerHour = 3.f;

	/** Cuánto dura en pantalla el "Durmiendo..." (segundos reales). */
	UPROPERTY(EditAnywhere, Category="Dormir", meta=(ClampMin="0.5"))
	float SleepScreenSeconds = 4.f;

	/** Desde acá el HUD pinta la barra en naranja (aviso), %. */
	UPROPERTY(EditAnywhere, Category="Efectos", meta=(ClampMin="0", ClampMax="100"))
	float WarningLevel = 75.f;

	/** Cansancio desde el que aparecen parpadeos lentos (la pantalla se oscurece un instante), %. */
	UPROPERTY(EditAnywhere, Category="Efectos", meta=(ClampMin="0", ClampMax="100"))
	float BlinkFromFatigue = 75.f;

	/** Cada cuánto parpadea (al azar entre mínimo y máximo), segundos reales. */
	UPROPERTY(EditAnywhere, Category="Efectos")
	FVector2D BlinkIntervalSeconds = FVector2D(20.f, 40.f);

	/** Cuánto dura un parpadeo, segundos. */
	UPROPERTY(EditAnywhere, Category="Efectos", meta=(ClampMin="0.1"))
	float BlinkSeconds = 0.6f;

	/** Cansancio desde el que hay MICROSUEÑOS (pantalla negra unos segundos), %. */
	UPROPERTY(EditAnywhere, Category="Efectos", meta=(ClampMin="0", ClampMax="100"))
	float MicrosleepFromFatigue = 95.f;

	/** Cada cuánto hay un microsueño (al azar entre mínimo y máximo), segundos reales. */
	UPROPERTY(EditAnywhere, Category="Efectos")
	FVector2D MicrosleepIntervalSeconds = FVector2D(15.f, 30.f);

	/** Cuánto dura un microsueño (al azar entre mínimo y máximo), segundos. */
	UPROPERTY(EditAnywhere, Category="Efectos")
	FVector2D MicrosleepSeconds = FVector2D(1.f, 2.5f);
};
