# -*- coding: utf-8 -*-
"""
真手写渲染引擎 —— 逐字取字形、逐字做形变、同字多字形混排。

核心区别于"整段文本 + 旋转抖动"：
  1. 每个字符单独光栅化成 alpha 位图；
  2. 对该位图施加 各向异性缩放 / 错切 / 旋转 / 笔画粗细（膨胀-腐蚀）/ 墨量梯度；
  3. 同一个字每次出现都从字体池里重新抽字形、重新抽形变参数，所以形状不同；
  4. 整行仍共享同一套"笔"参数（倾角趋势、墨色、粗细基准），保证是一支笔。

用法见同目录 make_p13_sample.py。
"""

import math
import os
import random
import re
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont


# ---------------------------------------------------------------- 字体池

FONT_PATHS = {
    "FZSTK":      r"C:\Windows\Fonts\FZSTK.TTF",                                             # 方正舒体（主字形）
    "STXINGKA":   r"C:\Windows\Fonts\STXINGKA.TTF",                                          # 华文行楷
    "DFXingKai":  os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\4d9cc52775d3e93718fbb7baa724b3e8.ttf"),  # DFXingKai 行楷
    "SegoePrint": r"C:\Windows\Fonts\segoepr.ttf",                                            # Segoe Print
    "InkFree":    r"C:\Windows\Fonts\Inkfree.ttf",                                            # Ink Free
    "Bradley":    r"C:\Windows\Fonts\BRADHITC.TTF",                                           # Bradley Hand ITC
    "Lucida":     r"C:\Windows\Fonts\LHANDW.TTF",                                             # Lucida Handwriting
}


@dataclass
class FontEntry:
    """字体池条目。wbias_pt 用来把不同字体的固有权重拉平到同一支笔。
    size_bias 微调字形视觉大小（行楷字面往往偏小）。"""
    key: str
    weight: float = 1.0
    wbias_pt: float = 0.0
    size_bias: float = 1.0

    @property
    def path(self):
        return FONT_PATHS[self.key]


@dataclass
class Style:
    """全局笔迹参数（一整页共享，保证"同一支笔"）。"""
    ink: tuple = (0x14, 0x20, 0x4A)          # 深蓝黑 #14204A
    alpha: tuple = (0.92, 1.00)               # 单字墨量透明度
    rgb_jitter: int = 4                       # 单字 RGB 抖动幅度

    sx: tuple = (0.92, 1.08)                  # 横向不等比缩放
    sy: tuple = (0.94, 1.06)                  # 纵向不等比缩放
    shear_deg: float = 4.0                    # 错切 ±4°
    rot_deg: float = 3.5                      # 旋转 ±3.5°

    base_jitter_pt: float = 0.5               # 基线抖动 ±0.5pt
    drift_amp: tuple = (0.030, 0.070)         # 手腕漂移振幅（占字号比例）
    drift_period: tuple = (8, 14)             # 漂移周期（字数）
    slope_pt_per_pt: float = 0.0012           # 整行上倾趋势

    weight_pt: tuple = (0.00, 0.35)           # 笔画膨胀/腐蚀 0–0.35pt
    tracking_pt: tuple = (0.05, 0.55)         # 字距随机增量
    ink_grad: tuple = (0.00, 0.14)            # 墨量沿笔画高度的渐变幅度
    slant_deg: tuple = (-2.5, 2.5)            # 单字倾角（行楷斜势）

    ink_norm: bool = True                     # 按字形实测墨迹覆盖率调 alpha
    ink_norm_exp: float = 0.5                 # 归一化强度（0=关，1=完全按覆盖率反比）
    ink_norm_lo: float = 0.78                 # alpha 下调下限，防止重笔被压得过淡


# ---------------------------------------------------------------- 解析

_CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")

# 手写字体没有的符号，换成等价可写字形（U+0304 另走 macron 逻辑）
_SUBST = {
    "\u2212": "-",        # 数学减号
    "\u21d2": "\u2192",   # ⇒ -> →
    "\u2010": "-",
    "\u2011": "-",
    "\u2013": "-",
}


def _is_cjk(ch):
    return bool(_CJK.match(ch))


def _char_class(ch):
    if _is_cjk(ch):
        return "cjk"
    if ch.isdigit():
        return "digit"
    if ch.isascii() and ch.isalnum():
        return "latin"
    return "symbol"


def _split_markup(text, scl, dy, small, out):
    """把 ^{...} / _{...} 拆成 (片段, 缩放, 基线偏移, 小字标记)；花括号可嵌套。"""
    buf, i, n = "", 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "^_" and i + 1 < n and text[i + 1] == "{":
            if buf:
                out.append((buf, scl, dy, small))
                buf = ""
            depth, j = 1, i + 2
            while j < n and depth:
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                j += 1
            inner = text[i + 2:j - 1]
            off = -0.30 if ch == "^" else 0.13
            _split_markup(inner, max(0.45, scl * 0.72), dy + off * scl, True, out)
            i = j
            continue
        buf += ch
        i += 1
    if buf:
        out.append((buf, scl, dy, small))


class HandwritingEngine:
    def __init__(self, cjk_pool, latin_pool, symbol_pool, style: Style,
                 dpi=300, origin_pt=(0.0, 0.0), seed=20261108, digit_pool=None):
        self.style = style
        self.dpi = dpi
        self.S = dpi / 72.0
        self.ox, self.oy = origin_pt
        self.pools = {"cjk": list(cjk_pool), "latin": list(latin_pool),
                      "symbol": list(symbol_pool),
                      "digit": list(digit_pool) if digit_pool else list(latin_pool)}
        self.rng = random.Random(seed)
        self._fonts = {}
        self._cmaps = {}
        self._glyphs = {}
        self._cov_ref = {}
        self.missing = set()      # 字体池里没有任何字形可用的字符

    # ------------------------------------------------------------ 基础资源
    def _cmap(self, path):
        if path not in self._cmaps:
            cm = set()
            try:
                f = TTFont(path)
                for t in f["cmap"].tables:
                    if t.isUnicode():
                        cm |= set(t.cmap.keys())
                f.close()
            except Exception:
                pass
            self._cmaps[path] = cm
        return self._cmaps[path]

    def _font(self, path, size_px):
        key = (path, int(round(size_px)))
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(path, int(round(size_px)))
        return self._fonts[key]

    def _pick_font(self, ch, rng):
        pool = self.pools[_char_class(ch)]
        avail = [e for e in pool if ord(ch) in self._cmap(e.path)]
        if not avail:
            # 兜底：在所有池里找有该字形的
            for p in ("cjk", "symbol", "digit", "latin"):
                avail = [e for e in self.pools[p] if ord(ch) in self._cmap(e.path)]
                if avail:
                    break
        if not avail:
            return None
        weights = [max(0.0, e.weight) for e in avail]
        if sum(weights) <= 0:
            weights = [1.0] * len(avail)
        return rng.choices(avail, weights=weights, k=1)[0]

    # ------------------------------------------------------------ 字形位图
    def _base_glyph(self, path, ch, size_px):
        """返回 (mask uint8, pivot(x,y), adv_px)。pivot 是基线左原点在 mask 内的坐标。"""
        key = (path, ch, int(round(size_px)))
        if key in self._glyphs:
            return self._glyphs[key]

        font = self._font(path, size_px)
        adv = font.getlength(ch)
        asc, desc = font.getmetrics()
        pad = int(round(size_px * 0.75))
        W = max(4, int(math.ceil(adv)) + 2 * pad)
        H = max(4, asc + desc + 2 * pad)

        tile = Image.new("L", (W, H), 0)
        ImageDraw.Draw(tile).text((pad, pad + asc), ch, font=font, fill=255, anchor="ls")
        bbox = tile.getbbox()
        if bbox is None:
            res = (None, (0, 0), adv)
            self._glyphs[key] = res
            return res
        x0, y0, x1, y1 = bbox
        x0 = max(0, x0 - 1); y0 = max(0, y0 - 1)
        x1 = min(W, x1 + 1); y1 = min(H, y1 + 1)
        mask = np.array(tile.crop((x0, y0, x1, y1)), dtype=np.uint8)
        pivot = (pad - x0, pad + asc - y0)
        res = (mask, pivot, adv)
        self._glyphs[key] = res
        return res

    # ------------------------------------------------------------ 墨量归一化
    @staticmethod
    def _cov(mask, size_px):
        """字形墨迹覆盖率：墨量像素总和 / 字号平方（随字号等比，可跨字号比较）。"""
        return float(mask.sum()) / 255.0 / max(1.0, size_px * size_px)

    def _ref_cov(self, ch):
        """同一个字在各字体里的覆盖率中位数，作为这个字的"标准墨量"。"""
        if ch not in self._cov_ref:
            probe = 96.0
            vals = []
            for pool in ("cjk", "digit", "latin", "symbol"):
                for e in self.pools[pool]:
                    if ord(ch) not in self._cmap(e.path):
                        continue
                    m, _p, _a = self._base_glyph(e.path, ch, probe)
                    if m is not None:
                        vals.append(self._cov(m, probe))
            vals.sort()
            self._cov_ref[ch] = vals[len(vals) // 2] if vals else None
        return self._cov_ref[ch]

    # ------------------------------------------------------------ 笔画粗细
    @staticmethod
    def _thicken(mask, delta_px):
        if abs(delta_px) < 0.06:
            return mask
        k = np.ones((3, 3), np.uint8)
        amt = min(1.0, abs(delta_px))
        if delta_px > 0:
            tgt = cv2.dilate(mask, k, iterations=1)
        else:
            tgt = cv2.erode(mask, k, iterations=1)
        return cv2.addWeighted(mask, 1.0 - amt, tgt, amt, 0)

    # ------------------------------------------------------------ 形变
    def _warp(self, mask, pivot, sx, sy, shear_deg, rot_deg, size_px):
        h, w = mask.shape
        m = int(round(size_px * 0.42)) + 2
        H, W = h + 2 * m, w + 2 * m
        canvas = np.zeros((H, W), np.uint8)
        canvas[m:m + h, m:m + w] = mask
        px, py = pivot[0] + m, pivot[1] + m

        sh = math.radians(shear_deg)
        th = math.radians(rot_deg)
        A = np.array([[math.cos(th), -math.sin(th)],
                      [math.sin(th),  math.cos(th)]], dtype=np.float64) @ \
            np.array([[1.0, math.tan(sh)],
                      [0.0, 1.0]], dtype=np.float64) @ \
            np.array([[sx, 0.0],
                      [0.0, sy]], dtype=np.float64)

        tx = px - (A[0, 0] * px + A[0, 1] * py)
        ty = py - (A[1, 0] * px + A[1, 1] * py)
        M = np.array([[A[0, 0], A[0, 1], tx],
                      [A[1, 0], A[1, 1], ty]], dtype=np.float32)
        out = cv2.warpAffine(canvas, M, (W, H), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return out, (px, py)

    # ------------------------------------------------------------ 上墨
    def _blit(self, canvas, mask, x_px, y_px, ink_rgb, alpha, grad=0.0):
        h, w = mask.shape
        x0, y0 = int(round(x_px)), int(round(y_px))
        x1, y1 = x0 + w, y0 + h
        cx0, cy0 = max(0, x0), max(0, y0)
        cx1 = min(canvas.shape[1], x1)
        cy1 = min(canvas.shape[0], y1)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        sub = mask[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0].astype(np.float32) / 255.0

        if grad > 0.001:
            yy = np.arange(cy1 - cy0, dtype=np.float32)
            lut = 1.0 - grad * (yy / max(1.0, h))
            sub = sub * lut[:, None]

        a = (sub * alpha)[..., None]
        region = canvas[cy0:cy1, cx0:cx1]
        canvas[cy0:cy1, cx0:cx1] = (ink_rgb * a + region.astype(np.float32) * (1.0 - a)).astype(np.uint8)

    # ------------------------------------------------------------ 排版原子
    def _atoms(self, text, size_pt, rng):
        """把文本切成原子（含 ^{} / _{} 上下标，可嵌套），每个原子定好字体、字号、步进。

        U+0304 组合长音符按底稿契约处理：不给它单独字形，而是给前一个字
        打上 macron 标记，由绘制阶段补一条手画横线，且不占字距。"""
        text = "".join(_SUBST.get(c, c) for c in text)
        raw = []
        _split_markup(text, 1.0, 0.0, False, raw)

        atoms = []
        for gi, (seg, scl, dyf, small) in enumerate(raw):
            for ch in seg:
                if ch == "\u0304":
                    for a in reversed(atoms):
                        if a["path"] is not None:
                            a["macron"] = True
                            break
                    continue
                spx = size_pt * scl * self.S
                if ch in (" ", "\u3000"):
                    atoms.append(dict(ch=" ", path=None, size=spx,
                                      adv=spx * (0.34 if ch == " " else 1.0),
                                      dy=dyf * size_pt * self.S, bbox=0, small=small,
                                      grp=gi))
                    continue
                ent = self._pick_font(ch, rng)
                if ent is None:
                    self.missing.add(ch)
                    atoms.append(dict(ch=" ", path=None, size=spx, adv=spx * 0.55,
                                      dy=dyf * size_pt * self.S, bbox=0, small=small,
                                      grp=gi))
                    continue
                fpath = ent.path
                fsize = spx * ent.size_bias
                adv = self._font(fpath, fsize).getlength(ch)
                track = rng.uniform(*self.style.tracking_pt) * (0.4 if small else 1.0)
                atoms.append(dict(ch=ch, path=fpath, size=fsize,
                                  adv=adv + track * self.S,
                                  dy=dyf * size_pt * self.S, bbox=ent.wbias_pt,
                                  fs=fsize, small=small, grp=gi))
        return atoms

    # ------------------------------------------------------------ 画一行
    def build_line(self, text, size_pt, rng):
        """预先排好一行的原子序列（用于量宽 / 折行 / 再绘制）。"""
        return self._atoms(text, size_pt, rng)

    def line_width(self, atoms):
        return sum(a["adv"] for a in atoms) / self.S

    def wrap_atoms(self, text, size_pt, max_width_pt, rng):
        """在 max_width 内折行，返回每行的原子序列（保留 \\n 人工断行）。
        不允许把 ^{...}/_{...} 组拆到两行。"""
        out = []
        for raw in text.split("\n"):
            atoms = self._atoms(raw, size_pt, rng)
            cur, curw = [], 0.0
            limit = max_width_pt * 1.04 + 2.0   # 留一点余量，避免为 1–2pt 折出孤字
            for a in atoms:
                w = a["adv"] / self.S
                if cur and curw + w > limit:
                    prev = cur[-1]
                    if not (prev["small"] and a["small"] and prev["grp"] == a["grp"]):
                        out.append(cur)
                        cur, curw = [], 0.0
                cur.append(a)
                curw += w
            out.append(cur)
        return out

    def draw_line(self, canvas, line, x_pt, baseline_pt, size_pt, rng, align="left"):
        st = self.style
        atoms = self._atoms(line, size_pt, rng) if isinstance(line, str) else line
        total = sum(a["adv"] for a in atoms)
        pen = (x_pt - self.ox) * self.S
        if align == "center":
            pen -= total / 2.0
        elif align == "right":
            pen -= total

        base = (baseline_pt - self.oy) * self.S
        slope = st.slope_pt_per_pt * self.S * rng.uniform(0.6, 1.4) * rng.choice((-1, 1)) \
            if st.slope_pt_per_pt else 0.0
        amp = rng.uniform(*st.drift_amp) * size_pt * self.S * rng.choice((1, -1))
        period = rng.uniform(*st.drift_period)
        phase = rng.uniform(0, 2 * math.pi)
        zero = pen

        gi = 0
        for a in atoms:
            if a["path"] is None:
                pen += a["adv"]
                continue

            glyph, pivot, _adv = self._base_glyph(a["path"], a["ch"], a["fs"])
            if glyph is not None:
                small = a.get("small", False)
                if small:
                    thick = (rng.uniform(0.0, st.weight_pt[1] * 0.45) + a["bbox"] * 0.5) * self.S
                    sx = rng.uniform(0.965, 1.035)
                    sy = rng.uniform(0.970, 1.030)
                    shear = rng.uniform(-2.0, 2.0)
                    rot = rng.uniform(-2.0, 2.0)
                else:
                    thick = (rng.uniform(*st.weight_pt) + a["bbox"]) * self.S
                    sx = rng.uniform(*st.sx)
                    sy = rng.uniform(*st.sy)
                    shear = rng.uniform(-st.shear_deg, st.shear_deg) + rng.uniform(*st.slant_deg) * 0.35
                    rot = rng.uniform(-st.rot_deg, st.rot_deg)
                g = self._thicken(glyph, thick)
                cov = self._cov(g, a["fs"]) if st.ink_norm else 0.0
                g, pv = self._warp(g, pivot, sx, sy, shear, rot, a["fs"])

                ink = tuple(max(0, min(255, c + rng.randint(-st.rgb_jitter, st.rgb_jitter)))
                            for c in st.ink)
                alpha = rng.uniform(*st.alpha)
                if st.ink_norm and cov > 1e-6:
                    ref = self._ref_cov(a["ch"])
                    if ref:
                        k = (ref / cov) ** st.ink_norm_exp
                        alpha *= max(st.ink_norm_lo, min(1.0, k))
                grad = rng.uniform(*st.ink_grad)

                drift = amp * math.sin(2 * math.pi * gi / period + phase)
                jit = rng.uniform(-st.base_jitter_pt, st.base_jitter_pt) * self.S
                y = base + a["dy"] + drift + jit + (pen - zero) * slope

                dx = pen - pv[0] + rng.uniform(-0.3, 0.3) * self.S
                dyv = y - pv[1] + rng.uniform(-0.2, 0.2) * self.S
                self._blit(canvas, g, dx, dyv,
                           np.array(ink, dtype=np.float32), alpha, grad)

                if a.get("macron"):
                    # 组合长音符：按实际字形墨迹宽度在字顶上方补一条手画横线
                    fs = a["fs"]
                    xs = np.nonzero(g.any(axis=0))[0]
                    if xs.size:
                        gx0, gx1 = int(xs[0]), int(xs[-1])
                        gw = max(1, gx1 - gx0 + 1)
                        bx0 = dx + gx0 + 0.06 * gw + rng.uniform(-0.03, 0.03) * fs
                        bx1 = dx + gx1 - 0.06 * gw + rng.uniform(-0.03, 0.03) * fs
                        bar_y = y - 0.72 * fs
                        th = max(1, int(round(0.06 * fs)))
                        tilt = rng.uniform(-0.02, 0.02) * fs
                        bar_ink = tuple(int(round(c * alpha + 255.0 * (1.0 - alpha)))
                                        for c in ink)
                        cv2.line(canvas, (int(bx0), int(bar_y)), (int(bx1), int(bar_y + tilt)),
                                 bar_ink, th, cv2.LINE_AA)

            pen += a["adv"]
            gi += 1
        return total / self.S


# ---------------------------------------------------------------- 页面工具

def load_page(pdf_path, pno, dpi, clip=None, origin=None):
    import fitz
    doc = fitz.open(pdf_path)
    page = doc[pno]
    mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
    if clip is None:
        clip = page.rect
    pix = page.get_pixmap(matrix=mat, clip=clip, alpha=False)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    doc.close()
    return img


def save_pdf(img, path, dpi, append_images=None):
    kw = dict(resolution=dpi, quality=95)
    if append_images:
        kw.update(save_all=True, append_images=list(append_images))
    img.save(path, "PDF", **kw)
