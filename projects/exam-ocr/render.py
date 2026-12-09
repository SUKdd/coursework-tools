# -*- coding: utf-8 -*-
"""Render encrypted-font characters with the exam font to reveal real glyphs."""
import os
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exam_font.ttf")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chars")
os.makedirs(OUT_DIR, exist_ok=True)

# 54 unique scrambled chars from the homework (DOM text)
CHARS = "难成隔装也编心中力码互脂文估血头未盾件评民长凝课障塞达绝国阶释学剂想争活斯部同所发协础均介尿氨弹西十敏折瘤实"

# Also render each char against the system font (Microsoft YaHei) as a "plain" reference
SYSTEM_FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
]

def find_system_font():
    for p in SYSTEM_FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    return None

def render_grid():
    cell = 140
    cols = 10
    rows = (len(CHARS) + cols - 1) // cols
    W = cols * cell
    H = rows * cell + 40
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(FONT_PATH, 96)
    except Exception as e:
        print("font load error:", e)
        return
    # header
    draw.text((10, 5), "Encrypted font grid (glyphs as drawn by exam_font.ttf)", fill="red", font=ImageFont.truetype(find_system_font() or FONT_PATH, 22) if find_system_font() else ImageFont.load_default())
    for idx, ch in enumerate(CHARS):
        r, c = divmod(idx, cols)
        x = c * cell + 10
        y = r * cell + 40 + 10
        # draw index
        try:
            draw.text((x, y - 22), str(idx), fill="blue", font=ImageFont.truetype(find_system_font() or FONT_PATH, 18) if find_system_font() else ImageFont.load_default())
        except Exception:
            pass
        # draw char with encrypted font
        draw.text((x, y), ch, fill="black", font=font)
        draw.rectangle([c * cell, r * cell + 40, (c + 1) * cell, (r + 1) * cell + 40], outline="gray")
    img.save(os.path.join(OUT_DIR, "grid_encrypted.png"))
    print("saved grid_encrypted.png", img.size)

    # Also a plain reference grid using system font
    sf = find_system_font()
    if sf:
        img2 = Image.new("RGB", (W, H), "white")
        d2 = ImageDraw.Draw(img2)
        f2 = ImageFont.truetype(sf, 96)
        d2.text((10, 5), "Plain reference (system font)", fill="red", font=ImageFont.truetype(sf, 22))
        for idx, ch in enumerate(CHARS):
            r, c = divmod(idx, cols)
            x = c * cell + 10
            y = r * cell + 40 + 10
            d2.text((x, y - 22), str(idx), fill="blue", font=ImageFont.truetype(sf, 18))
            d2.text((x, y), ch, fill="black", font=f2)
            d2.rectangle([c * cell, r * cell + 40, (c + 1) * cell, (r + 1) * cell + 40], outline="gray")
        img2.save(os.path.join(OUT_DIR, "grid_plain.png"))
        print("saved grid_plain.png", img2.size)

    # Per-char crop files for OCR
    fs = find_system_font()
    for idx, ch in enumerate(CHARS):
        cell_img = Image.new("RGB", (150, 160), "white")
        cd = ImageDraw.Draw(cell_img)
        cd.text((10, 20), str(idx), fill="blue", font=ImageFont.truetype(fs or FONT_PATH, 16) if fs else ImageFont.load_default())
        cd.text((15, 40), ch, fill="black", font=font)
        cell_img.save(os.path.join(OUT_DIR, "c%03d_%s.png" % (idx, ch)))

if __name__ == "__main__":
    render_grid()