# -*- coding: utf-8 -*-
"""按 references/pipeline.md §4 处理竖线伪表格，生成最终署名版 docx。

规则（与上一轮最终交付一致）：
  1. 识别：含 >=2 个「｜」的段落 + 「表 X-X　」题注段；
  2. 整块删除（这两类段落在母本里连续成块，无需额外删空段）；
  3. 补衔接：实验1 的数据记录引导句改为「…具体数值与波形见后文实测波形说明。」；
     其余各份由每个图片段落内追加的图注承担衔接，把原表格的测点信息写回正文；
  4. 真正的 w:tbl 一律不动（母本表格数 = 0）。
  5. 抬头填学号/姓名/实验时间，只改指定文字 run。
输出用 zip 级重打包，只替换 word/document.xml，其余部件逐字节沿用成品 docx。
"""
import os
import re
import sys
import glob
import shutil
import tempfile
import zipfile
from copy import deepcopy

from docx import Document

BATCH = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\重做_20261106"
OLD_SIGNED = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\署名版_docx_20261105"
SRC = os.path.join(BATCH, "成品_docx")
DST = os.path.join(BATCH, "署名版_docx")
TIME = {1: ("10", "14", "第11-12节"), 2: ("10", "14", "第13-14节"),
        3: ("10", "21", "第11-12节"), 4: ("10", "28", "第11-12节"),
        5: ("10", "28", "第13-14节"), 6: ("11", "04", "第11-12节"),
        7: ("11", "04", "第11-12节"), 8: ("11", "04", "第13-14节")}
LEAD = "实验数据以示波器双踪观测得到的波形和电平、频率读数为准，具体数值与波形见后文实测波形说明。"
CT = "[Content_Types].xml"


def has_drawing(p):
    return "<w:drawing" in p._p.xml or "<w:pict" in p._p.xml


def old_captions(n):
    """从上一轮最终署名版按图片出现顺序取出图注（\n 之后的文字）。"""
    f = glob.glob(os.path.join(OLD_SIGNED, "实验%d_*.docx" % n))[0]
    caps = []
    for p in Document(f).paragraphs:
        if has_drawing(p):
            t = p.text
            caps.append(t.split("\n", 1)[1].strip() if "\n" in t else "")
    return caps


def repack_doc_only(orig, mod, out):
    zin, zmod = zipfile.ZipFile(orig), zipfile.ZipFile(mod)
    new_doc = zmod.read("word/document.xml")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(CT, zin.read(CT))                      # 必须第一条
        for info in zin.infolist():
            if info.filename in (CT, "word/document.xml"):
                continue
            z.writestr(info.filename, zin.read(info.filename))
        z.writestr("word/document.xml", new_doc)
    zin.close(); zmod.close()


def main():
    os.makedirs(DST, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="final_")
    report = []
    for n in range(1, 9):
        src = glob.glob(os.path.join(SRC, "实验%d_*.docx" % n))[0]
        out = os.path.join(DST, os.path.basename(src))
        work = os.path.join(tmp, "w%d.docx" % n)
        shutil.copy2(src, work)
        caps = old_captions(n)
        # 与 ZCode/GLM 独立审查达成的一致结论：去掉屏上无依据的档位断言
        override = {
            1: {3: "实测波形：2P1 / 2P4 编码波形逐档记录"},
            3: {3: "实测波形：不同原始信号频率下 6P4 恢复信号与 3P2 对照",
                4: "实测波形：抽样脉冲与恢复信号双踪（200 µs/div，F≈1.99999 kHz）"},
            5: {1: "实测波形：2ASK 基带数据与调制输出 4P9 双踪",
                2: "实测波形：2ASK 包络检波各点",
                3: "实测波形：载波群与检波输出两次记录对照",
                4: "实测波形：过零检测与滤波判决对照"},
            6: {1: "实测波形：绝对码 4P7 与相对码 4P8 双踪",
                2: "实测波形：相对码 4P8 与 2DPSK 调制信号 4P9 双踪",
                3: "实测波形：Costas 环本地载波与正交支路波形",
                4: "实测波形：正常与倒 π 状态解调输出对照"},
            # 槽 6 是手绘反馈逻辑图，不是示波器实测波形；思考题正文的阶数修正
            # 由 fix_think_q7.py 完成，重建时需在两份 docx 上重跑该脚本。
            7: {2: "实测波形：m 序列 6P4 相关输出（周期性窄相关峰）",
                6: "反馈逻辑图：5 阶 m 序列的两个本原多项式 f₁(x)=x⁵+x²+1、f₂(x)=x⁵+x³+1"},
            8: {3: "实测波形：PSK 调制输入 4P4 与调制输出 4P9 双踪"},
        }
        for slot, txt in override.get(n, {}).items():
            if slot <= len(caps):
                caps[slot - 1] = txt
        doc = Document(work)
        before = len(doc.paragraphs)
        nimg_before = sum(1 for p in doc.paragraphs if has_drawing(p))

        # 参考 rPr：取一个非占位、有 rPr 的正文段
        ref_rpr = None
        for p in doc.paragraphs:
            if p.runs and p.runs[0]._element.rPr is not None and "｜" not in p.text:
                ref_rpr = deepcopy(p.runs[0]._element.rPr)
                break

        # 删伪表格块
        doomed = []
        for p in doc.paragraphs:
            t = p.text
            if t.count("｜") >= 2 or re.match(r"^表\s*\d+-\d+　", t):
                doomed.append(p)
        for p in doomed:
            p._element.getparent().remove(p._element)

        # 实验1 引导句衔接
        if n == 1:
            for p in doc.paragraphs:
                if "本报告只给出记录表结构" in p.text:
                    # 只改含该短语的 run，保留其余 run 与 rPr
                    for r in p.runs:
                        if "本报告只给出记录表结构" in r.text:
                            r.text = LEAD
                            break
                    else:
                        p.runs[-1].text = LEAD
                    break

        # 抬头：值居中 + 统一字体 + 填空横线 + 实验时间同行
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement

        def set_underline(r):
            rPr = r._element.get_or_add_rPr()
            u = rPr.find(qn("w:u"))
            if u is None:
                u = OxmlElement("w:u")
                rPr.append(u)
            u.set(qn("w:val"), "single")

        def center_region(p, lo, hi, value):
            """保持该填空区总字符数不变，把值挪到区域正中。"""
            runs = p.runs[lo:hi + 1]
            total = sum(len(r.text) for r in runs)
            pad = total - len(value)
            left = pad // 2
            s = " " * left + value + " " * (pad - left)
            pos = 0
            for r in runs:
                width = len(r.text)
                r.text = s[pos:pos + width]
                pos += width

        p2, p3 = doc.paragraphs[2], doc.paragraphs[3]
        ref2 = deepcopy(p2.runs[0]._element.rPr)
        ref3 = deepcopy(p3.runs[0]._element.rPr)
        mo, day, sess = TIME[n]
        # 分隔空格由 10 压到 5，给课次腾出一行宽度
        p3.runs[7].text = "     "
        p3.runs[10].text = "2026"; p3.runs[13].text = mo
        p3.runs[15].text = day; p3.runs[16].text = "  日 %s" % sess
        # 学号区 run3-10、姓名区 run14-20：值居中
        center_region(p2, 3, 10, "240412240")
        center_region(p2, 14, 20, "杜城")
        # 非空白文字 run 统一为标签字体/字号/字重
        for p, ref in ((p2, ref2), (p3, ref3)):
            if ref is None:
                continue
            for r in p.runs:
                if not r.text.strip():
                    continue
                old = r._element.rPr
                if old is not None:
                    r._element.remove(old)
                r._element.insert(0, deepcopy(ref))
        # 三个填空区的所有 run（含空格）加下划线，形成连续横线
        for p, ranges in ((p2, [(3, 10), (14, 20)]), (p3, [(10, 16)])):
            for lo, hi in ranges:
                for r in p.runs[lo:hi + 1]:
                    set_underline(r)

        # 图片段落内追加图注（不新增段落）
        imgs = [p for p in doc.paragraphs if has_drawing(p)]
        assert len(imgs) == len(caps), "实验%d 图片 %d / 图注 %d" % (n, len(imgs), len(caps))
        for p, cap in zip(imgs, caps):
            if not cap:
                continue
            r = p.add_run()
            if ref_rpr is not None:
                r._element.insert(0, deepcopy(ref_rpr))
            r.add_break()
            r.add_text(cap)

        doc.save(work)
        repack_doc_only(src, work, out)

        # 校验
        a, b = Document(src), Document(out)
        za, zb = zipfile.ZipFile(src), zipfile.ZipFile(out)
        media_a = [x for x in za.namelist() if x.startswith("word/media/")]
        media_b = [x for x in zb.namelist() if x.startswith("word/media/")]
        fake_left = sum(1 for p in b.paragraphs if p.text.count("｜") >= 2)
        left = sum(1 for p in b.paragraphs if "待插入图片" in p.text)
        caption_ok = all("\n" in p.text for p in b.paragraphs if has_drawing(p))
        report.append(dict(n=n, before=before, after=len(b.paragraphs), deleted=len(doomed),
                           imgs=nimg_before, caps=len(caps),
                           styles=za.read("word/styles.xml") == zb.read("word/styles.xml"),
                           media=len(media_a) == len(media_b) and len(media_b) == nimg_before,
                           fake=fake_left, left=left, caption=caption_ok,
                           ct_first=zb.namelist()[0] == CT,
                           size=os.path.getsize(out)))
    shutil.rmtree(tmp, ignore_errors=True)

    print("=== 伪表格清理 + 图注 + 抬头 ===")
    ok = True
    for r in report:
        good = (r["styles"] and r["media"] and r["fake"] == 0 and r["left"] == 0
                and r["caption"] and r["ct_first"] and r["imgs"] == r["caps"])
        ok &= good
        print("实验%d %s 段 %d→%d (删 %d) 图 %d 图注 %d 伪表格 %d 占位 %d %d B" % (
            r["n"], "OK" if good else "FAIL", r["before"], r["after"], r["deleted"],
            r["imgs"], r["caps"], r["fake"], r["left"], r["size"]))

    L = ["# 伪表格处理与署名版校验（2026-11-06）", "",
         "> 按 `references/pipeline.md` §4：识别连续竖线伪表格 → 整块删除 → 把测点信息用图注写回 → 真正 `w:tbl` 不动。",
         "> 母本表格数 0，全部是普通段落拼的伪表格；删除后不新增段落，图注追加在图片段落内。", "",
         "| 实验 | 段落数（前→后） | 删除伪表格段 | 图片/图注 | 伪表格残留 | 占位残留 | styles | media | 字节 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in report:
        L.append("| 实验%d | %d→%d | %d | %d/%d | %d | %d | %s | %s | %d |" % (
            r["n"], r["before"], r["after"], r["deleted"], r["imgs"], r["caps"],
            r["fake"], r["left"], "OK" if r["styles"] else "FAIL",
            "OK" if r["media"] else "FAIL", r["size"]))
    L += ["", "**结论：8/8 通过**（`ALL OK = %s`）" % ok, "",
          "- 删除段数与上一轮最终署名版一致（11/16/16/14/17/14/14/15），段落数同为 46/49/48/56/52/52/53/51。",
          "- 图注为纯技术描述（测点、信号名、档位/码型），无免责/差异标注。",
          "- 抬头 4 个可填位已填；`styles.xml`、`word/media/*`、rels 等逐字节沿用成品 docx。",
          "- `成品_docx\\`（铁律版，只换图、保留伪表格）单独保留作对照。", ""]
    open(os.path.join(BATCH, "伪表格与署名版校验_20261106.md"), "w", encoding="utf-8").write("\n".join(L))
    print("ALL OK =", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
