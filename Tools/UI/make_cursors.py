"""Punteros del mouse del juego (D-064): flecha blanca con borde oscuro y sombra suave, y la misma en celeste
para cuando se pasa por un botón ("Hand"). Se dibujan 4 veces más grandes y se achican (bordes suaves).
Salida: Content/Slate/Cursors/Pointer.png y Hand.png (los lee Unreal como cursores de hardware, ver
DefaultEngine.ini [/Script/Engine.UserInterfaceSettings]).
Ejecutar con: ~/.local/bin/uv run --with pillow python Tools/UI/make_cursors.py
"""
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Content", "Slate", "Cursors")
SIZE, K = 32, 4
# Flecha (en px de 32 x 32): punta arriba a la izquierda.
ARROW = [(2, 2), (2, 24), (7.5, 19), (11.5, 28), (15.5, 26.2), (11.5, 17.5), (19, 17.5)]


def cursor(fill, path):
    big = Image.new("RGBA", (SIZE * K, SIZE * K), (0, 0, 0, 0))
    pts = [(x * K, y * K) for x, y in ARROW]
    # Sombra: la flecha corrida y desenfocada.
    shadow = Image.new("RGBA", big.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).polygon([(x + 1.6 * K, y + 1.8 * K) for x, y in pts], fill=(0, 0, 0, 110))
    shadow = shadow.filter(ImageFilter.GaussianBlur(1.6 * K))
    big.alpha_composite(shadow)
    d = ImageDraw.Draw(big)
    d.polygon(pts, fill=(14, 18, 24, 255))                       # borde oscuro
    inner = [(2.0, 4.6), (2.0, 21.4), (7.9, 16.2), (12.2, 25.6), (14.1, 24.8), (9.9, 15.9), (16.3, 15.9)]
    d.polygon([(x * K + 0.9 * K, y * K) for x, y in inner], fill=fill)
    img = big.resize((SIZE, SIZE), Image.LANCZOS)
    img.save(path)
    print("cursor", path)


os.makedirs(OUT, exist_ok=True)
cursor((250, 251, 252, 255), os.path.join(OUT, "Pointer.png"))
cursor((86, 170, 236, 255), os.path.join(OUT, "Hand.png"))
