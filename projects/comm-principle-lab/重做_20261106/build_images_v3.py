# -*- coding: utf-8 -*-
"""v3：四点文档扫描式矩形矫正。

开源扫描类工具（document scanner）的通用核心：
  颜色/边缘双通道 -> 轮廓 -> approxPolyDP 找凸四边形 -> 四点透视变换。
相比 v2 的 minAreaRect（只能拟合旋转矩形），四点法能处理梯形透视（近大远小）。
回退链：四边形 -> minAreaRect -> 轴对齐框 -> 整图。
"""
import os
import json
import numpy as np
import cv2

import build_images as v1
import build_images_v2 as v2

IMGDIR, JOBDIR, BATCH = v1.IMGDIR, v1.JOBDIR, v1.BATCH
SPEC = v2.SPEC
order_points = v2.order_points


def _candidates(mask, tag, img_area):
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:10]:
        per = cv2.arcLength(c, True)
        if per < 120:
            continue
        for eps in (0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.08):
            a = cv2.approxPolyDP(c, eps * per, True)
            if len(a) != 4 or not cv2.isContourConvex(a):
                continue
            q = order_points(a.reshape(4, 2).astype(np.float32))
            area = abs(cv2.contourArea(q.astype(np.float32)))
            frac = area / float(img_area)
            tl, tr, br, bl = q
            w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2.0
            h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2.0
            ar = w / h if h > 1 else 0
            # 屏幕占比 15%~85%，长宽比 1.05~2.2
            if not (0.15 < frac < 0.85 and 1.05 < ar < 2.2):
                continue
            # 四边形不能太"扭"：对角线和与周长比合理
            if min(w, h) < 0.18 * max(mask.shape):
                continue
            out.append((area, tag, eps, q))
            break
    return out


def crop_screen_v3(bgr):
    H, W = bgr.shape[:2]
    s = 1000.0 / W
    sm = cv2.resize(bgr, (1000, max(1, int(H * s))))
    area_img = sm.shape[0] * sm.shape[1]

    # 通道 1：蓝色边框
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, np.array([80, 40, 30]), np.array([140, 255, 255]))
    blue = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    # 通道 2：Canny 边缘（屏幕显示区的深色矩形边界）
    gray = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)
    ed = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 40, 120)
    ed = cv2.dilate(ed, np.ones((3, 3), np.uint8), iterations=2)
    ed = cv2.erode(ed, np.ones((3, 3), np.uint8), iterations=1)

    cands = _candidates(blue, "blue", area_img) + _candidates(ed, "edge", area_img)
    if cands:
        # 优先蓝色通道（更贴合屏幕边框），同通道取面积最大
        cands.sort(key=lambda x: (x[1] == "blue", x[0]), reverse=True)
        _, tag, eps, q_sm = cands[0]
        q = q_sm / s
        tl, tr, br, bl = q
        OW = max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl))
        OH = max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl))
        OW, OH = int(OW), int(OH)
        if OW > 300 and OH > 200:
            dst = np.array([[0, 0], [OW - 1, 0], [OW - 1, OH - 1], [0, OH - 1]], np.float32)
            M = cv2.getPerspectiveTransform(q, dst)
            out = cv2.warpPerspective(bgr, M, (OW, OH), flags=cv2.INTER_CUBIC,
                                      borderMode=cv2.BORDER_REPLICATE)
            return out, "quad_%s" % tag

    # 回退 1：蓝色轮廓的 minAreaRect
    cnts, _ = cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        if cv2.contourArea(c) > 0.08 * area_img:
            q = order_points(cv2.boxPoints(cv2.minAreaRect(c)) / s)
            tl, tr, br, bl = q
            OW = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
            OH = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
            if OW > 300 and OH > 200 and 0.55 < OW / float(OH) < 2.6:
                dst = np.array([[0, 0], [OW - 1, 0], [OW - 1, OH - 1], [0, OH - 1]], np.float32)
                M = cv2.getPerspectiveTransform(q, dst)
                return cv2.warpPerspective(bgr, M, (OW, OH), flags=cv2.INTER_CUBIC,
                                           borderMode=cv2.BORDER_REPLICATE), "minrect"
            x, y, bw, bh = cv2.boundingRect(c)
            b = (int(x / s), int(y / s), int((x + bw) / s), int((y + bh) / s))
            b = (max(0, b[0]), max(0, b[1]), min(W, b[2]), min(H, b[3]))
            return bgr[b[1]:b[3], b[0]:b[2]].copy(), "bbox"
    return bgr.copy(), "full"


v1.crop_screen = crop_screen_v3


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

    L = ["# 37 处插图落地表（2026-11-06 v3：四点矩形矫正）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理。",
         "> 矫正：颜色/Canny 双通道轮廓 → `approxPolyDP` 凸四边形 → 四点 `getPerspectiveTransform`（开源扫描类工具通用做法），回退 minAreaRect / 包围盒 / 整图；长边 1800 px、JPEG q82。",
         "> 映射见 `映射复核_20261106.md`（对照 PPT 测点独立重判，修正 11 处）。", "",
         "| 槽 | 类型 | 素材 | 处理 | 输出尺寸 | 字节 | PPT / 占位要求 |", "|---|---|---|---|---|---|---|"]
    for n, i, kind, src, note, w, h, b, desc in table:
        L.append("| %d-%02d | %s | %s | %s | %d×%d | %d | %s |" % (n, i, kind, src, note, w, h, b, desc))
    L += ["", "合计 **%d** 处占位、**%d** 张落地。" % (len(table), len(table)), ""]
    open(os.path.join(BATCH, "图片落地表_20261106_v3.md"), "w", encoding="utf-8").write("\n".join(L))
    print("插图总数 =", len(table))
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        print("实验%d: %d 张, %d B" % (n, len(rs), sum(t[7] for t in rs)))


if __name__ == "__main__":
    main()
