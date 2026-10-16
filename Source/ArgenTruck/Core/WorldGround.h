// WorldGround.h
// Buscar el PISO debajo (o arriba) de un punto, para no dejar nunca al camión ni al jugador bajo
// tierra o cayendo al vacío (D-044). Lo usan la carga de la partida, ENTER (reacomodar) y la red de
// seguridad que detecta caídas libres.
// Ejemplo: una partida grabada antes de que el mapa tuviera relieve deja el camión 40 m bajo el
// terreno -> FindGround encuentra la superficie arriba y lo pone ahí.

#pragma once

#include "CoreMinimal.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"

namespace WorldGround
{
	/**
	 * Altura del piso para el punto (X, Y) de Location. Primero mira justo debajo (de 8 m arriba a
	 * 50 m abajo: lo normal, y así debajo de un puente se queda debajo); si no hay nada (está bajo
	 * tierra o en el vacío), mira desde 2 km arriba hacia abajo. Devuelve false si no hay piso.
	 */
	inline bool FindGround(const UWorld* World, const FVector& Location, const TArray<const AActor*>& Ignore, double& OutZ)
	{
		if (!World)
		{
			return false;
		}
		FCollisionQueryParams Params(SCENE_QUERY_STAT(FindGround), false);
		for (const AActor* Actor : Ignore)
		{
			Params.AddIgnoredActor(Actor);
		}
		FHitResult Hit;
		if (World->LineTraceSingleByChannel(Hit, Location + FVector(0.0, 0.0, 800.0), Location - FVector(0.0, 0.0, 5000.0), ECC_Visibility, Params))
		{
			OutZ = Hit.ImpactPoint.Z;
			return true;
		}
		if (World->LineTraceSingleByChannel(Hit, Location + FVector(0.0, 0.0, 200000.0), Location - FVector(0.0, 0.0, 200000.0), ECC_Visibility, Params))
		{
			OutZ = Hit.ImpactPoint.Z;
			return true;
		}
		return false;
	}

	/**
	 * ¿El punto quedó bajo tierra? Sí si justo debajo no hay piso pero desde arriba sí, y ese piso
	 * está más alto que el punto. Ejemplo: camión en Z = 0 m con el terreno a 40 m -> true, piso 40 m.
	 */
	inline bool IsUnderground(const UWorld* World, const FVector& Location, const TArray<const AActor*>& Ignore, double& OutGroundZ)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(IsUnderground), false);
		for (const AActor* Actor : Ignore)
		{
			Params.AddIgnoredActor(Actor);
		}
		FHitResult Hit;
		if (World && World->LineTraceSingleByChannel(Hit, Location + FVector(0.0, 0.0, 800.0), Location - FVector(0.0, 0.0, 5000.0), ECC_Visibility, Params))
		{
			// Piso cerca: está bien, salvo que ese piso quede ARRIBA del punto (enterrado hasta 8 m).
			OutGroundZ = Hit.ImpactPoint.Z;
			return OutGroundZ > Location.Z + 50.0;
		}
		return FindGround(World, Location, Ignore, OutGroundZ) && OutGroundZ > Location.Z;
	}
}
