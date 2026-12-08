"""Стрелка-указатель «Новая школа · Королёв» в SVG для УФ-печати.

Готовый размер 600×150 мм, вылеты 3 мм, текст в кривых, контур реза отдельным слоем.
Знак — крыша с пазлами из логотипа «Новой школы» (без надписи), над крупным названием,
с белой обводкой и трубой, как в фирменной шапке расписания.

Запуск: python3 make_arrow.py <шрифт RobotoCondensed-Black (.ttf/.woff)> <крыша .svg> <выход .svg>
"""
import re, sys, math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

FONT, ROOF, OUT = sys.argv[1:4]

W, H, TIP, BLEED = 600.0, 150.0, 500.0, 3.0
NAVY, WHITE, YELLOW, ROOF_INK = '#163b6d', '#ffffff', '#f8b712', '#2a4973'

# ---------- форма стрелки ----------
def offset_poly(pts, d):
    """Сдвиг выпуклого многоугольника (обход по часовой, ось y вниз) наружу на d."""
    n = len(pts); lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy)
        lines.append(((x1 + dy / L * d, y1 - dx / L * d), (dx, dy)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out

def d_of(pts):
    return 'M' + ' L'.join(f'{x:.3f},{y:.3f}' for x, y in pts) + ' Z'

arrow = [(0, 0), (TIP, 0), (W, H / 2), (TIP, H), (0, H)]
bleed, frame = offset_poly(arrow, BLEED), offset_poly(arrow, -6.0)

# ---------- текст в кривые ----------
font = TTFont(FONT)
gs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font['head'].unitsPerEm
CAP = font['OS/2'].sCapHeight / upm

def run(txt, size, track, pen_factory):
    k, cx = size / upm, 0.0
    for ch in txt:
        if ch == ' ':
            cx += 0.24 * size + track; continue
        g = cmap[ord(ch)]
        gs[g].draw(pen_factory(k, cx))
        cx += gs[g].width * k + track

def ink_box(txt, size, track=0.0):
    bp = BoundsPen(gs)
    run(txt, size, track, lambda k, cx: TransformPen(bp, (k, 0, 0, -k, cx, 0)))
    return bp.bounds                      # xmin, ymin (верх, < 0), xmax, ymax

def text_d(txt, size, track, cx_mid, base):
    b = ink_box(txt, size, track); x0 = cx_mid - (b[0] + b[2]) / 2
    pen = SVGPathPen(gs)
    run(txt, size, track, lambda k, cx: TransformPen(pen, (k, 0, 0, -k, x0 + cx, base)))
    return pen.getCommands(), b

# ---------- раскладка по вертикали ----------
ROOF_W = 112.0                     # ширина крыши, мм (высота = половина: скаты под 45°)
ROOF_H = ROOF_W / 2
CAP1, CAP2 = 36.0, 17.5           # высота прописных: «НОВАЯ ШКОЛА», «КОРОЛЁВ»
G1, G2 = 6.5, 7.5                 # зазоры: крыша → название, название → город
TRACK2 = 0.14                     # разрядка «КОРОЛЁВ», доля кегля
t1, t2 = 'НОВАЯ ШКОЛА', 'КОРОЛЁВ'
s1, s2 = CAP1 / CAP, CAP2 / CAP
b2 = ink_box(t2, s2, TRACK2 * s2)
dots = -b2[1] - CAP2              # точки над Ё выступают над прописными
total = ROOF_H + G1 + CAP1 + G2 + dots + CAP2
roof_top = (H - total) / 2
base1 = roof_top + ROOF_H + G1 + CAP1
base2 = base1 + G2 + dots + CAP2
CX = 268.0                        # ось композиции: середина поля до острия
d1, b1 = text_d(t1, s1, 0.0, CX, base1)
d2, _ = text_d(t2, s2, TRACK2 * s2, CX, base2)

# ---------- знак: крыша с пазлами ----------
src = open(ROOF).read()
rw_px, rh_px = map(float, re.search(r'width="(\d+)" height="(\d+)"', src).groups())
paths = '\n'.join(re.findall(r'<path [^>]+/>', src))
f = ROOF_W / rw_px
ax, base_y, half = CX, roof_top + ROOF_H, ROOF_W / 2
# геометрия логотипа в долях полуширины крыши (как в шапке расписания)
u = half / 520.0
m = 12 * u * 1.4                  # ширина белой обводки
dm = m * math.sqrt(2)
st = 53 / math.sqrt(2) * u        # толщина трубы = толщине ската
chx, cht = ax + 249.5 * u, roof_top + 118 * u
L, R = chx - st / 2, chx + st / 2
yr = lambda x: roof_top + (x - ax)       # внешняя кромка правого ската

white_roof = [(ax, roof_top - dm), (ax - half - dm, base_y + m), (ax + half + dm, base_y + m)]
chim_out = [(L - m, cht - m), (R + m, cht - m), (R + m, yr(R + m)), (L - m, yr(L - m))]
chim = [(L, cht), (R, cht), (R, yr(R) - dm), (L, yr(L) - dm)]

svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Стрелка-указатель «Новая школа · Королёв». Готовый размер 600×150 мм, вылеты по 3 мм.
     Слой «Печать» — изображение с вылетами; слой «CutContour» — контур реза, не печатается.
     Текст в кривых, знак векторный. Цвета в RGB. -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
     width="{W + 2 * BLEED}mm" height="{H + 2 * BLEED}mm" viewBox="{-BLEED} {-BLEED} {W + 2 * BLEED} {H + 2 * BLEED}">
  <title>Новая школа · Королёв — стрелка-указатель 600×150 мм</title>
  <g id="print" inkscape:groupmode="layer" inkscape:label="Печать">
    <path id="board" d="{d_of(bleed)}" fill="{NAVY}"/>
    <path id="frame" d="{d_of(frame)}" fill="none" stroke="{WHITE}" stroke-width="1.6"/>
    <g id="roof-mark">
      <path id="roof-white" d="{d_of(white_roof)}" fill="{WHITE}"/>
      <path id="chimney-white" d="{d_of(chim_out)}" fill="{WHITE}"/>
      <g id="roof-puzzles" transform="translate({ax - half:.3f},{roof_top:.3f}) scale({f:.6f})">
{paths}
      </g>
      <path id="chimney" d="{d_of(chim)}" fill="{ROOF_INK}"/>
    </g>
    <path id="text-school" d="{d1}" fill="{WHITE}"/>
    <path id="text-city" d="{d2}" fill="{YELLOW}"/>
  </g>
  <g id="CutContour" inkscape:groupmode="layer" inkscape:label="CutContour">
    <path d="{d_of(arrow)}" fill="none" stroke="#ec008c" stroke-width="0.25"/>
  </g>
</svg>
'''
open(OUT, 'w').write(svg)
print(f'название: ширина {b1[2] - b1[0]:.0f} мм, от {CX - (b1[2] - b1[0]) / 2:.0f} до {CX + (b1[2] - b1[0]) / 2:.0f}; '
      f'крыша сверху {roof_top:.1f} мм, низ города {base2:.1f} мм')
