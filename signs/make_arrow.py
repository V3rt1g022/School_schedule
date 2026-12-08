"""Стрелка-указатель «Новая школа · Королёв» в SVG для УФ-печати.

Готовый размер 600×150 мм, вылеты 3 мм, текст в кривых, контур реза отдельным слоем.
Знак — крыша с пазлами из логотипа «Новой школы» (без надписи) слева во всю высоту доски,
с белой обводкой и трубой, как в шапке расписания; справа название в две строки, кегль подбирается под место.

Запуск: python3 make_arrow.py <шрифт RobotoCondensed-Black (.ttf/.woff)> <крыша .svg> <выход .svg>
"""
import re, sys, math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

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

def text_d(txt, size, track, x_left, base):
    """Путь строки, выровненной по левому краю краски x_left."""
    b = ink_box(txt, size, track); x0 = x_left - b[0]
    pen = SVGPathPen(gs)
    run(txt, size, track, lambda k, cx: TransformPen(pen, (k, 0, 0, -k, x0 + cx, base)))
    return pen.getCommands(), b

# ---------- знак слева: крыша с пазлами на всю высоту ----------
FR = 6.0 + 0.8                    # внутренняя кромка белой рамки
PAD = 4.5                         # зазор от рамки до белого силуэта
Y0, Y1 = FR + PAD, H - FR - PAD   # силуэт занимает высоту от Y0 до Y1
K_M = 12 * 1.4 / 520              # обводка m = K_M·полуширина (геометрия логотипа)
ROOF_SCALE = 0.75                 # крыша на 75% от полной высоты доски
ROOF_H = ROOF_SCALE * (Y1 - Y0) / (1 + K_M + K_M * math.sqrt(2))
half = ROOF_H                     # скаты под 45°: полуширина = высоте
u = half / 520.0
m = K_M * half
dm = m * math.sqrt(2)
roof_top = (H - (ROOF_H + dm + m)) / 2 + dm   # по центру по высоте
base_y = roof_top + ROOF_H
ax = FR + PAD + dm + half         # левый угол силуэта у рамки
ROOF_W = 2 * half

src = open(ROOF).read()
rw_px, rh_px = map(float, re.search(r'width="(\d+)" height="(\d+)"', src).groups())
paths = '\n'.join(re.findall(r'<path [^>]+/>', src))
f = ROOF_W / rw_px
st = 53 / math.sqrt(2) * u        # толщина трубы = толщине ската
chx, cht = ax + 249.5 * u, roof_top + 118 * u
L, R = chx - st / 2, chx + st / 2
yr = lambda x: roof_top + (x - ax)       # внешняя кромка правого ската
white_roof = [(ax, roof_top - dm), (ax - half - dm, base_y + m), (ax + half + dm, base_y + m)]
chim_out = [(L - m, cht - m), (R + m, cht - m), (R + m, yr(R + m)), (L - m, yr(L - m))]
chim = [(L, cht), (R, cht), (R, yr(R) - dm), (L, yr(L) - dm)]

# ---------- текст справа: три строки, кегль подбирается под место ----------
LINES = [('НОВАЯ ШКОЛА', '#ffffff', 0.0), ('КОРОЛЁВ', YELLOW, 0.10)]
REL = [1.0, 0.72]            # высота прописных относительно первой строки
GAP = [0.30]                # зазоры между строками, доля высоты прописной 1-й строки
TX = ax + half + dm + 12.0        # левый край текста: правее силуэта
SIDE = 10.0                       # отступ от рамки на острие

def edge_x(y):
    """Правая граница поля на высоте y: рамка острия минус отступ."""
    yy = min(y, H - y)
    return TIP + (W - TIP) * yy / (H / 2) - 6.0 * math.sqrt(2) - SIDE

def layout(cap):
    rows, y = [], None
    tops = []
    for i, (t, c, tr) in enumerate(LINES):
        ci = cap * REL[i]; size = ci / CAP; b = ink_box(t, size, tr * size)
        rows.append([t, c, size, tr * size, b, ci])
    total = sum(-r[4][1] for r in rows) + cap * sum(GAP)
    y = (H - total) / 2
    for i, r in enumerate(rows):
        y += -r[4][1]; r.append(y)          # базовая линия
        if i < len(rows) - 1: y += cap * GAP[i]
    return rows, total

def fits(cap):
    rows, total = layout(cap)
    if total > (H - 2 * (FR + PAD)): return False
    for t, c, size, tr, b, ci, base in rows:
        w = b[2] - b[0]
        if TX + w > min(edge_x(base + b[1]), edge_x(base)): return False
    return True

lo, hi = 10.0, 80.0
for _ in range(40):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if fits(mid) else (lo, mid)
rows, total = layout(lo)
# ---------- положение по горизонтали: равные зазоры ----------
# зазор слева — от буквы «Н» до белого силуэта крыши (скат и труба),
# зазор справа — от последней «А» до белой рамки на острие; меряем по контуру букв.
def glyph_pts(txt, size, track, idx, x_left, base):
    """Точки контура idx-й буквы строки (с контрольными — с запасом)."""
    b = ink_box(txt, size, track); x0 = x_left - b[0]
    k, cx, n = size / upm, 0.0, 0
    for ch in txt:
        if ch == ' ':
            cx += 0.24 * size + track; continue
        g = cmap[ord(ch)]
        if n == idx:
            rp = DecomposingRecordingPen(gs); gs[g].draw(rp)
            return [(x0 + cx + px * k, base - py * k) for _, pts in rp.value for px, py in pts]
        cx += gs[g].width * k + track; n += 1

def sil_right(y):
    """Правая граница белого силуэта знака на высоте y."""
    x = ax + (y - (roof_top - dm)) if roof_top - dm <= y <= base_y + m else -1e9
    if cht - m <= y <= yr(R + m): x = max(x, R + m)
    return x

FRAME_IN = offset_poly(arrow, -(6.0 + 0.8))  # внутренняя кромка белой рамки
def frame_right(y):
    xs = []
    for i in range(len(FRAME_IN)):
        (x1, y1), (x2, y2) = FRAME_IN[i], FRAME_IN[(i + 1) % len(FRAME_IN)]
        if min(y1, y2) <= y <= max(y1, y2) and y1 != y2 and max(x1, x2) > W / 2:
            xs.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return max(xs)

t0, _, size0, tr0, b0, _, base0 = rows[0]
n_last = len(t0.replace(' ', '')) - 1
def gaps(x_left):
    gl = min(x - sil_right(y) for x, y in glyph_pts(t0, size0, tr0, 0, x_left, base0))
    gr = min(frame_right(y) - x for x, y in glyph_pts(t0, size0, tr0, n_last, x_left, base0))
    return gl, gr
gl, gr = gaps(TX)
X1 = TX + (gr - gl) / 2                  # сдвиг, после которого зазоры равны
GAP_L, GAP_R = gaps(X1)
BOX_R = ax + half + dm                   # правый край габаритной рамки знака

texts = []
W1 = b0[2] - b0[0]                       # ширина первой строки: остальные центрируются под ней
for t, c, size, tr, b, ci, base in rows:
    d, _ = text_d(t, size, tr, X1 + (W1 - (b[2] - b[0])) / 2, base)
    texts.append(f'<path id="text-{t}" d="{d}" fill="{c}"/>')
CAP1 = lo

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
    {chr(10).join(texts)}
  </g>
  <g id="CutContour" inkscape:groupmode="layer" inkscape:label="CutContour">
    <path d="{d_of(arrow)}" fill="none" stroke="#ec008c" stroke-width="0.25"/>
  </g>
</svg>
'''
open(OUT, 'w').write(svg)
print(f'крыша {ROOF_W:.0f}×{ROOF_H:.0f} мм; прописные {CAP1:.1f} мм; текст с {X1:.1f} мм, габарит знака до {BOX_R:.1f} мм (заход {BOX_R - X1:.1f} мм); зазоры {GAP_L:.1f} / {GAP_R:.1f} мм')
