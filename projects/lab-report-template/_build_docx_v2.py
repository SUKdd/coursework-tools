# -*- coding: utf-8 -*-
"""按照片 1:1 复原：第1页 实验报告首页（校徽+信息表+六节标题），第2页 评价页。A4 纵向。"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL, WD_ROW_HEIGHT_RULE
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(BASE, "assets", "logo_blue.png")
NAME_IMG = os.path.join(BASE, "assets", "schoolname_blue.jpg")
OUT = os.path.join(BASE, "长春理工大学实验报告_原样复原_杜城.docx")

STUDENT = "杜城"
SID = "240412240"
CLASS_NAME = "2404122"
COLLEGE = "电子信息工程学院"

TEXT_W = 19.0  # 左右页边距各 1.0cm，A4 21cm
TEXT_H = 29.7 - 0.8 - 1.7  # 27.2cm


def add_run(p, text, size=12, cn="宋体", ascii_="Times New Roman", bold=False):
    r = p.add_run(text)
    r.font.name = ascii_
    r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), cn)
    r.font.size = Pt(size)
    r.font.bold = bold
    return r


def set_tbl_borders(table, sz=4, inside=True):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    edges = ["top", "left", "bottom", "right"]
    if inside:
        edges += ["insideH", "insideV"]
    for edge in edges:
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        b.append(e)
    tblPr.insert_element_before(b, "w:shd", "w:tblLayout", "w:tblCellMar",
                                "w:tblLook", "w:tblCaption", "w:tblDescription")


def set_only_horizontal(table, sz=4):
    """只保留内部横线，外框交给页面边框。"""
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right"]:
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "nil")
        b.append(e)
    e = OxmlElement("w:insideH")
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0")
    e.set(qn("w:color"), "000000")
    b.append(e)
    e = OxmlElement("w:insideV")
    e.set(qn("w:val"), "nil")
    b.append(e)
    tblPr.insert_element_before(b, "w:shd", "w:tblLayout", "w:tblCellMar",
                                "w:tblLook", "w:tblCaption", "w:tblDescription")


def no_borders(table):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "nil")
        b.append(e)
    tblPr.insert_element_before(b, "w:shd", "w:tblLayout", "w:tblCellMar",
                                "w:tblLook", "w:tblCaption", "w:tblDescription")


def set_col_width(table, widths):
    table.autofit = False
    tblPr = table._tbl.tblPr
    # 表格总宽
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.insert_element_before(tblW, "w:jc", "w:tblCellSpacing", "w:tblInd",
                                    "w:tblBorders", "w:shd", "w:tblLayout",
                                    "w:tblCellMar", "w:tblLook")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblW.set(qn("w:type"), "dxa")
    for idx, w in enumerate(widths):
        table.columns[idx].width = Cm(w)
    for row in table.rows:
        for idx, w in enumerate(widths):
            if idx < len(row.cells):
                row.cells[idx].width = Cm(w)


def set_row_height(row, cm):
    row.height = Cm(cm)
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST


def set_cell_margins(cell, top=0.05, left=0.15, bottom=0.05, right=0.15):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    mar = OxmlElement("w:tcMar")
    for tag, cm in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement("w:" + tag)
        e.set(qn("w:w"), str(int(cm * 567)))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tcPr.insert_element_before(mar, "w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark")


def cell_text(cell, text, size=10.5, cn="宋体", align=WD_ALIGN_PARAGRAPH.CENTER, bold=False):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    if text:
        add_run(p, text, size, cn, bold=bold)


def page_border(section, sz=6, space=0):
    sectPr = section._sectPr
    old = sectPr.find(qn("w:pgBorders"))
    if old is not None:
        sectPr.remove(old)
    pb = OxmlElement("w:pgBorders")
    pb.set(qn("w:offsetFrom"), "text")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "double")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), str(space))
        e.set(qn("w:color"), "000000")
        pb.append(e)
    sectPr.insert_element_before(pb, "w:lnNumType", "w:pgNumType", "w:cols",
                                 "w:formProt", "w:vAlign", "w:noEndnote",
                                 "w:titlePg", "w:textDirection", "w:bidi",
                                 "w:rtlGutter", "w:docGrid", "w:printerSettings",
                                 "w:sectPrChange")


def exact_para(container, text="", size=10.5, cn="宋体", align=None,
               before=0, after=0, line_pt=None, bold=False):
    p = container.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if line_pt:
        pf.line_spacing = Pt(line_pt)
    if align is not None:
        p.alignment = align
    if text:
        add_run(p, text, size, cn, bold=bold)
    return p


def main():
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(0.8)
    sec.bottom_margin = Cm(1.4)
    sec.left_margin = Cm(1.0)
    sec.right_margin = Cm(1.0)
    sec.header_distance = Cm(0.4)
    sec.footer_distance = Cm(0.3)
    page_border(sec, sz=6, space=0)

    # 页脚：教务处制（左） / 第   页（右）
    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    fp.paragraph_format.line_spacing = Pt(1)
    shrink_p = fp._p.get_or_add_pPr()
    shrink_r = OxmlElement("w:rPr")
    shrink_sz = OxmlElement("w:sz")
    shrink_sz.set(qn("w:val"), "2")
    shrink_r.append(shrink_sz)
    shrink_p.append(shrink_r)

    ft = footer.add_table(rows=1, cols=2, width=Cm(19))
    ft.alignment = WD_TABLE_ALIGNMENT.LEFT
    no_borders(ft)
    set_col_width(ft, [9.5, 9.5])
    fl, fr = ft.rows[0].cells
    for c in (fl, fr):
        set_cell_margins(c, 0, 0, 0, 0)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    pl = fl.paragraphs[0]
    pl.paragraph_format.space_before = Pt(0)
    pl.paragraph_format.space_after = Pt(0)
    add_run(pl, "教务处制", 9, "宋体")
    pr = fr.paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pr.paragraph_format.space_before = Pt(0)
    pr.paragraph_format.space_after = Pt(0)
    add_run(pr, "第        页", 9, "宋体")

    # ============ 第 1 页：实验报告首页 ============
    lock = doc.add_table(rows=1, cols=2)
    lock.alignment = WD_TABLE_ALIGNMENT.LEFT
    no_borders(lock)
    set_col_width(lock, [1.55, 4.9])
    lock.rows[0].height = Cm(1.45)
    c0, c1 = lock.rows[0].cells
    for c in (c0, c1):
        set_cell_margins(c, 0, 0.05, 0, 0.05)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    p0.add_run().add_picture(LOGO, width=Cm(1.32))
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    p1.add_run().add_picture(NAME_IMG, width=Cm(4.35))

    title = exact_para(doc, "实  验  报  告", 36, "宋体",
                       align=WD_ALIGN_PARAGRAPH.CENTER, before=34, after=0, line_pt=44)
    year = exact_para(doc, "20        —20        学年    第        学期", 10.5, "宋体",
                      align=WD_ALIGN_PARAGRAPH.CENTER, before=10, after=0, line_pt=16)

    # 信息表
    rows_data = [
        ("课程名称", "", "学生姓名", STUDENT),
        ("实验项目", "", "学    院", COLLEGE),
        ("实验性质", "", "班级/学号", CLASS_NAME + " / " + SID),
        ("实验日期", "第    周  星期    第    节", "同组人数", ""),
        ("指导教师", "", "成    绩", ""),
        ("实验设备", "", "", ""),
    ]
    t = doc.add_table(rows=6, cols=5)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_tbl_borders(t, sz=4)
    set_col_width(t, [3.2, 4.0, 3.2, 4.0, 3.0])
    for i, (a, b, c, d) in enumerate(rows_data):
        row = t.rows[i]
        set_row_height(row, 1.2)
        for j in range(5):
            set_cell_margins(row.cells[j], 0.04, 0.12, 0.04, 0.12)
        if i == 5:
            cell = row.cells[1].merge(row.cells[4])
            cell_text(row.cells[0], a, 10.5)
            cell_text(cell, "", 10.5)
            continue
        cell_text(row.cells[0], a, 10.5)
        cell_text(row.cells[1], b, 10.5)
        if i == 3:
            cell_text(row.cells[2], c, 10.5)
            cell_text(row.cells[3], d, 10.5)
            cell_text(row.cells[4], "第    组", 10.5)
        else:
            cell_text(row.cells[2], c, 10.5)
            merged = row.cells[3].merge(row.cells[4])
            cell_text(merged, d, 10.5)

    exact_para(doc, "", 6, before=0, after=0, line_pt=10)
    list_items = [
        "一、实验目的和要求",
        "二、实验原理（或实验内容）",
        "三、实验仪器设备及材料",
        "四、操作方法与实验步骤",
        "五、实验数据记录及处理",
        "六、实验结果分析及讨论",
    ]
    for item in list_items:
        p = exact_para(doc, item, 10.5, "宋体", before=0, after=0, line_pt=20.5)
        p.paragraph_format.left_indent = Cm(0.15)

    # ============ 第 2 页：评价页 ============
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.page_width = Cm(21)
    sec2.page_height = Cm(29.7)
    sec2.top_margin = Cm(0.8)
    sec2.bottom_margin = Cm(1.4)
    sec2.left_margin = Cm(1.0)
    sec2.right_margin = Cm(1.0)
    sec2.header_distance = Cm(0.4)
    sec2.footer_distance = Cm(0.3)
    page_border(sec2, sz=6, space=0)

    ev = doc.add_table(rows=3, cols=1)
    ev.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_only_horizontal(ev, sz=4)
    set_col_width(ev, [TEXT_W])
    set_row_height(ev.rows[0], 19.2)
    set_row_height(ev.rows[1], 3.1)
    set_row_height(ev.rows[2], 4.9)

    c_top = ev.cell(0, 0)
    set_cell_margins(c_top, 0, 0.35, 0, 0.2)
    p = c_top.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.5

    c_mid = ev.cell(1, 0)
    set_cell_margins(c_mid, 0, 0.35, 0, 0.2)
    p = c_mid.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    add_run(p, "仪器设备损坏、非正常损耗材料(试剂)及处理情况：", 12, "宋体")

    c_bot = ev.cell(2, 0)
    set_cell_margins(c_bot, 0, 0.35, 0, 0.2)
    p = c_bot.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    add_run(p, "教师对报告的最终评价及处理意见：", 12, "宋体")

    gap = c_bot.add_paragraph()
    gap.paragraph_format.space_before = Pt(0)
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.line_spacing = Pt(82)

    ps = c_bot.add_paragraph()
    ps.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    ps.paragraph_format.right_indent = Cm(5.1)
    ps.paragraph_format.space_before = Pt(0)
    ps.paragraph_format.space_after = Pt(2)
    ps.paragraph_format.line_spacing = Pt(17)
    add_run(ps, "教 师 签 字 ：", 12, "宋体")

    pd = c_bot.add_paragraph()
    pd.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pd.paragraph_format.right_indent = Cm(2.3)
    pd.paragraph_format.space_before = Pt(0)
    pd.paragraph_format.space_after = Pt(0)
    pd.paragraph_format.line_spacing = Pt(17)
    add_run(pd, "年        月        日", 12, "宋体")

    shrink = doc.add_paragraph()
    shrink.paragraph_format.space_before = Pt(0)
    shrink.paragraph_format.space_after = Pt(0)
    shrink.paragraph_format.line_spacing = Pt(1)
    pPr = shrink._p.get_or_add_pPr()
    rPr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "2")
    rPr.append(sz)
    pPr.append(rPr)

    cp = doc.core_properties
    cp.title = "长春理工大学实验报告"
    cp.author = STUDENT
    cp.subject = "实验报告"

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
