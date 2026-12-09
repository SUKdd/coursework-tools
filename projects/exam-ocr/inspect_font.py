# -*- coding: utf-8 -*-
"""Inspect the exam_font.ttf cmap: map every codepoint the font covers to its glyph name."""
import os
from fontTools.ttLib import TTFont

BASE = os.path.dirname(os.path.abspath(__file__))
font = TTFont(os.path.join(BASE, "exam_font.ttf"), fontNumber=0)
cmap = font.getBestCmap()
print("total cmap entries:", len(cmap))

# All codepoints the font maps
cps = sorted(cmap.keys())
print("first 20 codepoints:", [hex(c) for c in cps[:20]])

# Glyph names
glyph_order = font.getGlyphOrder()
print("glyph count:", len(glyph_order))
print("first 30 glyphs:", glyph_order[:30])

# Show the mapping for OUR scrambled chars
OUR = "难成隔装也编心中力码互脂文估血头未盾件评民长凝课障塞达绝国阶释学剂想争活斯部同所发协础均介尿氨弹西十敏折瘤实"
print("\nour chars cmap:")
for ch in OUR:
    cp = ord(ch)
    g = cmap.get(cp, None)
    print(f"U+{cp:04X} {ch} -> glyph {g}")

# Check post table names for hints
post = font["post"]
print("\npost format:", post.formatType)
# Get glyph name for each of our chars
print("\nglyph name table for our chars:")
for ch in OUR:
    cp = ord(ch)
    g = cmap.get(cp, None)
    if g:
        name = post.getGlyphName(g) if hasattr(post, 'getGlyphName') else g
        print(f"{ch}(U+{cp:04X}) -> {g!r} name={name!r}")