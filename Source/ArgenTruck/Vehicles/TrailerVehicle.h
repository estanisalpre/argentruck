// TrailerVehicle.h
// Semirremolque: vehículo de Chaos SIN motor (ruedas con suspensión y frenos). Suelto queda
// frenado (como los semis reales, que frenan solos sin aire) y apoyado en sus patas; enganchado
// a un tractor (etapa 3.2) frena con él.
// Ejemplo: BP_TrailerMule (malla SKM_TrailerMule, Data Asset DA_Trailer_Mule) estacionado en
// la playa; el tractor retrocede, pone la quinta rueda bajo KingpinPoint y engancha con J.
// ACOPLADO (D-057): la misma clase con DollyClass. Al empezar crea su tren delantero (eje + plato
// + lanza, ATrailerDolly) debajo de KingpinPoint (que pasa a ser el centro del PLATO GIRATORIO) y
// los une con una articulación que solo gira en planta. El camión engancha la punta de la lanza.
// Ejemplo: BP_Acoplado = caja con el tándem trasero + BP_AcopladoDolly adelante.
// LOOK (D-068): colores por unidad (una fila de DT_TrailerPaints) y el nombre del dueño escrito en los
// costados y atrás de la lona. Ejemplo: en el playón de prueba, 11 BP_AcopladoCerealero iguales con
// PaintId distinto ("RojoLonaAzul", "BlancoLonaNegra", ...) y OwnerText "TRANSPORTE ARGENTRUCK".

#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "Vehicles/VehicleSpec.h"
#include "TrailerVehicle.generated.h"

class ATrailerDolly;
class UDataTable;
class UPhysicsConstraintComponent;
class UTextRenderComponent;
class UTrailerSpec;
class UVehicleLightsComponent;

UCLASS(abstract)
class ATrailerVehicle : public AWheeledVehiclePawn, public IVehicleSpecProvider
{
	GENERATED_BODY()

	/** Luces del semi (cuáles y dónde: DA_Lights_* en el BP). Enganchado repiten las del camión. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UVehicleLightsComponent> Lights;


	/** Perno rey: el punto que se engancha en la quinta rueda del tractor (posición en el BP). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USceneComponent> KingpinPoint;

	/**
	 * Nombre del dueño escrito sobre la lona: costado izquierdo, derecho y atrás. Dónde va cada uno
	 * lo pone el script del modelo en el BP (solo si bHasOwnerText). Ejemplo: "TRANSPORTE ARGENTRUCK".
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UTextRenderComponent> OwnerTextLeft;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UTextRenderComponent> OwnerTextRight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UTextRenderComponent> OwnerTextBack;

protected:
	/** Especificación del semi (masa, centro de masa, ejes). Ejemplo: DA_Trailer_Mule. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer")
	TObjectPtr<UTrailerSpec> Spec;

	/** Hueso de las patas de apoyo (suben al enganchar). */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs")
	FName LegsBoneName = TEXT("legs");

	/** Cuánto suben las patas al recogerlas, cm. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs", meta=(Units="cm", ClampMin="0"))
	float LegsRetractDistance = 35.f;

	/** Cuánto tardan en subir/bajar, s. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs", meta=(Units="Seconds", ClampMin="0.1"))
	float LegsMoveTime = 2.f;

	/**
	 * Qué forma de colisión del cuerpo "root" son las patas (en el orden del Physics Asset).
	 * Ejemplo: en PHYS_TrailerMule, 0 = carrocería y 1 = patas. -1 = no tiene patas (acoplado).
	 */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Legs", meta=(ClampMin="-1"))
	int32 LegsShapeIndex = 1;

	/**
	 * Acoplado: clase del tren delantero (eje, plato y lanza) que se crea al empezar. Vacío = semi.
	 * Su origen coincide con el de la caja (el piso bajo el centro del plato).
	 */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Acoplado")
	TSubclassOf<ATrailerDolly> DollyClass;

	/** Cuánto puede girar el tren delantero respecto de la caja, a cada lado, grados. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Acoplado", meta=(Units="Degrees", ClampMin="5", ClampMax="90"))
	float TurntableMaxYaw = 60.f;

	/** Juego del plato en cabeceo e inclinación (casi rígido), grados. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Acoplado", meta=(Units="Degrees", ClampMin="0", ClampMax="10"))
	float TurntablePlay = 1.f;

	/** Cómo se lo nombra en los mensajes. Ejemplo: "semi", "acoplado". */
	UPROPERTY(EditDefaultsOnly, Category="Trailer")
	FText KindName = NSLOCTEXT("TrailerVehicle", "KindSemi", "semi");

	/** Combinaciones de colores (filas FTrailerPaint). Ejemplo: DT_TrailerPaints. Vacía = los colores del material. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look")
	TObjectPtr<UDataTable> PaintTable;

	/**
	 * Colores de ESTA unidad: una fila de PaintTable (se elige en el mapa o por código). Vacío o
	 * inexistente = la primera fila. Ejemplo: "BlancoLonaNegra".
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Trailer|Look")
	FName PaintId;

	/**
	 * Nombre del dueño sobre la lona (lo elegirá el jugador). Vacío = sin texto.
	 * Ejemplo: "TRANSPORTE ARGENTRUCK".
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Trailer|Look")
	FText OwnerText;

	/**
	 * Ranuras de material que se pintan con el color de las barandas y con el de la lona, y el parámetro
	 * de color de esos materiales. Ejemplo: M_Body y M_BodyTrim (parantes) toman BodyColor; M_Tarp, TarpColor.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look")
	TArray<FName> BodyPaintSlots = {TEXT("M_Body"), TEXT("M_BodyTrim")};

	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look")
	TArray<FName> TarpPaintSlots = {TEXT("M_Tarp")};

	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look")
	FName PaintParameterName = TEXT("PaintColor");

	/**
	 * Material pintable de cada ranura (con el parámetro PaintColor). Ejemplo: "M_Tarp" -> M_TrailerPaint_Tarp.
	 * Una ranura que no está acá se pinta sobre el material que ya tiene.
	 */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look")
	TMap<FName, TObjectPtr<UMaterialInterface>> PaintMaterials;

	/** Si este modelo tiene lugar para el texto (los carteles están ubicados en el BP). */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look")
	bool bHasOwnerText = false;

	/** Ancho máximo del texto en los costados y atrás, cm: un nombre largo se achica para entrar. */
	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look", meta=(Units="cm", ClampMin="10"))
	float SideTextMaxWidth = 700.f;

	UPROPERTY(EditDefaultsOnly, Category="Trailer|Look", meta=(Units="cm", ClampMin="10"))
	float BackTextMaxWidth = 220.f;

public:
	ATrailerVehicle(const FObjectInitializer& ObjectInitializer);

	FORCEINLINE USceneComponent* GetKingpinPoint() const { return KingpinPoint; }

	/** Tren delantero (solo acoplados) o nulo. */
	UFUNCTION(BlueprintPure, Category="Trailer")
	ATrailerDolly* GetDolly() const { return Dolly.Get(); }

	/** Cómo se lo nombra en los mensajes ("semi", "acoplado"). */
	const FText& GetKindName() const { return KindName; }

	/**
	 * El punto que se engancha en el camión: el perno rey (semi) o el ojo de la lanza (acoplado).
	 * Ejemplo: el camión busca acoplados comparando su perno con este punto.
	 */
	UFUNCTION(BlueprintPure, Category="Trailer")
	USceneComponent* GetCouplingPoint() const;

	/** La malla con física que se une al camión: la del semi o la del tren delantero. */
	UPrimitiveComponent* GetCouplingMesh() const;

	/** Rumbo de lo que se engancha (semi o lanza), grados: para la "tijera" y para enganchar. */
	UFUNCTION(BlueprintPure, Category="Trailer")
	float GetCouplingYaw() const;

	/**
	 * Lleva el semi/acoplado (con su tren delantero, derecho) para que su punto de enganche quede
	 * en HitchLocation mirando a Yaw. Ejemplo: al cargar una partida, el acoplado vuelve derecho
	 * detrás del camión, con la lanza en el perno.
	 */
	void PlaceCouplingPointAt(const FVector& HitchLocation, float Yaw);

	/** Teletransporta caja y tren delantero (derecho), quietos. Ejemplo: al cargar la partida. */
	void TeleportWithDolly(const FTransform& NewTransform);

	/**
	 * Cambia colores y nombre del dueño (caja, tren delantero y texto de la lona).
	 * Ejemplo: SetLook("VerdeLonaNegra", INVTEXT("TRANSPORTE LOS ÁLAMOS")).
	 */
	UFUNCTION(BlueprintCallable, Category="Trailer|Look")
	void SetLook(FName NewPaintId, const FText& NewOwnerText);

	/** Freno y freno de mano que manda el camión enganchado (caja y tren delantero). */
	UFUNCTION(BlueprintCallable, Category="Trailer")
	void SetBrakes(float Brake, bool bHandbrake);

	// IVehicleSpecProvider
	virtual const UVehicleSpec* GetVehicleSpec() const override;
	virtual float GetCargoMassKg() const override { return CargoMassKg; }
	virtual FVector GetCargoCenterOfMass() const override;

	/**
	 * Carga el semi para un contrato (en la aparición diferida, o después): su física se rearma y
	 * pasa a pesar semi + carga. Ejemplo: SetCargo("YerbaMate", 24000) -> 7 t + 24 t.
	 */
	void SetCargo(FName ContractId, float WeightKg);

	/** Luces del semi (el camión enganchado las maneja). */
	UVehicleLightsComponent* GetLights() const { return Lights; }

	/** Contrato al que pertenece este semi (o None si es libre). */
	FName GetJobContractId() const { return JobContractId; }

	/**
	 * Enganchado (true) o suelto (false). Enganchado: frenos de resorte sueltos (frena con el
	 * tractor) y patas arriba (sin colisión). Suelto: frenado y patas abajo (apoyado en ellas).
	 * Lo llama ATruckVehicle al enganchar/desenganchar con J. Hitch = el perno del camión (el
	 * acoplado apunta la lanza hacia ahí).
	 */
	void SetCoupled(bool bNewCoupled, USceneComponent* Hitch = nullptr);

	UFUNCTION(BlueprintPure, Category="Trailer")
	bool IsCoupled() const { return bCoupled; }

	/** Cuánto están subidas las patas ahora, cm (lo usa la animación). */
	float GetLegsOffset() const { return LegsRetractAlpha * LegsRetractDistance; }
	FName GetLegsBoneName() const { return LegsBoneName; }

	/** Mueve las patas hacia arriba/abajo de a poco. */
	virtual void Tick(float DeltaSeconds) override;

protected:
	/** Empieza suelto: frenado (estacionado) y con las patas abajo; el acoplado crea su tren delantero. */
	virtual void BeginPlay() override;

	/** En el editor también se ven los colores y el texto elegidos (al moverlo o cambiar PaintId). */
	virtual void OnConstruction(const FTransform& Transform) override;

	/** El tren delantero se va con la caja. */
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Crea el tren delantero y lo une con el plato giratorio (solo acoplados). */
	void SpawnDolly();

	/** Une caja y tren delantero tal como están ahora (plato: gira solo en planta). */
	void CreateTurntableJoint();

	/** Pinta caja y tren delantero con los colores de PaintId (jugando) y escribe OwnerText en la lona. */
	void ApplyLook();

	TWeakObjectPtr<ATrailerDolly> Dolly;

	UPROPERTY(Transient)
	TObjectPtr<UPhysicsConstraintComponent> TurntableJoint;

	bool bCoupled = false;

	/** Peso de la carga, kg, y contrato dueño de este semi. */
	float CargoMassKg = 0.f;
	FName JobContractId;

	/** 0 = patas abajo, 1 = arriba. */
	float LegsRetractAlpha = 0.f;
};
