// FieldLots.h
// LOTES del campo (D-050): el campo se divide en lotes cuadrados (p. ej. de 400 m) y cada lote
// tiene un cultivo y una dirección de surcos que salen de un "sorteo" fijo (hash) de su número.
// Lo usan las plantas que se generan al jugar (AFieldDressing) y el material del suelo
// (M_Region_Farmland, HLSL escrito por setup_field_dressing.py): LOS DOS TIENEN QUE HACER LA
// MISMA CUENTA, si no el suelo de un lote dice "girasol" y encima crece maíz.
// Ejemplo: punto X = 1.234 m, Y = -560 m, lotes de 400 m -> lote (3, -2); Hash(3, -2) elige
// "maíz" con surcos en dirección X, uno cada 70 cm.

#pragma once

#include "CoreMinimal.h"

namespace FieldLots
{
	/** Hash PCG de 32 bits (el mismo en el HLSL del material). Ejemplo: Pcg(7) -> siempre el mismo número. */
	inline uint32 Pcg(uint32 V)
	{
		const uint32 State = V * 747796405u + 2891336453u;
		const uint32 Word = ((State >> ((State >> 28u) + 4u)) ^ State) * 277803737u;
		return (Word >> 22u) ^ Word;
	}

	/** Número del lote. Ejemplo: (3, -2) -> un uint32 fijo. Los negativos se toman por sus bits. */
	inline uint32 Hash(int32 IX, int32 IY)
	{
		return Pcg(static_cast<uint32>(IX) ^ Pcg(static_cast<uint32>(IY)));
	}

	/** Lote donde cae un punto del mundo (cm). */
	inline FIntPoint LotOf(double XCm, double YCm, double LotCm)
	{
		return FIntPoint(FMath::FloorToInt32(XCm / LotCm), FMath::FloorToInt32(YCm / LotCm));
	}

	/** Sorteo de 0 a 1 del cultivo del lote (16 bits bajos del hash). */
	inline float KindRoll(uint32 H) { return static_cast<float>(H & 0xFFFFu) / 65536.f; }

	/** Surcos en dirección X (true) o Y (false) (bit 16 del hash). */
	inline bool RowsAlongX(uint32 H) { return ((H >> 16) & 1u) == 0u; }
}
