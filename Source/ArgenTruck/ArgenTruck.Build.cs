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
			"SlateCore",   // medir textos del HUD (tipografía Roboto a cualquier tamaño)
			// Física de vehículos (Fase 2): AWheeledVehiclePawn, ruedas, motor y caja de Chaos.
			"ChaosVehicles",
			"ChaosVehiclesCore",
			"PhysicsCore",
			// Sonido de motor sintetizado (USynthComponent).
			"AudioMixer"
		});

		// RenderCore: la textura blanca para pintar la tierra del mapa de la Argentina (M).
		PrivateDependencyModuleNames.AddRange(new string[] { "RenderCore" });

		// Raíz del módulo: los includes del proyecto se escriben con la ruta del dominio,
		// p. ej. #include "Core/ArgenTruckGameMode.h". No agregar subcarpetas acá.
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
