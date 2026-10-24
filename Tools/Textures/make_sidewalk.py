"""make_sidewalk.py — textura de VEREDA ARGENTINA (D-065): baldosas de 20 x 20 cm de 64 panes (8 x 8 cuadraditos de 2,5 cm),
como la de Saved/Previews/screenshots/vereda_argentina.png. Hecha por código (sin fotos de nadie), repetible sin costuras.

Una imagen cubre 1,6 m x 1,6 m (8 x 8 baldosas) a 2048 px (1,28 px por mm). Sale en gris claro neutro: en Unreal cada
vereda (gris, blanca, amarilla, rosada, terracota) es la MISMA textura teñida (MI_CitySidewalk_<n>).
  T_CitySidewalk_BC.png  color (gris, con el tono de cada baldosa, manchas, juntas sucias, alguna rajada o cambiada)
  T_CitySidewalk_N.png   relieve (normal map): cada pan apenas levantado, con el borde redondeado; juntas más hondas
  T_CitySidewalk_R.png   rugosidad (R) y suciedad (G): las juntas y las manchas, más ásperas
Ejemplo: ~/.local/bin/uv run --with numpy --with pillow Tools/Textures/make_sidewalk.py [--size 2048] [--seed 3]
"""
import argparse
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "SourceArt", "City", "Sidewalk")
TILES = 8          # baldosas por lado en la imagen (8 x 20 cm = 1,6 m)
PANES = 8          # panes por lado en cada baldosa (64 panes)


def periodic_noise(rng, size, cells):
    """Ruido suave que se repite sin costura: una grilla de 'cells' x 'cells' al azar, agrandada (bilineal con vuelta)."""
    g = rng.random((cells, cells))
    t = np.arange(size) * cells / size
    i0 = np.floor(t).astype(int) % cells
    i1 = (i0 + 1) % cells
    f = t - np.floor(t)
    f = f * f * (3 - 2 * f)
    rows = g[i0][:, i0] * (1 - f)[None, :] + g[i0][:, i1] * f[None, :]
    rows1 = g[i1][:, i0] * (1 - f)[None, :] + g[i1][:, i1] * f[None, :]
    return rows * (1 - f)[:, None] + rows1 * f[:, None]


def fbm(rng, size, base, octaves=4):
    """Ruido con detalle (varias escalas). Ejemplo: fbm(rng, 2048, 8) -> manchas grandes y chicas, de 0 a 1."""
    out = np.zeros((size, size))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        out += amp * periodic_noise(rng, size, base * 2 ** o)
        total += amp
        amp *= 0.5
    return out / total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=2048)
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args()
    S = args.size
    rng = np.random.default_rng(args.seed)
    tile_px = S / TILES
    pane_px = tile_px / PANES
    y, x = np.mgrid[0:S, 0:S].astype(np.float64)
    # En qué baldosa y en qué pan cae cada píxel, y qué tan lejos está del borde del pan / de la baldosa.
    tx, ty = (x // tile_px).astype(int), (y // tile_px).astype(int)
    lx, ly = x - tx * tile_px, y - ty * tile_px
    px, py = np.mod(lx, pane_px), np.mod(ly, pane_px)
    d_pane = np.minimum(np.minimum(px, pane_px - px), np.minimum(py, pane_px - py))           # px al borde del pan
    d_tile = np.minimum(np.minimum(lx, tile_px - lx), np.minimum(ly, tile_px - ly))           # px al borde de la baldosa
    groove = pane_px * 0.11          # media ranura entre panes (~2,7 mm)
    joint = pane_px * 0.16           # media junta entre baldosas
    # Altura: cada pan es una meseta con el borde redondeado; las ranuras y las juntas, hondas.
    h_pane = np.clip((d_pane - groove * 0.35) / (groove * 1.6), 0, 1)
    h_pane = h_pane * h_pane * (3 - 2 * h_pane)
    h_tile = np.clip((d_tile - joint * 0.5) / joint, 0, 1)
    height = 0.55 * h_pane * h_tile + 0.45 * h_tile
    # Cada baldosa: un tono, una inclinación mínima (no quedaron todas parejas) y, a veces, rajada o cambiada.
    tone = rng.normal(0.0, 0.016, (TILES, TILES))
    tilt_x, tilt_y = rng.normal(0, 0.04, (TILES, TILES)), rng.normal(0, 0.04, (TILES, TILES))
    swapped = rng.random((TILES, TILES)) < 0.05        # una baldosa de otra partida (otro tono)
    tone[swapped] += rng.choice([-0.05, 0.045], size=swapped.sum())
    height += tilt_x[ty, tx] * (lx / tile_px - 0.5) + tilt_y[ty, tx] * (ly / tile_px - 0.5)
    grain = fbm(rng, S, 64, 3)                          # grano del cemento
    height += (grain - 0.5) * 0.06
    # Rajaduras: unas líneas quebradas dentro de algunas baldosas.
    crack = np.zeros((S, S))
    for _ in range(3):
        cx, cy = rng.integers(0, TILES, 2)
        p = np.array([cx * tile_px + rng.uniform(0.1, 0.9) * tile_px, cy * tile_px + rng.uniform(0.1, 0.9) * tile_px])
        ang = rng.uniform(0, np.pi)
        for _step in range(40):
            ang += rng.normal(0, 0.35)
            q = p + np.array([np.cos(ang), np.sin(ang)]) * pane_px * 0.35
            n = 8
            for k in range(n):
                c = (p + (q - p) * k / n).astype(int) % S
                crack[max(c[1] - 1, 0):c[1] + 2, max(c[0] - 1, 0):c[0] + 2] = 1.0
            p = q
    height -= crack * 0.35
    # Color: gris claro neutro + tono de la baldosa + grano + suciedad (manchas grandes y juntas).
    dirt_big = np.clip((fbm(rng, S, 4, 4) - 0.52) * 3.0, 0, 1)
    dirt_small = np.clip((fbm(rng, S, 32, 3) - 0.6) * 4.0, 0, 1)
    # Solo el fondo de las ranuras y de las juntas (líneas finas): ahí se junta la tierra.
    in_groove = np.maximum(1.0 - np.clip((d_pane - groove * 0.45) / (groove * 0.6), 0, 1),
                           1.0 - np.clip((d_tile - joint * 0.45) / (joint * 0.6), 0, 1))
    dirt = np.clip(0.45 * dirt_big + 0.3 * dirt_small + 0.6 * in_groove + 0.4 * crack, 0, 1)
    base = 0.74 + tone[ty, tx] + (grain - 0.5) * 0.08
    lum = base * (1.0 - 0.38 * dirt)
    warm = np.stack([lum * 1.01, lum, lum * 0.97], axis=-1)        # el cemento es apenas cálido
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(warm, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_CitySidewalk_BC.png"))
    # Normal: pendiente de la altura (con vuelta, para que repita sin costura). Fuerza: unos 2 mm de relieve.
    strength = 2.2
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    n = np.stack([-dx, dy, np.ones_like(dx)], axis=-1)            # DirectX/Unreal: verde hacia abajo de la imagen
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_CitySidewalk_N.png"))
    rough = np.clip(0.72 + 0.2 * dirt + (grain - 0.5) * 0.1, 0, 1)
    mask = np.stack([rough, dirt, np.zeros_like(dirt)], axis=-1)
    Image.fromarray((mask * 255).astype(np.uint8)).save(os.path.join(OUT, "T_CitySidewalk_R.png"))
    # Vista de control: la imagen repetida 2 x 2 (para ver que no haya costuras).
    bc = Image.open(os.path.join(OUT, "T_CitySidewalk_BC.png"))
    prev = Image.new("RGB", (S, S))
    small = bc.resize((S // 2, S // 2))
    for i in range(2):
        for j in range(2):
            prev.paste(small, (i * S // 2, j * S // 2))
    prev.resize((1024, 1024)).save(os.path.join(OUT, "preview_sidewalk.png"))
    print(f"SIDEWALK_RESULT OK: {S} px = {TILES * 0.2:.1f} m, {TILES * TILES} baldosas de {PANES * PANES} panes -> {OUT}")


if __name__ == "__main__":
    main()
