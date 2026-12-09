# -*- coding: utf-8 -*-
"""终版 v7：v4 四点透视 + 条件式「裁到深色屏幕显示区」。

只对外壳占比过高的图（深色显示区包围盒 < 图面积 62%）再裁一次，
已裁好的图保持不动，避免切掉示波器底部读数栏。
"""
import os
import json
import numpy as np
import cv2

import build_images as v1
import build_images_v2 as v2
import build_images_v4 as v4

IMGDIR, JOBDIR, BATCH = v1.IMGDIR, v1.JOBDIR, v1.BATCH
SPEC = v2.SPEC


def dark_recrop(out):
    H, W = out.shape[:2]
    s = 800.0 / W
    sm = cv2.resize(out, (800, max(1, int(H * s))))
    gray = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)
    dark = cv2.inRange(gray, 0, 78)
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return out, "keep"
    c = max(cs, key=cv2.contourArea)
    x, y, bw, bh = cv2.boundingRect(c)
    frac = bw * bh / float(sm.shape[0] * sm.shape[1])
    ar = bw / float(bh) if bh else 0
    # 屏幕显示区应占图 30%~62%，长宽比 1.0~2.1；超出说明已经裁好，不动
    if not (0.30 < frac < 0.62 and 1.0 < ar < 2.1 and bw > 0.55 * sm.shape[1]):
        return out, "keep"
    b = (int(x / s), int(y / s), int((x + bw) / s), int((y + bh) / s))
    b = (max(0, b[0]), max(0, b[1]), min(W, b[2]), min(H, b[3]))
    crop = out[b[1]:b[3], b[0]:b[2]]
    if crop.shape[0] < 0.5 * H or crop.shape[1] < 0.5 * W:
        return out, "keep"
    return crop, "darkcrop"


def crop_screen_v7(bgr):
    out, mode = v4.crop_screen_v4(bgr)
    if mode == "full":
        return out, mode
    fixed, tag = dark_recrop(out)
    return fixed, ("%s+%s" % (mode, tag)) if tag != "keep" else mode


v1.crop_screen = crop_screen_v7


def main():
    table = []
    for n in range(1, 9):
        jobs = {}
        for i, (kind, param, desc) in enumerate(SPEC[n], 1):
            out = os.path.join(IMGDIR, "实验%d_%02d.jpg" % (n, i))
            if kind == "single":
                fn, mode, size = v1.single(param, out)
                src, note = fn, "单张 · %s" % mode
            elif kind == "collage":
                hms, labels, caption = param
                parts = [v1.load_part(x) for x in hms]
                size = v1.collage(parts, labels, caption, out)
                src, note = " + ".join(v1.find(x) for x in hms), "拼版 %d 块" % len(hms)
            elif kind == "video":
                video, fi = param
                src, mode, size = v1.video_frame(video, fi, out)
                note = "视频抽帧 · %s" % mode
            else:
                size = v1.draw_fig1(out) if param == "fig1" else v1.draw_fig2(out)
                src, note = "matplotlib 绘制", "按报告参数绘制"
            jobs[str(i)] = out
            table.append((n, i, kind, src, note, size[0], size[1], os.path.getsize(out), desc))
        with open(os.path.join(JOBDIR, "实验%d.json" % n), "w", encoding="utf-8") as f:
            json.dump(jobs, f, ensure_ascii=False, indent=2)

    L = ["# 37 处插图落地表（2026-11-06 终版 v7）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理，未从成品抠图、未启用 adb。",
         "> 矩形矫正：HSV 蓝色边框 → 凸包四边形 / Hough 四交点 → 四点 `getPerspectiveTransform`；外壳占比过高的图再裁到深色屏幕显示区；长边 1800 px、JPEG q82。",
         "> 槽位映射见 `映射复核_20261106.md`（对照 PPT 测点独立重判，修正 11 处）。", "",
         "| 槽 | 类型 | 素材 | 处理 | 输出尺寸 | 字节 | PPT / 占位要求 |", "|---|---|---|---|---|---|---|"]
    for n, i, kind, src, note, w, h, b, desc in table:
        L.append("| %d-%02d | %s | %s | %s | %d×%d | %d | %s |" % (n, i, kind, src, note, w, h, b, desc))
    L += ["", "合计 **%d** 处占位、**%d** 张落地。" % (len(table), len(table)), ""]
    open(os.path.join(BATCH, "图片落地表_20261106_终版.md"), "w", encoding="utf-8").write("\n".join(L))
    print("插图总数 =", len(table))
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        print("实验%d: %d 张, %d B" % (n, len(rs), sum(t[7] for t in rs)))


if __name__ == "__main__":
    main()
