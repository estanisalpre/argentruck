"""make_gas_stations.py
Estaciones de servicio armadas por código (D-056): 3 marcas FICTICIAS x 3 modelos cada una.
  CPF    (paleta azul, como YPF)            CPF_V1 techos-nube, CPF_V2 techo oscuro con LED, CPF_V3 clásica de ruta
  Maxion (paleta magenta, como Axion)       MAXION_V1 techo redondeado, V2 que baja curvo al piso en las 2 puntas, V3 en una
  Bhell  (paleta amarilla y roja, como Shell) BHELL_V1 frente amarillo y rojo, V2 frente que brilla, V3 playa larga de ruta
De las marcas reales solo se toman los COLORES y la forma general de cada foto de referencia
(Saved/Previews/screenshots/gas_stations/): nombres, logos y textos son propios.

Cada estación viene COMPLETA y lista para apoyar al borde de una ruta:
  - Playón de cemento, techo con columnas, islas con surtidor (una por socket Pump_NN).
  - Minimercado "autoservicio" (como la foto del usuario) con la puerta corrediza ABIERTA: se puede
    entrar caminando. Adentro: piso, cielorraso de listones, heladeras con bebidas, góndolas,
    mesas, baños, pantallas del menú y la CAJA (mostrador) donde atiende el vendedor.
  - Cajones de estacionamiento a 90°: autos de frente al minimercado y camiones en un costado.
  - Tótem con el logo y el cartel de precios (los números los pone el juego: socket PriceSign).
Origen = medio del frente del lote, al nivel del suelo; X a lo largo de la ruta, Y hacia adentro
(ejemplo: la ruta pasa por Y < 0 y el minimercado queda al fondo).

Geometría y funcionalidad van separadas, como el resto del proyecto:
  - SM_GS_<ID>        estructura (opaca, apta Nanite) + colisión simple (UCX_) + sockets (SOCKET_).
  - SM_GS_<ID>_Glass  vidrios (transparentes: sin Nanite).
  - SM_GS_<Marca>_Island / _Dispenser / _Counter: van ADENTRO de BP_FuelPump y BP_ShopCounter
    (los que ya cobran el gasoil y venden; Fase 5), ubicados en los sockets Pump_NN y ShopCounter.
    ShopVendor marca dónde queda el vendedor (detrás de la caja).
Datos (colores y medidas): Tools/Blender/gas_stations.json. Todo en metros; el FBX sale en cm.

Uso:   Tools/Scripts/blender.sh Tools/Blender/make_gas_stations.py [--only CPF_V1,BHELL_V3] [--renders <carpeta>]
Salida: SourceArt/GasStations/*.fbx, <ID>.json (sockets y medidas) y GasStations.blend (las 9 estaciones
        como assets: en Blender, Asset Browser -> arrastrar la colección GS_<ID> a la escena).
En la consola: una línea GASSTATION por estación y GASSTATIONS_DONE al final.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gas_station_kit as kit  # noqa: E402
from gas_station_kit import Extras, Part, circle, facing, flat, rect, rounded_rect, superellipse  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "SourceArt", "GasStations")
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gas_stations.json")


class Ctx:
    """Datos de una marca ya convertidos: pal = colores de la marca, N = colores comunes, D = medidas comunes.
    Ejemplo: ctx.pal["primary"] = azul CPF (lineal, listo para el vértice)."""

    def __init__(self, data, brand_key):
        b = data["brands"][brand_key]
        self.key = brand_key
        self.name = b["name"]
        self.market = b["market"]
        self.logo = b["logo"]
        self.pal = {k: kit.hex_to_linear(v) for k, v in b["palette"].items()}
        self.N = {k: kit.hex_to_linear(v) for k, v in data["neutral"].items() if isinstance(v, str) and v.startswith("#")}
        self.products = [kit.hex_to_linear(h) for h in data["neutral"]["product_colors"]]
        self.D = data["defaults"]


# =====================================================================================================
# Logos (propios): se dibujan sobre un marco (Frame) mirando hacia afuera. s = alto del logo en metros.
# =====================================================================================================

def logo(part, ctx, f, s, lit=True):
    """Dibuja el logo de la marca centrado en el marco y devuelve su ancho.
    CPF: rectángulo azul redondeado, "CPF" en blanco y una rayita celeste debajo.
    Maxion: círculo magenta con una X blanca de trazos desparejos.
    Bhell: círculo rojo con centro amarillo y una B roja.
    lit = el fondo brilla (carteles iluminados de noche)."""
    pal, mat = ctx.pal, ("emit" if lit else "paint")
    if ctx.logo == "cpf":
        part.slab(f, rounded_rect(1.9 * s, s, 0.18 * s), 0.0, 0.06, pal["primary"], mat)
        part.text(f.offset(w=0.06), "CPF", 0.5 * s, 0.03, pal["text_on_primary"])
        part.slab(f.offset(v=-0.36 * s, w=0.06), rect(1.1 * s, 0.06 * s), 0.0, 0.02, pal["accent"], mat)
        return 1.9 * s
    if ctx.logo == "maxion":
        part.slab(f, circle(0.5 * s, 40), 0.0, 0.06, pal["primary"], mat)
        part.slab(f.offset(w=0.06), kit.rotate_outline(rect(0.78 * s, 0.16 * s), math.radians(42)), 0.0, 0.03, pal["text_on_primary"])
        part.slab(f.offset(u=0.03 * s, w=0.06), kit.rotate_outline(rect(0.62 * s, 0.09 * s), math.radians(-48)), 0.0, 0.03,
                  pal["text_on_primary"])
        return s
    # bhell
    part.slab(f, circle(0.5 * s, 40), 0.0, 0.05, pal["accent"], mat)
    part.slab(f.offset(w=0.05), circle(0.41 * s, 40), 0.0, 0.02, pal["primary"], mat)
    part.text(f.offset(w=0.07), "B", 0.5 * s, 0.03, pal["accent"])
    return s


# =====================================================================================================
# Piezas que van adentro de los Blueprints (una por marca): isla, surtidor y mostrador de la caja.
# =====================================================================================================

def build_island(ctx):
    """Isla de surtidores: 10 x 1,5 m, 20 cm de alto, puntas redondeadas, bolardos en las puntas
    (con el color de la marca). Origen en el medio, a nivel del suelo; largo en X (igual que BP_FuelPump)."""
    D, N, pal = ctx.D, ctx.N, ctx.pal
    L, W, H = D["island_length"], D["island_width"], D["island_height"]
    p, ex = Part(f"SM_GS_{ctx.name.upper()}_Island"), Extras()
    outline = rounded_rect(L, W, 0.6, 8)
    p.prism(outline, 0.0, H, N["curb"], top=N["concrete_dark"])
    p.band(outline, 0.03, H - 0.04, pal["trim"], grow=0.006)        # franja de color alrededor
    for sx in (-1, 1):
        for dy in (-0.38, 0.38):
            x = sx * (L / 2 - 0.4)
            p.cyl((x, dy, H), (x, dy, H + 0.9), 0.09, 0.09, 12, pal["trim"])
            p.cyl((x, dy, H + 0.68), (x, dy, H + 0.78), 0.095, 0.095, 12, N["paint_white"], caps=False)
        ex.collide_box((sx * (L / 2 - 0.4), 0.0, H), (0.3, 1.0, 0.9))
    # Balde con el secador de vidrios (clásico de las estaciones argentinas).
    p.cyl((1.8, 0.45, H), (1.8, 0.45, H + 0.35), 0.15, 0.17, 12, N["metal_dark"])
    p.cyl((1.8, 0.45, H + 0.2), (1.95, 0.4, H + 0.8), 0.015, 0.015, 6, N["metal"])
    ex.collide_box((0.0, 0.0, 0.0), (L, W, H))
    return p, ex


def build_dispenser(ctx):
    """Surtidor de 1 x 0,6 x 2,2 m que atiende los DOS lados de la isla (caras +Y y -Y): pantalla,
    precios en LED, picos con manguera y cabezal con el nombre de la marca. Origen abajo al medio
    (en el Blueprint va arriba de la isla: 20 cm)."""
    N, pal = ctx.N, ctx.pal
    p, ex = Part(f"SM_GS_{ctx.name.upper()}_Dispenser"), Extras()
    p.box((0, 0, 0), (1.1, 0.7, 0.12), N["metal_dark"])
    p.box((0, 0, 0.12), (1.0, 0.6, 1.6), pal["body"])
    for sx in (-1, 1):
        p.box((sx * 0.5, 0, 0.12), (0.05, 0.62, 1.6), pal["trim"])
    for sy in (-1, 1):
        y = sy * 0.3
        p.box((0, y, 1.0), (0.62, 0.04, 0.5), N["screen"])
        p.box((0, y + sy * 0.022, 1.06), (0.52, 0.01, 0.36), N["screen_glow"], "emit")
        for k, z in enumerate((0.6, 0.72, 0.84)):
            p.box((-0.05, y + sy * 0.01, z), (0.42, 0.02, 0.07), pal["led"] if k == 0 else N["led_white"], "emit")
        p.box((0.3, y + sy * 0.01, 0.62), (0.18, 0.02, 0.22), N["metal"], "metal")   # teclado
        for sx in (-1, 1):
            x = sx * 0.42
            p.box((x, y + sy * 0.04, 0.85), (0.12, 0.08, 0.24), N["metal_dark"])       # pico colgado
            p.box((x, y + sy * 0.09, 0.95), (0.05, 0.08, 0.16), N["rubber"])
            p.cyl((x, y + sy * 0.08, 0.86), (x, y + sy * 0.32, 0.35), 0.022, 0.022, 6, N["rubber"], caps=False)
            p.cyl((x, y + sy * 0.32, 0.35), (x * 0.9, y, 1.66), 0.022, 0.022, 6, N["rubber"], caps=False)
    # Cabezal con la marca, iluminado en las dos caras.
    p.box((0, 0, 1.72), (1.04, 0.64, 0.5), pal["primary"])
    for d in (-1, 1):
        f = facing((0.0, d * 0.325, 1.97), (0, d))
        p.slab(f, rect(0.96, 0.42), 0.0, 0.01, pal["primary"], "emit")
        p.text(f.offset(w=0.01), ctx.name, 0.2, 0.01, pal["text_on_primary"], max_width=0.85)
    ex.collide_box((0, 0, 0), (1.1, 0.7, 2.22))
    return p, ex


def build_counter(ctx, rng):
    """Mostrador de la caja (4 m de largo): mueble blanco con tapa de madera, vitrina de facturas,
    caja registradora y exhibidor de golosinas. ATENCIÓN con el lado: el CLIENTE está en +Y de
    Blender (que en Unreal es -Y) y el VENDEDOR en -Y de Blender (+Y en Unreal, donde
    AShopCounter pone al vendedor). La estación lo coloca girado 180° para que el cliente quede
    del lado de la puerta."""
    N, pal = ctx.N, ctx.pal
    p, ex = Part(f"SM_GS_{ctx.name.upper()}_Counter"), Extras()
    p.box((0, 0, 0), (4.0, 0.7, 1.0), N["panel_white"])
    p.box((0, 0.355, 0.06), (4.0, 0.02, 0.14), pal["trim"])                   # zócalo de la marca (lado cliente)
    p.box((0, 0, 1.0), (4.1, 0.85, 0.05), N["wood"])
    # Vitrina de facturas (punta izquierda), con las facturas adentro.
    p.box((-1.4, 0, 1.05), (1.2, 0.75, 0.06), N["metal_dark"])
    p.box((-1.4, 0.0, 1.11), (1.16, 0.71, 0.44), N["glass"], "glass")
    for i in range(10):
        p.box((-1.88 + i * 0.105, rng.uniform(-0.15, 0.15), 1.13), (0.09, 0.14, 0.05), N["pastry"])
    # Caja registradora con la pantalla hacia el vendedor (-Y).
    p.box((0.7, -0.15, 1.05), (0.42, 0.36, 0.12), N["metal_dark"])
    p.box((0.7, -0.05, 1.17), (0.34, 0.04, 0.26), N["screen"])
    p.box((0.7, -0.075, 1.2), (0.3, 0.01, 0.2), N["screen_glow"], "emit")
    p.box((1.3, 0.2, 1.05), (0.25, 0.2, 0.18), N["metal_dark"])               # posnet
    # Exhibidor de golosinas en la cara del cliente (+Y).
    p.box((1.0, 0.45, 0.05), (1.8, 0.2, 0.9), N["panel_white"])
    for z in (0.12, 0.42, 0.72):
        x = 0.15
        while x < 1.85:
            w = rng.uniform(0.06, 0.14)
            p.box((x + w / 2, 0.56, z), (w, 0.04, rng.uniform(0.1, 0.22)), rng.choice(ctx.products))
            x += w + 0.015
    ex.collide_box((0, 0.05, 0), (4.1, 1.0, 1.55))
    return p, ex


# =====================================================================================================
# Estación: playón, techo, minimercado, cajones, tótem.
# =====================================================================================================

class Station:
    """Lo que se va juntando de una estación: malla principal, vidrios, colisión/sockets y
    dónde van las piezas de los Blueprints (placements: tipo, posición, giro en grados)."""

    def __init__(self, v):
        self.id = v["id"]
        self.main = Part(f"SM_GS_{self.id}")
        self.glass = Part(f"SM_GS_{self.id}_Glass")
        self.ex = Extras()
        self.placements = []
        self.warnings = []
        self.rng = random.Random(self.id)   # siempre la misma estación


def islands_layout(v, D):
    """Centros de las islas. Ejemplo: 3 filas x 2 columnas, filas cada 8 m (carriles de camión entre medio)."""
    c, isl = v["canopy"], v["islands"]
    out = []
    for r in range(isl["rows"]):
        y = c["center_y"] + (r - (isl["rows"] - 1) / 2) * isl["row_spacing"]
        for col in range(isl["cols"]):
            x = c["center_x"] + (col - (isl["cols"] - 1) / 2) * isl["col_spacing"]
            out.append((x, y))
    return out


def build_lot(st, ctx, v):
    """Playón de hormigón (con un faldón de 2,5 m hacia abajo: la estación va a la altura de la ruta,
    que suele ir sobre un terraplén, y el faldón tapa el desnivel hasta el campo; D-059),
    piso más oscuro bajo el techo, flechas de los carriles y columnas de alumbrado."""
    N = ctx.N
    W, Dp = v["lot"]
    c = v["canopy"]
    st.main.prism(rect(W, Dp, 0.0, Dp / 2), -2.5, 0.0, N["concrete_dark"], top=N["concrete"])
    st.ex.collide_box((0.0, Dp / 2, -0.4), (W, Dp, 0.4))
    # Piso de ASFALTO con granitos (textura, más clara que la ruta) sobre todo el lote (D-060).
    st.main.decal(rect(W, Dp, 0.0, Dp / 2), 0.003, N["asphalt"], "asphalt")
    # Entrada pavimentada: del frente del lote hasta la ruta (tapa el pasto y el costado del playón).
    ap = ctx.D["apron_depth"]
    st.main.prism(rect(W, ap, 0.0, -ap / 2), -2.5, -0.005, N["asphalt"], "asphalt")
    st.ex.collide_box((0.0, -ap / 2, -0.405), (W, ap, 0.4))
    cw, cd = c["size"]
    st.main.decal(rect(cw + 2, cd + 2, c["center_x"], c["center_y"]), 0.008, N["concrete_dark"])
    # Flechas pintadas en cada carril (todos de oeste a este: se entra por un lado y se sale por el otro).
    isl = v["islands"]
    ys = sorted({y for _, y in islands_layout(v, ctx.D)})
    lanes = [ys[0] - isl["row_spacing"] / 2] + [(a + b) / 2 for a, b in zip(ys[:-1], ys[1:])] + [ys[-1] + isl["row_spacing"] / 2]
    for y in lanes:
        for x in (c["center_x"] - cw / 2 - 3.0, c["center_x"] + cw / 2 + 3.0):
            st.main.decal(rect(2.2, 0.3, x - 0.5, y), 0.012, N["paint_white"])
            st.main.decal([(x + 0.6, y - 0.55), (x + 1.5, y), (x + 0.6, y + 0.55)], 0.012, N["paint_white"])
    # Alumbrado del playón: dos columnas de 8 m en las esquinas del fondo.
    for x, y in ((-W / 2 + 3.0, Dp - 3.0), (W / 2 - 3.0, Dp - 3.0)):
        st.main.cyl((x, y, 0.0), (x, y, 8.0), 0.12, 0.08, 10, N["metal"], "metal")
        st.main.box((x, y - 0.6, 7.9), (0.5, 1.4, 0.2), N["metal_dark"])
        st.main.decal(rect(0.4, 1.2, x, y - 0.6), 7.895, N["led_white"], "emit", down=True)
        st.ex.collide_box((x, y, 0.0), (0.3, 0.3, 8.0))


def tree(p, ctx, x, y, rng, size=1.0):
    """Arbolito de vereda: tronco y copa de dos bolas (pocas caras). size 1 = ~3,5 m."""
    N = ctx.N
    h = 1.8 * size
    p.cyl((x, y, 0.15), (x, y, 0.15 + h), 0.08 * size, 0.06 * size, 6, N["trunk"])
    p.blob((x, y, 0.15 + h + 0.5 * size), 1.0 * size, N["leaf"], squash=0.85)
    p.blob((x + rng.uniform(-0.4, 0.4) * size, y + rng.uniform(-0.4, 0.4) * size, 0.15 + h + 1.1 * size), 0.65 * size, N["leaf_light"], squash=0.85)


def shrub(p, ctx, x, y, rng):
    p.blob((x, y, 0.35), rng.uniform(0.4, 0.6), ctx.N["leaf_light"] if rng.random() < 0.5 else ctx.N["leaf"], squash=0.7)


def planter(st, ctx, x0, y0, x1, y1, rng, trees_every=10.0):
    """Cantero: cordón de 15 cm con pasto arriba, arbolitos cada `trees_every` m y arbustos entre medio
    (como la foto de la estación con verde en el frente). Colisión baja (el cordón)."""
    N = ctx.N
    st.main.box_between(x0, y0, 0.0, x1, y1, 0.15, N["curb"], top=N["grass"])
    st.ex.collide_between(x0, y0, -0.1, x1, y1, 0.15)
    along_x = (x1 - x0) >= (y1 - y0)
    length = (x1 - x0) if along_x else (y1 - y0)
    n = max(1, int(length // trees_every))
    for i in range(n):
        t = (i + 0.5) / n
        x = x0 + (x1 - x0) * t if along_x else (x0 + x1) / 2
        y = (y0 + y1) / 2 if along_x else y0 + (y1 - y0) * t
        tree(st.main, ctx, x, y, rng, rng.uniform(0.85, 1.15))
        # Arbustos a los costados del árbol.
        for k in (-1, 1):
            off = trees_every * 0.3 * k
            shrub(st.main, ctx, x + (off if along_x else 0.0), y + (0.0 if along_x else off), rng)


def build_planters(st, ctx, v):
    """Verde en el lote: dos canteros en las esquinas del frente (entre ellos, la entrada y la salida)
    y franjas a lo largo de los costados (D-060)."""
    W, Dp = v["lot"]
    rng = st.rng
    pw = max(8.0, W * 0.12)
    planter(st, ctx, -W / 2 + 0.3, 0.4, -W / 2 + pw, 4.2, rng, 6.0)
    planter(st, ctx, W / 2 - pw, 0.4, W / 2 - 0.3, 4.2, rng, 6.0)
    planter(st, ctx, -W / 2 + 0.3, 7.0, -W / 2 + 2.3, Dp - 8.0, rng, 12.0)
    planter(st, ctx, W / 2 - 1.8, 7.0, W / 2 - 0.3, Dp - 8.0, rng, 12.0)


def column(st, ctx, x, y, top, style):
    """Columna del techo, de 0 a `top`, parada sobre la isla. Estilos: round (afinada, CPF_V1),
    pill (redonda blanca, Maxion), redwhite (roja abajo y blanca arriba, BHELL_V3), square."""
    N, pal = ctx.N, ctx.pal
    if style == "round":
        st.main.cyl((x, y, 0.0), (x, y, top + 0.05), 0.32, 0.18, 16, N["metal"], "metal")
    elif style == "pill":
        st.main.cyl((x, y, 0.0), (x, y, top + 0.05), 0.26, 0.26, 20, pal["column"])
    elif style == "redwhite":
        st.main.box((x, y, 0.0), (0.5, 0.5, top * 0.78), pal["accent"])
        st.main.box((x, y, top * 0.78), (0.5, 0.5, top * 0.22 + 0.05), pal["column"])
    else:
        st.main.box((x, y, 0.0), (0.45, 0.45, top + 0.05), pal["column"])
    st.ex.collide_box((x, y, 0.0), (0.55, 0.55, top))


def perimeter(part, cx, cy, cw, cd, z0, z1, color, mat="paint", out=0.03):
    """Franja alrededor de un techo rectangular (4 tiras finas pegadas al frente).
    Ejemplo: la línea LED azul arriba del frente de CPF_V3."""
    x0, x1, y0, y1 = cx - cw / 2, cx + cw / 2, cy - cd / 2, cy + cd / 2
    part.box_between(x0 - out, y0 - out, z0, x1 + out, y0 + 0.02, z1, color, mat)
    part.box_between(x0 - out, y1 - 0.02, z0, x1 + out, y1 + out, z1, color, mat)
    part.box_between(x0 - out, y0, z0, x0 + 0.02, y1, z1, color, mat)
    part.box_between(x1 - 0.02, y0, z0, x1 + out, y1, z1, color, mat)


def under_lights(part, ctx, cx, cy, cw, cd, z, kind):
    """Luces bajo el techo: strips (tiras a lo largo de Y), round (spots redondos) o square (paneles)."""
    led = ctx.N["led_white"]
    if kind == "strips":
        x = cx - cw / 2 + 2.0
        while x < cx + cw / 2 - 1.5:
            part.box((x, cy, z - 0.04), (0.12, cd - 3.0, 0.04), led, "emit")
            x += 2.6
        return
    step = 3.2 if kind == "round" else 3.6
    nx, ny = int((cw - 2) / step), int((cd - 2) / step)
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = cx - nx * step / 2 + i * step
            y = cy - ny * step / 2 + j * step
            shape = circle(0.22, 12, x, y) if kind == "round" else rect(0.7, 0.7, x, y)
            part.decal(shape, z - 0.006, led, "emit", down=True)


def sign_box(st, ctx, cx, y_face, z0, w, h, bg, text, text_color, both=True, depth=0.35, cy=None):
    """Cartel en caja sobre el frente del techo: fondo iluminado y letras. Se repite atrás si both."""
    p = st.main
    sides = [(-1, y_face)] + ([(1, cy + (cy - y_face))] if both and cy is not None else [])
    for d, y in sides:
        p.box((cx, y + d * depth / 2, z0), (w, depth, h), bg)
        f = facing((cx, y + d * depth, z0 + h / 2), (0, d))
        p.slab(f, rect(w - 0.2, h - 0.2), 0.0, 0.01, bg, "emit")
        if text:
            p.text(f.offset(w=0.01), text, h * 0.55, 0.05, text_color, max_width=w - 0.6)


def build_canopy_rect(st, ctx, v):
    """Techos rectos: flat_led (CPF_V2), classic (CPF_V3), flat_band (BHELL_V1), glow_band (BHELL_V2), long (BHELL_V3)."""
    N, pal = ctx.N, ctx.pal
    c = v["canopy"]
    style = c["style"]
    cx, cy, h = c["center_x"], c["center_y"], c["height"]
    cw, cd = c["size"]
    fh = 1.4 if style == "long" else 1.2
    fascia = {"flat_led": N["metal_dark"], "classic": N["panel_white"], "flat_band": pal["primary"],
              "glow_band": N["panel_white"], "long": pal["primary"]}[style]
    p = st.main
    p.box((cx, cy, h), (cw, cd, fh), fascia, top=N["concrete_dark"])
    p.decal(rect(cw - 0.02, cd - 0.02, cx, cy), h - 0.004, N["panel_white"], down=True)
    st.ex.collide_box((cx, cy, h), (cw, cd, fh))
    y_front = cy - cd / 2 - 0.03
    if style == "flat_led":
        perimeter(p, cx, cy, cw, cd, h + fh - 0.3, h + fh - 0.06, pal["led"], "emit")
        sign_box(st, ctx, cx, y_front, h - 0.05, 7.0, fh + 0.6, pal["primary"], "CPF", N["led_white"], cy=cy)
        under_lights(p, ctx, cx, cy, cw, cd, h, "strips")
    elif style == "classic":
        perimeter(p, cx, cy, cw, cd, h + fh - 0.16, h + fh - 0.04, pal["led"], "emit")
        # Carteles azules en las esquinas, asomados hacia arriba (como la foto): uno adelante a la
        # izquierda (se lee desde la ruta) y otro atrás a la derecha.
        for x, y_face, d in ((cx - cw / 2 + 2.6, y_front, -1), (cx + cw / 2 - 2.6, cy + cd / 2 + 0.03, 1)):
            p.box((x, y_face + d * 0.3, h + fh - 0.6), (4.6, 0.6, 1.7), pal["primary"])
            f = facing((x, y_face + d * 0.6, h + fh + 0.25), (0, d))
            p.slab(f, rect(4.4, 1.5), 0.0, 0.01, pal["primary"], "emit")
            p.text(f.offset(w=0.01), "CPF", 0.9, 0.05, pal["text_on_primary"])
        under_lights(p, ctx, cx, cy, cw, cd, h, "round")
    elif style in ("flat_band", "long"):
        red_top = 0.3 if style == "flat_band" else fh * 0.45
        perimeter(p, cx, cy, cw, cd, h, h + red_top, pal["accent"])
        for d, y in ((-1, y_front), (1, cy + cd / 2 + 0.03)):
            f = facing((cx, y, h + red_top + (fh - red_top) / 2), (0, d))
            p.text(f.offset(u=-1.0), ctx.name, (fh - red_top) * 0.75, 0.06, pal["text_on_primary"])
            logo(p, ctx, f.offset(u=2.6), (fh - red_top) * 0.9)
            if style == "long":   # en la playa larga, el emblema también en las dos puntas del frente
                for u in (-cw / 2 + 2.5, cw / 2 - 2.5):
                    logo(p, ctx, f.offset(u=u), fh * 0.9)
        under_lights(p, ctx, cx, cy, cw, cd, h, "square")
    elif style == "glow_band":
        perimeter(p, cx, cy, cw, cd, h, h + 0.12, pal["accent"])
        perimeter(p, cx, cy, cw, cd, h + 0.12, h + fh - 0.08, pal["led"], "emit")
        for d, y in ((-1, y_front - 0.02), (1, cy + cd / 2 + 0.05)):
            f = facing((cx, y, h + fh / 2 + 0.05), (0, d))
            p.text(f, ctx.name, fh * 0.55, 0.06, pal["accent"])
            for u in (-cw / 2 + 1.1, cw / 2 - 1.1):   # emblemas redondos en las esquinas (como la foto)
                logo(p, ctx, f.offset(u=u, v=0.15, w=0.02), fh + 0.5)
        under_lights(p, ctx, cx, cy, cw, cd, h, "square")
    col_style = {"long": "redwhite"}.get(style, "square")
    for x, y in islands_layout(v, ctx.D):
        for dx in (-ctx.D["column_offset"], ctx.D["column_offset"]):
            column(st, ctx, x + dx, y, h, col_style)


def build_canopy_cloud(st, ctx, v):
    """CPF_V1: tres "nubes" (óvalos cuadradones) a distinta altura, borde LED azul, cielorraso de
    madera con líneas radiales (como la foto) y columnas finas que se afinan hacia arriba."""
    N, pal = ctx.N, ctx.pal
    c = v["canopy"]
    cx, cy, h = c["center_x"], c["center_y"], c["height"]
    cw, cd = c["size"]
    discs = [  # (centro x, centro y, semieje a, semieje b, altura de abajo)
        (cx, cy, cw * 0.36, cd * 0.5, h + 0.9),
        (cx - cw * 0.30, cy - 1.0, cw * 0.22, cd * 0.44, h),
        (cx + cw * 0.30, cy + 1.0, cw * 0.22, cd * 0.44, h),
    ]
    p = st.main
    for dx, dy, a, b, z in discs:
        out = superellipse(a, b, 2.5, 72, dx, dy)
        p.prism(out, z, z + 0.42, N["panel_white"])
        p.band(out, z + 0.26, z + 0.42, pal["led"], "emit", grow=0.03)
        p.decal(superellipse(a - 0.05, b - 0.05, 2.5, 72, dx, dy), z - 0.004, N["wood"], down=True)
        rim = superellipse(a - 0.3, b - 0.3, 2.5, 56, dx, dy)
        for k in range(56):   # líneas radiales del cielorraso
            t = 2 * math.pi * k / 56
            ex, ey = rim[k]
            nx, ny = -math.sin(t) * 0.04, math.cos(t) * 0.04
            p.face([(dx, dy, z - 0.008), (ex - nx, ey - ny, z - 0.008), (ex + nx, ey + ny, z - 0.008)],
                   N["wood_dark"], hint=(0, 0, -1))
        for k in range(10):   # aro de spots
            t = 2 * math.pi * k / 10
            p.decal(circle(0.18, 10, dx + a * 0.6 * math.cos(t), dy + b * 0.6 * math.sin(t)), z - 0.01, N["led_white"], "emit", down=True)
        st.ex.collide_box((dx, dy, z), (a * 1.6, b * 1.6, 0.42))

    def roof_height(x, y):
        """Altura del techo sobre (x, y): la nube más BAJA que lo cubre (ahí termina la columna)."""
        best = None
        for dx, dy, a, b, z in discs:
            if (abs(x - dx) / a) ** 2.5 + (abs(y - dy) / b) ** 2.5 <= 0.92 and (best is None or z < best):
                best = z
        return best

    for x, y in islands_layout(v, ctx.D):
        for ddx in (-ctx.D["column_offset"], ctx.D["column_offset"]):
            top = roof_height(x + ddx, y)
            if top is None:
                st.warnings.append(f"columna en ({x + ddx:.1f}, {y:.1f}) fuera de las nubes")
                top = h
            column(st, ctx, x + ddx, y, top, "round")


def pill_profile(depth, thick):
    """Perfil del techo de Maxion: rectángulo con los bordes delantero y trasero bien redondos."""
    return rounded_rect(depth, thick, thick / 2 - 0.01, 8)


def build_canopy_maxion(st, ctx, v):
    """pill (MAXION_V1): techo blanco de bordes redondeados. swoop2 (V2): las dos puntas bajan
    curvas hasta el piso. swoop1 (V3): solo la punta oeste. Líneas LED magenta a lo largo del borde."""
    N, pal = ctx.N, ctx.pal
    c = v["canopy"]
    style = c["style"]
    cx, cy, h = c["center_x"], c["center_y"], c["height"]
    cw, cd = c["size"]
    T = 1.0 if style == "pill" else 0.9
    R = c.get("swoop_radius", 4.0)
    west_swoop = style in ("swoop1", "swoop2")
    east_swoop = style == "swoop2"
    xa = cx - cw / 2 + (R if west_swoop else 0.0)
    xb = cx + cw / 2 - (R if east_swoop else 0.0)
    zc = h + T / 2
    p = st.main
    # Techo principal (barrido recto a lo largo de X); con pata, se mete 0,6 m dentro de la curva.
    p.sweep([(xa - (0.6 if west_swoop else 0.0), cy, zc), (xb + (0.6 if east_swoop else 0.0), cy, zc)],
            pill_profile(cd, T), N["panel_white"])
    st.ex.collide_box(((xa + xb) / 2, cy, h), (xb - xa, cd, T))
    for d in (-1, 1):   # línea LED a lo largo del borde delantero y trasero
        y = cy + d * (cd / 2 + 0.01)
        p.box_between(xa, y - 0.04, zc - 0.07, xb, y + 0.04, zc + 0.07, pal["led"], "emit")
    p.decal(rect(xb - xa - 0.4, cd - T, (xa + xb) / 2, cy), h - 0.004, N["panel_white"], down=True)
    under_lights(p, ctx, (xa + xb) / 2, cy, xb - xa - 1.0, cd - 1.5, h, "square")
    # Patas curvas: una por fila de islas en cada punta que baja (sobre la línea de la isla: no tapan carriles).
    ys = sorted({y for _, y in islands_layout(v, ctx.D)})
    leg = rounded_rect(1.6, T, T / 2 - 0.01, 6)
    for end, x0, sgn in (("west", xa, -1), ("east", xb, 1)):
        if (end == "west" and not west_swoop) or (end == "east" and not east_swoop):
            continue
        for y in ys:
            path = [(x0 + sgn * R * math.sin(math.radians(a)), y, zc - R + R * math.cos(math.radians(a))) for a in range(0, 91, 10)]
            path.append((x0 + sgn * R, y, 0.0))
            side = (0.0, float(sgn), 0.0)   # así el "afuera" del perfil es arriba y después hacia la punta
            p.sweep(path, leg, N["panel_white"], side=side)
            # Línea LED magenta por el lomo de la pata.
            p.sweep(path, [(-0.05, T / 2 - 0.01), (0.05, T / 2 - 0.01), (0.05, T / 2 + 0.03), (-0.05, T / 2 + 0.03)],
                    pal["led"], "emit", side=side, caps=False)
            for a0, a1 in zip(path[:-1], path[1:]):
                st.ex.collide_segment(a0, a1, 0.8, T / 2)
    # Cartel magenta al medio del frente (y atrás), colgado del borde.
    sign_box(st, ctx, cx, cy - cd / 2 - 0.05, h - 0.35, 7.0, 1.4, pal["primary"], ctx.name, pal["text_on_primary"], cy=cy)
    for x, y in islands_layout(v, ctx.D):
        for dx in (-ctx.D["column_offset"], ctx.D["column_offset"]):
            if xa < x + dx < xb:
                column(st, ctx, x + dx, y, h, "pill")


def build_islands(st, ctx, v):
    """Un socket Pump_NN por isla (ahí va un BP_FuelPump: isla + surtidor + playero) y las piezas
    puestas en el .blend para que la estación se vea completa."""
    for i, (x, y) in enumerate(islands_layout(v, ctx.D), start=1):
        st.ex.socket(f"Pump_{i:02d}", (x, y, 0.0), 0.0)
        st.placements.append(("Island", (x, y, 0.0), 0.0))
        st.placements.append(("Dispenser", (x, y, ctx.D["island_height"]), 0.0))


def products_row(part, ctx, rng, x, y0, y1, z, max_h, depth, face_dir):
    """Paquetes en un estante, uno al lado del otro a lo largo de Y (anchos y alturas sorteados).
    face_dir = hacia dónde mira el frente del estante (+1 o -1 en X)."""
    y = y0 + 0.02
    while y < y1 - 0.08:
        w = rng.uniform(0.07, 0.18)
        if y + w > y1:
            break
        part.box((x + face_dir * 0.02, y + w / 2, z), (depth, w, rng.uniform(0.35, 1.0) * max_h), rng.choice(ctx.products))
        y += w + 0.012


def build_shop(st, ctx, v):
    """Minimercado "autoservicio" (foto del usuario): frente vidriado con puerta corrediza abierta,
    fachada blanca con círculos, nombre y logo de la marca; en "full" además un volumen de vidrio
    oscuro arriba. Adentro todo lo de la tienda. Devuelve (x0, x1, y0, y1, door_x)."""
    N, pal, D = ctx.N, ctx.pal, ctx.D
    rng = st.rng
    s = v["shop"]
    sx = s["center_x"]
    w, d, hh = s["size"]
    Dp = v["lot"][1]
    y1 = Dp - D["back_margin"]
    y0 = y1 - d
    x0, x1 = sx - w / 2, sx + w / 2
    fz, gt, sc, t = D["shop_floor"], D["shop_glass_top"], D["shop_ceiling"], 0.25
    door_w = 2.4
    door_x = x0 + w * 0.4
    m, g, ex = st.main, st.glass, st.ex

    # --- Cáscara: piso, paredes, techo -------------------------------------------------------------
    m.box_between(x0, y0, 0.0, x1, y1, fz, N["concrete_dark"], top=N["tile"])
    ex.collide_between(x0, y0, -0.1, x1, y1, fz)
    m.box_between(x0, y1 - t, 0.0, x1, y1, hh + 0.6, N["panel_white"])
    m.box_between(x0, y0 - 0.2, 0.0, x0 + t, y1, hh + 0.6, N["panel_white"])
    m.box_between(x1 - t, y0 - 0.2, 0.0, x1, y1, hh + 0.6, N["panel_white"])
    ex.collide_between(x0, y1 - t, 0.0, x1, y1, hh)
    ex.collide_between(x0, y0 - 0.2, 0.0, x0 + t, y1, hh)
    ex.collide_between(x1 - t, y0 - 0.2, 0.0, x1, y1, hh)
    m.box_between(x0, y0, hh - 0.3, x1, y1, hh, N["metal_dark"], top=N["concrete_dark"])
    ex.collide_between(x0, y0, hh - 0.3, x1, y1, hh)

    # --- Frente vidriado con la puerta abierta ---------------------------------------------------
    dl, dr = door_x - door_w / 2, door_x + door_w / 2
    for a, b in ((x0 + t, dl), (dr, x1 - t)):
        m.box_between(a, y0, fz, b, y0 + 0.15, fz + 0.1, N["metal_dark"])          # riel de abajo
        g.box_between(a, y0 + 0.06, fz + 0.1, b, y0 + 0.08, gt, N["glass"], "glass")
        ex.collide_between(a, y0, 0.0, b, y0 + 0.3, gt + 0.15)
        n = max(1, round((b - a) / 1.6))
        for k in range(n + 1):
            x = a + (b - a) * k / n
            m.box((x, y0 + 0.07, fz), (0.08, 0.15, gt - fz), N["metal_dark"])
    m.box_between(x0, y0, gt, x1, y0 + 0.15, gt + 0.12, N["metal_dark"])
    m.box((door_x, y0 + 0.2, gt - 0.2), (door_w + 2.6, 0.12, 0.2), N["metal_dark"])  # riel de las hojas
    m.box((door_x, y0 - 0.02, gt - 0.16), (0.3, 0.06, 0.1), N["metal"], "metal")   # sensor
    for sgn in (-1, 1):   # las dos hojas corridas (abiertas) detrás del vidrio fijo
        a = door_x + sgn * (door_w / 2 + 0.6)
        g.box((a, y0 + 0.2, fz + 0.02), (1.25, 0.02, gt - fz - 0.25), N["glass"], "glass")
        for e in (-0.61, 0.61):
            m.box((a + e, y0 + 0.2, fz + 0.02), (0.05, 0.05, gt - fz - 0.25), N["metal_dark"])
    ex.socket("ShopDoor", (door_x, y0, fz), 90.0)

    # --- Fachada blanca con círculos, franja, logo y nombre ----------------------------------------
    m.box_between(x0 - 0.1, y0 - 0.2, gt + 0.12, x1 + 0.1, y0 + 0.15, hh + 0.6, N["panel_white"])
    m.box_between(x0 - 0.1, y0 - 0.23, gt + 0.12, x1 + 0.1, y0 - 0.19, gt + 0.32, pal["primary"])
    zf0, zf1 = gt + 0.4, hh + 0.5
    x = x0 + 0.7
    while x < x1 - 0.5:
        z = zf0 + 0.45
        while z < zf1 - 0.3:
            r = rng.uniform(0.18, 0.5)
            m.slab(facing((x + rng.uniform(-0.2, 0.2), y0 - 0.2, z), (0, -1)), circle(r, 16), 0.0, 0.012, N["panel_shade"])
            z += 1.1
        x += 1.25
    fz_mid = (zf0 + zf1) / 2 + 0.1
    logo(m, ctx, facing((x0 + 2.6, y0 - 0.2, fz_mid), (0, -1)).offset(w=0.015), (zf1 - zf0) * 0.85)
    m.text(facing((x1 - 0.6, y0 - 0.2, fz_mid), (0, -1)).offset(w=0.015), ctx.market, 0.75, 0.08, pal["trim"],
           max_width=w * 0.45, align="RIGHT")
    if s["style"] == "full":
        # Volumen de vidrio oscuro sobre el techo (como la foto "exterior_1").
        vx1 = x0 + 0.4 + w * 0.42
        m.box_between(x0 + 0.4, y0 + 0.6, hh, vx1, y1 - 1.0, hh + 2.4, N["glass_dark"], "metal")
        k = x0 + 0.4
        while k <= vx1 + 0.01:
            m.box((k, y0 + 0.58, hh), (0.06, 0.06, 2.4), N["metal"], "metal")
            k += 1.2
    else:
        m.box_between(x0 - 0.1, y1 - 0.2, hh, x1 + 0.1, y1, hh + 0.6, N["panel_white"])   # pretil de atrás

    # --- Cielorraso de listones de madera y luces --------------------------------------------------
    x = x0 + t + 0.1
    while x < x1 - t - 0.05:
        m.box((x, (y0 + y1) / 2, sc), (0.05, d - 2 * t - 0.2, 0.09), N["wood"])
        x += 0.14
    for yy in (y0 + 2.0, (y0 + y1) / 2, y1 - 2.5):
        m.box((sx, yy, sc - 0.05), (w - 3.0, 0.1, 0.05), N["led_white"], "emit")

    # --- Caja: mostrador (pieza del Blueprint), barra de atrás, pantallas del menú ----------------
    cy_c = y1 - 3.2
    ex.socket("ShopCounter", (sx, cy_c, fz), 180.0)
    ex.socket("ShopVendor", (sx, cy_c + 0.8, fz), 180.0)
    st.placements.append(("Counter", (sx, cy_c, fz), 180.0))
    m.box_between(sx - 3.0, y1 - t - 0.65, fz, sx + 3.0, y1 - t, fz + 0.9, N["panel_white"], top=N["wood"])
    ex.collide_between(sx - 3.0, y1 - t - 0.65, fz, sx + 3.0, y1 - t, fz + 0.9)
    for mx in (sx - 1.6, sx - 0.6):   # cafeteras
        m.box((mx, y1 - t - 0.35, fz + 0.9), (0.6, 0.45, 0.65), N["metal_dark"])
        m.box((mx, y1 - t - 0.58, fz + 1.25), (0.4, 0.01, 0.16), N["screen_glow"], "emit")
    for k in range(6):   # vasos apilados
        m.cyl((sx + 0.4 + k * 0.12, y1 - t - 0.3, fz + 0.9), (sx + 0.4 + k * 0.12, y1 - t - 0.3, fz + 1.3), 0.045, 0.05, 8, N["paint_white"])
    m.box_between(sx - 2.5, y1 - t - 0.35, fz + 1.55, sx + 2.5, y1 - t, fz + 1.59, N["wood"])
    xx = sx - 2.4
    while xx < sx + 2.3:
        ww = rng.uniform(0.08, 0.2)
        m.box((xx + ww / 2, y1 - t - 0.18, fz + 1.59), (ww, 0.25, rng.uniform(0.12, 0.3)), rng.choice(ctx.products))
        xx += ww + 0.02
    for k in range(4):   # pantallas del menú
        mx = sx - 2.4 + k * 1.6
        m.box((mx, y1 - t - 0.03, fz + 2.1), (1.4, 0.06, 0.8), N["metal_dark"])
        f = facing((mx, y1 - t - 0.06, fz + 2.5), (0, -1))
        m.slab(f, rect(1.3, 0.7), 0.0, 0.01, N["screen"], "emit")
        m.slab(f.offset(u=-0.3, v=0.05, w=0.01), rect(0.5, 0.4), 0.0, 0.005, rng.choice(ctx.products), "emit")
        m.slab(f.offset(u=0.35, v=0.18, w=0.01), rect(0.45, 0.08), 0.0, 0.005, N["screen_glow"], "emit")
        m.slab(f.offset(u=0.35, v=-0.02, w=0.01), rect(0.45, 0.06), 0.0, 0.005, pal["primary"], "emit")

    # --- Baños -------------------------------------------------------------------------------------
    for k, label in enumerate(("BAÑOS", "PRIVADO")):
        bx = x0 + 1.6 + k * 1.5
        m.box((bx, y1 - t - 0.03, fz), (1.0, 0.06, 2.1), N["wood_dark"])
        m.text(facing((bx, y1 - t - 0.06, fz + 2.35), (0, -1)), label, 0.14, 0.01, N["metal_dark"])

    # --- Heladeras contra la pared este -------------------------------------------------------------
    fy0, fy1 = y0 + 1.5, y1 - 1.2
    n_fr = int((fy1 - fy0) / 0.95)
    fx = x1 - t
    for k in range(n_fr):
        yc = fy0 + 0.475 + k * 0.95
        m.box_between(fx - 0.8, yc - 0.475, fz, fx, yc + 0.475, fz + 0.15, N["metal_dark"])
        m.box_between(fx - 0.8, yc - 0.475, fz + 1.95, fx, yc + 0.475, fz + 2.15, N["metal_dark"])
        m.box((fx - 0.4, yc - 0.455, fz + 0.15), (0.8, 0.04, 1.8), N["metal_dark"])
        m.box_between(fx - 0.06, yc - 0.435, fz + 0.15, fx, yc + 0.435, fz + 1.95, N["fridge_light"], "emit")
        m.box_between(fx - 0.82, yc - 0.03, fz + 0.15, fx - 0.78, yc + 0.03, fz + 1.95, N["metal_dark"])
        g.box_between(fx - 0.82, yc - 0.44, fz + 0.15, fx - 0.8, yc + 0.44, fz + 1.95, N["glass"], "glass")
        m.box((fx - 0.86, yc + 0.35, fz + 0.8), (0.03, 0.03, 0.6), N["metal"], "metal")   # manija
        for z in (fz + 0.3, fz + 0.72, fz + 1.14, fz + 1.56):
            m.box_between(fx - 0.75, yc - 0.43, z - 0.02, fx - 0.06, yc + 0.43, z, N["metal"], "metal")
            col = rng.choice(ctx.products)
            for b in range(6):
                by = yc - 0.36 + b * 0.145
                if rng.random() < 0.1:
                    col = rng.choice(ctx.products)
                m.cyl((fx - 0.62, by, z), (fx - 0.62, by, z + 0.24), 0.035, 0.03, 6, col)
    if n_fr:
        m.box((fx - 0.4, fy0 + n_fr * 0.95 + 0.0, fz + 0.15), (0.8, 0.04, 1.8), N["metal_dark"])
        ex.collide_between(fx - 0.86, fy0, 0.0, fx, fy0 + n_fr * 0.95, fz + 2.15)

    # --- Góndolas (entre la caja y las heladeras) --------------------------------------------------
    gx0, gx1 = sx + 3.2, fx - 0.8 - 1.6
    gy0, gy1 = y0 + 3.2, y1 - 4.6
    xg = gx0 + 0.45
    while xg <= gx1 - 0.45 and gy1 - gy0 > 1.5:
        m.box((xg, (gy0 + gy1) / 2, fz), (0.9, gy1 - gy0, 0.12), N["metal_dark"])
        m.box((xg, (gy0 + gy1) / 2, fz + 0.12), (0.06, gy1 - gy0, 1.45), N["panel_white"])
        for sgn in (-1, 1):
            for z in (fz + 0.12, fz + 0.5, fz + 0.88, fz + 1.26):
                m.box((xg + sgn * 0.23, (gy0 + gy1) / 2, z), (0.4, gy1 - gy0, 0.03), N["panel_white"])
                m.box((xg + sgn * 0.435, (gy0 + gy1) / 2, z - 0.03), (0.01, gy1 - gy0, 0.05), pal["primary"])
                products_row(m, ctx, rng, xg + sgn * 0.23, gy0, gy1, z + 0.03, 0.32, 0.3, sgn)
        ex.collide_between(xg - 0.45, gy0, 0.0, xg + 0.45, gy1, fz + 1.6)
        xg += 2.6

    # --- Mesas para el café, del lado de las ventanas (oeste de la puerta) -------------------------
    rows = [y0 + 1.5] + ([y0 + 3.9] if y1 - 4.5 > y0 + 3.9 else [])
    for ty in rows:
        tx = x0 + 1.5
        while tx < dl - 1.5:
            m.cyl((tx, ty, fz), (tx, ty, fz + 0.03), 0.3, 0.3, 14, N["metal_dark"])
            m.cyl((tx, ty, fz), (tx, ty, fz + 0.72), 0.04, 0.04, 8, N["metal_dark"], caps=False)
            m.cyl((tx, ty, fz + 0.72), (tx, ty, fz + 0.76), 0.4, 0.4, 18, N["wood"])
            for sy in (-0.65, 0.65):
                m.cyl((tx, ty + sy, fz), (tx, ty + sy, fz + 0.45), 0.03, 0.03, 6, N["metal_dark"], caps=False)
                m.cyl((tx, ty + sy, fz + 0.45), (tx, ty + sy, fz + 0.5), 0.2, 0.2, 14, pal["primary"])
            ex.collide_box((tx, ty, 0.0), (0.8, 0.8, fz + 0.76))
            tx += 2.4
    m.cyl((dl - 0.6, y0 + 0.8, fz), (dl - 0.6, y0 + 0.8, fz + 0.8), 0.22, 0.24, 12, N["metal"], "metal")   # tacho

    # --- Afuera: vereda, freezer de hielo, tachos y banco -------------------------------------------
    sw = D["sidewalk_depth"]
    m.box_between(x0 - 1.0, y0 - sw, 0.0, x1 + 1.0, y0 - 0.2, fz, N["curb"])
    ex.collide_between(x0 - 1.0, y0 - sw, -0.1, x1 + 1.0, y0 - 0.2, fz)
    hx = dr + 1.8
    m.box((hx, y0 - 0.75, fz), (1.5, 0.8, 1.0), N["panel_white"])
    m.text(facing((hx, y0 - 1.15, fz + 0.6), (0, -1)), "HIELO", 0.3, 0.03, N["ice_blue"])
    ex.collide_box((hx, y0 - 0.75, 0.0), (1.5, 0.8, fz + 1.0))
    for k in range(2):
        bx = dl - 1.2 - k * 0.6
        m.cyl((bx, y0 - 0.6, fz), (bx, y0 - 0.6, fz + 0.9), 0.24, 0.26, 12, pal["primary"] if k == 0 else N["metal_dark"])
    m.box((x0 + 3.0, y0 - 0.7, fz), (2.0, 0.5, 0.45), N["wood"])
    return x0, x1, y0, y1, door_x


def build_parking(st, ctx, v, shop):
    """Cajones a 90°: autos de frente al minimercado (tope de rueda contra la vereda), dejando
    libre la senda peatonal frente a la puerta; camiones en el costado este, a lo ancho del lote.
    Cada cajón tiene su socket (CarStall_NN / TruckStall_NN) mirando hacia donde queda el frente."""
    N, D = ctx.N, ctx.D
    x0, x1, y0, y1, door_x = shop
    W, Dp = v["lot"]
    sw = D["sidewalk_depth"]
    cw_, cd_ = D["car_stall"]
    ya, yb = y0 - sw - cd_, y0 - sw
    sx = v["shop"]["center_x"]
    cands = sorted((sx + (i - 10) * cw_ for i in range(21)), key=lambda x: abs(x - sx))
    stalls = [x for x in cands if abs(x - door_x) > cw_ / 2 + 2.0 and -W / 2 + 2 < x - cw_ / 2 and x + cw_ / 2 < W / 2 - 2]
    stalls = sorted(stalls[:v["car_stalls"]])
    for i, x in enumerate(stalls, start=1):
        for e in (x - cw_ / 2, x + cw_ / 2):
            st.main.decal(rect(0.12, cd_, e, (ya + yb) / 2), 0.012, N["paint_white"])
        st.main.box((x, yb - 0.6, 0.0), (1.6, 0.15, 0.12), N["paint_yellow"])
        st.ex.socket(f"CarStall_{i:02d}", (x, (ya + yb) / 2, 0.0), 90.0)
    # Senda peatonal de la puerta hacia el techo (barras a lo largo de X, una cada metro).
    c = v["canopy"]
    yz = c["center_y"] + c["size"][1] / 2 + 1.5
    y = yb - 0.8
    while y > yz:
        st.main.decal(rect(3.5, 0.5, door_x, y), 0.012, N["paint_white"])
        y -= 1.0
    # Camiones.
    ts = v["truck_stalls"]
    tw, tl = D["truck_stall"]
    xe = W / 2 - 2.0 if ts["side"] == "east" else -W / 2 + 2.0 + tl
    xs_ = xe - tl
    canopy_x1 = c["center_x"] + c["size"][0] / 2
    if xs_ < canopy_x1 + 6.0:
        st.warnings.append("los cajones de camiones quedan a menos de 6 m del techo")
    yy = ts["start_y"]
    for i in range(ts["count"] + 1):
        st.main.decal(rect(tl, 0.15, (xs_ + xe) / 2, yy + i * tw), 0.012, N["paint_yellow"])
    for i in range(ts["count"]):
        yc = yy + i * tw + tw / 2
        st.main.box((xe - 0.8, yc, 0.0), (0.3, 2.0, 0.15), N["paint_yellow"])   # tope
        st.ex.socket(f"TruckStall_{i + 1:02d}", ((xs_ + xe) / 2, yc, 0.0), 0.0)
    st.main.text(flat((xs_ - 2.5, yy + ts["count"] * tw / 2, 0.012), math.radians(90)), "CAMIONES", 1.2, 0.002, N["paint_yellow"])
    if yy + ts["count"] * tw > Dp - 2 or yb > y0:
        st.warnings.append("cajones fuera del lote")


def build_totem(st, ctx, v):
    """Tótem de la ruta: mira a los que vienen por la ruta (caras +X y -X). Logo arriba, tablero de
    precios en LED (los números los dibuja el juego en el socket PriceSign) y "MERCADO" abajo."""
    N, pal, D = ctx.N, ctx.pal, ctx.D
    tx, H = v["totem"]["x"], v["totem"]["height"]
    ty = 3.0
    body = {"cpf": pal["primary"], "maxion": N["panel_white"], "bhell": N["metal_dark"]}[ctx.key]
    m = st.main
    m.box((tx, ty, 0.0), (1.2, 3.2, 0.5), N["concrete_dark"])
    m.box((tx, ty, 0.5), (0.7, 2.6, H - 0.5), body)
    st.ex.collide_box((tx, ty, 0.0), (1.2, 3.2, H))
    for d in (-1, 1):
        f = facing((tx + d * 0.35, ty, 0.0), (d, 0))
        logo(m, ctx, f.offset(v=H - 1.3), 1.3 if ctx.logo == "cpf" else 1.9)
        if ctx.logo == "maxion":
            m.text(f.offset(v=H - 2.65), ctx.name, 0.4, 0.04, pal["primary"], max_width=2.3)
        rows = D["price_rows"]
        top, step = H - 3.2, 0.62
        m.slab(f.offset(v=top - step * len(rows) / 2 + 0.1), rect(2.4, step * len(rows) + 0.3), 0.0, 0.04, N["screen"])
        for k, label in enumerate(rows):
            vv = top - 0.2 - k * step
            m.text(f.offset(u=-1.1, v=vv, w=0.04), label, 0.2, 0.01, N["paint_white"], max_width=1.2, align="LEFT")
            m.slab(f.offset(u=0.6, v=vv, w=0.04), rect(0.9, 0.36), 0.0, 0.01, pal["led"], "emit")
            # Dónde el juego escribe el precio de esa fila (AGasStation): delante del LED, mirando
            # hacia afuera de la cara. Ejemplo: PriceDigits_2_E = fila "DIÉSEL" de la cara este.
            st.ex.socket(f"PriceDigits_{k}_{'E' if d > 0 else 'W'}", (tx + d * 0.41, ty + d * 0.6, vv), 0.0 if d > 0 else 180.0)
        mv = top - step * len(rows) - 0.6
        m.slab(f.offset(v=mv), rect(2.4, 0.6), 0.0, 0.03, N["panel_white"], "emit")
        m.text(f.offset(v=mv, w=0.03), "MERCADO", 0.3, 0.02, pal["trim"])
    st.ex.socket("PriceSign", (tx, ty, H - 3.2 - 0.62 * len(D["price_rows"]) / 2), 0.0)


def build_station(data, v):
    ctx = Ctx(data, v["brand"])
    st = Station(v)
    build_lot(st, ctx, v)
    style = v["canopy"]["style"]
    if style == "cloud":
        build_canopy_cloud(st, ctx, v)
    elif style in ("pill", "swoop1", "swoop2"):
        build_canopy_maxion(st, ctx, v)
    else:
        build_canopy_rect(st, ctx, v)
    build_islands(st, ctx, v)
    build_planters(st, ctx, v)
    shop = build_shop(st, ctx, v)
    build_parking(st, ctx, v, shop)
    build_totem(st, ctx, v)
    W, Dp = v["lot"]
    x0, x1, y0, y1, _ = shop
    if x0 < -W / 2 or x1 > W / 2 or y1 > Dp:
        st.warnings.append("el minimercado se sale del lote")
    if v["canopy"]["center_y"] + v["canopy"]["size"][1] / 2 + 8 > y0 - ctx.D["sidewalk_depth"] - ctx.D["car_stall"][1]:
        st.warnings.append("poco lugar entre el techo y los cajones de autos (< 8 m)")
    return ctx, st


# =====================================================================================================
# Blender: colecciones como assets, vitrina, exportación y renders de control.
# =====================================================================================================

def new_collection(name, parent):
    col = bpy.data.collections.new(name)
    parent.children.link(col)
    return col


def mark_asset(col, description, tags):
    """La colección queda como asset: Asset Browser -> arrastrarla a cualquier escena (ya armada)."""
    col.asset_mark()
    col.asset_data.description = description
    for t in tags:
        col.asset_data.tags.new(t)


def render_views(folder, inst_loc, v, shop, cam):
    """Dos capturas por estación: desde arriba en diagonal y adentro del minimercado (desde la puerta)."""
    scene = bpy.context.scene
    W, Dp = v["lot"]
    off = Vector(inst_loc)
    x0, x1, y0, y1, door_x = shop
    views = [
        ("aerea", off + Vector((-W * 0.55, -W * 0.45, W * 0.32)), off + Vector((0.0, Dp * 0.42, 2.0))),
        ("ruta", off + Vector((-W * 0.45, -10.0, 1.8)), off + Vector((0.0, Dp * 0.35, 4.0))),
        ("interior", off + Vector((door_x - 0.3, y0 + 0.9, 1.75)), off + Vector((v["shop"]["center_x"] + 2.0, y1 - 2.5, 1.1))),
    ]
    for name, loc, target in views:
        cam.location = loc
        cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(folder, f"{v['id']}_{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    renders = argv[argv.index("--renders") + 1] if "--renders" in argv else None
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    with open(DATA, encoding="utf-8") as fh:
        data = json.load(fh)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Estaciones"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0   # el .blend en metros; el FBX sale en cm (kit.export_fbx)
    os.makedirs(OUT, exist_ok=True)
    library = new_collection("Biblioteca", scene.collection)
    vitrina = new_collection("Vitrina", scene.collection)

    # Piezas de los Blueprints, una vez por marca.
    props = {}
    for bkey in data["brands"]:
        ctx = Ctx(data, bkey)
        col = new_collection(f"GS_{ctx.name.upper()}_Piezas", library)
        made = {}
        for kind, part_ex in (("Island", build_island(ctx)), ("Dispenser", build_dispenser(ctx)),
                              ("Counter", build_counter(ctx, random.Random(bkey)))):
            part, ex = part_ex
            tris = part.triangles()
            obj = part.to_object(part.name, col)
            ucx = kit.make_colliders(obj.name, ex, col)
            kit.export_fbx(os.path.join(OUT, obj.name + ".fbx"), obj, ucx)
            kit.write_mesh_json(os.path.join(OUT, obj.name + ".mesh.json"), ex)
            made[kind] = obj
            print(f"GASPROP {obj.name}: {tris} triángulos, {len(ucx)} colisiones")
        props[bkey] = made
        mark_asset(col, f"Isla, surtidor y mostrador de {ctx.name} (van en BP_FuelPump y BP_ShopCounter)", ["estacion", ctx.key])

    shown = 0
    for v in data["variants"]:
        if only and v["id"] not in only:
            continue
        ctx, st = build_station(data, v)
        col = new_collection(f"GS_{v['id']}", library)
        tris_main, tris_glass = st.main.triangles(), st.glass.triangles()
        main_obj = st.main.to_object(st.main.name, col)
        glass_obj = st.glass.to_object(st.glass.name, col)
        ucx = kit.make_colliders(main_obj.name, st.ex, col)
        sockets = kit.make_sockets(st.ex, main_obj, col)
        # Piezas puestas en su lugar (comparten la malla de la marca: si se cambia una, cambian todas).
        for i, (kind, loc, yaw) in enumerate(st.placements):
            o = bpy.data.objects.new(f"{v['id']}_{kind}_{i:02d}", props[v["brand"]][kind].data)
            o.location = loc
            o.rotation_euler = (0.0, 0.0, math.radians(yaw))
            col.objects.link(o)
        kit.export_fbx(os.path.join(OUT, main_obj.name + ".fbx"), main_obj, ucx, sockets)
        kit.write_mesh_json(os.path.join(OUT, main_obj.name + ".mesh.json"), st.ex)
        kit.export_fbx(os.path.join(OUT, glass_obj.name + ".fbx"), glass_obj)
        info = {
            "id": v["id"], "brand": v["brand"], "lot_m": v["lot"],
            "meshes": {"structure": main_obj.name, "glass": glass_obj.name,
                       "island": props[v["brand"]]["Island"].name, "dispenser": props[v["brand"]]["Dispenser"].name,
                       "counter": props[v["brand"]]["Counter"].name},
            "_ejes": "metros y grados en ejes de Blender (Y hacia adentro del lote). En Unreal, mejor leer los sockets de la malla.",
            "sockets": [{"name": n, "location_m": [round(c, 3) for c in loc], "yaw_deg": yaw} for n, loc, yaw in st.ex.sockets],
            "placements": [{"piece": k, "location_m": [round(c, 3) for c in loc], "yaw_deg": yaw} for k, loc, yaw in st.placements],
            "triangles": {"structure": tris_main, "glass": tris_glass}, "colliders": len(ucx),
            "warnings": st.warnings,
        }
        with open(os.path.join(OUT, v["id"] + ".json"), "w", encoding="utf-8") as fh:
            json.dump(info, fh, ensure_ascii=False, indent=2)
        mark_asset(col, f"Estación {ctx.name} modelo {v['id'][-1]} completa (lote {v['lot'][0]} x {v['lot'][1]} m)",
                   ["estacion", ctx.key])
        # Vitrina: una instancia de cada estación, una marca por fila.
        brand_row = list(data["brands"]).index(v["brand"])
        inst = bpy.data.objects.new(f"Vitrina_{v['id']}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = col
        inst.location = (int(v["id"][-1]) * 170.0 - 170.0, brand_row * 120.0, 0.0)
        vitrina.objects.link(inst)
        v["_inst"] = tuple(inst.location)   # para los renders de control
        for w in st.warnings:
            print(f"GASSTATION_WARN {v['id']}: {w}")
        n_pumps = sum(1 for n, _, _ in st.ex.sockets if n.startswith("Pump_"))
        print(f"GASSTATION {v['id']}: {tris_main} triángulos + {tris_glass} de vidrio, {len(ucx)} colisiones, "
              f"{len(st.ex.sockets)} sockets ({n_pumps} surtidores)")
        shown += 1
    # La Biblioteca no se ve en la escena (solo la Vitrina); sus colecciones son los assets.
    bpy.context.view_layer.layer_collection.children["Biblioteca"].exclude = True
    sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
    sun.rotation_euler = (math.radians(50), 0.0, math.radians(30))
    scene.collection.objects.link(sun)
    blend_path = os.path.join(OUT, "GasStations.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    if renders:
        os.makedirs(renders, exist_ok=True)
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "VERTEX"
        scene.display.shading.show_shadows = True
        scene.render.resolution_x, scene.render.resolution_y = 1600, 900
        cam = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara"))
        cam.data.lens = 24
        scene.collection.objects.link(cam)
        scene.camera = cam
        for v in data["variants"]:
            if "_inst" in v:
                render_views(renders, v["_inst"], v, shop_box(v, Ctx(data, v["brand"])), cam)
    print(f"GASSTATIONS_DONE {shown} estaciones -> {OUT}")


def shop_box(v, ctx):
    """Las mismas cuentas que build_shop (para ubicar la cámara del interior sin rearmar la estación)."""
    w, d, _ = v["shop"]["size"]
    y1 = v["lot"][1] - ctx.D["back_margin"]
    x0 = v["shop"]["center_x"] - w / 2
    return x0, x0 + w, y1 - d, y1, x0 + w * 0.4


main()
