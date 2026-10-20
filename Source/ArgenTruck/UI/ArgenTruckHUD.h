// ArgenTruckHUD.h
// HUD provisional dibujado con Canvas (sin widgets): punto de mira, cartel de interacción,
// ayuda de teclas en el camión y avisos breves.
// Ejemplo: mirando la puerta del camión se ve "[F] Subir al camión" debajo del punto de mira.
// Se reemplazará por widgets (WBP_) cuando la interfaz crezca.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "ArgenTruckHUD.generated.h"

UCLASS()
class AArgenTruckHUD : public AHUD
{
	GENERATED_BODY()

public:
	/** Se llama una vez por frame para dibujar sobre la imagen del juego. */
	virtual void DrawHUD() override;

private:
	/** Trabajo en curso (arriba a la izquierda) y menú del tablero de trabajos (al centro). */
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
