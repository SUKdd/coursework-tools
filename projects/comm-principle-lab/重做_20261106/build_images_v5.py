# -*- coding: utf-8 -*-
"""v5：取蓝色边框围出的「内洞」= 屏幕显示区，用其四角做透视矫正。

v4 的问题：蓝色 mask 的最大轮廓可能连上机身顶部蓝条，凸包覆盖整台示波器，
矫正后屏幕在里面仍斜。v5 改用 RETR_CCOMP 找蓝色环内部的洞（即黑色显示区），
洞的四角才是屏幕真实四角。回退链：内洞四边形 -> v4 凸包四边形 -> minAreaRect -> 包围盒 -> 整图。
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
order_points = v2.order_points
_warp = v4._warp


def _poly4(c, eps_list=(0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.07, 0.09)):
    hull = cv2.convexHull(c)
    per = cv2.arcLength(hull, True)
    if per < 100:
        return None
    for eps in eps_list:
        a = cv2.approxPolyDP(hull, eps * per, True)
        if len(a) == 4 and cv2.isContourConvex(a):
            return order_points(a.reshape(4, 2).astype(np.float32))
    return None


def _hole_quad(blue, area_img):
    ring = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    cnts, hier = cv2.findContours(ring, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hier is None:
        return None
    holes = [c for i, c in enumerate(cnts)
             if hier[0][i][3] != -1 and cv2.contourArea(c) > 0.06 * area_img]
    if not holes:
        return None
    c = max(holes, key=cv2.contourArea)
    q = _poly4(c)
    if q is None:
        return None
    tl, tr, br, bl = q
    w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2.0
    h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2.0
    ar = w / h if h > 1 else 0
    if not (0.95 < ar < 2.4 and abs(cv2.contourArea(q.astype(np.float32))) > 0.08 * area_img):
        return None
    return q


def crop_screen_v5(bgr):
    H, W = bgr.shape[:2]
    s = 1000.0 / W
    sm = cv2.resize(bgr, (1000, max(1, int(H * s))))
    area_img = sm.shape[0] * sm.shape[1]
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, np.array([80, 40, 30]), np.array([140, 255, 255]))
    blue = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))

    # A. 蓝色环的内洞（屏幕黑色显示区）
    q = _hole_quad(blue, area_img)
    if q is not None:
        out = _warp(bgr, q / s)
        if out is not None:
            return out, "hole"

    # B. v4 的凸包四边形 / Hough / 回退
    return v4.crop_screen_v4(bgr)


v1.crop_screen = crop_screen_v5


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

    L = ["# 37 处插图落地表（2026-11-06 终版：屏幕内洞四角矫正）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理，未从成品抠图。",
         "> 矩形矫正：HSV 蓝色边框 → `RETR_CCOMP` 取内洞（屏幕显示区）→ 凸包四边形 → 四点 `getPerspectiveTransform`；备用 Hough 直线交点 / 凸包四边形 / minAreaRect。长边 1800 px、JPEG q82。",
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
