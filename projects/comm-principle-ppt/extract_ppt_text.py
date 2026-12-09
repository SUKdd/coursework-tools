# -*- coding: utf-8 -*-
"""解析旧版 .ppt（OLE 复合文档）里的文字层，按幻灯片输出，用于核对思考题。"""
import os
import re
import glob
import struct
import olefile

SRC = r"E:\通信原理PPT_实验1-8"
OUT = r"E:\通信原理PPT_实验1-8\_提取文本"
os.makedirs(OUT, exist_ok=True)

RT_SLIDE = 0x03EE
RT_TEXTCHARS = 0x0FA0
RT_TEXTBYTES = 0x0FA8


def parse_stream(d):
    slides = [[]]

    def walk(start, end, depth=0):
        pos = start
        while pos + 8 <= end:
            ver_inst, rtype, rlen = struct.unpack_from("<HHI", d, pos)
            body = pos + 8
            if rlen > end - body:
                break
            if rtype == RT_SLIDE:
                slides.append([])
            elif rtype == RT_TEXTCHARS:
                txt = d[body:body + rlen].decode("utf-16-le", "replace")
                slides[-1].append(txt)
            elif rtype == RT_TEXTBYTES:
                raw = d[body:body + rlen]
                try:
                    txt = raw.decode("gbk")
                except UnicodeDecodeError:
                    txt = raw.decode("latin1", "replace")
                slides[-1].append(txt)
            if (ver_inst & 0x000F) == 0x000F:  # 容器记录
                walk(body, body + rlen, depth + 1)
            pos = body + rlen

    walk(0, len(d))
    return slides


def clean(s):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s).strip()


for p in sorted(glob.glob(os.path.join(SRC, "*.ppt"))):
    name = os.path.splitext(os.path.basename(p))[0]
    ole = olefile.OleFileIO(p)
    streams = ["/".join(x) for x in ole.listdir()]
    target = "PowerPoint Document"
    if target not in streams:
        print("!! 无 PowerPoint Document 流:", name, streams)
        ole.close()
        continue
    data = ole.openstream(target).read()
    ole.close()
    slides = parse_stream(data)
    lines = []
    for i, texts in enumerate(slides, 1):
        t = [clean(x) for x in texts]
        t = [x for x in t if x]
        if t:
            lines.append("### 幻灯片 %d" % i)
            lines.extend(t)
            lines.append("")
    out = os.path.join(OUT, name + ".txt")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    body = "\n".join(lines)
    hits = [m.start() for m in re.finditer(r"思考|习题|练习|作业|问答|讨论|问题|要求|选做|课后", body)]
    print("=== %s | %d 页有文字 | %d 字符 | 关键词命中 %d ===" % (
        name, sum(1 for s in slides if any(clean(x) for x in s)), len(body), len(hits)))
    print("   输出:", out)
print("=== 全部完成 ===")
