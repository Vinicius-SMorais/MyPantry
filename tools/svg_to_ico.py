"""
Gera assets/icon.ico (e assets/icon.png) a partir da logo do MyPantry.

Rasteriza o desenho de assets/icon.svg com Pillow (sem depender de Cairo/Inkscape,
que costumam ser um problema no Windows). Se o icon.svg for alterado, o desenho
abaixo precisa acompanhar — ou, se preferir, converta o SVG por qualquer outra
ferramenta e salve o resultado como assets/icon.ico.
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 4                      # supersampling
N = 512 * S
ROOT = Path(__file__).resolve().parent.parent


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def new_mask():
    return Image.new("L", (N, N), 0)


def sc(v):
    return [p * S for p in v] if isinstance(v, (list, tuple)) else v * S


def rrect(d, x, y, w, h, r, fill=255):
    d.rounded_rectangle([x * S, y * S, (x + w) * S - 1, (y + h) * S - 1], radius=r * S, fill=fill)


def ellipse(d, cx, cy, rx, ry, fill=255):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill)


def quad(p0, p1, p2, n=40):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in [i / n for i in range(n + 1)]]


def stroke_poly(d, pts, width, fill=255):
    P = [(x * S, y * S) for x, y in pts]
    d.line(P, fill=fill, width=int(width * S), joint="curve")
    r = width * S / 2
    for x, y in (P[0], P[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def solid(canvas, mask, color, alpha=1.0):
    r, g, b, _ = color
    layer = Image.new("RGBA", (N, N), (r, g, b, 255))
    m = mask.point(lambda v: int(v * alpha))
    canvas.alpha_composite(Image.composite(layer, Image.new("RGBA", (N, N), (0, 0, 0, 0)), m))


def gradient(canvas, mask, c0, c1, bbox, diagonal=False, alpha=1.0):
    x0, y0, x1, y1 = [v * S for v in bbox]
    w, h = max(x1 - x0, 1), max(y1 - y0, 1)
    grad = Image.new("RGBA", (N, N))
    px = grad.load()
    for y in range(N):
        v = min(max((y - y0) / h, 0), 1)
        for x in range(0, N):
            if diagonal:
                u = min(max((x - x0) / w, 0), 1)
                t = (u + v) / 2
            else:
                t = v
            px[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3)) + (255,)
    m = mask.point(lambda v: int(v * alpha))
    canvas.alpha_composite(Image.composite(grad, Image.new("RGBA", (N, N), (0, 0, 0, 0)), m))


def shadow(canvas, mask, dy=8, blur=8, opacity=.35):
    shifted = ImageChops.offset(mask, 0, dy * S).filter(ImageFilter.GaussianBlur(blur * S))
    solid(canvas, shifted, hexc("#000000"), opacity)


def draw():
    c = Image.new("RGBA", (N, N), (0, 0, 0, 0))

    m = new_mask(); rrect(ImageDraw.Draw(m), 0, 0, 512, 512, 112)
    gradient(c, m, hexc("#25344a"), hexc("#0e1622"), (0, 0, 512, 512))

    m = new_mask(); d = ImageDraw.Draw(m)
    pts = [(170, 240), (170, 190)] + quad((170, 190), (170, 150), (210, 150))[1:] + \
          [(302, 150)] + quad((302, 150), (342, 150), (342, 190))[1:] + [(342, 240)]
    stroke_poly(d, pts, 16)
    solid(c, m, hexc("#2d333f"))

    def item(fn, color):
        mm = new_mask(); fn(ImageDraw.Draw(mm)); solid(c, mm, hexc(color))

    item(lambda d: ellipse(d, 150, 215, 40, 34), "#4fae4f")
    # elipse rotacionada
    mm = Image.new("L", (N, N), 0)
    tmp = Image.new("L", (N, N), 0); ellipse(ImageDraw.Draw(tmp), 140, 232, 38, 17)
    mm = tmp.rotate(25, center=(140 * S, 232 * S), resample=Image.BICUBIC)  # -25° no SVG (horário→anti-horário)
    solid(c, mm, hexc("#f0a04b"))
    item(lambda d: rrect(d, 198, 158, 42, 90, 15), "#a8dcf7")
    item(lambda d: rrect(d, 207, 146, 24, 16, 4), "#1e88e5")
    item(lambda d: ellipse(d, 275, 205, 42, 42), "#7ac943")
    item(lambda d: ellipse(d, 250, 240, 28, 28), "#e53935")
    item(lambda d: rrect(d, 300, 190, 38, 58, 10), "#f4f4f4")
    item(lambda d: rrect(d, 308, 180, 22, 14, 4), "#cfd3d8")
    item(lambda d: rrect(d, 344, 172, 52, 76, 15), "#fbc02d")
    item(lambda d: rrect(d, 360, 156, 20, 20, 4), "#43a047")

    # cesta (corpo + borda) com sombra
    body = new_mask(); d = ImageDraw.Draw(body)
    poly = [(118, 268), (394, 268), (362, 418)] + quad((362, 418), (358, 438), (338, 438))[1:] + \
           [(174, 438)] + quad((174, 438), (154, 438), (150, 418))[1:]
    d.polygon([(x * S, y * S) for x, y in poly], fill=255)
    rim = new_mask(); rrect(ImageDraw.Draw(rim), 98, 234, 316, 48, 24)
    both = ImageChops.lighter(body, rim)
    shadow(c, both)
    gradient(c, body, hexc("#ff5a52"), hexc("#d42a2a"), (118, 268, 394, 438))
    gradient(c, rim, hexc("#ff6b63"), hexc("#e03232"), (98, 234, 414, 282))

    for x in (160, 198, 236, 274):
        mm = new_mask(); rrect(ImageDraw.Draw(mm), x, 302, 14, 96, 7)
        solid(c, mm, hexc("#a31c1c"), .55)

    # lupa
    ring = new_mask(); d = ImageDraw.Draw(ring)
    d.ellipse([(330 - 71) * S, (350 - 71) * S, (330 + 71) * S, (350 + 71) * S], fill=255)
    d.ellipse([(330 - 53) * S, (350 - 53) * S, (330 + 53) * S, (350 + 53) * S], fill=0)
    fillm = new_mask(); ellipse(ImageDraw.Draw(fillm), 330, 350, 62, 62)
    handle = new_mask(); stroke_poly(ImageDraw.Draw(handle), [(376, 396), (432, 452)], 28)
    lens = ImageChops.lighter(ImageChops.lighter(ring, handle), fillm.point(lambda v: int(v * .18)))
    shadow(c, lens)
    solid(c, fillm, hexc("#ffffff"), .18)
    gradient(c, ring, hexc("#5cc2ff"), hexc("#1f6fe0"), (268, 288, 392, 412), diagonal=True)
    gradient(c, handle, hexc("#5cc2ff"), hexc("#1f6fe0"), (376, 396, 432, 452), diagonal=True)

    hl = new_mask()
    a0 = math.atan2(330 - 350, 298 - 330); a1 = math.atan2(312 - 350, 328 - 330)
    pts = [(330 + 38 * math.cos(a0 + (a1 - a0) * t / 20), 350 + 38 * math.sin(a0 + (a1 - a0) * t / 20)) for t in range(21)]
    stroke_poly(ImageDraw.Draw(hl), pts, 8)
    solid(c, hl, hexc("#ffffff"), .7)
    return c


if __name__ == "__main__":
    big = draw()
    png = big.resize((512, 512), Image.LANCZOS)
    png.save(ROOT / "assets" / "icon.png")
    png.save(ROOT / "assets" / "icon.ico",
             sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("OK: assets/icon.ico e assets/icon.png gerados")
