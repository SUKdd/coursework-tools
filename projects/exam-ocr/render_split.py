# -*- coding: utf-8 -*-
"""Split long lines into 2 chunks each and render at 260px for OCR."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "exam_font.ttf")
OUT = os.path.join(BASE, "line_imgs4")
os.makedirs(OUT, exist_ok=True)

LINES = {
    # Q2 stem (tail was truncated before): 电桥测量电路的作用是把传感器的参数变化转为（ ）的输出。
    "06": ["血桥头未血盾心力件脂评民长凝心课障也塞达绝", "（ ）心国阶。"],
    # Q4 option A: likely 差动整流电路可以判断位移的大小,但不能判断运动的方向
    "17": ["功备得氨血盾优买设路释学残剂血想,", "油西曲格且衔究心即消。"],
    # Q5 option D confirmation
    "25": ["块衔究即估本就即消弹,", "血桥构估班做但里"],
    # Q7 stem confirmation: 零点残余电压产生的原因?
    "27": ["释学残剂血想争活码斯?"],
    # Q8 stem confirmation: 何谓电涡流效应?
    "28": ["实谓血涡氨瘤装?"],
}

f = ImageFont.truetype(FONT_PATH, 260)
for label, chunks in LINES.items():
    for i, text in enumerate(chunks):
        W = 60 + len(text) * 300 + 60
        img = Image.new("RGB", (W, 520), "white")
        d = ImageDraw.Draw(img)
        d.text((30, 200), text, fill="black", font=f)
        img.save(os.path.join(OUT, f"l{label}_{i}.png"))
print("done")