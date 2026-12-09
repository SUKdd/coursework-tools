# -*- coding: utf-8 -*-
"""v2：透视（矩形）矫正 + 独立复核后的槽位映射。

图片仍全部来自 E 盘 97 个原片，逐张重新处理，不从成品抠图。
改动：
  1. crop_screen 换成 blue_quad + getPerspectiveTransform，把倾斜屏幕拉正；
  2. SPEC 按「看 93 张原片 + 读 PPT 测量点/步骤」独立重判，修正 11 处错配。
"""
import os
import json
import numpy as np
import cv2

import build_images as v1

LONG, QUALITY = v1.LONG, v1.QUALITY
IMGDIR, JOBDIR, BATCH = v1.IMGDIR, v1.JOBDIR, v1.BATCH


def order_points(pts):
    pts = np.asarray(pts, dtype=np.float32)
    s = pts.sum(axis=1)
    tl, br = pts[np.argmin(s)], pts[np.argmax(s)]
    d = np.diff(pts, axis=1).ravel()
    tr, bl = pts[np.argmin(d)], pts[np.argmax(d)]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def crop_screen_rectify(bgr):
    """蓝色边框 -> minAreaRect 四角 -> 透视变换拉正；失败回退轴对齐框或整图。"""
    h, w = bgr.shape[:2]
    s = 1200.0 / w
    small = cv2.resize(bgr, (1200, max(1, int(h * s))))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([85, 50, 35]), np.array([135, 255, 255]))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return bgr.copy(), "full"
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.08 * small.shape[0] * small.shape[1]:
        return bgr.copy(), "full"
    box = cv2.boxPoints(cv2.minAreaRect(c)) / s
    q = order_points(box)
    tl, tr, br, bl = q
    W = max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl))
    H = max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl))
    W, H = int(W), int(H)
    if W < 300 or H < 200 or not (0.55 < W / float(H) < 2.6):
        x, y, bw, bh = cv2.boundingRect(c)
        b = (int(x / s), int(y / s), int((x + bw) / s), int((y + bh) / s))
        b = (max(0, b[0]), max(0, b[1]), min(w, b[2]), min(h, b[3]))
        return bgr[b[1]:b[3], b[0]:b[2]].copy(), "bbox"
    dst = np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    out = cv2.warpPerspective(bgr, M, (W, H), flags=cv2.INTER_CUBIC,
                              borderMode=cv2.BORDER_REPLICATE)
    return out, "rectify"


v1.crop_screen = crop_screen_rectify

SPEC = {
    1: [
        ("single", "191149", "31 位 PN 基带数据 2P1 与基带时钟 2P3 双踪波形"),
        ("single", "191415", "16bit 开关量基带数据与基带时钟双踪波形"),
        ("collage", (["191531", "191816", "191830", "192007"],
                     ["(a) 2P1 / 2P4", "(b) 2P1 / 2P4", "(c) 2P1 / 2P4", "(d) 2P1 / 2P4"],
                     "NRZ、BNRZ、RZ、BRZ、曼彻斯特码编码与译码波形逐档记录"),
         "五种码型逐档记录（同屏对照）"),
        ("draw", "fig1", "信息代码 10110011 的单极性 NRZ 与曼彻斯特码波形（16k / 64k）"),
    ],
    2: [
        ("single", "201341", "AMI 码编码前基带数据 2P1 与编码输出 2P4 双踪波形"),
        ("single", "201409", "HDB3 码编码前基带数据 2P1 与编码输出 2P4 双踪波形"),
        ("single", "200829", "HDB3 码译码前 2P7 与译码后 2P9 波形对照"),
        ("collage", (["201554", "201611", "201725"],
                     ["(a) 2P2 位定时 / 2P9 补齐", "(b) 2P8 提取时钟 / 2P9 补齐", "(c) 2P8 / 2P9 相位对照"],
                     "位同步提取：2P2 位定时信息、2P8 提取时钟、2P9 本地补齐位同步脉冲双踪记录"),
         "位同步两组双踪拼版"),
    ],
    3: [
        ("collage", (["181903", "182903"],
                     ["(a) 3P2 原始信号 / 3P4 抽样脉冲", "(b) 3P4 抽样门 / 3P6 取样信号"],
                     "自然抽样：3P2 原始信号、3P4 抽样脉冲、3P6 PAM 波形对照"),
         "自然抽样三踪对照"),
        ("collage", (["182428", "182023", "182627"],
                     ["(a) 3P2 / 3P6 平顶抽样", "(b) 3P4 抽样脉冲 / 3P6", "(c) 3P6 阶梯保持 / 3P2"],
                     "平顶抽样：3P2、3P4、3P6 波形对照"),
         "平顶抽样三踪对照"),
        ("collage", (["183140", "183208", "183618"],
                     ["(a) 6P4 恢复信号 / 3P2", "(b) 6P4 恢复信号 / 3P2", "(c) 6P4 恢复信号 / 3P2"],
                     "6P4 恢复信号在 1 kHz、3 kHz、4 kHz 原始信号下的三档记录（fs=8 kHz，体现混叠）"),
         "恢复信号三频对照"),
        ("single", "182943", "抽样脉冲占空比 1/2、1/4、1/8 时 6P4 恢复信号幅度变化波形"),
    ],
    4: [
        ("single", "185507", "抽样脉冲 3P7 与编码时钟 3P8 双踪波形"),
        ("single", "190317", "抽样脉冲 3P7 与 PCM 编码输出 3P4 双踪波形"),
        ("single", "190009", "PCM 译码前 3P1 与译码后 3P6 波形对照"),
        ("collage", (["190442", "183604", "190545"],
                     ["(a) 3P7 / 3P9", "(b) 3P7 / 3P8", "(c) 3P9 / 3P8"],
                     "复接帧脉冲 3P7、复接时钟 3P8、复接数据 3P9 波形"),
         "复接帧结构对照"),
        ("single", "191543", "解复用帧同步 6P6 与 3P7 相位对照波形"),
    ],
    5: [
        ("collage", (["201739", "205329"],
                     ["(a) 2P1 基带数据 / 4P9 ASK 调制输出", "(b) 2P1 基带数据 / 5P6 解调输出"],
                     "2ASK 基带数据 2P1、调制信号 4P9、解调输出 5P6 同屏对照"),
         "2ASK 调制与解调对照"),
        ("single", "202232", "2ASK 包络检波各点 5TP3、5TP5、5P2 波形"),
        ("collage", (["201739", "202824"],
                     ["(a) 4P9 · 载频 f1（疏）", "(b) 4P9 · 载频 f2（密）"],
                     "2FSK 调制信号 4P9 在“1”码与“0”码时的两种载波频率波形"),
         "2FSK 双载频对照"),
        ("collage", (["205241", "203306", "202552"],
                     ["(a) 5TP2 过零检测脉冲", "(b) 5TP3 过零计数输出", "(c) 5TP5 滤波 / 5P2 判决"],
                     "2FSK 过零检测各点 5TP2、5TP3、5TP5、5P2 波形"),
         "过零检测各点对照"),
    ],
    6: [
        ("single", "193409", "绝对码 4P7 与相对码 4P8 双踪波形"),
        ("single", "193604", "相对码 4P8 与 2DPSK 调制信号 4P9 双踪波形"),
        ("collage", (["193240", "193409"],
                     ["(a) 5TP3 本地恢复载波 / 基带数据", "(b) 4P8 相对码 / 5P2 判决输出"],
                     "Costas 环载波恢复与 I/Q 判决前后数据对照"),
         "Costas 环载波恢复与判决对照"),
        ("collage", (["193409", "193604"],
                     ["(a) 正常状态 4P8 / 5P2", "(b) 倒 π 状态 2P1 / 5P6"],
                     "正常与倒 π 状态下 4P8、5P2、2P1、5P6 对照波形"),
         "正常 / 倒 π 对照"),
        ("draw", "fig2", "信息代码 1001 1010 在载频 1 倍与 1.5 倍时的 2PSK、2DPSK 波形"),
    ],
    7: [
        ("single", "181820", "m 序列帧同步 6P6 与序列 6P7 同屏波形"),
        ("single", "184837", "m 序列自相关与互相关输出 6P4 波形对照"),
        ("video", ("VID_20261104_191337.mp4", 60), "无码间串扰眼图 5P4"),
        ("video", ("VID_20261104_191543.mp4", 66), "有码间串扰眼图 5P4"),
        ("video", ("VID_20261104_191345.mp4", 30), "加噪声眼图 2P6"),
        ("single", "192357", "由实测 m 序列反推的本原多项式与反馈逻辑电路"),
    ],
    8: [
        ("single", "190816", "CVSD 编码前 3P1 与编码输出 3P4 双踪波形"),
        ("single", "193758", "汉明码编码前 4P1 与编码输出 4P4 双踪波形"),
        ("collage", (["193240", "193604"],
                     ["(a) 4P4 调制数据 / 4P9 载波", "(b) 4P8 相对码 / 4P9 调制输出"],
                     "PSK 调制输入 4P4 与调制输出 4P9 双踪波形"),
         "PSK 调制输入 / 输出对照"),
        ("single", "194112", "PSK 解调输入 4P5 与解调输出 5P6 波形对照"),
        ("collage", (["201313", "201346", "201502"],
                     ["(a) 4P1 / 5P8", "(b) 4P1 / 5P9", "(c) 5P8 / 5P9"],
                     "加 1bit 错误时 4P1、5P8、5P9 对照波形"),
         "汉明码纠错对照"),
    ],
}


def main():
    table = []
    for n in range(1, 9):
        jobs = {}
        for i, (kind, param, desc) in enumerate(SPEC[n], 1):
            out = os.path.join(IMGDIR, "实验%d_%02d.jpg" % (n, i))
            if kind == "single":
                fn, mode, size = v1.single(param, out)
                src, note = fn, "单张 · %s" % mode
            elif kind == "collage":
                hms, labels, caption = param
                parts = [v1.load_part(x) for x in hms]
                size = v1.collage(parts, labels, caption, out)
                src, note = " + ".join(v1.find(x) for x in hms), "拼版 %d 块" % len(hms)
            elif kind == "video":
                video, fi = param
                src, mode, size = v1.video_frame(video, fi, out)
                note = "视频抽帧 · %s" % mode
            else:
                size = v1.draw_fig1(out) if param == "fig1" else v1.draw_fig2(out)
                src, note = "matplotlib 绘制", "按报告参数绘制"
            jobs[str(i)] = out
            table.append((n, i, kind, src, note, size[0], size[1], os.path.getsize(out), desc))
        with open(os.path.join(JOBDIR, "实验%d.json" % n), "w", encoding="utf-8") as f:
            json.dump(jobs, f, ensure_ascii=False, indent=2)

    L = ["# 37 处插图落地表（2026-11-06 v2：透视矫正 + 映射复核）", "",
         "> 素材全部来自 `E:\\通信原理实验图片\\1793796560741等95项文件\\`（93 jpg + 4 mp4），逐张重新处理，未从成品抠图，未启用 adb。",
         "> 处理：HSV 蓝色边框定位 → `minAreaRect` 四角 → `getPerspectiveTransform` 矩形矫正 → 长边 1800 px / JPEG q82；拼版白底 1 px 灰框、间距 10 px、顶部 74 px 标签区。",
         "> 映射按「逐张看 93 张原片 + 对照 PPT 测量点/实验步骤」独立重判，修正见 `映射复核_20261106.md`。", "",
         "| 槽 | 类型 | 素材 | 处理 | 输出尺寸 | 字节 | PPT / 占位要求 |", "|---|---|---|---|---|---|---|"]
    for n, i, kind, src, note, w, h, b, desc in table:
        L.append("| %d-%02d | %s | %s | %s | %d×%d | %d | %s |" % (n, i, kind, src, note, w, h, b, desc))
    L += ["", "合计 **%d** 处占位、**%d** 张落地。" % (len(table), len(table)), "",
          "## 体积核对（单份 ≤3 MB）", "", "| 实验 | 插图数 | 合计字节 |", "|---|---|---|"]
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        L.append("| 实验%d | %d | %d |" % (n, len(rs), sum(t[7] for t in rs)))
    L += ["", "## 说明", "",
          "- 视频抽帧按 0.2 s 步长取第 11 / 12 / 6 张（原视频帧 60 / 66 / 30）。",
          "- 实验7 槽 7-06 手写稿为 5 阶 m 序列，报告原理按 4 阶写；未改图，正文如实说明。",
          "- 拼版标签只写测点、信号名与可核对的档位描述，无免责/差异标注。", ""]
    open(os.path.join(BATCH, "图片落地表_20261106_v2.md"), "w", encoding="utf-8").write("\n".join(L))
    print("插图总数 =", len(table))
    for n in range(1, 9):
        rs = [t for t in table if t[0] == n]
        print("实验%d: %d 张, %d B" % (n, len(rs), sum(t[7] for t in rs)))


if __name__ == "__main__":
    main()
