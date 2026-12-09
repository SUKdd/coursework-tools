# -*- coding: utf-8 -*-
"""Re-render specific chunks at 300px to confirm remaining unknowns."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "exam_font.ttf")
OUT = os.path.join(BASE, "line_imgs5")
os.makedirs(OUT, exist_ok=True)

MISS = {
    "17a": "功备得氨血盾优买设路释学残剂血想,",
    "09": "血利",
    "10": "血长",
    "06": "血桥头未血盾心力件脂评民长凝心课障也塞达绝",
}

for label, text in MISS.items():
    W = 60 + len(text) * 330 + 60
    img = Image.new("RGB", (W, 620), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 250), text, fill="black", font=ImageFont.truetype(FONT_PATH, 300))
    img.save(os.path.join(OUT, f"l{label}.png"))
print("done")