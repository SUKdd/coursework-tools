# -*- coding: utf-8 -*-
"""
第 13 页真手写样张（4.1 判敛 4 题 + 4.2 收敛半径 3 题）。

落点 / 答案 / 字号全部读 json/part3_p13-18.json 里 page=13 的条目，
不再自己量版面。渲染参数集中在 STYLE / 各字体池，后续 14–18 页复用。

    python make_p13_sample.py
"""

import argparse
import json
import os
import random
import sys
from dataclasses import replace

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from handwrite_engine import HandwritingEngine, FontEntry, Style, load_page, save_pdf

HERE = os.path.dirname(os.path.abspath(__file__))

JSON_PATH = os.path.join(HERE, "json", "part3_p13-18.json")
SRC_PDF = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\20026学习‘\复变函数与积分变换作业 (1).pdf"
PAGE_NO = 12                 # 0-based => 第 13 页
PAGE_INDEX = 13
BASE_DPI = 300
ZOOM_DPI = 600               # 200% 放大裁图
SEED = 20261108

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

# 中文主字形方正舒体，行楷 / DFXingKai 低频混入，制造"同一个字每次形状不同"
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
# 数字单独成池：1 / 8 之类容易混淆的字形不放进来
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

# 底稿第 1 题理由与题面不符（(1+i/n)^n → e^i 而非 1），这里按正确推导改写；
# 想完全照抄底稿，把对应 key 删掉即可。
ANSWER_OVERRIDE = {
    "p13_a": (
        "1．u_n = (1+i/n)^{n}/n → e^{i}/n，\n"
        "　　而 Σ1/n 发散，故原级数发散\n"
        "2．部分和 A_n = Σ i^{k} 有界，1/n 单调趋于 0，\n"
        "　　由 Dirichlet 判别法知级数收敛；但\n"
        "　　Σ|i^{n}/n| = Σ1/n 发散，故条件收敛"
    ),
}

CROPS = [
    ("zoom_200pct_01_left.png", (66.0, 210.0, 414.0, 312.0)),
    ("zoom_200pct_02_right.png", (428.0, 190.0, 700.0, 258.0)),
]


def load_items():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [it for it in data["items"] if it.get("page") == PAGE_INDEX]


def _block_key(it):
    """JSON 无显式 id，用 (题号, 栏) 组合出 p13_a..p13_d，便于 override。"""
    x = it["anchor"][0]
    col = "a" if x < 420 else "c"
    q = it["q"]
    if x < 420:
        return "p13_a" if "1" in q and "、2" in q else "p13_b"
    return "p13_c" if "、" in q else "p13_d"


def render(dpi, clip=None, items=None, ink_norm=True):
    img = load_page(SRC_PDF, PAGE_NO, dpi, clip=clip)
    canvas = np.array(img, dtype=np.uint8).copy()
    origin = (clip[0], clip[1]) if clip else (0.0, 0.0)

    eng = HandwritingEngine(
        cjk_pool=CJK_POOL, latin_pool=LATIN_POOL, symbol_pool=SYMBOL_POOL,
        digit_pool=DIGIT_POOL, style=replace(STYLE, ink_norm=ink_norm),
        dpi=dpi, origin_pt=origin, seed=SEED,
    )
    rng = random.Random(SEED)

    for it in items:
        key = _block_key(it)
        text = ANSWER_OVERRIDE.get(key, it["answer"])
        x, y = it["anchor"]
        size = it["font_size"]
        lh = it["line_height"]
        maxw = it["max_width"]
        box = it["box"]

        while True:
            lines = eng.wrap_atoms(text, size, maxw, rng)
            total_h = (len(lines) - 1) * lh + size * 0.35
            if total_h <= box[3] - y or size <= 8.0:
                break
            size -= 0.3
            lh -= 0.3

        for i, atoms in enumerate(lines):
            w = eng.line_width(atoms)
            if w > maxw + 0.5:
                print(f"[warn] {key} 第{i+1}行 {w:.1f}pt > max_width {maxw}", file=sys.stderr)
            eng.draw_line(canvas, atoms, x, y + i * lh, size, rng)

    return Image.fromarray(canvas)


def _probe_chars(items):
    txt = "".join(ANSWER_OVERRIDE.get(_block_key(it), it["answer"]) for it in items)
    return sorted({c for c in txt if c not in "^{}_ " and not c.isspace()})


def _ink_report(items):
    """打印各字体在本页实际用字上的覆盖率，以及归一化后的 alpha 系数。"""
    chars = _probe_chars(items)
    eng = HandwritingEngine(cjk_pool=CJK_POOL, latin_pool=LATIN_POOL,
                            symbol_pool=SYMBOL_POOL, digit_pool=DIGIT_POOL,
                            style=STYLE, dpi=BASE_DPI, seed=SEED)
    seen, keys = set(), []
    for pool in ("cjk", "latin", "digit", "symbol"):
        for e in eng.pools[pool]:
            if e.key not in seen:
                seen.add(e.key)
                keys.append(e)
    print("[墨量] 字体          本页用字覆盖率   归一化 alpha 系数")
    for e in keys:
        vals = []
        for ch in chars:
            if ord(ch) in eng._cmap(e.path):
                m, _p, _a = eng._base_glyph(e.path, ch, 96.0)
                if m is not None:
                    vals.append(eng._cov(m, 96.0))
        if not vals:
            continue
        vals.sort()
        c = vals[len(vals) // 2]
        refs = sorted(r for r in (eng._ref_cov(ch) for ch in chars
                                  if ord(ch) in eng._cmap(e.path)) if r)
        ref = refs[len(refs) // 2] if refs else c
        k = max(STYLE.ink_norm_lo, min(1.0, (ref / c) ** STYLE.ink_norm_exp))
        print("        %-11s %.4f          ×%.2f" % (e.key, c, k))


def compare(items):
    """同一套参数、同一 seed，只切换墨量归一化，出前后对比图。"""
    _ink_report(items)
    rows = []
    for ti, (_name, clip) in enumerate(CROPS):
        col = "左栏" if ti == 0 else "右栏"
        for title, norm in (("前｜未做墨量归一化", False),
                            ("后｜按字形实测墨量归一化", True)):
            rows.append(("%s  %s" % (title, col),
                         render(ZOOM_DPI, clip, items, ink_norm=norm)))

    lab, pad = 54, 26
    font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 40)
    W = max(im.width for _, im in rows) + 2 * pad
    H = sum(lab + im.height for _, im in rows) + 2 * pad
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    y = pad
    for title, im in rows:
        d.text((pad, y + 8), title, font=font, fill=(70, 70, 78))
        y += lab
        canvas.paste(im, ((W - im.width) // 2, y))
        y += im.height

    fp = os.path.join(HERE, "p13_墨量归一化对比.png")
    canvas.save(fp, dpi=(ZOOM_DPI, ZOOM_DPI))
    print("\n对比图:", fp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true",
                    help="只出 p13 墨量归一化前后对比图，不覆盖样张 PDF/裁图")
    args = ap.parse_args()

    p13 = load_items()
    for it in p13:
        print(f"block {_block_key(it)}: q={it['q']} anchor={it['anchor']} "
              f"size={it['font_size']} lines={it['est_lines']}")

    if args.compare:
        compare(p13)
        return

    pdf_path = os.path.join(HERE, "复变作业_p13_手写样张.pdf")
    save_pdf(render(BASE_DPI, None, p13), pdf_path, BASE_DPI)
    print("PDF :", pdf_path)

    for name, clip in CROPS:
        fp = os.path.join(HERE, name)
        render(ZOOM_DPI, clip, p13).save(fp, dpi=(ZOOM_DPI, ZOOM_DPI))
        print("CROP:", fp)


if __name__ == "__main__":
    main()
