// VehicleSetupLibrary.cpp
// Implementación de las herramientas de preparación de vehículos.

#include "Vehicles/VehicleSetupLibrary.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Engine/Blueprint.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshSocket.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"

bool UVehicleSetupLibrary::KeepOnlyBody(UPhysicsAsset* PhysicsAsset, FName BoneName)
{
	if (!PhysicsAsset)
	{
		return false;
	}

	const int32 KeepIndex = PhysicsAsset->FindBodyIndex(BoneName);
	if (KeepIndex == INDEX_NONE)
	{
		return false;
	}

	PhysicsAsset->Modify();

	// Se conserva solo el cuerpo pedido y se eliminan todas las uniones entre cuerpos.
	TObjectPtr<USkeletalBodySetup> Kept = PhysicsAsset->SkeletalBodySetups[KeepIndex];
	PhysicsAsset->SkeletalBodySetups.Reset();
	PhysicsAsset->SkeletalBodySetups.Add(Kept);
	PhysicsAsset->ConstraintSetup.Reset();

	// Índices internos (hueso -> cuerpo) y cuerpos usados para calcular los límites.
	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();
	PhysicsAsset->MarkPackageDirty();
	return true;
}

USkeletalBodySetup* UVehicleSetupLibrary::FindBodySetup(UPhysicsAsset* PhysicsAsset, FName BoneName)
{
	const int32 Index = PhysicsAsset ? PhysicsAsset->FindBodyIndex(BoneName) : INDEX_NONE;
	return Index != INDEX_NONE ? PhysicsAsset->SkeletalBodySetups[Index].Get() : nullptr;
}

TArray<FName> UVehicleSetupLibrary::GetBodyBoneNames(UPhysicsAsset* PhysicsAsset)
{
	TArray<FName> Names;
	if (PhysicsAsset)
	{
		for (const USkeletalBodySetup* Body : PhysicsAsset->SkeletalBodySetups)
		{
			if (Body)
			{
				Names.Add(Body->BoneName);
			}
		}
	}
	return Names;
}

bool UVehicleSetupLibrary::MapKeyNegated(UInputMappingContext* Context, UInputAction* Action, FName KeyName)
{
	const FKey Key(KeyName);
	if (!Context || !Action || !Key.IsValid())
	{
		return false;
	}

	Context->Modify();

	// Se borra el mapeo anterior (si había) y se crea uno nuevo con el modificador Negate,
	// que multiplica el valor por -1. Ejemplo: A pasa de +1 a -1 = doblar a la izquierda.
	Context->UnmapKey(Action, Key);
	FEnhancedActionKeyMapping& Mapping = Context->MapKey(Action, Key);
	Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Context));
	Context->MarkPackageDirty();
	return true;
}

bool UVehicleSetupLibrary::RemoveBlueprintInterface(UBlueprint* Blueprint, UClass* Interface)
{
	if (!Blueprint || !Interface)
	{
		return false;
	}
	// ¿La implementa? Se busca en la lista de interfaces del Blueprint.
	const bool bImplements = Blueprint->ImplementedInterfaces.ContainsByPredicate(
		[Interface](const FBPInterfaceDescription& Description) { return Description.Interface == Interface; });
	if (!bImplements)
	{
		return false;
	}
	Blueprint->Modify();
	// Sin conservar las funciones: los eventos de la interfaz se borran del grafo.
	FBlueprintEditorUtils::RemoveInterface(Blueprint, Interface->GetClassPathName(), false);
	FKismetEditorUtilities::CompileBlueprint(Blueprint);
	return true;
}

int32 UVehicleSetupLibrary::RemoveAllStaticMeshSockets(UStaticMesh* Mesh)
{
	if (!Mesh)
	{
		return 0;
	}
	const int32 Count = Mesh->Sockets.Num();
	Mesh->Modify();
	Mesh->Sockets.Reset();
	return Count;
}

bool UVehicleSetupLibrary::SetStaticMeshLODScreenSizes(UStaticMesh* Mesh, const TArray<float>& ScreenSizes)
{
	if (!Mesh)
	{
		return false;
	}
	Mesh->Modify();
	Mesh->SetAutoComputeLODScreenSize(false);
	for (int32 LOD = 0; LOD < ScreenSizes.Num() && LOD < Mesh->GetNumSourceModels(); ++LOD)
	{
		Mesh->GetSourceModel(LOD).ScreenSize.Default = ScreenSizes[LOD];
	}
	Mesh->PostEditChange();
	return true;
}
