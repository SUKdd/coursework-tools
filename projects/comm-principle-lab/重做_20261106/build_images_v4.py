# -*- coding: utf-8 -*-
"""v4：Hough 直线交点 + 凸包四边形，双保险矩形矫正。

开源扫描类工具的核心两条路都实现：
  A. HoughLinesP 找屏幕四条边框直线 -> 拟合 -> 求四交点 -> 透视变换（处理梯形最准）
  B. 颜色/Canny 轮廓取凸包 -> approxPolyDP 四边形 -> 四点透视变换
回退：minAreaRect -> 轴对齐框 -> 整图。
"""
import os
import json
import math
import numpy as np
import cv2

import build_images as v1
import build_images_v2 as v2

IMGDIR, JOBDIR, BATCH = v1.IMGDIR, v1.JOBDIR, v1.BATCH
SPEC = v2.SPEC
order_points = v2.order_points


def _warp(bgr, q):
    q = np.asarray(q, np.float32)
    tl, tr, br, bl = q
    OW = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
    OH = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
    if OW < 250 or OH < 180 or not (0.55 < OW / float(OH) < 2.8):
        return None
    dst = np.array([[0, 0], [OW - 1, 0], [OW - 1, OH - 1], [0, OH - 1]], np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(bgr, M, (OW, OH), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


def _fit(segs):
    pts = []
    for (x1, y1, x2, y2) in segs:
        pts.append([x1, y1]); pts.append([x2, y2])
    vx, vy, x0, y0 = cv2.fitLine(np.array(pts, np.float32), cv2.DIST_L2, 0, 0.01, 0.01)
    return np.array([x0, y0], float), np.array([vx, vy], float)


def _cross(p, d, q, e):
    A = np.array([[d[0], -e[0]], [d[1], -e[1]]], float)
    if abs(np.linalg.det(A)) < 1e-6:
        return None
    t, _ = np.linalg.solve(A, np.array([q[0] - p[0], q[1] - p[1]], float))
    return p + t * d


def _hough_quad(sm):
    g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 45, 140)
    W, H = sm.shape[1], sm.shape[0]
    lines = cv2.HoughLinesP(e, 1, np.pi / 360, 40,
                            minLineLength=int(W * 0.26), maxLineGap=int(W * 0.06))
    if lines is None:
        return None
    hor, ver = [], []
    for l in lines[:, 0]:
        x1, y1, x2, y2 = map(float, l)
        ang = abs(math.degrees(math.atan2(y2 - y1, x2 - x1)))
        if ang < 18 or ang > 162:
            hor.append(((x1, y1, x2, y2), (y1 + y2) / 2.0))
        elif 72 < ang < 108:
            ver.append(((x1, y1, x2, y2), (x1 + x2) / 2.0))
    if len(hor) < 2 or len(ver) < 2:
        return None
    hor.sort(key=lambda t: t[1]); ver.sort(key=lambda t: t[1])
    # 上/下各取靠边的一组，左/右各取靠边的一组
    n = max(1, min(3, len(hor) // 3))
    top = [s for s, _ in hor[:n]]; bot = [s for s, _ in hor[-n:]]
    n2 = max(1, min(3, len(ver) // 3))
    left = [s for s, _ in ver[:n2]]; right = [s for s, _ in ver[-n2:]]
    try:
        pt, dt = _fit(top); pb, db = _fit(bot)
        pl, dl = _fit(left); pr, dr = _fit(right)
        corners = [_cross(pt, dt, pl, dl), _cross(pt, dt, pr, dr),
                   _cross(pb, db, pr, dr), _cross(pb, db, pl, dl)]
        if any(c is None for c in corners):
            return None
        q = np.array(corners, np.float32)
        # 四角必须落在图像范围内，且构成合理大小的四边形
        if q.min() < -0.15 * W or q[:, 0].max() > 1.15 * W or q[:, 1].max() > 1.15 * H:
            return None
        area = abs(cv2.contourArea(q))
        if not (0.12 * W * H < area < 1.05 * W * H):
            return None
        return q
    except Exception:
        return None


def _hull_quads(mask, tag, img_area):
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:8]:
        hull = cv2.convexHull(c)
        per = cv2.arcLength(hull, True)
        if per < 100:
            continue
        for eps in (0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.07, 0.09, 0.12):
            a = cv2.approxPolyDP(hull, eps * per, True)
            if len(a) != 4 or not cv2.isContourConvex(a):
                continue
            q = order_points(a.reshape(4, 2).astype(np.float32))
            area = abs(cv2.contourArea(q.astype(np.float32)))
            frac = area / float(img_area)
            tl, tr, br, bl = q
            w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2.0
            h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2.0
            ar = w / h if h > 1 else 0
            if 0.10 < frac < 0.95 and 0.85 < ar < 2.6:
                out.append((area, tag, q))
            break
    return out


def crop_screen_v4(bgr):
    H, W = bgr.shape[:2]
    s = 1000.0 / W
    sm = cv2.resize(bgr, (1000, max(1, int(H * s))))
    area_img = sm.shape[0] * sm.shape[1]

    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, np.array([80, 40, 30]), np.array([140, 255, 255]))
    blue = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    gray = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)
    ed = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 40, 120)
    ed = cv2.dilate(ed, np.ones((3, 3), np.uint8), iterations=2)

    # A. Hough 四交点优先
    qh = _hough_quad(sm)
    if qh is not None:
        out = _warp(bgr, qh / s)
        if out is not None:
            return out, "hough"

    # B. 凸包四边形（蓝色优先）
    cands = _hull_quads(blue, "blue", area_img) + _hull_quads(ed, "edge", area_img)
    if cands:
        cands.sort(key=lambda x: (x[1] == "blue", x[0]), reverse=True)
        _, tag, q = cands[0]
        out = _warp(bgr, q / s)
        if out is not None:
            return out, "hull_%s" % tag

    # C. 回退 minAreaRect
    cnts, _ = cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        if cv2.contourArea(c) > 0.07 * area_img:
            q = order_points(cv2.boxPoints(cv2.minAreaRect(c)) / s)
            out = _warp(bgr, q)
            if out is not None:
                return out, "minrect"
            x, y, bw, bh = cv2.boundingRect(c)
            b = (int(x / s), int(y / s), int((x + bw) / s), int((y + bh) / s))
            b = (max(0, b[0]), max(0, b[1]), min(W, b[2]), min(H, b[3]))
            return bgr[b[1]:b[3], b[0]:b[2]].copy(), "bbox"
    return bgr.copy(), "full"


v1.crop_screen = crop_screen_v4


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

    L = ["# 37 处插图落地表（2026-11-06 v4：Hough 交点矩形矫正）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理。",
         "> 矫正：HoughLinesP 找屏幕四条边框直线 → 拟合求四交点 → 四点透视；备用蓝色/Canny 轮廓凸包四边形；回退 minAreaRect / 包围盒 / 整图。长边 1800 px、JPEG q82。",
         "> 映射见 `映射复核_20261106.md`。", "",
         "| 槽 | 类型 | 素材 | 处理 | 输出尺寸 | 字节 | PPT / 占位要求 |", "|---|---|---|---|---|---|---|"]
    for n, i, kind, src, note, w, h, b, desc in table:
        L.append("| %d-%02d | %s | %s | %s | %d×%d | %d | %s |" % (n, i, kind, src, note, w, h, b, desc))
    L += ["", "合计 **%d** 处占位、**%d** 张落地。" % (len(table), len(table)), ""]
    open(os.path.join(BATCH, "图片落地表_20261106_v4.md"), "w", encoding="utf-8").write("\n".join(L))
    print("插图总数 =", len(table))
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        print("实验%d: %d 张, %d B" % (n, len(rs), sum(t[7] for t in rs)))


if __name__ == "__main__":
    main()
