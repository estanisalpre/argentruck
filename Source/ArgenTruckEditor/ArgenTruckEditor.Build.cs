// ArgenTruckEditor.Build.cs
// Módulo SOLO de editor: herramientas que preparan assets (nunca se empaqueta en el juego).
// Ejemplo: UVehicleSetupLibrary deja el Physics Asset del camión con un único cuerpo;
// UGeoImportLibrary arma las rutas reales desde SourceArt/Geo (Fase 7).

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
			"InputCore",
			"ArgenTruck",            // tipos del juego (UCountryMapData)
			"Json",                  // leer los JSON del pipeline geográfico
			"MeshDescription",       // armar las mallas de las rutas
			"StaticMeshDescription",
			"AssetRegistry",
			"ImageCore"              // leer el PNG de zonas del campo (FImage)
		});

		// Igual que el módulo de juego: includes con la ruta del dominio.
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
