# -*- coding: utf-8 -*-
"""Analyze the XuetangX encrypted exam font: dump cmap subtables and GSUB rules."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from fontTools.ttLib import TTFont

path = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\hw4_decode\exam_font.ttf"
f = TTFont(path)

print("=== CMAP subtables ===")
cmap_table = f['cmap']
for sub in cmap_table.tables:
    print("subtable platform", sub.platformID, sub.platEncID, "format", sub.format)
    # quick sample
    items = list(sub.cmap.items())
    for k, v in items[:8]:
        print("  ", hex(k), chr(k), "->", v)
    print("   total", len(items))

print("\n=== GSUB ===")
if 'GSUB' in f:
    gsub = f['GSUB'].table
    print("script list:", [s.ScriptTag for s in gsub.ScriptList.ScriptRecord])
    for ftr in gsub.FeatureList.FeatureRecord:
        print("feature:", ftr.FeatureTag, "idx", ftr.FeatureIndex)
        feat = ftr.Feature
        for lookup_idx in feat.LookupListIndex:
            lookup = gsub.LookupList.Lookup[lookup_idx]
            print("  lookup", lookup_idx, "type", lookup.LookupType)
            for st in lookup.SubTable:
                if hasattr(st, 'Coverage'):
                    try:
                        cov = st.Coverage.glyphs
                    except Exception:
                        cov = None
                    submap = getattr(st, 'mapping', None)
                    if submap is not None:
                        print("    subt: coverage", len(submap), "mapping", list(submap.items())[:15])
                    else:
                        print("    subt: coverage", cov[:20] if cov else None)
else:
    print("no GSUB")

print("\n=== GDEF? ===", 'GDEF' in f)
# Also dump glyph count and first glyph names
print("glyph order count:", f.getGlyphOrder().__len__())