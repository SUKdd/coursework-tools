# -*- coding: utf-8 -*-
"""Match encrypted-font glyph outlines against a reference font (msyh) to
recover the real Chinese character for every obfuscated glyph, then write a
complete mapping table to Markdown."""
import sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

EXAM = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\exam_font.ttf"
REF  = r"C:\Windows\Fonts\msyh.ttf"
GRID = 96

# ---------- 1. flatten TrueType outlines to closed polygons ----------
def flatten_glyph(glyf, name, seg=12):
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
            # build on-point sequence with implicit midpoints
            seq = [p0]
            for i in range(len(ctrls)):
                seq.append(ctrls[i])
                if i + 1 < len(ctrls):
                    c1, c2 = ctrls[i], ctrls[i+1]
                    seq.append(((c1[0]+c2[0])/2.0, (c1[1]+c2[1])/2.0))
            seq.append(end)
            # now seq alternates on,off,on,off,... but only the LAST adjacent
            # pair is guaranteed; split into quad segments (on, off, on)
            i = 0
            while i + 2 < len(seq) or (len(seq) - i) == 3:
                if i + 2 >= len(seq):
                    break
                a = seq[i]; c = seq[i+1]; b = seq[i+2]
                # subdivide quadratic a,c,b into `seg` line pieces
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

# ---------- 2. rasterize polygon contours via scanline (even-odd) ----------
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

# ---------- 3. load fonts ----------
ef = TTFont(EXAM)
rf = TTFont(REF)
ecmap = ef.getBestCmap()
rcmap = rf.getBestCmap()
eglyf = ef['glyf']; rglyf = rf['glyf']

# GSUB: source char -> target glyph names
gsub_map = {}   # src_char -> [dst glyph names]
gsub = ef['GSUB'].table
for ftr in gsub.FeatureList.FeatureRecord:
    feat = ftr.Feature
    for li in feat.LookupListIndex:
        lookup = gsub.LookupList.Lookup[li]
        for st in lookup.SubTable:
            if lookup.LookupType == 1:
                mapping = getattr(st, 'mapping', None)
                if mapping:
                    for g_in, g_out in mapping.items():
                        gsub_map.setdefault(g_in, []).append(g_out)
                elif hasattr(st, 'deltaGlyphID'):
                    go = ef.getGlyphOrder()
                    for g in st.Coverage.glyphs:
                        gi = ef.getGlyphID(g)
                        gsub_map.setdefault(g, []).append(go[gi + st.deltaGlyphID])
            elif lookup.LookupType == 2:
                for g_in, seq in zip(st.Coverage.glyphs, st.Sequence):
                    for g in seq.Sequence:
                        gsub_map.setdefault(g_in, []).append(g)

target_glyphs = sorted({g for gs in gsub_map.values() for g in gs})
print("target glyphs:", len(target_glyphs))

# candidate chars: all chars in exam cmap (the designed character set)
cand_cps = sorted(ecmap.keys())

# ---------- 4. rasterize candidates with reference font ----------
cache = {}
def cand_raster(cp):
    if cp in cache:
        return cache[cp]
    res = None
    gname = rcmap.get(cp)
    if gname:
        try:
            cont = flatten_glyph(rglyf, gname)
            if cont:
                res = rasterize(cont)
        except Exception:
            res = None
    cache[cp] = res
    return res

# ---------- 5. rasterize encrypted target glyphs ----------
E_mats, E_names = [], []
for g in target_glyphs:
    try:
        cont = flatten_glyph(eglyf, g)
        if cont:
            img = rasterize(cont)
            if img is not None and img.sum() > 0:
                E_mats.append(img.ravel())
                E_names.append(g)
    except Exception:
        pass
print("rasterized encrypted glyphs:", len(E_mats))

C_mats, C_cps = [], []
miss = 0
for cp in cand_cps:
    img = cand_raster(cp)
    if img is not None and img.sum() > 0:
        C_mats.append(img.ravel())
        C_cps.append(cp)
    else:
        miss += 1
print("rasterized candidates:", len(C_cps), "miss:", miss)

E = np.stack(E_mats).astype(np.int64)
C = np.stack(C_mats).astype(np.int64)
dots = E @ C.T
Esum = E.sum(axis=1)[:, None]
Csum = C.sum(axis=1)[None, :]
union = Esum + Csum - dots
iou = dots / np.maximum(union, 1)
best_idx = iou.argmax(axis=1)
best_iou = iou[np.arange(len(E)), best_idx]

glyph_to_char = {}
for gi, g in enumerate(E_names):
    cp = C_cps[best_idx[gi]]
    glyph_to_char[g] = (chr(cp), cp, float(best_iou[gi]))

# ---------- 6. build final table: src char -> real char ----------
out = []
out.append("# 学堂在线加密字体完整解码码表 (exam_font.ttf)")
out.append("")
out.append("## 加密原理")
out.append("")
out.append("1. `exam_data_decrypt_font.ttf` 的 cmap 是**恒等映射**(U+XXXX → uniXXXX 同名 glyph),页面文本本身是正常中文编码。")
out.append("2. 混淆藏在 **GSUB 的 locl 特性**:浏览器渲染时把每个源字符字形替换为另一个混淆 glyph(如 `万` → `glyph00403`),所以看到的是乱码字。")
out.append("3. 本表把每个混淆 glyph 的**矢量轮廓**与微软雅黑所有字形逐像素比对(IoU),找回其真实形状对应的汉字。")
out.append("")
out.append("**用法**:页面某个字 X 渲染成乱码 → 查下表 `源字符=X` 的 `真实字` 列,即题目真实文字。")
out.append("")

# directly decodable table: source char seen on page -> real char
out.append("## 解码表(页面字符 → 真实汉字)")
out.append("")
out.append("| 页面字符 | 码点 | 混淆字形 | 真实汉字 | 匹配度 IoU |")
out.append("|---|---|---|---|---|")
for src_gname in sorted(gsub_map.keys(), key=lambda g: ord(chr(ecmap[g])) if g in ecmap else 0):
    dsts = gsub_map[src_gname]
    for dst in dsts:
        info = glyph_to_char.get(dst)
        if not info:
            continue
        real, cp, score = info
        src_cp2 = ecmap.get(src_gname)
        if src_cp2 is None:
            src_ch = src_gname
            src_cp = "-"
        else:
            src_ch = chr(src_cp2)
            src_cp = f"U+{src_cp2:04X}"
        out.append(f"| {src_ch} | {src_cp} | {dst} | {real} | {score:.3f} |")

# duplicates: multiple source chars same glyph unlikely; keep as is

md = "\n".join(out)
dest = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\解码码表.md"
with open(dest, "w", encoding="utf-8") as fh:
    fh.write(md)
print("rows:", len(out) - 7)
print("written:", dest)

# print a preview
for line in out[5:25]:
    print(line)