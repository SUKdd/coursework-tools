# -*- coding: utf-8 -*-
"""Render encrypted-font glyphs next to their source chars for visual check."""
import sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

EXAM = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\exam_font.ttf"
GRID = 96

def flatten_glyph(glyf, name, seg=16):
    g = glyf[name]
    if g is None:
        return None
    rp = RecordingPen()
    g.draw(rp, glyf)
    contours = []
    cur = None
    for op, args in rp.value:
        if op == 'moveTo':
            if cur and len(cur) > 2:
                contours.append(cur)
            cur = [tuple(args[0])]
        elif op == 'lineTo':
            cur.append(tuple(args[0]))
        elif op == 'qCurveTo':
            p0 = cur[-1]
            ctrls = [tuple(a) for a in args[:-1]]
            end = tuple(args[-1])
            seq = [p0]
            for i in range(len(ctrls)):
                seq.append(ctrls[i])
                if i + 1 < len(ctrls):
                    c1, c2 = ctrls[i], ctrls[i+1]
                    seq.append(((c1[0]+c2[0])/2.0, (c1[1]+c2[1])/2.0))
            seq.append(end)
            i = 0
            while i + 2 < len(seq):
                a = seq[i]; c = seq[i+1]; b = seq[i+2]
                for s in range(1, seg+1):
                    t = s / float(seg)
                    mt = 1.0 - t
                    x = mt*mt*a[0] + 2*mt*t*c[0] + t*t*b[0]
                    y = mt*mt*a[1] + 2*mt*t*c[1] + t*t*b[1]
                    cur.append((x, y))
                i += 2
        elif op == 'closePath':
            if cur and len(cur) > 2:
                contours.append(cur)
            cur = None
    if cur and len(cur) > 2:
        contours.append(cur)
    return contours or None

def rasterize(contours, grid=GRID):
    pts = [p for c in contours for p in c]
    if not pts:
        return None
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    span = max(x1-x0, y1-y0, 1e-9)
    scale = (grid - 4) / span
    def tx(p):
        return (round((p[0]-x0)*scale + 2), round((p[1]-y0)*scale + 2))
    edges = []
    for c in contours:
        cl = [tx(p) for p in c]
        n = len(cl)
        for i in range(n):
            ax, ay = cl[i]; bx, by = cl[(i+1) % n]
            if ay == by:
                continue
            if ay > by:
                ax, ay, bx, by = bx, by, ax, ay
            edges.append((ax, ay, bx, by))
    img = np.zeros((grid, grid), dtype=np.uint8)
    for y in range(grid):
        yy = y + 0.5
        xx = sorted((ax + (yy-ay)*(bx-ax)/(by-ay)) for ax, ay, bx, by in edges if ay <= yy < by)
        i = 0
        while i + 1 < len(xx):
            xa = int(math.ceil(xx[i])); xb = int(math.floor(xx[i+1]))
            if xa < xb:
                img[y, xa:xb] = 1
            i += 2
    return img

ef = TTFont(EXAM)
eglyf = ef['glyf']

gsub_map = {}
gsub = ef['GSUB'].table
for ftr in gsub.FeatureList.FeatureRecord:
    for li in ftr.Feature.LookupListIndex:
        lookup = gsub.LookupList.Lookup[li]
        for st in lookup.SubTable:
            if lookup.LookupType == 1:
                m = getattr(st, 'mapping', None)
                if m:
                    for g_in, g_out in m.items():
                        gsub_map.setdefault(g_in, []).append(g_out)
            elif lookup.LookupType == 2:
                for g_in, seq in zip(st.Coverage.glyphs, st.Sequence):
                    for g in seq.Sequence:
                        gsub_map.setdefault(g_in, []).append(g)

cmap = ef.getBestCmap()
gname_to_cp = {}
for cp, gn in cmap.items():
    gname_to_cp.setdefault(gn, cp)

page_chars = '前能解觉角语少后低且均台瘤块静氧能解确乐且乐交件优低住何借健偶克共具冲几击列创前办励势匀半华即压受变台右后否吸呼回团圆均块增好孔字定害察寸导少就尿屏岁广府弹归录往态我折抽损排推措支故施无日明服机权染止此毛民气氧氨求注清游激灭炎然爱申电画瘤白知确神票离称站策米类索级经综群股肿胸能脉航药获衡规觉角解触言认识词话语请读账轴还这进退选闭队随霍静高'
pairs = []
seen = set()
for gn_in, dsts in gsub_map.items():
    cp_in = gname_to_cp.get(gn_in)
    if cp_in is None or not (0x4E00 <= cp_in <= 0x9FFF):
        continue
    ch = chr(cp_in)
    if ch not in page_chars or gn_in in seen:
        continue
    seen.add(gn_in)
    for dst in dsts[:1]:
        pairs.append((gn_in, ch, dst))
    if len(pairs) >= 24:
        break

CELL = GRID*3 + 20
cols = 6
rows = (len(pairs) + cols - 1) // cols
canvas = Image.new('L', (cols*CELL, rows*CELL), 255)
draw = ImageDraw.Draw(canvas)
try:
    ff = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttf", 48)
except Exception:
    ff = ImageFont.load_default()

for idx, (gn_in, ch, dst) in enumerate(pairs):
    r = idx // cols; c = idx % cols
    ox = c*CELL; oy = r*CELL
    draw.text((ox+6, oy+6), ch, font=ff, fill=0)
    draw.text((ox+GRID*2+4, oy+6), dst, font=ff, fill=64)
    try:
        cont = flatten_glyph(eglyf, dst)
        img = rasterize(cont)
        if img is not None:
            im = Image.fromarray((1 - img)*255).convert('L').resize((GRID*2, GRID*2), Image.NEAREST)
            canvas.paste(im, (ox, oy+GRID), )
    except Exception:
        pass

out = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\glyph_check.png"
canvas.save(out)
print("saved:", out, canvas.size, "pairs:", len(pairs))
for gn_in, ch, dst in pairs:
    print(ch, "=>", dst)