# -*- coding: utf-8 -*-
"""
批处理渲染：读 5 份 JSON 底稿 -> 渲染指定页范围 -> 打印逐块溢出检查。

    python render_pages.py --pages 1-6 --dpi 150 --preview
    python render_pages.py --pages 13 --dpi 300 --pdf out.pdf

只画答案，不改原件；预览 PNG 写到 preview/。最终合并 PDF 需显式 --pdf。
"""

import argparse
import json
import os
import random
import sys
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from PIL import Image

from handwrite_engine import HandwritingEngine, FontEntry, Style, load_page, save_pdf

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_DIR = os.path.join(HERE, "json")
PREVIEW_DIR = os.path.join(HERE, "preview")
SRC_PDF = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\20026学习‘\复变函数与积分变换作业 (1).pdf"

PART_FILES = {
    1: "part1_p01-06.json",
    2: "part2_p07-12.json",
    3: "part3_p13-18.json",
    4: "part4_p19-24.json",
    5: "part5_p25-30.json",
}

_snapped = []

SEED = 20261108

# 与第 13 页样张完全一致的一套笔迹参数
STYLE = Style(
    ink=(0x14, 0x20, 0x4A),
    alpha=(0.92, 1.00),
    sx=(0.92, 1.08),
    sy=(0.94, 1.06),
    shear_deg=4.0,
    rot_deg=3.5,
    base_jitter_pt=0.5,
    drift_amp=(0.030, 0.070),
    drift_period=(8, 14),
    weight_pt=(0.00, 0.35),
    tracking_pt=(0.10, 0.65),
)
CJK_POOL = [
    FontEntry("FZSTK", 0.76),
    FontEntry("STXINGKA", 0.13, wbias_pt=0.18),
    FontEntry("DFXingKai", 0.11, wbias_pt=0.12),
]
LATIN_POOL = [
    FontEntry("DFXingKai", 0.42, wbias_pt=0.12),
    FontEntry("InkFree", 0.26, wbias_pt=0.10),
    FontEntry("SegoePrint", 0.20, wbias_pt=0.20),
    FontEntry("STXINGKA", 0.07, wbias_pt=0.18),
    FontEntry("Bradley", 0.05),
]
DIGIT_POOL = [
    FontEntry("DFXingKai", 0.45, wbias_pt=0.12),
    FontEntry("SegoePrint", 0.30, wbias_pt=0.18),
    FontEntry("InkFree", 0.25, wbias_pt=0.10),
]
SYMBOL_POOL = [
    FontEntry("FZSTK", 0.60),
    FontEntry("STXINGKA", 0.20, wbias_pt=0.18),
    FontEntry("DFXingKai", 0.20, wbias_pt=0.12),
]

# 各段版面契约（来自各 JSON meta / layout）
LAYOUT = {
    1: dict(seam=420.5, right_max=791.0, max_y=520.0),
    2: dict(seam=420.5, right_max=791.0, max_y=520.0),
    3: dict(seam=420.5, right_max=791.0, max_y=520.0),
    4: dict(seam=420.5, right_max=791.0, max_y=520.0),
    5: dict(seam=420.5, right_max=821.0, max_y=498.0),
}
COL_LEFT = 71.5
COL_RIGHT = 425.5

INLINE_KINDS = {"blank", "paren", "fill_blank", "choice_letter"}


@dataclass
class Block:
    part: int
    page: int
    tag: str
    kind: str
    text: str
    x: float
    base: float
    align: str
    size: float
    lh: float
    max_w: float
    h_budget: float
    col_l: float
    col_r: float
    box_rx: float
    inline: bool
    x_right: float = None


def _block_common(part, page, tag, kind, text, x, base, align, size, lh,
                  max_w, h_budget, box_rx, x_right=None, inline=False):
    lay = LAYOUT[part]
    left_col = x < 421.0
    col_l = COL_LEFT if left_col else COL_RIGHT
    col_r = lay["seam"] if left_col else lay["right_max"]
    return Block(part, page, str(tag), kind, text, float(x), float(base), align,
                 float(size), float(lh), float(max_w), float(h_budget),
                 col_l, float(col_r), float(box_rx), inline, x_right)


def _norm_pages_schema(part, data):
    """part1 / part2 / part5：{"meta":…, "pages":[{"page","items"}]}"""
    out = []
    for pg in data["pages"]:
        for it in pg["items"]:
            kind = it["kind"]
            text_lines = it["text_lines"]
            text = "\n".join(text_lines)
            av = it["avail"]
            size = it["size_pt"]
            if "anchor" in it:
                a = it["anchor"]
                mode = a.get("mode", "left")
                align = "center" if mode == "center" else "left"
                x, base = a["x"], a["baseline_y"]
                max_w = min(av["w"], av["x"] + av["w"] - x)
                inline = kind in INLINE_KINDS
                h_budget = av["y"] + av["h"] - base
            elif "y_baseline" in av:
                # part5 行内填空：基线就是印刷横线所在高度
                align = "center" if kind == "choice_letter" else "left"
                x = av["x"] + av["w"] / 2.0 if kind == "choice_letter" else it["suggest"]["x"]
                base = av["y_baseline"]
                max_w = min(av["w"], av["x"] + av["w"] - x) if align == "left" else av["w"]
                inline = True
                h_budget = 0.0
            else:
                # part5 解答块：无 anchor，按 1.08×字号从 avail 顶下推首行基线
                align = "left"
                x = it.get("suggest", {}).get("x", av["x"])
                base = av["y"] + size * 1.08
                max_w = min(av["w"], av["x"] + av["w"] - x)
                inline = False
                h_budget = av["y"] + av["h"] - base
            if align == "center":
                max_w = min(av["w"], 2.0 * min(x - av["x"], av["x"] + av["w"] - x))
            out.append(_block_common(part, pg["page"], it["no"], kind, text, x, base,
                                     align, size, it.get("line_pitch", size / 0.62),
                                     max_w, h_budget, av["x"] + av["w"], inline=inline))
    return out


def _norm_flat_schema(part, data):
    """part3 / part4：{"items":[{"page","q","answer","box","anchor",…}]}"""
    out = []
    for it in data["items"]:
        size = it["font_size"]
        lh = it["line_height"]
        x, base = it["anchor"]
        align = it.get("align", "left")
        x_right = (it.get("x_end") if it.get("x_end") is not None else x) if align == "right" else None
        max_w = it["max_width"]
        h_budget = it["box"][3] - base
        # 行内单行（填空/选择，box 很薄）不做纵向留白校验
        inline = it.get("est_lines", 1) <= 1 and it["max_height"] <= 20.0
        out.append(_block_common(part, it["page"], it["q"], it["kind"], it["answer"],
                                 x, base, align, size, lh, max_w, h_budget,
                                 it["box"][2], x_right=x_right, inline=inline))
    return out


def load_blocks(pages):
    """返回 {页码: [Block,…]}，只保留 pages 里请求的页。"""
    want = set(pages)
    blocks = defaultdict(list)
    layout_map = {}
    for part, fname in PART_FILES.items():
        with open(os.path.join(JSON_DIR, fname), "r", encoding="utf-8") as f:
            data = json.load(f)
        if "pages" in data:
            items = _norm_pages_schema(part, data)
        else:
            items = _norm_flat_schema(part, data)
        for b in items:
            if b.page in want:
                blocks[b.page].append(b)
        layout_map[part] = data
    for pno in blocks:
        _snapped.extend(_snap_inline(blocks[pno]))
    return blocks, layout_map


def _page_data(pno):
    """返回 (印刷文字 bbox, 印刷填空下划线 rect)，按页缓存。"""
    if pno in _PDATA:
        return _PDATA[pno]
    import fitz
    doc = fitz.open(SRC_PDF)
    page = doc[pno]
    words = [(w[0], w[1], w[2], w[3], w[4]) for w in page.get_text("words")]
    uls = []
    for d in page.get_drawings():
        r = d["rect"]
        if d.get("fill") is not None and r.height <= 2.5 and r.width >= 25 \
                and 80 < r.y0 < 525:
            uls.append(fitz.Rect(r))
    doc.close()
    _PDATA[pno] = (words, uls)
    return _PDATA[pno]


_PDATA = {}


def _snap_inline(blocks):
    """把填空块吸附到印刷下划线上（底稿里 p2 的四个 anchor 是从 p5 复制来的）。"""
    snapped = []
    for b in blocks:
        if not (b.inline and b.kind in ("blank", "fill_blank")):
            continue
        _, uls = _page_data(b.page - 1)
        cand = [q for q in uls if abs(q.y0 - b.base) <= 8.0]
        if not cand:
            continue
        q = min(cand, key=lambda q: abs((q.x0 + q.x1) / 2.0 - b.x))
        cx = (q.x0 + q.x1) / 2.0
        if abs(cx - b.x) > 2.0 or abs(q.y0 - b.base) > 2.0:
            snapped.append((b.page, b.tag, round(b.x, 1), round(cx, 1),
                            round(b.base, 1), round(q.y0, 1)))
        b.x = cx
        b.base = q.y0 - 0.8
        b.max_w = (q.x1 - q.x0) + 4.0
        b.box_rx = q.x1 + 2.0
        left = b.x < 421.0
        b.col_l = COL_LEFT if left else COL_RIGHT
        b.col_r = LAYOUT[b.part]["seam"] if left else LAYOUT[b.part]["right_max"]
    return snapped


def _overlaps(x0, y0, x1, y1, words):
    hits = []
    for wx0, wy0, wx1, wy1, txt in words:
        ox = min(x1, wx1) - max(x0, wx0)
        oy = min(y1, wy1) - max(y0, wy0)
        if ox > 0 and oy > 0 and ox * oy > 4.0:
            hits.append((round(ox * oy, 1), txt))
    hits.sort(reverse=True)
    return hits[:3]


def _build_lines(eng, blk, size, rng, wrap):
    if blk.inline:
        return [eng._atoms(blk.text.replace("\n", ""), size, rng)]
    if wrap:
        return eng.wrap_atoms(blk.text, size, blk.max_w, rng)
    return [eng._atoms(seg, size, rng) for seg in blk.text.split("\n")]


def _geom(eng, blk, lines, size, lh):
    widths = [eng.line_width(a) for a in lines]
    wmax = max(widths) if widths else 0.0
    used = (len(lines) - 1) * lh + size * 0.35
    hard_w = (blk.box_rx - blk.x) if blk.align == "left" else blk.max_w
    over_w = wmax > hard_w + 0.4
    over_h = (not blk.inline) and used > blk.h_budget
    over_y = blk.base + (len(lines) - 1) * lh + size * 0.30 > LAYOUT[blk.part]["max_y"]
    return widths, wmax, used, over_w, over_h, over_y


def fit_block(eng, blk, rng):
    """先守底稿的人工断行：放不下就缩字号；缩到下限仍放不下才自动折行。"""
    size, lh = blk.size, blk.lh
    wrap = False
    while True:
        lines = _build_lines(eng, blk, size, rng, wrap)
        widths, wmax, used, over_w, over_h, over_y = _geom(eng, blk, lines, size, lh)
        if (not over_w and not over_h and not over_y) or size <= 6.5:
            break
        size -= 0.25
        lh = max(8.0, lh - 0.25)

    if over_w and not blk.inline:
        wrap = True
        while True:
            lines = _build_lines(eng, blk, size, rng, True)
            widths, wmax, used, over_w, over_h, over_y = _geom(eng, blk, lines, size, lh)
            if (not over_w and not over_h and not over_y) or size <= 6.0:
                break
            size -= 0.25
            lh = max(8.0, lh - 0.25)
    return lines, size, lh


def render_page(page, blocks, dpi):
    part = blocks[0].part
    img = load_page(SRC_PDF, page - 1, dpi)
    canvas = np.array(img, dtype=np.uint8).copy()
    eng = HandwritingEngine(cjk_pool=CJK_POOL, latin_pool=LATIN_POOL,
                            symbol_pool=SYMBOL_POOL, digit_pool=DIGIT_POOL,
                            style=STYLE, dpi=dpi, origin_pt=(0.0, 0.0),
                            seed=SEED + page)
    rng = random.Random(SEED + page)
    words = _page_data(page - 1)[0]
    reports = []

    for blk in blocks:
        missing_before = set(eng.missing)
        lines, size, lh = fit_block(eng, blk, rng)
        widths = [eng.line_width(a) for a in lines]
        wmax = max(widths) if widths else 0.0
        used = (len(lines) - 1) * lh + size * 0.35

        x_draw = blk.x_right if blk.align == "right" else blk.x
        hits = []
        for i, atoms in enumerate(lines):
            eng.draw_line(canvas, atoms, x_draw, blk.base + i * lh, size, rng,
                          align=blk.align)
            lw = eng.line_width(atoms)
            if blk.align == "center":
                lx0, lx1 = blk.x - lw / 2.0, blk.x + lw / 2.0
            elif blk.align == "right":
                lx0, lx1 = x_draw - lw, x_draw
            else:
                lx0, lx1 = blk.x, blk.x + lw
            ly = blk.base + i * lh
            hits += _overlaps(lx0, ly - 0.92 * size, lx1, ly + 0.28 * size, words)
        hits.sort(reverse=True)

        if blk.align == "center":
            x0, x1 = blk.x - wmax / 2.0, blk.x + wmax / 2.0
        elif blk.align == "right":
            x0, x1 = x_draw - wmax, x_draw
        else:
            x0, x1 = blk.x, blk.x + wmax
        y1 = blk.base + (len(lines) - 1) * lh + 0.28 * size

        flags = []
        if size < blk.size - 0.05:
            flags.append("S%.1f" % size)
        hard_w = (blk.box_rx - blk.x) if blk.align == "left" else blk.max_w
        if wmax > hard_w + 0.4:
            flags.append("W%.1f>%.1f" % (wmax, hard_w))
        if (not blk.inline) and used > blk.h_budget:
            flags.append("H%.1f>%.1f" % (used, blk.h_budget))
        if x0 < blk.col_l - 1.0 or x1 > blk.col_r + 0.5:
            flags.append("C[%.1f,%.1f]v[%.1f,%.1f]" % (x0, x1, blk.col_l, blk.col_r))
        if y1 > LAYOUT[blk.part]["max_y"]:
            flags.append("Y%.1f" % y1)
        if hits:
            flags.append("T" + "/".join(t for _, t in hits[:2]))
        new_missing = eng.missing - missing_before
        if new_missing:
            flags.append("M" + "".join(sorted(new_missing)))

        reports.append(dict(page=page, tag=blk.tag, kind=blk.kind,
                            lines=len(lines), size=size, w=wmax, max_w=blk.max_w,
                            h=used, hb=blk.h_budget, flags=flags))
    return Image.fromarray(canvas), reports


def _parse_pages(spec):
    out = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "-" in chunk:
            a, b = chunk.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(chunk))
    return sorted(set(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", default="1-6", help="如 1-6、13、1,13,25")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--preview", action="store_true", help="输出 preview/_preview_pXX.png")
    ap.add_argument("--pdf", default=None, help="输出单份 PDF（未确认样张前不要用）")
    args = ap.parse_args()

    pages = _parse_pages(args.pages)
    blocks, _ = load_blocks(pages)
    snapped = _snapped
    if snapped:
        print("[snap] 填空块已按印刷下划线归位:")
        for s in snapped:
            print("   p%d %s  x %.1f→%.1f  base %.1f→%.1f"
                  % (s[0], s[1], s[2], s[3], s[4], s[5]))

    missing_pages = [p for p in pages if p not in blocks]
    if missing_pages:
        print("[warn] 无答案块的页:", missing_pages)
    if args.preview or args.pdf:
        os.makedirs(PREVIEW_DIR, exist_ok=True)

    rendered = {}
    total_flags = 0
    for pno in pages:
        if pno not in blocks:
            continue
        img, reps = render_page(pno, blocks[pno], args.dpi)
        rendered[pno] = img
        bad = sum(1 for r in reps if r["flags"])
        total_flags += bad
        print("\n=== p%d  (%d 块, 异常 %d) ===" % (pno, len(reps), bad))
        for r in reps:
            print("  %-6s %-14s %2d行 size%5.2f  宽%6.1f/%-6.1f 高%5.1f/%-5.1f  %s"
                  % (r["tag"][:6], r["kind"], r["lines"], r["size"],
                     r["w"], r["max_w"], r["h"], r["hb"],
                     " ".join(r["flags"]) if r["flags"] else "ok"))
        if args.preview:
            fp = os.path.join(PREVIEW_DIR, "_preview_p%02d.png" % pno)
            img.save(fp, dpi=(args.dpi, args.dpi))
            print("  ->", fp)

    print("\n合计异常块:", total_flags)

    if args.pdf:
        first = min(rendered)
        rest = [rendered[p] for p in sorted(rendered) if p != first]
        save_pdf(rendered[first], args.pdf, args.dpi, append_images=rest)
        print("PDF:", args.pdf)


if __name__ == "__main__":
    main()
