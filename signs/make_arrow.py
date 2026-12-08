"""Стрелка-указатель «Новая школа · Королёв» в SVG для УФ-печати.
Размер 600×150 мм, вылеты 3 мм, текст в кривых, логотип в векторе, контур реза отдельным слоем."""
import re, sys, math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

FONT = sys.argv[1]
LOGO = sys.argv[2]
OUT = sys.argv[3]

W, H, TIP, BLEED = 600.0, 150.0, 500.0, 3.0
NAVY, WHITE, YELLOW, ORANGE = '#163b6d', '#ffffff', '#f8b712', '#f15b22'


def offset_poly(pts, d):
    """Сдвиг выпуклого многоугольника (по часовой стрелке в осях SVG) наружу на d."""
    n = len(pts); lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy)
        nx, ny = dy / L, -dx / L            # внешняя нормаль при обходе по часовой (y вниз)
        lines.append(((x1 + nx * d, y1 + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out

def pts2d(pts):
    return 'M' + ' L'.join(f'{x:.3f},{y:.3f}' for x, y in pts) + ' Z'

arrow = [(0, 0), (TIP, 0), (W, H / 2), (TIP, H), (0, H)]
bleed = offset_poly(arrow, BLEED)
inner = offset_poly(arrow, -6.0)

# ---------- текст в кривые ----------
font = TTFont(FONT)
gs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font['head'].unitsPerEm

def text_path(txt, x, base, size, track=0.0):
    """Путь строки: x — левый край, base — базовая линия, size — кегль в мм."""
    k = size / upm; pen = SVGPathPen(gs); cx = 0.0
    for ch in txt:
        if ch == ' ':
            cx += 0.24 * size + track; continue
        g = cmap[ord(ch)]
        tp = TransformPen(pen, (k, 0, 0, -k, x + cx, base))
        gs[g].draw(tp)
        cx += gs[g].width * k + track
    return pen.getCommands(), cx - track

def ink_box(txt, size, track=0.0):
    k = size / upm; bp = BoundsPen(gs); cx = 0.0
    for ch in txt:
        if ch == ' ':
            cx += 0.24 * size + track; continue
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(bp, (k, 0, 0, -k, cx, 0)))
        cx += gs[g].width * k + track
    return bp.bounds  # xmin, ymin(верх, отриц.), xmax, ymax

def fit(txt, box_w, cap, track_em=0.0):
    """Кегль: высота прописной = cap, но строка не шире box_w."""
    capH = font['OS/2'].sCapHeight / upm
    size = cap / capH
    b = ink_box(txt, size, track_em * size)
    if b[2] - b[0] > box_w:
        size *= box_w / (b[2] - b[0])
    return size

TX0, TX1 = 176.0, 492.0           # поле текста: от плашки с логотипом до начала острия
t1, t2 = 'НОВАЯ ШКОЛА', 'КОРОЛЁВ'
s1 = fit(t1, TX1 - TX0, 46)
s2 = fit(t2, TX1 - TX0, 27, 0.12)
b1, b2 = ink_box(t1, s1), ink_box(t2, s2, 0.12 * s2)
cap1, cap2 = -b1[1], -b2[1]       # высота над базовой (у Ё — с точками)
gap = 13.0
block = cap1 + gap + cap2 + 0     # Ё выше прописных, поэтому считаем по реальным краям
top = (H - (cap1 + gap + (b2[3] - b2[1]))) / 2
base1 = top + cap1
base2 = base1 + gap + cap2
w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
cxm = (TX0 + TX1) / 2
d1, _ = text_path(t1, cxm - w1 / 2 - b1[0], base1, s1)
d2, _ = text_path(t2, cxm - w2 / 2 - b2[0], base2, s2, 0.12 * s2)

# полоса-разделитель в цветах пазлов логотипа между строками
stripe_y = base1 + gap / 2 - 1.2
sw = min(w1, 210.0); sx = cxm - sw / 2
cols = ['#e61b25', ORANGE, YELLOW, '#0fb090', '#1579b8']
stripe = ''.join(f'<rect x="{sx + i * sw / 5:.3f}" y="{stripe_y:.3f}" width="{sw / 5:.3f}" height="2.4" fill="{c}"/>' for i, c in enumerate(cols))

# ---------- логотип ----------
src = open(LOGO).read()
lw_px, lh_px = map(float, re.search(r'width="(\d+)" height="(\d+)"', src).groups())
paths = '\n'.join(re.findall(r'<path [^>]+/>', src))
BX, BY, BW, BH = 12.0, 12.0, 152.0, 126.0
lw = 136.0; ls = lw / lw_px; lh = lh_px * ls
lx, ly = BX + (BW - lw) / 2, BY + (BH - lh) / 2

svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Стрелка-указатель «Новая школа · Королёв». Готовый размер 600×150 мм, вылеты по 3 мм.
     Слой «Печать» — изображение с вылетами; слой «CutContour» — контур реза (обрезной формат), не печатается.
     Текст переведён в кривые, логотип — векторный. Цвета заданы в RGB. -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
     width="{W + 2 * BLEED}mm" height="{H + 2 * BLEED}mm" viewBox="{-BLEED} {-BLEED} {W + 2 * BLEED} {H + 2 * BLEED}">
  <title>Новая школа · Королёв — стрелка-указатель 600×150 мм</title>
  <g id="print" inkscape:groupmode="layer" inkscape:label="Печать">
    <path id="board" d="{pts2d(bleed)}" fill="{NAVY}"/>
    <path id="frame" d="{pts2d(inner)}" fill="none" stroke="{WHITE}" stroke-width="1.6" stroke-linejoin="miter"/>
    <rect id="logo-plate" x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="9" fill="{WHITE}"/>
    <g id="logo" transform="translate({lx:.3f},{ly:.3f}) scale({ls:.6f})">
{paths}
    </g>
    <path id="text-school" d="{d1}" fill="{WHITE}"/>
    <g id="stripe">{stripe}</g>
    <path id="text-city" d="{d2}" fill="{YELLOW}"/>
  </g>
  <g id="CutContour" inkscape:groupmode="layer" inkscape:label="CutContour">
    <path d="{pts2d(arrow)}" fill="none" stroke="#ec008c" stroke-width="0.25"/>
  </g>
</svg>
'''
open(OUT, 'w').write(svg)
print('size1', round(s1, 1), 'size2', round(s2, 1), 'w1', round(w1), 'w2', round(w2), 'base', round(base1, 1), round(base2, 1))
