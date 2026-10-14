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
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"UMG",
			"Slate"
		});

		PrivateDependencyModuleNames.AddRange(new string[] { });

		PublicIncludePaths.AddRange(new string[] {
			"ArgenTruck",
			"ArgenTruck/Variant_Platforming",
			"ArgenTruck/Variant_Platforming/Animation",
			"ArgenTruck/Variant_Combat",
			"ArgenTruck/Variant_Combat/AI",
			"ArgenTruck/Variant_Combat/Animation",
			"ArgenTruck/Variant_Combat/Gameplay",
			"ArgenTruck/Variant_Combat/Interfaces",
			"ArgenTruck/Variant_Combat/UI",
			"ArgenTruck/Variant_SideScrolling",
			"ArgenTruck/Variant_SideScrolling/AI",
			"ArgenTruck/Variant_SideScrolling/Gameplay",
			"ArgenTruck/Variant_SideScrolling/Interfaces",
			"ArgenTruck/Variant_SideScrolling/UI"
		});

		// Uncomment if you are using Slate UI
		// PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
