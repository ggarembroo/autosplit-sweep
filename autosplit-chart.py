# -*- coding: utf-8 -*-
# KRUKO autosplit chart. tg series = s3 session + s3b reruns. pp series = r2 session.
import csv, glob, os, math
from PIL import Image, ImageDraw, ImageFont

D = r'C:\kruko\autosplit-sweep'

def read_text(path):
    b = open(path, 'rb').read()
    if b.startswith(b'\xff\xfe'):
        return b.decode('utf-16', errors='replace').lstrip('\ufeff')
    if b.startswith(b'\xef\xbb\xbf'):
        return b.decode('utf-8-sig', errors='replace')
    try:
        return b.decode('utf-8')
    except Exception:
        return b.decode('cp1251', errors='replace')

def parse_run(path):
    txt = read_text(path)
    rdr = csv.DictReader([l for l in txt.splitlines() if l.strip()])
    out = {}
    for r in rdr:
        nprompt = int(float(r.get('n_prompt') or 0)); ngen = int(float(r.get('n_gen') or 0))
        if nprompt > 0:
            out['pp'] = dict(n=nprompt, ts=float(r['avg_ts']), sd=float(r['stddev_ts']), ns=float(r['avg_ns']))
        elif ngen > 0:
            out['tg'] = dict(n=ngen, ts=float(r['avg_ts']), sd=float(r['stddev_ts']), ns=float(r['avg_ns']))
    return out

def mstok(rec):
    return rec['ns'] / rec['n'] / 1e6

def load(prefix):
    out = {}
    for f in sorted(glob.glob(os.path.join(D, 'run_' + prefix + '_*.csv'))):
        out[os.path.basename(f)[4:-4]] = parse_run(f)
    return out

s3 = load('s3'); s3b = load('s3b'); r2 = load('r2')

# --- tg series ---
tg_f = mstok(s3['s3_fast']['tg']); tg_s = mstok(s3['s3_slow']['tg'])
tg_f_sd = s3['s3_fast']['tg']['sd'] / s3['s3_fast']['tg']['ts'] * 100
tg_s_sd = s3['s3_slow']['tg']['sd'] / s3['s3_slow']['tg']['ts'] * 100
tg_meas = {1.0: (tg_f, tg_f_sd), 0.0: (tg_s, tg_s_sd)}
for s in (0.9, 0.8, 0.7, 0.3):
    rec = s3[f"s3_{int(s*100)}_{100-int(s*100)}"]['tg']
    tg_meas[s] = (mstok(rec), rec['sd'] / rec['ts'] * 100)
for s in (0.6, 0.5):
    rec = s3b[f"s3b_{int(s*100)}_{100-int(s*100)}"]['tg']
    tg_meas[s] = (mstok(rec), rec['sd'] / rec['ts'] * 100)

# --- pp series ---
pp_f = (mstok(r2['r2_fast_a']['pp']) + mstok(r2['r2_fast_b']['pp'])) / 2
pp_s = (mstok(r2['r2_slow_a']['pp']) + mstok(r2['r2_slow_b']['pp'])) / 2
pp_f_sd = r2['r2_fast_a']['pp']['sd'] / r2['r2_fast_a']['pp']['ts'] * 100
pp_s_sd = r2['r2_slow_a']['pp']['sd'] / r2['r2_slow_a']['pp']['ts'] * 100
pp_meas = {1.0: (pp_f, pp_f_sd), 0.0: (pp_s, pp_s_sd)}
for s in (0.9, 0.8, 0.7, 0.6, 0.5, 0.3):
    rec = r2[f"r2_{int(s*100)}_{100-int(s*100)}"]['pp']
    pp_meas[s] = (mstok(rec), rec['sd'] / rec['ts'] * 100)

s_tg = tg_s / (tg_f + tg_s)
s_pp = pp_s / (pp_f + pp_s)

# --- palettes ---
W, H = 1560, 1180
BG = (13, 15, 20); PANEL = (19, 22, 29); GRID = (36, 43, 56)
TEXT = (231, 234, 243); MUTED = (142, 150, 170); DIM = (98, 106, 122)
BLUE = (96, 165, 250); ORANGE = (251, 191, 36); GREEN = (52, 211, 153)
PURPLE = (167, 139, 250); ACCENT = (124, 108, 240); GRAY = (140, 148, 164)

img = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(img)

def loadf(kind, size):
    paths = {'bold': r'C:\Windows\Fonts\segoeuib.ttf', 'semi': r'C:\Windows\Fonts\seguisb.ttf', 'reg': r'C:\Windows\Fonts\segoeui.ttf'}
    try:
        return ImageFont.truetype(paths[kind], size)
    except Exception:
        try:
            return ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', size)
        except Exception:
            return ImageFont.load_default()

def B(s): return loadf('bold', s)
def S(s): return loadf('semi', s)
def R(s): return loadf('reg', s)

def text(x, y, s, f, fill=TEXT, anchor='la'):
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)

def dashed(pts, fill, width=2, dash=14, gap=10):
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        ln = math.hypot(x2 - x1, y2 - y1)
        if ln <= 0: continue
        ux, uy = (x2 - x1) / ln, (y2 - y1) / ln
        t = 0.0
        while t < ln:
            t2 = min(t + dash, ln)
            d.line([x1 + ux * t, y1 + uy * t, x1 + ux * t2, y1 + uy * t2], fill=fill, width=width)
            t = t2 + gap

def marker(x, y, fill, r=6):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=(255, 255, 255), width=2)

def errbar(x, y, ms, sd_pct, color):
    h = max(ms * sd_pct / 100, 0.4)
    d.line([x, y - h, x, y + h], fill=color, width=2)
    d.line([x - 5, y - h, x + 5, y - h], fill=color, width=2)
    d.line([x - 5, y + h, x + 5, y + h], fill=color, width=2)

# --- header ---
text(40, 24, 'КРУКО', B(26), ACCENT)
text(150, 24, '· автосплит: доля быстрого узла против времени', B(26), TEXT)
text(40, 68, 'Свип tensor-split на двух разнородных rpc-узлах (loopback). Вертикальный пунктир — точка баланса, где времена обработки узлов равны.', R(18), MUTED)
text(40, 94, 'Оптимум одиночного потока — не она, а максимум доли быстрого: любой сплит дороже одного быстрого узла.', R(18), MUTED)

# --- panel A ---
d.rounded_rectangle([40, 132, 1520, 632], radius=18, fill=PANEL)
text(70, 150, 'Генерация (tg), мс на токен — меньше лучше', S(23), TEXT)

XA = lambda s: 150 + s * 1330
YA = lambda v: 596 - v / 45.0 * 380

# legend row
ly = 190
lx = 70
def hleg(x, color, txt, kind='line'):
    if kind == 'dash':
        dashed([(x, ly + 8), (x + 52, ly + 8)], color, 3)
    elif kind == 'dot':
        marker(x + 24, ly + 8, color, 5)
    else:
        d.line([x, ly + 8, x + 52, ly + 8], fill=color, width=4)
    text(x + 64, ly, txt, R(16), color)
    return x + 64 + int(d.textlength(txt, font=R(16))) + 30

lx = hleg(lx, BLUE, 'вклад быстрого узла')
lx = hleg(lx, ORANGE, 'вклад слабого узла')
lx = hleg(lx, GRAY, 'сумма = модель цепочки', 'dash')
lx = hleg(lx, GREEN, 'замер', 'dot')

for v in range(0, 46, 5):
    y = YA(v)
    d.line([140, y, 1480, y], fill=GRID, width=1)
    text(128, y, str(v), R(14), DIM, anchor='rm')
for i in range(0, 11):
    x = XA(i / 10)
    d.line([x, 216, x, 596], fill=GRID, width=1)
    text(x, 604, f'{i*10}%', R(14), DIM, anchor='ma')

# components + sum
d.line([XA(0), YA(0), XA(1), YA(tg_f)], fill=BLUE, width=3)
d.line([XA(0), YA(tg_s), XA(1), YA(0)], fill=ORANGE, width=3)
dashed([(XA(0), YA(tg_s)), (XA(1), YA(tg_f))], GRAY, 3)

# balance
bx = XA(s_tg)
dashed([(bx, 216), (bx, 596)], PURPLE, 3, dash=10, gap=8)
text(bx + 10, 224, f'баланс {s_tg*100:.0f}%', S(17), PURPLE)
text(bx + 10, 246, 'времена узлов равны', R(15), MUTED)
marker(bx, YA(s_tg * tg_f), PURPLE, 7)

# measured line + points
xs = sorted(tg_meas.keys())
d.line([(XA(s), YA(tg_meas[s][0])) for s in xs], fill=GREEN, width=3, joint='curve')
for s in xs:
    ms, sd = tg_meas[s]
    errbar(XA(s), YA(ms), ms, sd, GREEN)
    marker(XA(s), YA(ms), GREEN)

text(XA(0.995), YA(39.5), 'минимум — один быстрый узел (21.9 мс)', S(16), GREEN, 'ra')

# --- panel B ---
d.rounded_rectangle([40, 652, 1520, 1076], radius=18, fill=PANEL)
text(70, 670, 'Обработка промта (pp), мс на токен — меньше лучше', S(23), TEXT)

XB = lambda s: 150 + s * 1330
YB = lambda v: 1040 - v / 15.0 * 320

for v in range(0, 16, 3):
    y = YB(v)
    d.line([140, y, 1480, y], fill=GRID, width=1)
    text(128, y, str(v), R(14), DIM, anchor='rm')
for i in range(0, 11):
    x = XB(i / 10)
    d.line([x, 720, x, 1040], fill=GRID, width=1)
    text(x, 1048, f'{i*10}%', R(14), DIM, anchor='ma')

d.line([XB(0), YB(0), XB(1), YB(pp_f)], fill=BLUE, width=3)
d.line([XB(0), YB(pp_s), XB(1), YB(0)], fill=ORANGE, width=3)
dashed([(XB(0), YB(pp_s)), (XB(1), YB(pp_f))], GRAY, 3)

bx2 = XB(s_pp)
dashed([(bx2, 720), (bx2, 1040)], PURPLE, 3, dash=10, gap=8)
text(bx2 + 10, 728, f'баланс {s_pp*100:.0f}%', S(17), PURPLE)
text(bx2 + 10, 750, 'времена узлов равны', R(15), MUTED)
marker(bx2, YB(s_pp * pp_f), PURPLE, 7)

xs2 = sorted(pp_meas.keys())
d.line([(XB(s), YB(pp_meas[s][0])) for s in xs2], fill=GREEN, width=3, joint='curve')
for s in xs2:
    ms, sd = pp_meas[s]
    errbar(XB(s), YB(ms), ms, sd, GREEN)
    marker(XB(s), YB(ms), GREEN)

text(XB(0.995), YB(12.2), 'минимум — один узел (3.8 мс)', S(16), GREEN, 'ra')
text(XB(0.30), YB(5.6), 'правее баланса замер идёт ниже суммы', R(15), MUTED)
text(XB(0.30), YB(4.3), 'стадии промта частично перекрываются', R(15), MUTED)

# --- footer ---
text(40, 1096, 'Сетап: два ggml-rpc-server на loopback (быстрый 12 потоков, слабый 1), llama-bench b10743, Qwen2.5-0.5B Q4_K_M, 24 слоя (шаг доли ≈ 4%).', R(15), DIM)
text(40, 1118, f'Баланс: s* = t_слабого / (t_быстрого + t_слабого). Итог: tg {s_tg*100:.0f}% быстрому · pp {s_pp*100:.0f}% быстрому. Для одиночного потока оптимум — максимум доли быстрого (память ограничивает).', R(15), DIM)
text(40, 1140, 'Абсолютные времена плавают между сессиями (busy-poll шедулера, до 2x); воспроизводится: любой сплит дороже быстрого узла, 60/50 стабильно лучшие из сплитов (27-29 мс).', R(15), DIM)
text(1470, 1096, '17.10.2026', R(15), DIM, 'ra')

img.save(r'C:\kruko\autosplit-sweep.png')
with open(os.path.join(D, 'results.csv'), 'w', encoding='utf-8') as fh:
    fh.write('metric,share_fast_pct,ms_per_token,sd_pct\n')
    for s in sorted(tg_meas, reverse=True):
        ms, sd = tg_meas[s]
        fh.write(f'tg,{int(s*100)},{ms:.2f},{sd:.1f}\n')
    for s in sorted(pp_meas, reverse=True):
        ms, sd = pp_meas[s]
        fh.write(f'pp,{int(s*100)},{ms:.2f},{sd:.1f}\n')
with open(os.path.join(D, 'balance.txt'), 'w', encoding='utf-8') as fh:
    fh.write(f'tg balance {s_tg*100:.1f} pct fast {tg_f:.2f} vs {tg_s:.2f} ms\n')
    fh.write(f'pp balance {s_pp*100:.1f} pct fast {pp_f:.2f} vs {pp_s:.2f} ms\n')
print('saved C:\\kruko\\autosplit-sweep.png + results.csv + balance.txt')
print(f'tg: fast {tg_f:.2f} slow {tg_s:.2f}  s* {s_tg*100:.1f}%')
print(f'pp: fast {pp_f:.2f} slow {pp_s:.2f}  s* {s_pp*100:.1f}%')
