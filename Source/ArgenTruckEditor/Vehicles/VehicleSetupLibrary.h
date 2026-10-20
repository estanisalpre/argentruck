// VehicleSetupLibrary.h
// Funciones de editor para preparar vehículos, pensadas para usarse desde los scripts de
// Python de Tools/EditorPython (lo que Python no puede hacer por sí solo).
// Ejemplo (Python): unreal.VehicleSetupLibrary.keep_only_body(physics_asset, "root")

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "VehicleSetupLibrary.generated.h"

class UPhysicsAsset;
class UStaticMesh;
class USkeletalBodySetup;
class UInputMappingContext;
class UInputAction;
class UBlueprint;

UCLASS()
class UVehicleSetupLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Deja en el Physics Asset un único cuerpo (el del hueso indicado) y borra todas las
	 * restricciones (constraints) entre cuerpos.
	 * Para qué: Chaos Vehicles simula las ruedas por su cuenta; el Physics Asset del camión
	 * solo debe tener el cuerpo del chasis. Ejemplo: keep_only_body(PHYS_TruckMule, "root")
	 * borra los cuerpos de wheel_fl, wheel_fr, wheel_rl y wheel_rr.
	 * Devuelve false si no existe un cuerpo para ese hueso.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Vehicle Setup")
	static bool KeepOnlyBody(UPhysicsAsset* PhysicsAsset, FName BoneName);

	/**
	 * Devuelve el cuerpo del Physics Asset asociado a un hueso (o nulo si no hay).
	 * Python no puede leer la lista de cuerpos directamente; con esto sí puede editar su
	 * forma. Ejemplo: find_body_setup(PHYS_TruckMule, "root").agg_geom -> caja del chasis.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Vehicle Setup")
	static USkeletalBodySetup* FindBodySetup(UPhysicsAsset* PhysicsAsset, FName BoneName);

	/** Nombres de los huesos que tienen cuerpo. Ejemplo: ["root"] en el camión ya preparado. */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Vehicle Setup")
	static TArray<FName> GetBodyBoneNames(UPhysicsAsset* PhysicsAsset);

	/**
	 * Asegura que la tecla KeyName mande la acción INVERTIDA (modificador Negate) en el contexto.
	 * Para qué: un mismo eje de dirección con D = +1 y A = -1. Python no puede editar los
	 * modificadores de un mapeo. Ejemplo: map_key_negated(IMC_Vehicle, IA_Steering, "A").
	 * Si el mapeo ya existe, se reemplaza. Devuelve false si los datos no son válidos.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Vehicle Setup")
	static bool MapKeyNegated(UInputMappingContext* Context, UInputAction* Action, FName KeyName);

	/**
	 * Saca una interfaz de un Blueprint (y sus funciones) y lo compila. Python no puede hacerlo.
	 * Ejemplo: remove_blueprint_interface(BP_DriverCharacter, BPI_TouchInterface) para limpiar
	 * el soporte táctil heredado de la plantilla (etapa 1.1b).
	 * Devuelve false si el Blueprint no implementaba esa interfaz.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Setup")
	static bool RemoveBlueprintInterface(UBlueprint* Blueprint, UClass* Interface);

	/**
	 * Borra TODOS los sockets de una malla estática y devuelve cuántos había (Python no puede leer
	 * ni vaciar esa lista). Ejemplo: antes de poner los sockets de una estación de servicio desde su
	 * JSON, se borran los que haya agregado la importación del FBX (D-058).
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Setup")
	static int32 RemoveAllStaticMeshSockets(UStaticMesh* Mesh);

	/**
	 * Fija a qué tamaño en pantalla cambia de nivel de detalle una malla estática (LOD 0, 1, ...),
	 * sin el cálculo automático. Python no puede. Ejemplo (D-060): maíz [1.0, 0.042] -> a ~60 m pasa
	 * de la planta en 3D a la tarjeta.
	 */
	UFUNCTION(BlueprintCallable, Category="ArgenTruck|Setup")
	static bool SetStaticMeshLODScreenSizes(UStaticMesh* Mesh, const TArray<float>& ScreenSizes);
};
