// ArgenTruckHUD.h
// HUD dibujado con Canvas (sin widgets). Tiene DOS modos:
//   HUD DEL JUGADOR (el normal; ArgenTruckHUD_Player.cpp): moderno y limpio, con íconos y sin ayuda de
//     teclas: dinero arriba a la izquierda, fecha/hora/clima arriba a la derecha, cansancio/hambre/sed abajo
//     a la izquierda y velocidad/marcha/rpm/gasoil abajo a la derecha. F1 lo muestra y lo oculta.
//     Colores y tamaños en DA_HUDStyle (UHudStyle).
//   HUD DE DESARROLLO (el de antes): todos los datos en texto y la ayuda de teclas. Se prende con el
//     comando ArgenTruck.HudDev 1 y, prendido, reemplaza al del jugador.
// En los dos: avisos de interacción ("Subir al camión"), menús, carta de porte (TAB) y mapa (M).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "CanvasTypes.h"
#include "ArgenTruckHUD.generated.h"

class UHudStyle;

/** Íconos del HUD del jugador (dibujados con formas, sin texturas). */
enum class EHudIcon : uint8
{
	Coin, Clock, Calendar, Sun, Moon, Cloud, SunCloud, Rain, Storm, Wind, Thermometer,
	Fuel, Sleep, Food, Drop, Cargo, Arrow, IndicatorLeft, IndicatorRight, LowBeam, HighBeam, Hazard,
	Handbrake, Wiper, Engine
};

UCLASS()
class AArgenTruckHUD : public AHUD
{
	GENERATED_BODY()

public:
	/** Se llama una vez por frame para dibujar sobre la imagen del juego. */
	virtual void DrawHUD() override;

	/** Estilo del HUD del jugador (DA_HUDStyle). Sin estilo, valores por defecto de UHudStyle. */
	UPROPERTY(EditDefaultsOnly, Category="HUD")
	TObjectPtr<UHudStyle> Style;

private:
	/** HUD de desarrollo (el de siempre: todo en texto y ayuda de teclas). ArgenTruck.HudDev 1. */
	void DrawDevHud(APawn* Pawn);

	/** Menú del tablero de trabajos (en los dos HUD). */
	void DrawJobBoardMenu();

	// --- HUD DEL JUGADOR (ArgenTruckHUD_Player.cpp) ---------------------------------------------------
	/** Todo el HUD del jugador. */
	void DrawPlayerHud(APawn* Pawn);
	void DrawMoneyCard(float X, float Y, float& OutBottom);
	void DrawJobCard(float X, float Y, float& OutBottom);
	void DrawClockCard();
	void DrawNeedsCard();
	void DrawDriveCluster(const class ATruckVehicle* Truck);
	void DrawPrompts(APawn* Pawn);

	/** Estilo en uso (el asignado o los valores por defecto). */
	const UHudStyle& S() const;

	/** Px de pantalla para una medida pensada a 1080 de alto. Ejemplo: a 1440, U(10) = 13,3. */
	float U(float Value) const { return Value * UiScale; }
	float UiScale = 1.f;

	// Formas: se juntan en una lista de triángulos y se dibujan de una vez (FlushShapes), antes de cada texto.
	TArray<FCanvasUVTri> Shapes;
	void FlushShapes();
	void AddTri(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& Color);
	void FillRect(float X, float Y, float W, float H, const FLinearColor& Color);
	void FillRounded(float X, float Y, float W, float H, float Radius, const FLinearColor& Color);
	void FillCircle(const FVector2D& Center, float Radius, const FLinearColor& Color, int32 Segments = 20);
	void Arc(const FVector2D& Center, float Radius, float Thickness, float FromDeg, float ToDeg, const FLinearColor& Color);
	void Line(const FVector2D& A, const FVector2D& B, float Thickness, const FLinearColor& Color);

	/** Texto con la tipografía del estilo. Align: 0 izquierda, 1 centro, 2 derecha. Devuelve el tamaño. */
	FVector2D Label(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, int32 Align = 0, bool bBold = false);
	FVector2D MeasureLabel(const FString& Text, float Size, bool bBold = false) const;

	/** Tamaño (px a 1080) -> puntos de la tipografía, ya escalado a la pantalla. */
	int32 PointSize(float Size) const;

	/** Un ícono de Size px (a 1080) con el centro en Center. */
	void Icon(EHudIcon Kind, const FVector2D& Center, float Size, const FLinearColor& Color);

	/** Barra redondeada con relleno (0..1). */
	void Bar(float X, float Y, float W, float H, float Fraction, const FLinearColor& Color);

	/** Píldora centrada con una tecla y un texto. Ejemplo: [F] Subir al camión. Key vacío = solo el texto. */
	void Prompt(const FString& Key, const FString& Text, float CenterX, float Y, const FLinearColor& Color);

private:
	/** Trabajo en curso, plata, fecha y clima en texto (HUD de desarrollo). */
	void DrawJobInfo();

	/**
	 * Flecha hacia un objetivo (respecto de la cámara) y su distancia, en X/Y de pantalla.
	 * Ejemplo: DrawTargetArrow(Garita, "Garita de Acopio del Sur", 30, 58) -> "↗ Garita...: 2,8 km".
	 */
	void DrawTargetArrow(const FVector& Target, const FText& Label, float X, float Y);

	/** Cansancio, hambre y sed: tres barras abajo a la izquierda. */
	void DrawNeeds();

	/** Pantalla oscura cuando los ojos se cierran (parpadeos, microsueños). */
	void DrawEyesClosed();

	/** Menú del minimercado, al centro. */
	void DrawShopMenu();

	/**
	 * Tabla del chofer (TAB) con la carta de porte del trabajo, si hay uno. Está en
	 * ArgenTruckHUD_Clipboard.cpp. Ejemplo: con "Cemento" aceptado -> carta N° 0001-00000003.
	 */
	void DrawClipboard();

	/**
	 * Mapa de la Argentina (M): país, provincias, rutas nacionales, ciudades y "Estás acá".
	 * Está en ArgenTruckHUD_Map.cpp (D-041).
	 */
	void DrawCountryMap();

	/** Datos del mapa (se cargan la primera vez que se abre). */
	UPROPERTY(Transient)
	TObjectPtr<class UCountryMapData> CountryMap;

	/** Fundido del mapa (0 = cerrado, 1 = abierto) y zoom/paneo suavizados. */
	float MapFade = 0.f;
	float MapZoomShown = 1.f;
	FVector2D MapPanShown = FVector2D::ZeroVector;

	/** Animación de la tabla: 0 = guardada, 1 = afuera. */
	float ClipboardSlide = 0.f;

	/** Zoom y paneo de la hoja tal como se ven (suavizados hacia lo que pide el jugador). */
	float ClipboardZoomShown = 1.f;
	FVector2D ClipboardPanShown = FVector2D::ZeroVector;

	/** Necesidades del chofer (a pie o al volante), o nullptr. */
	const class UDriverNeedsComponent* GetDriverNeeds() const;

	/** El subsistema de trabajos (o nullptr). */
	const class UJobSubsystem* Jobs() const;

	/**
	 * Cuadros por segundo, abajo a la derecha (para medir el rendimiento mientras se juega).
	 * Se recalcula cada medio segundo con el reloj real (no el del juego).
	 * Ejemplo: "58 FPS   17,2 ms   peor 31 ms" en verde; bajo 30 FPS en amarillo y bajo 20 en rojo.
	 * Se apaga con ArgenTruck.FPS 0 en la consola.
	 */
	void DrawFps();

	/** Medición de los cuadros: inicio de la ventana de medio segundo, cuadros contados, cuadro más lento. */
	double FpsWindowStart = 0.0;
	double FpsLastFrame = 0.0;
	int32 FpsFrames = 0;
	double FpsWorstFrame = 0.0;

	/** Lo que se muestra (resultado de la última ventana). */
	float FpsShown = 0.f;
	float FpsWorstMsShown = 0.f;

	/** Escribe un texto centrado horizontalmente a la altura Y (en píxeles). */
	void DrawCenteredText(const FText& Text, float Y, const FLinearColor& Color);
};
