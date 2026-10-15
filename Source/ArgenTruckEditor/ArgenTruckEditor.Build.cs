// ArgenTruckEditor.Build.cs
// Módulo SOLO de editor: herramientas que preparan assets (nunca se empaqueta en el juego).
// Ejemplo: UVehicleSetupLibrary deja el Physics Asset del camión con un único cuerpo.

using UnrealBuildTool;

public class ArgenTruckEditor : ModuleRules
{
	public ArgenTruckEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"UnrealEd",
			"EnhancedInput",
			"InputCore"
		});

		// Igual que el módulo de juego: includes con la ruta del dominio.
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
