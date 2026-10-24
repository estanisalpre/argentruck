// FrontEndComponent.h
// MENÚ PRINCIPAL, PANTALLA INICIAL Y PANTALLAS DE CARGA (D-064). Va en el PlayerController y maneja todo lo
// que pasa "fuera del manejo":
//   1. PANTALLA INICIAL (al abrir el juego): título, licencias y una barra que carga lo que de verdad hace falta
//      antes del menú: la partida, el mapa alrededor del camión (World Partition), los sombreadores y las
//      imágenes de la pantalla de carga.
//   2. MENÚ: el camión de fondo (la cámara gira alrededor, el juego en pausa) y las secciones: Continuar,
//      Banco, Garages, Camiones, Semis y acoplados, Partidas guardadas, Repeticiones, Configuración y Salir.
//   3. PANTALLA DE CARGA (la primera vez que se va a pasear): imágenes que pasan, barra, datos curiosos de
//      rutas argentinas y consejos. Mientras tanto: el mapa alrededor del jugador, el tránsito y el campo.
//   3b. NUEVA PARTIDA (D-069, botón del menú): nombre de la empresa, ciudad de origen (cualquier ciudad de Buenos Aires
//      con galpón: es el regalo, D-071) y el camión de arranque. "Continuar" -> CINEMÁTICA (por ahora un texto durante
//      DA_NewGame.IntroSeconds; Espacio la saltea) -> se abre el mapa con la partida nueva (la anterior queda en
//      Respaldos) y su carga; se aparece parado en el galpón, con el camión en el playón y el acoplado adentro.
//   El botón grande es "Continuar" (la partida guardada; sin partida guardada no se puede: solo Nueva partida).
//   4. JUGANDO. ESC (en el editor: F10, porque ESC corta Play) abre el menú con el juego en pausa; "Continuar"
//      vuelve al mismo lugar. Todo con fundidos.
// "Salir del juego" guarda antes. Con ArgenTruck.Menu 0 no aparece nada (para las pruebas por script).
// Lo que se ve está en SFrontEndWidget; los datos (imágenes, consejos, licencias, colores) en DA_MenuStyle.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FrontEndComponent.generated.h"

class AMenuCameraRig;
class SFrontEndWidget;
class UMenuStyle;
class UNewGameSpec;
class UGarageCatalog;
struct FGarageSite;
class UTexture2D;
struct FLoadingTipRow;
struct FStreamableHandle;

/** En qué pantalla estamos. */
enum class EFrontEndState : uint8
{
	Splash,    // pantalla inicial (licencias y carga previa)
	Menu,      // menú principal (con el juego en pausa)
	Loading,   // pantalla de carga antes de pasear
	Playing,   // jugando (sin menú)
	NewGame,   // pantalla de Nueva partida (empresa, ciudad, camión)
	Intro      // cinemática de la partida nueva
};

UCLASS(ClassGroup=(UI), meta=(BlueprintSpawnableComponent))
class ARGENTRUCK_API UFrontEndComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UFrontEndComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Datos del menú (DA_MenuStyle). Lo asigna setup_menu.py en BP_ArgenTruckPlayerController. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Menú")
	TObjectPtr<UMenuStyle> Style;

	/** El menú del jugador (o nulo). */
	static UFrontEndComponent* Get(const UObject* WorldContextObject);

	/** ESC / F10: abre el menú (jugando) o vuelve a jugar (en el menú). */
	void ToggleMenu();

	/**
	 * Viaje a otro mapa (ArgenTruck.Mapa, D-065): funde a negro, muestra la pantalla de carga y recién ahí abre el mapa
	 * (UMapTravelSubsystem::OpenNow). Devuelve false si no se puede ahora (otra transición en curso, o sin menú).
	 */
	bool BeginTravel();

	/** ¿Hay una pantalla del menú tapando el juego? (el HUD no se dibuja). */
	bool IsCoveringGame() const { return State != EFrontEndState::Playing; }

	EFrontEndState GetState() const { return State; }

	// --- Lo que piden los botones (SFrontEndWidget); también por script para las pruebas -------------
	/** "Continuar": a manejar con la partida guardada (sin partida, no hace nada). */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void GoDriving();

	/** ¿Se puede "Continuar"? (hay partida guardada o recién empezada) */
	UFUNCTION(BlueprintPure, Category="Menú")
	bool CanContinue() const;

	/** "Salir del juego" (guarda antes). */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void QuitGame();

	/** ESC: abre o cierra el menú (para scripts). */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void ToggleMenuFromScript() { ToggleMenu(); }

	/** Abre una sección del menú (0 Banco ... 6 Configuración; -1 ninguna). Para pruebas. */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void OpenSection(int32 Index);

	/** "Nueva partida": abre la pantalla de la empresa, la ciudad y el camión (solo desde el menú). */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void OpenNewGame();

	/** Vuelve de "Nueva partida" al menú sin cambiar nada. */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void CancelNewGame();

	/**
	 * "Continuar" de Nueva partida: guarda lo elegido y pasa a la cinemática. Devuelve false si falta el nombre o el
	 * galpón no existe. Ejemplo: ConfirmNewGame("Transportes Don Pedro", "Garage_Junin").
	 */
	UFUNCTION(BlueprintCallable, Category="Menú")
	bool ConfirmNewGame(const FString& CompanyName, FName GarageId);

	/** Saltea la cinemática (Espacio, Enter o ESC). */
	UFUNCTION(BlueprintCallable, Category="Menú")
	void SkipIntro();

	/** Pantalla actual: 0 inicial, 1 menú, 2 carga, 3 jugando, 4 nueva partida, 5 cinemática. Para pruebas. */
	UFUNCTION(BlueprintPure, Category="Menú")
	int32 GetStateIndex() const { return static_cast<int32>(State); }

	// --- Lo que muestra la pantalla (SFrontEndWidget lo lee cada cuadro) ------------------------------
	const UMenuStyle* GetStyle() const { return Style; }
	float GetProgress() const { return Progress; }
	FText GetStatusText() const { return StatusText; }
	float GetFade() const { return FadeAlpha; }

	/** Datos de Nueva partida (DA_NewGame) o nulo. */
	const UNewGameSpec* GetNewGameSpec() const;

	/** Todos los galpones (DA_Garages) o nulo. */
	const UGarageCatalog* GetGarageCatalog() const;

	/** Galpones de las ciudades que se pueden elegir al empezar (las de la provincia de arranque), por nombre. */
	TArray<const FGarageSite*> GetStartSites() const;

	/** ¿Hay una partida guardada que "Nueva partida" va a reemplazar? (se avisa que queda de respaldo) */
	bool HasSaveToReplace(FName GarageId) const;

	/** Imagen de la pantalla de carga que se ve ahora y la anterior (para el fundido entre las dos). */
	UTexture2D* GetLoadingImage(int32 Offset) const;
	float GetImageBlend() const;      // 0 = la anterior, 1 = la actual
	float GetImageZoom() const;       // acercamiento lento (efecto "Ken Burns")
	const FLoadingTipRow* GetTip() const;
	void NextTip();

	/** Datos de la partida para el menú. Ejemplo: "$2.100.000", "Jueves 15 de enero · 15:30", "RN 188, km 160". */
	FText GetMoneyText() const;
	FText GetDateText() const;
	FText GetPlaceText() const;

	/** Nombre de la empresa del jugador (vacío en una partida de antes de "Nueva partida"). */
	FText GetCompanyText() const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** Pasa a otra pantalla con un fundido a negro (la mitad para oscurecer, la mitad para aclarar). */
	void GoTo(EFrontEndState NewState, float FadeSeconds = 0.6f);

	/** Lo que pasa justo al cambiar (en lo más oscuro del fundido). */
	void EnterState(EFrontEndState NewState);

	/** Pantalla inicial: cuánto falta cargar. */
	void UpdateSplash(float DeltaTime);

	/** Pantalla de carga: cuánto falta (mapa, tránsito, campo, tiempo mínimo). */
	void UpdateLoading(float DeltaTime);

	/** Pausa el juego y pone la cámara del menú, o lo saca de pausa y vuelve la cámara del jugador. */
	void SetMenuMode(bool bMenu);

	/** El camión del jugador (para la cámara del menú). */
	AActor* FindShowcaseActor() const;

	/** Cinemática: cuando termina (o se saltea), prepara la partida nueva y abre el mapa de la ciudad. */
	void UpdateIntro();
	void FinishIntro();

	/** ¿Terminó de cargar el mapa alrededor del jugador? (World Partition) */
	bool IsWorldStreamed() const;

	TSharedPtr<SFrontEndWidget> Widget;
	UPROPERTY(Transient)
	TObjectPtr<AMenuCameraRig> CameraRig;

	EFrontEndState State = EFrontEndState::Splash;
	EFrontEndState PendingState = EFrontEndState::Splash;
	bool bPendingSwitch = false;
	bool bQuitAfterFade = false;
	float FadeAlpha = 1.f;          // 1 = negro (arranca negro y aclara)
	float FadeSpeed = 2.f;          // por segundo
	bool bFadingOut = false;

	float StateTime = 0.f;          // segundos en la pantalla actual (reloj real)
	float Progress = 0.f;
	FText StatusText;
	bool bHasDriven = false;        // ya salió a pasear alguna vez (ESC + "Continuar" = seguir sin carga)
	bool bTraveling = false;        // pantalla de carga de un viaje a otro mapa (se abre al terminar de verse)

	// Nueva partida: lo elegido, hasta que termina la cinemática.
	FString NewCompanyName;
	FName NewGarageId;
	bool bIntroFinished = false;

	// Pantalla de carga.
	TSharedPtr<FStreamableHandle> ImagesHandle;
	int32 ImageIndex = 0;
	float ImageTime = 0.f;
	int32 TipIndex = 0;
	float TipTime = 0.f;
	TArray<FName> TipRows;
};
