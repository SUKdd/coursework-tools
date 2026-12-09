# -*- coding: utf-8 -*-
"""透视（矩形）矫正验证：蓝色边框 -> 最小外接旋转矩形 -> 四角 -> warpPerspective。"""
import os
import glob
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

PH = r"E:\通信原理实验图片\1793796560741等95项文件"
OUT = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\重做_20261106\_probe"
FONT = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)


def blue_quad(bgr):
    h, w = bgr.shape[:2]
    s = 1200.0 / w
    small = cv2.resize(bgr, (1200, max(1, int(h * s))))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([85, 50, 35]), np.array([135, 255, 255]))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None, None, 0.0
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.08 * small.shape[0] * small.shape[1]:
        return None, None, 0.0
    rect = cv2.minAreaRect(c)
    box = cv2.boxPoints(rect) / s
    return order_points(box), rect, rect[2]


def order_points(pts):
    pts = np.asarray(pts, dtype=np.float32)
    s = pts.sum(axis=1)
    tl, br = pts[np.argmin(s)], pts[np.argmax(s)]
    d = np.diff(pts, axis=1).ravel()
    tr, bl = pts[np.argmin(d)], pts[np.argmax(d)]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def rectify(bgr, q):
    tl, tr, br, bl = q
    W = max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl))
    H = max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl))
    W, H = int(W), int(H)
    if W < 300 or H < 200:
        return None
    dst = np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(bgr, M, (W, H), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


def thumb(bgr, tw, th):
    im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    im.thumbnail((tw, th))
    return im


def main():
    picks = ["191149", "181903", "185507", "201739", "181820", "193240"]
    tw, th, cols = 520, 400, 3
    cell_h = th + 30
    can = Image.new("RGB", (cols * tw, len(picks) // cols * 2 * cell_h), "white")
    d = ImageDraw.Draw(can)
    for k, hms in enumerate(picks):
        hits = glob.glob(os.path.join(PH, "*_%s_*.jpg" % hms))
        if not hits:
            print("MISSING", hms); continue
        fn = os.path.basename(hits[0])
        bgr = cv2.imdecode(np.fromfile(hits[0], dtype=np.uint8), cv2.IMREAD_COLOR)
        q, rect, ang = blue_quad(bgr)
        row = (k // cols) * 2
        col = k % cols
        # 原图 + 检测四边形
        vis = bgr.copy()
        if q is not None:
            cv2.polylines(vis, [np.int32(q)], True, (0, 0, 255), 8)
        im = thumb(vis, tw, th)
        x, y = col * tw, row * cell_h
        can.paste(im, (x, y + 30))
        d.text((x + 4, y + 4), "%s 角=%.1f°" % (fn[9:15], ang), font=FONT, fill="black")
        # 矫正后
        warp = rectify(bgr, q) if q is not None else None
        im2 = thumb(warp if warp is not None else bgr, tw, th)
        y2 = (row + 1) * cell_h
        can.paste(im2, (x, y2 + 30))
        d.text((x + 4, y2 + 4), "矫正后 %s" % (str(im2.size) if warp is not None else "FALLBACK"),
               font=FONT, fill="black")
    out = os.path.join(OUT, "透视矫正验证.png")
    can.save(out)
    print(out, can.size)


if __name__ == "__main__":
    main()
