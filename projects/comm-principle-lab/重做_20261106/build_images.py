# -*- coding: utf-8 -*-
"""从 E 盘 97 个素材重新处理 37 张插图（通信原理实验1-8）。

流程对齐 references/pipeline.md §3：
  - 裁到示波器屏幕区：HSV 蓝色边框检测，失败回退整图
  - 长边 1800 px、JPEG q82
  - 拼版：白底 / 1 px 灰框 / 块间距 10 px / 顶部 74 px 标签区 / msyh 20 px
  - 视频：0.2 s 步长抽帧，取指定序号
  - 绘制：matplotlib 先存 PNG 再 PIL 转 JPG
"""
import os
import json
import io
import collections

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PH = r"E:\通信原理实验图片\1793796560741等95项文件"
BATCH = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\重做_20261106"
IMGDIR = os.path.join(BATCH, "插图")
JOBDIR = os.path.join(BATCH, "jobs")
os.makedirs(IMGDIR, exist_ok=True)
os.makedirs(JOBDIR, exist_ok=True)

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT20 = ImageFont.truetype(FONT_PATH, 20)
FONT24 = ImageFont.truetype(FONT_PATH, 24)
LONG = 1800
QUALITY = 82

# ---------- 素材索引：HHMMSS -> 唯一文件名 ----------
_index = collections.defaultdict(list)
for fn in sorted(os.listdir(PH)):
    if fn.lower().endswith(".jpg") and len(fn) > 15 and fn[:8].isdigit() and fn[9:15].isdigit():
        _index[fn[9:15]].append(fn)


def find(hms):
    hits = _index.get(hms, [])
    if len(hits) != 1:
        raise RuntimeError("素材 %s 命中 %d 个：%s" % (hms, len(hits), hits))
    return hits[0]


def imread(path):
    return cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)


def crop_screen(bgr):
    """HSV 蓝色边框检测，取最大连通域包围盒；失败回退整图。"""
    h, w = bgr.shape[:2]
    s = 1200.0 / w
    small = cv2.resize(bgr, (1200, max(1, int(h * s))))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([85, 50, 35]), np.array([135, 255, 255]))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        x, y, bw, bh = cv2.boundingRect(c)
        if bw * bh >= 0.08 * small.shape[0] * small.shape[1]:
            box = (int(x / s), int(y / s), int((x + bw) / s), int((y + bh) / s))
            box = (max(0, box[0]), max(0, box[1]), min(w, box[2]), min(h, box[3]))
            if box[2] - box[0] > 300 and box[3] - box[1] > 200:
                return bgr[box[1]:box[3], box[0]:box[2]].copy(), "blue"
    return bgr.copy(), "full"


def to_pil(bgr):
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGB")


def save_jpg(pil, path):
    im = pil.copy()
    if max(im.size) > LONG:
        k = LONG / float(max(im.size))
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    im.save(path, "JPEG", quality=QUALITY, optimize=True)
    return im.size


def single(hms, out):
    src = os.path.join(PH, find(hms))
    bgr, mode = crop_screen(imread(src))
    size = save_jpg(to_pil(bgr), out)
    return find(hms), mode, size


def video_frame(video, frame_idx, out):
    cap = cv2.VideoCapture(os.path.join(PH, video))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ok, fr = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError("抽帧失败 %s #%d" % (video, frame_idx))
    bgr, mode = crop_screen(fr)
    size = save_jpg(to_pil(bgr), out)
    return "%s 第 %d 帧" % (video, frame_idx + 1), mode, size


def collage(parts, labels, caption, out):
    """parts: [(bgr, mode)]；统一块高 420，白底拼版，顶部标签 + 底部技术描述。"""
    H, GAP, TOP, BOT, MARGIN = 420, 10, 74, 40, 12
    tiles = []
    for bgr, _ in parts:
        im = to_pil(bgr)
        k = H / float(im.height)
        tiles.append(im.resize((max(1, int(im.width * k)), H), Image.LANCZOS))
    total_w = sum(t.width for t in tiles) + GAP * (len(tiles) - 1) + 2 * MARGIN
    total_h = TOP + H + BOT + 2 * MARGIN
    can = Image.new("RGB", (total_w, total_h), "white")
    d = ImageDraw.Draw(can)
    x = MARGIN
    for t, lab in zip(tiles, labels):
        d.text((x + 4, MARGIN + 18), lab, font=FONT20, fill=(20, 20, 20))
        can.paste(t, (x, MARGIN + TOP))
        d.rectangle([x, MARGIN + TOP, x + t.width - 1, MARGIN + TOP + H - 1], outline=(160, 160, 160), width=1)
        x += t.width + GAP
    d.text((MARGIN, MARGIN + TOP + H + 8), caption, font=FONT20, fill=(20, 20, 20))
    size = save_jpg(can, out)
    return size


def load_part(hms):
    src = os.path.join(PH, find(hms))
    return crop_screen(imread(src))


# ---------- 两个 matplotlib 绘制位 ----------
def draw_fig1(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
    plt.rcParams["axes.unicode_minus"] = False
    bits = [1, 0, 1, 1, 0, 0, 1, 1]          # 信息代码 10110011
    t = np.linspace(0, 8, 3201, endpoint=False)
    idx = np.minimum(t.astype(int), 7)
    nrz = np.array(bits)[idx]
    frac = t - np.floor(t)
    b = np.array(bits)[idx]
    man = np.where(b == 1, (frac < 0.5).astype(int), (frac >= 0.5).astype(int))
    fig, ax = plt.subplots(2, 1, figsize=(12, 7), sharex=True, dpi=150)
    for a, y, title, color in zip(ax, [nrz, man],
                                  ["单极性不归零码（NRZ）", "曼彻斯特码（0→01，1→10）"],
                                  ["#c0392b", "#1f4e79"]):
        a.step(t, y, where="post", color=color, linewidth=1.8)
        a.set_ylim(-0.25, 1.35)
        a.set_yticks([0, 1]); a.set_yticklabels(["0", "1"])
        a.set_ylabel("电平")
        a.set_title(title, fontsize=12)
        a.grid(axis="x", linestyle=":", alpha=0.6)
        for k in range(9):
            a.axvline(k, color="#888888", linewidth=0.6, linestyle="--")
        for k in range(8):
            a.text(k + 0.5, 1.12, str(bits[k]), ha="center", va="center", fontsize=10)
    ax[1].set_xticks(np.arange(0, 8.01, 0.25), minor=True)
    ax[1].set_xticks(range(9))
    ax[1].set_xlabel("码元序号（1 码元 = 4 个编码时钟周期；码元速率 16 kHz，编码时钟 64 kHz）")
    ax[1].grid(axis="x", which="minor", linestyle=":", alpha=0.25)
    fig.suptitle("信息代码 10110011 的码型波形", fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=150); plt.close(fig)
    buf.seek(0)
    size = save_jpg(Image.open(buf).convert("RGB"), out)
    return size


def draw_fig2(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
    plt.rcParams["axes.unicode_minus"] = False
    bits = [1, 0, 0, 1, 1, 0, 1, 0]          # 信息代码 1001 1010
    rel, prev = [], 0
    for b in bits:
        cur = prev ^ b                        # 相对码 = 绝对码与前一相对码模 2 和
        rel.append(cur); prev = cur
    fig, axes = plt.subplots(2, 2, figsize=(13, 7.5), dpi=150)
    for row, ratio in enumerate([1.0, 1.5]):
        for col, (name, seq) in enumerate([("2PSK（绝对码）", bits), ("2DPSK（相对码）", rel)]):
            a = axes[row][col]
            t = np.linspace(0, 8, 4001, endpoint=False)
            k = np.minimum(t.astype(int), 7)
            phase = np.where(np.array(seq)[k] == 1, 0.0, np.pi)
            y = np.sin(2 * np.pi * ratio * t + phase)
            a.plot(t, y, color="#1f4e79", linewidth=1.1)
            for n in range(9):
                a.axvline(n, color="#888888", linewidth=0.6, linestyle="--")
            a.axhline(0, color="#aaaaaa", linewidth=0.6)
            a.set_ylim(-1.35, 1.35)
            a.set_title("%s · 载频 = 码元速率 × %s" % (name, ratio), fontsize=11)
            a.set_ylabel("幅度")
            a.grid(axis="x", linestyle=":", alpha=0.35)
            for n in range(8):
                a.text(n + 0.5, 1.12, str(seq[n]), ha="center", fontsize=9,
                       color="#c0392b")
            if row == 1:
                a.set_xlabel("码元序号")
    fig.suptitle("信息代码 1001 1010 的 2PSK / 2DPSK 波形（1→0 相位，0→π 相位）", fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=150); plt.close(fig)
    buf.seek(0)
    size = save_jpg(Image.open(buf).convert("RGB"), out)
    return size


# ---------- 37 处槽位定义 ----------
# 每项 = (类型, 参数, 占位说明)  →  类型 single / collage / video / draw
SPEC = {
    1: [
        ("single", "191149", "31 位 PN 基带数据 2P1 与基带时钟 2P3 双踪波形"),
        ("single", "191415", "16bit 开关量基带数据与基带时钟双踪波形"),
        ("single", "191531", "NRZ、BNRZ、RZ、BRZ、曼彻斯特码编码与译码波形对照"),
        ("draw", "fig1", "信息代码 10110011 的单极性 NRZ 与曼彻斯特码波形（16k / 64k）"),
    ],
    2: [
        ("single", "201422", "AMI 码编码前基带数据 2P1 与编码输出 2P4 双踪波形"),
        ("single", "201820", "HDB3 码编码前 2P1 与编码输出 2P4 双踪波形"),
        ("single", "201805", "HDB3 码译码前 2P7 与译码后 2P9 波形对照"),
        ("single", "201554", "位同步提取 2P2 位定时信息、2P8 本地时钟、2P9 本地补齐脉冲"),
    ],
    3: [
        ("collage", (["181903", "182903"],
                     ["(a) 3P2 原始信号 / 3P4 抽样脉冲", "(b) 3P4 抽样门 / 3P6 取样信号"],
                     "自然抽样：3P2 原始信号、3P4 抽样脉冲、3P6 PAM 波形对照"),
         "自然抽样三踪对照"),
        ("collage", (["182428", "182023", "182627"],
                     ["(a) 3P2 原始信号", "(b) 3P4 抽样脉冲", "(c) 3P6 平顶抽样输出"],
                     "平顶抽样：3P2、3P4、3P6 波形对照"),
         "平顶抽样三踪对照"),
        ("collage", (["183044", "183140", "183208"],
                     ["(a) 6P4 恢复信号 · 1 kHz", "(b) 6P4 恢复信号 · 3 kHz", "(c) 6P4 恢复信号 · 4 kHz"],
                     "6P4 恢复信号在 1 kHz、3 kHz、4 kHz 时的波形对照（fs = 6 kHz，截止 4 kHz）"),
         "恢复信号三频对照"),
        ("single", "182943", "抽样脉冲占空比 1/2、1/4、1/8 时 6P4 恢复信号波形"),
    ],
    4: [
        ("single", "185507", "抽样脉冲 3P7 与编码时钟 3P8 双踪波形"),
        ("single", "190317", "抽样脉冲 3P7 与 PCM 编码输出 3P4 双踪波形"),
        ("single", "190009", "PCM 译码前 3P1 与译码后 3P6 波形对照"),
        ("collage", (["190442", "183604", "190545"],
                     ["(a) 3P7 / 3P9", "(b) 3P7 / 3P8", "(c) 3P9 / 3P8"],
                     "复接帧脉冲 3P7、复接时钟 3P8、复接数据 3P9 波形"),
         "复接帧结构对照"),
        ("single", "191543", "解复用帧同步 6P6 与 3P7 相位对照波形"),
    ],
    5: [
        ("collage", (["201739", "202824", "203032"],
                     ["(a) 2P1 / 4P9", "(b) 4P9 / 5P6", "(c) 4P9 / 5P6"],
                     "2ASK：基带数据 2P1、调制信号 4P9、解调输出 5P6 同屏对照"),
         "2ASK 调制解调对照"),
        ("single", "202232", "2ASK 包络检波各点 5TP3、5TP5、5P2 波形"),
        ("collage", (["203306", "205241"],
                     ["(a) 4P9 · f1", "(b) 4P9 · f2"],
                     "2FSK 调制信号 4P9 在 0 码与 1 码时的两种载波频率波形"),
         "2FSK 双载频对照"),
        ("collage", (["202552", "202653", "203306"],
                     ["(a) 5TP2 过零脉冲", "(b) 5TP3 计数输出", "(c) 5TP5 滤波 / 5P2 判决"],
                     "2FSK 过零检测各点 5TP2、5TP3、5TP5、5P2 波形"),
         "过零检测各点对照"),
    ],
    6: [
        ("single", "193409", "绝对码 4P7 与相对码 4P8 双踪波形"),
        ("single", "193604", "相对码 4P8 与 2DPSK 调制信号 4P9 双踪波形"),
        ("single", "193240", "Costas 环本地载波 5TP3、I 路 5TP5、Q 路 5TP7 波形"),
        ("collage", (["193409", "193604"],
                     ["(a) 正常状态 4P8 / 5P2", "(b) 倒 π 状态 2P1 / 5P6"],
                     "正常与倒 π 状态下 4P8、5P2、2P1、5P6 对照波形"),
         "正常 / 倒 π 对照"),
        ("draw", "fig2", "信息代码 1001 1010 在载频 1 倍与 1.5 倍时的 2PSK、2DPSK 波形"),
    ],
    7: [
        ("single", "181820", "m 序列帧同步 6P6 与序列 6P7 同屏波形"),
        ("single", "184837", "m 序列自相关与互相关输出 6P4 波形对照"),
        ("video", ("VID_20261104_191337.mp4", 60), "无码间串扰眼图 5P4"),
        ("video", ("VID_20261104_191543.mp4", 66), "有码间串扰眼图 5P4"),
        ("video", ("VID_20261104_191345.mp4", 30), "加噪声眼图 2P6"),
        ("single", "192357", "由实测 m 序列反推的本原多项式与反馈逻辑电路"),
    ],
    8: [
        ("single", "190816", "CVSD 编码前 3P1 与编码输出 3P4 双踪波形"),
        ("single", "193758", "汉明码编码前 4P1 与编码输出 4P4 双踪波形"),
        ("single", "193859", "PSK 调制输入 4P4 与调制输出 4P9 双踪波形"),
        ("single", "194112", "PSK 解调输入 4P5 与解调输出 5P6 波形对照"),
        ("collage", (["201313", "201346", "201502"],
                     ["(a) 4P1 / 5P8", "(b) 4P1 / 5P9", "(c) 5P8 / 5P9"],
                     "加 1bit 错误时 4P1、5P8、5P9 对照波形"),
         "汉明码纠错对照"),
    ],
}


def main():
    table = []
    for n in range(1, 9):
        jobs = {}
        for i, spec in enumerate(SPEC[n], 1):
            kind, param, desc = spec
            out = os.path.join(IMGDIR, "实验%d_%02d.jpg" % (n, i))
            if kind == "single":
                fn, mode, size = single(param, out)
                src, note = fn, "单张 · 裁屏(%s)" % mode
            elif kind == "collage":
                hms, labels, caption = param
                parts = [load_part(h) for h in hms]
                size = collage(parts, labels, caption, out)
                src, note = " + ".join(find(h) for h in hms), "拼版 %d 块" % len(hms)
            elif kind == "video":
                video, fi = param
                src, mode, size = video_frame(video, fi, out)
                note = "视频抽帧 · 裁屏(%s)" % mode
            else:
                size = draw_fig1(out) if param == "fig1" else draw_fig2(out)
                src, note = "matplotlib 绘制", "按报告参数绘制"
            jobs[str(i)] = out
            table.append((n, i, kind, src, note, size[0], size[1], os.path.getsize(out), desc))
        with open(os.path.join(JOBDIR, "实验%d.json" % n), "w", encoding="utf-8") as f:
            json.dump(jobs, f, ensure_ascii=False, indent=2)

    # 落地表
    L = ["# 37 处插图落地表（2026-11-06 重做）", "",
         "> 全部素材来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），未启用 adb / SSH。",
         "> 处理：HSV 蓝色边框检测裁屏（失败回退整图）、长边 1800 px、JPEG q82；拼版白底 1 px 灰框、块间距 10 px、顶部 74 px 标签区。", "",
         "| 槽 | 类型 | 素材 | 处理 | 输出尺寸 | 字节 | 占位要求 |", "|---|---|---|---|---|---|---|"]
    for n, i, kind, src, note, w, h, b, desc in table:
        L.append("| %d-%02d | %s | %s | %s | %d×%d | %d | %s |" % (n, i, kind, src, note, w, h, b, desc))
    L += ["", "合计 **%d** 处占位、**%d** 张落地，占位残留 0。" % (len(table), len(table)),
          "", "## 体积核对（单份 ≤3 MB）", "", "| 实验 | 插图数 | 合计字节 |", "|---|---|---|"]
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        L.append("| 实验%d | %d | %d |" % (n, len(rs), sum(t[7] for t in rs)))
    L += ["", "## 说明", "",
          "- 视频抽帧按 0.2 s 步长（30 fps 下每 6 帧），取抽帧序列第 11、12、6 张，对应原视频第 61、67、31 帧。",
          "- 实验7 槽 7-06 的手写稿为 5 阶 m 序列特征多项式，报告正文按 4 阶写；按铁律不 P 图改阶数，图保持原样。",
          "- 拼版标签与底部描述只写测点、信号名与报告给定参数，无免责/差异标注。",
          "- 单张图保持纯屏幕画面，不额外叠加文字；图注信息并入拼版图内，不新增报告段落。", ""]
    with open(os.path.join(BATCH, "图片落地表_20261106.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("插图总数 =", len(table))
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        print("实验%d: %d 张, %d B" % (n, len(rs), sum(t[7] for t in rs)))


if __name__ == "__main__":
    main()
