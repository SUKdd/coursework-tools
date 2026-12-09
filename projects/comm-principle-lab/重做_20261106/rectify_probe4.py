# -*- coding: utf-8 -*-
"""对比：v4 蓝色凸包四边形 vs 深色显示区四边形。"""
import os
import glob
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import build_images as v1
import build_images_v2 as v2
import build_images_v4 as v4

PH = v1.PH
OUT = v2.BATCH + r"\_probe"
FONT = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 20)


def dark_quad(bgr):
    H, W = bgr.shape[:2]
    s = 1000.0 / W
    sm = cv2.resize(bgr, (1000, int(H * s)))
    g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)
    dark = cv2.inRange(g, 0, 80)
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8))
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8))
    cs, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.08 * sm.shape[0] * sm.shape[1]:
        return None
    hull = cv2.convexHull(c)
    per = cv2.arcLength(hull, True)
    for eps in (0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.09):
        a = cv2.approxPolyDP(hull, eps * per, True)
        if len(a) == 4 and cv2.isContourConvex(a):
            q = v2.order_points(a.reshape(4, 2).astype(np.float32)) / s
            tl, tr, br, bl = q
            w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2
            h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2
            if h > 1 and 0.9 < w / h < 2.4:
                return q
    return None


def main():
    hs = ["191415", "201341", "182943", "184837", "190816", "194112"]
    tw, th = 480, 350
    can = Image.new("RGB", (3 * tw, len(hs) * (th + 30)), "white")
    d = ImageDraw.Draw(can)
    for k, hms in enumerate(hs):
        f = glob.glob(os.path.join(PH, "*_%s_*.jpg" % hms))[0]
        bgr = cv2.imdecode(np.fromfile(f, dtype=np.uint8), cv2.IMREAD_COLOR)
        a, ma = v4.crop_screen_v4(bgr)
        q = dark_quad(bgr)
        if q is not None:
            b = v4._warp(bgr, q)
        else:
            b = None
        items = [("原片", bgr), ("v4 %s" % ma, a),
                 ("dark-quad" if b is not None else "dark 失败", b if b is not None else bgr)]
        y = k * (th + 30)
        for j, (lab, im) in enumerate(items):
            x = j * tw
            xim = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)); xim.thumbnail((tw, th))
            can.paste(xim, (x, y + 30))
            d.text((x + 4, y + 4), "%s %s" % (hms, lab), font=FONT, fill="black")
        print(hms, "v4", ma, "dark_quad", q is not None)
    p = os.path.join(OUT, "深色四边形对比.png")
    can.save(p); print(p, can.size)


if __name__ == "__main__":
    main()
