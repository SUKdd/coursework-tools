# -*- coding: utf-8 -*-
"""Render all 367 obfuscated glyphs to one numbered atlas PNG + write decode md."""
import sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

EXAM = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\exam_font.ttf"
GRID = 72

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
cmap = ef.getBestCmap()
gname_to_cp = {}
uni_to_cp = {}
for cp, gn in cmap.items():
    gname_to_cp.setdefault(gn, cp)
    if gn.startswith('uni'):
        uni_to_cp[gn] = cp

# GSUB map: src glyph -> [dst glyphs]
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
                elif hasattr(st, 'deltaGlyphID'):
                    go = ef.getGlyphOrder()
                    for g in st.Coverage.glyphs:
                        gi = ef.getGlyphID(g)
                        gsub_map.setdefault(g, []).append(go[gi + st.deltaGlyphID])

# unique dst glyphs in first-seen order
dst_order = []
for gs in gsub_map.values():
    for g in gs:
        if g not in dst_order:
            dst_order.append(g)
order_index = {g: i for i, g in enumerate(dst_order)}

# ---- render atlas: numbered cells ----
cell = GRID + 44
cols = 16
rows = math.ceil(len(dst_order) / cols)
canvas = Image.new('L', (cols*cell, rows*cell), 255)
draw = ImageDraw.Draw(canvas)
try:
    ff = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22)
except Exception:
    ff = ImageFont.load_default()
for i, g in enumerate(dst_order):
    r = i // cols; c = i % cols
    ox = c*cell; oy = r*cell
    draw.text((ox+2, oy+2), str(i), fill=100, font=ff)
    try:
        cont = flatten_glyph(eglyf, g)
        img = rasterize(cont)
        if img is not None:
            im = Image.fromarray((1-img)*255).convert('L').resize((GRID, GRID), Image.NEAREST)
            canvas.paste(im, (ox+20, oy+22))
    except Exception:
        pass
atlas = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\混淆字形图集.png"
canvas.save(atlas)
print("atlas:", atlas, canvas.size, "glyphs:", len(dst_order))

# ---- write md ----
out = []
out.append("# 学堂在线加密字体解码数据包")
out.append("")
out.append("把 `混淆字形图集.png` 和本 md 一起交给视觉/多模态 AI,让它按图中编号识别每个混淆字形是哪个汉字。")
out.append("")
out.append("## 文件")
out.append("")
out.append(f"- 字体: `exam_font_78fcc97dd91d4e0ab3e6084d162ee0f0.ttf`(本地副本 `exam_font.ttf`)")
out.append(f"- 图集: `混淆字形图集.png` — 图内编号 0..{len(dst_order)-1} 对应下方表的 idx,每格为 `编号` + 渲染字形(白底黑字)")
out.append("- 加密原理:GSUB `locl` 特性把页面源码字符替换为另一个混淆字形,浏览器显示替换后的字形,故页面文本呈乱码。cmap 本身恒等。")
out.append("")
out.append("## 使用方法")
out.append("")
out.append("1. 从页面抓取乱码文本(源码字符序列)。")
out.append("2. 查下方表:每个源码字符 → 目标混淆字形编号 idx。")
out.append("3. 在 `混淆字形图集.png` 找到 idx 对应的字形,用视觉识别确定它是哪个汉字。")
out.append("4. 该汉字即页面上这一位置的**真实文字**。")
out.append("")
out.append("## 替换规则表(源码字符 → 混淆字形)")
out.append("")
out.append("| idx | 混淆字形 | 源码字符 | 源码码点 |")
out.append("|---|---|---|---|")
rows_md = []
seen_rows = set()
for gn_in, dsts in gsub_map.items():
    cp_in = gname_to_cp.get(gn_in)
    if cp_in is None:
        ch = gn_in
        cp_s = ""
    else:
        ch = chr(cp_in)
        cp_s = f"U+{cp_in:04X}"
    for dst in dsts:
        i = order_index.get(dst, -1)
        key = (i, ch)
        if key in seen_rows:
            continue
        seen_rows.add(key)
        rows_md.append((i, ch, cp_s, dst))
rows_md.sort(key=lambda x: x[0])
for i, ch, cp_s, dst in rows_md:
    out.append(f"| {i} | {dst} | {ch} | {cp_s} |")

out.append("")
out.append("## 附:页面抓取到的乱码字符集合(151字,供交叉验证)")
out.append("")
chars = '且乐交件优低住何借健偶克共具冲几击列创前办励势匀半华即压受变台右后否吸呼回团圆均块增好孔字定害察寸导少就尿屏岁广府弹归录往态我折抽损排推措支故施无日明服机权染止此毛民气氧氨求注清游激灭炎然爱申电画瘤白知确神票离称站策米类索级经综群股肿胸能脉航药获衡规觉角解触言认识词话语请读账轴还这进退选闭队随霍静高'
for i in range(0, len(chars), 40):
    out.append(chars[i:i+40])
    out.append("")

out.append("> 提示:同一源码字符若映射到多个 idx(少见),按题干上下文选择视觉上通顺的那个。")
dest = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\解码数据包.md"
with open(dest, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("md:", dest, "rows:", len(rows_md))