# -*- coding: utf-8 -*-
"""Extract the encrypted-font mapping table and write it to Markdown."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from fontTools.ttLib import TTFont

path = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\exam_font.ttf"
f = TTFont(path)
cmap = f.getBestCmap()  # cp -> glyphname
cp_of_glyph = {}
for cp, gname in cmap.items():
    cp_of_glyph.setdefault(gname, cp)

def gname_str(g):
    cp = cp_of_glyph.get(g)
    return chr(cp) if cp is not None else g

out = []
out.append("# 学堂在线加密字体码表 (exam_font.ttf)")
out.append("")
out.append("- 字体文件: `exam_font_78fcc97dd91d4e0ab3e6084d162ee0f0.ttf`")
out.append("- Unicode 码点 -> 字面字形: cmap 为恒等映射(0x4E00 -> uni4E00),混淆来自 **GSUB 查表**。")
out.append("- 页面显示时,浏览器对字体应用 GSUB 替换:输入字符=页面源代码文字,替换后字形=真正显示出来的字。")
out.append("- 因此解码规则: **页面上看到的神秘字形(chr) 通过本表替换为它代表的真实汉字**。")
out.append("")

gsub = f['GSUB'].table
rows = []           # (src_char, dst_char, feature_tag)
seen = set()

for ftr in gsub.FeatureList.FeatureRecord:
    tag = ftr.FeatureTag
    feat = ftr.Feature
    for li in feat.LookupListIndex:
        lookup = gsub.LookupList.Lookup[li]
        for st in lookup.SubTable:
            if lookup.LookupType == 1:
                mapping = getattr(st, 'mapping', None)
                if mapping:
                    for g_in, g_out in mapping.items():
                        a, b = gname_str(g_in), gname_str(g_out)
                        key = (a, b)
                        if a != b and key not in seen:
                            seen.add(key)
                            rows.append((a, b, tag))
                else:
                    cov = st.Coverage.glyphs
                    if hasattr(st, 'deltaGlyphID'):
                        go = f.getGlyphOrder()
                        for g in cov:
                            gi = f.getGlyphID(g)
                            g_out = go[gi + st.deltaGlyphID]
                            a, b = gname_str(g), gname_str(g_out)
                            key = (a, b)
                            if a != b and key not in seen:
                                seen.add(key)
                                rows.append((a, b, tag))
            elif lookup.LookupType == 2:
                for g_in, seq in zip(st.Coverage.glyphs, st.Sequence):
                    seq_glyphs = [gname_str(g) for g in seq.Sequence]
                    b = ''.join(seq_glyphs)
                    a = gname_str(g_in)
                    key = (a, b)
                    if a != b and key not in seen:
                        seen.add(key)
                        rows.append((a, b, tag))

rows.sort(key=lambda r: (r[2], ord(r[0][0]) if r[0] else 0))

out.append("## GSUB 替换规则")
out.append("")
out.append("| 源字形(页面源码字符) | 源码点 | 替换后(真实字形) | 目标码点 | 特性 |")
out.append("|---|---|---|---|---|")
for a, b, tag in rows:
    if len(a) == 1 and a.isprintable() and len(b) == 1:
        out.append(f"| {a} | U+{ord(a):04X} | {b} | U+{ord(b):04X} | {tag} |")
    elif len(a) == 1 and a.isprintable():
        out.append(f"| {a} | U+{ord(a):04X} | {b} (多字形) | - | {tag} |")

# Also dump the full glyph->unicode coverage so other AI can pair by outline
out.append("")
out.append("## 附:cmap 完整映射(前 200 项)")
out.append("")
out.append("| 码点 | 字符 | glyph |")
out.append("|---|---|---|")
for i, (cp, gname) in enumerate(sorted(cmap.items())):
    if i >= 200:
        out.append(f"| ... | (共 {len(cmap)} 项) | |")
        break
    out.append(f"| U+{cp:04X} | {chr(cp)} | {gname} |")

md = "\n".join(out)
dest = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\码表.md"
with open(dest, "w", encoding="utf-8") as fh:
    fh.write(md)
print("规则条数:", len(rows))
print("已写入:", dest)
# quick summary of non-identity rules count
print("非恒等替换中 单字->单字:", sum(1 for a,b,_ in rows if len(a)==1 and len(b)==1))
print("多对一/一对多:", sum(1 for a,b,_ in rows if len(a)!=1 or len(b)!=1))