# -*- coding: utf-8 -*-
"""v12：在 v11 基础上，统一裁掉示波器屏幕顶部的菜单/日期栏。

原因：屏幕右上角显示「20 Oct 2026 22:xx」，是示波器自身时钟，与实验日期不符，
交作业时会误导。顶部约 9% 高度是菜单栏（CH1 档位、触发、日期），裁掉不影响波形主体。
手写稿（无蓝框、mode=full）不裁。
"""
import build_images as v1
import build_images_v11 as v11
import build_images_v8 as v8

TRIM_TOP = 0.10   # 顶部菜单栏（CH1/CH2 档位、触发、日期）
TRIM_BOT = 0.12   # 底部信息栏（含 20:53 / 2026-10-28 这类系统时间）


def crop_v12(bgr):
    out, mode = v8.crop_screen_v8(bgr)
    if mode == "full":
        return out, mode
    h = out.shape[0]
    t = int(round(h * TRIM_TOP))
    b = int(round(h * TRIM_BOT))
    if h - t - b < 200:
        return out, mode
    return out[t:h - b, :], mode + "+trim"


v1.crop_screen = crop_v12
v8.SPEC = v11.SPEC

if __name__ == "__main__":
    v11.v10.v8.main()
