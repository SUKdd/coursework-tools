# -*- coding: utf-8 -*-
"""对比 minAreaRect 与 approxPolyDP 四角矫正（梯形透视）。"""
import os
import glob
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import build_images_v2 as v2

PH = v2.v1.PH
OUT = v2.BATCH + r"\_probe"
FONT = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 20)


def get_mask(bgr):
    h, w = bgr.shape[:2]
    s = 1200.0 / w
    sm = cv2.resize(bgr, (1200, int(h * s)))
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, np.array([85, 50, 35]), np.array([135, 255, 255]))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    return sm, m, s


def approx_quad(c):
    per = cv2.arcLength(c, True)
    area = cv2.contourArea(c)
    for e in (0.01, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10):
        a = cv2.approxPolyDP(c, e * per, True)
        if len(a) == 4 and cv2.isContourConvex(a) and cv2.contourArea(a) > 0.60 * area:
            return v2.order_points(a.reshape(4, 2).astype(np.float32)), e
    return None, None


def warp(bgr, q):
    tl, tr, br, bl = q
    W = max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl))
    H = max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl))
    W, H = int(W), int(H)
    dst = np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(bgr, M, (W, H), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


def rgb_thumb(bgr, tw, th):
    im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    im.thumbnail((tw, th))
    return im


def main():
    hs = ["201409", "185507", "202232", "183604", "190442", "194112"]
    tw, th = 440, 330
    can = Image.new("RGB", (3 * tw, len(hs) * (th + 30)), "white")
    d = ImageDraw.Draw(can)
    for k, hms in enumerate(hs):
        f = glob.glob(os.path.join(PH, "*_%s_*.jpg" % hms))[0]
        bgr = cv2.imdecode(np.fromfile(f, dtype=np.uint8), cv2.IMREAD_COLOR)
        sm, m, s = get_mask(bgr)
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        c = max(cs, key=cv2.contourArea)
        q_min = v2.order_points(cv2.boxPoints(cv2.minAreaRect(c)) / s)
        q_app_s, eps = approx_quad(c)
        q_app = q_app_s / s if q_app_s is not None else None
        cols = [("原图", bgr), ("minAreaRect", warp(bgr, q_min))]
        if q_app is not None:
            cols.append(("approx e=%.3f" % eps, warp(bgr, q_app)))
        else:
            cols.append(("approx 失败", bgr))
        y = k * (th + 30)
        for j, (lab, im) in enumerate(cols):
            x = j * tw
            can.paste(rgb_thumb(im, tw, th), (x, y + 30))
            d.text((x + 4, y + 4), "%s  %s" % (hms, lab), font=FONT, fill="black")
        print(hms, "approx eps", eps)
    p = os.path.join(OUT, "四角矫正对比.png")
    can.save(p)
    print(p, can.size)


if __name__ == "__main__":
    main()
