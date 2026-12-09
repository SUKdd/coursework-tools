# -*- coding: utf-8 -*-
"""Re-render the lines that OCR failed to read, at huge size for per-line OCR."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "exam_font.ttf")
OUT = os.path.join(BASE, "line_imgs2")
os.makedirs(OUT, exist_ok=True)

# (label, scrambled text) -- only the ones OCR missed or truncated
MISS = [
    ("02", "想折瘤装"),
    ("03", "除血瘤装"),
    ("04", "想血瘤装"),
    ("05", "想当瘤装"),
    ("07", "血折"),
    ("08", "血想"),
    ("09", "血利"),
    ("10", "血长"),
    ("11", "释学残剂血想争活心码斯脂( )"),
    ("15", "照认亚万心依变"),
    ("17", "功备得氨血盾优买设路释学残剂血想,油西曲格且衔究心即消。"),
    ("25", "块衔究即估本就即消弹,血桥构估班做但里"),
    ("27", "释学残剂血想争活码斯?"),
    ("28", "实谓血涡氨瘤装?"),
]

enc_font = ImageFont.truetype(FONT_PATH, 260)
sys_font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 90)

for label, text in MISS:
    W = 60 + len(text) * 300 + 60
    img = Image.new("RGB", (W, 520), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 20), "L" + label, fill=(150, 150, 255), font=sys_font)
    d.text((30, 200), text, fill="black", font=enc_font)
    img.save(os.path.join(OUT, f"l{label}.png"))
print("done", len(MISS))