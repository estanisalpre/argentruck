// ArgenTruckHUD_Clipboard.cpp
// La TABLA del chofer (tecla TAB): una tabla de fibrofácil con broche de metal y, si hay un
// trabajo, la CARTA DE PORTE del viaje agarrada con el broche. Se dibuja con Canvas (provisorio,
// como el resto del HUD). Ver D-036.
//
// Animación: TAB la saca deslizándose desde la izquierda y TAB la guarda (vuelve a la izquierda).
// Con la tabla afuera, la rueda acerca la hoja (hasta x1,8) y el mouse elige qué parte se ve.
// Abajo, una cinta de papel con los datos del chofer escritos con fibrón (ver DrawDriverTapeOn).
//
// Qué se ve según el trabajo:
//   sin trabajo        -> la tabla sola.
//   aceptado (PickUp)  -> carta emitida y firmada por el remitente (con el sello de su empresa).
//   en viaje           -> + firma del transportista (la carga ya está en el semi).
//   entregado          -> + firma del destinatario y sello rojo "RECIBIDO CONFORME".
//   cobrado            -> la carta se queda en el destino: la tabla vuelve a quedar sola.
//
// El contenido sigue lo que pide el Código Civil y Comercial (arts. 1296 y 1298): remitente,
// destinatario, transportista, mercadería (bultos, embalaje, peso), lugares, flete y plazo.
// Para carga general NO hay un formulario oficial; el diseño es propio. Datos ficticios.

#include "UI/ArgenTruckHUD.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Gameplay/Jobs/DeliveryBay.h"
#include "Gameplay/Jobs/JobSubsystem.h"
#include "Gameplay/Jobs/WaybillSettings.h"

namespace
{
	// Medidas en "píxeles de hoja" (se escalan según el alto de la pantalla).
	constexpr float SheetW = 680.f;
	constexpr float SheetH = 870.f;
	constexpr float BoardW = 740.f;
	constexpr float BoardH = 1030.f;    // abajo de la hoja queda lugar para la cinta con los datos del chofer
	constexpr float SheetTop = 70.f;  // la hoja empieza debajo del broche

	// Colores: tinta de impresora, rótulos grises, birome azul, sellos. Canvas usa colores LINEALES:
	// se ven más claros que el número (0,40 lineal se ve como 0,67), por eso los marrones son bajos.
	const FLinearColor Ink(0.06f, 0.06f, 0.07f);
	const FLinearColor LabelInk(0.12f, 0.12f, 0.13f);
	const FLinearColor RuleInk(0.25f, 0.25f, 0.3f, 0.9f);
	const FLinearColor BandFill(0.6f, 0.58f, 0.52f);
	const FLinearColor BlueInk(0.08f, 0.16f, 0.55f, 0.92f);
	const FLinearColor StampRed(0.78f, 0.08f, 0.07f, 0.82f);
	const FLinearColor StampViolet(0.36f, 0.2f, 0.62f, 0.7f);

	/** Número con puntos de miles. Ejemplo: 24000 -> "24.000". */
	FString Thousands(int64 Value)
	{
		return UWalletSubsystem::FormatPesos(Value).ToString().RightChop(1);
	}

	/**
	 * Dibuja sobre una superficie (tabla u hoja) usando sus propias coordenadas: (0, 0) es la
	 * esquina de arriba a la izquierda y todo se multiplica por la escala.
	 * Ejemplo: con escala 1,1 y origen (600, 40), Text("CUIT", 28, 50, 12) se dibuja en
	 * (630,8; 95) con letra de 13,2 px.
	 */
	struct FPainter
	{
		AHUD* HUD = nullptr;
		UFont* Font = nullptr;
		FVector2D Origin = FVector2D::ZeroVector;
		float S = 1.f;
		float FontBaseHeight = 1.f;  // alto de la letra a escala 1, para pedir tamaños en px

		FVector2D P(float X, float Y) const { return Origin + FVector2D(X, Y) * S; }

		void Rect(float X, float Y, float W, float H, const FLinearColor& Color) const
		{
			const FVector2D A = P(X, Y);
			HUD->DrawRect(Color, A.X, A.Y, W * S, H * S);
		}

		void Line(float X1, float Y1, float X2, float Y2, const FLinearColor& Color, float Thickness = 1.f) const
		{
			const FVector2D A = P(X1, Y1);
			const FVector2D B = P(X2, Y2);
			HUD->DrawLine(A.X, A.Y, B.X, B.Y, Color, Thickness * S);
		}

		/** Contorno de un rectángulo. */
		void Box(float X, float Y, float W, float H, const FLinearColor& Color, float Thickness = 1.f) const
		{
			Line(X, Y, X + W, Y, Color, Thickness);
			Line(X, Y + H, X + W, Y + H, Color, Thickness);
			Line(X, Y, X, Y + H, Color, Thickness);
			Line(X + W, Y, X + W, Y + H, Color, Thickness);
		}

		/** Ancho de un texto con letra de Size px (en px de hoja). */
		float TextWidth(const FString& Text, float Size) const
		{
			float W = 0.f, H = 0.f;
			HUD->GetTextSize(Text, W, H, Font, Size / FontBaseHeight);
			return W;
		}

		/**
		 * Escribe con letra de Size px. Si se pasa MaxW y no entra, achica la letra hasta que
		 * entre. Negrita = se escribe dos veces corrida medio píxel.
		 */
		void Text(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, bool bBold = false, float MaxW = 0.f) const
		{
			if (MaxW > 0.f)
			{
				const float W = TextWidth(Text, Size);
				Size = W > MaxW ? Size * MaxW / W : Size;
			}
			const FVector2D A = P(X, Y);
			const float Scale = Size * S / FontBaseHeight;
			HUD->DrawText(Text, Color, A.X, A.Y, Font, Scale);
			if (bBold)
			{
				HUD->DrawText(Text, Color, A.X + 0.6f * S, A.Y, Font, Scale);
			}
		}

		/** Escribe alineado a la derecha de RightX. */
		void TextRight(const FString& Text, float RightX, float Y, float Size, const FLinearColor& Color, bool bBold = false) const
		{
			this->Text(Text, RightX - TextWidth(Text, Size), Y, Size, Color, bBold);
		}

		/** Escribe centrado en CenterX. */
		void TextCentered(const FString& Text, float CenterX, float Y, float Size, const FLinearColor& Color, bool bBold = false) const
		{
			this->Text(Text, CenterX - TextWidth(Text, Size) * 0.5f, Y, Size, Color, bBold);
		}

		/**
		 * Recuadro con título en una franja gris, como en un formulario impreso.
		 * Ejemplo: Section("REMITENTE (CARGADOR)", 28, 122, 306, 100).
		 */
		void Section(const FString& Title, float X, float Y, float W, float H) const
		{
			Rect(X, Y, W, 20.f, BandFill);
			Box(X, Y, W, H, RuleInk, 1.2f);
			Line(X, Y + 20.f, X + W, Y + 20.f, RuleInk);
			Text(Title, X + 7.f, Y + 3.f, 12.f, Ink, true);
		}

		/** Rótulo chico arriba y el dato abajo. Ejemplo: "Chofer" / "Ramón A. Funes". */
		void Field(const FString& Label, const FString& Value, float X, float Y, float MaxW, const FLinearColor& ValueColor = Ink) const
		{
			Text(Label, X, Y, 11.5f, LabelInk);
			Text(Value, X, Y + 13.f, 16.f, ValueColor, false, MaxW);
		}

		/**
		 * Firma "a mano" con birome: una línea con rulos, siempre igual para la misma semilla.
		 * Ejemplo: Signature(40, 690, 170, 50, 1234) -> garabato de 170 x 50.
		 */
		void Signature(float X, float Y, float W, float H, int32 Seed) const
		{
			FRandomStream Random(Seed);
			const int32 Steps = 90;
			const float Loops = Random.FRandRange(5.f, 8.f);
			const float Phase = Random.FRandRange(0.f, 6.28f);
			FVector2D Prev(X, Y + H * 0.6f);
			for (int32 Index = 1; Index <= Steps; ++Index)
			{
				// Avanza hacia la derecha con rulos que suben y bajan; la altura se apaga al final.
				const float T = Index / static_cast<float>(Steps);
				const float Envelope = FMath::Sin(T * PI) * (0.7f + 0.3f * FMath::Sin(T * 11.f + Phase));
				const float LoopX = FMath::Cos(T * Loops * 2.f * PI + Phase) * W * 0.06f;  // hacia atrás: rulos
				const FVector2D Next(X + T * W * 0.85f + LoopX, Y + H * 0.55f - FMath::Sin(T * Loops * 2.f * PI + Phase) * H * 0.4f * Envelope);
				Line(Prev.X, Prev.Y, Next.X, Next.Y, BlueInk, 1.6f);
				Prev = Next;
			}
			// Rúbrica: un trazo largo por debajo.
			Line(X + W * 0.05f, Y + H * 0.85f, X + W, Y + H * 0.72f, BlueInk, 1.6f);
		}
	};
}

namespace
{
	/**
	 * La carta de porte del trabajo, sobre la hoja (P dibuja en coordenadas de hoja, 680 x 870).
	 * Lo fijo sale del contrato (DT_Contracts) y del transportista (UWaybillSettings); lo
	 * "escrito a mano" (número, fechas, sello de recepción), de Job.Waybill.
	 */
	void DrawWaybillSheet(const FPainter& P, const FActiveJob& Job)
	{
		const FCargoContract& C = Job.Contract;
		const FWaybill& W = Job.Waybill;
		const UWaybillSettings* Carrier = UWaybillSettings::Get();
		const bool bLoaded = Job.Stage == EJobStage::InTransit || Job.Stage == EJobStage::Delivered;
		const bool bDelivered = Job.Stage == EJobStage::Delivered;

		// --- Encabezado ---
		// Ejemplo: "CARTA DE PORTE" y a la derecha "N° 0001-00000017 / ORIGINAL / Emisión: 15/01/2026 14:20".
		P.Text(TEXT("CARTA DE PORTE"), 28.f, 26.f, 30.f, Ink, true);
		P.Text(TEXT("Transporte automotor de cargas por carretera"), 28.f, 64.f, 13.f, LabelInk);
		P.Text(TEXT("Arts. 1296 a 1300 del Código Civil y Comercial de la Nación"), 28.f, 81.f, 12.f, LabelInk);
		P.Box(432.f, 22.f, 220.f, 82.f, RuleInk, 1.2f);
		P.Text(FString::Printf(TEXT("N° %04d-%08d"), Carrier->PointOfIssue, W.Number), 442.f, 28.f, 17.f, Ink, true);
		P.Text(TEXT("ORIGINAL - viaja con la carga"), 442.f, 51.f, 11.5f, LabelInk);
		P.Text(FString::Printf(TEXT("Emisión: %s"), *W.Issued), 442.f, 66.f, 12.f, Ink);
		P.Text(FString::Printf(TEXT("Lugar: %s"), *C.OriginLabel.ToString()), 442.f, 83.f, 12.f, Ink, false, 200.f);
		P.Line(28.f, 112.f, 652.f, 112.f, Ink, 2.f);

		// --- Remitente y destinatario ---
		auto Party = [&P](const FString& Title, float X, const FText& Name, const FString& CUIT, const FText& Address)
		{
			P.Section(Title, X, 122.f, 306.f, 100.f);
			P.Text(Name.ToString(), X + 8.f, 148.f, 15.f, Ink, true, 290.f);
			P.Text(FString::Printf(TEXT("CUIT: %s"), *CUIT), X + 8.f, 172.f, 13.f, Ink);
			P.Text(FString::Printf(TEXT("Domicilio: %s"), *Address.ToString()), X + 8.f, 194.f, 12.f, Ink, false, 290.f);
		};
		Party(TEXT("REMITENTE (CARGADOR)"), 28.f, C.ShipperName, C.ShipperCUIT, C.ShipperAddress);
		Party(TEXT("DESTINATARIO"), 346.f, C.ConsigneeName, C.ConsigneeCUIT, C.ConsigneeAddress);

		// --- Transportista, chofer y vehículo ---
		P.Section(TEXT("TRANSPORTISTA Y VEHÍCULO"), 28.f, 232.f, 624.f, 96.f);
		P.Field(TEXT("Transportista"), Carrier->CarrierName, 36.f, 258.f, 300.f);
		P.Field(TEXT("CUIT"), Carrier->CarrierCUIT, 350.f, 258.f, 140.f);
		P.Field(TEXT("Tractor (dominio)"), Carrier->TractorPlate, 505.f, 258.f, 140.f);
		P.Field(TEXT("Chofer"), Carrier->DriverName, 36.f, 292.f, 300.f);
		P.Field(TEXT("DNI"), Carrier->DriverDNI, 350.f, 292.f, 140.f);
		P.Field(TEXT("Semirremolque (dominio)"), C.TrailerPlate, 505.f, 292.f, 140.f);

		// --- Carga: tabla de bultos ---
		// Ejemplo: "520 | bolsas de 50 kg | Cemento en bolsas | 26.000".
		const float CargoY = 338.f;
		P.Section(TEXT("MERCADERÍA"), 28.f, CargoY, 624.f, 112.f);
		const float Cols[] = {28.f, 118.f, 330.f, 540.f, 652.f};
		P.Line(28.f, CargoY + 42.f, 652.f, CargoY + 42.f, RuleInk);
		P.Line(28.f, CargoY + 80.f, 652.f, CargoY + 80.f, RuleInk);
		for (int32 Index = 1; Index < 4; ++Index)
		{
			P.Line(Cols[Index], CargoY + 20.f, Cols[Index], CargoY + 80.f, RuleInk);
		}
		P.Text(TEXT("Bultos"), Cols[0] + 8.f, CargoY + 25.f, 12.f, LabelInk);
		P.Text(TEXT("Embalaje"), Cols[1] + 8.f, CargoY + 25.f, 12.f, LabelInk);
		P.Text(TEXT("Descripción"), Cols[2] + 8.f, CargoY + 25.f, 12.f, LabelInk);
		P.TextRight(TEXT("Peso (kg)"), Cols[4] - 8.f, CargoY + 25.f, 12.f, LabelInk);
		P.Text(Thousands(C.Packages), Cols[0] + 8.f, CargoY + 52.f, 15.f, Ink);
		P.Text(C.PackageDescription.ToString(), Cols[1] + 8.f, CargoY + 52.f, 15.f, Ink, false, 196.f);
		P.Text(C.Cargo.ToString(), Cols[2] + 8.f, CargoY + 52.f, 15.f, Ink, false, 196.f);
		P.TextRight(Thousands(FMath::RoundToInt64(C.WeightKg)), Cols[4] - 8.f, CargoY + 52.f, 15.f, Ink);
		P.TextRight(FString::Printf(TEXT("Peso total declarado: %s kg"), *Thousands(FMath::RoundToInt64(C.WeightKg))), 644.f, CargoY + 88.f, 12.f, Ink, true);

		// --- Recorrido (y la dársena que anotó Seguridad, en birome) ---
		P.Section(TEXT("RECORRIDO"), 28.f, 460.f, 624.f, 66.f);
		P.Field(TEXT("Lugar de carga"), C.OriginLabel.ToString(), 36.f, 486.f, 300.f);
		P.Field(TEXT("Lugar de entrega"), C.DestinationLabel.ToString(), 350.f, 486.f, 160.f);
		if (const ADeliveryBay* Bay = Job.AssignedBay.Get())
		{
			P.Text(FString::Printf(TEXT("Dársena: %s"), *Bay->GetBayLabel().ToString()), 515.f, 494.f, 15.f, BlueInk, true, 130.f);
		}

		// --- Condiciones ---
		P.Section(TEXT("CONDICIONES"), 28.f, 536.f, 624.f, 96.f);
		P.Field(TEXT("Flete convenido"), UWalletSubsystem::FormatPesos(C.PayARS).ToString(), 36.f, 562.f, 300.f);
		P.Field(TEXT("Entregar hasta"), FString::Printf(TEXT("%s hs"), *W.Deadline), 350.f, 562.f, 290.f);
		P.Field(TEXT("Por demora"), FString::Printf(TEXT("se descuenta el %d %% del flete por minuto"),
			FMath::RoundToInt(C.LatePenaltyPerMinute * 100.f)), 36.f, 596.f, 600.f);

		// --- Firmas ---
		// Remitente al emitir (con el sello de su empresa), transportista al cargar, destinatario al recibir.
		const float SignY = 642.f;
		P.Section(TEXT("FIRMAS"), 28.f, SignY, 624.f, 170.f);
		const FString Captions[] = {TEXT("Remitente (cargador)"), TEXT("Transportista / chofer"), TEXT("Recibí conforme (destinatario)")};
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const float X = 28.f + Index * 208.f;
			if (Index > 0)
			{
				P.Line(X, SignY + 20.f, X, SignY + 170.f, RuleInk);
			}
			P.Line(X + 14.f, SignY + 138.f, X + 194.f, SignY + 138.f, Ink);
			P.TextCentered(Captions[Index], X + 104.f, SignY + 144.f, 11.5f, LabelInk);
		}
		// Sello violeta de la empresa remitente.
		P.Box(44.f, SignY + 34.f, 176.f, 44.f, StampViolet, 1.5f);
		P.Text(C.ShipperName.ToString(), 52.f, SignY + 40.f, 12.f, StampViolet, true, 160.f);
		P.Text(FString::Printf(TEXT("CUIT %s"), *C.ShipperCUIT), 52.f, SignY + 58.f, 11.f, StampViolet);
		const int32 Seed = W.Number * 31;
		P.Signature(50.f, SignY + 76.f, 160.f, 56.f, Seed + 1);
		if (bLoaded)
		{
			P.Signature(256.f, SignY + 76.f, 160.f, 56.f, Seed + 2);
			P.Text(Carrier->DriverName, 262.f, SignY + 120.f, 11.f, BlueInk);
		}
		if (bDelivered)
		{
			P.Signature(464.f, SignY + 80.f, 150.f, 52.f, Seed + 3);
			// Sello rojo de recepción, doble borde. Ejemplo: "RECIBIDO CONFORME / 15/01/2026 18:05 / Puerta A5".
			FString Date, Bay;
			if (!W.Received.Split(TEXT(" - "), &Date, &Bay))
			{
				Date = W.Received;
			}
			P.Box(440.f, SignY + 28.f, 200.f, 76.f, StampRed, 2.f);
			P.Box(445.f, SignY + 33.f, 190.f, 66.f, StampRed, 1.f);
			P.TextCentered(TEXT("RECIBIDO CONFORME"), 540.f, SignY + 38.f, 16.f, StampRed, true);
			P.TextCentered(Date, 540.f, SignY + 60.f, 13.f, StampRed);
			P.TextCentered(Bay, 540.f, SignY + 78.f, 13.f, StampRed, true);
		}

		// --- Pie ---
		P.Line(28.f, 826.f, 652.f, 826.f, RuleInk);
		P.Text(TEXT("Documento ficticio del juego Camionero Argentino: empresas, CUIT, DNI y patentes son inventados."), 28.f, 834.f, 11.5f, LabelInk, false, 624.f);
	}
}

namespace
{
	/**
	 * Cinta de papel pegada abajo de la tabla con los datos del chofer escritos con fibrón, como
	 * hacen los camioneros para que no se les pierda. Se ve siempre, haya viaje o no.
	 * Ejemplo: "Ramón A. Funes - DNI 28.000.417" / "Transportes La Ruta Larga - AG 482 KD".
	 * PENDIENTE: hoy salen de UWaybillSettings (ficticios); cuando exista "Nueva partida", del
	 * perfil que cargue el jugador (guardado en la partida).
	 */
	void DrawDriverTapeOn(const FPainter& Board)
	{
		const UWaybillSettings* Driver = UWaybillSettings::Get();
		const float X = 90.f;
		const float Y = 958.f;
		const float W = BoardW - 180.f;
		const float H = 58.f;
		// Papel de cinta (crema, medio transparente) con sombra y bordes cortados a mano.
		Board.Rect(X + 3.f, Y + 4.f, W, H, FLinearColor(0.f, 0.f, 0.f, 0.3f));
		Board.Rect(X, Y, W, H, FLinearColor(0.72f, 0.62f, 0.38f, 0.93f));
		for (int32 Index = 0; Index < 6; ++Index)
		{
			const float Step = H / 6.f;
			const float Bite = (Index % 2 == 0) ? 5.f : 2.f;
			Board.Line(X - 1.f, Y + Index * Step, X + Bite, Y + (Index + 0.5f) * Step, FLinearColor(0.15f, 0.075f, 0.03f), 3.f);
			Board.Line(X + W + 1.f, Y + Index * Step, X + W - Bite, Y + (Index + 0.5f) * Step, FLinearColor(0.15f, 0.075f, 0.03f), 3.f);
		}
		const FLinearColor Marker(0.015f, 0.015f, 0.02f, 0.95f);
		Board.TextCentered(FString::Printf(TEXT("%s  -  DNI %s"), *Driver->DriverName, *Driver->DriverDNI), X + W * 0.5f, Y + 7.f, 19.f, Marker, true);
		Board.TextCentered(FString::Printf(TEXT("%s  -  CUIT %s  -  Tractor %s"), *Driver->CarrierName, *Driver->CarrierCUIT, *Driver->TractorPlate),
			X + W * 0.5f, Y + 33.f, 14.f, Marker);
	}
}

void AArgenTruckHUD::DrawClipboard()
{
	const AArgenTruckPlayerController* PC = Cast<AArgenTruckPlayerController>(PlayerOwner);
	if (!PC)
	{
		return;
	}

	// Animación: Slide va de 0 (guardada) a 1 (afuera) en ~0,45 s al sacarla y ~0,3 s al guardarla.
	const float DeltaSeconds = GetWorld()->GetDeltaSeconds();
	ClipboardSlide = PC->IsClipboardOpen() ? FMath::Min(ClipboardSlide + DeltaSeconds / 0.45f, 1.f)
		: FMath::Max(ClipboardSlide - DeltaSeconds / 0.3f, 0.f);
	if (ClipboardSlide <= 0.f)
	{
		ClipboardZoomShown = 1.f;
		ClipboardPanShown = FVector2D::ZeroVector;
		return;
	}
	// Frena al llegar (curva "ease out"): rápido al principio, suave al final.
	const float Ease = 1.f - FMath::Pow(1.f - ClipboardSlide, 3.f);
	// Zoom y paneo suavizados hacia lo que pidió el jugador.
	ClipboardZoomShown = FMath::FInterpTo(ClipboardZoomShown, PC->GetClipboardZoom(), DeltaSeconds, 12.f);
	ClipboardPanShown = FMath::Vector2DInterpTo(ClipboardPanShown, PC->GetClipboardPan(), DeltaSeconds, 12.f);

	const UJobSubsystem* JobSystem = Jobs();
	const bool bHasJob = JobSystem && JobSystem->HasActiveJob();

	// Fondo un poco oscurecido, para leer tranquilo (se oscurece a medida que entra la tabla).
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.35f * Ease), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);

	// Tamaño: sin zoom, la tabla ocupa el 88 % del alto de la pantalla. Ejemplo: 1080 px -> escala 0,92.
	// Con zoom crece desde su centro; si ya no entra en la pantalla, el mouse la corre (paneo).
	FPainter Board;
	Board.HUD = this;
	Board.Font = GEngine->GetMediumFont();
	Board.S = Canvas->ClipY * 0.88f / BoardH * ClipboardZoomShown;
	const FVector2D Size(BoardW * Board.S, BoardH * Board.S);
	const FVector2D MaxPan(FMath::Max(0.f, (Size.X - Canvas->ClipX) * 0.5f + 30.f), FMath::Max(0.f, (Size.Y - Canvas->ClipY) * 0.5f + 30.f));
	// Paneo: mouse a la derecha -> la tabla se corre a la izquierda (se ve su derecha); arriba -> baja.
	const FVector2D Pan(-ClipboardPanShown.X * MaxPan.X, ClipboardPanShown.Y * MaxPan.Y);
	// Entrada: desde afuera de la pantalla, a la izquierda.
	const float SlideX = -(1.f - Ease) * (Canvas->ClipX * 0.5f + Size.X * 0.5f + 40.f);
	const FVector2D Center(Canvas->ClipX * 0.5f + SlideX, Canvas->ClipY * 0.47f);
	Board.Origin = Center + Pan - Size * 0.5f;
	float BaseW = 0.f;
	GetTextSize(TEXT("Ag"), BaseW, Board.FontBaseHeight, Board.Font, 1.f);
	Board.FontBaseHeight = FMath::Max(Board.FontBaseHeight, 1.f);

	// --- Tabla: fibrofácil marrón con sombra y vetas suaves ---
	Board.Rect(12.f, 16.f, BoardW, BoardH, FLinearColor(0.f, 0.f, 0.f, 0.45f));
	Board.Rect(0.f, 0.f, BoardW, BoardH, FLinearColor(0.15f, 0.075f, 0.03f));
	FRandomStream Grain(7);
	for (int32 Index = 0; Index < 40; ++Index)
	{
		const float Y = Grain.FRandRange(4.f, BoardH - 4.f);
		Board.Line(4.f, Y, BoardW - 4.f, Y + Grain.FRandRange(-3.f, 3.f), FLinearColor(0.06f, 0.025f, 0.008f, Grain.FRandRange(0.1f, 0.3f)), Grain.FRandRange(1.f, 3.f));
	}
	Board.Box(3.f, 3.f, BoardW - 6.f, BoardH - 6.f, FLinearColor(0.26f, 0.14f, 0.06f, 0.8f), 2.f);
	Board.Box(0.f, 0.f, BoardW, BoardH, FLinearColor(0.04f, 0.02f, 0.008f), 2.f);

	// --- Carta de porte (solo con trabajo) ---
	if (bHasJob)
	{
		const float SheetX = (BoardW - SheetW) * 0.5f;
		Board.Rect(SheetX + 5.f, SheetTop + 7.f, SheetW, SheetH, FLinearColor(0.f, 0.f, 0.f, 0.3f));
		Board.Rect(SheetX, SheetTop, SheetW, SheetH, FLinearColor(0.88f, 0.85f, 0.74f));

		FPainter Sheet = Board;
		Sheet.Origin = Board.P(SheetX, SheetTop);
		DrawWaybillSheet(Sheet, JobSystem->GetActiveJob());
	}

	// --- Cinta con los datos del chofer, abajo ---
	DrawDriverTapeOn(Board);

	// --- Broche de metal (encima de la hoja) ---
	const float ClipX = BoardW * 0.5f;
	const FLinearColor Steel(0.32f, 0.34f, 0.37f);
	const FLinearColor SteelDark(0.09f, 0.095f, 0.11f);
	// Alambre de la palanca, que sobresale por arriba.
	Board.Line(ClipX - 80.f, 40.f, ClipX - 60.f, -14.f, SteelDark, 4.f);
	Board.Line(ClipX + 80.f, 40.f, ClipX + 60.f, -14.f, SteelDark, 4.f);
	Board.Line(ClipX - 60.f, -14.f, ClipX + 60.f, -14.f, SteelDark, 4.f);
	// Placa con remaches y la mordaza que aprieta la hoja.
	Board.Rect(ClipX - 112.f, 16.f, 224.f, 52.f, Steel);
	Board.Line(ClipX - 112.f, 17.f, ClipX + 112.f, 17.f, FLinearColor(0.7f, 0.72f, 0.75f), 2.f);
	Board.Box(ClipX - 112.f, 16.f, 224.f, 52.f, SteelDark, 1.5f);
	Board.Rect(ClipX - 96.f, 30.f, 7.f, 7.f, SteelDark);
	Board.Rect(ClipX + 89.f, 30.f, 7.f, 7.f, SteelDark);
	Board.Rect(ClipX - 104.f, 64.f, 208.f, 16.f, FLinearColor(0.22f, 0.23f, 0.26f));
	Board.Line(ClipX - 104.f, 80.f, ClipX + 104.f, 80.f, FLinearColor(0.f, 0.f, 0.f, 0.4f), 3.f);

	// Ayuda abajo (aparece cuando la tabla terminó de entrar).
	const FText Help = bHasJob ? NSLOCTEXT("ArgenTruckHUD", "ClipboardHelp", "[Rueda] Acercar   [Mouse] Mover la hoja   [TAB] Guardar la tabla")
		: NSLOCTEXT("ArgenTruckHUD", "ClipboardEmpty", "Sin viaje no hay carta de porte: tomá un trabajo en el tablero.   [TAB] Guardar la tabla");
	if (PC->IsClipboardOpen() && ClipboardZoomShown < 1.05f)
	{
		DrawCenteredText(Help, Canvas->ClipY - 34.f, FLinearColor(1.f, 1.f, 1.f, 0.85f * Ease));
	}
}
