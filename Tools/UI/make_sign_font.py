"""make_sign_font.py
Letras de los CARTELES DE RUTA (D-069) para el texto en el mundo de Unreal (UTextRenderComponent).

Ese texto necesita una fuente "offline": las letras dibujadas en una textura y, por cada letra, dónde está y cuánto
mide. Este script las dibuja desde la fuente libre Barlow Semi Condensed SemiBold (SIL Open Font License,
SourceArt/Fonts/Barlow/OFL.txt; angosta y gruesa, inspirada en los carteles de ruta, como la letra de los de Vialidad).
  -> SourceArt/Fonts/Barlow/T_SignFont.png   2048 x 1024, blanca; la forma de cada letra va en el canal alfa
                                              (igual que las fuentes que arma Unreal)
  -> SourceArt/Fonts/Barlow/SignFont.json     por cada código (32..255, Latin-1: incluye Á É Í Ó Ú Ñ Ü):
                                              [u, v, ancho, alto] en píxeles + medidas de la letra
Cada letra ocupa una celda del ancho de su avance y del alto de una línea entera (todas iguales): así Unreal las pone
una al lado de la otra y el tamaño del texto (WorldSize) es el alto de la línea. Ejemplo: con WorldSize 30 cm, una
mayúscula mide 30 x cap_ratio (~0,58) = 17 cm.

Ejecutar con: ~/.local/bin/uv run --with pillow Tools/UI/make_sign_font.py
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FOLDER = os.path.join(ROOT, "SourceArt", "Fonts", "Barlow")
TTF = os.path.join(FOLDER, "BarlowSemiCondensed-SemiBold.ttf")
EM_PX = 112                 # tamaño de la letra al dibujarla (se ve nítida hasta ~1 m de alto en pantalla)
ATLAS = (2048, 1024)
GAP = 8                     # separación entre celdas (que los mips no mezclen letras vecinas)
CODES = [c for c in range(32, 256) if not 127 <= c < 160]


def main():
    font = ImageFont.truetype(TTF, EM_PX)
    ascent, descent = font.getmetrics()
    line_h = ascent + descent
    cap_top = font.getbbox("H")[1]            # desde arriba de la línea hasta arriba de la "H"
    cap_h = ascent - cap_top
    img = Image.new("RGBA", ATLAS, (255, 255, 255, 0))
    mask = Image.new("L", ATLAS, 0)
    draw = ImageDraw.Draw(mask)
    chars = {}
    x, y = GAP, GAP
    for code in CODES:
        ch = chr(code)
        advance = max(1, int(round(font.getlength(ch))))
        if x + advance + GAP > ATLAS[0]:
            x, y = GAP, y + line_h + GAP
            if y + line_h + GAP > ATLAS[1]:
                raise SystemExit("SIGNFONT_FALLA: no entran las letras en la textura")
        draw.text((x, y), ch, font=font, fill=255)   # el origen del texto es arriba de la línea (ascent)
        chars[code] = [x, y, advance, line_h]
        x += advance + GAP
    img.putalpha(mask)
    img.save(os.path.join(FOLDER, "T_SignFont.png"))
    data = {"_comentario": "Generado por Tools/UI/make_sign_font.py. Píxeles de T_SignFont.png. Fuente: Barlow Semi "
                           "Condensed SemiBold (SIL OFL 1.1).",
            "texture_size": list(ATLAS), "em_px": EM_PX, "ascent_px": ascent, "descent_px": descent, "line_px": line_h,
            "cap_px": cap_h, "cap_ratio": round(cap_h / line_h, 4), "cap_top_ratio": round(cap_top / line_h, 4),
            "chars": {str(k): v for k, v in chars.items()}}
    with open(os.path.join(FOLDER, "SignFont.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    print(f"SIGNFONT_DONE {len(chars)} letras, línea {line_h} px, mayúscula {cap_h} px "
          f"({cap_h / line_h:.2f} de la línea), última fila en y = {y}")


if __name__ == "__main__":
    main()
