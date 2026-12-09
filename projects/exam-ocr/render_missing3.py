# -*- coding: utf-8 -*-
"""Re-render the 3 still-failing lines at a smaller size for OCR."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "exam_font.ttf")
OUT = os.path.join(BASE, "line_imgs3")
os.makedirs(OUT, exist_ok=True)

MISS = [
    ("05", "想当瘤装"),
    ("10", "血长"),
    ("17", "功备得氨血盾优买设路释学残剂血想,油西曲格且衔究心即消。"),
]

for label, text in MISS:
    W = 60 + len(text) * 170 + 60
    img = Image.new("RGB", (W, 360), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 90), text, fill="black", font=ImageFont.truetype(FONT_PATH, 150))
    img.save(os.path.join(OUT, f"l{label}.png"))
print("done", len(MISS))