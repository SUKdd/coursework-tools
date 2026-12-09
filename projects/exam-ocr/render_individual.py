# -*- coding: utf-8 -*-
"""Render each unique scrambled char at high res with the exam font, one file per char."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "exam_font.ttf")
OUT_DIR = os.path.join(BASE, "char_imgs")
os.makedirs(OUT_DIR, exist_ok=True)

CHARS = "难成隔装也编心中力码互脂文估血头未盾件评民长凝课障塞达绝国阶释学剂想争活斯部同所发协础均介尿氨弹西十敏折瘤实"

font = ImageFont.truetype(FONT_PATH, 240)
for idx, ch in enumerate(CHARS):
    img = Image.new("RGB", (320, 320), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 30), ch, fill="black", font=font)
    img.save(os.path.join(OUT_DIR, "c%03d_%04x.png" % (idx, ord(ch))))
print("rendered", len(CHARS), "chars")