# -*- coding: utf-8 -*-
"""在用户提供的模板上填写个人信息，其余格式一字不动。"""
import os
import docx
from docx.shared import Pt
from docx.oxml.ns import qn

BASE = r"c:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\实验报告模板"
SRC = os.path.join(BASE, "实验报告模板_原始备份.docx")
OUT = os.path.join(BASE, "实验报告模板_杜城_240412240.docx")

NAME = "杜城"
COLLEGE = "电子信息工程学院"
CLASS_SID = "2404122 / 240412240"


def fill(cell, text, size=14):
    p = cell.paragraphs[0]
    # 只追加一个 run，不动段落属性和已有内容
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
    r.font.size = Pt(size)
    return r


def main():
    d = docx.Document(SRC)
    t = d.tables[0]
    fill(t.rows[0].cells[3], NAME)        # 学生姓名
    fill(t.rows[1].cells[3], COLLEGE)     # 学 院
    fill(t.rows[2].cells[3], CLASS_SID)   # 班级学号

    # 只替换原有空格 run 的文字，保留字号/加粗/行距
    year = d.paragraphs[1]
    rs = year.runs
    rs[1].text = "2026"
    rs[6].text = "2027"
    rs[13].text = "一"
    rs[13].font.underline = False  # 去掉下划线，避免“一”+下划线看起来像“二”

    d.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
