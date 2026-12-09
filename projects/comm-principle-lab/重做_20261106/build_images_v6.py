# -*- coding: utf-8 -*-
"""终版：v4 四点透视 + 残余倾角旋转微调 + 蓝框重裁。

v5 的「蓝色环内洞」会过度裁切，已弃用。v6 在 v4 基础上收尾：
  1. 蓝色边框最大轮廓的 minAreaRect 上边斜率 = 残余倾角；
  2. 超过 1.2° 就做一次仿射旋转（不透视，不会切内容）；
  3. 旋转后重新取蓝框包围盒裁掉复制边缘。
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


def _blue(m):
    hsv = cv2.cvtColor(m, cv2.COLOR_BGR2HSV)
    b = cv2.inRange(hsv, np.array([80, 40, 30]), np.array([140, 255, 255]))
    return cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))


def _largest(mask):
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return max(cs, key=cv2.contourArea) if cs else None


def deskew(out):
    H, W = out.shape[:2]
    s = 800.0 / W
    sm = cv2.resize(out, (800, max(1, int(H * s))))
    c = _largest(_blue(sm))
    if c is None or cv2.contourArea(c) < 0.05 * sm.shape[0] * sm.shape[1]:
        return out, 0.0
    box = cv2.boxPoints(cv2.minAreaRect(c))
    top = sorted(box, key=lambda p: p[1])[:2]
    dx = top[1][0] - top[0][0]
    ang = float(np.degrees(np.arctan2(top[1][1] - top[0][1], dx))) if abs(dx) > 1 else 0.0
    if abs(ang) < 1.2 or abs(ang) > 18:
        return out, 0.0
    M = cv2.getRotationMatrix2D((W / 2.0, H / 2.0), ang, 1.0)
    rot = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_REPLICATE)
    c2 = _largest(_blue(rot))
    if c2 is None:
        return out, 0.0
    x, y, bw, bh = cv2.boundingRect(c2)
    pad = 6
    b = (max(0, x - pad), max(0, y - pad), min(W, x + bw + pad), min(H, y + bh + pad))
    crop = rot[b[1]:b[3], b[0]:b[2]]
    if crop.shape[0] < 0.5 * H or crop.shape[1] < 0.5 * W:
        return out, 0.0
    return crop, ang


def crop_screen_v6(bgr):
    out, mode = v4.crop_screen_v4(bgr)
    if mode == "full":
        return out, mode
    fixed, ang = deskew(out)
    return fixed, ("%s+deskew%.1f" % (mode, ang)) if ang else mode


v1.crop_screen = crop_screen_v6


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

    L = ["# 37 处插图落地表（2026-11-06 终版）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理，未从成品抠图、未启用 adb。",
         "> 矩形矫正：HSV 蓝色边框 → 凸包四边形 / Hough 直线四交点 → 四点 `getPerspectiveTransform`；再检测残余倾角做仿射旋转微调并重裁蓝框；长边 1800 px、JPEG q82。",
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
