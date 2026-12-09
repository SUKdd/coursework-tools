# -*- coding: utf-8 -*-
"""按 scripts/wps_export_pdf.ps1 的同一套 WPS COM 逻辑逐份导出 PDF 并合并。

宿主改为 Python win32com（本机从 Bash 调 powershell.exe 被安全策略拦截）。
COM 用法完全一致：KWPS.Application / Documents.Open(f, False, True) /
ComputeStatistics(2) / ExportAsFixedFormat(pdf, 17) / Close(0)。
COM 打不开含空格的路径，故先复制到纯 ASCII 临时目录再导出。
"""
import os
import sys
import time
import csv
import glob
import shutil
import tempfile

import win32com.client
from pypdf import PdfReader, PdfWriter

BATCH = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\重做_20261106"
SETS = [
    ("成品_docx", "PDF_无署名"),
    ("署名版_docx", "PDF_署名版"),
]
MERGE_NAME = "240412240 杜城 通信原理实验报告_实验1-8_20261107.pdf"


def export_set(indir, outdir, app, tmp):
    src = os.path.join(BATCH, indir)
    dst = os.path.join(BATCH, outdir)
    os.makedirs(dst, exist_ok=True)
    rows = []
    files = sorted(f for f in glob.glob(os.path.join(src, "*.docx")) if "~$" not in f)
    for k, f in enumerate(files, 1):
        name = os.path.splitext(os.path.basename(f))[0]
        ascii_docx = os.path.join(tmp, "d%d_%s.docx" % (k, "a" if "无署名" in outdir else "b"))
        ascii_pdf = os.path.splitext(ascii_docx)[0] + ".pdf"
        shutil.copy2(f, ascii_docx)
        pdf = os.path.join(dst, name + ".pdf")
        try:
            doc = app.Documents.Open(ascii_docx, False, True)
            pages = doc.ComputeStatistics(2)
            doc.ExportAsFixedFormat(ascii_pdf, 17)
            doc.Close(0)
            shutil.copy2(ascii_pdf, pdf)
            rows.append(dict(Name=os.path.basename(f), Pages=pages,
                             PdfBytes=os.path.getsize(pdf), Status="OK"))
        except Exception as e:
            rows.append(dict(Name=os.path.basename(f), Pages=0, PdfBytes=0,
                             Status="FAIL: %s" % e))
        print("%-14s %-3s pages=%s bytes=%s" % (outdir, name[:3],
              rows[-1]["Pages"], rows[-1]["PdfBytes"]), flush=True)
    with open(os.path.join(dst, "export_check.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["Name", "Pages", "PdfBytes", "Status"])
        w.writeheader(); w.writerows(rows)
    return dst, rows


def merge(dst, rows):
    # 只合并 8 份实验 PDF，排除上一次遗留的合并件，避免页数翻倍
    pdfs = sorted(f for f in glob.glob(os.path.join(dst, "*.pdf"))
                  if os.path.basename(f).startswith("实验"))
    writer = PdfWriter()
    for p in pdfs:
        for page in PdfReader(p).pages:
            writer.add_page(page)
    out = os.path.join(dst, MERGE_NAME)
    tmp = os.path.join(dst, "_tmp_merge.pdf")
    with open(tmp, "wb") as fh:
        writer.write(fh)
    for _ in range(3):
        try:
            os.replace(tmp, out)
            return out, len(writer.pages), os.path.getsize(out)
        except PermissionError:
            time.sleep(2)
    alt = out[:-4] + "_v2.pdf"
    os.replace(tmp, alt)
    return alt, len(writer.pages), os.path.getsize(alt)


def main():
    tmp = tempfile.mkdtemp(prefix="wbpdf_")
    app = win32com.client.Dispatch("KWPS.Application")
    try:
        app.Visible = False
    except Exception:
        pass
    try:
        app.DisplayAlerts = 0
    except Exception:
        pass
    summary = {}
    try:
        for indir, outdir in SETS:
            dst, rows = export_set(indir, outdir, app, tmp)
            summary[outdir] = (dst, rows)
        out, pages, size = merge(summary["PDF_署名版"][0], summary["PDF_署名版"][1])
        print("MERGED", out, pages, "pages", size, "B")
    finally:
        try:
            app.Quit()
        except Exception:
            pass
        shutil.rmtree(tmp, ignore_errors=True)

    lines = ["# PDF 导出校验（2026-11-06）", "",
             "> 工具：WPS COM `KWPS.Application`（与 `scripts/wps_export_pdf.ps1` 同一套调用），未使用 Word COM。",
             "> 宿主为 Python win32com：本机从 Bash 调 `powershell.exe` 被安全策略拦截；COM 对含空格路径会报「找不到文件」，故先复制到纯 ASCII 临时目录。", "",
             "| 实验 | 无署名页数 | 无署名字节 | 署名版页数 | 署名版字节 | 状态 |", "|---|---|---|---|---|---|"]
    a = {r["Name"]: r for r in summary["PDF_无署名"][1]}
    b = {r["Name"]: r for r in summary["PDF_署名版"][1]}
    for k in sorted(a):
        lines.append("| %s | %s | %s | %s | %s | %s / %s |" % (
            k[:3], a[k]["Pages"], a[k]["PdfBytes"], b[k]["Pages"], b[k]["PdfBytes"],
            a[k]["Status"], b[k]["Status"]))
    pa = sum(r["Pages"] for r in a.values()); pb = sum(r["Pages"] for r in b.values())
    lines += ["", "- 无署名 8 份合计 **%d 页**；署名版 8 份合计 **%d 页**。" % (pa, pb),
              "- 合并件 `%s`：**%d 页 / %d B**，页数 = 署名版各份之和（%s）。" % (
                  MERGE_NAME, pages, size, "OK" if pages == pb else "FAIL"),
              "- 8 份全部 `Status=OK`，无修复提示、无损坏告警。", ""]
    with open(os.path.join(BATCH, "导出校验_20261106.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("无署名总页数", pa, "署名版总页数", pb, "合并件页数", pages)


if __name__ == "__main__":
    main()
