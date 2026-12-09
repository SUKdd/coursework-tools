# -*- coding: utf-8 -*-
"""Render every question/option line (scrambled text) with the exam font. Wide canvas, labels isolated."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "exam_font.ttf")
SYS_FONT = "C:/Windows/Fonts/msyh.ttc"

# (label, scrambled text)  -- label drawn ABOVE the text line so OCR separates them
LINES = [
    ("01", "难成隔装也编心中力码互脂文估（ ）"),
    ("02", "想折瘤装"),
    ("03", "除血瘤装"),
    ("04", "想血瘤装"),
    ("05", "想当瘤装"),
    ("06", "血桥头未血盾心力件脂评民长凝心课障也塞达绝（ ）心国阶。"),
    ("07", "血折"),
    ("08", "血想"),
    ("09", "血利"),
    ("10", "血长"),
    ("11", "释学残剂血想争活心码斯脂( )"),
    ("12", "民长凝心下建引绕纳心血世课障西诊"),
    ("13", "民长凝心下建引绕纳心购实航寸西母条"),
    ("14", "当救况软当塞误商心古商救"),
    ("15", "照认亚万心依变"),
    ("16", "部同所发协础心脂( )。"),
    ("17", "功备得氨血盾优买设路释学残剂血想,油西曲格且衔究心即消。"),
    ("18", "功备得氨血盾优买格且衔究心即消,油西曲格且信备心领率。"),
    ("19", "故则括经血盾优买格且即李心方积,油西曲格且即李心领率。"),
    ("20", "故则括经血盾优买格且即李心方积,结优买格且即李心领率。"),
    ("21", "血长均民长凝介件也想凝均尿氨血桥头未血盾弹,部同所发西协础心脂( )。"),
    ("22", "衔究略、部李备弹,国阶血想故即故击"),
    ("23", "衔究略、部李备弹,国阶血想约衔究心即李觉也塞"),
    ("24", "真时国阶心界相优买格且即李心领率"),
    ("25", "块衔究即估本就即消弹,血桥构估班做但里"),
    ("26", "十敏脂血折装也瘤装?"),
    ("27", "释学残剂血想争活码斯?"),
    ("28", "实谓血涡氨瘤装?"),
]

enc_font = ImageFont.truetype(FONT_PATH, 150)
sys_font = ImageFont.truetype(SYS_FONT, 60)

W = 3400
ROW_H = 300
H = ROW_H * len(LINES) + 20
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

for i, (label, text) in enumerate(LINES):
    y = 10 + i * ROW_H
    d.text((20, y), label, fill=(120, 120, 255), font=sys_font)
    d.text((20, y + 100), text, fill="black", font=enc_font)
    d.line([(0, y + ROW_H - 6), (W, y + ROW_H - 6)], fill="lightgray")

out = os.path.join(BASE, "questions_lines.png")
img.save(out)
print("saved", out, img.size)