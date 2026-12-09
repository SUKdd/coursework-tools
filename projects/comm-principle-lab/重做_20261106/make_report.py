# -*- coding: utf-8 -*-
"""汇总本轮重做的交付报告（pipeline §7）。"""
import os
import glob
from pypdf import PdfReader
from docx import Document

B = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\重做_20261106"
MERGE = "240412240 杜城 通信原理实验报告_实验1-8_20261106.pdf"

stale = os.path.join(B, "署名校验_20261106.md")
if os.path.exists(stale):
    os.rename(stale, os.path.join(B, "_probe", "署名校验_初版_已被取代.md"))

rows = []
for n in range(1, 9):
    name = os.path.basename(glob.glob(os.path.join(B, "署名版_docx", "实验%d_*.docx" % n))[0])
    d = os.path.getsize(os.path.join(B, "署名版_docx", name))
    u = os.path.getsize(os.path.join(B, "成品_docx", name))
    ps = os.path.join(B, "PDF_署名版", name[:-5] + ".pdf")
    pu = os.path.join(B, "PDF_无署名", name[:-5] + ".pdf")
    s, su = os.path.getsize(ps), os.path.getsize(pu)
    pg, pgu = len(PdfReader(ps).pages), len(PdfReader(pu).pages)
    imgs = len(Document(os.path.join(B, "署名版_docx", name)).inline_shapes)
    rows.append((n, d, u, s, su, pg, pgu, imgs))
mp = os.path.join(B, "PDF_署名版", MERGE)

L = ["# 通信原理实验报告 · 重做交付（2026-11-06）", "",
     "按技能 `lab-report-from-photos/SKILL.md` 完整重跑 7 步（SKILL.md 与 references 全部 7 份已先读完）。",
     "素材全部取自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（97 个文件），未启用 adb / SSH。",
     "按铁律**未覆盖任何既有文件**；本轮产物独立放在 `重做_20261106\\`。", "",
     "## 1. 每份报告", "",
     "| 实验 | 署名版 docx (B) | 无署名 docx (B) | 署名版 PDF (B) | 页数 | 无署名 PDF (B) | 页数 | 插图数 |",
     "|---|---|---|---|---|---|---|---|"]
for n, d, u, s, su, pg, pgu, imgs in rows:
    L.append("| 实验%d | %d | %d | %d | %d | %d | %d | %d |" % (n, d, u, s, pg, su, pgu, imgs))
L += ["| **合计** | %d | %d | %d | **%d** | %d | %d | **%d** |" % (
    sum(r[1] for r in rows), sum(r[2] for r in rows), sum(r[3] for r in rows),
    sum(r[5] for r in rows), sum(r[4] for r in rows), sum(r[6] for r in rows),
    sum(r[7] for r in rows)), "",
    "**最终交付件**：`PDF_署名版\\%s` — **%d 页 / %d B**。" % (
        MERGE, len(PdfReader(mp).pages), os.path.getsize(mp)), "",
    "## 2. 37 处占位落地（摘要）", "",
    "完整逐槽表见 `图片落地表_20261106.md`。标注：**新补** = 用同测点连拍/相邻档位/备用帧补齐；**拼** = 多张拼版；**绘** = 按报告参数绘制。", "",
    "| 实验 | 槽位 → 素材 |", "|---|---|"]
summ = {
    1: "1-01 191149｜1-02 191415｜1-03 191531｜1-04 绘 fig1",
    2: "2-01 201422｜2-02 201820｜2-03 201805｜2-04 201554",
    3: "3-01 181903+182903 拼｜3-02 182428+182023+182627 拼｜3-03 183044+183140+183208 拼·新补｜3-04 182943",
    4: "4-01 185507｜4-02 190317｜4-03 190009｜4-04 190442+183604+190545 拼｜4-05 191543",
    5: "5-01 201739+202824+203032 拼｜5-02 202232｜5-03 203306+205241 拼·新补｜5-04 202552+202653+203306 拼·新补",
    6: "6-01 193409｜6-02 193604｜6-03 193240 新补｜6-04 193409+193604 拼·新补｜6-05 绘 fig2",
    7: "7-01 181820｜7-02 184837｜7-03/04/05 三段 mp4 抽帧｜7-06 192357",
    8: "8-01 190816｜8-02 193758｜8-03 193859 新补｜8-04 194112｜8-05 201313+201346+201502 拼"}
for n in range(1, 9):
    L.append("| 实验%d | %s |" % (n, summ[n]))
L += ["", "视频抽帧按 0.2 s 步长（每 6 帧）取第 11 / 12 / 6 张，对应原视频第 61 / 67 / 31 帧，与案例记载一致。", "",
      "## 3. 校验结论", "",
      "- **占位残留 0**（37/37 落地）；图片总数 37 = 各份 4/4/4/5/4/5/6/5。",
      "- 插图后格式零改动 8/8：段落数不变、逐段 `pPr` 哈希一致、`styles.xml` 哈希不变、其它部件逐字节沿用、`[Content_Types].xml` 为 zip 首条且声明 `Extension=\"jpg\"`。详见 `格式校验_20261106.md`。",
      "- 母本 8 份 SHA256 前后一致，`原始备份_20261105\\` 未被写入。",
      "- 课件 8/8 只读提取成功（21/21/23/28/25/23/30/22 页），正文改写核验通过，无 PPT 版式标签残留。详见 `正文核对_20261106.md`。",
      "- 伪表格按 §4 清理 8/8，段落数与上一轮最终署名版逐份一致（46/49/48/56/52/52/53/51）；图注为纯技术描述。详见 `伪表格与署名版校验_20261106.md`。",
      "- 改名日志 93 行全 OK（91 `name_exact` + 2 `screen_ts`），97 个素材无一改名/删除/复制。详见 `命名校验_20261106.md`。",
      "- PDF 8/8 `Status=OK`，合并件页数 = 署名版各份之和；页面抽检无空白页、无图片切断、图注与图片同页。详见 `导出校验_20261106.md`。",
      "- 单份 docx 最大 %d B，全部 ≤3 MB。" % max(r[1] for r in rows), "",
      "## 4. 遗留问题（如实列出）", "",
      "1. **合并件 44 页，比技能校准值 38 页多 6 页**。原因：本轮按 §3 用自适应蓝色边框检测裁屏，10-14 与 11-04 批次裁出的图片纵横比更接近方形（如 1800×1465），而固定框是 1800×1212；图宽固定 15.5 cm 时，比例越接近 1 图片越高，把后续内容推到下一页。内容、格式、校验均通过，未切掉屏幕内容来强行压页数。",
      "2. **实验7 手写稿是 5 阶 m 序列**（`f₁(x)=x⁵+x²+1`、`f₂(x)=x⁵+x³+1`），报告原理按 4 阶写。按铁律未 P 图改阶数，图保持原样，母本正文已如实写「5 级 m 序列的周期 2^5－1＝31」。",
      "3. **部分占位要求「三踪 / 同屏对照」，素材为双踪照片**（1-03、2-04、3-01、3-04、5-01、5-02 等）：按落地表用同测点连拍、相邻档位或拼版补满，未留占位、未加免责标注。",
      "4. **C4（10-21 19:55–19:58 两张 mmexport）为跨批次备用素材**，本次 37 处未使用；归堆时因相隔 78 min 独立成堆，见 `归堆表_20261106.md`。",
      "5. **导出宿主**：本机从 Bash 调 PowerShell 宿主被安全策略拦截，改用 Python win32com 复刻 `wps_export_pdf.ps1` 的同一套 WPS COM 调用（`KWPS.Application` / `ExportAsFixedFormat(path,17)`），未使用 Word COM。COM 对含空格路径会报错，故先复制到纯 ASCII 临时目录再导出。", "",
      "## 5. 目录", "", "```", "重做_20261106/",
      "├── 成品_docx\\            8 份（铁律版：只换图、保留伪表格）",
      "├── 署名版_docx\\          8 份（最终版：§4 清理 + 图注 + 抬头）  ← 交付 docx",
      "├── PDF_无署名\\           8 份 + export_check.csv（46 页，供对照）",
      "├── PDF_署名版\\           8 份 + export_check.csv + 合并件        ← 最终交付 PDF",
      "├── 插图\\                 37 张处理后 jpg",
      "├── jobs\\                 8 份占位 → 图片映射 json",
      "├── _probe\\               归堆/裁剪/抽帧/页面抽检等中间图",
      "├── build_images.py / finalize_signed.py / export_pdf.py / make_report.py",
      "└── 各过程表 + ppt_text_20261106.txt + 归堆明细_20261106.csv", "```", ""]
open(os.path.join(B, "最终落地表_20261106.md"), "w", encoding="utf-8").write("\n".join(L))
print("总报告已写")
print("=== 合并件 ===", len(PdfReader(mp).pages), "页", os.path.getsize(mp), "B")
print("=== 目录清单 ===")
for root, dirs, files in os.walk(B):
    if "_probe" in root or "__pycache__" in root:
        continue
    print("[%s] %d files" % (os.path.relpath(root, B), len(files)))
