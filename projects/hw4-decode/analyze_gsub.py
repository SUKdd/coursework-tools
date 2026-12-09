# -*- coding: utf-8 -*-
"""Dump GSUB substitution rules to recover the char->visual-char mapping."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from fontTools.ttLib import TTFont

path = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\exam_font.ttf"
f = TTFont(path)
cmap = f.getBestCmap()  # glyphname -> cp? No: cmap maps cp -> glyphname
cp_of_glyph = {}
for cp, gname in cmap.items():
    cp_of_glyph.setdefault(gname, cp)

def gname_to_char(g):
    cp = cp_of_glyph.get(g)
    if cp is None:
        return g
    return chr(cp)

print("=== GSUB lookup subtables ===")
gsub = f['GSUB'].table
for fi, ftr in enumerate(gsub.FeatureList.FeatureRecord):
    tag = ftr.FeatureTag
    feat = ftr.Feature
    print("\nFeature", tag, "idx", fi, "lookups", list(feat.LookupListIndex))
    for li in feat.LookupListIndex:
        lookup = gsub.LookupList.Lookup[li]
        print("  Lookup", li, "type", lookup.LookupType, "flag", lookup.LookupFlag)
        for st in lookup.SubTable:
            tname = type(st).__name__
            if lookup.LookupType == 1:  # SingleSubst
                mapping = getattr(st, 'mapping', None)
                if mapping:
                    for g_in, g_out in list(mapping.items())[:40]:
                        print("    SINGLE", gname_to_char(g_in), "->", gname_to_char(g_out))
                    if len(mapping) > 40:
                        print("    ... total", len(mapping))
                else:
                    # format 1: delta
                    cov = st.Coverage.glyphs
                    if hasattr(st, 'deltaGlyphID'):
                        for g in cov[:40]:
                            print("    SINGLE-delta", gname_to_char(g), "->", gname_to_char(f.getGlyphOrder()[f.getGlyphID(g)+st.deltaGlyphID]))
            elif lookup.LookupType == 2:  # MultipleSubst
                for g_in, seq in zip(st.Coverage.glyphs, st.Sequence):
                    print("    MULTI", gname_to_char(g_in), "->", [gname_to_char(g) for g in seq.Sequence])
            elif lookup.LookupType == 4:  # LigatureSubst
                for g_in, lig in zip(st.Coverage.glyphs, st.LigatureSet.Ligature):
                    print("    LIGA", gname_to_char(g_in), "+", [gname_to_char(c) for c in lig.Component], "->", gname_to_char(lig.LigGlyph))
            elif lookup.LookupType == 6:  # ChainContext
                print("    CHAIN subt present")
            else:
                print("    subt type", tname)

print("\n=== glyph order sample ===")
go = f.getGlyphOrder()
print("first 30:", [g for g in go[:30]])
print("count:", len(go))