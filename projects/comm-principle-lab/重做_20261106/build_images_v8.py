# -*- coding: utf-8 -*-
"""v8：只用「蓝色边框最大轮廓」的凸包四边形，不再跨通道按面积挑最大。

v4/v7 的过度矫正来自：在 blue 与 edge 两个通道、top8 轮廓里按面积取最大，
结果常选到整机外壳的四边形。诊断显示蓝色最大轮廓的凸包四角是贴合屏幕的，
因此固定用它，并用长宽比/面积/上边水平度做合理性检查，失败才回退。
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


def crop_screen_v8(bgr):
    H, W = bgr.shape[:2]
    s = 1000.0 / W
    sm = cv2.resize(bgr, (1000, max(1, int(H * s))))
    area_img = sm.shape[0] * sm.shape[1]
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, np.array([80, 40, 30]), np.array([140, 255, 255]))
    blue = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    cs, _ = cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return v4.crop_screen_v4(bgr)[0], "full"
    c = max(cs, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.06 * area_img:
        return v4.crop_screen_v4(bgr)[0], "full"
    hull = cv2.convexHull(c)
    per = cv2.arcLength(hull, True)
    for eps in (0.01, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.07, 0.09):
        a = cv2.approxPolyDP(hull, eps * per, True)
        if len(a) != 4 or not cv2.isContourConvex(a):
            continue
        q = order_points(a.reshape(4, 2).astype(np.float32))
        tl, tr, br, bl = q
        w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2.0
        h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2.0
        ar = w / h if h > 1 else 0
        area = abs(cv2.contourArea(q.astype(np.float32)))
        # 屏幕是横向矩形，四角不能自交，上/下边斜率不能过大
        slope_ok = (abs(tr[1] - tl[1]) < 0.20 * w and abs(br[1] - bl[1]) < 0.20 * w)
        if 0.95 < ar < 2.15 and 0.10 * area_img < area < 0.90 * area_img and slope_ok:
            out = _warp(bgr, q / s)
            if out is not None:
                return out, "bluequad"
        break
    out, mode = v4.crop_screen_v4(bgr)
    return out, "fallback_" + mode


v1.crop_screen = crop_screen_v8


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

    L = ["# 37 处插图落地表（2026-11-06 终版 v8）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理。",
         "> 矩形矫正固定取蓝色边框最大轮廓的凸包四边形（避免把整机外壳当屏幕），四点 `getPerspectiveTransform`；长边 1800 px、JPEG q82。",
         "> 槽位映射见 `映射复核_20261106.md`。", "",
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
