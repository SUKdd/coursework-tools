# -*- coding: utf-8 -*-
"""修正实验7 思考题答案与实测阶数不一致、以及反馈逻辑图误标为实测波形的问题。

依据：
  1. PPT《实验7 M序列发生及眼图观测实验》思考题「根据实验测得的 M 序列计算出两个
     本原多项式，并画出反馈逻辑图」；
  2. PPT 步骤/备注：6P7、6P9 输出 31 位 m 序列（5 级，周期 2^5-1=31）；
  3. 报告「四、实验数据与结果分析」第 1 条已写「一帧内 31 个码元，与 5 级 m 序列
     的周期 2^5-1=31 相符」；
  4. 插图 实验7_06.jpg 是手绘 5 阶反馈逻辑图（f1=x^5+x^2+1、f2=x^5+x^3+1）。

只改文字，不动图片、不动版式；改前备份到 BAK。
"""
import os
import glob
import shutil
from docx import Document

B = r"C:\Users\SKDD.I5-14600KF-SKDD\Desktop\workbuddy workspace\通信原理实验报告\重做_20261106"
BAK = os.path.join(B, "_bak_思考题修正_20261108")
os.makedirs(BAK, exist_ok=True)

OLD_PREFIX = "1．根据实验测得的 m 序列可反推"
OLD_CAP = "实测波形：5 阶 m 序列（f₁(x)=x⁵+x²+1、f₂(x)=x⁵+x³+1）"

NEW_ANSWER = (
    "1．由 6P6 帧同步与 6P7 波形数出一个帧周期内为 31 位码元，与 5 级移位寄存器的"
    "周期 2^5－1＝31 相符，故本实验实测序列为 5 阶 m 序列。按一个周期内相邻码元的"
    "移位关系反推反馈抽头，得到两个本原多项式 f₁(x)＝x⁵＋x²＋1 与 "
    "f₂(x)＝x⁵＋x³＋1，对应反馈逻辑分别为 a(n)=a(n-5)⊕a(n-2) 与 "
    "a(n)=a(n-5)⊕a(n-3)，即把第 5 级输出与第 2 级（或第 3 级）输出模 2 加后送回"
    "第 1 级。两组反馈逻辑电路见下图。原理部分以 4 级寄存器（周期 15）为例说明"
    "反推方法，二者仅级数不同，方法一致。"
)
NEW_CAP = "反馈逻辑图：5 阶 m 序列的两个本原多项式 f₁(x)=x⁵+x²+1、f₂(x)=x⁵+x³+1"


def has_img(p):
    return bool(p._element.findall(
        ".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip"))


def fix(path):
    d = Document(path)
    before_par = len(d.paragraphs)
    before_img = sum(1 for p in d.paragraphs if has_img(p))
    changed = []
    for p in d.paragraphs:
        t = p.text
        if t.strip().startswith(OLD_PREFIX):
            if not p.runs:
                continue
            p.runs[0].text = NEW_ANSWER
            for r in p.runs[1:]:
                r.text = ""
            changed.append("思考题答案")
        elif OLD_CAP in t:
            for r in p.runs:
                if OLD_CAP in r.text:
                    r.text = r.text.replace(OLD_CAP, NEW_CAP)
                    changed.append("图注")
    sub = os.path.basename(os.path.dirname(path))
    bak = os.path.join(BAK, sub + "__" + os.path.basename(path))
    shutil.copy2(path, bak)
    d.save(path)

    v = Document(path)
    after_par = len(v.paragraphs)
    after_img = sum(1 for p in v.paragraphs if has_img(p))
    oks = [
        before_par == after_par,
        before_img == after_img,
        any(x.text.strip().startswith("1．由 6P6 帧同步") for x in v.paragraphs),
        not any(OLD_PREFIX in x.text for x in v.paragraphs),
        not any(OLD_CAP in x.text for x in v.paragraphs),
    ]
    print("%-14s %-52s 改:%s  段 %d→%d 图 %d→%d  校验 %s" % (
        os.path.basename(os.path.dirname(path)), os.path.basename(path),
        "/".join(changed) or "无命中", before_par, after_par,
        before_img, after_img, "OK" if all(oks) else "FAIL"))
    print("   备份:", bak)
    return all(oks)


def main():
    ok = True
    for sub in ("成品_docx", "署名版_docx"):
        f = glob.glob(os.path.join(B, sub, "实验7_*.docx"))[0]
        ok &= fix(f)
    print("ALL OK =", ok)


if __name__ == "__main__":
    main()
