// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class ArgenTruck : ModuleRules
{
	public ArgenTruck(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"DeveloperSettings",
			"EnhancedInput",
			"UMG",
			"Slate",
			// Física de vehículos (Fase 2): AWheeledVehiclePawn, ruedas, motor y caja de Chaos.
			"ChaosVehicles",
			"ChaosVehiclesCore",
			"PhysicsCore",
			// Sonido de motor sintetizado (USynthComponent).
			"AudioMixer"
		});

		PrivateDependencyModuleNames.AddRange(new string[] { });

		// Raíz del módulo: los includes del proyecto se escriben con la ruta del dominio,
		// p. ej. #include "Core/ArgenTruckGameMode.h". No agregar subcarpetas acá.
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
